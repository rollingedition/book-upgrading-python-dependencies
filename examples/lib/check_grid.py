"""The checks of checks-against-changes, one function each: a rule, the interface diff, the warnings, the output.

Each check returns its cell and its labelled lines. A rule compares version numbers, so its cell says whether the release
was "held" or "let through". The other checks look at the change: "caught", "missed" or "not run". Nothing here prints.
"""
import json
import zipfile
from pathlib import Path

from packaging.specifiers import SpecifierSet
from packaging.version import Version

from . import checks, compare, envs

CALLED_BY_THE_CASE = {"cached", "LRUCache", "country_holidays"}  # the names the planner and the helper call
PAIR_ENVS = {"cachetools": ("old", "o-cache"), "holidays": ("old", "h111")}  # the environments before and after
WARNINGS_AS_ERRORS = ["-W", "error::DeprecationWarning"]


def caught_if(flag: bool) -> str:
    return "caught" if flag else "missed"


def major_rule(old: str) -> str:
    """The range that holds the next major release and lets every earlier one through."""
    return f">={old},<{Version(old).major + 1}"


def patch_rule(old: str) -> str:
    """The range that lets only patches through: ~= with three numbers, which fixes the first two."""
    parts = list(Version(old).release) + [0, 0]
    return "~=" + ".".join(str(n) for n in parts[:3])


def verdict(spec: str, old: str, new: str) -> str:
    """Whether a range holds the new release. It has to contain the old pin that it starts from."""
    assert SpecifierSet(spec).contains(old), (spec, old)
    return "let through" if SpecifierSet(spec).contains(new) else "held"


def unpack(root: Path, package: str, version: str) -> Path:
    """The wheel from examples/data/wheels, unpacked into its own folder: nothing is imported from it."""
    folder = root / f"{package}-{version}"
    zipfile.ZipFile(sorted(envs.WHEELS.glob(f"{package}-{version}-*.whl"))[0]).extractall(folder)
    return folder


def recorded_shapes(version: str, recorded: dict) -> dict:
    """DuckDB's MERGE results for one release, as the recording wrote them: an error's name or the rows returned."""
    return {shape: (result["error"] or f"returned {result['returned']} of {result['target_rows']}")
            for shape, result in sorted(recorded[version]["shapes"].items())}


def warned(run_planner, run_helper) -> tuple:
    """The two outcomes, with warnings as errors: each passed, or its last warning."""
    return tuple("passed" if run.returncode == 0 else compare.heard_line(run.stderr)
                 for run in (run_planner, run_helper))


def build_sets(root: Path) -> dict:
    """The planner's output on three sets of pins, both scripts' outcomes with warnings as errors on the old pins, and
    DuckDB's recorded results."""
    pythons = {name: envs.build_env(name, envs.PINS[name], root) for name in ("old", "o-cache", "h111")}
    plans = {name: envs.run_in_env(python, "case/planner.py") for name, python in pythons.items()}
    assert all(run.returncode == 0 for run in plans.values())
    outcomes = warned(*(envs.run_with_flags(pythons["old"], WARNINGS_AS_ERRORS, [f"case/{script}.py"])
                        for script in ("planner", "holiday_check")))
    recorded = json.loads((envs.EXAMPLES / "data" / "recorded" / "duckdb" / "results.json").read_text())
    return {"plans": plans, "outcomes": outcomes, "recorded": recorded}


def rule_checks(column: str, old: str, new: str) -> tuple[dict, list]:
    """The major-release rule and the patch-merge rule: each holds the new release or lets it through."""
    major, patch = major_rule(old), patch_rule(old)
    cells = {"major-release rule": verdict(major, old, new),
             "patch-merge rule": verdict(patch, old, new)}
    lines = [f"release before, {column}: {old}", f"release after, {column}: {new}",
             f"range of the major-release rule, {column}: {major}", f"range of the patch-merge rule, {column}: {patch}"]
    return cells, lines


def interface_check(column: str, package: str, old: str, new: str, root: Path) -> tuple[str, list]:
    """griffe's breaking changes for the pair: caught when one names a call the case makes."""
    diff = checks.griffe_breakages(unpack(root, package, old), unpack(root, package, new))
    names = {line.split(":")[0].split(".")[-1] for line in diff}
    meets = sorted(names & CALLED_BY_THE_CASE)
    return caught_if(meets), [f"interface diff, changes in the pair, {column}: {len(diff)}",
                              f"interface diff, changes naming a call the case makes, {column}: {len(meets)}"]


def warnings_check(column: str, package: str, sets: dict) -> tuple[str, list]:
    """Warnings as errors, on the old pins alone: caught when a warning from this package stops the planner or the
    helper, which is before anyone installs the new release."""
    planner, helper = sets["outcomes"]
    return caught_if(package in planner or package in helper), [
        f"planner on the old pins, warnings as errors, {column}: {planner}",
        f"helper on the old pins, warnings as errors, {column}: {helper}"]


def plan_check(column: str, package: str, sets: dict) -> tuple[str, list]:
    """The output check on the plan: caught when the planner's lines differ across the pair."""
    before, after = PAIR_ENVS[package]
    plans = sets["plans"]
    changed = compare.changed_lines(plans[before].stdout.splitlines(), plans[after].stdout.splitlines())
    return caught_if(changed), [f"changed lines in the plan, {column}: {len(changed)}"]


def recorded_check(column: str, old: str, new: str, recorded: dict) -> tuple[str, list]:
    """The output check on DuckDB's recorded MERGE results: caught when a shape's result differs."""
    before, after = recorded_shapes(old, recorded), recorded_shapes(new, recorded)
    differing = sum(1 for shape in before if before[shape] != after[shape])
    return caught_if(differing), [f"shapes that differ in DuckDB's recorded MERGE, {column}: {differing}"]


def run_column(column: str, package: str, old: str, new: str, sets: dict, root: Path) -> tuple[dict, list]:
    """Every check's cell for one change, and the lines they print, in print order."""
    cells, lines = rule_checks(column, old, new)
    if package == "duckdb":  # no DuckDB wheel ships with the book, so the two checks that read code are not run
        cells["interface diff"] = cells["warnings as errors"] = "not run"
        cells["output check"], text = recorded_check(column, old, new, sets["recorded"])
        return cells, lines + text
    cells["interface diff"], text = interface_check(column, package, old, new, root)
    lines += text
    cells["warnings as errors"], text = warnings_check(column, package, sets)
    lines += text
    cells["output check"], text = plan_check(column, package, sets)
    return cells, lines + text
