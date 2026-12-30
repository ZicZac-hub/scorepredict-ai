"""Daily auto-research bench, 30 Dec 2026: two more ideas against the CURRENT V51.

Research only. It never touches a locked record, V49's rules, any sealed V56-V67 rule or
registration, or V51's / V52's live weights; it reads settled games and the local evidence
caches and writes a report.

Same data, split, fitting and ranges as ``v51_bench.py`` and the later benches, whose functions
are reused (the evidence rows come from ``v51_bench_beats.load_rows``, the same cache key):
settled games from ``v51_research.settled``, evidence as of 60 minutes before kickoff,
BUILD = the first 60% of Sydney days, UNSEEN = the rest.

"Current V51" = its live validated sources (``weights.json``; refitted by V51's own procedure on
30 Dec at 07:56 UTC: history, venue, form and Elo, half-life 180 days) refitted on BUILD days with
V51's own ``fit``. Both ideas are a LAYER on top of that grid, as on 27-29 Dec: V51's weights stay
as fitted, and only the idea's own terms are fitted, on BUILD days, by maximum likelihood.

Both ideas use a league's OWN earlier games: every settled game of the same league on an earlier
Sydney day (never the same day), measured against that game's bookmaker prices. Nothing from the
day being predicted, or later, enters a game's covariate, so the covariate is prospective on BUILD
and UNSEEN days alike. Games without a league id get 0.

All settings below were fixed before the first run and were not tuned. The ideas come from the
owner's V51 brief (12 Dec 2026) and were not yet in ``ideas.json``:

``league_goal_level``  several exact-score models / worldwide pair selection. The double is picked
                       from every league. Do some leagues score steadily more (or fewer) goals than
                       their prices say? Per league, z = log((n * Y / E + K) / (n + K)), Y and E the
                       real and price-expected total goals of its n earlier games, K = 20 games'
                       worth of "as priced". Layer: log q(h, a) += (g0 + g1 z) (h + a),
                       renormalised. g1 = 1 moves both sides' goal rates by the league's shrunk
                       ratio. Control: g0 alone (one goal-level tilt for every game).
``league_home_edge``   opponent-adjusted team strength. Prices already allow for the ground. Do
                       some leagues' home sides beat their prices steadily? Per league,
                       e = sum(real goal difference - price-expected goal difference) / (n + K),
                       K = 20, home minus away. Per game, x = e / (price-expected total goals),
                       because a tilt t (h - a) moves the expected goal difference by about
                       t times the total. Layer: log q(h, a) += (k0 + k1 x) (h - a), renormalised.
                       k1 = 1 corrects the shrunk league residual in full. Control: k0 alone (one
                       home tilt for every game).

Priors: the constant terms (g0, k0) use V51's prior for its draw and temperature terms
(sd 0.3, ``v51_model.DRAW_PRIOR_SD``); the covariate terms (g1, k1) use V51's prior for its
coefficient terms (sd 1.0, ``v51_model.COEF_PRIOR_SD``), whose natural size is 1 here. V51's bound
for a tilt (+-3).

Placebo, run only when the all-games UNSEEN range is above zero: the idea's covariate shuffled
between games of the same day, 100 times; the control's term stays, the league part breaks.

Descriptive counts (no fitting): in each third of the covariate on BUILD and UNSEEN days, real
against V51-expected total goals, and real against V51-expected home-minus-away goals.

It also re-measures the earlier ideas with their FROZEN weights on later days only:
``league_shape`` (frozen 18 Dec), ``missing_regulars`` (frozen 19 Dec, only injury lists
received before the lock), ``half_state`` (frozen 20 Dec), ``goal_temperature`` (frozen 27 Dec),
``margin_shape`` (frozen 28 Dec) and ``dc_goal_level`` / ``draw_closeness`` (frozen 29 Dec; their
V51 base and terms from ``v51_bench_2026-12-29.json``, days from 29 Dec).

Run: ``python research/auto/v51_bench_leagues.py [--cache PATH] [--out PATH]``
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
import v51_bench_lowscores as LS  # noqa: E402
import v51_bench_margins as MG  # noqa: E402
import v51_bench_pools as P  # noqa: E402
import v51_bench_shapes as SH  # noqa: E402
import v51_bench_squad as SQ  # noqa: E402
import v51_bench_tilts as TL  # noqa: E402
import v51_model as M  # noqa: E402
import v51_research as R  # noqa: E402

# ------------------------------------------------------------------ pre-specified settings
K_GAMES = 20.0                       # a league's residual shrunk by 20 games' worth of "as priced"
CONST_PRIOR_SD = M.DRAW_PRIOR_SD     # 0.3, V51's prior for its draw and temperature terms
COEF_PRIOR_SD = M.COEF_PRIOR_SD      # 1.0, V51's prior for its coefficient terms
TILT_BOUND = 3.0                     # V51's bound for a tilt
PLACEBO_REPS = 100
FROZEN_LOW, FROZEN_LOW_FROM = "v51_bench_2026-12-29.json", "2026-12-29"
G = M.G
CELLS = G * G
_H, _A = np.divmod(np.arange(CELLS), G)
TOTAL = (_H + _A).astype(float)
DIFF = (_H - _A).astype(float)
TERMS = {"goal": ("g0", "g1"), "goal0": ("g0",), "edge": ("k0", "k1"), "edge0": ("k0",)}
CONST = {"g0", "k0"}


# ------------------------------------------------------------------ league covariates

def _market_goals(r):
    return M.expected_goals(np.asarray(r["market"], dtype=float) / np.sum(r["market"]))


def league_covariates(rows):
    """Per game (by fixture id): the league's shrunk goal-level ratio z and home-edge residual e,
    from that league's games on EARLIER Sydney days only, and the price-expected total goals."""
    by_league_day = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if r.get("league_id") is not None:
            by_league_day[str(r["league_id"])][r["day"]].append(r)
    out = {}
    for r in rows:
        h, a = _market_goals(r)
        out[r["fixture_id"]] = {"z": 0.0, "e": 0.0, "n": 0, "total": h + a}
    for league, days in by_league_day.items():
        n, real_tot, exp_tot, edge_sum = 0, 0.0, 0.0, 0.0
        for day in sorted(days):
            z = float(np.log((n * real_tot / exp_tot + K_GAMES) / (n + K_GAMES))) if n else 0.0
            e = edge_sum / (n + K_GAMES)
            for r in days[day]:
                out[r["fixture_id"]].update({"z": z, "e": e, "n": n})
            for r in days[day]:                   # this day's results join only afterwards
                h, a = _market_goals(r)
                n += 1
                real_tot += r["actual"][0] + r["actual"][1]
                exp_tot += h + a
                edge_sum += (r["actual"][0] - r["actual"][1]) - (h - a)
    return out


def stack(rows, params, cov):
    L0 = TL.base_logs(rows, params)
    c = [cov[r["fixture_id"]] for r in rows]
    return {"L0": L0, "z": np.array([x["z"] for x in c]),
            "x": np.array([x["e"] / max(x["total"], 0.5) for x in c]),
            "e": np.array([x["e"] for x in c]), "n_league": np.array([x["n"] for x in c]),
            "cell": np.array([LS.L.cell(r["actual"]) for r in rows]), "n": len(rows)}


def _shift(st, kind, p, cov=None):
    if kind in ("goal", "goal0"):
        z = st["z"] if cov is None else cov
        return (p.get("g0", 0.0) + p.get("g1", 0.0) * z)[:, None] * TOTAL[None, :]
    if kind in ("edge", "edge0"):
        x = st["x"] if cov is None else cov
        return (p.get("k0", 0.0) + p.get("k1", 0.0) * x)[:, None] * DIFF[None, :]
    raise ValueError(kind)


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
        if bad:
            return 10.0 + bad
        pen = sum(val * val / (2 * (CONST_PRIOR_SD if k in CONST else COEF_PRIOR_SD) ** 2 * st["n"])
                  for k, val in p.items())
        return -float(_logp(st, kind, p, cov).mean()) + pen

    v = _nelder_mead(objective, [0.0] * len(names), step=0.05, iters=600)
    return {k: round(float(min(max(val, -TILT_BOUND), TILT_BOUND)), 6) for k, val in zip(names, v)}


def gain(st, kind, p, cov=None):
    return _logp(st, kind, p, cov) - _logp(st, kind, {}, cov)


def grid_fn(kind, p, params, cov):
    def g(r):
        st = stack([r], params, cov)
        logq = st["L0"][0] + _shift(st, kind, p)[0]
        q = np.exp(logq - logq.max())
        return (q / q.sum()).reshape(G, G)
    return g


def walk_forward(rows, base_names, kind, test_days, cov):
    """Each UNSEEN day: V51 and the layer refitted on every earlier day, scored on that day."""
    diffs = []
    for day in test_days:
        train = [r for r in rows if r["day"] < day]
        today = [r for r in rows if r["day"] == day]
        if not today or len(train) < M.MIN_ROWS:
            continue
        b = M.fit(train, active=base_names)["params"]
        p = fit_layer(stack(train, b, cov), kind)
        diffs.append(float(gain(stack(today, b, cov), kind, p).mean()))
    if not diffs:
        return {"days": 0}
    rng = np.random.default_rng(7)
    boots = sorted(float(np.mean(rng.choice(diffs, len(diffs)))) for _ in range(2000))
    return {"days": len(diffs), "mean_daily_gain": round(float(np.mean(diffs)), 5),
            "low_95": round(boots[50], 5), "high_95": round(boots[1949], 5),
            "days_better": int(sum(d > 0 for d in diffs))}


def counts_by_third(st, key):
    """V51-expected against real total goals and home-minus-away goals in each third of a covariate."""
    q = np.exp(st["L0"])
    exp_tot, exp_diff = (q * TOTAL).sum(axis=1), (q * DIFF).sum(axis=1)
    real_tot, real_diff = TOTAL[st["cell"]], DIFF[st["cell"]]
    out = {}
    for name, keep in LS._thirds(st[key]):
        out[name] = {"games": int(keep.sum()), "covariate_mean": round(float(st[key][keep].mean()), 4),
                     "total_goals": {"expected": round(float(exp_tot[keep].sum()), 1), "real": int(real_tot[keep].sum())},
                     "home_minus_away": {"expected": round(float(exp_diff[keep].sum()), 1), "real": int(real_diff[keep].sum())}}
    return out


def placebo(kind, train_rows, train_st, test_rows, test_st, real, seed=30):
    """The league covariate shuffled between games of the same day (BUILD and UNSEEN alike)."""
    rng = np.random.default_rng(seed)
    key = "z" if kind == "goal" else "x"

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
    return {"reps": PLACEBO_REPS, "real_mean": real["mean"],
            "shuffles_as_good": int(sum(m >= real["mean"] for m in means)),
            "p": round((1 + sum(m >= real["mean"] for m in means)) / (PLACEBO_REPS + 1), 4),
            "shuffles_with_range_above_zero": int(above), "shuffle_mean": round(float(np.mean(means)), 5)}


def frozen_lowscores(rows):
    """dc_goal_level and draw_closeness as frozen on 29 Dec, against that day's V51, on days from
    29 Dec only."""
    old = json.loads((ROOT / "research/auto" / FROZEN_LOW).read_text())
    base = {**{p: 0.0 for p in M.PARAMS}, **old["v51_build_fit"]}
    used = [r for r in rows if r["day"] >= FROZEN_LOW_FROM]
    out = {}
    if not used:
        return out
    st = LS.stack(used, base, old["build_mean_market_total_goals"], old["build_mean_market_abs_gap"])
    days = np.array([r["day"] for r in used])
    for name, kind in (("dc_goal_level", "dc"), ("draw_closeness", "close")):
        p = old["methods"][name]["fit"]
        diff = LS.gain(st, kind, p)
        lo, hi = BB.game_range(diff)
        out[name] = {"from_day": FROZEN_LOW_FROM, "own_params": p, "games": len(used),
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
    cov = league_covariates(rows)
    st_tr, st_te = stack(train, base, cov), stack(test, base, cov)
    big = [i for i, r in enumerate(test) if r["big"]]
    st_big = {k: (v[big] if isinstance(v, np.ndarray) else len(big)) for k, v in st_te.items()}
    test_big = [test[i] for i in big]
    rep = {"generated_for": "auto research 2026-12-30", "written_at_utc": datetime.now(timezone.utc).isoformat(),
           "half_life": half_life, "v51_sources": base_groups, "v51_fitted_at_utc": live.get("fitted_at_utc"),
           "games": len(rows), "build_days": f"{days[0]} to {days[days.index(split) - 1]}",
           "n_build_days": days.index(split), "unseen_days": f"{split} to {days[-1]}",
           "n_unseen_days": len(test_days), "build_games": len(train), "unseen_games": len(test),
           "unseen_big_games": len(big), "k_games": K_GAMES,
           "league_history": {"build_games_with_earlier_league_games": int((st_tr["n_league"] > 0).sum()),
                              "unseen_games_with_earlier_league_games": int((st_te["n_league"] > 0).sum()),
                              "unseen_median_earlier_league_games": float(np.median(st_te["n_league"])),
                              "unseen_z_sd": round(float(st_te["z"].std()), 4),
                              "unseen_e_sd": round(float(st_te["e"].std()), 4)},
           "v51_build_fit": {k: v for k, v in base.items() if v}, "v52_layer_build_fit": base_layer,
           "v51_vs_market_unseen": B.gain_vs(test, base, {}),
           "v52_vs_v51_unseen": SH.block_range(test, lp52 - SH.log_probs(test, grids["v51"])),
           "v52_note": "V52's Dixon-Coles pool only; its goal-line term (V54) has no BUILD days to be fitted on",
           "counts_by_goal_level_build": counts_by_third(st_tr, "z"),
           "counts_by_goal_level_unseen": counts_by_third(st_te, "z"),
           "counts_by_home_edge_build": counts_by_third(st_tr, "x"),
           "counts_by_home_edge_unseen": counts_by_third(st_te, "x"),
           "methods": {}}

    for name, kind, control, key in (("league_goal_level", "goal", "goal0", "z"),
                                     ("league_home_edge", "edge", "edge0", "x")):
        p = fit_layer(st_tr, kind)
        pc = fit_layer(st_tr, control)
        entry = {"status": "tested", "fit": p, "control": control, "control_fit": pc,
                 "gain_vs_v51_unseen_all": TL.report(test, gain(st_te, kind, p)),
                 "gain_vs_v51_unseen_big": TL.report(test_big, gain(st_big, kind, p)),
                 "gain_vs_v51_build": TL.report(train, gain(st_tr, kind, p)),
                 "control_gain_vs_v51_unseen_all": TL.report(test, gain(st_te, control, pc)),
                 "idea_over_control_unseen_all": TL.report(test, _logp(st_te, kind, p) - _logp(st_te, control, pc)),
                 "unseen_by_covariate_third": LS.by_third(test, st_te[key], gain(st_te, kind, p)),
                 "walk_forward_vs_v51": walk_forward(rows, base_names, kind, test_days, cov)}
        g = grid_fn(kind, p, base, cov)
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
    rep["frozen_margin_shape"] = LS.frozen_margin(rows)
    rep["frozen_lowscores"] = frozen_lowscores(rows)
    text = json.dumps(rep, indent=1, default=str)
    if args.out:
        Path(args.out).write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
