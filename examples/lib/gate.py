"""The gate: the rule that says, for one update, whether it merges by itself, waits for a person, or is held.

verdict() reads evidence and never looks at a package. planner_evidence() collects it for an update of the planner:
the lines against the stored plan, a rerun for each changed line, the tests, and for each pin that moves its age and
OSV's answer. Evidence that isn't there is a hold: a pin without an answer, an answer from an earlier day, a planner
that stopped, a test that never ran.
"""
from __future__ import annotations

import csv
import shutil
import tempfile
from datetime import date
from pathlib import Path

from lib import envs, index, planlines, pytests, uvrun

TODAY = date(2026, 12, 31)   # the day of the book's gate run, fixed so that it repeats; in your gate: date.today()
WAIT_DAYS = 3                # chapter 9's wait for a version update
COMPANY_DAYS = envs.EXAMPLES / "case" / "company_days.csv"
OSV_ANSWERS = envs.EXAMPLES / "data" / "advisories" / "osv-answers-2026-12-31.csv"
HELPER = (envs.EXAMPLES / "case" / "holiday_check.py").read_text(encoding="utf-8")   # as shipped: decorated
# The helper test: the company's helper imported, with its deprecation warnings as errors (the filter-by-module setting).
HELPER_TEST = "import holiday_check\n\n\ndef test_it_counts():\n    assert holiday_check.holidays_uncached('IN', 'MH', 2027)\n"
HELPER_FLAGS = ["-W", "error::DeprecationWarning:holiday_check"]
REPAIR = ("from cachetools import cached\n", "@cached(cache=None)\n")   # the lines chapter 6 takes out


def verdict(update: dict) -> tuple[str, str]:
    """The verdict for one update, and its reason: the first condition that holds decides.

    UPDATE holds: moved (bool); missing (the evidence that isn't there, as strings); days_old (the age of the youngest
    pin that moves); security (bool); changed (names of changed lines); traced (those that a rerun reproduced);
    decisions (how many changed) and decisions_traced (bool); advisories (record ids on the new pins); tests_failed
    (file names, [] when every test passed, None when no test ran).
    """
    if not update["moved"]:
        return "hold", "nothing moved"
    if update["missing"]:
        return "hold", update["missing"][0]
    if update["days_old"] < WAIT_DAYS and not update["security"]:
        return "hold", f"a release is younger than {WAIT_DAYS} days"
    untraced = [name for name in update["changed"] if name not in update["traced"]]
    if untraced or (update["decisions"] and not update["decisions_traced"]):
        return "hold", f"no traced cause: {untraced[0] if untraced else 'the decisions'}"
    if update["advisories"]:
        return "hold", "a new pin has a known advisory"
    if update["tests_failed"]:
        return "hold", f"a test fails: {update['tests_failed'][0]}"
    if update["changed"] or update["decisions"]:
        return "look", "a traced change waits for a person's answer"
    if update["tests_failed"] is None:
        return "hold", "no test ran"
    return "merge", "the tests pass and nothing changed"


def pin_advisories(pins: dict[str, str], today: date = TODAY) -> tuple[list[str], list[str]]:
    """The OSV record ids on these pins, and what is missing: a pin without an answer, or an answer from before TODAY."""
    with OSV_ANSWERS.open(newline="", encoding="utf-8") as handle:
        answers = {(row["package"], row["version"]): row for row in csv.DictReader(handle)}
    ids, missing = [], []
    for name, version in sorted(pins.items()):
        answer = answers.get((name, version))
        if answer is None:
            missing.append(f"no OSV answer for {name} {version}")
        elif date.fromisoformat(answer["asked_on"]) < today:
            missing.append(f"the OSV answer for {name} {version} is from {answer['asked_on']}")
        elif answer["record_ids"] != "none":
            ids += answer["record_ids"].split(";")
    return ids, missing


def days_old(pins: dict[str, str], today: date = TODAY) -> int:
    """The age in days of the youngest of these pins, by PyPI's upload times. A pin without a time raises KeyError."""
    times = {}
    for name in ("release_times.csv", "releases.csv"):
        with (envs.EXAMPLES / "data" / "index" / name).open(newline="", encoding="utf-8") as handle:
            times.update({(row["package"], row["version"]): row["upload_time"][:10] for row in csv.DictReader(handle)})
    return min((today - date.fromisoformat(times[pin])).days for pin in pins.items())


def moved_pins(old: dict[str, str], new: dict[str, str]) -> dict[str, str]:
    """The pins of NEW that differ from OLD: the packages an update puts on, at their new versions."""
    return {name: version for name, version in new.items() if old.get(name) != version}


def asked_alone_moves(port: int = 18312) -> int:
    """The lines that report a moved pin when uv is asked for python-dateutil alone, from the old pins' lock: the same
    command as asked-but-not-moved, which holidays 0.109 holds back (it needs python-dateutil below 3)."""
    server, index_url = uvrun.start_index(port)
    try:
        with tempfile.TemporaryDirectory() as root:
            home, folder = Path(root) / "home", Path(root) / "project"
            home.mkdir()

            def set_cutoff(cutoff: str) -> None:
                path = uvrun.write_project(folder, ["holidays", "python-dateutil"])
                path.write_text(path.read_text(encoding="utf-8") + UV_SETTINGS.format(cutoff=cutoff, index_url=index_url),
                                encoding="utf-8")

            set_cutoff("2026-11-20T00:00:00Z")
            assert uvrun.run_tool(home, ["uv", "lock"], folder).returncode == 0
            set_cutoff("2026-12-31T00:00:00Z")
            done = uvrun.run_tool(home, ["uv", "lock", "--upgrade-package", "python-dateutil"], folder)
            assert done.returncode == 0, done.stderr[-300:]
            return sum(line.startswith("Updated ") for line in done.stderr.splitlines())
    finally:
        index.stop(server)


UV_SETTINGS = '\n[tool.uv]\nexclude-newer = "{cutoff}"\n\n[[tool.uv.index]]\nurl = "{index_url}"\ndefault = true\n'


class PlannerStopped(Exception):
    """The planner exited with an error, so there is no plan to compare."""


def planner_lines(python: Path, days: Path | None = None, sites: Path | None = None) -> list[str]:
    """The planner's lines in one environment, with the company's days when DAYS names their file."""
    run = envs.run_in_env(python, "case/planner.py", [str(sites or "case/sites.csv"), *([str(days)] if days else [])])
    if run.returncode != 0:
        raise PlannerStopped(run.stderr.strip().splitlines()[-1])
    return run.stdout.splitlines()


def failed_tests(python: Path, root: Path, helper: str) -> list[str]:
    """Run the planner's ordinary tests and the helper test in a copy of the book's code, with the helper as given.
    Returns the test files that fail, [] when all pass. The snapshot isn't among them: verdict() reads the changed lines."""
    envs.lend_runtime(python, ["pytest"])
    shutil.rmtree(root / "tests", ignore_errors=True)
    project = pytests.copy_examples(root / "tests")
    (project / "case" / "holiday_check.py").write_text(helper, encoding="utf-8")
    (project / "case" / "test_helper.py").write_text(HELPER_TEST, encoding="utf-8")
    failed = []
    for test in ("case/test_planner.py", "case/test_helper.py"):
        flags = HELPER_FLAGS if test.endswith("test_helper.py") else []
        done = pytests.run_pytest(python, project, ["-q", *flags, test])
        if done.returncode != 0:
            failed.append(Path(test).name)
    return failed


def repaired(helper: str) -> str:
    """The helper without its decorator and its import: chapter 6's repair, the same text in every run."""
    for line in REPAIR:
        helper = helper.replace(line, "")
    return helper


def traced_lines(changed: list[tuple[str, str, str]], base_pins: dict, new_pins: dict, root: Path,
                 days: Path | None, sites: Path | None) -> list[str]:
    """The changed lines that one package's move reproduces on its own, whole: the same new text, from the base pins.

    A dependency that the update brings in (tzdata, with python-dateutil 4.0.0) goes on first in every rerun, and is
    tried alone too, so its own effect is seen. The package that leaves (six) stays, since nothing imports it.
    """
    added = {name: pin for name, pin in new_pins.items() if name not in base_pins}
    moved = {name: pin for name, pin in new_pins.items() if name in base_pins and base_pins[name] != pin}
    found = set()
    for single in [added, *({**added, name: pin} for name, pin in moved.items())]:
        if single and changed:
            python = envs.build_env("trace", {**base_pins, **single}, root)
            found |= set(planlines.label_lines(planner_lines(python, days, sites)))
    return [name for name, _, text in changed if (name, text) in found]


def planner_evidence(stored: list[str], base_pins: dict, new_pins: dict, root: Path, helper: str,
                     days: Path | None = COMPANY_DAYS, sites: Path | None = None) -> dict:
    """The evidence for one update of the planner: its lines on the new pins against the STORED plan, a rerun for each
    package that moves, the tests, and the age and the advisories of the pins that move."""
    moved = moved_pins(base_pins, new_pins)
    ids, missing = pin_advisories(moved)
    python = envs.build_env("update", new_pins, root)
    try:
        changed = planlines.changed(stored, planner_lines(python, days, sites))
        traced = traced_lines(changed, base_pins, new_pins, root, days, sites)
    except PlannerStopped as stopped:
        changed, traced, missing = [], [], [*missing, f"no plan: the planner stopped with {stopped}"]
    return {"moved": bool(moved), "missing": missing, "days_old": days_old(moved), "security": False,
            "changed": [name for name, _, _ in changed], "traced": traced, "decisions": 0, "decisions_traced": False,
            "advisories": ids, "tests_failed": failed_tests(python, root, helper)}
