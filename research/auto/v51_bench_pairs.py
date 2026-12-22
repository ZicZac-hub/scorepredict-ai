"""Daily auto-research bench, 22 Dec 2026: two more ideas against the CURRENT V51.

Research only. It never touches a locked record, V49's rules, V56's / V57's sealed rules or
V51's / V52's live weights; it reads settled games and the local evidence caches and writes a
report.

Same data, split, fitting and ranges as ``v51_bench.py`` and the later benches, whose functions
are reused: settled games from ``v51_research.settled``, evidence as of 60 minutes before
kickoff, BUILD = the first 60% of Sydney days, UNSEEN = the rest, every weight fitted on BUILD
days only (``v51_model.fit``, prior pulling to zero).

"Current V51" = its live validated sources (``weights.json``) refitted on BUILD days. That
source list was itself chosen on all days, UNSEEN ones included, which favours V51, not the new
ideas.

All settings below were fixed before the first run and were not tuned. The ideas come from the
owner's V51 brief (12 Dec 2026) and were not yet in ``ideas.json``:

``h2h_scores``        head-to-head, exact scores. V51's head-to-head source moves the goal RATES
                      towards what the two sides scored against each other, and ``h2h_draws``
                      (21 Dec) tested draws. This asks whether the same SCORELINES come back:
                      the stored meetings' scores, turned to today's home side (two-year
                      half-life and 60% for a meeting at the other ground, both as V51's
                      head-to-head), mixed with the market's grid by six meetings' worth of the
                      market, as one more source in V51's pool. Three meetings needed; same gate
                      as V51's team-history sources.
``pair_calibration``  worldwide pair selection. The daily double picks the pair whose five lines
                      cover the most probability, so any game type whose top scores the model
                      over-promises is picked too often. Per game: p3 = V51's chance that the
                      real score is one of its three likeliest scores (a five-line double uses
                      two or three scores per leg). A logistic calibration of the real top-3 hit
                      on logit(p3), core evidence (team history and home/away form), big league,
                      log(number of bookmakers) and the Jensen-Shannon gap between the market
                      grid and V51's team-history grid (0 without one), fitted on BUILD games
                      with a normal prior of sd 1 on every slope (as V51's availability
                      coefficients). Control: intercept and logit(p3) only, which re-scales every
                      game alike and cannot change a pick. Selection: each pair's five-line
                      coverage times calibrated/raw p3 of both legs; V51's own pick rule
                      otherwise (``v51_bench.daily_doubles``). Scored on UNSEEN games by the log
                      score of the real top-3 hit, and by the doubles it picks.

Every grid idea whose range is above zero is followed by a placebo test (``--placebo``, the same
shuffle as ``v51_bench_dynamics.placebo``).

It also re-measures the earlier promising ideas with their FROZEN weights on later days only:
``league_shape`` (frozen 18 Dec), ``missing_regulars`` (frozen 19 Dec, only injury lists
received before the lock) and ``half_state`` (frozen 20 Dec).

Run: ``python research/auto/v51_bench_pairs.py [--cache PATH] [--out PATH] [--placebo NAME --reps N]``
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
import v51_bench_ratings as RT  # noqa: E402
import v51_bench_shapes as SH  # noqa: E402
import v51_bench_squad as SQ  # noqa: E402
import v51_full_evidence as F  # noqa: E402
import v51_model as M  # noqa: E402
import v51_research as R  # noqa: E402
import v51_sources as S  # noqa: E402
import v52_model as L  # noqa: E402

# ------------------------------------------------------------------ pre-specified settings
H2H_SCORE_PRIOR = 6.0       # meetings' worth of the market grid
H2H_SCORE_MIN = 3           # meetings needed
TOP_K = 3                   # scores per leg whose joint chance is calibrated
CAL_PRIOR_SD = 1.0          # normal prior on every calibration slope (as M.COEF_PRIOR_SD)
CAL_FEATURES = ("logit_p3", "core", "big", "log_books", "js_history")
CONTROL_FEATURES = ("logit_p3",)
FROZEN_SHAPE, FROZEN_SHAPE_FROM = RT.FROZEN_SHAPE, RT.FROZEN_SHAPE_FROM
FROZEN_REG, FROZEN_REG_FROM = RT.FROZEN_REG, RT.FROZEN_REG_FROM
FROZEN_HALF, FROZEN_HALF_FROM = RT.FROZEN_HALF, RT.FROZEN_HALF_FROM
GRIDS = ("h2h_scores",)
EXTRA = ("half_state", "league_shape")

G = M.G


def extend_model():
    """Add the idea (and the three frozen ones) in this process only; nothing on disk changes."""
    RT.extend_model()                         # adds half_state, league_shape, missing_regulars
    if GRIDS[0] in M.COMPONENTS:
        return
    M.COMPONENTS = M.COMPONENTS + GRIDS
    M.PARAMS = tuple("w_" + c for c in M.COMPONENTS) + M.COEFS
    M.GROUPS = dict(M.GROUPS, **{n: ("w_" + n,) for n in GRIDS})


# ------------------------------------------------------------------ head-to-head scorelines

def h2h_scores(games, hid, aid, kickoff, market):
    cutoff = M._ts(kickoff)
    counts = np.zeros((G, G))
    weight = 0.0
    n = 0
    for t, h, a, hg, ag in M._clean(games, kickoff):
        if {h, a} != {hid, aid}:
            continue
        w = 0.5 ** ((cutoff - t) / 86400.0 / M.H2H_HALF_LIFE) * (1.0 if h == hid else M.H2H_OTHER_VENUE)
        x, y = (hg, ag) if h == hid else (ag, hg)
        counts[min(x, G - 1), min(y, G - 1)] += w
        weight += w
        n += 1
    if n < H2H_SCORE_MIN:
        return None, n
    grid = (counts + H2H_SCORE_PRIOR * market) / (weight + H2H_SCORE_PRIOR)
    return grid / grid.sum(), n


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
    comps.update({n: None for n in GRIDS + RT.GRIDS + (RT.CONTROL,) + EXTRA})
    meetings = 0
    if comps.get("history") is not None:          # same gate as V51's team-history sources
        comps["h2h_scores"], meetings = h2h_scores(ev["games"], hid, aid, kickoff, market)
        if "league_shape" in _WITH:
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
            "kickoff_utc": r["kickoff_utc"], "n_books": r["n_books"], "meetings": meetings,
            "dc": L._norm(L.dc_grid_from_probs(r["probs"]))}


def build(rows_raw, half_life, par, extras, workers=2):
    with ProcessPoolExecutor(workers, initializer=_init, initargs=(half_life, par, extras)) as pool:
        return [x for x in pool.map(_one, rows_raw, chunksize=20) if x]


# ------------------------------------------------------------------ pair calibration

def _top_cells(grid, k=TOP_K):
    flat = grid.ravel()
    return np.argsort(-flat, kind="stable")[:k]


def _js(p, q):
    p, q = np.maximum(p.ravel(), 1e-15), np.maximum(q.ravel(), 1e-15)
    m = 0.5 * (p + q)
    return float(0.5 * (p * np.log(p / m)).sum() + 0.5 * (q * np.log(q / m)).sum())


def cal_inputs(rows, params):
    """Per game: p3, the real top-3 hit and the calibration features, from V51 grids under ``params``."""
    out = []
    for r in rows:
        g = R._grid(r, params)
        top = _top_cells(g)
        p3 = float(g.ravel()[top].sum())
        cell = min(r["actual"][0], G - 1) * G + min(r["actual"][1], G - 1)
        hist = r["comps"].get("history")
        p3c = min(max(p3, 1e-6), 1 - 1e-6)
        out.append({"p3": p3, "hit": int(cell in set(top.tolist())),
                    "logit_p3": math.log(p3c / (1 - p3c)), "core": float(bool(r["core"])),
                    "big": float(bool(r["big"])), "log_books": math.log(max(int(r["n_books"] or 1), 1)),
                    "js_history": _js(r["market"], hist) if hist is not None else 0.0})
    return out


def fit_logistic(inputs, names, sd=CAL_PRIOR_SD, iters=50):
    """Ridge logistic regression (no prior on the intercept) by Newton's method."""
    X = np.column_stack([np.ones(len(inputs))] + [[x[n] for x in inputs] for n in names])
    y = np.array([x["hit"] for x in inputs], dtype=float)
    prior = np.diag([0.0] + [1.0 / sd ** 2] * len(names))
    beta = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-(X @ beta)))
        grad = X.T @ (y - p) - prior @ beta
        hess = X.T @ (X * (p * (1 - p))[:, None]) + prior
        step = np.linalg.solve(hess, grad)
        beta += step
        if np.abs(step).max() < 1e-10:
            break
    return {"intercept": float(beta[0]), **{n: float(b) for n, b in zip(names, beta[1:])}}


def predict(inputs, coefs):
    names = [k for k in coefs if k != "intercept"]
    z = np.array([coefs["intercept"] + sum(coefs[n] * x[n] for n in names) for x in inputs])
    return 1 / (1 + np.exp(-z))


def bernoulli_ll(p, y):
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return y * np.log(p) + (1 - y) * np.log(1 - p)


def calibration_table(inputs, p_cal=None, bins=5):
    p3 = np.array([x["p3"] for x in inputs])
    y = np.array([x["hit"] for x in inputs])
    edges = np.quantile(p3, np.linspace(0, 1, bins + 1))
    out = []
    for i in range(bins):
        sel = (p3 >= edges[i]) & ((p3 <= edges[i + 1]) if i == bins - 1 else (p3 < edges[i + 1]))
        if not sel.any():
            continue
        row = {"p3_from": round(float(edges[i]), 3), "p3_to": round(float(edges[i + 1]), 3), "games": int(sel.sum()),
               "v51_expected": round(float(p3[sel].sum()), 1), "real": int(y[sel].sum())}
        if p_cal is not None:
            row["calibrated_expected"] = round(float(p_cal[sel].sum()), 1)
        out.append(row)
    return out


def daily_doubles_scored(rows, grid, factor, universe):
    """``v51_bench.daily_doubles`` with each pair's coverage multiplied by both legs' ``factor``."""
    by_day = defaultdict(list)
    for r in rows:
        if (universe == "all" or r["big"]) and r["n_books"] >= C.MIN_BOOKS and C.eligible(r["probs"]) \
                and r.get("core", True):
            by_day[r["day"]].append(r)
    o = {"days": 0, "five": 0, "ten": 0, "expected_five": 0.0, "expected_ten": 0.0,
         "calibrated_expected_five": 0.0, "legs_in_top3": 0, "legs_expected_top3": 0.0, "per_day": []}
    for day, items in sorted(by_day.items()):
        if len(items) < 2:
            continue
        g = {r["fixture_id"]: grid(r) for r in items}
        best = None
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = items[i], items[j]
                if len(set(a["teams"]) | set(b["teams"])) < 4:
                    continue
                lines = M.five_lines(g[a["fixture_id"]], g[b["fixture_id"]], k=10)
                cov = sum(x["joint_probability"] for x in lines[:5])
                score = cov * factor(a) * factor(b)
                if best is None or score > best[0]:
                    best = (score, cov, a, b, lines)
        if best is None:
            continue
        score, cov, a, b, lines = best
        real = (f"{a['actual'][0]}-{a['actual'][1]}", f"{b['actual'][0]}-{b['actual'][1]}")
        hits = [(x["score1"], x["score2"]) == real for x in lines]
        o["days"] += 1
        o["five"] += any(hits[:5])
        o["ten"] += any(hits[:10])
        o["expected_five"] += cov
        o["expected_ten"] += sum(x["joint_probability"] for x in lines[:10])
        o["calibrated_expected_five"] += score
        for leg in (a, b):
            top = _top_cells(g[leg["fixture_id"]])
            cell = min(leg["actual"][0], G - 1) * G + min(leg["actual"][1], G - 1)
            o["legs_in_top3"] += int(cell in set(top.tolist()))
            o["legs_expected_top3"] += float(g[leg["fixture_id"]].ravel()[top].sum())
        o["per_day"].append({"day": day, "pair": [a["fixture_id"], b["fixture_id"]], "five": any(hits[:5]),
                             "ten": any(hits[:10]), "five_cov": round(cov, 4), "score": round(score, 4)})
    for k in ("expected_five", "expected_ten", "calibrated_expected_five", "legs_expected_top3"):
        o[k] = round(o[k], 3)
    return o


def pair_calibration(rows, train, test, base):
    tin, sin = cal_inputs(train, base), cal_inputs(test, base)
    full = fit_logistic(tin, CAL_FEATURES)
    ctrl = fit_logistic(tin, CONTROL_FEATURES)
    y = np.array([x["hit"] for x in sin], dtype=float)
    raw = np.array([x["p3"] for x in sin])
    p_full, p_ctrl = predict(sin, full), predict(sin, ctrl)
    ll_raw, ll_full, ll_ctrl = (bernoulli_ll(p, y) for p in (raw, p_full, p_ctrl))
    big = np.array([bool(r["big"]) for r in test])
    rep = {"top_k": TOP_K, "features": list(CAL_FEATURES), "fit_build_full": full, "fit_build_control": ctrl,
           "build_games": len(tin), "unseen_games": len(sin),
           "build_v51_expected_vs_real_top3": [round(sum(x["p3"] for x in tin), 1), sum(x["hit"] for x in tin)],
           "unseen_v51_expected_vs_real_top3": [round(float(raw.sum()), 1), int(y.sum())],
           "unseen_big_v51_expected_vs_real_top3": [round(float(raw[big].sum()), 1), int(y[big].sum())],
           "unseen_full_expected_top3": round(float(p_full.sum()), 1),
           "unseen_control_expected_top3": round(float(p_ctrl.sum()), 1),
           "unseen_table": calibration_table(sin, p_full),
           "logscore_gain_full_vs_v51_unseen": SH.block_range(test, ll_full - ll_raw),
           "logscore_gain_control_vs_v51_unseen": SH.block_range(test, ll_ctrl - ll_raw),
           "logscore_gain_full_vs_control_unseen": SH.block_range(test, ll_full - ll_ctrl),
           "logscore_gain_full_vs_control_unseen_big": SH.block_range([r for r, b in zip(test, big) if b],
                                                                     (ll_full - ll_ctrl)[big]) if big.any() else None}
    p_of = {r["fixture_id"]: (x["p3"], float(pc)) for r, x, pc in zip(test, sin, p_full)}
    p_of_ctrl = {r["fixture_id"]: (x["p3"], float(pc)) for r, x, pc in zip(test, sin, p_ctrl)}
    grid = lambda r: R._grid(r, base)                                     # noqa: E731
    one = lambda r: 1.0                                                   # noqa: E731
    full_f = lambda r: p_of[r["fixture_id"]][1] / max(p_of[r["fixture_id"]][0], 1e-9)    # noqa: E731
    ctrl_f = lambda r: p_of_ctrl[r["fixture_id"]][1] / max(p_of_ctrl[r["fixture_id"]][0], 1e-9)  # noqa: E731
    for universe in ("big", "all"):
        v51 = daily_doubles_scored(test, grid, one, universe)
        cal = daily_doubles_scored(test, grid, full_f, universe)
        ctl = daily_doubles_scored(test, grid, ctrl_f, universe)
        changed = sum(a["pair"] != b["pair"] for a, b in zip(v51["per_day"], cal["per_day"]))
        rep["doubles_unseen_" + universe] = {"v51": v51, "pair_calibration": cal, "control": ctl,
                                             "days_with_a_different_pair": changed}
    return rep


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
    mt = np.array([r["meetings"] for r in rows if r["comps"].get("history") is not None])
    rep = {"generated_for": "auto research 2026-12-22", "written_at_utc": datetime.now(timezone.utc).isoformat(),
           "half_life": half_life, "v51_sources": base_groups,
           "games": len(rows), "build_days": f"{days[0]} to {days[days.index(split) - 1]}",
           "n_build_days": days.index(split), "unseen_days": f"{split} to {days[-1]}",
           "n_unseen_days": len(test_days), "build_games": len(train), "unseen_games": len(test),
           "unseen_big_games": sum(r["big"] for r in test),
           "v51_build_fit": {k: v for k, v in base.items() if v}, "v52_layer_build_fit": base_layer,
           "v51_vs_market_unseen": B.gain_vs(test, base, {}),
           "v52_vs_v51_unseen": SH.block_range(test, lp52 - SH.log_probs(test, grids["v51"])),
           "v52_note": "V52's Dixon-Coles pool only; its goal-line term (V54) has no BUILD days to be fitted on",
           "meetings_per_game_with_history": {"games": int(len(mt)), "with_3_or_more": int((mt >= H2H_SCORE_MIN).sum()),
                                              "median": float(np.median(mt)) if len(mt) else None},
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
    rep["doubles_unseen_all_v52"] = B.daily_doubles(test, grids52, "all")
    rep["pair_calibration"] = pair_calibration(rows, train, test, base)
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
