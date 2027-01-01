"""The company's overrun model on synthetic visits, for the XGBoost comparison in chapter 7.

Run from the examples folder, inside an environment with xgboost-cpu 3.4.1 or 3.5.0:

    python -m case.overrun_model --train-seed 0
    python -m case.overrun_model --train-seed 0 --set max_cat_to_onehot=4

It prints one JSON object for the release it runs on. Nothing else is printed. Nothing reads the clock, and
the output does not change with the hash seed (checked with 0 and 1) or the thread count (1, 2 and 4, checked
on both releases).

The visits are invented. Each row is a site visit with one categorical column (the lift model's code,
12 levels), four numeric columns, and an overrun label drawn from a logistic model, so the label has real
noise: a visit whose true chance is 0.7 still comes out clean one time in three. The model is trained on
the first 80% of rows and scored on the last 20%. The "top 100" list is the 100 scored visits most likely to overrun,
which is the list the company sends a second engineer to.
"""

import argparse
import json

import lib  # first: fixes the thread counts and seeds before xgboost loads (see examples/lib/__init__.py)
import numpy as np
import xgboost as xgb

# Generator settings, fixed before any release was compared. Changing them changes the chapter's numbers.
N_VISITS = 4000
N_LEVELS = 12  # levels of the lift model's categorical code
N_NUMERIC = 4
MAIN_DATA_SEED = 11
TOP_K = 100

# The company's configuration: one for the whole chapter. Subsampling is what makes the training seed matter.
BASE_PARAMS = {
    "objective": "binary:logistic",
    "tree_method": "hist",
    "max_depth": 4,
    "eta": 0.3,
    "max_bin": 256,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "device": "cpu",
    "nthread": lib.THREADS,  # the thread count changes nothing here, but it is fixed anyway
}
ROUNDS = 100


def make_visits(data_seed):
    """Return (X, y) for the synthetic visits. Draw order is fixed, so the same seed gives the same table.

    X has the categorical lift code in column 0, then the numeric columns. The label is a Bernoulli draw
    from the logistic probability, so the noise is part of the data, not an error in it.
    """
    rng = np.random.default_rng(data_seed)
    lift = rng.integers(0, N_LEVELS, N_VISITS)
    numeric = rng.normal(size=(N_VISITS, N_NUMERIC))
    # Each lift level moves the overrun risk by its own amount; the numeric columns add a smaller, mixed effect.
    level_effect = rng.normal(0.0, 0.8, N_LEVELS)
    logit = (
        -0.6
        + level_effect[lift]
        + 0.5 * numeric[:, 0]
        - 0.4 * numeric[:, 1] * (numeric[:, 2] > 0)
        + 0.2 * numeric[:, 3]
    )
    probability = 1.0 / (1.0 + np.exp(-logit))
    y = (rng.random(N_VISITS) < probability).astype(np.float32)
    X = np.column_stack([lift.astype(np.float32), numeric.astype(np.float32)])
    return X, y


def parse_overrides(pairs):
    """Turn ["key=value", ...] into a dict. Values with a dot are floats, the rest are ints.

    Used only for the experiments in the chapter (for example max_cat_to_onehot=4). The company's model
    passes no overrides.
    """
    overrides = {}
    for pair in pairs:
        key, value = pair.split("=", 1)
        overrides[key] = float(value) if "." in value else int(value)
    return overrides


def fit(train_seed=0, data_seed=MAIN_DATA_SEED, overrides=None):
    """Train on the first 80% of visits and score the rest. Return the test scores and labels.

    train_seed changes the subsampling and column sampling inside XGBoost. data_seed changes the visits
    themselves. Overrides replace entries of BASE_PARAMS for an experiment, never for the company's model.
    """
    X, y = make_visits(data_seed)
    cut = int(N_VISITS * 0.8)
    params = dict(BASE_PARAMS, seed=train_seed)
    params.update(overrides or {})
    feature_types = ["c"] + ["q"] * N_NUMERIC
    dtrain = xgb.DMatrix(X[:cut], label=y[:cut], feature_types=feature_types, enable_categorical=True)
    dtest = xgb.DMatrix(X[cut:], feature_types=feature_types, enable_categorical=True)
    booster = xgb.train(params, dtrain, num_boost_round=ROUNDS)
    return {"scores": booster.predict(dtest), "labels": y[cut:]}


def log_loss(scores, labels):
    """Mean log loss. The scores are clipped so a score of exactly 0 or 1 cannot give infinity."""
    p = np.clip(scores.astype(np.float64), 1e-15, 1 - 1e-15)
    return float(-np.mean(labels * np.log(p) + (1 - labels) * np.log(1 - p)))


def top_list(scores):
    """Return the indices of the TOP_K highest scores, highest first, and the gap after the cut.

    A stable sort breaks ties by row order, so the list is the same on every run. The gap is the score of
    the 100th visit minus the 101st: if it is tiny, another processor's last digits could swap the two.
    """
    order = np.argsort(-scores, kind="stable")
    top = order[:TOP_K]
    gap = float(scores[order[TOP_K - 1]] - scores[order[TOP_K]])
    return top, gap


def summarise(train_seed, data_seed, overrides):
    """Run one fit and collect what the chapter reports, in plain types so json can print it."""
    result = fit(train_seed=train_seed, data_seed=data_seed, overrides=overrides)
    scores, labels = result["scores"], result["labels"]
    top, gap = top_list(scores)
    return {
        "xgboost": xgb.__version__,
        "data_seed": data_seed,
        "train_seed": train_seed,
        "overrides": overrides,
        "loss": round(log_loss(scores, labels), 4),
        "top100": [int(i) for i in top],
        "top100_overruns": int(labels[top].sum()),
        "gap_100_101": round(gap, 8),
        "scores_4dp": [f"{s:.4f}" for s in scores.astype(np.float64)],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--train-seed", type=int, default=0)
    parser.add_argument("--data-seed", type=int, default=MAIN_DATA_SEED)
    parser.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    args = parser.parse_args(argv)
    report = summarise(args.train_seed, args.data_seed, parse_overrides(args.set))
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
