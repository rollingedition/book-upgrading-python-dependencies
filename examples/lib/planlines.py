"""Name each line of the plan, so that two runs can be compared line by line and a changed line can be traced to a package.

A visit is named by its site and its place among that site's visits: "Hafen 2" is Hafen's second visit of the quarter.
The report's SQL, the plan's last line, is named "report". A visit that a release adds or removes changes
the names, and changed() counts it; compare.changed_lines is the plain comparison by position.
"""
from __future__ import annotations

from pathlib import Path

from lib import envs
from lib.figures import ACCENT, INK, MUTED, new_figure, save


def run_plans(names: list[str], root: Path) -> dict[str, list[str]]:
    """Build each named environment from its pins, run the planner in it, and return each plan's lines by name."""
    plans = {}
    for name in names:
        result = envs.run_in_env(envs.build_env(name, envs.PINS[name], root), "case/planner.py")
        assert result.returncode == 0, result.stderr
        plans[name] = result.stdout.splitlines()
    return plans


def causes(plan: list[str], changes: dict[str, list[tuple[str, str, str]]]) -> dict[str, list[str]]:
    """For each changed line of the plan, in plan order, the packages whose move alone changes it.
    changes maps each package to the changed() lines it changes alone."""
    found: dict[str, list[str]] = {}
    for package, moved in changes.items():
        for name, _, _ in moved:
            found.setdefault(name, []).append(package)
    return {name: found[name] for name, _ in label_lines(plan) if name in found}


def draw_causes(causes_by_line: dict[str, list[str]], columns: dict[str, str], figure: str) -> None:
    """Draw the changed lines (rows) against the packages (columns): a filled square where the package alone changes
    the line, a dot where it doesn't. Saved as examples/figures/FIGURE.svg."""
    rows, cols = list(causes_by_line), list(columns)
    fig, ax = new_figure(height=3.2)
    for row, name in enumerate(rows):
        for col, package in enumerate(cols):
            if package in causes_by_line[name]:
                ax.scatter(col, row, marker="s", s=110, color=ACCENT, zorder=3)
            else:
                ax.scatter(col, row, marker="o", s=18, color=MUTED, zorder=2)
    ax.set_yticks(range(len(rows)), rows, color=INK, fontsize=10)
    ax.set_xticks(range(len(cols)), [columns[c] for c in cols], color=INK, fontsize=9)
    ax.set_xlim(-0.6, len(cols) - 0.4)
    ax.set_ylim(len(rows) - 0.5, -0.5)
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_title("Square: the line changed when this package moved alone. Dot: it didn't.", fontsize=9, color=INK,
                 loc="left")
    save(fig, figure)


def label_lines(lines: list[str]) -> list[tuple[str, str]]:
    """Each plan line with its name, in plan order, as (name, line)."""
    seen: dict[str, int] = {}
    labelled = []
    for line in lines:
        if line.startswith("SELECT"):
            labelled.append(("report", line))
            continue
        site = line.split()[0]
        seen[site] = seen.get(site, 0) + 1
        labelled.append((f"{site} {seen[site]}", line))
    return labelled


def changed(old: list[str], new: list[str]) -> list[tuple[str, str, str]]:
    """The lines that differ between two runs, as (name, old line, new line), in plan order.

    A name that only one run has counts as changed, with an empty line for the other. Two plans that hold the same
    named lines and still differ (in their order, or a second report line) give one entry, "the plan's order".
    """
    old_by_name, new_by_name = dict(label_lines(old)), dict(label_lines(new))
    names = [*old_by_name, *(name for name in new_by_name if name not in old_by_name)]
    found = [(name, old_by_name.get(name, ""), new_by_name.get(name, "")) for name in names
             if old_by_name.get(name) != new_by_name.get(name)]
    return found if found or old == new else [("the plan's order", "", "")]
