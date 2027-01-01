"""Compare two runs of the same code: the lines that differ, and the inputs on which two functions disagree.

The two runs usually come from two environments (one per release set). Neither needs to be importable in the
other's environment: pass in the results, or a wrapper that reads results another run saved.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable
from itertools import zip_longest


def changed_lines(old: list[str], new: list[str]) -> list[tuple[int, str, str]]:
    """Each position where the two outputs differ, as (position, old line, new line).

    A missing line counts as an empty string, so a line added at the end shows up as a change.
    Positions are counted from 1, as a reader counts lines.
    """
    return [(i, a, b) for i, (a, b) in enumerate(zip_longest(old, new, fillvalue=""), 1) if a != b]


def disagree(a: Callable, b: Callable, inputs: Iterable) -> list[tuple]:
    """Every input on which a and b return different values, as (input, a's value, b's value), in input order."""
    found = []
    for item in inputs:
        left, right = a(item), b(item)
        if left != right:
            found.append((item, left, right))
    return found


def heard_line(stderr: str) -> str:
    """The last warning or error a run printed, as its text alone: a path or a source line in front of it is left out.

    A default run prints "path:line: DeprecationWarning: text" and then the source line; a traceback ends with
    "TypeError: text". Either way this returns "DeprecationWarning: text" or "TypeError: text", or "nothing printed".
    """
    import re

    for line in reversed(stderr.splitlines()):
        found = re.search(r"(\w+(?:Warning|Error): .*)$", line)
        if found:
            return found.group(1)
    return "nothing printed"
