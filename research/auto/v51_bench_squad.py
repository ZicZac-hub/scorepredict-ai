"""Daily auto-research bench, 19 Dec 2026: three more ideas against the CURRENT V51.

Research only. It never touches a locked record, V49's rules or V51's / V52's live
weights; it reads settled games and the local evidence caches and writes a report.

Same data, split, fitting and ranges as ``v51_bench.py`` and ``v51_bench_shapes.py``, whose
measuring functions are reused: settled games from ``v51_research.settled``, evidence as of 60
minutes before kickoff, BUILD = the first 60% of Sydney days, UNSEEN = the rest, every weight
fitted on BUILD days only with ``v51_model.fit`` (prior pulling to zero).

"Current V51" = its live validated sources refitted on BUILD days. That source list was
itself chosen on all days, UNSEEN ones included, which favours V51, not the new ideas.

All settings below were fixed before the first run and were not tuned. The ideas come from
the owner's V51 brief:

``missing_regulars``  squad news. V51 counts every name on the injury list. Here each missing
                      player counts by how often he started: his share of the side's last ten
                      stored line-ups before the lock (five needed). A long-term absentee
                      counts about 0, because the recent results already include his absence.
                      Two coefficients: own goals and opponent's goals.
``robust_strength``   opponent-adjusted team strength in which a thrashing counts less. The
                      same attack / defence fit as V51's history source on goals capped at
                      three a side; the capped averages are then turned back into full goal
                      rates (Poisson).
``both_score``        attack v defence. How often both teams scored in each side's stored
                      games against what the strengths expected, shrunk by 15 expected games.
                      The scores in which both teams score are multiplied by both ratios.

Every range above zero is followed by a placebo test (``--placebo``): the idea's values are
shuffled between games of the same day and the whole fit is repeated. Yesterday's bench showed
that 7 of 100 meaningless shuffles also had a range above zero.

It also re-measures yesterday's idea ``league_shape`` with its FROZEN weights on the days after
it was frozen (from 18 Dec), as that report promised.

Disclosure: injury lists of past games were mostly fetched after the match, so they may hold
names that were not yet public 60 minutes before kickoff. That favours ``missing_regulars``, so
``leak_check`` also scores it on the games whose list was received before the lock (added after
the first run; no setting changed).

Run: ``python research/auto/v51_bench_squad.py [--cache PATH] [--out PATH] [--placebo NAME --reps N]``
"""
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
import v51_bench_shapes as SH  # noqa: E402
import v51_full_evidence as F  # noqa: E402
import v51_model as M  # noqa: E402
import v51_research as R  # noqa: E402
import v51_sources as S  # noqa: E402
import v52_model as L  # noqa: E402

# ------------------------------------------------------------------ pre-specified settings
LINEUPS = 10                # stored line-ups looked at per side
LINEUP_LOOKBACK = 20        # among this many most recent games
MIN_LINEUPS = 5
REGULARS_SCALE = 4.0        # four ever-present starters missing = 1.0 (capped there)
GOAL_CAP = 3
BOTH_PRIOR = 15.0           # expected both-scored games' worth
BOTH_MIN_GAMES = 20         # per side
FROZEN = "v51_bench_2026-12-18.json"    # yesterday's fitted weights for league_shape
FROZEN_FROM = "2026-12-18"
GRIDS = ("robust_strength", "both_score")
NEW = ("missing_regulars",) + GRIDS

G = M.G
_H, _A = np.indices((G, G))
BOTH = (_H >= 1) & (_A >= 1)


def extend_model():
    """Add the ideas in this process only (nothing on disk changes)."""
    if GRIDS[0] in M.COMPONENTS:
        return
    M.COMPONENTS = M.COMPONENTS + GRIDS + SH.NEW[:1]
    M.EFFECTS = dict(M.EFFECTS, a_reg=("reg_h", "reg_a"), d_reg=("reg_a", "reg_h"))
    M.FEATURE_NAMES = M.FEATURE_NAMES + ("reg_h", "reg_a")
    M.COEFS = tuple(M.EFFECTS) + ("c_draw", "c_temp")
    M.PARAMS = tuple("w_" + c for c in M.COMPONENTS) + M.COEFS
    M.GROUPS = dict(M.GROUPS, missing_regulars=("a_reg", "d_reg"), league_shape=("w_league_shape",),
                    **{n: ("w_" + n,) for n in GRIDS})
    M.GROUP_FLAGS = dict(M.GROUP_FLAGS, missing_regulars="has_regulars")


# ------------------------------------------------------------------ the new sources

_LAMBDA = np.linspace(0.01, 8.0, 4000)
_CAPPED_MEAN = sum(np.minimum(k, GOAL_CAP) * np.exp(-_LAMBDA) * _LAMBDA ** k / math.factorial(k) for k in range(40))


def uncap(mean):
    """Poisson rate whose goals, capped at GOAL_CAP, average ``mean``."""
    return float(np.interp(mean, _CAPPED_MEAN, _LAMBDA))


def robust_strength(games, hid, aid, kickoff, half_life):
    capped = [dict(g, hg=min(int(g["hg"]), GOAL_CAP), ag=min(int(g["ag"]), GOAL_CAP)) for g in games]
    rates = M.match_rates(M.fit_strength(capped, kickoff, half_life=half_life), hid, aid)
    if not rates:
        return None
    lh, la = (min(max(uncap(x), 0.05), 6.0) for x in rates)
    return M.dc_matrix(lh, la)


def both_score(games, strength, hid, aid, kickoff, market):
    clean = M._clean(games, kickoff)
    att, dfn, mu, home = strength["att"], strength["def"], strength["mu"], strength["home"]
    ratio = 1.0
    for team in (hid, aid):
        own = [g for g in clean if team in (g[1], g[2])]
        if len(own) < BOTH_MIN_GAMES:
            return None
        e = 0.0
        for _, h, a, _, _ in own:
            lh = math.exp(mu + home + att.get(h, 0.0) - dfn.get(a, 0.0))
            la = math.exp(mu + att.get(a, 0.0) - dfn.get(h, 0.0))
            e += (1 - math.exp(-lh)) * (1 - math.exp(-la)) - M.DEFAULT_RHO * lh * la * math.exp(-lh - la)
        o = sum(hg >= 1 and ag >= 1 for _, _, _, hg, ag in own)
        ratio *= (o + BOTH_PRIOR) / (e + BOTH_PRIOR)
    return SH._norm(market * np.where(BOTH, ratio, 1.0))


def missing_regulars(root, games, team, side, fixture_id, kickoff):
    """(sum of the missing players' recent start shares, line-ups used) or None."""
    inj = S.latest_part(root, fixture_id, "injuries", kickoff - R.LOCK_BEFORE, backfilled=True)
    if inj is None:
        return None
    cutoff = M._ts(kickoff)
    own = sorted(((M._ts(g["kickoff_utc"]), str(g["fixture_id"])) for g in games
                  if team in (str(g["home_id"]), str(g["away_id"])) and M._ts(g["kickoff_utc"]) < cutoff),
                 reverse=True)[:LINEUP_LOOKBACK]
    xis = []
    for _, fid in own:
        ids = (((S.cached(root, f"lineup_{fid}") or {}).get("teams") or {}).get(team) or {}).get("ids") or []
        if len(ids) == S.STARTERS:
            xis.append({str(i) for i in ids})
        if len(xis) >= LINEUPS:
            break
    if len(xis) < MIN_LINEUPS:
        return None
    out = {str(r.get("id")) for r in (inj.get("teams") or {}).get(side) or []
           if str(r.get("type") or "").lower().startswith("missing")}
    return sum(sum(p in xi for xi in xis) / len(xis) for p in out)


# ------------------------------------------------------------------ rows

_HALF_LIFE = None


def _init(half_life):
    global _HALF_LIFE
    _HALF_LIFE = half_life
    extend_model()                            # a worker that was not forked starts without the ideas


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
    comps.update({n: None for n in GRIDS + SH.NEW[:1]})
    n_league = 0
    if comps.get("history") is not None:          # same gate as V51's team-history sources
        strength = M.fit_strength(ev["games"], kickoff, half_life=_HALF_LIFE)
        comps["robust_strength"] = robust_strength(ev["games"], hid, aid, kickoff, _HALF_LIFE)
        comps["both_score"] = both_score(ev["games"], strength, hid, aid, kickoff, market)
        comps["league_shape"], n_league = SH.league_shape(ev["games"], strength, r["league_id"], kickoff, market)
    reg = {s: missing_regulars(root, ev["games"], t, side, r["fixture_id"], kickoff)
           for s, t, side in (("h", hid, "home"), ("a", aid, "away"))}
    feats["has_regulars"] = reg["h"] is not None and reg["a"] is not None
    for s in ("h", "a"):
        feats["reg_" + s] = min(reg[s], REGULARS_SCALE) / REGULARS_SCALE if feats["has_regulars"] else 0.0
    return {"fixture_id": r["fixture_id"], "day": r["day"], "big": r["big"], "market": market,
            "league_id": r["league_id"], "core": comps.get("history") is not None and comps.get("venue") is not None,
            "comps": comps, "feats": feats, "actual": tuple(r["actual"]), "probs": r["probs"], "teams": r["teams"],
            "kickoff_utc": r["kickoff_utc"], "n_books": r["n_books"], "n_league": n_league,
            "dc": L._norm(L.dc_grid_from_probs(r["probs"]))}


def build(rows_raw, half_life, workers=2):
    with ProcessPoolExecutor(workers, initializer=_init, initargs=(half_life,)) as pool:
        return [x for x in pool.map(_one, rows_raw, chunksize=20) if x]


# ------------------------------------------------------------------ yesterday's frozen idea

def frozen_league_shape(rows365):
    """league_shape against V51, both with the weights fitted on 18 Dec, on later days only."""
    old = json.loads((ROOT / "research/auto" / FROZEN).read_text())
    base = {**{p: 0.0 for p in M.PARAMS}, **old["v51_build_fit"]}
    new = {**{p: 0.0 for p in M.PARAMS}, **old["methods"]["league_shape"]["fit"]}
    rows = [r for r in rows365 if r["day"] >= FROZEN_FROM]
    out = {"half_life": old["half_life"], "weight": new["w_league_shape"], "from_day": FROZEN_FROM,
           "through_day": max((r["day"] for r in rows), default=None), "games": len(rows),
           "games_with_it": sum(r["comps"]["league_shape"] is not None for r in rows), "per_day": {}}
    for d in sorted({r["day"] for r in rows}):
        own = [r for r in rows if r["day"] == d]
        st = M._stack(own)
        diff = M.loglik(st, new) - M.loglik(st, base)
        out["per_day"][d] = {"games": len(own), "mean_gain": round(float(diff.mean()), 5)}
    if rows:
        g = B.gain_vs(rows, new, base)
        out.update({"mean_gain": g["mean"], "game_low_95": g["game_low_95"], "game_high_95": g["game_high_95"],
                    "note": "too few days for a day range; the game range ignores that games of one day belong together"})
    return out


def received_before_lock(r):
    """True when the match's injury list was collected live, at least 60 minutes before kickoff."""
    kickoff = V.utc(r["kickoff_utc"])
    return S.latest_part(V.ROOT, r["fixture_id"], "injuries", kickoff - R.LOCK_BEFORE, backfilled=False) is not None


def leak_check(test, params, base):
    """The squad idea on lists received before the lock, against lists fetched after the match."""
    has = [r for r in test if M._has(r, "missing_regulars")]
    live = [r for r in has if received_before_lock(r)]
    ids = {r["fixture_id"] for r in live}
    late = [r for r in has if r["fixture_id"] not in ids]
    return {"list_received_before_lock": B.gain_vs(live, params, base),
            "list_received_before_lock_big": B.gain_vs([r for r in live if r["big"]], params, base),
            "list_fetched_after_the_match": B.gain_vs(late, params, base),
            "games_with_a_missing_regular": {
                "before_lock": sum(r["feats"]["reg_h"] + r["feats"]["reg_a"] > 0 for r in live),
                "after_match": sum(r["feats"]["reg_h"] + r["feats"]["reg_a"] > 0 for r in late)}}


# ------------------------------------------------------------------ placebo

def placebo(rows, split, base_names, name, reps, seed=19):
    """Shuffle the idea's values between games of the same day, refit on BUILD, score UNSEEN."""
    rng = np.random.default_rng(seed)
    names = list(M.GROUPS[name])
    train, test = [r for r in rows if r["day"] < split], [r for r in rows if r["day"] >= split]
    base = M.fit(train, active=base_names)["params"]
    real = M.day_block_gain(test, M.fit(train, active=base_names + names)["params"], base)
    by_day = {}
    for i, r in enumerate(rows):
        if M._has(r, name):
            by_day.setdefault(r["day"], []).append(i)
    means, above = [], 0
    for _ in range(reps):
        fake = list(rows)
        for idx in by_day.values():
            for i, j in zip(idx, rng.permutation(idx)):
                if name in M.COMPONENTS:      # the correction (idea / market) moves, the prices stay
                    lift = rows[j]["comps"][name] / np.maximum(rows[j]["market"], 1e-15)
                    fake[i] = dict(rows[i], comps=dict(rows[i]["comps"], **{name: SH._norm(rows[i]["market"] * lift)}))
                else:
                    fake[i] = dict(rows[i], feats=dict(rows[i]["feats"], reg_h=rows[j]["feats"]["reg_h"],
                                                       reg_a=rows[j]["feats"]["reg_a"]))
        ftr, fte = [r for r in fake if r["day"] < split], [r for r in fake if r["day"] >= split]
        g = M.day_block_gain(fte, M.fit(ftr, active=base_names + names)["params"], base)
        means.append(g["mean"])
        above += g["low_95"] > 0
    return {"idea": name, "reps": reps, "real_gain": real, "shuffles_as_good": int(sum(m >= real["mean"] for m in means)),
            "p": round((1 + sum(m >= real["mean"] for m in means)) / (reps + 1), 4),
            "shuffles_with_range_above_zero": int(above), "shuffle_mean": round(float(np.mean(means)), 5),
            "shuffle_95th": round(float(np.quantile(means, 0.95)), 5)}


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
    cache = Path(args.cache) if args.cache else None
    if cache and cache.exists():
        rows, rows365 = pickle.loads(cache.read_bytes())
    else:
        raw = R.settled(V.ROOT)
        rows = build(raw, half_life)
        old = json.loads((ROOT / "research/auto" / FROZEN).read_text())
        rows365 = build([r for r in raw if r["day"] >= FROZEN_FROM], old["half_life"])
        if cache:
            cache.write_bytes(pickle.dumps((rows, rows365)))
    days = sorted({r["day"] for r in rows})
    split = days[int(len(days) * R.TRAIN_SHARE)]
    base_names = [n for g in base_groups for n in M.GROUPS[g]]
    if args.placebo:
        text = json.dumps(placebo(rows, split, base_names, args.placebo, args.reps), indent=1)
        if args.out:
            Path(args.out).write_text(text + "\n")
        print(text)
        return
    train = [r for r in rows if r["day"] < split]
    test = [r for r in rows if r["day"] >= split]
    test_days = sorted({r["day"] for r in test})
    trainable = set(M.active_params(train))
    base = M.fit(train, active=base_names)["params"]
    base_layer = SH.v52_weight(train, base)
    grids = {"market": lambda r: r["market"], "v51": lambda r: R._grid(r, base)}
    grids52 = {"v52": lambda r: SH.v52_grid(r, base, base_layer)}
    lp52 = SH.log_probs(test, grids52["v52"])
    rep = {"generated_for": "auto research 2026-12-19", "written_at_utc": datetime.now(timezone.utc).isoformat(),
           "half_life": half_life, "v51_sources": base_groups,
           "games": len(rows), "build_days": f"{days[0]} to {days[days.index(split) - 1]}",
           "n_build_days": days.index(split), "unseen_days": f"{split} to {days[-1]}",
           "n_unseen_days": len(test_days), "build_games": len(train), "unseen_games": len(test),
           "unseen_big_games": sum(r["big"] for r in test),
           "v51_build_fit": {k: v for k, v in base.items() if v}, "v52_layer_build_fit": base_layer,
           "v51_vs_market_unseen": B.gain_vs(test, base, {}),
           "v52_vs_v51_unseen": SH.block_range(test, lp52 - SH.log_probs(test, grids["v51"])),
           "v52_note": "V52's Dixon-Coles pool only; its goal-line term (V54) has no BUILD days to be fitted on",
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
        layer = SH.v52_weight(train, p)
        grids[name] = lambda r, p=p: R._grid(r, p)
        grids52[name] = lambda r, p=p, layer=layer: SH.v52_grid(r, p, layer)
        big = [r for r in test if r["big"]]
        entry.update({"status": "tested", "fit": {k: v for k, v in p.items() if v},
                      "own_params": {k: p[k] for k in names},
                      "gain_vs_v51_unseen_all": B.gain_vs(test, p, base),
                      "gain_vs_v51_unseen_with_it": B.gain_vs([r for r in test if M._has(r, name)], p, base),
                      "gain_vs_v51_unseen_big": B.gain_vs(big, p, base),
                      "gain_vs_v51_build": B.gain_vs(train, p, base),
                      "walk_forward_vs_v51": B.walk_forward(rows, base_names, names, test_days),
                      "v52_layer": layer,
                      "gain_vs_v52_unseen_all": SH.block_range(test, SH.log_probs(test, grids52[name]) - lp52)})
        if name == "missing_regulars":
            entry["leak_check"] = leak_check(test, p, base)
    rep["holm_p"] = M.holm({n: e["gain_vs_v51_unseen_all"]["p_not_better"] for n, e in rep["methods"].items()
                            if e["status"] == "tested"})
    rep["doubles_unseen_big"] = B.daily_doubles(test, grids, "big")
    rep["doubles_unseen_all"] = B.daily_doubles(test, grids, "all")
    rep["doubles_unseen_all_v52"] = B.daily_doubles(test, grids52, "all")
    rep["league_shape_frozen_18_dec"] = frozen_league_shape(rows365)
    text = json.dumps(rep, indent=1, default=str)
    if args.out:
        Path(args.out).write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
