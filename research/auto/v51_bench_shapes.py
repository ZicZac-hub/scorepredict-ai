"""Daily auto-research bench, 18 Dec 2026: three scoreline-shape ideas against the CURRENT V51.

Research only. It never touches a locked record, V49's rules or V51's / V52's live
weights; it reads settled games and the local evidence caches and writes a report.

Same data, split, fitting and ranges as ``v51_bench.py`` (12 Dec), whose measuring
functions are reused: settled games from ``v51_research.settled``, evidence as of 60
minutes before kickoff, BUILD = the first 60% of Sydney days, UNSEEN = the rest, every
weight fitted on BUILD days only with ``v51_model.fit`` (prior pulling to zero).

"Current V51" = its live validated sources refitted on BUILD days. That source list was
itself chosen on all days, UNSEEN ones included, which favours V51, not the new ideas.

All settings below were fixed before the first run and were not tuned. The ideas come
from the owner's V51 brief (several exact-score models; team strength and consistency):

``league_shape``  the league's own scoreline shape. In the league's games of this and last
                  season, how often 0-0, 1-1, other draws, 1-0/0-1 and everything else
                  happened against what the fitted team strengths expected, shrunk by 30
                  games towards "as expected". Today's market grid is multiplied by those
                  five ratios.
``draw_habit``    each side's own draw habit: its draws against what the strengths expected
                  over all its stored games, shrunk by 15 expected draws. The draw scores
                  are multiplied by both sides' ratios.
``market_twins``  games the bookmakers priced alike: earlier settled games weighted by how
                  close their two expected-goal numbers are to today's (Gaussian, width
                  0.25 goals). Real against expected counts of each score up to 3-3, shrunk
                  by 100 games towards today's own prices.

Each is a grid pooled with V51's other sources; its fitted weight says how much of the
correction to believe (0 = ignore it). Disclosure: the draw shortfall on days up to 12 Dec
was already known (V52.1 report) when these ideas were chosen, so the days after the last
bench run (``FRESH_FROM``) are also reported on their own.

The live website double is V52 since 14 Dec, so each idea is also measured under the V52
layer (Dixon-Coles pool, weight refitted on BUILD days for both sides of the comparison).

Run: ``python research/auto/v51_bench_shapes.py [--cache PATH] [--out PATH]``
"""
from concurrent.futures import ProcessPoolExecutor
from datetime import timedelta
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
import v51_full_evidence as F  # noqa: E402
import v51_model as M  # noqa: E402
import v51_research as R  # noqa: E402
import v51_sources as S  # noqa: E402
import v52_model as L  # noqa: E402

# ------------------------------------------------------------------ pre-specified settings
SHAPE_PRIOR = 30.0          # games' worth, per score group
SHAPE_MIN_GAMES = 150       # league games needed
HABIT_PRIOR = 15.0          # expected draws' worth
HABIT_MIN_GAMES = 20        # per side
TWIN_WIDTH = 0.25           # goals
TWIN_PRIOR = 100.0          # games' worth of today's own prices
TWIN_MIN_WEIGHT = 100.0     # kernel games needed
TWIN_MAX_GOALS = 3          # scores up to 3-3 are corrected one by one
RESULT_KNOWN_AFTER = timedelta(hours=3)     # a game's score is usable from kickoff + 3 hours
FRESH_FROM = "2026-12-12"   # days no earlier auto-research bench has scored
NEW = ("league_shape", "draw_habit", "market_twins")

G = M.G
_H, _A = np.indices((G, G))
GROUPS = ((_H == 0) & (_A == 0), (_H == 1) & (_A == 1), (_H == _A) & (_H >= 2), (_H + _A) == 1)


def extend_model():
    """Add the ideas as pooled sources in this process only (nothing on disk changes)."""
    if NEW[0] in M.COMPONENTS:
        return
    M.COMPONENTS = M.COMPONENTS + NEW
    M.PARAMS = tuple("w_" + c for c in M.COMPONENTS) + M.COEFS
    M.GROUPS = dict(M.GROUPS, **{n: ("w_" + n,) for n in NEW})


def _norm(m):
    return m / m.sum()


# ------------------------------------------------------------------ the new sources

def _expected(games, strength):
    """Per game: ids, goals and the strengths' chance of 0-0, 1-1, 2-2+, 1-0/0-1 and any draw."""
    att, dfn, mu, home = strength["att"], strength["def"], strength["mu"], strength["home"]
    lh = np.array([math.exp(mu + home + att.get(h, 0.0) - dfn.get(a, 0.0)) for _, h, a, _, _ in games])
    la = np.array([math.exp(mu + att.get(a, 0.0) - dfn.get(h, 0.0)) for _, h, a, _, _ in games])
    lh, la = np.clip(lh, 0.05, 6.0), np.clip(la, 0.05, 6.0)
    k = np.arange(G)
    fact = np.array([math.factorial(x) for x in k], dtype=float)
    ph = np.exp(-lh)[:, None] * lh[:, None] ** k / fact
    pa = np.exp(-la)[:, None] * la[:, None] ** k / fact
    rho = M.DEFAULT_RHO
    p00 = ph[:, 0] * pa[:, 0] * (1 - lh * la * rho)
    p11 = ph[:, 1] * pa[:, 1] * (1 - rho)
    p22 = (ph[:, 2:] * pa[:, 2:]).sum(axis=1)
    p10 = ph[:, 1] * pa[:, 0] * (1 + la * rho) + ph[:, 0] * pa[:, 1] * (1 + lh * rho)
    return p00, p11, p22, p10


def league_shape(games, strength, league_id, kickoff, market):
    own = M._clean([g for g in games if g.get("league_id") == league_id], kickoff)
    if not strength or league_id is None or len(own) < SHAPE_MIN_GAMES:
        return None, len(own)
    exp = [float(p.sum()) for p in _expected(own, strength)]
    obs = [0, 0, 0, 0]
    for _, _, _, hg, ag in own:
        i = 0 if hg == ag == 0 else 1 if hg == ag == 1 else 2 if hg == ag else 3 if hg + ag == 1 else None
        if i is not None:
            obs[i] += 1
    n = len(own)
    lift = np.full((G, G), 1.0)
    for mask, o, e in zip(GROUPS, obs, exp):
        prior = SHAPE_PRIOR * e / n
        lift[mask] = (o + prior) / (e + prior)
    rest = ~(GROUPS[0] | GROUPS[1] | GROUPS[2] | GROUPS[3])
    er = max(n - sum(exp), 1e-9)
    prior = SHAPE_PRIOR * er / n
    lift[rest] = (n - sum(obs) + prior) / (er + prior)
    return _norm(market * lift), n


def draw_habit(games, strength, hid, aid, kickoff, market):
    if not strength:
        return None
    clean = M._clean(games, kickoff)
    ratio = 1.0
    for team in (hid, aid):
        own = [g for g in clean if team in (g[1], g[2])]
        if len(own) < HABIT_MIN_GAMES:
            return None
        p00, p11, p22, _ = _expected(own, strength)
        e = float((p00 + p11 + p22).sum())
        o = sum(hg == ag for _, _, _, hg, ag in own)
        ratio *= (o + HABIT_PRIOR) / (e + HABIT_PRIOR)
    return _norm(market * np.where(_H == _A, ratio, 1.0))


def market_twins(market, kickoff, past):
    """``past``: (ready time, expected goals, flat grids, real cells) of every settled priced game."""
    ready, goals, flat, cells = past
    known = ready <= (kickoff - R.LOCK_BEFORE).timestamp()
    if known.sum() < TWIN_MIN_WEIGHT:
        return None
    lh, la = M.expected_goals(market)
    k = np.exp(-0.5 * (((goals[:, 0] - lh) / TWIN_WIDTH) ** 2 + ((goals[:, 1] - la) / TWIN_WIDTH) ** 2)) * known
    if k.sum() < TWIN_MIN_WEIGHT:
        return None
    exp = k @ flat
    obs = np.bincount(cells, weights=k, minlength=G * G)
    today = market.ravel()
    small = ((_H <= TWIN_MAX_GOALS) & (_A <= TWIN_MAX_GOALS)).ravel()
    lift = np.ones(G * G)
    lift[small] = (obs[small] + TWIN_PRIOR * today[small]) / (exp[small] + TWIN_PRIOR * today[small])
    eo, ee, et = obs[~small].sum(), exp[~small].sum(), today[~small].sum()
    lift[~small] = (eo + TWIN_PRIOR * et) / (ee + TWIN_PRIOR * et)
    return _norm(market * lift.reshape(G, G))


# ------------------------------------------------------------------ rows

_PAST = None
_HALF_LIFE = None


def _init(past, half_life):
    global _PAST, _HALF_LIFE
    _PAST, _HALF_LIFE = past, half_life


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
    comps.update({n: None for n in NEW})
    comps["market_twins"] = market_twins(market, kickoff, _PAST)
    if comps.get("history") is not None:          # same gate as V51's team-history sources
        hid, aid = str(fixture["home_team_id"]), str(fixture["away_team_id"])
        strength = M.fit_strength(ev["games"], kickoff, half_life=_HALF_LIFE)
        comps["league_shape"], _ = league_shape(ev["games"], strength, r["league_id"], kickoff, market)
        comps["draw_habit"] = draw_habit(ev["games"], strength, hid, aid, kickoff, market)
    return {"fixture_id": r["fixture_id"], "day": r["day"], "big": r["big"], "market": market,
            "league_id": r["league_id"], "core": comps.get("history") is not None and comps.get("venue") is not None,
            "comps": comps, "feats": feats, "actual": tuple(r["actual"]), "probs": r["probs"], "teams": r["teams"],
            "kickoff_utc": r["kickoff_utc"], "n_books": r["n_books"], "dc": L._norm(L.dc_grid_from_probs(r["probs"]))}


def build(rows_raw, half_life, workers=2):
    grids, usable = [], []
    for r in rows_raw:
        try:
            grids.append(M.to_matrix(C.smooth(r["probs"])))
            usable.append(r)
        except V.BAD:
            continue
    past = (np.array([(V.utc(r["kickoff_utc"]) + RESULT_KNOWN_AFTER).timestamp() for r in usable]),
            np.array([M.expected_goals(g) for g in grids]), np.array([g.ravel() for g in grids]),
            np.array([L.cell(r["actual"]) for r in usable]))
    with ProcessPoolExecutor(workers, initializer=_init, initargs=(past, half_life)) as pool:
        return [x for x in pool.map(_one, usable, chunksize=20) if x]


# ------------------------------------------------------------------ the V52 layer on top

def v52_weight(rows, params):
    """V52's one live term (Dixon-Coles pool) fitted on ``rows`` with V51 grids from ``params``."""
    lbs = np.array([np.log(L._norm(R._grid(r, params))).ravel() for r in rows])
    X = np.zeros((len(rows), len(L.FEATURES), L.CELLS))
    X[:, L.FEATURES.index("w_dc"), :] = np.array([np.log(r["dc"]).ravel() for r in rows]) - lbs
    return L.fit(X, lbs, np.array([L.cell(r["actual"]) for r in rows]), ["w_dc"])


def v52_grid(r, params, layer):
    return L.apply(R._grid(r, params), {"dc": r["dc"]}, layer)


def block_range(rows, diff, reps=2000, seed=51):
    """Mean per-game gain with a 95% range from resampling whole days."""
    days = sorted({r["day"] for r in rows})
    di = np.array([days.index(r["day"]) for r in rows])
    sums, counts = np.bincount(di, weights=diff), np.bincount(di).astype(float)
    pick = np.random.default_rng(seed).integers(0, len(days), (reps, len(days)))
    means = np.sort(sums[pick].sum(axis=1) / counts[pick].sum(axis=1))
    return {"games": len(rows), "days": len(days), "mean": round(float(np.mean(diff)), 5),
            "low_95": round(float(means[int(0.025 * reps)]), 5),
            "high_95": round(float(means[int(0.975 * reps) - 1]), 5)}


def log_probs(rows, grid):
    return np.array([math.log(max(grid(r).ravel()[L.cell(r["actual"])], 1e-15)) for r in rows])


def draw_count(rows, grid):
    ps = [float(np.trace(grid(r))) for r in rows]
    return {"expected": round(sum(ps), 1), "real": sum(r["actual"][0] == r["actual"][1] for r in rows)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache")
    ap.add_argument("--out")
    args = ap.parse_args()
    os.chdir(ROOT)                            # V.ROOT is the relative "data" folder
    extend_model()
    live = json.loads((ROOT / "data/v47_pro_five/v51/weights.json").read_text())
    half_life = int(live.get("half_life") or M.DEFAULT_HALF_LIFE)
    base_groups = list(live.get("validated_sources") or [])
    cache = Path(args.cache) if args.cache else None
    if cache and cache.exists():
        rows = pickle.loads(cache.read_bytes())
    else:
        rows = build(R.settled(V.ROOT), half_life)
        if cache:
            cache.write_bytes(pickle.dumps(rows))
    days = sorted({r["day"] for r in rows})
    split = days[int(len(days) * R.TRAIN_SHARE)]
    train = [r for r in rows if r["day"] < split]
    test = [r for r in rows if r["day"] >= split]
    fresh = [r for r in test if r["day"] >= FRESH_FROM]
    test_days = sorted({r["day"] for r in test})
    base_names = [n for g in base_groups for n in M.GROUPS[g]]
    trainable = set(M.active_params(train))
    base = M.fit(train, active=base_names)["params"]
    base_layer = v52_weight(train, base)
    grids = {"market": lambda r: r["market"], "v51": lambda r: R._grid(r, base)}
    grids52 = {"v52": lambda r: v52_grid(r, base, base_layer)}
    lp52 = log_probs(test, grids52["v52"])
    rep = {"generated_for": "auto research 2026-12-18", "half_life": half_life, "v51_sources": base_groups,
           "games": len(rows), "build_days": f"{days[0]} to {days[days.index(split) - 1]}",
           "n_build_days": days.index(split), "unseen_days": f"{split} to {days[-1]}",
           "n_unseen_days": len(test_days), "build_games": len(train), "unseen_games": len(test),
           "unseen_big_games": sum(r["big"] for r in test), "fresh_games": len(fresh),
           "v51_build_fit": {k: v for k, v in base.items() if v}, "v52_layer_build_fit": base_layer,
           "v51_vs_market_unseen": B.gain_vs(test, base, {}),
           "v52_vs_v51_unseen": block_range(test, lp52 - log_probs(test, grids["v51"])),
           "draws_unseen": {"market": draw_count(test, grids["market"]), "v51": draw_count(test, grids["v51"])},
           "methods": {}}
    for name in NEW:
        names = list(M.GROUPS[name])
        entry = {"build_games_with_it": sum(M._has(r, name) for r in train),
                 "unseen_games_with_it": sum(M._has(r, name) for r in test)}
        rep["methods"][name] = entry
        if not all(n in trainable for n in names):
            entry["status"] = "too_few_build_games"
            continue
        p = M.fit(train, active=base_names + names)["params"]
        layer = v52_weight(train, p)
        grids[name] = lambda r, p=p: R._grid(r, p)
        grids52[name] = lambda r, p=p, layer=layer: v52_grid(r, p, layer)
        entry.update({"status": "tested", "fit": {k: v for k, v in p.items() if v},
                      "own_params": {k: p[k] for k in names},
                      "gain_vs_v51_unseen_all": B.gain_vs(test, p, base),
                      "gain_vs_v51_unseen_with_it": B.gain_vs([r for r in test if M._has(r, name)], p, base),
                      "gain_vs_v51_unseen_big": B.gain_vs([r for r in test if r["big"]], p, base),
                      "gain_vs_v51_unseen_fresh": B.gain_vs(fresh, p, base),
                      "gain_vs_v51_build": B.gain_vs(train, p, base),
                      "walk_forward_vs_v51": B.walk_forward(rows, base_names, names, test_days),
                      "v52_layer": layer,
                      "gain_vs_v52_unseen_all": block_range(test, log_probs(test, grids52[name]) - lp52),
                      "draws_unseen": draw_count(test, grids[name])})
    tested = {n: e["gain_vs_v51_unseen_all"]["p_not_better"] for n, e in rep["methods"].items()
              if e["status"] == "tested"}
    rep["holm_p"] = M.holm(tested)
    rep["doubles_unseen_big"] = B.daily_doubles(test, grids, "big")
    rep["doubles_unseen_all"] = B.daily_doubles(test, grids, "all")
    rep["doubles_unseen_big_v52"] = B.daily_doubles(test, grids52, "big")
    rep["doubles_build_big"] = {k: {kk: vv for kk, vv in v.items() if kk != "per_day"}
                                for k, v in B.daily_doubles(train, grids, "big").items()}
    text = json.dumps(rep, indent=1, default=str)
    if args.out:
        Path(args.out).write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
