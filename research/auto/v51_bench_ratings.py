"""Daily auto-research bench, 21 Dec 2026: three more ideas against the CURRENT V51.

Research only. It never touches a locked record, V49's rules, V56's / V57's sealed rules or
V51's / V52's live weights; it reads settled games and the local evidence caches and writes a
report.

Same data, split, fitting and ranges as ``v51_bench.py``, ``v51_bench_shapes.py``,
``v51_bench_squad.py`` and ``v51_bench_dynamics.py``, whose functions are reused: settled games
from ``v51_research.settled``, evidence as of 60 minutes before kickoff, BUILD = the first 60% of
Sydney days, UNSEEN = the rest, every weight fitted on BUILD days only with ``v51_model.fit``
(prior pulling to zero).

"Current V51" = its live validated sources (``weights.json``) refitted on BUILD days. That
source list was itself chosen on all days, UNSEEN ones included, which favours V51, not the new
ideas.

All settings below were fixed before the first run and were not tuned. The ideas come from the
owner's V51 brief (12 Dec 2026) and were not yet in ``ideas.json``:

``pi_rating``    opponent-adjusted team strength, dynamic. Pi-ratings (Constantinou & Fenton,
                 2013): every team has a home and an away rating, updated after each stored game
                 by the error in goal difference with diminishing returns; the other venue's
                 rating learns a share of each change. The published parameters are used as
                 they are (learning rate 0.035, cross-venue share 0.7, b = 10, c = 3). The
                 ratings give the expected goal difference; the total goals are the market's.
                 Ten stored games per side needed (as V51's Elo).
``h2h_draws``    head-to-head. Does a pair that drew often in its past meetings draw more than
                 the strengths expect? Draws in the stored meetings (two-year half-life, as
                 V51's head-to-head) against the draw chance V51's history strengths gave each
                 meeting, shrunk by six meetings' worth of "as expected", capped at 0.5-2.0.
                 The draw scores of the market's grid are multiplied by that ratio. Three
                 meetings needed.
``com_copula``   several exact-score models. Conway-Maxwell-Poisson goals (one dispersion for
                 every team: below 1 more spread than Poisson, above 1 less) joined by a Frank
                 copula (one dependence for every match), both at the market's expected goals.
                 The two shape numbers are the maximum-likelihood values on BUILD games over a
                 fixed grid (dispersion 0.70-1.50 in steps of 0.02, dependence -3.0 to 3.0 in
                 steps of 0.1). Control ``pois_control`` is the same grid at dispersion 1 and
                 dependence 0 (independent Poisson at the market's goals): a gain the control
                 shares is not due to the shape numbers.

Every idea whose range is above zero is followed by a placebo test (``--placebo``, the same
shuffle as ``v51_bench_dynamics.placebo``).

It also re-measures the earlier promising ideas with their FROZEN weights on later days only:
``half_state`` (frozen 20 Dec, its half-time multipliers as stored that day), ``missing_regulars``
(frozen 19 Dec, only injury lists received before the lock) and ``league_shape`` (frozen 18 Dec).

Run: ``python research/auto/v51_bench_ratings.py [--cache PATH] [--out PATH] [--placebo NAME --reps N]``
"""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
import argparse
import json
import math
import os
import pickle
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import v47_pro_five as V  # noqa: E402
import v49_dc_challenger as C  # noqa: E402
import v51_bench as B  # noqa: E402
import v51_bench_dynamics as DY  # noqa: E402
import v51_bench_shapes as SH  # noqa: E402
import v51_bench_squad as SQ  # noqa: E402
import v51_full_evidence as F  # noqa: E402
import v51_model as M  # noqa: E402
import v51_research as R  # noqa: E402
import v51_sources as S  # noqa: E402
import v52_model as L  # noqa: E402

# ------------------------------------------------------------------ pre-specified settings
PI_LAMBDA = 0.035           # Constantinou & Fenton (2013), as published
PI_GAMMA = 0.7
PI_B = 10.0
PI_C = 3.0
PI_MIN_GAMES = M.MIN_ELO_GAMES
H2H_DRAW_PRIOR = 6.0        # meetings' worth of "as expected"
H2H_DRAW_MIN = 3
H2H_DRAW_CAP = (0.5, 2.0)
NU_GRID = np.round(np.arange(0.70, 1.5001, 0.02), 2)
KAPPA_GRID = np.round(np.arange(-3.0, 3.0001, 0.1), 1)
FROZEN_SHAPE, FROZEN_SHAPE_FROM = "v51_bench_2026-12-18.json", "2026-12-18"
FROZEN_REG, FROZEN_REG_FROM = "v51_bench_2026-12-19.json", "2026-12-19"
FROZEN_HALF, FROZEN_HALF_FROM = "v51_bench_2026-12-20.json", "2026-12-20"
GRIDS = ("pi_rating", "h2h_draws", "com_copula")
CONTROL = "pois_control"
NEW = GRIDS

G = M.G
_K = np.arange(G)
_LOGFACT = np.array([math.lgamma(k + 1) for k in _K])
_DIAG = np.eye(G, dtype=bool)


def extend_model():
    """Add the ideas (and the three frozen ones) in this process only; nothing on disk changes."""
    if GRIDS[0] in M.COMPONENTS:
        return
    M.COMPONENTS = M.COMPONENTS + GRIDS + (CONTROL, "half_state", "league_shape")
    M.EFFECTS = dict(M.EFFECTS, a_reg=("reg_h", "reg_a"), d_reg=("reg_a", "reg_h"))
    M.FEATURE_NAMES = M.FEATURE_NAMES + ("reg_h", "reg_a")
    M.COEFS = tuple(M.EFFECTS) + ("c_draw", "c_temp")
    M.PARAMS = tuple("w_" + c for c in M.COMPONENTS) + M.COEFS
    M.GROUPS = dict(M.GROUPS, missing_regulars=("a_reg", "d_reg"),
                    **{n: ("w_" + n,) for n in GRIDS + (CONTROL, "half_state", "league_shape")})
    M.GROUP_FLAGS = dict(M.GROUP_FLAGS, missing_regulars="has_regulars")


# ------------------------------------------------------------------ pi-ratings

def _pi_gd(rating):
    return math.copysign(PI_B ** (abs(rating) / PI_C) - 1.0, rating)


def pi_ratings(games, kickoff):
    """{team: [home rating, away rating]} and games per team, from games before ``kickoff``."""
    rating = defaultdict(lambda: [0.0, 0.0])
    count = defaultdict(int)
    for _, h, a, hg, ag in M._clean(games, kickoff):           # chronological
        rh, ra = rating[h], rating[a]
        err = (hg - ag) - (_pi_gd(rh[0]) - _pi_gd(ra[1]))
        psi = math.copysign(PI_C * math.log10(1.0 + abs(err)), err)
        dh, da = psi * PI_LAMBDA, -psi * PI_LAMBDA
        rh[0] += dh
        rh[1] += dh * PI_GAMMA
        ra[1] += da
        ra[0] += da * PI_GAMMA
        count[h] += 1
        count[a] += 1
    return rating, count


def pi_rating(games, hid, aid, kickoff, market):
    rating, count = pi_ratings(games, kickoff)
    if min(count.get(hid, 0), count.get(aid, 0)) < PI_MIN_GAMES:
        return None, None
    gd = _pi_gd(rating[hid][0]) - _pi_gd(rating[aid][1])
    total = sum(M.expected_goals(market))
    lh, la = (total + gd) / 2.0, (total - gd) / 2.0
    return M.dc_matrix(min(max(lh, 0.1), 6.0), min(max(la, 0.1), 6.0)), gd


# ------------------------------------------------------------------ head-to-head draws

def h2h_draws(games, strength, hid, aid, kickoff, market):
    att, dfn, mu, home = strength["att"], strength["def"], strength["mu"], strength["home"]
    cutoff = M._ts(kickoff)
    obs = exp = n = 0.0
    for t, h, a, hg, ag in M._clean(games, kickoff):
        if {h, a} != {hid, aid}:
            continue
        w = 0.5 ** ((cutoff - t) / 86400.0 / M.H2H_HALF_LIFE)
        lh = min(max(math.exp(mu + home + att.get(h, 0.0) - dfn.get(a, 0.0)), 0.05), 6.0)
        la = min(max(math.exp(mu + att.get(a, 0.0) - dfn.get(h, 0.0)), 0.05), 6.0)
        exp += w * float(np.trace(M.dc_matrix(lh, la)))
        obs += w * (hg == ag)
        n += 1
    if n < H2H_DRAW_MIN or exp <= 0:
        return None, None
    pbar = exp / sum(0.5 ** ((cutoff - t) / 86400.0 / M.H2H_HALF_LIFE)
                     for t, h, a, _, _ in M._clean(games, kickoff) if {h, a} == {hid, aid})
    ratio = (obs + H2H_DRAW_PRIOR * pbar) / (exp + H2H_DRAW_PRIOR * pbar)
    ratio = min(max(ratio, H2H_DRAW_CAP[0]), H2H_DRAW_CAP[1])
    return SH._norm(market * np.where(_DIAG, ratio, 1.0)), ratio


# ------------------------------------------------------------------ COM-Poisson + Frank copula

def _com_pmf(log_lam, nu):
    """Rows of COM-Poisson probabilities on 0..G-1 for vectors of log rates."""
    lw = np.outer(log_lam, _K) - nu * _LOGFACT
    lw -= lw.max(axis=1, keepdims=True)
    p = np.exp(lw)
    return p / p.sum(axis=1, keepdims=True)


def com_for_mean(means, nu, iters=60):
    """COM-Poisson pmfs (truncated to 0..G-1) whose means equal ``means`` (vector)."""
    means = np.asarray(means, dtype=float)
    lo, hi = np.full(len(means), -12.0), np.full(len(means), 12.0)
    for _ in range(iters):
        mid = (lo + hi) / 2
        m = _com_pmf(mid, nu) @ _K
        up = m < means
        lo, hi = np.where(up, mid, lo), np.where(up, hi, mid)
    return _com_pmf((lo + hi) / 2, nu)


def _frank(u, v, kappa):
    if abs(kappa) < 1e-9:
        return u * v
    num = np.expm1(-kappa * u) * np.expm1(-kappa * v)
    return -np.log1p(num / np.expm1(-kappa)) / kappa


def com_grid(lh, la, nu, kappa):
    ph, pa = com_for_mean([lh], nu)[0], com_for_mean([la], nu)[0]
    fu = np.concatenate([[0.0], np.cumsum(ph)])
    fv = np.concatenate([[0.0], np.cumsum(pa)])
    fu[-1] = fv[-1] = 1.0
    c = _frank(fu[:, None], fv[None, :], kappa)
    q = c[1:, 1:] - c[:-1, 1:] - c[1:, :-1] + c[:-1, :-1]
    q = np.maximum(q, 1e-15)
    return q / q.sum()


def fit_shape(rows):
    """Maximum-likelihood dispersion and dependence on ``rows`` over the fixed grid."""
    means = np.array([M.expected_goals(r["market"]) for r in rows])
    x = np.array([r["actual"][0] for r in rows])
    y = np.array([r["actual"][1] for r in rows])
    keep = (x < G) & (y < G)
    means, x, y = means[keep], x[keep], y[keep]
    idx = np.arange(len(x))
    table = []
    best = (-np.inf, None, None)
    for nu in NU_GRID:
        fu = np.concatenate([np.zeros((len(x), 1)), np.cumsum(com_for_mean(means[:, 0], nu), axis=1)], axis=1)
        fv = np.concatenate([np.zeros((len(x), 1)), np.cumsum(com_for_mean(means[:, 1], nu), axis=1)], axis=1)
        fu[:, -1] = fv[:, -1] = 1.0
        u1, u0, v1, v0 = fu[idx, x + 1], fu[idx, x], fv[idx, y + 1], fv[idx, y]
        for kappa in KAPPA_GRID:
            p = _frank(u1, v1, kappa) - _frank(u0, v1, kappa) - _frank(u1, v0, kappa) + _frank(u0, v0, kappa)
            ll = float(np.log(np.maximum(p, 1e-15)).mean())
            table.append((float(nu), float(kappa), ll))
            if ll > best[0]:
                best = (ll, float(nu), float(kappa))
    pois = next(ll for nu, kappa, ll in table if nu == 1.0 and kappa == 0.0)
    return {"nu": best[1], "kappa": best[2], "mean_loglik": round(best[0], 5),
            "poisson_independent_mean_loglik": round(pois, 5), "games": int(len(x)),
            "on_grid_edge": best[1] in (NU_GRID[0], NU_GRID[-1]) or best[2] in (KAPPA_GRID[0], KAPPA_GRID[-1])}


def add_shape(rows, nu, kappa):
    for r in rows:
        lh, la = M.expected_goals(r["market"])
        r["comps"]["com_copula"] = com_grid(lh, la, nu, kappa)
        r["comps"][CONTROL] = com_grid(lh, la, 1.0, 0.0)


# ------------------------------------------------------------------ rows

_HALF_LIFE = None
_PAR = None
_WITH = ()


def _init(half_life, par, extras):
    global _HALF_LIFE, _PAR, _WITH
    _HALF_LIFE, _PAR, _WITH = half_life, par, extras
    extend_model()


def _one(r):
    root = V.ROOT
    kickoff = V.utc(r["kickoff_utc"])
    fixture = R._fixture(r)
    try:
        market = M.to_matrix(C.smooth(r["probs"]))
        ev = S.evidence(root, fixture, kickoff - R.LOCK_BEFORE, league_id=r["league_id"], backfilled=True)
        comps, _ = F.components(root, market, ev, fixture, kickoff - R.LOCK_BEFORE, _HALF_LIFE)
    except V.BAD:
        return None
    feats = F.feats_of(ev, fixture)
    if not any(m is not None for m in comps.values()) and not (feats["has_injuries"] or feats["has_lineups"]):
        return None
    hid, aid = str(fixture["home_team_id"]), str(fixture["away_team_id"])
    comps.update({n: None for n in GRIDS + (CONTROL, "half_state", "league_shape")})
    pi_gd = draw_ratio = None
    if comps.get("history") is not None:          # same gate as V51's team-history sources
        strength = M.fit_strength(ev["games"], kickoff, half_life=_HALF_LIFE)
        comps["pi_rating"], pi_gd = pi_rating(ev["games"], hid, aid, kickoff, market)
        comps["h2h_draws"], draw_ratio = h2h_draws(ev["games"], strength, hid, aid, kickoff, market)
        if "league_shape" in _WITH:
            comps["league_shape"], _ = SH.league_shape(ev["games"], strength, r["league_id"], kickoff, market)
    if "half_state" in _WITH and r["day"] >= FROZEN_HALF_FROM:
        comps["half_state"] = DY.half_state(market, _PAR)
    feats["has_regulars"] = False
    feats["reg_h"] = feats["reg_a"] = 0.0
    if "regulars" in _WITH and r["day"] >= FROZEN_REG_FROM:
        reg = {s: SQ.missing_regulars(root, ev["games"], t, side, r["fixture_id"], kickoff)
               for s, t, side in (("h", hid, "home"), ("a", aid, "away"))}
        feats["has_regulars"] = reg["h"] is not None and reg["a"] is not None
        for s in ("h", "a"):
            feats["reg_" + s] = min(reg[s], SQ.REGULARS_SCALE) / SQ.REGULARS_SCALE if feats["has_regulars"] else 0.0
    return {"fixture_id": r["fixture_id"], "day": r["day"], "big": r["big"], "market": market,
            "league_id": r["league_id"], "core": comps.get("history") is not None and comps.get("venue") is not None,
            "comps": comps, "feats": feats, "actual": tuple(r["actual"]), "probs": r["probs"], "teams": r["teams"],
            "kickoff_utc": r["kickoff_utc"], "n_books": r["n_books"], "pi_gd": pi_gd, "h2h_draw_ratio": draw_ratio,
            "dc": L._norm(L.dc_grid_from_probs(r["probs"]))}


def build(rows_raw, half_life, par, extras, workers=2):
    with ProcessPoolExecutor(workers, initializer=_init, initargs=(half_life, par, extras)) as pool:
        return [x for x in pool.map(_one, rows_raw, chunksize=20) if x]


# ------------------------------------------------------------------ report

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache")
    ap.add_argument("--out")
    ap.add_argument("--placebo")
    ap.add_argument("--reps", type=int, default=100)
    args = ap.parse_args()
    args.cache, args.out = (str(Path(p).resolve()) if p else None for p in (args.cache, args.out))
    os.chdir(ROOT)                            # V.ROOT is the relative "data" folder
    extend_model()
    live = json.loads((ROOT / "data/v47_pro_five/v51/weights.json").read_text())
    half_life = int(live.get("half_life") or M.DEFAULT_HALF_LIFE)
    base_groups = list(live.get("validated_sources") or [])
    par = json.loads((ROOT / "research/auto" / FROZEN_HALF).read_text())["half_time_state"]
    cache = Path(args.cache) if args.cache else None
    if cache and cache.exists():
        rows, rows_shape = pickle.loads(cache.read_bytes())
    else:
        raw = R.settled(V.ROOT)
        rows = build(raw, half_life, par, ("half_state", "regulars"))
        hl = json.loads((ROOT / "research/auto" / FROZEN_SHAPE).read_text())["half_life"]
        rows_shape = build([r for r in raw if r["day"] >= FROZEN_SHAPE_FROM], hl, par, ("league_shape",))
        if cache:
            cache.write_bytes(pickle.dumps((rows, rows_shape)))
    days = sorted({r["day"] for r in rows})
    split = days[int(len(days) * R.TRAIN_SHARE)]
    train = [r for r in rows if r["day"] < split]
    test = [r for r in rows if r["day"] >= split]
    shape = fit_shape(train)                  # BUILD games only
    add_shape(rows, shape["nu"], shape["kappa"])
    base_names = [n for g in base_groups for n in M.GROUPS[g]]
    if args.placebo:
        text = json.dumps(DY.placebo(rows, split, base_names, args.placebo, args.reps), indent=1)
        if args.out:
            Path(args.out).write_text(text + "\n")
        print(text)
        return
    test_days = sorted({r["day"] for r in test})
    trainable = set(M.active_params(train))
    base = M.fit(train, active=base_names)["params"]
    base_layer = SH.v52_weight(train, base)
    grids = {"market": lambda r: r["market"], "v51": lambda r: R._grid(r, base)}
    grids52 = {"v52": lambda r: SH.v52_grid(r, base, base_layer)}
    lp52 = SH.log_probs(test, grids52["v52"])
    pis = np.array([r["pi_gd"] for r in rows if r["pi_gd"] is not None])
    drs = np.array([r["h2h_draw_ratio"] for r in rows if r["h2h_draw_ratio"] is not None])
    rep = {"generated_for": "auto research 2026-12-21", "written_at_utc": datetime.now(timezone.utc).isoformat(),
           "half_life": half_life, "v51_sources": base_groups,
           "games": len(rows), "build_days": f"{days[0]} to {days[days.index(split) - 1]}",
           "n_build_days": days.index(split), "unseen_days": f"{split} to {days[-1]}",
           "n_unseen_days": len(test_days), "build_games": len(train), "unseen_games": len(test),
           "unseen_big_games": sum(r["big"] for r in test),
           "v51_build_fit": {k: v for k, v in base.items() if v}, "v52_layer_build_fit": base_layer,
           "v51_vs_market_unseen": B.gain_vs(test, base, {}),
           "v52_vs_v51_unseen": SH.block_range(test, lp52 - SH.log_probs(test, grids["v51"])),
           "v52_note": "V52's Dixon-Coles pool only; its goal-line term (V54) has no BUILD days to be fitted on",
           "com_copula_shape_build": shape,
           "pi_goal_difference_quantiles": [round(float(x), 3) for x in np.quantile(pis, (0.05, 0.25, 0.5, 0.75, 0.95))]
           if len(pis) else None,
           "h2h_draw_ratio_quantiles": [round(float(x), 3) for x in np.quantile(drs, (0.05, 0.25, 0.5, 0.75, 0.95))]
           if len(drs) else None,
           "methods": {}}
    fits = {}
    for name in NEW + (CONTROL,):
        names = list(M.GROUPS[name])
        entry = {"build_games_with_it": sum(M._has(r, name) for r in train),
                 "unseen_games_with_it": sum(M._has(r, name) for r in test)}
        if name == CONTROL:
            entry["note"] = "control for com_copula, not an idea of its own"
        rep["methods"][name] = entry
        if not all(n in trainable for n in names):
            entry["status"] = "too_few_build_games"
            entry["walk_forward_late_days"] = DY.late_walk_forward(rows, base_names, name, test_days)
            continue
        p = fits[name] = M.fit(train, active=base_names + names)["params"]
        layer = SH.v52_weight(train, p)
        if name != CONTROL:
            grids[name] = lambda r, p=p: R._grid(r, p)
        grids52[name] = lambda r, p=p, layer=layer: SH.v52_grid(r, p, layer)
        entry.update({"status": "tested", "fit": {k: v for k, v in p.items() if v},
                      "own_params": {k: p[k] for k in names},
                      "gain_vs_v51_unseen_all": B.gain_vs(test, p, base),
                      "gain_vs_v51_unseen_with_it": B.gain_vs([r for r in test if M._has(r, name)], p, base),
                      "gain_vs_v51_unseen_big": B.gain_vs([r for r in test if r["big"]], p, base),
                      "gain_vs_v51_build": B.gain_vs(train, p, base),
                      "walk_forward_vs_v51": B.walk_forward(rows, base_names, names, test_days),
                      "v52_layer": layer,
                      "gain_vs_v52_unseen_all": SH.block_range(test, SH.log_probs(test, grids52[name]) - lp52)})
    if "com_copula" in fits and CONTROL in fits:
        rep["com_copula_vs_its_control_unseen"] = B.gain_vs(test, fits["com_copula"], fits[CONTROL])
    rep["common_scores_unseen_expected_real"] = {n: DY.shape_count(test, grids[n])
                                                  for n in ("market", "v51", "com_copula") if n in grids}
    rep["holm_p"] = M.holm({n: rep["methods"][n]["gain_vs_v51_unseen_all"]["p_not_better"] for n in NEW
                            if rep["methods"][n]["status"] == "tested"})
    rep["doubles_unseen_big"] = B.daily_doubles(test, grids, "big")
    rep["doubles_unseen_all"] = B.daily_doubles(test, grids, "all")
    grids52.pop(CONTROL, None)
    rep["doubles_unseen_all_v52"] = B.daily_doubles(test, grids52, "all")
    rep["frozen_league_shape"] = DY.frozen(rows_shape, "league_shape", FROZEN_SHAPE, FROZEN_SHAPE_FROM)
    rep["frozen_missing_regulars"] = DY.frozen(rows, "missing_regulars", FROZEN_REG, FROZEN_REG_FROM,
                                               keep=SQ.received_before_lock)
    rep["frozen_half_state"] = DY.frozen(rows, "half_state", FROZEN_HALF, FROZEN_HALF_FROM)
    text = json.dumps(rep, indent=1, default=str)
    if args.out:
        Path(args.out).write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
