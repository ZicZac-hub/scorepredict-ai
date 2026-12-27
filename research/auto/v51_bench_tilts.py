"""Daily auto-research bench, 27 Dec 2026: two more ideas against the CURRENT V51.

Research only. It never touches a locked record, V49's rules, any sealed V56-V64 rule or
registration, or V51's / V52's live weights; it reads settled games and the local evidence
caches and writes a report.

Same data, split, fitting and ranges as ``v51_bench.py`` and the later benches, whose functions
are reused (the evidence rows come from ``v51_bench_beats.load_rows``, the same cache key):
settled games from ``v51_research.settled``, evidence as of 60 minutes before kickoff,
BUILD = the first 60% of Sydney days, UNSEEN = the rest.

"Current V51" = its live validated sources (``weights.json``) refitted on BUILD days with V51's own
``fit``. Both ideas are a LAYER on top of that grid: V51's weights stay as fitted, and only the
idea's own terms are fitted, on BUILD days, by maximum likelihood with V51's prior for its draw and
temperature terms (sd 0.3 pulling each term to zero, ``v51_model.DRAW_PRIOR_SD``) and V51's bounds
(a tilt within +-3, a temperature within +-0.5).

All settings below were fixed before the first run and were not tuned. The ideas come from the
owner's V51 brief (12 Dec 2026, "several exact-score models", "worldwide pair selection") and were
not yet in ``ideas.json``:

``zero_inflation``   several exact-score models. Zero-inflated score models give 0-0 its own extra
                     chance on top of a Poisson-type grid. Does V51 under-state 0-0? One tilt on the
                     0-0 cell that may depend on the game's goal level:
                     log q(0-0) += z0 + z1 x, x = market expected total goals minus its BUILD mean.
                     Control: the same two-term tilt on every draw (V51's ``c_draw`` is one term
                     with no goal-level part). If 0-0 is not special, the control does as well.
``goal_temperature`` several exact-score models / worldwide pair selection. V51's grid may be too
                     sharp or too flat in a way that depends on the goal level: low-scoring games
                     concentrate on few scores, so their five lines cover more. A temperature that
                     depends on x: log q -> (1 + t0 + t1 x) log q, renormalised (V51's ``c_temp`` is
                     t0 alone). Control: t0 alone. This changes which pair has the highest five-line
                     coverage, so the doubles replay is the pair-selection test.

Placebos, run only when the all-games UNSEEN range is above zero:
- ``zero_inflation``: the same model on each other cell with at least 5% average chance on BUILD
  days, to see how many cells "work" as well as 0-0;
- ``goal_temperature``: x shuffled between games of the same day, 100 times (keeps t0, breaks t1).

It also re-measures the earlier promising ideas with their FROZEN weights on later days only:
``league_shape`` (frozen 18 Dec), ``missing_regulars`` (frozen 19 Dec, only injury lists
received before the lock) and ``half_state`` (frozen 20 Dec).

Run: ``python research/auto/v51_bench_tilts.py [--cache PATH] [--out PATH]``
"""
from collections import defaultdict
from datetime import datetime, timezone
import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import v51_bench as B  # noqa: E402
import v51_bench_beats as BB  # noqa: E402
import v51_bench_depth as DE  # noqa: E402
import v51_bench_dynamics as DY  # noqa: E402
import v51_bench_pools as P  # noqa: E402
import v51_bench_shapes as SH  # noqa: E402
import v51_bench_squad as SQ  # noqa: E402
import v51_model as M  # noqa: E402
import v51_research as R  # noqa: E402
import v52_model as L  # noqa: E402

# ------------------------------------------------------------------ pre-specified settings
PRIOR_SD = M.DRAW_PRIOR_SD           # 0.3, V51's prior for its draw and temperature terms
TILT_BOUND, TEMP_BOUND = 3.0, 0.5    # V51's bounds for a tilt and for c_temp
MIN_FACTOR = 0.2                     # the temperature factor 1 + t0 + t1 x is kept at or above this
PLACEBO_REPS = 100
PLACEBO_MIN_CHANCE = 0.05            # zero_inflation placebo: other cells with this average chance or more
G = M.G
CELLS = G * G
ZERO = 0
DIAG = np.eye(G, dtype=bool).ravel()


# ------------------------------------------------------------------ the layer

def _total(r):
    h, a = M.expected_goals(np.asarray(r["market"], dtype=float) / np.sum(r["market"]))
    return h + a


def base_logs(rows, params):
    """Log of V51's normalised grid per game, shape (n, 121)."""
    out = np.empty((len(rows), CELLS))
    for i, r in enumerate(rows):
        g = R._grid(r, params)
        out[i] = np.log(np.maximum(g / g.sum(), 1e-15)).ravel()
    return out


def stack(rows, params, mean_total):
    return {"L0": base_logs(rows, params), "x": np.array([_total(r) for r in rows]) - mean_total,
            "cell": np.array([L.cell(r["actual"]) for r in rows]), "n": len(rows)}


def _logp(st, kind, p, mask=None, x=None):
    """Per-game log probability of the real score under the layer ``kind`` with terms ``p``."""
    L0 = st["L0"]
    x = st["x"] if x is None else x
    n = st["n"]
    if kind in ("zero", "draw", "cell"):
        a = p.get("a0", 0.0) + p.get("a1", 0.0) * x
        logq = L0 + a[:, None] * mask[None, :]
    elif kind in ("temp", "temp0"):
        f = np.maximum(1.0 + p.get("t0", 0.0) + p.get("t1", 0.0) * x, MIN_FACTOR)
        logq = f[:, None] * L0
    else:
        raise ValueError(kind)
    top = logq.max(axis=1, keepdims=True)
    logz = top[:, 0] + np.log(np.exp(logq - top).sum(axis=1))
    return logq[np.arange(n), st["cell"]] - logz


def _mask(kind, cell=None):
    if kind == "zero":
        m = np.zeros(CELLS)
        m[ZERO] = 1.0
        return m
    if kind == "draw":
        return DIAG.astype(float)
    if kind == "cell":
        m = np.zeros(CELLS)
        m[cell] = 1.0
        return m
    return None


TERMS = {"zero": ("a0", "a1"), "draw": ("a0", "a1"), "cell": ("a0", "a1"), "temp": ("t0", "t1"), "temp0": ("t0",)}


def fit_layer(st, kind, mask=None, x=None):
    from v49_dc_challenger import _nelder_mead
    names = TERMS[kind]
    bound = TEMP_BOUND if kind.startswith("temp") else TILT_BOUND

    def objective(v):
        p = dict(zip(names, v))
        bad = sum(max(0.0, abs(val) - bound) for val in p.values())
        if bad:
            return 10.0 + bad
        pen = sum(val * val for val in p.values()) / (2 * PRIOR_SD * PRIOR_SD * st["n"])
        return -float(_logp(st, kind, p, mask, x).mean()) + pen

    v = _nelder_mead(objective, [0.0] * len(names), step=0.1, iters=600)
    return {k: round(float(min(max(val, -bound), bound)), 6) for k, val in zip(names, v)}


def grid_fn(kind, p, params, mean_total, mask=None):
    """A function row -> layered grid, for the doubles replay and the score counts."""
    def g(r):
        base = R._grid(r, params)
        L0 = np.log(np.maximum(base / base.sum(), 1e-15)).ravel()
        x = _total(r) - mean_total
        if kind in ("zero", "draw", "cell"):
            logq = L0 + (p.get("a0", 0.0) + p.get("a1", 0.0) * x) * mask
        else:
            logq = max(1.0 + p.get("t0", 0.0) + p.get("t1", 0.0) * x, MIN_FACTOR) * L0
        q = np.exp(logq - logq.max())
        return (q / q.sum()).reshape(G, G)
    return g


def report(rows, diff):
    out = SH.block_range(rows, diff)
    out["game_low_95"], out["game_high_95"] = BB.game_range(diff)
    return out


def walk_forward(rows, base_names, kind, test_days, mask=None):
    """Each UNSEEN day: V51 and the layer refitted on every earlier day, scored on that day."""
    diffs = []
    for day in test_days:
        train = [r for r in rows if r["day"] < day]
        today = [r for r in rows if r["day"] == day]
        if not today or len(train) < M.MIN_ROWS:
            continue
        b = M.fit(train, active=base_names)["params"]
        mt = float(np.mean([_total(r) for r in train]))
        p = fit_layer(stack(train, b, mt), kind, mask)
        st = stack(today, b, mt)
        diffs.append(float((_logp(st, kind, p, mask) - _logp(st, kind, {}, mask)).mean()))
    if not diffs:
        return {"days": 0}
    rng = np.random.default_rng(7)
    boots = sorted(float(np.mean(rng.choice(diffs, len(diffs)))) for _ in range(2000))
    return {"days": len(diffs), "mean_daily_gain": round(float(np.mean(diffs)), 5),
            "low_95": round(boots[50], 5), "high_95": round(boots[1949], 5),
            "days_better": int(sum(d > 0 for d in diffs))}


def by_goal_level(rows, st, p, kind, mask=None):
    """The gain in the low, middle and high third of market total goals (thirds from these games)."""
    diff = _logp(st, kind, p, mask) - _logp(st, kind, {}, mask)
    cut = np.quantile(st["x"], [1 / 3, 2 / 3])
    out = {}
    for name, keep in (("low", st["x"] <= cut[0]), ("middle", (st["x"] > cut[0]) & (st["x"] <= cut[1])),
                       ("high", st["x"] > cut[1])):
        idx = np.where(keep)[0]
        out[name] = SH.block_range([rows[i] for i in idx], diff[idx])
    return out


def cell_counts(rows, grid, cells=((0, 0), (1, 0), (0, 1), (1, 1))):
    ps = np.array([grid(r) for r in rows])
    return {f"{h}-{a}": {"expected": round(float(ps[:, h, a].sum()), 1), "real": int(sum(tuple(r["actual"]) == (h, a)
                                                                                           for r in rows))}
            for h, a in cells}


def zero_by_goal_level(rows, st):
    """0-0: V51's expected count against the real count in each third of market total goals."""
    cut = np.quantile(st["x"], [1 / 3, 2 / 3])
    p00 = np.exp(st["L0"][:, ZERO])
    real = st["cell"] == ZERO
    out = {}
    for name, keep in (("low", st["x"] <= cut[0]), ("middle", (st["x"] > cut[0]) & (st["x"] <= cut[1])),
                       ("high", st["x"] > cut[1])):
        out[name] = {"games": int(keep.sum()), "expected": round(float(p00[keep].sum()), 1), "real": int(real[keep].sum())}
    return out


def cell_placebo(train_st, test_rows, test_st, real):
    """zero_inflation's model on every other cell with enough chance: how many do as well as 0-0?"""
    avg = np.exp(train_st["L0"]).mean(axis=0)
    cells = [c for c in range(CELLS) if c != ZERO and avg[c] >= PLACEBO_MIN_CHANCE]
    res = {}
    for c in cells:
        m = _mask("cell", c)
        p = fit_layer(train_st, "cell", m)
        rr = SH.block_range(test_rows, _logp(test_st, "cell", p, m) - _logp(test_st, "cell", {}, m))
        res[f"{c // G}-{c % G}"] = {"fit": p, "mean": rr["mean"], "low_95": rr["low_95"], "high_95": rr["high_95"]}
    return {"cells": res, "as_good_as_zero": int(sum(v["mean"] >= real["mean"] for v in res.values())),
            "with_range_above_zero": int(sum(v["low_95"] > 0 for v in res.values()))}


def temp_placebo(train_rows, train_st, test_rows, test_st, real, seed=27):
    """goal_temperature with x shuffled between games of the same day (BUILD and UNSEEN alike)."""
    rng = np.random.default_rng(seed)

    def shuffled(rows, x):
        by_day = defaultdict(list)
        for i, r in enumerate(rows):
            by_day[r["day"]].append(i)
        y = x.copy()
        for idx in by_day.values():
            y[idx] = x[rng.permutation(idx)]
        return y

    means, above = [], 0
    for _ in range(PLACEBO_REPS):
        xtr, xte = shuffled(train_rows, train_st["x"]), shuffled(test_rows, test_st["x"])
        p = fit_layer(train_st, "temp", x=xtr)
        g = SH.block_range(test_rows, _logp(test_st, "temp", p, x=xte) - _logp(test_st, "temp", {}, x=xte))
        means.append(g["mean"])
        above += g["low_95"] > 0
    return {"reps": PLACEBO_REPS, "real_mean": real["mean"], "shuffles_as_good": int(sum(m >= real["mean"] for m in means)),
            "p": round((1 + sum(m >= real["mean"] for m in means)) / (PLACEBO_REPS + 1), 4),
            "shuffles_with_range_above_zero": int(above), "shuffle_mean": round(float(np.mean(means)), 5)}


# ------------------------------------------------------------------ report

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache")
    ap.add_argument("--out")
    args = ap.parse_args()
    args.cache, args.out = (str(Path(p).resolve()) if p else None for p in (args.cache, args.out))
    os.chdir(ROOT)                            # V.ROOT is the relative "data" folder
    P.extend_model()                          # same in-process model as the cache was built with
    live, half_life, raw, rows, rows_shape = BB.load_rows(args.cache)
    base_groups = list(live.get("validated_sources") or [])
    days = sorted({r["day"] for r in rows})
    split = days[int(len(days) * R.TRAIN_SHARE)]
    train = [r for r in rows if r["day"] < split]
    test = [r for r in rows if r["day"] >= split]
    test_days = sorted({r["day"] for r in test})
    base_names = [n for g in base_groups for n in M.GROUPS[g]]
    base = M.fit(train, active=base_names)["params"]
    base_layer = SH.v52_weight(train, base)
    grids = {"market": lambda r: r["market"], "v51": lambda r: R._grid(r, base)}
    lp52 = SH.log_probs(test, lambda r: SH.v52_grid(r, base, base_layer))
    mean_total = float(np.mean([_total(r) for r in train]))
    st_tr, st_te = stack(train, base, mean_total), stack(test, base, mean_total)
    big = [i for i, r in enumerate(test) if r["big"]]
    st_big = {k: (v[big] if isinstance(v, np.ndarray) else len(big)) for k, v in st_te.items()}
    test_big = [test[i] for i in big]
    rep = {"generated_for": "auto research 2026-12-27", "written_at_utc": datetime.now(timezone.utc).isoformat(),
           "half_life": half_life, "v51_sources": base_groups, "v51_fitted_at_utc": live.get("fitted_at_utc"),
           "games": len(rows), "build_days": f"{days[0]} to {days[days.index(split) - 1]}",
           "n_build_days": days.index(split), "unseen_days": f"{split} to {days[-1]}",
           "n_unseen_days": len(test_days), "build_games": len(train), "unseen_games": len(test),
           "unseen_big_games": len(big), "build_mean_market_total_goals": round(mean_total, 4),
           "v51_build_fit": {k: v for k, v in base.items() if v}, "v52_layer_build_fit": base_layer,
           "v51_vs_market_unseen": B.gain_vs(test, base, {}),
           "v52_vs_v51_unseen": SH.block_range(test, lp52 - SH.log_probs(test, grids["v51"])),
           "v52_note": "V52's Dixon-Coles pool only; its goal-line term (V54) has no BUILD days to be fitted on",
           "v51_cell_counts_build": cell_counts(train, grids["v51"]),
           "v51_cell_counts_unseen": cell_counts(test, grids["v51"]),
           "v51_zero_by_goal_level_build": zero_by_goal_level(train, st_tr),
           "v51_zero_by_goal_level_unseen": zero_by_goal_level(test, st_te),
           "methods": {}}

    for name, kind, control in (("zero_inflation", "zero", "draw"), ("goal_temperature", "temp", "temp0")):
        mask, cmask = _mask(kind), _mask(control)
        p = fit_layer(st_tr, kind, mask)
        pc = fit_layer(st_tr, control, cmask)

        def gain(st, k=kind, pp=p, m=mask):
            return _logp(st, k, pp, m) - _logp(st, k, {}, m)

        entry = {"status": "tested", "fit": p, "control": control, "control_fit": pc,
                 "gain_vs_v51_unseen_all": report(test, gain(st_te)),
                 "gain_vs_v51_unseen_big": report(test_big, gain(st_big)),
                 "gain_vs_v51_build": report(train, gain(st_tr)),
                 "control_gain_vs_v51_unseen_all": report(test, gain(st_te, control, pc, cmask)),
                 "idea_over_control_unseen_all": report(test, _logp(st_te, kind, p, mask)
                                                        - _logp(st_te, control, pc, cmask)),
                 "unseen_by_goal_level": by_goal_level(test, st_te, p, kind, mask),
                 "walk_forward_vs_v51": walk_forward(rows, base_names, kind, test_days, mask),
                 "gain_vs_v52_unseen_all": None}
        g = grid_fn(kind, p, base, mean_total, mask)
        grids[name] = g
        entry["gain_vs_v52_unseen_all"] = SH.block_range(test, SH.log_probs(test, g) - lp52)
        entry["cell_counts_unseen"] = cell_counts(test, g)
        if entry["gain_vs_v51_unseen_all"]["low_95"] > 0:
            entry["placebo"] = (cell_placebo(st_tr, test, st_te, entry["gain_vs_v51_unseen_all"]) if kind == "zero"
                                else temp_placebo(train, st_tr, test, st_te, entry["gain_vs_v51_unseen_all"]))
        rep["methods"][name] = entry

    # doubles, one a day (best five-line coverage of the day), on UNSEEN and on BUILD days
    rep["doubles_unseen_big"] = B.daily_doubles(test, grids, "big")
    rep["doubles_unseen_all"] = B.daily_doubles(test, grids, "all")
    rep["doubles_build_all"] = B.daily_doubles(train, grids, "all")

    rep["frozen_league_shape"] = DY.frozen(rows_shape, "league_shape", DE.FROZEN_SHAPE, DE.FROZEN_SHAPE_FROM)
    rep["frozen_missing_regulars"] = DY.frozen(rows, "missing_regulars", DE.FROZEN_REG, DE.FROZEN_REG_FROM,
                                               keep=SQ.received_before_lock)
    rep["frozen_half_state"] = DY.frozen(rows, "half_state", DE.FROZEN_HALF, DE.FROZEN_HALF_FROM)
    text = json.dumps(rep, indent=1, default=str)
    if args.out:
        Path(args.out).write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
