"""Daily auto-research bench, 29 Dec 2026: two more ideas against the CURRENT V51.

Research only. It never touches a locked record, V49's rules, any sealed V56-V67 rule or
registration, or V51's / V52's live weights; it reads settled games and the local evidence
caches and writes a report.

Same data, split, fitting and ranges as ``v51_bench.py`` and the later benches, whose functions
are reused (the evidence rows come from ``v51_bench_beats.load_rows``, the same cache key):
settled games from ``v51_research.settled``, evidence as of 60 minutes before kickoff,
BUILD = the first 60% of Sydney days, UNSEEN = the rest.

"Current V51" = its live validated sources (``weights.json``; on 29 Dec at 08:22 UTC V51's own
procedure chose history, venue, form and Elo, half-life 180 days) refitted on BUILD days with V51's
own ``fit``. Both ideas are a LAYER on top of that grid, as on 27 and 28 Dec: V51's weights stay as
fitted, and only the idea's own terms are fitted, on BUILD days, by maximum likelihood with V51's
prior for its draw and temperature terms (sd 0.3 pulling each term to zero,
``v51_model.DRAW_PRIOR_SD``) and V51's bound for a tilt (+-3).

All settings below were fixed before the first run and were not tuned. The ideas come from the
owner's V51 brief (12 Dec 2026) and were not yet in ``ideas.json``:

``dc_goal_level``   several exact-score models. Dixon and Coles (1997) correct the four low scores
                    0-0, 1-0, 0-1 and 1-1 with one dependence rho. V52's layer uses one fixed rho
                    for every game. Here rho depends on the game's goal level:
                    rho = r0 + r1 x, x = market expected total goals minus its BUILD mean,
                    tau(0-0) = 1 - lam mu rho, tau(0-1) = 1 + lam rho, tau(1-0) = 1 + mu rho,
                    tau(1-1) = 1 - rho, with lam and mu V51's own expected home and away goals;
                    log q += log tau, renormalised. Every tau must stay at or above 0.01 on the
                    games fitted. Control: r0 alone (a fixed-rho Dixon-Coles layer on V51).
``draw_closeness``  several exact-score models / similar-strength opponents. Diagonal-inflated
                    score models (Karlis and Ntzoufras 2003) give the draws their own extra chance.
                    Do evenly matched games draw more (or less) than V51 says, compared with
                    lopsided ones? log q(h, h) += d0 + d1 c, renormalised,
                    c = |market expected home goals minus away goals| minus its BUILD mean.
                    d1 < 0: close games draw more than the grid says. Control: d0 alone (one draw
                    tilt for every game, V51's ``c_draw`` as a layer).

Placebo, run only when the all-games UNSEEN range is above zero: the idea's covariate (x or c)
shuffled between games of the same day, 100 times; the control's term stays, the covariate's
part breaks.

Descriptive counts (no fitting): real against V51-expected 0-0, 1-0, 0-1 and 1-1 in each third of
x, and real against expected draws in each third of c.

It also re-measures the earlier ideas with their FROZEN weights on later days only:
``league_shape`` (frozen 18 Dec), ``missing_regulars`` (frozen 19 Dec, only injury lists
received before the lock), ``half_state`` (frozen 20 Dec), ``goal_temperature`` (frozen 27 Dec)
and ``margin_shape`` (frozen 28 Dec; its V51 base and terms from ``v51_bench_2026-12-28.json``,
days from 28 Dec).

Run: ``python research/auto/v51_bench_lowscores.py [--cache PATH] [--out PATH]``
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
import v51_bench_margins as MG  # noqa: E402
import v51_bench_pools as P  # noqa: E402
import v51_bench_shapes as SH  # noqa: E402
import v51_bench_squad as SQ  # noqa: E402
import v51_bench_tilts as TL  # noqa: E402
import v51_model as M  # noqa: E402
import v51_research as R  # noqa: E402
import v52_model as L  # noqa: E402

# ------------------------------------------------------------------ pre-specified settings
PRIOR_SD = M.DRAW_PRIOR_SD           # 0.3, V51's prior for its draw and temperature terms
TILT_BOUND = 3.0                     # V51's bound for a tilt
TAU_MIN = 0.01                       # every Dixon-Coles factor must stay at or above this
PLACEBO_REPS = 100
FROZEN_MARGIN, FROZEN_MARGIN_FROM = "v51_bench_2026-12-28.json", "2026-12-28"
G = M.G
CELLS = G * G
_H, _A = np.divmod(np.arange(CELLS), G)
DIFF = (_H - _A).astype(float)
DRAW = (DIFF == 0).astype(float)
C00, C01, C10, C11 = 0, 1, G, G + 1                # cell index = h * G + a (``v52_model.cell``)
LOW = (C00, C01, C10, C11)
TERMS = {"dc": ("r0", "r1"), "dc0": ("r0",), "close": ("d0", "d1"), "close0": ("d0",)}


# ------------------------------------------------------------------ the layers

def _market_goals(r):
    return M.expected_goals(np.asarray(r["market"], dtype=float) / np.sum(r["market"]))


def _total(r):
    h, a = _market_goals(r)
    return h + a


def _closeness(r):
    h, a = _market_goals(r)
    return abs(h - a)


def stack(rows, params, mean_total, mean_close):
    st = TL.stack(rows, params, mean_total)          # L0 (V51's log grid), x, cell, n
    q = np.exp(st["L0"]).reshape(-1, G, G)
    k = np.arange(G)
    st["lam"] = (q.sum(axis=2) * k).sum(axis=1)      # V51's own expected home goals
    st["mu"] = (q.sum(axis=1) * k).sum(axis=1)       # and away goals
    st["c"] = np.array([_closeness(r) for r in rows]) - mean_close
    return st


def _taus(st, p, x):
    rho = p.get("r0", 0.0) + p.get("r1", 0.0) * x
    lam, mu = st["lam"], st["mu"]
    return np.stack([1 - lam * mu * rho, 1 + lam * rho, 1 + mu * rho, 1 - rho], axis=1)   # 0-0, 0-1, 1-0, 1-1


def _shift(st, kind, p, cov=None):
    """The added log term, shape (n, 121)."""
    n = st["n"]
    out = np.zeros((n, CELLS))
    if kind in ("dc", "dc0"):
        x = st["x"] if cov is None else cov
        out[:, LOW] = np.log(np.maximum(_taus(st, p, x), 1e-12))
    elif kind in ("close", "close0"):
        c = st["c"] if cov is None else cov
        out += (p.get("d0", 0.0) + p.get("d1", 0.0) * c)[:, None] * DRAW[None, :]
    else:
        raise ValueError(kind)
    return out


def _logp(st, kind, p, cov=None):
    logq = st["L0"] + _shift(st, kind, p, cov)
    top = logq.max(axis=1, keepdims=True)
    logz = top[:, 0] + np.log(np.exp(logq - top).sum(axis=1))
    return logq[np.arange(st["n"]), st["cell"]] - logz


def fit_layer(st, kind, cov=None):
    from v49_dc_challenger import _nelder_mead
    names = TERMS[kind]

    def objective(v):
        p = dict(zip(names, v))
        bad = sum(max(0.0, abs(val) - TILT_BOUND) for val in p.values())
        if kind.startswith("dc"):
            x = st["x"] if cov is None else cov
            bad += float(np.maximum(TAU_MIN - _taus(st, p, x), 0.0).sum())
        if bad:
            return 10.0 + bad
        pen = sum(val * val for val in p.values()) / (2 * PRIOR_SD * PRIOR_SD * st["n"])
        return -float(_logp(st, kind, p, cov).mean()) + pen

    v = _nelder_mead(objective, [0.0] * len(names), step=0.05, iters=600)
    return {k: round(float(min(max(val, -TILT_BOUND), TILT_BOUND)), 6) for k, val in zip(names, v)}


def gain(st, kind, p, cov=None):
    return _logp(st, kind, p, cov) - _logp(st, kind, {}, cov)


def grid_fn(kind, p, params, mean_total, mean_close):
    def g(r):
        st = stack([r], params, mean_total, mean_close)
        logq = st["L0"][0] + _shift(st, kind, p)[0]
        q = np.exp(logq - logq.max())
        return (q / q.sum()).reshape(G, G)
    return g


def walk_forward(rows, base_names, kind, test_days):
    """Each UNSEEN day: V51 and the layer refitted on every earlier day, scored on that day."""
    diffs = []
    for day in test_days:
        train = [r for r in rows if r["day"] < day]
        today = [r for r in rows if r["day"] == day]
        if not today or len(train) < M.MIN_ROWS:
            continue
        b = M.fit(train, active=base_names)["params"]
        mt = float(np.mean([_total(r) for r in train]))
        mc = float(np.mean([_closeness(r) for r in train]))
        p = fit_layer(stack(train, b, mt, mc), kind)
        diffs.append(float(gain(stack(today, b, mt, mc), kind, p).mean()))
    if not diffs:
        return {"days": 0}
    rng = np.random.default_rng(7)
    boots = sorted(float(np.mean(rng.choice(diffs, len(diffs)))) for _ in range(2000))
    return {"days": len(diffs), "mean_daily_gain": round(float(np.mean(diffs)), 5),
            "low_95": round(boots[50], 5), "high_95": round(boots[1949], 5),
            "days_better": int(sum(d > 0 for d in diffs))}


def _thirds(values):
    cut = np.quantile(values, [1 / 3, 2 / 3])
    return (("low", values <= cut[0]), ("middle", (values > cut[0]) & (values <= cut[1])), ("high", values > cut[1]))


def by_third(rows, values, diff):
    out = {}
    for name, keep in _thirds(values):
        idx = np.where(keep)[0]
        out[name] = SH.block_range([rows[i] for i in idx], diff[idx])
    return out


def low_counts(st):
    """V51-expected against real 0-0, 0-1, 1-0, 1-1 in each third of the market's total goals."""
    q = np.exp(st["L0"])
    out = {}
    for name, keep in _thirds(st["x"]):
        out[name] = {"games": int(keep.sum())} | {
            lab: {"expected": round(float(q[keep, c].sum()), 1), "real": int((st["cell"][keep] == c).sum())}
            for lab, c in (("0-0", C00), ("0-1", C01), ("1-0", C10), ("1-1", C11))}
    return out


def draw_counts(st):
    """V51-expected against real draws in each third of |market goal gap|."""
    q = np.exp(st["L0"])
    exp_draw = (q * DRAW).sum(axis=1)
    real = DRAW[st["cell"]]
    out = {}
    for name, keep in _thirds(st["c"]):
        out[name] = {"games": int(keep.sum()), "expected": round(float(exp_draw[keep].sum()), 1),
                     "real": int(real[keep].sum()), "abs_gap_mean": round(float(st["c"][keep].mean()), 4)}
    return out


def placebo(kind, train_rows, train_st, test_rows, test_st, real, seed=29):
    """The covariate shuffled between games of the same day (BUILD and UNSEEN alike)."""
    rng = np.random.default_rng(seed)
    key = "x" if kind == "dc" else "c"

    def shuffled(rows, v):
        by_day = defaultdict(list)
        for i, r in enumerate(rows):
            by_day[r["day"]].append(i)
        y = v.copy()
        for idx in by_day.values():
            y[idx] = v[rng.permutation(idx)]
        return y

    means, above = [], 0
    for _ in range(PLACEBO_REPS):
        ctr, cte = shuffled(train_rows, train_st[key]), shuffled(test_rows, test_st[key])
        p = fit_layer(train_st, kind, cov=ctr)
        g = SH.block_range(test_rows, gain(test_st, kind, p, cov=cte))
        means.append(g["mean"])
        above += g["low_95"] > 0
    return {"reps": PLACEBO_REPS, "real_mean": real["mean"], "shuffles_as_good": int(sum(m >= real["mean"] for m in means)),
            "p": round((1 + sum(m >= real["mean"] for m in means)) / (PLACEBO_REPS + 1), 4),
            "shuffles_with_range_above_zero": int(above), "shuffle_mean": round(float(np.mean(means)), 5)}


def frozen_margin(rows):
    """margin_shape as frozen on 28 Dec, against that day's V51, on days from 28 Dec only."""
    old = json.loads((ROOT / "research/auto" / FROZEN_MARGIN).read_text())
    base = {**{p: 0.0 for p in M.PARAMS}, **old["v51_build_fit"]}
    p = old["methods"]["margin_shape"]["fit"]
    used = [r for r in rows if r["day"] >= FROZEN_MARGIN_FROM]
    out = {"from_day": FROZEN_MARGIN_FROM, "own_params": p, "games": len(used),
           "through_day": max((r["day"] for r in used), default=None)}
    if not used:
        return out
    st = MG.stack(used, base, old["build_mean_market_gap"])
    diff = MG.gain(st, "margin", p)
    days = np.array([r["day"] for r in used])
    out["per_day"] = {d: {"games": int((days == d).sum()), "mean_gain": round(float(diff[days == d].mean()), 5)}
                      for d in sorted(set(days.tolist()))}
    lo, hi = BB.game_range(diff)
    out.update({"mean_gain": round(float(diff.mean()), 5), "game_low_95": lo, "game_high_95": hi,
                "note": "too few days for a day range; the game range ignores that games of one day belong together"})
    return out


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
    mean_close = float(np.mean([_closeness(r) for r in train]))
    st_tr, st_te = stack(train, base, mean_total, mean_close), stack(test, base, mean_total, mean_close)
    big = [i for i, r in enumerate(test) if r["big"]]
    st_big = {k: (v[big] if isinstance(v, np.ndarray) else len(big)) for k, v in st_te.items()}
    test_big = [test[i] for i in big]
    rep = {"generated_for": "auto research 2026-12-29", "written_at_utc": datetime.now(timezone.utc).isoformat(),
           "half_life": half_life, "v51_sources": base_groups, "v51_fitted_at_utc": live.get("fitted_at_utc"),
           "games": len(rows), "build_days": f"{days[0]} to {days[days.index(split) - 1]}",
           "n_build_days": days.index(split), "unseen_days": f"{split} to {days[-1]}",
           "n_unseen_days": len(test_days), "build_games": len(train), "unseen_games": len(test),
           "unseen_big_games": len(big), "build_mean_market_total_goals": round(mean_total, 4),
           "build_mean_market_abs_gap": round(mean_close, 4),
           "v51_build_fit": {k: v for k, v in base.items() if v}, "v52_layer_build_fit": base_layer,
           "v51_vs_market_unseen": B.gain_vs(test, base, {}),
           "v52_vs_v51_unseen": SH.block_range(test, lp52 - SH.log_probs(test, grids["v51"])),
           "v52_note": "V52's Dixon-Coles pool only; its goal-line term (V54) has no BUILD days to be fitted on",
           "v51_low_counts_build": low_counts(st_tr), "v51_low_counts_unseen": low_counts(st_te),
           "v51_draw_counts_build": draw_counts(st_tr), "v51_draw_counts_unseen": draw_counts(st_te),
           "methods": {}}

    for name, kind, control, key in (("dc_goal_level", "dc", "dc0", "x"), ("draw_closeness", "close", "close0", "c")):
        p = fit_layer(st_tr, kind)
        pc = fit_layer(st_tr, control)
        entry = {"status": "tested", "fit": p, "control": control, "control_fit": pc,
                 "gain_vs_v51_unseen_all": TL.report(test, gain(st_te, kind, p)),
                 "gain_vs_v51_unseen_big": TL.report(test_big, gain(st_big, kind, p)),
                 "gain_vs_v51_build": TL.report(train, gain(st_tr, kind, p)),
                 "control_gain_vs_v51_unseen_all": TL.report(test, gain(st_te, control, pc)),
                 "idea_over_control_unseen_all": TL.report(test, _logp(st_te, kind, p) - _logp(st_te, control, pc)),
                 "unseen_by_covariate_third": by_third(test, st_te[key], gain(st_te, kind, p)),
                 "walk_forward_vs_v51": walk_forward(rows, base_names, kind, test_days)}
        g = grid_fn(kind, p, base, mean_total, mean_close)
        grids[name] = g
        entry["gain_vs_v52_unseen_all"] = SH.block_range(test, SH.log_probs(test, g) - lp52)
        if entry["gain_vs_v51_unseen_all"]["low_95"] > 0:
            entry["placebo"] = placebo(kind, train, st_tr, test, st_te, entry["gain_vs_v51_unseen_all"])
        rep["methods"][name] = entry

    # doubles, one a day (best five-line coverage of the day), on UNSEEN and on BUILD days
    rep["doubles_unseen_big"] = B.daily_doubles(test, grids, "big")
    rep["doubles_unseen_all"] = B.daily_doubles(test, grids, "all")
    rep["doubles_build_all"] = B.daily_doubles(train, grids, "all")

    rep["frozen_league_shape"] = DY.frozen(rows_shape, "league_shape", DE.FROZEN_SHAPE, DE.FROZEN_SHAPE_FROM)
    rep["frozen_missing_regulars"] = DY.frozen(rows, "missing_regulars", DE.FROZEN_REG, DE.FROZEN_REG_FROM,
                                               keep=SQ.received_before_lock)
    rep["frozen_half_state"] = DY.frozen(rows, "half_state", DE.FROZEN_HALF, DE.FROZEN_HALF_FROM)
    rep["frozen_goal_temperature"] = MG.frozen_temperature(rows)
    rep["frozen_margin_shape"] = frozen_margin(rows)
    text = json.dumps(rep, indent=1, default=str)
    if args.out:
        Path(args.out).write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
