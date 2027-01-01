"""Read typed visit times with the planner's own reader, in the environment this script runs in.

The examples build an environment per release set and run this file in each one, so every number it prints comes
from that set's python-dateutil. Modes:
  minutes          the 1,440 minutes of 2027-03-15, typed as fourteen digits (YYYYMMDDHHMMSS)
  usual            the same minutes, typed with a T as the sites file types them; prints how many are read as typed
  search           two Hypothesis properties over the same minutes, and the smallest minute that is misread
  strings FILE     one typed string per line of FILE, read by isoparse
  parse FILE       one string per line of FILE, read by dateutil's general parser
"""
import sys
from datetime import datetime, timedelta
from random import Random

from dateutil.parser import isoparse, parse
from hypothesis import find, given, seed, settings, strategies as st
from hypothesis.errors import NoSuchExample

DAY = datetime(2027, 3, 15)
MINUTES = st.integers(0, 1439)
# For the book only, so that every run prints the same: no stored failures and no time limit, with a fixed seed below.
# In a project, leave all three at their defaults.
FOR_THE_BOOK = settings(database=None, deadline=None)


def typed(minute: int) -> str:
    """The minute of the day as the bad row types it: fourteen digits, with no T between the date and the time."""
    return (DAY + timedelta(minutes=minute)).strftime("%Y%m%d%H%M%S")


def usual(minute: int) -> str:
    """The minute of the day as the sites file types it: 2027-03-15T12:15."""
    return (DAY + timedelta(minutes=minute)).strftime("%Y-%m-%dT%H:%M")


def expected(minute: int) -> str:
    return (DAY + timedelta(minutes=minute)).isoformat()


def read(text: str, reader=isoparse) -> str:
    """The reader's value as ISO text, or "rejected" when it raises a ValueError."""
    try:
        return reader(text).isoformat()
    except ValueError:
        return "rejected"


def label(minute: int) -> str:
    got = read(typed(minute))
    if got == expected(minute):
        return "typed"
    return "rejected" if got == "rejected" else "misread"


@seed(0)
@FOR_THE_BOOK
@given(MINUTES)
def fourteen_digits_are_read_as_typed_or_rejected(minute):
    assert read(typed(minute)) in (expected(minute), "rejected")


@seed(0)
@FOR_THE_BOOK
@given(MINUTES)
def the_usual_form_is_read_as_typed(minute):
    assert read(usual(minute)) == expected(minute)


def outcome(rule) -> str:
    """Run a property: "holds", or "fails" when Hypothesis finds a minute that breaks it."""
    try:
        rule()
        return "holds"
    except AssertionError:
        return "fails"


mode = sys.argv[1]
if mode == "minutes":
    for minute in range(1440):
        print(f"{minute}\t{typed(minute)}\t{label(minute)}\t{read(typed(minute))}")
elif mode == "usual":
    print(sum(read(usual(minute)) == expected(minute) for minute in range(1440)))
elif mode == "search":
    print("fourteen digits:", outcome(fourteen_digits_are_read_as_typed_or_rejected))
    print("usual form:", outcome(the_usual_form_is_read_as_typed))
    try:
        smallest = find(MINUTES, lambda minute: label(minute) == "misread", settings=FOR_THE_BOOK, random=Random(0))
        print("smallest misread:", typed(smallest))
    except NoSuchExample:
        print("smallest misread: none")
elif mode in ("strings", "parse"):
    reader = isoparse if mode == "strings" else parse
    with open(sys.argv[2], encoding="utf-8") as handle:
        for text in handle.read().splitlines():
            print(f"{text}\t{read(text, reader)}")
else:
    raise SystemExit(f"unknown mode: {mode}")
