"""Counts over the update record (examples/data/record/updates.csv), as chapter 2 reads them.

A row is one pin move that reached a book's main branch. A release is counted once, by (package, version), across
every book that moved to it. Its jump is the smallest one any book made to reach it, ranked patch < minor < major <
other. Where two rows reach one release with different jumps, the smallest rank is kept; on a tie, the first row in the
file is kept. `chosen_rows` returns those rows, so an example can print which book's row it took.

Standard library only.
"""
import csv
import math
from collections import Counter
from pathlib import Path

JUMP_RANK = {"patch": 0, "minor": 1, "major": 2, "other": 3}
Z95 = 1.959963984540054


def load_updates(path: Path) -> list:
    """Every row of updates.csv, as a dict of strings."""
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def chosen_rows(rows: list) -> dict:
    """(package, to_version) -> the row that counts for that release: the smallest jump, else the first in file order."""
    chosen = {}
    for row in rows:
        key = (row["package"], row["to_version"])
        best = chosen.get(key)
        if best is None or JUMP_RANK[row["jump"]] < JUMP_RANK[best["jump"]]:
            chosen[key] = row
    return chosen


def release_table(rows: list) -> dict:
    """For each jump, how many releases were counted, and how many had a library-caused change of two kinds.

    Returns {jump: Counter} in rank order, with the keys:
      releases          releases whose chosen row has this jump
      output_changed    releases with a row where changed_outputs is "yes" and cause is "library"
      example_changed   releases with a row where changed_code or changed_outputs is "yes" and cause is "library"
    Chapter 2's table reads `example_changed`: releases that changed an example's code or its output.
    """
    chosen = chosen_rows(rows)
    output_changed, example_changed = set(), set()
    for row in rows:
        if row["cause"] != "library":
            continue
        key = (row["package"], row["to_version"])
        if row["changed_outputs"] == "yes":
            output_changed.add(key)
        if row["changed_outputs"] == "yes" or row["changed_code"] == "yes":
            example_changed.add(key)
    table = {jump: Counter() for jump in sorted(JUMP_RANK, key=JUMP_RANK.get)}
    for key, row in chosen.items():
        table[row["jump"]]["releases"] += 1
        if key in output_changed:
            table[row["jump"]]["output_changed"] += 1
        if key in example_changed:
            table[row["jump"]]["example_changed"] += 1
    return table


def wilson(k: int, n: int) -> tuple:
    """The 95% Wilson score interval for k successes in n trials, as fractions (lower, upper).

    Counts below 100 carry this interval in the text; it stays inside 0 and 1 where a normal interval would not.
    """
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    denom = 1 + Z95 ** 2 / n
    centre = (p + Z95 ** 2 / (2 * n)) / denom
    half = Z95 * math.sqrt(p * (1 - p) / n + Z95 ** 2 / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def changed_releases(rows: list, kind: str = "example") -> list:
    """(package, version) for each release with a library-caused change, sorted and without repeats.

    kind "output" counts changed_outputs only; kind "example" counts changed_code or changed_outputs.
    """
    out = set()
    for row in rows:
        if row["cause"] != "library":
            continue
        if row["changed_outputs"] == "yes" or (kind == "example" and row["changed_code"] == "yes"):
            out.add((row["package"], row["to_version"]))
    return sorted(out)


def changed_on_filed_jump(rows: list, jump: str) -> int:
    """How many releases filed under this jump changed an example in a book that reached them by a jump of that size.

    A release is filed under the smallest jump that any book made to it, which may not be the jump that changed something.
    """
    filed = chosen_rows(rows)
    return len({(row["package"], row["to_version"]) for row in rows
                if row["cause"] == "library" and "yes" in (row["changed_code"], row["changed_outputs"])
                and row["jump"] == jump == filed[row["package"], row["to_version"]]["jump"]})
