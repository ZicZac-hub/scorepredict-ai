"""Daily auto-research bench, 28 Dec 2026: two more ideas against the CURRENT V51.

Research only. It never touches a locked record, V49's rules, any sealed V56-V65 rule or
registration, or V51's / V52's live weights; it reads settled games and the local evidence
caches and writes a report.

Same data, split, fitting and ranges as ``v51_bench.py`` and the later benches, whose functions
are reused (the evidence rows come from ``v51_bench_beats.load_rows``, the same cache key):
settled games from ``v51_research.settled``, evidence as of 60 minutes before kickoff,
BUILD = the first 60% of Sydney days, UNSEEN = the rest.

"Current V51" = its live validated sources (``weights.json``; on 28 Dec V51's own procedure chose
history, h2h, injuries and temperature) refitted on BUILD days with V51's own ``fit``. Both ideas
are a LAYER on top of that grid, as on 27 Dec (``v51_bench_tilts.py``): V51's weights stay as
fitted, and only the idea's own terms are fitted, on BUILD days, by maximum likelihood with V51's
prior for its draw and temperature terms (sd 0.3 pulling each term to zero,
``v51_model.DRAW_PRIOR_SD``) and V51's bound for a tilt (+-3).

All settings below were fixed before the first run and were not tuned. The ideas come from the
owner's V51 brief (12 Dec 2026) and were not yet in ``ideas.json``:

``margin_shape``  several exact-score models. Goal-difference (Skellam-type) models price the
                  winning margin directly. Does V51 mis-state one-goal wins against wider wins?
                  Two tilts on the grid, by the size of the margin:
                  log q(h, a) += m1 [|h - a| = 1] + m2 [|h - a| >= 2], renormalised.
                  If m1 = m2 this is the same as a draw tilt, so the control is the draw tilt alone
                  (one term on |h - a| = 0, V51's ``c_draw`` as a layer). ``idea_over_control``
                  is the part that only the margin split adds.
``strength_gap``  opponent-adjusted team strength / similar-strength opponents. Does V51 under-
                  or over-state how far the stronger side is ahead? A supremacy tilt that grows
                  with the market's expected goal gap:
                  log q(h, a) += (s0 + s1 z) (h - a), renormalised,
                  z = market expected home goals minus away goals, minus its BUILD mean.
                  s1 > 0: favourites win by more than the grid says; s1 < 0: by less.
                  Control: s0 alone (one home/away tilt for every game).

Placebo, run only when the all-games UNSEEN range is above zero:
- ``strength_gap``: z shuffled between games of the same day, 100 times (keeps s0, breaks s1).
- ``margin_shape`` has no covariate to shuffle; its guard is the control above.

Descriptive counts (no fitting): real against V51-expected draws, one-goal and wider margins, and
the real against expected mean goal difference in the low, middle and high third of z.

It also re-measures the earlier ideas with their FROZEN weights on later days only:
``league_shape`` (frozen 18 Dec), ``missing_regulars`` (frozen 19 Dec, only injury lists
received before the lock), ``half_state`` (frozen 20 Dec) and ``goal_temperature`` (frozen 27 Dec,
its V51 base and terms from ``v51_bench_2026-12-27.json``, days from 27 Dec).

Run: ``python research/auto/v51_bench_margins.py [--cache PATH] [--out PATH]``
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
import v51_bench_tilts as TL  # noqa: E402
import v51_model as M  # noqa: E402
import v51_research as R  # noqa: E402

# ------------------------------------------------------------------ pre-specified settings
PRIOR_SD = M.DRAW_PRIOR_SD           # 0.3, V51's prior for its draw and temperature terms
TILT_BOUND = 3.0                     # V51's bound for a tilt
PLACEBO_REPS = 100
FROZEN_TEMP, FROZEN_TEMP_FROM = "v51_bench_2026-12-27.json", "2026-12-27"
G = M.G
CELLS = G * G
_H, _A = np.divmod(np.arange(CELLS), G)
DIFF = (_H - _A).astype(float)                    # h - a of every cell
ONE = (np.abs(DIFF) == 1).astype(float)
WIDE = (np.abs(DIFF) >= 2).astype(float)
DRAW = (DIFF == 0).astype(float)
TERMS = {"margin": ("m1", "m2"), "draw": ("d0",), "gap": ("s0", "s1"), "gap0": ("s0",)}


# ------------------------------------------------------------------ the layers

def _gap(r):
    h, a = M.expected_goals(np.asarray(r["market"], dtype=float) / np.sum(r["market"]))
    return h - a


def stack(rows, params, mean_gap):
    st = TL.stack(rows, params, 0.0)
    st["z"] = np.array([_gap(r) for r in rows]) - mean_gap
    return st


def _shift(kind, p, z):
    """The added log term, shape (n, 121)."""
    n = len(z)
    if kind == "margin":
        return np.broadcast_to(p.get("m1", 0.0) * ONE + p.get("m2", 0.0) * WIDE, (n, CELLS))
    if kind == "draw":
        return np.broadcast_to(p.get("d0", 0.0) * DRAW, (n, CELLS))
    if kind in ("gap", "gap0"):
        return (p.get("s0", 0.0) + p.get("s1", 0.0) * z)[:, None] * DIFF[None, :]
    raise ValueError(kind)


def _logp(st, kind, p, z=None):
    z = st["z"] if z is None else z
    logq = st["L0"] + _shift(kind, p, z)
    top = logq.max(axis=1, keepdims=True)
    logz = top[:, 0] + np.log(np.exp(logq - top).sum(axis=1))
    return logq[np.arange(st["n"]), st["cell"]] - logz


def fit_layer(st, kind, z=None):
    from v49_dc_challenger import _nelder_mead
    names = TERMS[kind]

    def objective(v):
        p = dict(zip(names, v))
        bad = sum(max(0.0, abs(val) - TILT_BOUND) for val in p.values())
        if bad:
            return 10.0 + bad
        pen = sum(val * val for val in p.values()) / (2 * PRIOR_SD * PRIOR_SD * st["n"])
        return -float(_logp(st, kind, p, z).mean()) + pen

    v = _nelder_mead(objective, [0.0] * len(names), step=0.1, iters=600)
    return {k: round(float(min(max(val, -TILT_BOUND), TILT_BOUND)), 6) for k, val in zip(names, v)}


def grid_fn(kind, p, params, mean_gap):
    def g(r):
        base = R._grid(r, params)
        L0 = np.log(np.maximum(base / base.sum(), 1e-15)).ravel()
        logq = L0 + _shift(kind, p, np.array([_gap(r) - mean_gap]))[0]
        q = np.exp(logq - logq.max())
        return (q / q.sum()).reshape(G, G)
    return g


def gain(st, kind, p, z=None):
    return _logp(st, kind, p, z) - _logp(st, kind, {}, z)


def walk_forward(rows, base_names, kind, test_days):
    """Each UNSEEN day: V51 and the layer refitted on every earlier day, scored on that day."""
    diffs = []
    for day in test_days:
        train = [r for r in rows if r["day"] < day]
        today = [r for r in rows if r["day"] == day]
        if not today or len(train) < M.MIN_ROWS:
            continue
        b = M.fit(train, active=base_names)["params"]
        mg = float(np.mean([_gap(r) for r in train]))
        p = fit_layer(stack(train, b, mg), kind)
        diffs.append(float(gain(stack(today, b, mg), kind, p).mean()))
    if not diffs:
        return {"days": 0}
    rng = np.random.default_rng(7)
    boots = sorted(float(np.mean(rng.choice(diffs, len(diffs)))) for _ in range(2000))
    return {"days": len(diffs), "mean_daily_gain": round(float(np.mean(diffs)), 5),
            "low_95": round(boots[50], 5), "high_95": round(boots[1949], 5),
            "days_better": int(sum(d > 0 for d in diffs))}


def thirds(values):
    cut = np.quantile(values, [1 / 3, 2 / 3])
    return (("low", values <= cut[0]), ("middle", (values > cut[0]) & (values <= cut[1])), ("high", values > cut[1]))


def by_third(rows, values, diff):
    out = {}
    for name, keep in thirds(values):
        idx = np.where(keep)[0]
        out[name] = SH.block_range([rows[i] for i in idx], diff[idx])
    return out


def margin_counts(rows, st):
    q = np.exp(st["L0"])
    real = DIFF[st["cell"]]
    return {name: {"expected": round(float((q * mask).sum()), 1), "real": int(mask[st["cell"]].sum())}
            for name, mask in (("draw", DRAW), ("one_goal", ONE), ("two_or_more", WIDE))} | {
        "games": len(rows), "mean_abs_margin": {"expected": round(float((q * np.abs(DIFF)).sum(axis=1).mean()), 4),
                                                "real": round(float(np.abs(real).mean()), 4)}}


def gap_counts(st):
    """Real against V51-expected mean goal difference (home minus away) in each third of z."""
    q = np.exp(st["L0"])
    exp_d = (q * DIFF).sum(axis=1)
    real = DIFF[st["cell"]]
    out = {}
    for name, keep in thirds(st["z"]):
        out[name] = {"games": int(keep.sum()), "expected_mean_diff": round(float(exp_d[keep].mean()), 4),
                     "real_mean_diff": round(float(real[keep].mean()), 4),
                     "market_gap_mean": round(float(st["z"][keep].mean()), 4)}
    return out


def gap_placebo(train_rows, train_st, test_rows, test_st, real, seed=28):
    rng = np.random.default_rng(seed)

    def shuffled(rows, z):
        by_day = defaultdict(list)
        for i, r in enumerate(rows):
            by_day[r["day"]].append(i)
        y = z.copy()
        for idx in by_day.values():
            y[idx] = z[rng.permutation(idx)]
        return y

    means, above = [], 0
    for _ in range(PLACEBO_REPS):
        ztr, zte = shuffled(train_rows, train_st["z"]), shuffled(test_rows, test_st["z"])
        p = fit_layer(train_st, "gap", z=ztr)
        g = SH.block_range(test_rows, gain(test_st, "gap", p, z=zte))
        means.append(g["mean"])
        above += g["low_95"] > 0
    return {"reps": PLACEBO_REPS, "real_mean": real["mean"], "shuffles_as_good": int(sum(m >= real["mean"] for m in means)),
            "p": round((1 + sum(m >= real["mean"] for m in means)) / (PLACEBO_REPS + 1), 4),
            "shuffles_with_range_above_zero": int(above), "shuffle_mean": round(float(np.mean(means)), 5)}


def frozen_temperature(rows):
    """goal_temperature as frozen on 27 Dec, against that day's V51, on days from 27 Dec only."""
    old = json.loads((ROOT / "research/auto" / FROZEN_TEMP).read_text())
    base = {**{p: 0.0 for p in M.PARAMS}, **old["v51_build_fit"]}
    p = old["methods"]["goal_temperature"]["fit"]
    used = [r for r in rows if r["day"] >= FROZEN_TEMP_FROM]
    out = {"from_day": FROZEN_TEMP_FROM, "own_params": p, "games": len(used),
           "through_day": max((r["day"] for r in used), default=None)}
    if not used:
        return out
    st = TL.stack(used, base, old["build_mean_market_total_goals"])
    diff = TL._logp(st, "temp", p) - TL._logp(st, "temp", {})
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
    mean_gap = float(np.mean([_gap(r) for r in train]))
    st_tr, st_te = stack(train, base, mean_gap), stack(test, base, mean_gap)
    big = [i for i, r in enumerate(test) if r["big"]]
    st_big = {k: (v[big] if isinstance(v, np.ndarray) else len(big)) for k, v in st_te.items()}
    test_big = [test[i] for i in big]
    rep = {"generated_for": "auto research 2026-12-28", "written_at_utc": datetime.now(timezone.utc).isoformat(),
           "half_life": half_life, "v51_sources": base_groups, "v51_fitted_at_utc": live.get("fitted_at_utc"),
           "games": len(rows), "build_days": f"{days[0]} to {days[days.index(split) - 1]}",
           "n_build_days": days.index(split), "unseen_days": f"{split} to {days[-1]}",
           "n_unseen_days": len(test_days), "build_games": len(train), "unseen_games": len(test),
           "unseen_big_games": len(big), "build_mean_market_gap": round(mean_gap, 4),
           "v51_build_fit": {k: v for k, v in base.items() if v}, "v52_layer_build_fit": base_layer,
           "v51_vs_market_unseen": B.gain_vs(test, base, {}),
           "v52_vs_v51_unseen": SH.block_range(test, lp52 - SH.log_probs(test, grids["v51"])),
           "v52_note": "V52's Dixon-Coles pool only; its goal-line term (V54) has no BUILD days to be fitted on",
           "v51_margin_counts_build": margin_counts(train, st_tr),
           "v51_margin_counts_unseen": margin_counts(test, st_te),
           "v51_gap_counts_build": gap_counts(st_tr),
           "v51_gap_counts_unseen": gap_counts(st_te),
           "methods": {}}

    for name, kind, control in (("margin_shape", "margin", "draw"), ("strength_gap", "gap", "gap0")):
        p = fit_layer(st_tr, kind)
        pc = fit_layer(st_tr, control)
        entry = {"status": "tested", "fit": p, "control": control, "control_fit": pc,
                 "gain_vs_v51_unseen_all": TL.report(test, gain(st_te, kind, p)),
                 "gain_vs_v51_unseen_big": TL.report(test_big, gain(st_big, kind, p)),
                 "gain_vs_v51_build": TL.report(train, gain(st_tr, kind, p)),
                 "control_gain_vs_v51_unseen_all": TL.report(test, gain(st_te, control, pc)),
                 "idea_over_control_unseen_all": TL.report(test, _logp(st_te, kind, p) - _logp(st_te, control, pc)),
                 "walk_forward_vs_v51": walk_forward(rows, base_names, kind, test_days)}
        if kind == "gap":
            entry["unseen_by_gap"] = by_third(test, st_te["z"], gain(st_te, kind, p))
        else:
            entry["unseen_by_goal_level"] = by_third(test, TL.stack(test, base, 0.0)["x"], gain(st_te, kind, p))
        g = grid_fn(kind, p, base, mean_gap)
        grids[name] = g
        entry["gain_vs_v52_unseen_all"] = SH.block_range(test, SH.log_probs(test, g) - lp52)
        if entry["gain_vs_v51_unseen_all"]["low_95"] > 0 and kind == "gap":
            entry["placebo"] = gap_placebo(train, st_tr, test, st_te, entry["gain_vs_v51_unseen_all"])
        rep["methods"][name] = entry

    # doubles, one a day (best five-line coverage of the day), on UNSEEN and on BUILD days
    rep["doubles_unseen_big"] = B.daily_doubles(test, grids, "big")
    rep["doubles_unseen_all"] = B.daily_doubles(test, grids, "all")
    rep["doubles_build_all"] = B.daily_doubles(train, grids, "all")

    rep["frozen_league_shape"] = DY.frozen(rows_shape, "league_shape", DE.FROZEN_SHAPE, DE.FROZEN_SHAPE_FROM)
    rep["frozen_missing_regulars"] = DY.frozen(rows, "missing_regulars", DE.FROZEN_REG, DE.FROZEN_REG_FROM,
                                               keep=SQ.received_before_lock)
    rep["frozen_half_state"] = DY.frozen(rows, "half_state", DE.FROZEN_HALF, DE.FROZEN_HALF_FROM)
    rep["frozen_goal_temperature"] = frozen_temperature(rows)
    text = json.dumps(rep, indent=1, default=str)
    if args.out:
        Path(args.out).write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
