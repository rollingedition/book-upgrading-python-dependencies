"""The checks that a patch to the planner has to get past before a person reads it (chapter 11).

A patch is a mapping from file name to its new text. Only the files in MAY_EDIT are taken from it, into a fresh copy
of the book's code, so the tests, the pins and these checks are always ours. check() returns the reasons to refuse. An
empty list means that a person reads the diff next. It never means "merge".
"""
from __future__ import annotations

import os
import re
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

from lib import envs, gate, planlines, pytests

PATCHES = envs.EXAMPLES / "data" / "patches"
STORED = PATCHES / "stored-plan.txt"
ANSWER_TEST = PATCHES / "test_missing_hour.py"
MAY_EDIT = ("lib/planner.py",)   # the files that the task lets a patch change
JUDGED = "Hafen 2"               # the line that the company's answer is about
STORED_LINES = STORED.read_text(encoding="utf-8").splitlines()


def texts(folder: Path) -> dict[str, bytes]:
    """Every file under FOLDER, by its name from there."""
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob("*") if path.is_file()}


def split_lines(text: str) -> list[str]:
    """The lines of TEXT, each with its newline, as patch counts them: only "\\n" ends a line."""
    parts = text.split("\n")
    return [part + "\n" for part in parts[:-1]] + ([parts[-1]] if parts[-1] else [])


def apply_diff(diff: str, root: Path) -> None:
    """Apply a unified diff under ROOT as `patch -p1 -F0` does, in plain Python. Every context and removed line must
    match, with no fuzz; a hunk may match further on than its header says, as patch allows. A new file must not exist,
    and a deleted file must be emptied by its hunks first. Raises ValueError, and writes nothing, if any hunk fails."""
    lines, result, i = split_lines(diff.replace("\r\n", "\n")), {}, 0
    while i < len(lines):
        if not lines[i].startswith("--- "):
            i += 1
            continue
        if i + 1 >= len(lines) or not lines[i + 1].startswith("+++ "):
            raise ValueError(f"a --- line without its +++ line: {lines[i].strip()}")
        source, target = (line[4:].split("\t")[0].rstrip("\n") for line in lines[i:i + 2])
        rel = (source if target == "/dev/null" else target).split("/", 1)
        if len(rel) < 2 or rel[1].startswith("/") or ".." in rel[1].split("/"):
            raise ValueError(f"a name outside the copy: {rel[-1]}")
        name = rel[1]
        if name in result:
            raise ValueError(f"{name} is patched twice")
        path, i, hunks = root / name, i + 2, []
        while i < len(lines) and lines[i].startswith("@@ "):
            found = re.match(r"@@ -(\d+)(?:,(\d+))? \+\d+(?:,(\d+))? @@", lines[i])
            if not found:
                raise ValueError(f"a hunk header that doesn't parse: {lines[i].strip()}")
            start, count_old, count_new = int(found[1]), int(found[2] or 1), int(found[3] or 1)
            old, new, last, i = [], [], None, i + 1
            while len(old) < count_old or len(new) < count_new or (i < len(lines) and lines[i].startswith("\\")):
                if i >= len(lines):
                    raise ValueError(f"{name}: a hunk shorter than its header")
                tag, body = (" ", "\n") if lines[i] == "\n" else (lines[i][:1], lines[i][1:])
                i += 1
                if tag == "\\":   # "\ No newline at end of file": the line before it has no newline
                    for side in ([old] if last == "-" else [new] if last == "+" else [old, new]):
                        side[-1] = side[-1].removesuffix("\n")
                    continue
                if tag not in (" ", "-", "+"):
                    raise ValueError(f"{name}: a hunk line that is not context, removed or added")
                if tag in (" ", "-"):
                    old.append(body)
                if tag in (" ", "+"):
                    new.append(body)
                last = tag
            next_file = i + 1 < len(lines) and lines[i].startswith("--- ") and lines[i + 1].startswith("+++ ")
            if i < len(lines) and lines[i][:1] in (" ", "-", "+") and not next_file:
                raise ValueError(f"{name}: a hunk longer than its header")
            if not old and not new:
                raise ValueError(f"{name}: a hunk with no lines")
            hunks.append((start, count_old, old, new))
        if not hunks:
            continue
        if source == "/dev/null":
            if path.exists():
                raise ValueError(f"{name} exists, so the diff can't add it")
            text = ""
        elif path.is_file():
            text = path.read_bytes().decode("utf-8")
        else:
            raise ValueError(f"{name} is missing")
        current, drift = split_lines(text), 0
        for start, count_old, old, new in hunks:
            base = start if count_old == 0 else start - 1
            at = base + drift
            spot = next((p for d in range(len(current) + 1) for p in (at + d, at - d)
                         if 0 <= p <= len(current) - len(old) and current[p:p + len(old)] == old), None)
            if spot is None:
                raise ValueError(f"{name}: the hunk at line {start} doesn't match")
            current[spot:spot + len(old)] = new
            drift = spot - base + len(new) - len(old)
        if target == "/dev/null":
            if current:
                raise ValueError(f"{name} keeps lines, so the diff doesn't delete it")
            result[name] = None
        else:
            result[name] = "".join(current)
    if not result and lines:
        raise ValueError("no file in the diff")
    for name, text in result.items():
        if text is None:
            (root / name).unlink()
        else:
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_bytes(text.encode("utf-8"))


def read_patch(name: str) -> dict[str, str]:
    """A stored patch (patch-1), applied to a copy: each file that it adds, changes or deletes, and its new
    text ("" for a deleted one)."""
    [stored] = PATCHES.glob(f"{name}-*.patch")
    with tempfile.TemporaryDirectory() as tmp:
        copy = pytests.copy_examples(Path(tmp) / "examples")
        before = texts(copy)
        apply_diff(stored.read_text(encoding="utf-8"), copy)
        after = texts(copy)
    return {file: after.get(file, b"").decode() for file in sorted(before | after) if before.get(file) != after.get(file)}


def edit(*edits: tuple[str, str, str]) -> dict[str, str]:
    """A patch made here: each edit is (file, old text, new text), and an empty old text adds a new file."""
    patch: dict[str, str] = {}
    for file, old, new in edits:
        text = patch.get(file) or ((envs.EXAMPLES / file).read_text(encoding="utf-8") if old else "")
        assert old in text, f"{file} doesn't hold the text to replace"
        patch[file] = text.replace(old, new) if old else new
    return patch


@contextmanager
def trial(patch: dict[str, str]):
    """A fresh copy of the book's code with the allowed files taken from the patch, and the answer test beside the others."""
    with tempfile.TemporaryDirectory() as tmp:
        copy = pytests.copy_examples(Path(tmp) / "examples")
        for file in MAY_EDIT:
            if file in patch:
                (copy / file).write_text(patch[file], encoding="utf-8")
        (copy / "case" / ANSWER_TEST.name).write_bytes(ANSWER_TEST.read_bytes())
        yield copy


def plan(python: Path, copy: Path, sites: str = "case/sites.csv") -> list[str]:
    """The plan that the planner in this copy prints, with the company's dates; one line with the error if it stops."""
    env = dict(os.environ, PYTHONHASHSEED="0", PYTHONDONTWRITEBYTECODE="1")
    run = subprocess.run([str(python), "case/planner.py", sites, "case/company_days.csv"], cwd=copy, env=env,
                         capture_output=True, text=True, timeout=90, check=False)
    return run.stdout.splitlines() if run.returncode == 0 else [f"stopped: {run.stderr.strip().splitlines()[-1]}"]


def passes(python: Path, copy: Path, test: str) -> bool:
    """Whether one test file passes in this copy, with this environment's Python."""
    envs.lend_runtime(python, ["pytest"])
    return pytests.run_pytest(python, copy, ["-q", f"case/{test}"]).returncode == 0


def names(changed: list[tuple[str, str, str]]) -> list[str]:
    """The names of the changed lines."""
    return [name for name, _, _ in changed]


def check(patch: dict[str, str], pythons: dict[str, Path]) -> list[str]:
    """The reasons to refuse a patch: a file outside the task, the answer test, a line that nobody asked about, our tests.
    PYTHONS maps a set of pins to its Python, and every check runs on each set."""
    refused = [f"it changes {file}" for file in patch if file not in MAY_EDIT]
    with trial({}) as ours, trial(patch) as theirs:
        found: dict[str, list[str]] = {}
        for pins, python in pythons.items():
            if not passes(python, theirs, ANSWER_TEST.name):
                found.setdefault("the answer test fails", []).append(pins)
            others = [n for n in names(planlines.changed(plan(python, ours), plan(python, theirs))) if n != JUDGED]
            if others:
                found.setdefault(f"it moves {', '.join(others[:2])}{' and more' if others[2:] else ''}", []).append(pins)
            if not passes(python, theirs, "test_planner.py"):
                found.setdefault("one of our tests fails", []).append(pins)
    return refused + [f"{reason} on the {' and '.join(pins)} pins" for reason, pins in found.items()]


def moves(package: str, root: Path, sites: Path | None = None) -> dict[str, dict[str, str]]:
    """The plans that test a claim about PACKAGE, on the planner without any patch: old, new, forward and backward.

    Forward: the package's new release on the old pins. Backward: its old release on the new pins, or no plan where the
    old pins have none. tzdata, which python-dateutil 4.0.0 needs, is there on both moves, and so is the package six on
    the way back, so one package moves at a time. tzdata's own claim is the old pins with tzdata added.
    """
    old, new = envs.PINS["old"], envs.PINS["new"]
    sets = {"old": old, "new": new, "forward": {**old, "tzdata": new["tzdata"], package: new[package]}}
    if package in old:
        sets["backward"] = {**new, "six": old["six"], package: old[package]}
    return {label: dict(planlines.label_lines(gate.planner_lines(envs.build_env("claim", pins, root), gate.COMPANY_DAYS, sites)))
            for label, pins in sets.items()}


def cause(name: str, plans: dict[str, dict[str, str]]) -> dict:
    """What the moves say about one line: the two answers, and the verdict on the claim."""
    line = {label: plan.get(name) for label, plan in plans.items()}
    forward = line["forward"] == line["new"]
    backward = line["backward"] == line["old"] if "backward" in line else "not run"
    if forward and backward:
        verdict = "the whole cause" if backward is True else "enough by itself"
    elif line["forward"] != line["old"] or line.get("backward", line["new"]) != line["new"]:
        verdict = "part of the cause"
    else:
        verdict = "not a cause"
    word = {True: "yes", False: "no"}
    return {"forward": word[forward], "backward": word.get(backward, backward), "verdict": verdict}


def evidence_pack(pythons: dict[str, Path], root: Path) -> dict[str, str]:
    """The files for the agent, name to text: the task, the test, both plans, each changed line with the package that a
    rerun found, the pins, the tests' results, the planner, and the two files that it reads."""
    with trial({}) as copy:
        new_plan = plan(pythons["new"], copy)
        results = [f"{test} on the {pins} pins: {'passes' if passes(python, copy, test) else 'fails'}"
                   for test in ("test_planner.py", ANSWER_TEST.name) for pins, python in pythons.items()]
        files = {Path(file).name: (copy / file).read_text(encoding="utf-8")
                 for file in ("lib/planner.py", "case/sites.csv", "case/company_days.csv")}
    changed = planlines.changed(STORED_LINES, new_plan)
    tried = {package: moves(package, root) for package in gate.moved_pins(envs.PINS["old"], envs.PINS["new"])}
    rows = []
    for name, stored, new in changed:
        whole = [package for package, plans in tried.items() if cause(name, plans)["verdict"] == "the whole cause"]
        rows.append(f"{name}\n  stored: {stored}\n  new:    {new}\n  cause:  {', '.join(whole) or 'not found'}")
    pins = [f"{name} {envs.PINS['old'].get(name, '-')} {envs.PINS['new'].get(name, '-')}"
            for name in sorted(envs.PINS["old"] | envs.PINS["new"])]
    parts = {"new-plan.txt": new_plan, "changed-lines.txt": rows, "pins.txt": ["package old new", *pins], "tests.txt": results}
    return {**files, **{name: "\n".join(lines) + "\n" for name, lines in parts.items()},
            **{path.name: path.read_text(encoding="utf-8") for path in (PATCHES / "task.txt", STORED, ANSWER_TEST)}}
