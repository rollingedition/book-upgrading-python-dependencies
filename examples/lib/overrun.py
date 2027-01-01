"""Fits of the overrun model on two XGBoost releases, each run in its own environment, in batches.

The model is examples/case/overrun_model.py: its functions make the visits and do the fits, and this module only
builds one environment per release (xgboost-cpu from the shipped wheel, numpy and scipy lent from the runtime) and
sends each batch of runs to its environment in one process. Forty fits cost two processes, not forty.

A run is (release, data seed, training seed, overrides). Overrides replace parameters for an experiment, as the
model's own --set option does; the company's model passes none. A fit gives the raw scores (float32 values, held as
float64, which holds them exactly), the labels, the top 100 visit numbers, and the gap between the 100th and the
101st score.

Ties in the top 100 go to the visit with the lower number: the list is a stable sort on minus the score. The gap
says how near a tie at rank 100 is; a gap of about 1e-7 would be within what another processor's last digits move.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from lib import envs

RELEASES = ("3.4.1", "3.5.0")
DATA_SEEDS = (11, 23, 37)
MAIN_DATA_SEED = 11
TRAIN_SEEDS = tuple(range(10))
NEW_DEFAULT_ON_OLD = {"max_cat_to_onehot": 4294967295}  # forces 3.4.1 to the new default (measured in the probe)
RECIPE = {"max_cat_to_onehot": 4}                       # the setting tried on 3.5.0 to restore the old way

# Runs in the environment, once per batch. The release check stops a wrong environment from answering.
DRIVER = """
import json
import sys

import lib  # first: the threads and seeds, as in every example
import xgboost
from case.overrun_model import fit, log_loss, top_list

answers = []
for request in json.loads(sys.argv[1]):
    result = fit(train_seed=request["train"], data_seed=request["data"], overrides=request["overrides"])
    top, gap = top_list(result["scores"])
    answers.append({
        "version": xgboost.__version__,
        "scores": [float(s) for s in result["scores"]],
        "labels": [int(v) for v in result["labels"]],
        "top": [int(i) for i in top],
        "gap": float(gap),
        "loss": log_loss(result["scores"], result["labels"]),
    })
print(json.dumps(answers))
"""


@dataclass(frozen=True)
class Run:
    release: str
    data: int
    train: int
    overrides: tuple = field(default=())


def run(release: str, data: int, train: int = 0, **overrides) -> Run:
    """One fit: the release, the data seed, the training seed, and any parameter changes as keyword arguments."""
    return Run(release, data, train, tuple(sorted(overrides.items())))


@dataclass
class Fit:
    release: str
    version: str
    scores: np.ndarray
    labels: np.ndarray
    top: list
    gap: float
    loss: float


class Models:
    """One environment per release, built offline under ROOT when the object is made."""

    def __init__(self, root: Path):
        self.python = {}
        for release in RELEASES:
            python = envs.build_env(f"xgboost-{release}", {"xgboost-cpu": release}, root)
            envs.lend_runtime(python, ["numpy", "scipy"])
            self.python[release] = python

    def fits(self, runs: list) -> list:
        """Fit every run, one process per release. The fits come back in the order the runs were given."""
        answers = [None] * len(runs)
        for release, python in self.python.items():
            picked = [i for i, r in enumerate(runs) if r.release == release]
            if not picked:
                continue
            batch = [{"data": runs[i].data, "train": runs[i].train, "overrides": dict(runs[i].overrides)}
                     for i in picked]
            proc = envs.run_with_flags(python, [], ["-c", DRIVER, json.dumps(batch)], timeout=300)
            if proc.returncode != 0:
                raise RuntimeError(proc.stderr[-2000:])
            for i, raw in zip(picked, json.loads(proc.stdout)):
                if raw["version"] != release:
                    raise RuntimeError(f"environment for {release} runs XGBoost {raw['version']}")
                answers[i] = Fit(release, raw["version"], np.array(raw["scores"]), np.array(raw["labels"]), raw["top"],
                                 raw["gap"], raw["loss"])
        return answers


def changed(a: Fit, b: Fit) -> int:
    """Visits on a's top 100 that are not on b's. Both lists hold 100 visits, so this is how many changed."""
    return len(set(a.top) - set(b.top))


def only_on(a: Fit, b: Fit) -> list:
    """The visit numbers on a's top 100 that are not on b's, in ascending order."""
    return sorted(set(a.top) - set(b.top))


def differing_rows(a: Fit, b: Fit) -> int:
    """Rows whose scores differ when printed to four decimals: the precision the book prints."""
    return sum(f"{x:.4f}" != f"{y:.4f}" for x, y in zip(a.scores, b.scores))


def identical(a: Fit, b: Fit) -> bool:
    """True when the raw scores are bit-identical, not only equal to four decimals."""
    return bool(np.array_equal(a.scores, b.scores))


def overruns(fit: Fit) -> int:
    """True overruns among the 100 visits on the list."""
    return int(fit.labels[fit.top].sum())
