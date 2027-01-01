"""The whole plan, held as a snapshot. syrupy stores the plan on the run that asks for it, and every later run
compares the plan with what it stored."""
from pathlib import Path

import lib  # first: fixes threads and seeds
from lib import planner

SITES = Path(__file__).with_name("sites.csv")


def test_the_plan_is_as_stored(snapshot):
    assert planner.plan(SITES) == snapshot
