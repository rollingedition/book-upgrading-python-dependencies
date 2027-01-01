"""Two checks on the company's days (case/company_days.csv): chapter 5's snapshot test with the file, and the days on
which two releases of holidays disagree."""
from __future__ import annotations

from pathlib import Path

from lib import envs, pytests

SNAPSHOT_TEST = "case/test_plan_snapshot.py"
WITHOUT, WITH = "planner.plan(SITES)", 'planner.plan(SITES, SITES.with_name("company_days.csv"))'
YEAR = """
from datetime import date, timedelta
from pathlib import Path
import sys
import lib
from lib import planner
days = planner.read_company_days(Path(sys.argv[1]) if sys.argv[1:] else None)
year = [date(2027, 1, 1) + timedelta(days=k) for k in range(365)]
print(*[day for day in year if planner.is_day_off(day, "IN", "MH", days)])
"""


def snapshot_result(old: Path, new: Path, project: Path, with_days: bool) -> str:
    """Store the plan on the old pins with chapter 5's test, give the test the company's days or not, and run it on the
    new pins. Returns "passed" or "failed"."""
    for python in (old, new):
        envs.lend_runtime(python, ["pytest", "syrupy"])
    pytests.copy_examples(project)
    pytests.run_pytest(old, project, [SNAPSHOT_TEST, "--snapshot-update"])
    if with_days:
        test = project / SNAPSHOT_TEST
        test.write_text(test.read_text(encoding="utf-8").replace(WITHOUT, WITH), encoding="utf-8")
    counts = pytests.tally(pytests.run_pytest(new, project, [SNAPSHOT_TEST]).stdout)
    return "failed" if counts.get("snapshot failed") else "passed" if counts.get("snapshot passed") else "not run"


def days_apart(old: Path, new: Path, days: Path | None) -> list[str]:
    """The days of 2027 that are a day off in Maharashtra on one set of pins and a working day on the other."""
    off = [set(envs.run_with_flags(python, [], ["-c", YEAR, *([str(days)] if days else [])]).stdout.split())
           for python in (old, new)]
    assert all(off)
    return sorted(off[0] ^ off[1])
