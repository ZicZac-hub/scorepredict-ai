"""Daily auto-research bench, 31 Dec 2026: two more ideas against the CURRENT V51.

Research only. It never touches a locked record, V49's rules, any sealed V56-V68 rule or
registration, or V51's / V52's live weights; it reads settled games and the local evidence
caches and writes a report.

Same data, split, fitting and ranges as ``v51_bench.py`` and the later benches, whose functions
are reused (the evidence rows come from ``v51_bench_beats.load_rows``, the same cache key):
settled games from ``v51_research.settled``, evidence as of 60 minutes before kickoff,
BUILD = the first 60% of Sydney days, UNSEEN = the rest.

"Current V51" = its live validated sources (``weights.json``; refitted by V51's own procedure on
31 Dec at 07:58 UTC: history, venue, head-to-head, provider xG, similar opponents, injuries and
temperature, half-life 180 days) refitted on BUILD days with V51's own ``fit``. Both ideas are a
LAYER on top of that grid, as on 27-30 Dec: V51's weights stay as fitted, and only the idea's own
terms are fitted, on BUILD days, by maximum likelihood.

All settings below were fixed before the first run and were not tuned. The ideas come from the
owner's V51 brief (12 Dec 2026) and were not yet in ``ideas.json``:

``source_disagreement``  several exact-score models. V51 pools the bookmakers with its team-history
                         source. When the two disagree a lot, is V51's grid too sharp (or too
                         flat)? Per game, d = total-variation distance between the market grid and
                         V51's team-history grid (half the sum of absolute cell differences),
                         standardised on BUILD games: x = (d - mean) / sd. Games without a history
                         grid get x = 0. Layer: log q -> (1 + t0 + t1 x) log q, renormalised (the
                         form, prior and bounds of ``goal_temperature``, 27 Dec). Control: t0
                         alone (one temperature for every game).
``team_blanks``          attack v defence match-ups. Do sides that failed to score more often than
                         their prices said keep doing so, and do sides that kept more clean sheets
                         than priced keep doing so? Per team, from its settled games on EARLIER
                         Sydney days only (the price store, every league): attack blanks B against
                         the price-expected blanks E (sum of the market's chance that the team
                         scores 0), clean sheets C against F likewise; shrunk log ratios
                         z_att = log((B + K) / (E + K)), z_def = log((C + K) / (F + K)), K = 3
                         expected blanks' worth. Per game, the home side's zero-goal covariate
                         x_h = (z_att(home) + z_def(away)) / 2, the away side's
                         x_a = (z_att(away) + z_def(home)) / 2. Layer:
                         log q(h, a) += (b0 + b1 x_h) [h = 0] + (b0 + b1 x_a) [a = 0],
                         renormalised. b1 = 1 scales the zero-goal cells by the shrunk ratios.
                         Control: b0 alone (one zero-goal tilt for both sides of every game).

Priors: constant terms (t0, b0) use V51's prior for its draw and temperature terms (sd 0.3);
``t1`` keeps the goal_temperature prior (sd 0.3, its x is standardised); ``b1`` uses V51's prior for
its coefficient terms (sd 1.0), whose natural size is 1 here. Bounds: V51's bound for c_temp
(+-0.5) on the temperature terms, V51's bound for a tilt (+-3) on the zero-goal terms.

Placebo, run only when the all-games UNSEEN range is above zero: the idea's covariate shuffled
between games of the same day, 100 times; the control's term stays, the idea's part breaks.

It also re-measures the earlier ideas with their FROZEN weights on later days only:
``league_shape`` (frozen 18 Dec), ``missing_regulars`` (frozen 19 Dec, only injury lists
received before the lock), ``half_state`` (frozen 20 Dec), ``goal_temperature`` (frozen 27 Dec),
``margin_shape`` (frozen 28 Dec), ``dc_goal_level`` / ``draw_closeness`` (frozen 29 Dec) and
``league_goal_level`` / ``league_home_edge`` (frozen 30 Dec; their V51 base and terms from
``v51_bench_2026-12-30.json``, days from 30 Dec).

Run: ``python research/auto/v51_bench_blanks.py [--cache PATH] [--out PATH]``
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
import v51_bench_leagues as LG  # noqa: E402
import v51_bench_lowscores as LS  # noqa: E402
import v51_bench_margins as MG  # noqa: E402
import v51_bench_pools as P  # noqa: E402
import v51_bench_shapes as SH  # noqa: E402
import v51_bench_squad as SQ  # noqa: E402
import v51_bench_tilts as TL  # noqa: E402
import v51_model as M  # noqa: E402
import v51_research as R  # noqa: E402

# ------------------------------------------------------------------ pre-specified settings
K_BLANKS = 3.0                       # a team's blank / clean-sheet ratio shrunk by 3 expected blanks
CONST_PRIOR_SD = M.DRAW_PRIOR_SD     # 0.3, V51's prior for its draw and temperature terms
COEF_PRIOR_SD = M.COEF_PRIOR_SD      # 1.0, V51's prior for its coefficient terms
TILT_BOUND = 3.0                     # V51's bound for a tilt
PLACEBO_REPS = 100
FROZEN_LEAGUE, FROZEN_LEAGUE_FROM = "v51_bench_2026-12-30.json", "2026-12-30"
G = M.G
CELLS = G * G
_H, _A = np.divmod(np.arange(CELLS), G)
HOME_ZERO = (_H == 0).astype(float)
AWAY_ZERO = (_A == 0).astype(float)
TERMS = {"blank": ("b0", "b1"), "blank0": ("b0",)}


# ------------------------------------------------------------------ idea 1: source disagreement

def _norm_grid(m):
    m = np.asarray(m, dtype=float)
    return m / m.sum()


def disagreement(r):
    """Total-variation distance between the market grid and V51's team-history grid, or None."""
    hist = (r.get("comps") or {}).get("history")
    if hist is None:
        return None
    return 0.5 * float(np.abs(_norm_grid(r["market"]) - _norm_grid(hist)).sum())


def dis_scale(train):
    d = np.array([x for x in (disagreement(r) for r in train) if x is not None])
    return float(d.mean()), float(d.std())


def dis_x(rows, scale):
    mean, sd = scale
    return np.array([0.0 if (d := disagreement(r)) is None else (d - mean) / sd for r in rows])


def temp_stack(rows, params, scale):
    return {"L0": TL.base_logs(rows, params), "x": dis_x(rows, scale),
            "cell": np.array([LS.L.cell(r["actual"]) for r in rows]), "n": len(rows)}


def temp_gain(st, kind, p, x=None):
    return TL._logp(st, kind, p, x=x) - TL._logp(st, kind, {}, x=x)


def temp_grid_fn(kind, p, params, scale):
    def g(r):
        base = R._grid(r, params)
        L0 = np.log(np.maximum(base / base.sum(), 1e-15)).ravel()
        x = dis_x([r], scale)[0]
        logq = max(1.0 + p.get("t0", 0.0) + p.get("t1", 0.0) * x, TL.MIN_FACTOR) * L0
        q = np.exp(logq - logq.max())
        return (q / q.sum()).reshape(G, G)
    return g


def temp_walk_forward(rows, base_names, test_days):
    diffs = []
    for day in test_days:
        train = [r for r in rows if r["day"] < day]
        today = [r for r in rows if r["day"] == day]
        if not today or len(train) < M.MIN_ROWS:
            continue
        b = M.fit(train, active=base_names)["params"]
        scale = dis_scale(train)
        p = TL.fit_layer(temp_stack(train, b, scale), "temp")
        diffs.append(float(temp_gain(temp_stack(today, b, scale), "temp", p).mean()))
    return _wf(diffs)


def _wf(diffs):
    if not diffs:
        return {"days": 0}
    rng = np.random.default_rng(7)
    boots = sorted(float(np.mean(rng.choice(diffs, len(diffs)))) for _ in range(2000))
    return {"days": len(diffs), "mean_daily_gain": round(float(np.mean(diffs)), 5),
            "low_95": round(boots[50], 5), "high_95": round(boots[1949], 5),
            "days_better": int(sum(d > 0 for d in diffs))}


def dis_counts(st):
    """In each third of the disagreement: V51's average chance of the real score and its average
    chance of its own top score (too sharp if the second runs ahead of the first)."""
    q = np.exp(st["L0"])
    real = q[np.arange(st["n"]), st["cell"]]
    top = q.max(axis=1)
    top_hit = q.argmax(axis=1) == st["cell"]
    out = {}
    for name, keep in LS._thirds(st["x"]):
        out[name] = {"games": int(keep.sum()), "x_mean": round(float(st["x"][keep].mean()), 3),
                     "top_score": {"expected_hits": round(float(top[keep].sum()), 1), "real_hits": int(top_hit[keep].sum())},
                     "mean_chance_of_real_score": round(float(real[keep].mean()), 4)}
    return out


# ------------------------------------------------------------------ idea 2: team blanks

def _zero_chances(r):
    m = _norm_grid(r["market"])
    return float(m[0, :].sum()), float(m[:, 0].sum())      # P(home scores 0), P(away scores 0)


def team_covariates(rows):
    """Per game (by fixture id): x_h, x_a from both teams' games on EARLIER Sydney days only."""
    by_day = defaultdict(list)
    for r in rows:
        by_day[r["day"]].append(r)
    led = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0, 0])     # B, E, C, F, games
    out = {}

    def z(team):
        b, e, c, f, n = led[str(team)]
        return float(np.log((b + K_BLANKS) / (e + K_BLANKS))), float(np.log((c + K_BLANKS) / (f + K_BLANKS))), n

    for day in sorted(by_day):
        for r in by_day[day]:
            h, a = r["teams"]
            ah, dh, nh = z(h)
            aa, da, na = z(a)
            out[r["fixture_id"]] = {"x_h": 0.5 * (ah + da), "x_a": 0.5 * (aa + dh), "n_h": nh, "n_a": na}
        for r in by_day[day]:                          # this day's results join only afterwards
            h, a = (str(t) for t in r["teams"])
            p0h, p0a = _zero_chances(r)
            hg, ag = r["actual"]
            for team, own0, opp0, scored, conceded in ((h, p0h, p0a, hg, ag), (a, p0a, p0h, ag, hg)):
                v = led[team]
                v[0] += scored == 0
                v[1] += own0
                v[2] += conceded == 0
                v[3] += opp0
                v[4] += 1
    return out


def blank_stack(rows, params, cov):
    c = [cov[r["fixture_id"]] for r in rows]
    return {"L0": TL.base_logs(rows, params), "xh": np.array([x["x_h"] for x in c]),
            "xa": np.array([x["x_a"] for x in c]), "nmin": np.array([min(x["n_h"], x["n_a"]) for x in c]),
            "cell": np.array([LS.L.cell(r["actual"]) for r in rows]), "n": len(rows)}


def _blank_shift(st, p, xh=None, xa=None):
    xh = st["xh"] if xh is None else xh
    xa = st["xa"] if xa is None else xa
    b0, b1 = p.get("b0", 0.0), p.get("b1", 0.0)
    return (b0 + b1 * xh)[:, None] * HOME_ZERO[None, :] + (b0 + b1 * xa)[:, None] * AWAY_ZERO[None, :]


def _blank_logp(st, p, xh=None, xa=None):
    logq = st["L0"] + _blank_shift(st, p, xh, xa)
    top = logq.max(axis=1, keepdims=True)
    logz = top[:, 0] + np.log(np.exp(logq - top).sum(axis=1))
    return logq[np.arange(st["n"]), st["cell"]] - logz


def fit_blank(st, kind, xh=None, xa=None):
    from v49_dc_challenger import _nelder_mead
    names = TERMS[kind]

    def objective(v):
        p = dict(zip(names, v))
        bad = sum(max(0.0, abs(val) - TILT_BOUND) for val in p.values())
        if bad:
            return 10.0 + bad
        pen = sum(val * val / (2 * (CONST_PRIOR_SD if k == "b0" else COEF_PRIOR_SD) ** 2 * st["n"])
                  for k, val in p.items())
        return -float(_blank_logp(st, p, xh, xa).mean()) + pen

    v = _nelder_mead(objective, [0.0] * len(names), step=0.05, iters=600)
    return {k: round(float(min(max(val, -TILT_BOUND), TILT_BOUND)), 6) for k, val in zip(names, v)}


def blank_gain(st, p, xh=None, xa=None):
    return _blank_logp(st, p, xh, xa) - _blank_logp(st, {}, xh, xa)


def blank_grid_fn(p, params, cov):
    def g(r):
        st = blank_stack([r], params, cov)
        logq = st["L0"][0] + _blank_shift(st, p)[0]
        q = np.exp(logq - logq.max())
        return (q / q.sum()).reshape(G, G)
    return g


def blank_walk_forward(rows, base_names, test_days, cov):
    diffs = []
    for day in test_days:
        train = [r for r in rows if r["day"] < day]
        today = [r for r in rows if r["day"] == day]
        if not today or len(train) < M.MIN_ROWS:
            continue
        b = M.fit(train, active=base_names)["params"]
        p = fit_blank(blank_stack(train, b, cov), "blank")
        diffs.append(float(blank_gain(blank_stack(today, b, cov), p).mean()))
    return _wf(diffs)


def blank_counts(st):
    """In each third of x_h (home side) and x_a (away side): real blanks against V51-expected."""
    q = np.exp(st["L0"])
    p0h, p0a = (q * HOME_ZERO).sum(axis=1), (q * AWAY_ZERO).sum(axis=1)
    real_h, real_a = _H[st["cell"]] == 0, _A[st["cell"]] == 0
    out = {}
    for side, x, exp, real in (("home", st["xh"], p0h, real_h), ("away", st["xa"], p0a, real_a)):
        out[side] = {}
        for name, keep in LS._thirds(x):
            out[side][name] = {"games": int(keep.sum()), "x_mean": round(float(x[keep].mean()), 4),
                               "blanks": {"expected": round(float(exp[keep].sum()), 1), "real": int(real[keep].sum())}}
    return out


def blank_by_third(rows, st, diff):
    x = 0.5 * (st["xh"] + st["xa"])
    return LS.by_third(rows, x, diff)


# ------------------------------------------------------------------ placebo

def _shuffle_by_day(rows, rng, *arrays):
    by_day = defaultdict(list)
    for i, r in enumerate(rows):
        by_day[r["day"]].append(i)
    out = [a.copy() for a in arrays]
    for idx in by_day.values():
        perm = rng.permutation(idx)
        for a, o in zip(arrays, out):
            o[idx] = a[perm]
    return out


def blank_placebo(train_rows, train_st, test_rows, test_st, real, seed=31):
    """Whole-game covariate pairs (x_h, x_a) shuffled between games of the same day."""
    rng = np.random.default_rng(seed)
    means, above = [], 0
    for _ in range(PLACEBO_REPS):
        th, ta = _shuffle_by_day(train_rows, rng, train_st["xh"], train_st["xa"])
        eh, ea = _shuffle_by_day(test_rows, rng, test_st["xh"], test_st["xa"])
        p = fit_blank(train_st, "blank", th, ta)
        g = SH.block_range(test_rows, blank_gain(test_st, p, eh, ea))
        means.append(g["mean"])
        above += g["low_95"] > 0
    return _placebo_out(real, means, above)


def temp_placebo(train_rows, train_st, test_rows, test_st, real, seed=32):
    rng = np.random.default_rng(seed)
    means, above = [], 0
    for _ in range(PLACEBO_REPS):
        (xtr,) = _shuffle_by_day(train_rows, rng, train_st["x"])
        (xte,) = _shuffle_by_day(test_rows, rng, test_st["x"])
        p = TL.fit_layer(train_st, "temp", x=xtr)
        g = SH.block_range(test_rows, temp_gain(test_st, "temp", p, x=xte))
        means.append(g["mean"])
        above += g["low_95"] > 0
    return _placebo_out(real, means, above)


def _placebo_out(real, means, above):
    return {"reps": PLACEBO_REPS, "real_mean": real["mean"],
            "shuffles_as_good": int(sum(m >= real["mean"] for m in means)),
            "p": round((1 + sum(m >= real["mean"] for m in means)) / (PLACEBO_REPS + 1), 4),
            "shuffles_with_range_above_zero": int(above), "shuffle_mean": round(float(np.mean(means)), 5)}


# ------------------------------------------------------------------ frozen re-checks

def frozen_leagues(rows):
    """league_goal_level and league_home_edge as frozen on 30 Dec, against that day's V51, on days
    from 30 Dec only."""
    old = json.loads((ROOT / "research/auto" / FROZEN_LEAGUE).read_text())
    base = {**{p: 0.0 for p in M.PARAMS}, **old["v51_build_fit"]}
    used = [r for r in rows if r["day"] >= FROZEN_LEAGUE_FROM]
    out = {}
    if not used:
        return out
    cov = LG.league_covariates(rows)                     # every game's covariate uses earlier days only
    st = LG.stack(used, base, cov)
    days = np.array([r["day"] for r in used])
    for name, kind in (("league_goal_level", "goal"), ("league_home_edge", "edge")):
        p = old["methods"][name]["fit"]
        diff = LG.gain(st, kind, p)
        lo, hi = BB.game_range(diff)
        out[name] = {"from_day": FROZEN_LEAGUE_FROM, "own_params": p, "games": len(used),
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
    big = [i for i, r in enumerate(test) if r["big"]]
    test_big = [test[i] for i in big]

    def sub(st):
        return {k: (v[big] if isinstance(v, np.ndarray) else len(big)) for k, v in st.items()}

    scale = dis_scale(train)
    dtr, dte = temp_stack(train, base, scale), temp_stack(test, base, scale)
    cov = team_covariates(rows)
    btr, bte = blank_stack(train, base, cov), blank_stack(test, base, cov)
    rep = {"generated_for": "auto research 2026-12-31", "written_at_utc": datetime.now(timezone.utc).isoformat(),
           "half_life": half_life, "v51_sources": base_groups, "v51_fitted_at_utc": live.get("fitted_at_utc"),
           "games": len(rows), "build_days": f"{days[0]} to {days[days.index(split) - 1]}",
           "n_build_days": days.index(split), "unseen_days": f"{split} to {days[-1]}",
           "n_unseen_days": len(test_days), "build_games": len(train), "unseen_games": len(test),
           "unseen_big_games": len(big),
           "disagreement_build_mean_sd": [round(scale[0], 4), round(scale[1], 4)],
           "games_with_history_grid": {"build": int(sum(disagreement(r) is not None for r in train)),
                                       "unseen": int(sum(disagreement(r) is not None for r in test))},
           "k_blanks": K_BLANKS,
           "team_history": {"build_games_both_sides_earlier": int((btr["nmin"] > 0).sum()),
                            "unseen_games_both_sides_earlier": int((bte["nmin"] > 0).sum()),
                            "unseen_median_min_earlier_games": float(np.median(bte["nmin"])),
                            "unseen_xh_sd": round(float(bte["xh"].std()), 4)},
           "v51_build_fit": {k: v for k, v in base.items() if v}, "v52_layer_build_fit": base_layer,
           "v51_vs_market_unseen": B.gain_vs(test, base, {}),
           "v52_vs_v51_unseen": SH.block_range(test, lp52 - SH.log_probs(test, grids["v51"])),
           "v52_note": "V52's Dixon-Coles pool only; its goal-line term (V54) has no BUILD days to be fitted on",
           "counts_by_disagreement_build": dis_counts(dtr),
           "counts_by_disagreement_unseen": dis_counts(dte),
           "blank_counts_build": blank_counts(btr),
           "blank_counts_unseen": blank_counts(bte),
           "methods": {}}

    # idea 1: source disagreement
    p = TL.fit_layer(dtr, "temp")
    pc = TL.fit_layer(dtr, "temp0")
    e = {"status": "tested", "fit": p, "control": "temp0", "control_fit": pc,
         "gain_vs_v51_unseen_all": TL.report(test, temp_gain(dte, "temp", p)),
         "gain_vs_v51_unseen_big": TL.report(test_big, temp_gain(sub(dte), "temp", p)),
         "gain_vs_v51_build": TL.report(train, temp_gain(dtr, "temp", p)),
         "control_gain_vs_v51_unseen_all": TL.report(test, temp_gain(dte, "temp0", pc)),
         "idea_over_control_unseen_all": TL.report(test, TL._logp(dte, "temp", p) - TL._logp(dte, "temp0", pc)),
         "unseen_by_covariate_third": LS.by_third(test, dte["x"], temp_gain(dte, "temp", p)),
         "walk_forward_vs_v51": temp_walk_forward(rows, base_names, test_days)}
    g = temp_grid_fn("temp", p, base, scale)
    grids["source_disagreement"] = g
    e["gain_vs_v52_unseen_all"] = SH.block_range(test, SH.log_probs(test, g) - lp52)
    if e["gain_vs_v51_unseen_all"]["low_95"] > 0:
        e["placebo"] = temp_placebo(train, dtr, test, dte, e["gain_vs_v51_unseen_all"])
    rep["methods"]["source_disagreement"] = e

    # idea 2: team blanks
    p = fit_blank(btr, "blank")
    pc = fit_blank(btr, "blank0")
    e = {"status": "tested", "fit": p, "control": "blank0", "control_fit": pc,
         "gain_vs_v51_unseen_all": TL.report(test, blank_gain(bte, p)),
         "gain_vs_v51_unseen_big": TL.report(test_big, blank_gain(sub(bte), p)),
         "gain_vs_v51_build": TL.report(train, blank_gain(btr, p)),
         "control_gain_vs_v51_unseen_all": TL.report(test, blank_gain(bte, pc)),
         "idea_over_control_unseen_all": TL.report(test, _blank_logp(bte, p) - _blank_logp(bte, pc)),
         "unseen_by_covariate_third": blank_by_third(test, bte, blank_gain(bte, p)),
         "walk_forward_vs_v51": blank_walk_forward(rows, base_names, test_days, cov)}
    g = blank_grid_fn(p, base, cov)
    grids["team_blanks"] = g
    e["gain_vs_v52_unseen_all"] = SH.block_range(test, SH.log_probs(test, g) - lp52)
    if e["gain_vs_v51_unseen_all"]["low_95"] > 0:
        e["placebo"] = blank_placebo(train, btr, test, bte, e["gain_vs_v51_unseen_all"])
    rep["methods"]["team_blanks"] = e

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
    rep["frozen_lowscores"] = LG.frozen_lowscores(rows)
    rep["frozen_leagues"] = frozen_leagues(rows)
    text = json.dumps(rep, indent=1, default=str)
    if args.out:
        Path(args.out).write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
