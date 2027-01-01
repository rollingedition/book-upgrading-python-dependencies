"""The rollout by country: the plan of a step, made by two environments, and the figure of each site at each step."""
from __future__ import annotations

import csv
from pathlib import Path

from lib import envs, gate, planlines
from lib.figures import ACCENT, INK, MUTED, new_figure, save

SITES_FILE = envs.EXAMPLES / "case" / "sites.csv"
with SITES_FILE.open(newline="", encoding="utf-8") as handle:
    SITES = list(csv.DictReader(handle))


def step_plan(old: Path, new: Path, switched: list[str], root: Path) -> list[str]:
    """One plan from two runs: the SWITCHED countries' sites on the new environment, the others on the old one.

    The sites file is split by country, each part is planned by its own environment, and the visits are put back in
    the file's order. Each run also prints the quarter's report. The two must be equal, and one is kept.
    """
    visits: dict[str, list[str]] = {site["site"]: [] for site in SITES}
    reports = []
    for python, moved in ((old, False), (new, True)):
        rows = [site for site in SITES if (site["country"] in switched) == moved]
        if not rows:
            continue
        part = root / "part.csv"
        with part.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(SITES[0]))
            writer.writeheader()
            writer.writerows(rows)
        for name, line in planlines.label_lines(gate.planner_lines(python, gate.COMPANY_DAYS, part)):
            if name == "report":
                reports.append(line)
            else:
                visits[line.split()[0]].append(line)
    if len(set(reports)) != 1:
        raise ValueError("the two environments print different reports")
    return [*(line for lines in visits.values() for line in lines), reports[0]]


def sites_in(country: str) -> list[str]:
    """The names of one country's sites, in the file's order."""
    return [site["site"] for site in SITES if site["country"] == country]


def draw_steps(steps: list[str], switched: list[list[str]], changed_sites: set[str], waiting: int,
               notes: dict[str, str], figure: str) -> None:
    """Draw each site (row) before any step and at each step (columns), and save examples/figures/FIGURE.svg.

    SWITCHED holds each step's sites. The last WAITING steps haven't run: their sites stay on the old pins, and a
    hollow square marks one whose lines the step would change.
    """
    sites, done = [site["site"] for site in SITES], len(switched) - waiting
    fig, ax = new_figure(height=3.0)
    for row, site in enumerate(sites):
        for col in range(len(steps)):                    # column 0 is before any step
            state = "new" if any(site in switched[k] for k in range(min(col, done))) else "old"
            if col and site in switched[col - 1] and site in changed_sites:
                ax.scatter(col, row, marker="s", s=110, zorder=3, facecolors=INK if state == "new" else "none",
                           edgecolors=INK, linewidths=1.6)
            else:
                ax.scatter(col, row, marker="o", s=46, zorder=4, color=ACCENT if state == "new" else "none",
                           edgecolor=ACCENT if state == "new" else MUTED)
            ax.text(col + 0.16, row, state, color=INK if state == "new" else MUTED, fontsize=8, va="center")
    ax.set_yticks(range(len(sites)), [f"{s} ({notes[s]})" if s in notes else s for s in sites], color=INK, fontsize=9)
    ax.set_xticks(range(len(steps)), [step.replace(" (", "\n(").replace("New York", "New\nYork") for step in steps],
                  color=INK, fontsize=9)
    ax.set_xlim(-0.5, len(steps) - 0.3)
    ax.set_ylim(len(sites) - 0.5, -0.5)
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_title("Filled circle: new pins. Hollow circle: old pins.\n"
                 "Hollow square: still on old pins; switching would change a line.", fontsize=8, color=INK, loc="left")
    save(fig, figure)
