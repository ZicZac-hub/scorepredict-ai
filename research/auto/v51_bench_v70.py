"""Daily auto-research bench, 2 Jan 2027: two more ideas against the CURRENT V51, and one report-only check.

Research only. It never touches a locked record, V49's rules, any sealed V56-V70 rule or
registration, or V51's / V52's live weights; it reads settled games, the local evidence caches and
the stored bookmaker answers, and writes a report. It imports V70's frozen maths (``v70_model``,
``v70_shape.json``) and V70's price reader (``v70_data.main_prices``) read-only and changes nothing
of V70.

Same data, split, fitting and ranges as ``v51_bench.py`` and the later benches, whose functions are
reused (the evidence rows come from ``v51_bench_beats.load_rows``, the same cache key): settled games
from ``v51_research.settled``, evidence as of 60 minutes before kickoff, BUILD = the first 60% of
Sydney days, UNSEEN = the rest.

"Current V51" = its live validated sources (``weights.json``; refitted by V51's own procedure on
2 Jan 2027 at 07:46 UTC: history, form, head-to-head, provider xG, injuries and rest days,
half-life 90 days) refitted on BUILD days with V51's own ``fit``. Both ideas are a LAYER on top of
that grid, as on 27 Dec - 1 Jan: V51's weights stay as fitted, and only the idea's own term is
fitted, on BUILD days, by maximum likelihood.

Both ideas read Bet365's match-result (1X2) and over/under 2.5 prices exactly as V70 does
(``v70_data.main_prices``: the newest stored answer, not suspended, at most 12 hours old), but as
they stood at V51's lock, 60 minutes before kickoff. Those prices were first stored on 6 Dec 2026,
so only games from 7 Dec have them. A game without them keeps V51's grid. V70's score correction
(``v70_shape.json``) was fitted once on matches up to 3 Sep 2026, before every day used here.

All settings below were fixed before the first run and were not tuned. The ideas come from the
owner's V51 brief (12 Dec 2026) and were not yet in ``ideas.json``:

``v70_pool``       several exact-score models. V70's exact scores from the main markets (the two goal
                   rates that explain 1X2 and over 2.5, then V70's frozen correction of the 36
                   common scores) pooled into V51's grid like any other V51 source:
                   log q -> (1 - w) log q_V51 + w log q_V70, renormalised; w in [0, 0.9] (V51's
                   MAX_WEIGHT), prior sd 0.3 (V51's WEIGHT_PRIOR_SD); the same code as the 1 Jan
                   ``v69_pool``. Control: V70's plain Poisson table of the same two rates, without
                   the frozen correction (does the correction add anything?).
``main_tilt``      several exact-score models (the main markets as a calibration). V51's own score
                   shape is kept, and only its home-win, away-win and over-2.5 chances are moved
                   towards Bet365's fair ones: per game the smallest change of V51's grid that
                   matches them exactly (log q + th_H [home win] + th_A [away win] + th_O [3+ goals],
                   each th within +-3, V51's tilt bound), then a shared share lam of that change:
                   log q -> log q + lam (th . f), renormalised; lam in [0, 1], prior sd 0.3.
                   lam = 0 is V51, lam = 1 matches the main markets. Control: the same tilt matched
                   to the 1X2 alone (does over/under add anything?).

Report only (worldwide pair selection): ``coverage_floor``. V69 makes a card only when its five
lines have a stated chance of 10% or more (from 3 Jan). The replayed V51 daily pair (one a day, every
league) split by the same floor: days, Five wins and expected wins on each side.

Placebo, run only when the all-games UNSEEN range is above zero: the idea's per-game input shuffled
between games of the same day, 100 times.

It also re-measures the earlier ideas with their FROZEN weights on later days only (as on 31 Dec and
1 Jan), adds ``v69_pool`` and ``rating_uncertainty`` (frozen 1 Jan; their V51 base, terms and scale
from ``v51_bench_2027-01-01.json``, days from 1 Jan). Disclosure: the evidence rows are built with
today's V51 half-life (90 days; it was 180 days on 1 Jan). The frozen weights are applied to them as
they are; each frozen idea and its frozen V51 base are scored on the same rows.

Run: ``python research/auto/v51_bench_v70.py [--cache PATH] [--out PATH]``
"""
from collections import defaultdict
from datetime import datetime, timezone
import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import v51_bench as B  # noqa: E402
import v51_bench_beats as BB  # noqa: E402
import v51_bench_blanks as BL  # noqa: E402
import v51_bench_depth as DE  # noqa: E402
import v51_bench_dynamics as DY  # noqa: E402
import v51_bench_leagues as LG  # noqa: E402
import v51_bench_lowscores as LS  # noqa: E402
import v51_bench_margins as MG  # noqa: E402
import v51_bench_pools as P  # noqa: E402
import v51_bench_shapes as SH  # noqa: E402
import v51_bench_squad as SQ  # noqa: E402
import v51_bench_tilts as TL  # noqa: E402
import v51_bench_v69 as V9  # noqa: E402
import v51_model as M  # noqa: E402
import v51_research as R  # noqa: E402
import v70_data as D70  # noqa: E402
import v70_model as M70  # noqa: E402

# ------------------------------------------------------------------ pre-specified settings
LAM_PRIOR_SD = M.WEIGHT_PRIOR_SD      # 0.3
TILT_BOUND = TL.TILT_BOUND            # 3, V51's bound for a tilt
FLOOR = 0.10                          # V69's card floor
PLACEBO_REPS = 100
FROZEN_JAN01, FROZEN_JAN01_FROM = "v51_bench_2027-01-01.json", "2027-01-01"
G = M.G
H, A = np.indices((G, G))
FEAT = np.stack([(H > A).ravel(), (H < A).ravel(), (H + A > 2).ravel()], 1).astype(float)    # (121, 3)


# ------------------------------------------------------------------ Bet365's main markets at V51's lock

def main_prices(rows):
    """{fixture id: (fair home, draw, away, over 2.5)} for the games whose Bet365 prices V70's reader
    accepts at 60 minutes before kickoff."""
    out = {}
    for r in rows:
        ko = datetime.fromisoformat(str(r["kickoff_utc"]).replace("Z", "+00:00"))
        got = D70.main_prices("data", r["fixture_id"], ko, ko - R.LOCK_BEFORE)
        c = M70.chances(got["prices"]) if got else None
        if c is not None:
            out[r["fixture_id"]] = c
    return out


def v70_tables(chances):
    """{fixture id: (V70's corrected grid, its plain Poisson grid, True)}: the format ``v51_bench_v69``'s
    pooling code reads (its third item is 'may be pooled')."""
    frozen = M70.shape()
    out = {}
    for fid, c in chances.items():
        logs = M70.solve([c[:3]], [c[3]])
        out[fid] = (M70.from_logs(logs, frozen)[0], M70.plain_tables(logs)[0], True)
    return out


# ------------------------------------------------------------------ idea 2: main-market tilt

def solve_tilt(L0, target, cols):
    """Per game the th (only the features in ``cols``) that makes softmax(L0 + F th) match ``target``
    on those features. L0: (n, 121) log grids; target: (n, 3). Newton on the convex dual."""
    F = FEAT[:, cols]
    t = target[:, cols]
    th = np.zeros((len(L0), len(cols)))
    for _ in range(50):
        z = L0 + th @ F.T
        z -= z.max(1, keepdims=True)
        p = np.exp(z)
        p /= p.sum(1, keepdims=True)
        m = p @ F                                              # (n, k) current chances
        cov = np.einsum("nc,ci,cj->nij", p, F, F) - m[:, :, None] * m[:, None, :]
        step = np.linalg.solve(cov + 1e-9 * np.eye(len(cols)), (t - m)[:, :, None])[:, :, 0]
        th = np.clip(th + np.clip(step, -1.0, 1.0), -TILT_BOUND, TILT_BOUND)
        if np.abs(step).max() < 1e-10:
            break
    full = np.zeros((len(L0), 3))
    full[:, cols] = th
    return full


def tilt_stack(rows, params, chances, cols=(0, 1, 2)):
    L0 = TL.base_logs(rows, params)
    has = np.array([r["fixture_id"] in chances for r in rows])
    target = np.array([[c[0], c[2], c[3]] if (c := chances.get(r["fixture_id"])) else [0, 0, 0] for r in rows], float)
    th = np.zeros((len(rows), 3))
    if has.any():
        th[has] = solve_tilt(L0[has], target[has], list(cols))
    return {"L0": L0, "T": th @ FEAT.T, "th": th, "has": has,
            "cell": np.array([LS.L.cell(r["actual"]) for r in rows]), "n": len(rows)}


def tilt_logp(st, lam, T=None):
    T = st["T"] if T is None else T
    logq = st["L0"] + lam * T
    top = logq.max(axis=1, keepdims=True)
    logz = top[:, 0] + np.log(np.exp(logq - top).sum(axis=1))
    return logq[np.arange(st["n"]), st["cell"]] - logz


def fit_tilt(st, T=None):
    def objective(lam):
        return -float(tilt_logp(st, lam, T).mean()) + lam * lam / (2 * LAM_PRIOR_SD ** 2 * st["n"])
    res = minimize_scalar(objective, bounds=(0.0, 1.0), method="bounded", options={"xatol": 1e-6})
    return {"lam": round(float(res.x), 6)}


def tilt_gain(st, p, T=None):
    return tilt_logp(st, p["lam"], T) - tilt_logp(st, 0.0, T)


def tilt_grid_fn(p, params, chances):
    def g(r):
        st = tilt_stack([r], params, chances)
        logq = st["L0"][0] + p["lam"] * st["T"][0]
        q = np.exp(logq - logq.max())
        return (q / q.sum()).reshape(G, G)
    return g


def tilt_placebo(train_rows, train_st, test_rows, test_st, real, seed=52):
    """The tilt vectors shuffled between games of the same day that have prices (th is moved, the game's
    own V51 grid stays)."""
    rng = np.random.default_rng(seed)
    means, above = [], 0

    def shuffled(rows, st):
        th = st["th"].copy()
        by_day = defaultdict(list)
        for i, r in enumerate(rows):
            if st["has"][i]:
                by_day[r["day"]].append(i)
        for idx in by_day.values():
            th[idx] = st["th"][rng.permutation(idx)]
        return th @ FEAT.T

    for _ in range(PLACEBO_REPS):
        ttr, tte = shuffled(train_rows, train_st), shuffled(test_rows, test_st)
        p = fit_tilt(train_st, ttr)
        g = SH.block_range(test_rows, tilt_gain(test_st, p, tte))
        means.append(g["mean"])
        above += g["low_95"] > 0
    return BL._placebo_out(real, means, above)


def moments(rows, st):
    """On the games with prices: V51's average home-win, away-win and over-2.5 chances,
    and how often each happened."""
    keep = np.where(st["has"])[0]
    if not len(keep):
        return None
    p = np.exp(st["L0"][keep])
    p /= p.sum(1, keepdims=True)
    v51 = (p @ FEAT).mean(0)
    real = np.array([[r["actual"][0] > r["actual"][1], r["actual"][0] < r["actual"][1], sum(r["actual"]) > 2]
                     for r in (rows[i] for i in keep)], float).mean(0)
    names = ("home_win", "away_win", "over_2_5")
    return {"games": int(len(keep)), "v51": dict(zip(names, np.round(v51, 4).tolist())),
            "real": dict(zip(names, np.round(real, 4).tolist()))}


def bet365_moments(rows, chances):
    keep = [r for r in rows if r["fixture_id"] in chances]
    if not keep:
        return None
    c = np.array([chances[r["fixture_id"]] for r in keep])
    return {"games": len(keep), "home_win": round(float(c[:, 0].mean()), 4), "away_win": round(float(c[:, 2].mean()), 4),
            "over_2_5": round(float(c[:, 3].mean()), 4)}


# ------------------------------------------------------------------ walk forward, both ideas on one V51 fit a day

def walk_forward(rows, base_names, test_days, tables, chances):
    pool, tilt = [], []
    for day in test_days:
        train = [r for r in rows if r["day"] < day]
        today = [r for r in rows if r["day"] == day]
        if not today or len(train) < M.MIN_ROWS:
            continue
        b = M.fit(train, active=base_names)["params"]
        p = V9.fit_pool(V9.pool_stack(train, b, tables, 0))
        pool.append(float(V9.pool_gain(V9.pool_stack(today, b, tables, 0), p).mean()))
        q = fit_tilt(tilt_stack(train, b, chances))
        tilt.append(float(tilt_gain(tilt_stack(today, b, chances), q).mean()))
    return BL._wf(pool), BL._wf(tilt)


# ------------------------------------------------------------------ report only: V69's 10% floor on V51's replayed pair

def floor_split(doubles):
    out = {}
    for name, o in doubles.items():
        side = {"at_or_above": [d for d in o["per_day"] if d["five_cov"] >= FLOOR],
                "below": [d for d in o["per_day"] if d["five_cov"] < FLOOR]}
        out[name] = {k: {"days": len(v), "five": int(sum(d["five"] for d in v)),
                         "expected_five": round(float(sum(d["five_cov"] for d in v)), 3)} for k, v in side.items()}
    return out


# ------------------------------------------------------------------ frozen re-checks of 1 Jan

def frozen_jan01(rows, now):
    """v69_pool and rating_uncertainty as frozen on 1 Jan, against that day's V51, on days from 1 Jan."""
    old = json.loads((ROOT / "research/auto" / FROZEN_JAN01).read_text())
    base = {**{p: 0.0 for p in M.PARAMS}, **old["v51_build_fit"]}
    used = [r for r in rows if r["day"] >= FROZEN_JAN01_FROM]
    if not used:
        return {}
    x, n_hist = V9.v69_walk(now)
    tables = V9.v69_tables(used, x)
    days = np.array([r["day"] for r in used])
    p1 = old["methods"]["v69_pool"]["fit"]
    d1 = V9.pool_gain(V9.pool_stack(used, base, tables, 0), p1)
    scale = tuple(old["v69"]["uncertainty_build_mean_sd"])
    p2 = old["methods"]["rating_uncertainty"]["fit"]
    d2 = BL.temp_gain(V9.unc_stack(used, base, x, scale), "temp", p2)
    out = {"v69_history_results": n_hist}
    for name, prm, diff in (("v69_pool", p1, d1), ("rating_uncertainty", p2, d2)):
        lo, hi = BB.game_range(diff)
        out[name] = {"from_day": FROZEN_JAN01_FROM, "own_params": prm, "games": len(used),
                     "through_day": max(r["day"] for r in used),
                     "per_day": {d: {"games": int((days == d).sum()), "mean_gain": round(float(diff[days == d].mean()), 5)}
                                 for d in sorted(set(days.tolist()))},
                     "mean_gain": round(float(diff.mean()), 5), "game_low_95": lo, "game_high_95": hi,
                     "note": "too few days for a day range; the game range ignores that games of one day belong together"}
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
    now = datetime.now(timezone.utc)
    chances = main_prices(rows)
    tables = v70_tables(chances)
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
    big = [i for i, r in enumerate(test) if r["big"]]
    test_big = [test[i] for i in big]

    def sub(st):
        return {k: (v[big] if isinstance(v, np.ndarray) else len(big)) for k, v in st.items()}

    ptr, pte = V9.pool_stack(train, base, tables, 0), V9.pool_stack(test, base, tables, 0)
    ctr, cte = V9.pool_stack(train, base, tables, 1), V9.pool_stack(test, base, tables, 1)
    ttr, tte = tilt_stack(train, base, chances), tilt_stack(test, base, chances)
    xtr, xte = tilt_stack(train, base, chances, (0, 1)), tilt_stack(test, base, chances, (0, 1))

    def priced(rs):
        return int(sum(r["fixture_id"] in chances for r in rs))

    first_priced = min((r["day"] for r in rows if r["fixture_id"] in chances), default=None)
    rep = {"generated_for": "auto research 2027-01-02", "written_at_utc": now.isoformat(),
           "half_life": half_life, "v51_sources": base_groups, "v51_fitted_at_utc": live.get("fitted_at_utc"),
           "games": len(rows), "build_days": f"{days[0]} to {days[days.index(split) - 1]}",
           "n_build_days": days.index(split), "unseen_days": f"{split} to {days[-1]}",
           "n_unseen_days": len(test_days), "build_games": len(train), "unseen_games": len(test),
           "unseen_big_games": len(big),
           "bet365_main": {"first_day_with_prices": first_priced, "priced_build": priced(train),
                           "priced_unseen": priced(test), "priced_unseen_big": priced(test_big),
                           "build_days_with_prices": len({r["day"] for r in train if r["fixture_id"] in chances}),
                           "moments_build": bet365_moments(train, chances), "moments_unseen": bet365_moments(test, chances),
                           "v51_moments_build": moments(train, ttr), "v51_moments_unseen": moments(test, tte),
                           "shape": {k: M70.shape()[k] for k in ("version", "fitted_on", "last_match")}},
           "v51_build_fit": {k: v for k, v in base.items() if v}, "v52_layer_build_fit": base_layer,
           "v51_vs_market_unseen": B.gain_vs(test, base, {}),
           "v52_vs_v51_unseen": SH.block_range(test, lp52 - SH.log_probs(test, grids["v51"])),
           "v52_note": "V52's Dixon-Coles pool only; its goal-line term (V54) has no BUILD days to be fitted on",
           "v70_alone_build": V9.alone_vs(train, ptr, base), "v70_alone_unseen": V9.alone_vs(test, pte, base),
           "v70_plain_alone_unseen": V9.alone_vs(test, cte, base),
           "methods": {}}
    wf_pool, wf_tilt = walk_forward(rows, base_names, test_days, tables, chances)

    # idea 1: V70 pooled into V51
    p = V9.fit_pool(ptr)
    pc = V9.fit_pool(ctr)
    keep = np.where(pte["has"])[0]
    e = {"status": "tested", "fit": p, "control": "V70's plain Poisson table, no frozen correction", "control_fit": pc,
         "gain_vs_v51_unseen_all": TL.report(test, V9.pool_gain(pte, p)),
         "gain_vs_v51_unseen_big": TL.report(test_big, V9.pool_gain(sub(pte), p)) if big else None,
         "gain_vs_v51_unseen_games_with_it": TL.report([test[i] for i in keep], V9.pool_gain(pte, p)[keep]),
         "gain_vs_v51_build": TL.report(train, V9.pool_gain(ptr, p)),
         "control_gain_vs_v51_unseen_all": TL.report(test, V9.pool_gain(cte, pc)),
         "idea_over_control_unseen_all": TL.report(test, V9.pool_logp(pte, p["w"]) - V9.pool_logp(cte, pc["w"])),
         "walk_forward_vs_v51": wf_pool}
    g = V9.pool_grid_fn(p, base, tables, 0)
    grids["v70_pool"] = g
    e["gain_vs_v52_unseen_all"] = SH.block_range(test, SH.log_probs(test, g) - lp52)
    if e["gain_vs_v51_unseen_all"]["low_95"] > 0:
        e["placebo"] = V9.pool_placebo(train, ptr, test, pte, e["gain_vs_v51_unseen_all"])
    rep["methods"]["v70_pool"] = e

    # idea 2: main-market tilt
    p = fit_tilt(ttr)
    pc = fit_tilt(xtr)
    keep = np.where(tte["has"])[0]
    e = {"status": "tested", "fit": p, "control": "the same tilt matched to 1X2 alone", "control_fit": pc,
         "gain_vs_v51_unseen_all": TL.report(test, tilt_gain(tte, p)),
         "gain_vs_v51_unseen_big": TL.report(test_big, tilt_gain(sub(tte), p)) if big else None,
         "gain_vs_v51_unseen_games_with_it": TL.report([test[i] for i in keep], tilt_gain(tte, p)[keep]),
         "gain_vs_v51_build": TL.report(train, tilt_gain(ttr, p)),
         "control_gain_vs_v51_unseen_all": TL.report(test, tilt_gain(xte, pc)),
         "idea_over_control_unseen_all": TL.report(test, tilt_logp(tte, p["lam"]) - tilt_logp(xte, pc["lam"])),
         "full_match_lam_1_unseen_all": TL.report(test, tilt_gain(tte, {"lam": 1.0})),
         "walk_forward_vs_v51": wf_tilt}
    g = tilt_grid_fn(p, base, chances)
    grids["main_tilt"] = g
    e["gain_vs_v52_unseen_all"] = SH.block_range(test, SH.log_probs(test, g) - lp52)
    if e["gain_vs_v51_unseen_all"]["low_95"] > 0:
        e["placebo"] = tilt_placebo(train, ttr, test, tte, e["gain_vs_v51_unseen_all"])
    rep["methods"]["main_tilt"] = e

    # doubles, one a day (best five-line coverage of the day), on UNSEEN and on BUILD days
    rep["doubles_unseen_big"] = B.daily_doubles(test, grids, "big")
    rep["doubles_unseen_all"] = B.daily_doubles(test, grids, "all")
    rep["doubles_build_all"] = B.daily_doubles(train, grids, "all")
    rep["coverage_floor_unseen_all"] = floor_split(rep["doubles_unseen_all"])
    rep["coverage_floor_build_all"] = floor_split(rep["doubles_build_all"])

    rep["frozen_league_shape"] = DY.frozen(rows_shape, "league_shape", DE.FROZEN_SHAPE, DE.FROZEN_SHAPE_FROM)
    rep["frozen_missing_regulars"] = DY.frozen(rows, "missing_regulars", DE.FROZEN_REG, DE.FROZEN_REG_FROM,
                                               keep=SQ.received_before_lock)
    rep["frozen_half_state"] = DY.frozen(rows, "half_state", DE.FROZEN_HALF, DE.FROZEN_HALF_FROM)
    rep["frozen_half_state_day_range"] = V9.frozen_half_days(rows)
    rep["frozen_goal_temperature"] = MG.frozen_temperature(rows)
    rep["frozen_margin_shape"] = LS.frozen_margin(rows)
    rep["frozen_lowscores"] = LG.frozen_lowscores(rows)
    rep["frozen_leagues"] = BL.frozen_leagues(rows)
    rep["frozen_dec31"] = V9.frozen_dec31(rows)
    rep["frozen_jan01"] = frozen_jan01(rows, now)
    rep["frozen_half_state_vs_control"] = V9.frozen_half_vs_control(rows)   # last: it registers the control in-process
    text = json.dumps(rep, indent=1, default=str)
    if args.out:
        Path(args.out).write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
