"""Read the planner's visit lines back into their fields, so an example can compare two plans field by field.

The planner writes each visit as fixed columns, the local and UTC times and the contact, and a moved visit ends in
"moved". The report's SQL line is not a visit: parse_visit returns None for it.
"""
from __future__ import annotations

import re

from lib.figures import ACCENT, INK, MUTED, new_figure

FIELDS = ("site", "date", "local", "utc", "contact", "moved")
GRID = FIELDS[1:]   # the site names each row, so a grid's columns are the other fields
VISIT = re.compile(
    r"(?P<site>\S+)\s+(?P<date>\d{4}-\d\d-\d\d) (?P<local>\d\d:\d\d) +\S+\s+utc (?P<utc>\d{4}-\d\d-\d\d \d\d:\d\d)"
    r"\s+(?P<contact>.+?)(?P<moved> moved)?$"
)


def parse_visit(line: str) -> dict | None:
    """The fields of one visit line, with moved as "moved" or "", or None when the line is not a visit."""
    match = VISIT.match(line)
    if match is None:
        return None
    fields = match.groupdict()
    fields["moved"] = "moved" if fields["moved"] else ""
    return {name: fields[name] for name in FIELDS}


def visit_grid(old: list[str], new: list[str]) -> tuple[list[str], list[list[bool]]]:
    """Pair the visits of two plans line by line. Returns each visit's row label (its site and the old pins' date) and,
    for each visit, whether each field in GRID differs between the two plans. The report's SQL line is left out."""
    labels, cells = [], []
    for before, after in zip(old, new):
        a, b = parse_visit(before), parse_visit(after)
        if a is None:
            continue
        labels.append(f"{a['site']} {a['date']}")
        cells.append([a[name] != b[name] for name in GRID])
    return labels, cells


def draw_grid(labels: list[str], cells: list[list[bool]]):
    """Draw visit_grid's cells: one row per visit, one column per field in GRID. A changed cell is a large square in
    the accent; an unchanged one is a small dot in muted ink, so the squares stand out in both light and dark pages."""
    fig, ax = new_figure(height=4.2)
    for row, flags in enumerate(cells):
        for column, differs in enumerate(flags):
            if differs:
                ax.scatter(column, row, s=90, marker="s", color=ACCENT, zorder=3)
            else:
                ax.scatter(column, row, s=16, marker="o", color=MUTED, zorder=2)
    ax.set_xticks(range(len(GRID)), GRID)
    ax.set_yticks(range(len(labels)), labels)
    ax.invert_yaxis()
    ax.set_xlim(-0.5, len(GRID) - 0.5)
    ax.grid(False)
    ax.set_title("Square: this field differs between the old and new plans. Dot: it doesn't.", fontsize=9, color=INK,
                 loc="left")
    return fig
