"""Daily auto-research bench, 24 Dec 2026: two more ideas against the CURRENT V51.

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

``history_depth``    opponent-adjusted team strength. V51 gives its team-history source one
                     weight for every game, whether a side has 15 stored games or 150. Are the
                     fitted strengths worth more when both sides have a long record? The same
                     history grid enters V51's pool a second time, only for games in which both
                     sides have at least 50 stored games: the threshold V51's own evidence-quality
                     check already uses (``history_50_plus_games_each``). Its weight is fitted on
                     BUILD days like any other source; the history weight of deep games is then
                     the sum of the two.
``league_coverage``  worldwide pair selection. A double is only as good as the chance its five
                     lines say they have. Do some leagues deliver fewer (or more) hits among
                     V51's five likeliest scores than V51 says, steadily enough to pick pairs by?
                     For each league: real top-5 hits H and V51's expected top-5 hits E on BUILD
                     games; on UNSEEN games each game's top-5 chance p becomes
                     p x (H + 10) / (E + 10) (shrunk by ten expected hits' worth of "as V51 says",
                     capped at 0.99). Measured by the log score of the real top-5 hit (yes/no)
                     per game, and by the daily double when the pair is ranked by its five-line
                     coverage times both legs' league factors (the lines stay V51's).

It also re-measures the earlier promising ideas with their FROZEN weights on later days only:
``league_shape`` (frozen 18 Dec), ``missing_regulars`` (frozen 19 Dec, only injury lists
received before the lock) and ``half_state`` (frozen 20 Dec).

Run: ``python research/auto/v51_bench_depth.py [--cache PATH] [--out PATH] [--build-only]``
"""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
import argparse
import hashlib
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
import v51_bench_rounds as RD  # noqa: E402
import v51_bench_shapes as SH  # noqa: E402
import v51_bench_squad as SQ  # noqa: E402
import v51_full_evidence as F  # noqa: E402
import v51_model as M  # noqa: E402
import v51_research as R  # noqa: E402
import v51_sources as S  # noqa: E402
import v52_model as L  # noqa: E402

# ------------------------------------------------------------------ pre-specified settings
DEPTH_MIN_GAMES = 50        # per side: V51's own "history_50_plus_games_each" quality check
TOP_K = 5                   # single-game top scores counted by league_coverage
COVERAGE_PRIOR = 10.0       # expected top-5 hits' worth of "as V51 says"
COVERAGE_CAP = 0.99
GRIDS = ("history_depth",)
FROZEN_SHAPE, FROZEN_SHAPE_FROM = RT.FROZEN_SHAPE, RT.FROZEN_SHAPE_FROM
FROZEN_REG, FROZEN_REG_FROM = RT.FROZEN_REG, RT.FROZEN_REG_FROM
FROZEN_HALF, FROZEN_HALF_FROM = RT.FROZEN_HALF, RT.FROZEN_HALF_FROM


def extend_model():
    """Add the idea (and the frozen ones) in this process only; nothing on disk changes."""
    RD.extend_model()
    if GRIDS[0] in M.COMPONENTS:
        return
    M.COMPONENTS = M.COMPONENTS + GRIDS
    M.PARAMS = tuple("w_" + c for c in M.COMPONENTS) + M.COEFS
    M.GROUPS = dict(M.GROUPS, **{n: ("w_" + n,) for n in GRIDS})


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
    comps.update({n: None for n in GRIDS + RD.GRIDS + P.GRIDS + RT.GRIDS + (RT.CONTROL,) + P.EXTRA})
    tg = ev.get("team_games") or {}             # {"home": n, "away": n}, as V51's quality check reads it
    depth = min(int(tg.get("home") or 0), int(tg.get("away") or 0))
    if comps.get("history") is not None and depth >= DEPTH_MIN_GAMES:
        comps["history_depth"] = comps["history"]
    if comps.get("history") is not None and "league_shape" in _WITH:
        strength = M.fit_strength(ev["games"], kickoff, half_life=_HALF_LIFE)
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
            "kickoff_utc": r["kickoff_utc"], "n_books": r["n_books"], "depth": depth,
            "dc": L._norm(L.dc_grid_from_probs(r["probs"]))}


def build(rows_raw, half_life, par, extras, workers=2):
    with ProcessPoolExecutor(workers, initializer=_init, initargs=(half_life, par, extras)) as pool:
        return [x for x in pool.map(_one, rows_raw, chunksize=20) if x]


# ------------------------------------------------------------------ league coverage

def top_k(grid, k=TOP_K):
    flat = grid.ravel()
    idx = np.argsort(-flat, kind="stable")[:k]
    return idx, float(flat[idx].sum())


def coverage_terms(rows, grid_of):
    out = []
    for r in rows:
        idx, p = top_k(grid_of(r))
        out.append({"day": r["day"], "league_id": r["league_id"], "big": r["big"], "p": p,
                    "hit": int(L.cell(r["actual"]) in set(idx.tolist()))})
    return out


def league_factors(terms):
    h, e = defaultdict(float), defaultdict(float)
    for t in terms:
        h[t["league_id"]] += t["hit"]
        e[t["league_id"]] += t["p"]
    return {lg: (h[lg] + COVERAGE_PRIOR) / (e[lg] + COVERAGE_PRIOR) for lg in e}, h, e


def _bern(p, y):
    p = min(max(p, 1e-6), 1 - 1e-6)
    return math.log(p if y else 1 - p)


def league_coverage(train, test, grid_of):
    tr, te = coverage_terms(train, grid_of), coverage_terms(test, grid_of)
    fac, h, e = league_factors(tr)
    adj = [min(t["p"] * fac.get(t["league_id"], 1.0), COVERAGE_CAP) for t in te]
    diff = np.array([_bern(a, t["hit"]) - _bern(t["p"], t["hit"]) for a, t in zip(adj, te)])
    known = [i for i, t in enumerate(te) if t["league_id"] in fac]
    vals = sorted(fac.values())
    out = {"build_games": len(tr), "build_leagues": len(fac),
           "build_hits_real": int(sum(h.values())), "build_hits_expected": round(sum(e.values()), 1),
           "unseen_games": len(te), "unseen_games_in_a_build_league": len(known),
           "unseen_hits_real": int(sum(t["hit"] for t in te)),
           "unseen_hits_expected_v51": round(sum(t["p"] for t in te), 1),
           "unseen_hits_expected_adjusted": round(sum(adj), 1),
           "factor_range": [round(vals[0], 3), round(vals[-1], 3)] if vals else None,
           "factor_quartiles": [round(float(np.percentile(vals, q)), 3) for q in (25, 50, 75)] if vals else None,
           "gain_log_score_unseen": SH.block_range(te, diff)}
    if known:
        out["gain_log_score_unseen_build_leagues"] = SH.block_range([te[i] for i in known], diff[known])
    big = [i for i, t in enumerate(te) if t["big"]]
    if big:
        out["gain_log_score_unseen_big"] = SH.block_range([te[i] for i in big], diff[big])
    # Does a league's BUILD surplus carry over? Correlation of BUILD and UNSEEN (real - expected) per
    # game, over leagues with at least 20 games on both sides of the split.
    ht, et, nt = defaultdict(float), defaultdict(float), defaultdict(int)
    for t in te:
        ht[t["league_id"]] += t["hit"]
        et[t["league_id"]] += t["p"]
        nt[t["league_id"]] += 1
    nb = defaultdict(int)
    for t in tr:
        nb[t["league_id"]] += 1
    common = [lg for lg in fac if nb[lg] >= 20 and nt[lg] >= 20]
    if len(common) >= 5:
        a = np.array([(h[lg] - e[lg]) / nb[lg] for lg in common])
        b = np.array([(ht[lg] - et[lg]) / nt[lg] for lg in common])
        out["league_surplus_carry_over"] = {"leagues": len(common), "corr": round(float(np.corrcoef(a, b)[0, 1]), 3)}
    return out, fac


def coverage_doubles(rows, grid_of, fac, universe):
    """V51's research rule (one pair a day, highest five-line coverage among eligible games), but the
    pair is ranked by coverage x both legs' league factors. Lines and expected hits stay V51's."""
    by_day = defaultdict(list)
    for r in rows:
        if (universe == "all" or r["big"]) and r["n_books"] >= C.MIN_BOOKS and C.eligible(r["probs"]) \
                and r.get("core", True):
            by_day[r["day"]].append(r)
    o = {"days": 0, "five": 0, "ten": 0, "expected_five": 0.0, "expected_ten": 0.0, "per_day": []}
    for day, items in sorted(by_day.items()):
        if len(items) < 2:
            continue
        g = {r["fixture_id"]: grid_of(r) for r in items}
        best = None
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = items[i], items[j]
                if len(set(a["teams"]) | set(b["teams"])) < 4:
                    continue
                lines = M.five_lines(g[a["fixture_id"]], g[b["fixture_id"]], k=10)
                cov = sum(x["joint_probability"] for x in lines[:5])
                score = cov * fac.get(a["league_id"], 1.0) * fac.get(b["league_id"], 1.0)
                if best is None or score > best[0]:
                    best = (score, cov, a, b, lines)
        if best is None:
            continue
        _, cov, a, b, lines = best
        real = (f"{a['actual'][0]}-{a['actual'][1]}", f"{b['actual'][0]}-{b['actual'][1]}")
        hits = [(x["score1"], x["score2"]) == real for x in lines]
        o["days"] += 1
        o["five"] += any(hits[:5])
        o["ten"] += any(hits[:10])
        o["expected_five"] += cov
        o["expected_ten"] += sum(x["joint_probability"] for x in lines[:10])
        o["per_day"].append({"day": day, "pair": [a["fixture_id"], b["fixture_id"]],
                             "five": any(hits[:5]), "ten": any(hits[:10]), "five_cov": round(cov, 4)})
    o["expected_five"] = round(o["expected_five"], 3)
    o["expected_ten"] = round(o["expected_ten"], 3)
    return o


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
    # The cache is a local scratch file written by this script (pickle: never point it at a file
    # from elsewhere). It is reused only when the settings and the settled games are unchanged.
    cache = Path(args.cache) if args.cache else None
    raw = R.settled(V.ROOT)
    hl = json.loads((ROOT / "research/auto" / FROZEN_SHAPE).read_text())["half_life"]
    key = hashlib.sha256(json.dumps(
        [half_life, hl, par, FROZEN_SHAPE_FROM, FROZEN_REG_FROM, FROZEN_HALF_FROM, DEPTH_MIN_GAMES,
         sorted((str(r["fixture_id"]), r["day"], list(r["actual"])) for r in raw)],
        sort_keys=True, default=str).encode()).hexdigest()
    cached = pickle.loads(cache.read_bytes()) if cache and cache.exists() else None
    if isinstance(cached, dict) and cached.get("key") == key:
        rows, rows_shape = cached["rows"], cached["rows_shape"]
    else:
        rows = build(raw, half_life, par, ("half_state", "regulars"))
        rows_shape = build([r for r in raw if r["day"] >= FROZEN_SHAPE_FROM], hl, par, ("league_shape",))
        if cache:
            cache.write_bytes(pickle.dumps({"key": key, "rows": rows, "rows_shape": rows_shape}))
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
    hist = [r for r in rows if r["comps"].get("history") is not None]
    rep = {"generated_for": "auto research 2026-12-24", "written_at_utc": datetime.now(timezone.utc).isoformat(),
           "half_life": half_life, "v51_sources": base_groups,
           "games": len(rows), "build_days": f"{days[0]} to {days[days.index(split) - 1]}",
           "n_build_days": days.index(split), "unseen_days": f"{split} to {days[-1]}",
           "n_unseen_days": len(test_days), "build_games": len(train), "unseen_games": len(test),
           "unseen_big_games": sum(r["big"] for r in test),
           "v51_build_fit": {k: v for k, v in base.items() if v}, "v52_layer_build_fit": base_layer,
           "v51_vs_market_unseen": B.gain_vs(test, base, {}),
           "v52_vs_v51_unseen": SH.block_range(test, lp52 - SH.log_probs(test, grids["v51"])),
           "v52_note": "V52's Dixon-Coles pool only; its goal-line term (V54) has no BUILD days to be fitted on",
           "history_depth_games": {"with_history": len(hist),
                                   "both_sides_50_plus": sum(r["depth"] >= DEPTH_MIN_GAMES for r in hist),
                                   "median_smaller_side": float(np.median([r["depth"] for r in hist])) if hist else None},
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
        shallow = [r for r in test if r["comps"].get("history") is not None and not M._has(r, name)]
        entry.update({"status": "tested", "fit": {k: v for k, v in p.items() if v},
                      "own_params": {k: p[k] for k in names},
                      "gain_vs_v51_unseen_all": B.gain_vs(test, p, base),
                      "gain_vs_v51_unseen_with_it": B.gain_vs([r for r in test if M._has(r, name)], p, base),
                      "gain_vs_v51_unseen_history_but_shallow": B.gain_vs(shallow, p, base) if shallow else None,
                      "gain_vs_v51_unseen_big": B.gain_vs([r for r in test if r["big"]], p, base),
                      "gain_vs_v51_build": B.gain_vs(train, p, base),
                      "walk_forward_vs_v51": B.walk_forward(rows, base_names, names, test_days),
                      "v52_layer": layer,
                      "gain_vs_v52_unseen_all": SH.block_range(test, SH.log_probs(test, grids52[name]) - lp52)})
    rep["doubles_unseen_big"] = B.daily_doubles(test, grids, "big")
    rep["doubles_unseen_all"] = B.daily_doubles(test, grids, "all")
    cov, fac = league_coverage(train, test, grids["v51"])
    for universe in ("big", "all"):
        cov["doubles_unseen_" + universe] = coverage_doubles(test, grids["v51"], fac, universe)
    rep["league_coverage"] = cov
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
