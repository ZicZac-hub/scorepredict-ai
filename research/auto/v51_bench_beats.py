"""Daily auto-research bench, 25 Dec 2026: three more ideas against the CURRENT V51.

Research only. It never touches a locked record, V49's rules, any sealed V56-V63 rule or
registration, or V51's / V52's live weights; it reads settled games and the local evidence
caches and writes a report.

Same data, split, fitting and ranges as ``v51_bench.py`` and the later benches, whose functions
are reused (the evidence rows are built by ``v51_bench_depth.build`` with the same cache key):
settled games from ``v51_research.settled``, evidence as of 60 minutes before kickoff,
BUILD = the first 60% of Sydney days, UNSEEN = the rest, every weight fitted on BUILD days only
(``v51_model.fit``, prior pulling to zero).

"Current V51" = its live validated sources (``weights.json``) refitted on BUILD days. That
source list was itself chosen on all days, UNSEEN ones included, which favours V51, not the new
ideas.

All settings below were fixed before the first run and were not tuned. The ideas come from the
owner's V51 brief (12 Dec 2026) and were not yet in ``ideas.json``:

``beats_prices``     opponent-adjusted team strength. The bookmakers' expected goals for a past
                     game already allow for the opponent and the ground. Do sides that scored
                     (or conceded) more than the prices expected in their earlier games keep
                     doing so? For each side, its last ten earlier settled games in the price
                     store that had finished before this game's lock (kickoff + 120 minutes no
                     later than 60 minutes before this kickoff); at least three needed. Attack
                     ratio = (goals scored + 6 games' worth of "as priced") / (expected goals for
                     + the same); defence ratio likewise with goals conceded. Expected goals come
                     from the stored price grid of the earlier game (normalised, not smoothed).
                     Two coefficients on the log ratios, fitted on BUILD days: own attack ratio on
                     own goals, opponent's defence ratio on own goals.
``favourite_gate``   several exact-score models. V51 uses one set of weights for every game. Are
                     its sources worth different amounts when one side is a clear favourite? The
                     games are split at the median favourite's win chance (the larger of the
                     market's home-win and away-win chances) of the earlier games, and V51's live
                     sources are fitted separately on each half (only parameters with 150 games in
                     that half). Each UNSEEN game is scored with its half's weights.
``first_window``     worldwide pair selection. V56 decides 20-45 minutes before the first
                     kickoff, so its pair comes from the earliest kickoff window. What does that
                     cost against V51's research rule (best five-line coverage of the whole day)?
                     On UNSEEN days, with V51's grids: (a) best pair of the day; (b) best pair among the games
                     kicking off in [t0, t0 + 20 minutes], where t0 is the earliest kickoff that
                     starts a pair of four different teams within 20 minutes; (c) best pair within 20 minutes of each
                     other anywhere in the day. Same leg rules as ``v51_bench.daily_doubles``. The
                     grids are the same, so there is no log-probability gain: only hits and
                     expected hits. Evidence is as of 60 minutes before kickoff, not V56's
                     20-45 minutes with confirmed line-ups.

A range above zero is followed by a placebo test: for ``beats_prices`` its features are shuffled
between games of the same day (``v51_bench_dynamics.placebo``); for ``favourite_gate`` the games
are split into two halves at random instead of by the favourite's chance, 100 times.

It also re-measures the earlier promising ideas with their FROZEN weights on later days only:
``league_shape`` (frozen 18 Dec), ``missing_regulars`` (frozen 19 Dec, only injury lists
received before the lock) and ``half_state`` (frozen 20 Dec).

Run: ``python research/auto/v51_bench_beats.py [--cache PATH] [--out PATH]``
"""
from bisect import bisect_right
from collections import defaultdict
from datetime import datetime, timedelta, timezone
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
import v51_bench_depth as DE  # noqa: E402
import v51_bench_dynamics as DY  # noqa: E402
import v51_bench_shapes as SH  # noqa: E402
import v51_bench_squad as SQ  # noqa: E402
import v51_model as M  # noqa: E402
import v51_research as R  # noqa: E402

# ------------------------------------------------------------------ pre-specified settings
BEAT_WINDOW = 10            # each side's last ten earlier priced games
BEAT_MIN = 3
BEAT_PRIOR_GAMES = 6.0      # games' worth of "as priced"
FINISHED_AFTER = timedelta(minutes=120)   # an earlier game counts once kickoff + this is before the lock
WINDOW_MIN = 20             # first_window: both kickoffs within this many minutes
PLACEBO_REPS = 100
NEW_EFFECTS = {"a_beat": ("beat_att_h", "beat_att_a"), "d_beat": ("beat_def_a", "beat_def_h")}
NEW_FEATS = ("beat_att_h", "beat_att_a", "beat_def_h", "beat_def_a")


def extend_model():
    """Add the idea (and the frozen ones) in this process only; nothing on disk changes."""
    DE.extend_model()
    if "a_beat" in M.EFFECTS:
        return
    M.EFFECTS = dict(M.EFFECTS, **NEW_EFFECTS)
    M.FEATURE_NAMES = M.FEATURE_NAMES + NEW_FEATS
    M.COEFS = tuple(M.EFFECTS) + ("c_draw", "c_temp")
    M.PARAMS = tuple("w_" + c for c in M.COMPONENTS) + M.COEFS
    M.GROUPS = dict(M.GROUPS, beats_prices=tuple(NEW_EFFECTS))
    M.GROUP_FLAGS = dict(M.GROUP_FLAGS, beats_prices="has_beats")


# ------------------------------------------------------------------ beats_prices

def _xg(probs):
    tot = sum(probs.values())
    return (sum(h * p for (h, _), p in probs.items()) / tot, sum(a * p for (_, a), p in probs.items()) / tot)


def team_ledger(raw):
    """{team: sorted [(finished_ts, scored, conceded, xg_for, xg_against)]} from every settled priced game."""
    led = defaultdict(list)
    for r in raw:
        try:
            xh, xa = _xg(r["probs"])
        except (ZeroDivisionError, TypeError, ValueError):
            continue
        done = (V.utc(r["kickoff_utc"]) + FINISHED_AFTER).timestamp()
        hg, ag = r["actual"]
        h, a = (str(t) for t in r["teams"])
        led[h].append((done, hg, ag, xh, xa))
        led[a].append((done, ag, hg, xa, xh))
    for v in led.values():
        v.sort()
    return led


def beat_ratios(led, team, lock_ts):
    games = led.get(str(team)) or []
    past = games[:bisect_right(games, (lock_ts, math.inf))][-BEAT_WINDOW:]
    if len(past) < BEAT_MIN:
        return None
    n = len(past)
    gf, ga = sum(g[1] for g in past), sum(g[2] for g in past)
    xf, xa = sum(g[3] for g in past), sum(g[4] for g in past)
    kf, ka = BEAT_PRIOR_GAMES * xf / n, BEAT_PRIOR_GAMES * xa / n
    return math.log((gf + kf) / (xf + kf)), math.log((ga + ka) / (xa + ka)), n


def add_beats(rows, led):
    for r in rows:
        lock = (V.utc(r["kickoff_utc"]) - R.LOCK_BEFORE).timestamp()
        h, a = (beat_ratios(led, t, lock) for t in r["teams"])
        f = r["feats"]
        f["has_beats"] = h is not None and a is not None
        f["beat_att_h"], f["beat_def_h"] = (h[0], h[1]) if f["has_beats"] else (0.0, 0.0)
        f["beat_att_a"], f["beat_def_a"] = (a[0], a[1]) if f["has_beats"] else (0.0, 0.0)
        r["beat_games"] = min(h[2], a[2]) if f["has_beats"] else 0


# ------------------------------------------------------------------ favourite_gate

def fav(r):
    m = r["market"]
    return max(float(np.tril(m, -1).sum()), float(np.triu(m, 1).sum()))


def gate_fit(train, base_names, split_of=None):
    """Two weight sets: games at or above the median favourite's chance of ``train``, and below."""
    thr = float(np.median([fav(r) for r in train]))
    side = split_of or (lambda r: fav(r) >= thr)
    out = {"threshold": round(thr, 4)}
    for key, keep in (("hi", True), ("lo", False)):
        part = [r for r in train if side(r) == keep]
        names = [n for n in base_names if n in set(M.active_params(part))]
        out[key] = {"games": len(part), "active": names, "params": M.fit(part, active=names)["params"]}
    return out, side


def gate_diff(test, gate, side, base):
    diff = np.zeros(len(test))
    for key, keep in (("hi", True), ("lo", False)):
        idx = [i for i, r in enumerate(test) if side(r) == keep]
        if idx:
            st = M._stack([test[i] for i in idx])
            diff[idx] = M.loglik(st, gate[key]["params"]) - M.loglik(st, base)
    return diff


def game_range(diff, reps=2000, seed=51):
    rng = np.random.default_rng(seed)
    means = np.sort([diff[rng.integers(0, len(diff), len(diff))].mean() for _ in range(reps)])
    return round(float(means[int(0.025 * reps)]), 5), round(float(means[int(0.975 * reps) - 1]), 5)


def gate_report(rows, test, gate, side, base):
    diff = gate_diff(test, gate, side, base)
    out = SH.block_range(test, diff)
    out["game_low_95"], out["game_high_95"] = game_range(diff)
    for key, keep in (("hi", True), ("lo", False)):
        idx = [i for i, r in enumerate(test) if side(r) == keep]
        out["unseen_" + key] = SH.block_range([test[i] for i in idx], diff[idx]) if idx else None
    return out


def gate_walk_forward(rows, base_names, test_days):
    diffs = []
    for day in test_days:
        train = [r for r in rows if r["day"] < day]
        today = [r for r in rows if r["day"] == day]
        if not today or len(train) < M.MIN_ROWS:
            continue
        b = M.fit(train, active=base_names)["params"]
        gate, side = gate_fit(train, base_names)
        diffs.append(float(gate_diff(today, gate, side, b).mean()))
    if not diffs:
        return {"days": 0}
    rng = np.random.default_rng(7)
    boots = sorted(float(np.mean(rng.choice(diffs, len(diffs)))) for _ in range(2000))
    return {"days": len(diffs), "mean_daily_gain": round(float(np.mean(diffs)), 5),
            "low_95": round(boots[50], 5), "high_95": round(boots[1949], 5),
            "days_better": int(sum(d > 0 for d in diffs))}


def gate_placebo(train, test, base_names, base, real, reps=PLACEBO_REPS, seed=25):
    """Random halves of the same sizes instead of the favourite split."""
    rng = np.random.default_rng(seed)
    means, above = [], 0
    for _ in range(reps):
        coin = {r["fixture_id"]: bool(rng.integers(0, 2)) for r in train + test}
        gate, side = gate_fit(train, base_names, split_of=lambda r: coin[r["fixture_id"]])
        g = SH.block_range(test, gate_diff(test, gate, side, base))
        means.append(g["mean"])
        above += g["low_95"] > 0
    return {"reps": reps, "real_mean": real["mean"], "shuffles_as_good": int(sum(m >= real["mean"] for m in means)),
            "p": round((1 + sum(m >= real["mean"] for m in means)) / (reps + 1), 4),
            "shuffles_with_range_above_zero": int(above), "shuffle_mean": round(float(np.mean(means)), 5)}


# ------------------------------------------------------------------ first_window

def _ts(r):
    return V.utc(r["kickoff_utc"]).timestamp()


def window_doubles(rows, grid_of, universe):
    by_day = defaultdict(list)
    for r in rows:
        if (universe == "all" or r["big"]) and r["n_books"] >= C.MIN_BOOKS and C.eligible(r["probs"]) \
                and r.get("core", True):
            by_day[r["day"]].append(r)
    rules = ("day_best", "first_window", "any_window")
    out = {k: {"days": 0, "five": 0, "ten": 0, "expected_five": 0.0, "expected_ten": 0.0, "per_day": []} for k in rules}
    for day, items in sorted(by_day.items()):
        if len(items) < 2:
            continue
        items = sorted(items, key=lambda r: (_ts(r), str(r["fixture_id"])))
        g = {r["fixture_id"]: grid_of(r) for r in items}
        pairs = []
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = items[i], items[j]
                if len(set(a["teams"]) | set(b["teams"])) < 4:
                    continue
                lines = M.five_lines(g[a["fixture_id"]], g[b["fixture_id"]], k=10)
                cov = sum(x["joint_probability"] for x in lines[:5])
                pairs.append((cov, a, b, lines, abs(_ts(b) - _ts(a)) <= WINDOW_MIN * 60, min(_ts(a), _ts(b)),
                              max(_ts(a), _ts(b))))
        if not pairs:
            continue
        chosen = {"day_best": max(pairs, key=lambda p: p[0])}
        near = [p for p in pairs if p[4]]
        if near:
            first = min(p[5] for p in near)
            # the earliest window: games kicking off in [t0, t0 + 20 min], t0 = the first kickoff that starts such a pair
            chosen["first_window"] = max((p for p in near if p[6] <= first + WINDOW_MIN * 60), key=lambda p: p[0])
            chosen["any_window"] = max(near, key=lambda p: p[0])
        for rule, (cov, a, b, lines, *_) in chosen.items():
            real = (f"{a['actual'][0]}-{a['actual'][1]}", f"{b['actual'][0]}-{b['actual'][1]}")
            hits = [(x["score1"], x["score2"]) == real for x in lines]
            o = out[rule]
            o["days"] += 1
            o["five"] += any(hits[:5])
            o["ten"] += any(hits[:10])
            o["expected_five"] += cov
            o["expected_ten"] += sum(x["joint_probability"] for x in lines[:10])
            o["per_day"].append({"day": day, "pair": [a["fixture_id"], b["fixture_id"]], "five": any(hits[:5]),
                                 "ten": any(hits[:10]), "five_cov": round(cov, 4)})
    for o in out.values():
        o["expected_five"] = round(o["expected_five"], 3)
        o["expected_ten"] = round(o["expected_ten"], 3)
    return out


# ------------------------------------------------------------------ rows (same cache as v51_bench_depth)

def load_rows(cache_path):
    live = json.loads((ROOT / "data/v47_pro_five/v51/weights.json").read_text())
    half_life = int(live.get("half_life") or M.DEFAULT_HALF_LIFE)
    par = json.loads((ROOT / "research/auto" / DE.FROZEN_HALF).read_text())["half_time_state"]
    raw = R.settled(V.ROOT)
    hl = json.loads((ROOT / "research/auto" / DE.FROZEN_SHAPE).read_text())["half_life"]
    key = hashlib.sha256(json.dumps(
        [half_life, hl, par, DE.FROZEN_SHAPE_FROM, DE.FROZEN_REG_FROM, DE.FROZEN_HALF_FROM, DE.DEPTH_MIN_GAMES,
         sorted((str(r["fixture_id"]), r["day"], list(r["actual"])) for r in raw)],
        sort_keys=True, default=str).encode()).hexdigest()
    cache = Path(cache_path) if cache_path else None
    cached = pickle.loads(cache.read_bytes()) if cache and cache.exists() else None
    if isinstance(cached, dict) and cached.get("key") == key:
        rows, rows_shape = cached["rows"], cached["rows_shape"]
    else:
        rows = DE.build(raw, half_life, par, ("half_state", "regulars"))
        rows_shape = DE.build([r for r in raw if r["day"] >= DE.FROZEN_SHAPE_FROM], hl, par, ("league_shape",))
        if cache:
            cache.write_bytes(pickle.dumps({"key": key, "rows": rows, "rows_shape": rows_shape}))
    return live, half_life, raw, rows, rows_shape


# ------------------------------------------------------------------ report

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache")
    ap.add_argument("--out")
    args = ap.parse_args()
    args.cache, args.out = (str(Path(p).resolve()) if p else None for p in (args.cache, args.out))
    os.chdir(ROOT)                            # V.ROOT is the relative "data" folder
    extend_model()
    live, half_life, raw, rows, rows_shape = load_rows(args.cache)
    add_beats(rows, team_ledger(raw))
    base_groups = list(live.get("validated_sources") or [])
    days = sorted({r["day"] for r in rows})
    split = days[int(len(days) * R.TRAIN_SHARE)]
    train = [r for r in rows if r["day"] < split]
    test = [r for r in rows if r["day"] >= split]
    test_days = sorted({r["day"] for r in test})
    base_names = [n for g in base_groups for n in M.GROUPS[g]]
    trainable = set(M.active_params(train))
    base = M.fit(train, active=base_names)["params"]
    base_layer = SH.v52_weight(train, base)
    grids = {"market": lambda r: r["market"], "v51": lambda r: R._grid(r, base)}
    lp52 = SH.log_probs(test, lambda r: SH.v52_grid(r, base, base_layer))
    rep = {"generated_for": "auto research 2026-12-25", "written_at_utc": datetime.now(timezone.utc).isoformat(),
           "half_life": half_life, "v51_sources": base_groups, "v51_fitted_at_utc": live.get("fitted_at_utc"),
           "games": len(rows), "build_days": f"{days[0]} to {days[days.index(split) - 1]}",
           "n_build_days": days.index(split), "unseen_days": f"{split} to {days[-1]}",
           "n_unseen_days": len(test_days), "build_games": len(train), "unseen_games": len(test),
           "unseen_big_games": sum(r["big"] for r in test),
           "v51_build_fit": {k: v for k, v in base.items() if v}, "v52_layer_build_fit": base_layer,
           "v51_vs_market_unseen": B.gain_vs(test, base, {}),
           "v52_vs_v51_unseen": SH.block_range(test, lp52 - SH.log_probs(test, grids["v51"])),
           "v52_note": "V52's Dixon-Coles pool only; its goal-line term (V54) has no BUILD days to be fitted on",
           "methods": {}}

    # beats_prices
    name = "beats_prices"
    names = list(M.GROUPS[name])
    with_it = [r for r in rows if r["feats"]["has_beats"]]
    entry = {"build_games_with_it": sum(M._has(r, name) for r in train),
             "unseen_games_with_it": sum(M._has(r, name) for r in test),
             "median_games_per_side_unseen": float(np.median([r["beat_games"] for r in with_it if r["day"] >= split]))
             if any(r["day"] >= split for r in with_it) else None,
             "feature_spread_build": {k: [round(float(np.percentile([r["feats"][k] for r in with_it if r["day"] < split], q)), 4)
                                          for q in (10, 50, 90)] for k in NEW_FEATS}
             if any(r["day"] < split for r in with_it) else None}
    rep["methods"][name] = entry
    if not all(n in trainable for n in names):
        entry["status"] = "too_few_build_games"
        entry["walk_forward_late_days"] = DY.late_walk_forward(rows, base_names, name, test_days)
    else:
        p = M.fit(train, active=base_names + names)["params"]
        layer = SH.v52_weight(train, p)
        grids[name] = lambda r, p=p: R._grid(r, p)
        entry.update({"status": "tested", "fit": {k: v for k, v in p.items() if v},
                      "own_params": {k: p[k] for k in names},
                      "gain_vs_v51_unseen_all": B.gain_vs(test, p, base),
                      "gain_vs_v51_unseen_with_it": B.gain_vs([r for r in test if M._has(r, name)], p, base),
                      "gain_vs_v51_unseen_big": B.gain_vs([r for r in test if r["big"]], p, base),
                      "gain_vs_v51_build": B.gain_vs(train, p, base),
                      "walk_forward_vs_v51": B.walk_forward(rows, base_names, names, test_days),
                      "v52_layer": layer,
                      "gain_vs_v52_unseen_all": SH.block_range(
                          test, SH.log_probs(test, lambda r, p=p, layer=layer: SH.v52_grid(r, p, layer)) - lp52)})
        if entry["gain_vs_v51_unseen_all"]["low_95"] > 0:
            entry["placebo"] = DY.placebo(rows, split, base_names, name, PLACEBO_REPS)

    # favourite_gate
    gate, side = gate_fit(train, base_names)
    grids["favourite_gate"] = lambda r: R._grid(r, gate["hi"]["params"] if side(r) else gate["lo"]["params"])
    g_unseen = gate_report(rows, test, gate, side, base)
    rep["methods"]["favourite_gate"] = {
        "status": "tested", "threshold_favourite_win_chance": gate["threshold"],
        "halves_build": {k: {"games": gate[k]["games"], "active": gate[k]["active"],
                             "fit": {n: v for n, v in gate[k]["params"].items() if v}} for k in ("hi", "lo")},
        "unseen_games_hi": sum(side(r) for r in test), "unseen_games_lo": sum(not side(r) for r in test),
        "gain_vs_v51_unseen_all": g_unseen,
        "gain_vs_v51_unseen_big": SH.block_range([r for r in test if r["big"]],
                                                 gate_diff([r for r in test if r["big"]], gate, side, base)),
        "gain_vs_v51_build": SH.block_range(train, gate_diff(train, gate, side, base)),
        "walk_forward_vs_v51": gate_walk_forward(rows, base_names, test_days)}
    if g_unseen["low_95"] > 0:
        rep["methods"]["favourite_gate"]["placebo"] = gate_placebo(train, test, base_names, base, g_unseen)

    # doubles, one a day, on UNSEEN days
    rep["doubles_unseen_big"] = B.daily_doubles(test, grids, "big")
    rep["doubles_unseen_all"] = B.daily_doubles(test, grids, "all")

    # first_window
    rep["methods"]["first_window"] = {
        "status": "tested", "window_minutes": WINDOW_MIN,
        "doubles_unseen_all": window_doubles(test, grids["v51"], "all"),
        "doubles_unseen_big": window_doubles(test, grids["v51"], "big"),
        "doubles_build_all": window_doubles(train, grids["v51"], "all")}

    rep["frozen_league_shape"] = DY.frozen(rows_shape, "league_shape", DE.FROZEN_SHAPE, DE.FROZEN_SHAPE_FROM)
    rep["frozen_missing_regulars"] = DY.frozen(rows, "missing_regulars", DE.FROZEN_REG, DE.FROZEN_REG_FROM,
                                               keep=SQ.received_before_lock)
    rep["frozen_half_state"] = DY.frozen(rows, "half_state", DE.FROZEN_HALF, DE.FROZEN_HALF_FROM)
    text = json.dumps(rep, indent=1, default=str)
    if args.out:
        Path(args.out).write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
