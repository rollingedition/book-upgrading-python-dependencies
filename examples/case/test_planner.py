"""Two ordinary tests of the planner. Each checks one input that the two sets of pins read the same way."""
from datetime import datetime

import lib  # first: fixes threads and seeds
from lib import planner


def test_a_typed_visit_keeps_its_time():
    assert planner.read_visit("2027-02-01T07:00") == datetime(2027, 2, 1, 7, 0)


def test_a_british_number_is_written_in_e164():
    assert planner.contact_e164("020 7946 0789", "GB") == "+442079460789"
