"""The evidence for each kind of update in chapter 10's queue, in the form that lib/gate.py's verdict() reads.

The planner's updates run the planner and its tests; python-dateutil asked for alone runs uv's lock; XGBoost fits the
overrun model; idna and pygments belong to the report builder, whose page the book doesn't build.
"""
from __future__ import annotations

import json
from pathlib import Path

from lib import checks, envs, gate
from lib import overrun as o

# An update that never reaches the planner has no plan lines, and no test here runs for it: None, never [].
NO_PLAN = {"moved": True, "missing": [], "days_old": 0, "security": False, "changed": [], "traced": [], "decisions": 0,
           "decisions_traced": False, "advisories": [], "tests_failed": None}


def pins_evidence(pins: dict[str, str], osv_names: dict[str, str] | None = None) -> dict:
    """What the pins alone say: their age, OSV's answers, and whether an answer is missing."""
    ids, missing = gate.pin_advisories({**pins, **(osv_names or {})})
    return {**NO_PLAN, "days_old": gate.days_old(pins), "advisories": ids, "missing": missing}


def dateutil_alone() -> dict:
    """python-dateutil asked for alone, the way a bot sends it: uv's lock says whether anything moved."""
    return {**pins_evidence({"python-dateutil": "4.0.0"}), "moved": bool(gate.asked_alone_moves())}


def xgboost_lists(root: Path) -> tuple[dict, list[int]]:
    """XGBoost's evidence, and the changes that the training seed alone makes on 3.4.1 (seeds 1 to 9 against 0).
    The changed visits are traced when 3.4.1, given 3.5.0's new default, picks the same list as 3.5.0."""
    picked = [o.run(release, 11, seed) for release in o.RELEASES for seed in o.TRAIN_SEEDS]
    *fitted, forced = o.Models(root).fits([*picked, o.run("3.4.1", 11, 0, **o.NEW_DEFAULT_ON_OLD)])
    fits = {(run.release, run.train): fit for run, fit in zip(picked, fitted)}
    old_fit, new_fit = fits["3.4.1", 0], fits["3.5.0", 0]
    evidence = {**pins_evidence({"xgboost-cpu": "3.5.0"}, {"xgboost": "3.5.0"}), "decisions": o.changed(old_fit, new_fit),
                "decisions_traced": o.changed(forced, new_fit) == 0}
    return evidence, [o.changed(old_fit, fits["3.4.1", seed]) for seed in range(1, 10)]


def report_builder(name: str, new_pin: str) -> dict:
    """A security update of the report builder. The book has no page from it to compare, so that evidence is missing."""
    evidence = pins_evidence({name: new_pin})
    return {**evidence, "security": True, "missing": [*evidence["missing"], "no page to compare"]}


def records_on(name: str, pin: str) -> int:
    """How many of the shipped advisory records cover this pin."""
    folder = envs.EXAMPLES / "data" / "advisories"
    records = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(folder.glob("*.json"))]
    return len(checks.advisory_matches(records, name, pin))
