"""Placebo test for the ``league_shape`` idea (18 Dec 2026): is the gain the league's own shape?

Research only. Uses the rows cached by ``v51_bench_shapes.py --cache``. Every league's average
shape (score ratios to 2-0) is handed to another league at random, the weight is refitted on
BUILD days and the gain over V51 is measured on UNSEEN days, exactly as for the real idea. The
share of shuffles that do at least as well is the p-value; the share whose 95% day range is
above zero shows how often that range alone would pass a method that knows nothing.

Run: ``python research/auto/v51_shape_placebo.py ROWS.pkl OUT.json [shuffles]``
"""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import v51_bench_shapes as Z  # noqa: E402
import v51_model as M  # noqa: E402
import v51_research as R  # noqa: E402

SEED = 1812


def load(path):
    global ROWS, SPLIT, BASE_NAMES, SHAPE, BASE, LEAGUES
    Z.extend_model()
    ROWS = pickle.loads(Path(path).read_bytes())
    days = sorted({r["day"] for r in ROWS})
    SPLIT = days[int(len(days) * R.TRAIN_SHARE)]
    live = json.loads((Z.ROOT / "data/v47_pro_five/v51/weights.json").read_text())
    BASE_NAMES = [n for g in live["validated_sources"] for n in M.GROUPS[g]]
    by = defaultdict(list)
    for r in ROWS:
        if r["comps"]["league_shape"] is not None:
            by[r["league_id"]].append(ratio(r))
    SHAPE = {k: np.mean(v, axis=0) for k, v in by.items()}
    LEAGUES = sorted(SHAPE)
    BASE = M.fit([r for r in ROWS if r["day"] < SPLIT], active=BASE_NAMES)["params"]


def ratio(r):
    q = r["comps"]["league_shape"] / r["market"]
    return q / q[2, 0]


def measure(shape_of):
    """``shape_of``: row -> ratios to multiply the market by (None = the real component)."""
    rows = []
    for r in ROWS:
        c = dict(r["comps"])
        if c["league_shape"] is not None and shape_of is not None:
            m = r["market"] * shape_of(r)
            c["league_shape"] = m / m.sum()
        rows.append(dict(r, comps=c))
    p = M.fit([r for r in rows if r["day"] < SPLIT], active=BASE_NAMES + ["w_league_shape"])["params"]
    g = M.day_block_gain([r for r in rows if r["day"] >= SPLIT], p, BASE)
    return {"weight": p["w_league_shape"], "mean": g["mean"], "low_95": g["low_95"], "high_95": g["high_95"]}


def shuffle(i):
    order = np.random.default_rng([SEED, i]).permutation(len(LEAGUES))
    other = {a: LEAGUES[j] for a, j in zip(LEAGUES, order)}
    return measure(lambda r: SHAPE[other[r["league_id"]]])


def main():
    path, out = sys.argv[1], sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 100
    load(path)
    average = np.mean([SHAPE[k] for k in LEAGUES], axis=0)
    rep = {"leagues": len(LEAGUES), "real": measure(None),
           "same_average_shape_for_every_league": measure(lambda r: average),
           "own_shape_relative_to_average": measure(lambda r: ratio(r) / average)}
    with ProcessPoolExecutor(2, initializer=load, initargs=(path,)) as pool:
        got = list(pool.map(shuffle, range(n)))
    means = np.array([g["mean"] for g in got])
    rep["placebo"] = {"shuffles": n, "mean_gain": round(float(means.mean()), 5), "max_gain": float(means.max()),
                      "at_least_as_good_as_real": int((means >= rep["real"]["mean"]).sum()),
                      "p_value": round((1 + int((means >= rep["real"]["mean"]).sum())) / (n + 1), 4),
                      "range_above_zero": int(sum(g["low_95"] > 0 for g in got))}
    Path(out).write_text(json.dumps(rep, indent=1) + "\n")
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
