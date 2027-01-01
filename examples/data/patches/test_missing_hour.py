"""The company's answer about a visit in the hour that the clocks skip: it moves forward by that hour. The test holds
the rule, and not only Hafen's date: a second zone, and two times that exist and have to stay as they are."""
import pytest

import lib  # first: fixes threads and seeds
from lib import planner


@pytest.mark.parametrize("zone, booked, local, utc", [
    ("Europe/Berlin", "2027-03-28T02:30", "2027-03-28 03:30", "2027-03-28 01:30"),      # Hafen's visit
    ("America/New_York", "2027-03-14T02:30", "2027-03-14 03:30", "2027-03-14 07:30"),   # New York skips another night
    ("Europe/Berlin", "2027-03-28T03:30", "2027-03-28 03:30", "2027-03-28 01:30"),      # exists: stays
    ("Europe/Berlin", "2027-03-27T02:30", "2027-03-27 02:30", "2027-03-27 01:30"),      # the night before: stays
])
def test_a_visit_in_the_skipped_hour_moves_forward_by_that_hour(zone, booked, local, utc):
    site = {"site": "Test", "country": "DE", "subdiv": "BE", "tz": zone, "first_visit": booked, "weeks": "52",
            "contact": "030 23125 417", "region": "DE"}
    [line] = planner.plan_site(site, {})
    assert f"{local} {zone}" in line and f"utc {utc}" in line
