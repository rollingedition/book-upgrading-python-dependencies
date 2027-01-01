"""Typed visit times as each release reads them: one day's 1,440 minutes, the runs that read them in an environment, and
the figure that shows where each release misreads. The reader itself is case/typed_times.py, run in each environment.
"""
from __future__ import annotations

import random
from pathlib import Path

from lib import envs
from lib.figures import ACCENT, INK, MUTED, new_figure, save

# Each minute as fourteen digits, as the bad row was typed: without the T that every row of the sites file has.
MINUTES = [f"20270315{m // 60:02d}{m % 60:02d}00" for m in range(1440)]
TYPED = {t: f"{t[:4]}-{t[4:6]}-{t[6:8]}T{t[8:10]}:{t[10:12]}:00" for t in MINUTES}   # a correct reading's value
KINDS = {"typed": "read as typed", "misread": "misread", "rejected": "rejected"}


def generated_dates(count: int = 5000, seed: int = 20261231) -> list[str]:
    """Made-up 14-digit dates in 2027, with the month, hour, minute and second drawn from their full range and the
    day from 1 to 28."""
    rng = random.Random(seed)
    return [
        f"2027{rng.randint(1, 12):02d}{rng.randint(1, 28):02d}{rng.randint(0, 23):02d}{rng.randint(0, 59):02d}"
        f"{rng.randint(0, 59):02d}"
        for _ in range(count)
    ]


def read_in(python: Path, mode: str, texts: list[str], path: Path) -> list[list[str]]:
    """Run the reader in one environment on TEXTS, one per line of PATH; returns each reading's fields, in order.

    A reading is [typed text, value] for the strings modes, and [minute, typed text, kind, value] for minutes.
    """
    path.write_text("\n".join(texts) + "\n", encoding="utf-8")
    result = envs.run_in_env(python, "case/typed_times.py", [mode] + ([str(path)] if path else []))
    assert result.returncode == 0, result.stderr
    return [line.split("\t") for line in result.stdout.splitlines()]


def minute_rows(python: Path) -> list[list[str]]:
    """One row per minute of the day: minute, typed text, kind (typed, misread or rejected) and the reader's value."""
    result = envs.run_in_env(python, "case/typed_times.py", ["minutes"])
    assert result.returncode == 0, result.stderr
    return [line.split("\t") for line in result.stdout.splitlines()]


def runs(minutes: list[int]) -> list[tuple[int, int]]:
    """The stretches of neighbouring minutes, each as its first and last, cut at the end of every hour."""
    out: list[tuple[int, int]] = []
    for m in minutes:
        if out and m == out[-1][1] + 1 and m % 60:
            out[-1] = (out[-1][0], m)
        else:
            out.append((m, m))
    return out


def draw_misreads(rows: dict[str, list[list[str]]], titles: dict[str, str]) -> None:
    """One panel per release: the day's hours down the side and its minutes across. A misread is a filled square, a
    typed time a dot, and a stretch of rejected minutes a thin line, so the three read apart without colour. Saves
    misread-minutes-by-release."""
    marks = {"typed": ("o", INK, 22), "misread": ("s", ACCENT, 26)}
    fig, axes = new_figure(rows=len(rows), height=5.6)
    for ax, name in zip(axes, rows):
        kinds = {kind: [int(row[0]) for row in rows[name] if row[2] == kind] for kind in KINDS}
        for kind, (marker, colour, size) in marks.items():
            ax.scatter([m % 60 for m in kinds[kind]], [m // 60 for m in kinds[kind]], marker=marker, color=colour,
                       s=size, linewidths=0)
        stretches = runs(kinds["rejected"])
        ax.hlines([a // 60 for a, _ in stretches], [a % 60 - 0.3 for a, _ in stretches],
                  [b % 60 + 0.3 for _, b in stretches], color=MUTED, linewidth=0.9)
        ax.set_title(titles[name], loc="left", fontsize=10)
        ax.set_ylim(23.6, -0.6)
        ax.set_yticks(range(0, 24, 3))
        ax.set_xticks(range(0, 60, 10))
        ax.set_ylabel("hour")
        ax.grid(False)
    axes[-1].set_xlabel("minute of the hour, 2027-03-15")
    handles = [axes[0].scatter([], [], marker=m, color=c, s=s, linewidths=0) for m, c, s in marks.values()]
    handles.append(axes[0].plot([], [], color=MUTED, linewidth=0.9, linestyle="-")[0])
    fig.legend(handles, list(KINDS.values()), loc="outside lower center", ncol=3)
    save(fig, "misread-minutes-by-release")
