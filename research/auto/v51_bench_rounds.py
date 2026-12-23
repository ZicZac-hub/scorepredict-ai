"""Daily auto-research bench, 23 Dec 2026: two more ideas against the CURRENT V51.

Research only. It never touches a locked record, V49's rules, any sealed V56-V63 rule or
registration, or V51's / V52's live weights; it reads settled games and the local evidence
caches and writes a report.

Same data, split, fitting and ranges as ``v51_bench.py`` and the later benches, whose functions
are reused: settled games from ``v51_research.settled``, evidence as of 60 minutes before
kickoff, BUILD = the first 60% of Sydney days, UNSEEN = the rest, every weight fitted on BUILD
days only (``v51_model.fit``, prior pulling to zero).

"Current V51" = its live validated sources (``weights.json``) refitted on BUILD days. That
source list was itself chosen on all days, UNSEEN ones included, which favours V51, not the new
ideas.

All settings below were fixed before the first run and were not tuned. The ideas come from the
owner's V51 brief (12 Dec 2026) and were not yet in ``ideas.json``:

``round_correlation``  worldwide pair selection. Every double multiplies the two legs' chances,
                       as if the games had nothing in common. Games of one league that kick off
                       together share a round: the same weather, referees' instructions and
                       moment of the season. Do they share a scoring level that the prices miss?
                       Each game's V51 grid is tilted by a common factor Z (every score's chance
                       times Z to the power of its goals, then normalised; for a Poisson grid this
                       is exactly "expected goals times Z"). log Z is normal with mean -s^2/2 and
                       spread s, so Z averages 1. One number, s, is fitted on BUILD rounds.
                       A round = games of one league on one Sydney day whose kickoffs are within
                       20 minutes of the round's first kickoff (the official five's pair rule).
                       Two controls, each with its own s fitted on BUILD:
                       * the same tilt drawn separately for each game (same spread, no link
                         between games), which separates "games share a level" from "each grid
                         is too sharp";
                       * one game from each of several leagues in the same 20-minute window
                         (a link across leagues would be a day effect, not a round effect).
                       Measured by the log probability of all the round's real scores together,
                       per game, and by the daily double chosen among pairs kicking off within
                       20 minutes.
``similar_scores``     similar-strength opponents, exact scores. ``similar_opp`` (12 Dec) moved
                       goal RATES by results against similar opponents. This asks whether the
                       SCORELINES repeat: the home side's home games and the away side's away
                       games against opponents rated like today's opponent (Gaussian kernel of
                       width 0.3 on attack + defence, as ``similar_opp``; live half-life; today's
                       opponent left out), counted as a score grid in today's orientation and
                       mixed with the market grid by ten games' worth of the market, as one more
                       source in V51's pool. Three games' worth of kernel weight per side needed;
                       same gate as V51's team-history sources.

Every grid idea whose range is above zero is followed by a placebo test (``--placebo``).

It also re-measures the earlier promising ideas with their FROZEN weights on later days only:
``league_shape`` (frozen 18 Dec), ``missing_regulars`` (frozen 19 Dec, only injury lists
received before the lock) and ``half_state`` (frozen 20 Dec).

Run: ``python research/auto/v51_bench_rounds.py [--cache PATH] [--out PATH] [--build-only]``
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
import v51_bench_pairs as P  # noqa: E402
import v51_bench_ratings as RT  # noqa: E402
import v51_bench_shapes as SH  # noqa: E402
import v51_bench_squad as SQ  # noqa: E402
import v51_full_evidence as F  # noqa: E402
import v51_model as M  # noqa: E402
import v51_research as R  # noqa: E402
import v51_sources as S  # noqa: E402
import v52_model as L  # noqa: E402

# ------------------------------------------------------------------ pre-specified settings
WINDOW_MIN = 20             # minutes from a round's first kickoff (the official pair rule)
S_GRID = np.round(np.arange(0.0, 0.4001, 0.01), 2)     # spread of log Z searched on BUILD
NODES = 21                  # Gauss-Hermite nodes for the normal log Z
SIM_WIDTH = B.SIM_WIDTH     # 0.3, as similar_opp
SIM_MIN_WEIGHT = B.SIM_MIN_WEIGHT   # 3 games' worth per side
SIM_SCORE_PRIOR = 10.0      # games' worth of the market grid
GRIDS = ("similar_scores",)
FROZEN_SHAPE, FROZEN_SHAPE_FROM = RT.FROZEN_SHAPE, RT.FROZEN_SHAPE_FROM
FROZEN_REG, FROZEN_REG_FROM = RT.FROZEN_REG, RT.FROZEN_REG_FROM
FROZEN_HALF, FROZEN_HALF_FROM = RT.FROZEN_HALF, RT.FROZEN_HALF_FROM

G = M.G
_H, _A = np.indices((G, G))
_TOT = (_H + _A).astype(float)
_GH_X, _GH_W = np.polynomial.hermite_e.hermegauss(NODES)   # nodes / weights for N(0, 1)
_GH_W = _GH_W / _GH_W.sum()


def extend_model():
    """Add the idea (and the three frozen ones) in this process only; nothing on disk changes."""
    P.extend_model()                          # adds h2h_scores and RT's half_state, league_shape, regulars
    if GRIDS[0] in M.COMPONENTS:
        return
    M.COMPONENTS = M.COMPONENTS + GRIDS
    M.PARAMS = tuple("w_" + c for c in M.COMPONENTS) + M.COEFS
    M.GROUPS = dict(M.GROUPS, **{n: ("w_" + n,) for n in GRIDS})


# ------------------------------------------------------------------ similar-opponent scorelines

def similar_scores(games, strength, hid, aid, kickoff, market, half_life):
    att, dfn = strength["att"], strength["def"]
    rating = lambda t: att.get(t, 0.0) + dfn.get(t, 0.0)    # noqa: E731
    cutoff = M._ts(kickoff)
    counts = np.zeros((G, G))
    weight = 0.0
    for team, opp, at_home in ((hid, aid, True), (aid, hid, False)):
        target = rating(opp)
        kernel = 0.0
        for t, h, a, hg, ag in M._clean(games, kickoff):
            if (h if at_home else a) != team or opp in (h, a):
                continue
            other = a if at_home else h
            k = math.exp(-0.5 * ((rating(other) - target) / SIM_WIDTH) ** 2)
            w = k * 0.5 ** ((cutoff - t) / 86400.0 / half_life)
            counts[min(hg, G - 1), min(ag, G - 1)] += w           # today's orientation: home goals first
            weight += w
            kernel += k
        if kernel < SIM_MIN_WEIGHT:
            return None, kernel
    grid = (counts + SIM_SCORE_PRIOR * market) / (weight + SIM_SCORE_PRIOR)
    return grid / grid.sum(), weight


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
    for n in M.COMPONENTS:
        comps.setdefault(n, None)
    comps.update({n: None for n in GRIDS + P.GRIDS + RT.GRIDS + (RT.CONTROL,) + P.EXTRA})
    sim_weight = 0.0
    if comps.get("history") is not None:          # same gate as V51's team-history sources
        strength = M.fit_strength(ev["games"], kickoff, half_life=_HALF_LIFE)
        if strength:
            comps["similar_scores"], sim_weight = similar_scores(ev["games"], strength, hid, aid, kickoff,
                                                                 market, _HALF_LIFE)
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
            "kickoff_utc": r["kickoff_utc"], "n_books": r["n_books"], "sim_weight": sim_weight,
            "dc": L._norm(L.dc_grid_from_probs(r["probs"]))}


def build(rows_raw, half_life, par, extras, workers=2):
    with ProcessPoolExecutor(workers, initializer=_init, initargs=(half_life, par, extras)) as pool:
        return [x for x in pool.map(_one, rows_raw, chunksize=20) if x]


# ------------------------------------------------------------------ round correlation

def _ts(r):
    return V.utc(r["kickoff_utc"]).timestamp()


def windows(items):
    """Split games (sorted by kickoff) into groups whose kickoffs are within WINDOW_MIN of the first."""
    out, cur, start = [], [], None
    for r in sorted(items, key=lambda r: (_ts(r), str(r["fixture_id"]))):
        if cur and _ts(r) - start > WINDOW_MIN * 60:
            out.append(cur)
            cur = []
        if not cur:
            start = _ts(r)
        cur.append(r)
    if cur:
        out.append(cur)
    return out


def _distinct(group):
    """Drop a game whose team already plays in the group (a team plays once per round)."""
    seen, out = set(), []
    for r in group:
        if seen & set(r["teams"]):
            continue
        seen |= set(r["teams"])
        out.append(r)
    return out


def league_rounds(rows):
    by = defaultdict(list)
    for r in rows:
        by[(r["day"], r["league_id"])].append(r)
    return [g for items in by.values() for g in (_distinct(w) for w in windows(items)) if len(g) >= 2]


def cross_rounds(rows):
    """One game per league (the first by kickoff, then fixture id) in each 20-minute window of a day."""
    by = defaultdict(list)
    for r in rows:
        by[r["day"]].append(r)
    out = []
    for items in by.values():
        for w in windows(items):
            first = {}
            for r in w:
                first.setdefault(r["league_id"], r)
            g = _distinct(list(first.values()))
            if len(g) >= 2:
                out.append(g)
    return out


def tilt_probs(grid, cell):
    """P_Z(real score) on every quadrature node, for each spread s in S_GRID: array (len(S_GRID), NODES)."""
    flat, tot = grid.ravel(), _TOT.ravel()
    lz = S_GRID[:, None] * _GH_X[None, :] - 0.5 * S_GRID[:, None] ** 2          # log Z
    logw = np.log(np.maximum(flat, 1e-300))[None, None, :] + lz[:, :, None] * tot[None, None, :]
    mx = logw.max(axis=2, keepdims=True)
    norm = np.log(np.exp(logw - mx).sum(axis=2)) + mx[:, :, 0]
    return np.exp(logw[:, :, cell] - norm)


def round_terms(groups, grid_of):
    """Per round: (shared log lik per s, independent-tilt log lik per s, V51 log lik, games, day)."""
    out = []
    for g in groups:
        per = []
        base = 0.0
        for r in g:
            grid = grid_of(r)
            cell = L.cell(r["actual"])
            per.append(tilt_probs(grid, cell))
            base += math.log(max(float(grid.ravel()[cell]), 1e-300))
        per = np.array(per)                                  # games x s x nodes
        shared = np.log(np.maximum((np.prod(per, axis=0) * _GH_W[None, :]).sum(axis=1), 1e-300))
        indep = np.log(np.maximum((per * _GH_W[None, None, :]).sum(axis=2), 1e-300)).sum(axis=0)
        out.append({"shared": shared, "indep": indep, "base": base, "n": len(g), "day": g[0]["day"],
                    "big": any(r["big"] for r in g)})
    return out


def fit_s(terms, key):
    if not terms:
        return 0.0
    tot = sum(t[key] for t in terms)
    return float(S_GRID[int(np.argmax(tot))])


def per_game_gain(terms, key_new, s_new, key_old=None, s_old=None):
    """Per-game gain of one model over another on each round, spread over the round's games."""
    i_new = int(np.where(S_GRID == s_new)[0][0])
    rows, diff = [], []
    for t in terms:
        new = t[key_new][i_new]
        old = t["base"] if key_old is None else t[key_old][int(np.where(S_GRID == s_old)[0][0])]
        for _ in range(t["n"]):
            rows.append({"day": t["day"]})
            diff.append((new - old) / t["n"])
    return SH.block_range(rows, np.array(diff)) if rows else None


def residual_corr(groups, grid_of, reps=2000, seed=23):
    """Pearson correlation of (real - expected) total goals between the games of a round, pair by pair,
    with a 95% range from resampling whole days."""
    pairs = []
    for g in groups:
        res = []
        for r in g:
            grid = grid_of(r)
            res.append(sum(r["actual"]) - float((grid * _TOT).sum()))
        for i in range(len(g)):
            for j in range(i + 1, len(g)):
                pairs.append((g[0]["day"], res[i], res[j]))
    if len(pairs) < 10:
        return {"pairs": len(pairs)}
    days = sorted({p[0] for p in pairs})
    by = defaultdict(list)
    for p in pairs:
        by[p[0]].append(p[1:])

    def corr(sample):
        a = np.array([x for d in sample for x, _ in by[d]] + [y for d in sample for _, y in by[d]])
        b = np.array([y for d in sample for _, y in by[d]] + [x for d in sample for x, _ in by[d]])
        return float(np.corrcoef(a, b)[0, 1])

    rng = np.random.default_rng(seed)
    boots = np.sort([corr(rng.choice(days, len(days))) for _ in range(reps)])
    return {"pairs": len(pairs), "days": len(days), "corr": round(corr(days), 4),
            "low_95": round(float(boots[int(0.025 * reps)]), 4), "high_95": round(float(boots[int(0.975 * reps) - 1]), 4)}


def joint_top(g1, g2, s, k=10):
    """Top-k joint scorelines of two grids under a shared tilt with spread s (s = 0: independent)."""
    if s == 0:
        joint = np.multiply.outer(g1, g2)
    else:
        joint = np.zeros((G, G, G, G))
        for x, w in zip(_GH_X, _GH_W):
            z = s * x - 0.5 * s * s
            t1 = g1 * np.exp(z * _TOT)
            t2 = g2 * np.exp(z * _TOT)
            joint += w * np.multiply.outer(t1 / t1.sum(), t2 / t2.sum())
    flat = joint.ravel()
    idx = np.argsort(-flat, kind="stable")[:k]
    out = []
    for i in idx:
        a, b, c, d = np.unravel_index(i, joint.shape)
        out.append({"score1": f"{a}-{b}", "score2": f"{c}-{d}", "joint_probability": float(flat[i])})
    return out


def window_doubles(rows, grid_of, s_same, universe="all"):
    """One double a day: the pair with the highest five-line coverage among eligible games (V51's
    leg rules, as ``v51_bench.daily_doubles``) with four different teams and kickoffs at most
    WINDOW_MIN apart. Coverage and lines of a same-league pair use the shared tilt s_same."""
    by_day = defaultdict(list)
    for r in rows:
        if (universe == "all" or r["big"]) and r["n_books"] >= C.MIN_BOOKS and C.eligible(r["probs"]) \
                and r.get("core", True):
            by_day[r["day"]].append(r)
    o = {"days": 0, "five": 0, "ten": 0, "expected_five": 0.0, "expected_ten": 0.0, "same_league_pairs": 0,
         "per_day": []}
    for day, items in sorted(by_day.items()):
        g = {r["fixture_id"]: grid_of(r) for r in items}
        best = None
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = items[i], items[j]
                if len(set(a["teams"]) | set(b["teams"])) < 4 or abs(_ts(a) - _ts(b)) > WINDOW_MIN * 60:
                    continue
                same = a["league_id"] == b["league_id"]
                s = s_same if same else 0.0
                if s == 0:
                    lines = M.five_lines(g[a["fixture_id"]], g[b["fixture_id"]], k=10)
                else:
                    lines = joint_top(g[a["fixture_id"]], g[b["fixture_id"]], s)
                cov = sum(x["joint_probability"] for x in lines[:5])
                if best is None or cov > best[0]:
                    best = (cov, a, b, lines, same)
        if best is None:
            continue
        cov, a, b, lines, same = best
        real = (f"{a['actual'][0]}-{a['actual'][1]}", f"{b['actual'][0]}-{b['actual'][1]}")
        hits = [(x["score1"], x["score2"]) == real for x in lines]
        o["days"] += 1
        o["five"] += any(hits[:5])
        o["ten"] += any(hits[:10])
        o["expected_five"] += cov
        o["expected_ten"] += sum(x["joint_probability"] for x in lines[:10])
        o["same_league_pairs"] += same
        o["per_day"].append({"day": day, "pair": [a["fixture_id"], b["fixture_id"]], "same_league": same,
                             "five": any(hits[:5]), "ten": any(hits[:10]), "five_cov": round(cov, 4)})
    o["expected_five"] = round(o["expected_five"], 3)
    o["expected_ten"] = round(o["expected_ten"], 3)
    return o


def round_correlation(rows, train, test, base):
    grid_of = lambda r: R._grid(r, base)                                   # noqa: E731
    rep = {"window_minutes": WINDOW_MIN, "s_grid": [float(S_GRID[0]), float(S_GRID[-1]), 0.01]}
    for name, maker in (("same_league", league_rounds), ("cross_league", cross_rounds)):
        tr, te = maker(train), maker(test)
        ttr, tte = round_terms(tr, grid_of), round_terms(te, grid_of)
        s_sh, s_in = fit_s(ttr, "shared"), fit_s(ttr, "indep")
        entry = {"build_rounds": len(tr), "build_games": sum(len(g) for g in tr),
                 "unseen_rounds": len(te), "unseen_games": sum(len(g) for g in te),
                 "unseen_big_rounds": sum(t["big"] for t in tte),
                 "s_shared_build": s_sh, "s_separate_build": s_in,
                 "gain_shared_vs_v51_unseen": per_game_gain(tte, "shared", s_sh),
                 "gain_separate_vs_v51_unseen": per_game_gain(tte, "indep", s_in),
                 "gain_shared_vs_separate_unseen": per_game_gain(tte, "shared", s_sh, "indep", s_in),
                 "gain_shared_vs_v51_build": per_game_gain(ttr, "shared", s_sh),
                 "s_shared_unseen_best": fit_s(tte, "shared"),
                 "residual_corr_build": residual_corr(tr, grid_of),
                 "residual_corr_unseen": residual_corr(te, grid_of)}
        big = [t for t in tte if t["big"]]
        if big:
            entry["gain_shared_vs_v51_unseen_big"] = per_game_gain(big, "shared", s_sh)
        rep[name] = entry
    s_same = rep["same_league"]["s_shared_build"]
    rep["s_used_for_doubles"] = s_same
    for universe in ("big", "all"):
        v51 = window_doubles(test, grid_of, 0.0, universe)
        cor = window_doubles(test, grid_of, s_same, universe)
        changed = sum(a["pair"] != b["pair"] for a, b in zip(v51["per_day"], cor["per_day"]))
        rep["doubles_unseen_" + universe] = {"v51_window": v51, "round_correlation": cor,
                                             "days_with_a_different_pair": changed}
    return rep


# ------------------------------------------------------------------ report

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache")
    ap.add_argument("--out")
    ap.add_argument("--build-only", action="store_true")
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
    if args.build_only:
        print(json.dumps({"rows": len(rows), "rows_shape": len(rows_shape),
                          "days": [min(r["day"] for r in rows), max(r["day"] for r in rows)]}))
        return
    days = sorted({r["day"] for r in rows})
    split = days[int(len(days) * R.TRAIN_SHARE)]
    train = [r for r in rows if r["day"] < split]
    test = [r for r in rows if r["day"] >= split]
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
    sw = np.array([r["sim_weight"] for r in rows if r["comps"].get("history") is not None])
    rep = {"generated_for": "auto research 2026-12-23", "written_at_utc": datetime.now(timezone.utc).isoformat(),
           "half_life": half_life, "v51_sources": base_groups,
           "games": len(rows), "build_days": f"{days[0]} to {days[days.index(split) - 1]}",
           "n_build_days": days.index(split), "unseen_days": f"{split} to {days[-1]}",
           "n_unseen_days": len(test_days), "build_games": len(train), "unseen_games": len(test),
           "unseen_big_games": sum(r["big"] for r in test),
           "v51_build_fit": {k: v for k, v in base.items() if v}, "v52_layer_build_fit": base_layer,
           "v51_vs_market_unseen": B.gain_vs(test, base, {}),
           "v52_vs_v51_unseen": SH.block_range(test, lp52 - SH.log_probs(test, grids["v51"])),
           "v52_note": "V52's Dixon-Coles pool only; its goal-line term (V54) has no BUILD days to be fitted on",
           "similar_weight_per_game_with_history": {"games": int(len(sw)),
                                                    "with_it": int(sum(M._has(r, "similar_scores") for r in rows)),
                                                    "median_time_weighted_games": float(np.median(sw)) if len(sw) else None},
           "methods": {}}
    for name in GRIDS:
        names = list(M.GROUPS[name])
        entry = {"build_games_with_it": sum(M._has(r, name) for r in train),
                 "unseen_games_with_it": sum(M._has(r, name) for r in test)}
        rep["methods"][name] = entry
        if not all(n in trainable for n in names):
            entry["status"] = "too_few_build_games"
            entry["walk_forward_late_days"] = DY.late_walk_forward(rows, base_names, name, test_days)
            continue
        p = M.fit(train, active=base_names + names)["params"]
        layer = SH.v52_weight(train, p)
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
    rep["doubles_unseen_big"] = B.daily_doubles(test, grids, "big")
    rep["doubles_unseen_all"] = B.daily_doubles(test, grids, "all")
    rep["round_correlation"] = round_correlation(rows, train, test, base)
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
