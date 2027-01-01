"""Daily auto-research bench, 1 Jan 2027: two more ideas against the CURRENT V51.

Research only. It never touches a locked record, V49's rules, any sealed V56-V69 rule or
registration, or V51's / V52's live weights; it reads settled games, the local evidence caches and
the stored results, and writes a report. It imports V69's frozen maths (``v69_model``,
``v69_atlas.json``) read-only and changes nothing of V69.

Same data, split, fitting and ranges as ``v51_bench.py`` and the later benches, whose functions
are reused (the evidence rows come from ``v51_bench_beats.load_rows``, the same cache key):
settled games from ``v51_research.settled``, evidence as of 60 minutes before kickoff,
BUILD = the first 60% of Sydney days, UNSEEN = the rest.

"Current V51" = its live validated sources (``weights.json``; refitted by V51's own procedure on
1 Jan 2027 at 08:23 UTC: history, Elo, head-to-head, provider xG, common opponents and rest days,
half-life 180 days) refitted on BUILD days with V51's own ``fit``. Both ideas are a LAYER on top of
that grid, as on 27-31 Dec: V51's weights stay as fitted, and only the idea's own terms are fitted,
on BUILD days, by maximum likelihood.

Both ideas use V69's walk (``v69_model.walk`` over ``v69_data.history``): every finished match is
rated as of 12 am Sydney of its own day, from the results received by then, so no later result is
used. V69's score atlas was fitted once on calendar 2025, before these days.

All settings below were fixed before the first run and were not tuned. The ideas come from the
owner's V51 brief (12 Dec 2026) and were not yet in ``ideas.json``:

``v69_pool``            several exact-score models. V69's results-only forecast (the equal average
                        of its four tables: Claude's ratings, V64's strength and the fading
                        strength, each with the frozen score atlas, and the fading strength without
                        it) pooled into V51's grid like any other V51 source:
                        log q -> (1 - w) log q_V51 + w log q_V69, renormalised. Only games that
                        pass V69's own ``enough_history`` (80 earlier league games, 8 per team in the
                        league) get it; other games keep V51's grid. w in [0, 0.9] (V51's
                        MAX_WEIGHT), prior sd 0.3 (V51's WEIGHT_PRIOR_SD). V69's last cell is
                        "10 or more"; it is used as V51's 10-goal cell. Control: V69's "fading
                        strength, no atlas" table alone, pooled the same way (does the average
                        with the atlas add anything over one plain model?).
``rating_uncertainty``  opponent-adjusted team strength. V69's fading strength model (V64's
                        opponent-adjusted attack and defence with Gemini's fading) keeps a variance
                        for each side's log goal rate; it grows when a team is new or has not
                        played. Is V51 too sure (or too unsure) when the teams are little known?
                        Per game u = sqrt(var_home + var_away), standardised on BUILD games:
                        x = (u - mean) / sd; a game V69 has not rated gets x = 0. Layer:
                        log q -> (1 + t0 + t1 x) log q, renormalised (the form, prior and bounds of
                        ``goal_temperature``, 27 Dec, and ``source_disagreement``, 31 Dec).
                        Control: t0 alone (one temperature for every game).

Placebo, run only when the all-games UNSEEN range is above zero: the idea's per-game input
shuffled between games of the same day, 100 times.

It also re-measures the earlier ideas with their FROZEN weights on later days only (as on 31 Dec),
adds ``source_disagreement`` and ``team_blanks`` (frozen 31 Dec; their V51 base, terms and scale
from ``v51_bench_2026-12-31.json``, days from 31 Dec), and gives the half-time state model a range
from resampling whole days, now that it has more than ten frozen days.

Added after the first run, with no setting changed: the frozen half-time state model against its
frozen control (``half_control``, the same grid without the half-time effect; both fitted on
20 Dec), on the same later days, because the 20 Dec and 31 Dec reports say a gain would need that
check before any switch.

Run: ``python research/auto/v51_bench_v69.py [--cache PATH] [--out PATH]``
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
import v51_model as M  # noqa: E402
import v51_research as R  # noqa: E402
import v69_data as VD  # noqa: E402
import v69_model as N  # noqa: E402

# ------------------------------------------------------------------ pre-specified settings
W_PRIOR_SD = M.WEIGHT_PRIOR_SD        # 0.3, V51's prior for a source weight
W_MAX = M.MAX_WEIGHT                  # 0.9, V51's largest source weight
CONTROL_MODEL = "Fading strength, no atlas"
VAR_HOME, VAR_AWAY = 15, 17           # positions of the fading model's two log-rate variances in V69's numbers
PLACEBO_REPS = 100
FROZEN_DEC31, FROZEN_DEC31_FROM = "v51_bench_2026-12-31.json", "2026-12-31"
G = M.G


# ------------------------------------------------------------------ V69's numbers, read-only

def v69_walk(now):
    """{fixture id (str): V69's numbers before that match}, from the results received by ``now``."""
    hist = VD.history("data", now)
    return {str(k): v for k, v in N.walk(hist).items()}, len(hist)


def v69_tables(rows, x):
    """{fixture id: (average-of-four grid, control grid, enough_history)} for the rows V69 rated."""
    ids = [r["fixture_id"] for r in rows if r["fixture_id"] in x]
    if not ids:
        return {}
    avg, four = N.score_tables([x[i] for i in ids], N.settings())
    ctl = four[CONTROL_MODEL]
    return {i: (np.asarray(avg[k], float), np.asarray(ctl[k], float), bool(N.enough_history(x[i])))
            for k, i in enumerate(ids)}


def _log_grid(g):
    g = np.maximum(np.asarray(g, float), 0.0)
    g = g / g.sum()
    return np.log(np.maximum(g, 1e-15)).ravel()


# ------------------------------------------------------------------ idea 1: V69 pooled into V51

def pool_stack(rows, params, tables, which):
    """which = 0: V69's average of four; 1: the control table."""
    L0 = TL.base_logs(rows, params)
    V = L0.copy()
    has = np.zeros(len(rows), dtype=bool)
    for i, r in enumerate(rows):
        t = tables.get(r["fixture_id"])
        if t is not None and t[2]:
            V[i] = _log_grid(t[which])
            has[i] = True
    return {"L0": L0, "V": V, "has": has, "cell": np.array([LS.L.cell(r["actual"]) for r in rows]), "n": len(rows)}


def pool_logp(st, w, V=None):
    V = st["V"] if V is None else V
    logq = (1.0 - w) * st["L0"] + w * V          # a game without V69 has V = L0: unchanged
    top = logq.max(axis=1, keepdims=True)
    logz = top[:, 0] + np.log(np.exp(logq - top).sum(axis=1))
    return logq[np.arange(st["n"]), st["cell"]] - logz


def fit_pool(st, V=None):
    def objective(w):
        return -float(pool_logp(st, w, V).mean()) + w * w / (2 * W_PRIOR_SD ** 2 * st["n"])
    res = minimize_scalar(objective, bounds=(0.0, W_MAX), method="bounded", options={"xatol": 1e-6})
    return {"w": round(float(res.x), 6)}


def pool_gain(st, p, V=None):
    return pool_logp(st, p["w"], V) - pool_logp(st, 0.0, V)


def pool_grid_fn(p, params, tables, which):
    def g(r):
        base = R._grid(r, params)
        L0 = np.log(np.maximum(base / base.sum(), 1e-15)).ravel()
        t = tables.get(r["fixture_id"])
        logq = (1.0 - p["w"]) * L0 + p["w"] * _log_grid(t[which]) if t is not None and t[2] else L0
        q = np.exp(logq - logq.max())
        return (q / q.sum()).reshape(G, G)
    return g


def pool_walk_forward(rows, base_names, test_days, tables, which=0):
    diffs = []
    for day in test_days:
        train = [r for r in rows if r["day"] < day]
        today = [r for r in rows if r["day"] == day]
        if not today or len(train) < M.MIN_ROWS:
            continue
        b = M.fit(train, active=base_names)["params"]
        p = fit_pool(pool_stack(train, b, tables, which))
        diffs.append(float(pool_gain(pool_stack(today, b, tables, which), p).mean()))
    return BL._wf(diffs)


def pool_placebo(train_rows, train_st, test_rows, test_st, real, seed=41):
    """V69's grids shuffled between games of the same day that have one."""
    rng = np.random.default_rng(seed)
    means, above = [], 0

    def shuffled(rows, st):
        V = st["V"].copy()
        by_day = defaultdict(list)
        for i, r in enumerate(rows):
            if st["has"][i]:
                by_day[r["day"]].append(i)
        for idx in by_day.values():
            V[idx] = st["V"][rng.permutation(idx)]
        return V

    for _ in range(PLACEBO_REPS):
        vtr, vte = shuffled(train_rows, train_st), shuffled(test_rows, test_st)
        p = fit_pool(train_st, vtr)
        g = SH.block_range(test_rows, pool_gain(test_st, p, vte))
        means.append(g["mean"])
        above += g["low_95"] > 0
    return BL._placebo_out(real, means, above)


def alone_vs(rows, st, params):
    """V69 alone against V51 and against the market, on the games that have it (no pooling)."""
    keep = np.where(st["has"])[0]
    if not len(keep):
        return None
    sub = [rows[i] for i in keep]
    v69 = st["V"][keep, st["cell"][keep]]
    v51 = st["L0"][keep, st["cell"][keep]]
    mkt = np.array([_log_grid(r["market"])[LS.L.cell(r["actual"])] for r in sub])
    return {"games": len(sub), "v69_minus_v51": SH.block_range(sub, v69 - v51),
            "v69_minus_market": SH.block_range(sub, v69 - mkt),
            "v51_minus_market": SH.block_range(sub, v51 - mkt)}


# ------------------------------------------------------------------ idea 2: rating uncertainty

def uncertainty(x, fid):
    v = x.get(fid)
    return None if v is None else float(np.sqrt(max(v[VAR_HOME], 0.0) + max(v[VAR_AWAY], 0.0)))


def unc_scale(train, x):
    u = np.array([y for y in (uncertainty(x, r["fixture_id"]) for r in train) if y is not None])
    return float(u.mean()), float(u.std())


def unc_x(rows, x, scale):
    mean, sd = scale
    return np.array([0.0 if (u := uncertainty(x, r["fixture_id"])) is None else (u - mean) / sd for r in rows])


def unc_stack(rows, params, x, scale):
    return {"L0": TL.base_logs(rows, params), "x": unc_x(rows, x, scale),
            "cell": np.array([LS.L.cell(r["actual"]) for r in rows]), "n": len(rows)}


def unc_grid_fn(p, params, x, scale):
    def g(r):
        base = R._grid(r, params)
        L0 = np.log(np.maximum(base / base.sum(), 1e-15)).ravel()
        xx = unc_x([r], x, scale)[0]
        logq = max(1.0 + p.get("t0", 0.0) + p.get("t1", 0.0) * xx, TL.MIN_FACTOR) * L0
        q = np.exp(logq - logq.max())
        return (q / q.sum()).reshape(G, G)
    return g


def unc_walk_forward(rows, base_names, test_days, x):
    diffs = []
    for day in test_days:
        train = [r for r in rows if r["day"] < day]
        today = [r for r in rows if r["day"] == day]
        if not today or len(train) < M.MIN_ROWS:
            continue
        b = M.fit(train, active=base_names)["params"]
        scale = unc_scale(train, x)
        p = TL.fit_layer(unc_stack(train, b, x, scale), "temp")
        diffs.append(float(BL.temp_gain(unc_stack(today, b, x, scale), "temp", p).mean()))
    return BL._wf(diffs)


# ------------------------------------------------------------------ frozen re-checks

def frozen_dec31(rows):
    """source_disagreement and team_blanks as frozen on 31 Dec, against that day's V51, on days from
    31 Dec only."""
    old = json.loads((ROOT / "research/auto" / FROZEN_DEC31).read_text())
    base = {**{p: 0.0 for p in M.PARAMS}, **old["v51_build_fit"]}
    used = [r for r in rows if r["day"] >= FROZEN_DEC31_FROM]
    out = {}
    if not used:
        return out
    days = np.array([r["day"] for r in used])
    scale = tuple(old["disagreement_build_mean_sd"])
    p = old["methods"]["source_disagreement"]["fit"]
    d1 = BL.temp_gain(BL.temp_stack(used, base, scale), "temp", p)
    cov = BL.team_covariates(rows)                 # every game's covariate uses earlier days only
    p2 = old["methods"]["team_blanks"]["fit"]
    d2 = BL.blank_gain(BL.blank_stack(used, base, cov), p2)
    for name, prm, diff in (("source_disagreement", p, d1), ("team_blanks", p2, d2)):
        lo, hi = BB.game_range(diff)
        out[name] = {"from_day": FROZEN_DEC31_FROM, "own_params": prm, "games": len(used),
                     "through_day": max(r["day"] for r in used),
                     "per_day": {d: {"games": int((days == d).sum()), "mean_gain": round(float(diff[days == d].mean()), 5)}
                                 for d in sorted(set(days.tolist()))},
                     "mean_gain": round(float(diff.mean()), 5), "game_low_95": lo, "game_high_95": hi,
                     "note": "too few days for a day range; the game range ignores that games of one day belong together"}
    return out


def frozen_half_days(rows):
    """The half-time state model as frozen on 20 Dec, with a range from resampling whole days."""
    old = json.loads((ROOT / "research/auto" / DE.FROZEN_HALF).read_text())
    base = {**{p: 0.0 for p in M.PARAMS}, **old["v51_build_fit"]}
    new = {**{p: 0.0 for p in M.PARAMS}, **old["methods"]["half_state"]["fit"]}
    used = [r for r in rows if r["day"] >= DE.FROZEN_HALF_FROM and M._has(r, "half_state")]
    if not used:
        return None
    st = M._stack(used)
    diff = M.loglik(st, new) - M.loglik(st, base)
    days = np.array([r["day"] for r in used])
    per_day = [float(diff[days == d].mean()) for d in sorted(set(days.tolist()))]
    return {"from_day": DE.FROZEN_HALF_FROM, "day_range": SH.block_range(used, diff),
            "days_better": int(sum(v > 0 for v in per_day)), "n_days": len(per_day)}


def frozen_half_vs_control(rows):
    """Added after the first run, no setting changed. The half-time state model against its own
    control (the same two-half grid with every half-time multiplier at 1), both with the weights
    frozen on 20 Dec, on days from 20 Dec only: is the later gain due to the half-time state?"""
    old = json.loads((ROOT / "research/auto" / DE.FROZEN_HALF).read_text())
    par = old["half_time_state"]
    if DY.CONTROL not in M.COMPONENTS:                    # in this process only; nothing on disk changes
        M.COMPONENTS = M.COMPONENTS + (DY.CONTROL,)
        M.PARAMS = tuple("w_" + c for c in M.COMPONENTS) + M.COEFS
        M.GROUPS = dict(M.GROUPS, **{DY.CONTROL: ("w_" + DY.CONTROL,)})
    zero = {p: 0.0 for p in M.PARAMS}
    base = {**zero, **old["v51_build_fit"]}
    idea = {**zero, **old["methods"]["half_state"]["fit"]}
    ctl = {**zero, **old["methods"][DY.CONTROL]["fit"]}
    used = [dict(r, comps=dict(r["comps"], **{DY.CONTROL: DY.half_state(r["market"], par, control=True)}))
            for r in rows if r["day"] >= DE.FROZEN_HALF_FROM and M._has(r, "half_state")]
    if not used:
        return None
    st = M._stack(used)
    li, lc, lb = M.loglik(st, idea), M.loglik(st, ctl), M.loglik(st, base)
    days = np.array([r["day"] for r in used])
    out = {"from_day": DE.FROZEN_HALF_FROM, "games": len(used), "control_fit": old["methods"][DY.CONTROL]["fit"]}
    for name, diff in (("half_state_over_v51", li - lb), ("control_over_v51", lc - lb),
                       ("half_state_over_control", li - lc)):
        per_day = [float(diff[days == d].mean()) for d in sorted(set(days.tolist()))]
        out[name] = dict(SH.block_range(used, diff), days_better=int(sum(v > 0 for v in per_day)))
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
    x, n_hist = v69_walk(now)
    tables = v69_tables(rows, x)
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

    ptr, pte = pool_stack(train, base, tables, 0), pool_stack(test, base, tables, 0)
    ctr, cte = pool_stack(train, base, tables, 1), pool_stack(test, base, tables, 1)
    scale = unc_scale(train, x)
    utr, ute = unc_stack(train, base, x, scale), unc_stack(test, base, x, scale)

    def rated(rs):
        return int(sum(r["fixture_id"] in x for r in rs))

    rep = {"generated_for": "auto research 2027-01-01", "written_at_utc": now.isoformat(),
           "half_life": half_life, "v51_sources": base_groups, "v51_fitted_at_utc": live.get("fitted_at_utc"),
           "games": len(rows), "build_days": f"{days[0]} to {days[days.index(split) - 1]}",
           "n_build_days": days.index(split), "unseen_days": f"{split} to {days[-1]}",
           "n_unseen_days": len(test_days), "build_games": len(train), "unseen_games": len(test),
           "unseen_big_games": len(big),
           "v69": {"history_results": n_hist, "atlas_fitted_on": N.settings()["fitted_on"],
                   "rated_build": rated(train), "rated_unseen": rated(test),
                   "enough_history_build": int(ptr["has"].sum()), "enough_history_unseen": int(pte["has"].sum()),
                   "enough_history_unseen_big": int(pte["has"][big].sum()) if big else 0,
                   "uncertainty_build_mean_sd": [round(scale[0], 4), round(scale[1], 4)]},
           "v51_build_fit": {k: v for k, v in base.items() if v}, "v52_layer_build_fit": base_layer,
           "v51_vs_market_unseen": B.gain_vs(test, base, {}),
           "v52_vs_v51_unseen": SH.block_range(test, lp52 - SH.log_probs(test, grids["v51"])),
           "v52_note": "V52's Dixon-Coles pool only; its goal-line term (V54) has no BUILD days to be fitted on",
           "v69_alone_build": alone_vs(train, ptr, base), "v69_alone_unseen": alone_vs(test, pte, base),
           "counts_by_uncertainty_build": BL.dis_counts(utr),
           "counts_by_uncertainty_unseen": BL.dis_counts(ute),
           "methods": {}}

    # idea 1: V69 pooled into V51
    p = fit_pool(ptr)
    pc = fit_pool(ctr)
    keep = np.where(pte["has"])[0]
    e = {"status": "tested", "fit": p, "control": CONTROL_MODEL, "control_fit": pc,
         "gain_vs_v51_unseen_all": TL.report(test, pool_gain(pte, p)),
         "gain_vs_v51_unseen_big": TL.report(test_big, pool_gain(sub(pte), p)) if big else None,
         "gain_vs_v51_unseen_games_with_it": TL.report([test[i] for i in keep], pool_gain(pte, p)[keep]),
         "gain_vs_v51_build": TL.report(train, pool_gain(ptr, p)),
         "control_gain_vs_v51_unseen_all": TL.report(test, pool_gain(cte, pc)),
         "idea_over_control_unseen_all": TL.report(test, pool_logp(pte, p["w"]) - pool_logp(cte, pc["w"])),
         "walk_forward_vs_v51": pool_walk_forward(rows, base_names, test_days, tables)}
    g = pool_grid_fn(p, base, tables, 0)
    grids["v69_pool"] = g
    e["gain_vs_v52_unseen_all"] = SH.block_range(test, SH.log_probs(test, g) - lp52)
    if e["gain_vs_v51_unseen_all"]["low_95"] > 0:
        e["placebo"] = pool_placebo(train, ptr, test, pte, e["gain_vs_v51_unseen_all"])
    rep["methods"]["v69_pool"] = e

    # idea 2: rating uncertainty
    p = TL.fit_layer(utr, "temp")
    pc = TL.fit_layer(utr, "temp0")
    e = {"status": "tested", "fit": p, "control": "temp0", "control_fit": pc,
         "gain_vs_v51_unseen_all": TL.report(test, BL.temp_gain(ute, "temp", p)),
         "gain_vs_v51_unseen_big": TL.report(test_big, BL.temp_gain(sub(ute), "temp", p)) if big else None,
         "gain_vs_v51_build": TL.report(train, BL.temp_gain(utr, "temp", p)),
         "control_gain_vs_v51_unseen_all": TL.report(test, BL.temp_gain(ute, "temp0", pc)),
         "idea_over_control_unseen_all": TL.report(test, TL._logp(ute, "temp", p) - TL._logp(ute, "temp0", pc)),
         "unseen_by_covariate_third": LS.by_third(test, ute["x"], BL.temp_gain(ute, "temp", p)),
         "walk_forward_vs_v51": unc_walk_forward(rows, base_names, test_days, x)}
    g = unc_grid_fn(p, base, x, scale)
    grids["rating_uncertainty"] = g
    e["gain_vs_v52_unseen_all"] = SH.block_range(test, SH.log_probs(test, g) - lp52)
    if e["gain_vs_v51_unseen_all"]["low_95"] > 0:
        e["placebo"] = BL.temp_placebo(train, utr, test, ute, e["gain_vs_v51_unseen_all"])
    rep["methods"]["rating_uncertainty"] = e

    # doubles, one a day (best five-line coverage of the day), on UNSEEN and on BUILD days
    rep["doubles_unseen_big"] = B.daily_doubles(test, grids, "big")
    rep["doubles_unseen_all"] = B.daily_doubles(test, grids, "all")
    rep["doubles_build_all"] = B.daily_doubles(train, grids, "all")

    rep["frozen_league_shape"] = DY.frozen(rows_shape, "league_shape", DE.FROZEN_SHAPE, DE.FROZEN_SHAPE_FROM)
    rep["frozen_missing_regulars"] = DY.frozen(rows, "missing_regulars", DE.FROZEN_REG, DE.FROZEN_REG_FROM,
                                               keep=SQ.received_before_lock)
    rep["frozen_half_state"] = DY.frozen(rows, "half_state", DE.FROZEN_HALF, DE.FROZEN_HALF_FROM)
    rep["frozen_half_state_day_range"] = frozen_half_days(rows)
    rep["frozen_goal_temperature"] = MG.frozen_temperature(rows)
    rep["frozen_margin_shape"] = LS.frozen_margin(rows)
    rep["frozen_lowscores"] = LG.frozen_lowscores(rows)
    rep["frozen_leagues"] = BL.frozen_leagues(rows)
    rep["frozen_dec31"] = frozen_dec31(rows)
    rep["frozen_half_state_vs_control"] = frozen_half_vs_control(rows)   # last: it registers the control in-process
    text = json.dumps(rep, indent=1, default=str)
    if args.out:
        Path(args.out).write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
