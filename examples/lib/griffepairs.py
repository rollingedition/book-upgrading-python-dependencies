"""Measure griffe's breakages for a list of release pairs, count the planner's changed lines for the pairs it can run,
print both, and draw them. Used by examples/griffe-on-every-pair.py.

A pair is (old wheel, new wheel, label, the planner's environment for the new release alone, or None). Each wheel is
unpacked from examples/data/wheels/ and read statically by griffe: nothing is imported.
"""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import tempfile

from lib import checks, planlines
from lib.figures import ACCENT, INK, MUTED, new_figure, save

HEADER = [
    "A count is griffe's breakages: one for each change it reports, its kind printed under the pair. A public",
    "object removed, a base class removed, a public object pointing at another kind, or a parameter removed,",
    "moved, made required or given another default. Added objects are not counted; a count is not a number of calls.",
]
ENVIRONMENTS = ["old", "h111", "o-phone", "o-sqlglot-36", "o-cache"]   # the planner's runs the pairs above use


def breakages(pair: tuple) -> list:
    """griffe's breakages for one pair of wheels, unpacked into a folder that is removed afterwards."""
    with tempfile.TemporaryDirectory() as tmp:
        old = checks.unpack_wheel(pair[0], Path(tmp) / "old")
        new = checks.unpack_wheel(pair[1], Path(tmp) / "new")
        return checks.griffe_breakages(old, new)


def measure(pairs: list) -> list:
    """griffe's breakages for every pair, in the order given. Three worker processes: the phonenumbers pair alone
    takes about as long as the rest together."""
    with ProcessPoolExecutor(max_workers=3) as pool:
        return list(pool.map(breakages, [(old, new) for old, new, _, _ in pairs]))


def plan_changes(pairs: list) -> dict:
    """For each pair with a planner environment: (changed lines, lines in the old plan). Others are absent."""
    with tempfile.TemporaryDirectory() as root:
        plans = planlines.run_plans(ENVIRONMENTS, Path(root))
    return {label: (len(planlines.changed(plans["old"], plans[env])), len(plans["old"]))
            for _, _, label, env in pairs if env is not None}


def show(pairs: list, found: list, changes: dict) -> None:
    """Print the header, then each pair's count by kind, its first name and its changed lines in the plan."""
    for line in HEADER:
        print(line)
    for (_, _, label, env), names in zip(pairs, found):
        kinds = Counter(name.rsplit(": ", 1)[1] for name in names)
        print(f"{label}: {len(names)} breakages")
        for kind, count in sorted(kinds.items()):
            print(f"  {label}, {kind}: {count}")
        print(f"  {label}, first: {names[0]}")
        if env is None:
            print(f"  {label}, changed lines in the plan: not run (no environment for this move alone)")
        else:
            lines, total = changes[label]
            print(f"  {label}, changed lines in the plan, of {total}: {lines}")


def draw(pairs: list, found: list, changes: dict) -> None:
    """Save the figure: each pair with a planner run, its breakages across (log scale), its changed lines up."""
    fig, ax = new_figure(height=3.3)
    for (_, _, label, env), names in zip(pairs, found):
        if env is None:
            continue
        count, (lines, _) = len(names), changes[label]
        ax.scatter(count, lines, marker="s", s=52, color=ACCENT, zorder=3)
        if count > 100:
            ax.annotate(label, (count, lines), xytext=(0, 9), textcoords="offset points", ha="center", color=INK)
        else:
            ax.annotate(label, (count, lines), xytext=(9, 0), textcoords="offset points", va="center", color=INK)
    ax.set_xscale("log")
    ax.set_xlim(1, 10000)
    ax.set_ylim(-0.5, 2.5)
    ax.set_yticks([0, 1, 2])
    ax.set_xlabel("griffe's breakages for the pair (log scale)", color=MUTED)
    ax.set_ylabel("changed lines in the plan", color=MUTED)
    ax.grid(axis="y", visible=False)
    save(fig, "griffe-count-against-changed-lines")
