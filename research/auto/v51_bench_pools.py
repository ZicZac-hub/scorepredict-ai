"""Daily auto-research bench, 26 Dec 2026: three more ideas against the CURRENT V51.

Research only. It never touches a locked record, V49's rules, any sealed V56-V63 rule or
registration, or V51's / V52's live weights; it reads settled games and the local evidence
caches and writes a report.

Same data, split, fitting and ranges as ``v51_bench.py`` and the later benches, whose functions
are reused (the evidence rows come from ``v51_bench_beats.load_rows``, the same cache key):
settled games from ``v51_research.settled``, evidence as of 60 minutes before kickoff,
BUILD = the first 60% of Sydney days, UNSEEN = the rest, every weight fitted on BUILD days only
with V51's own prior (sd 0.3 pulling each weight to zero), bounds (0 to 0.9 each, 0.95 in all)
and 150-game gate.

"Current V51" = its live validated sources (``weights.json``) refitted on BUILD days. That
source list was itself chosen on all days, UNSEEN ones included, which favours V51, not the new
ideas.

All settings below were fixed before the first run and were not tuned. The ideas come from the
owner's V51 brief (12 Dec 2026) and were not yet in ``ideas.json``:

``linear_pool``      several exact-score models. V51 pools the market and its sources
                     geometrically (a weighted average of LOG probabilities), which keeps a score
                     unlikely if any source calls it unlikely. A linear pool (a weighted average of
                     the probabilities themselves) keeps a score alive if any source gives it a
                     real chance, so it has fatter tails. Same live sources, same gate, same prior
                     and bounds, weights fitted by maximum likelihood on BUILD days:
                     q = (1 - sum of the weights of the sources the game has) x market
                     + sum of (weight x source grid). Every grid is normalised first.
``two_memories``     opponent-adjusted team strength. V51 fits its team strengths with ONE
                     half-life (chosen from 90, 180 and 365 days by its own procedure). Does a
                     second, short-memory fit add to it? The same opponent-adjusted Poisson
                     strength model (``v51_model.fit_strength``, same evidence, same minimum of
                     team games) with the 90-day half-life, V51's shortest candidate, enters V51's
                     pool as one more source (``w_history_short``). If the live half-life is 90
                     days, the 365-day fit is used instead.
``second_window``    worldwide pair selection. V56 decides 20-45 minutes before the first kickoff
                     and takes the first pair that qualifies, so its pair usually comes from the
                     earliest kickoff window. The daily report previews the first TWO windows.
                     What does the second window give against the first, and the better of the
                     two (by V51's five-line coverage)? Window 1 = pairs of four different teams
                     kicking off within 20 minutes of each other, both in [t0, t0 + 20 min], t0 =
                     the earliest kickoff that starts such a pair; window 2 = the same from t1 =
                     the earliest such start after t0 + 20 minutes. V51's grids, same leg rules as
                     ``v51_bench.daily_doubles``, so there is no log-probability gain: hits and
                     expected hits only. Evidence as of 60 minutes before kickoff, not V56's 20-45
                     minutes with confirmed line-ups.

A range above zero is followed by a placebo test: for ``two_memories`` its correction over the
market is shuffled between games of the same day (``v51_bench_dynamics.placebo``); for
``linear_pool`` each source grid's correction over the market is shuffled the same way, 100 times.

It also re-measures the earlier promising ideas with their FROZEN weights on later days only:
``league_shape`` (frozen 18 Dec), ``missing_regulars`` (frozen 19 Dec, only injury lists
received before the lock) and ``half_state`` (frozen 20 Dec).

Run: ``python research/auto/v51_bench_pools.py [--cache PATH] [--short-cache PATH] [--out PATH]``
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
import v51_bench_beats as BB  # noqa: E402
import v51_bench_depth as DE  # noqa: E402
import v51_bench_dynamics as DY  # noqa: E402
import v51_bench_shapes as SH  # noqa: E402
import v51_bench_squad as SQ  # noqa: E402
import v51_full_evidence as F  # noqa: E402
import v51_model as M  # noqa: E402
import v51_research as R  # noqa: E402
import v51_sources as S  # noqa: E402
import v52_model as L  # noqa: E402

# ------------------------------------------------------------------ pre-specified settings
SHORT_HALF_LIFE, SHORT_ALT = 90, 365      # two_memories: V51's shortest candidate (365 if live is 90)
WINDOW_MIN = 20                           # second_window: both kickoffs within this many minutes
PLACEBO_REPS = 100
SHORT = "history_short"


def extend_model():
    """Add the idea (and the frozen ones) in this process only; nothing on disk changes."""
    BB.extend_model()
    if SHORT in M.COMPONENTS:
        return
    M.COMPONENTS = M.COMPONENTS + (SHORT,)
    M.PARAMS = tuple("w_" + c for c in M.COMPONENTS) + M.COEFS
    M.GROUPS = dict(M.GROUPS, **{SHORT: ("w_" + SHORT,)})


# ------------------------------------------------------------------ two_memories: rows

_HL = None


def _init(hl):
    global _HL
    _HL = hl


def _short_one(r):
    kickoff = V.utc(r["kickoff_utc"])
    fixture = R._fixture(r)
    try:
        ev = S.evidence(V.ROOT, fixture, kickoff - R.LOCK_BEFORE, league_id=r["league_id"], backfilled=True)
        strength = M.fit_strength(ev["games"], kickoff, half_life=_HL)
    except V.BAD:
        return r["fixture_id"], None
    hid, aid = str(fixture["home_team_id"]), str(fixture["away_team_id"])
    rates = M.match_rates(strength, hid, aid) if strength else None
    if not rates or M.team_games(strength, hid) < F.MIN_TEAM_GAMES or M.team_games(strength, aid) < F.MIN_TEAM_GAMES:
        return r["fixture_id"], None
    return r["fixture_id"], M.dc_matrix(*rates)


def short_grids(raw, keep, hl, cache_path=None, workers=2):
    want = [r for r in raw if r["fixture_id"] in keep]
    key = hashlib.sha256(json.dumps([hl, sorted((str(r["fixture_id"]), r["day"]) for r in want)]).encode()).hexdigest()
    cache = Path(cache_path) if cache_path else None
    cached = pickle.loads(cache.read_bytes()) if cache and cache.exists() else None
    if isinstance(cached, dict) and cached.get("key") == key:
        return cached["grids"]
    with ProcessPoolExecutor(workers, initializer=_init, initargs=(hl,)) as pool:
        grids = dict(pool.map(_short_one, want, chunksize=20))
    if cache:
        cache.write_bytes(pickle.dumps({"key": key, "grids": grids}))
    return grids


# ------------------------------------------------------------------ linear_pool

def _norm(m):
    m = np.asarray(m, dtype=float)
    return m / m.sum()


def lin_stack(rows, comps):
    cell = np.array([L.cell(r["actual"]) for r in rows])
    pm = np.array([_norm(r["market"]).ravel()[c] for r, c in zip(rows, cell)])
    pc = {}
    for name in comps:
        mask = np.array([r["comps"].get(name) is not None for r in rows])
        val = np.array([_norm(r["comps"][name]).ravel()[c] if r["comps"].get(name) is not None else 0.0
                        for r, c in zip(rows, cell)])
        pc[name] = (mask, val)
    return {"n": len(rows), "pm": pm, "pc": pc}


def lin_loglik(st, w):
    tot = np.zeros(st["n"])
    mix = np.zeros(st["n"])
    for name, (mask, val) in st["pc"].items():
        x = w.get("w_" + name, 0.0)
        if x:
            tot += x * mask
            mix += x * mask * val
    tot = np.minimum(tot, 0.95)
    return np.log(np.maximum((1.0 - tot) * st["pm"] + mix, 1e-15))


def lin_fit(rows, names):
    """Linear-pool weights by maximum likelihood with V51's prior, bounds and gate."""
    from v49_dc_challenger import _nelder_mead
    comps = [n[2:] for n in names]
    st = lin_stack(rows, comps)
    active = [n for n in names if n in set(M.active_params(rows))]

    def objective(x):
        p = dict(zip(active, x))
        bad = sum(max(0.0, -v) + max(0.0, v - M.MAX_WEIGHT) for v in p.values())
        if sum(p.values()) > 0.95:
            bad += 1.0
        if bad:
            return 10.0 + bad
        return -float(lin_loglik(st, p).mean()) + M._penalty(p, st["n"])

    x = _nelder_mead(objective, [0.05] * len(active), step=0.1, iters=600) if active else []
    params = {n: 0.0 for n in names}
    params.update({k: round(float(min(max(v, 0.0), M.MAX_WEIGHT)), 6) for k, v in zip(active, x)})
    return params


def lin_grid(r, w):
    tot, mix = 0.0, np.zeros((M.G, M.G))
    for k, x in w.items():
        g = r["comps"].get(k[2:])
        if x and g is not None:
            tot += x
            mix += x * _norm(g)
    tot = min(tot, 0.95)
    return (1.0 - tot) * _norm(r["market"]) + mix


def lin_diff(rows, w, base):
    return lin_loglik(lin_stack(rows, [k[2:] for k in w]), w) - M.loglik(M._stack(rows), base)


def lin_report(rows, w, base):
    diff = lin_diff(rows, w, base)
    out = SH.block_range(rows, diff)
    out["game_low_95"], out["game_high_95"] = BB.game_range(diff)
    return out


def lin_walk_forward(rows, base_names, test_days):
    diffs = []
    for day in test_days:
        train = [r for r in rows if r["day"] < day]
        today = [r for r in rows if r["day"] == day]
        if not today or len(train) < M.MIN_ROWS:
            continue
        b = M.fit(train, active=base_names)["params"]
        diffs.append(float(lin_diff(today, lin_fit(train, base_names), b).mean()))
    if not diffs:
        return {"days": 0}
    rng = np.random.default_rng(7)
    boots = sorted(float(np.mean(rng.choice(diffs, len(diffs)))) for _ in range(2000))
    return {"days": len(diffs), "mean_daily_gain": round(float(np.mean(diffs)), 5),
            "low_95": round(boots[50], 5), "high_95": round(boots[1949], 5),
            "days_better": int(sum(d > 0 for d in diffs))}


def lin_placebo(rows, split, base_names, base, real, reps=PLACEBO_REPS, seed=26):
    """Each source's correction over the market shuffled between games of the same day."""
    rng = np.random.default_rng(seed)
    comps = [n[2:] for n in base_names]
    by_day = defaultdict(list)
    for i, r in enumerate(rows):
        by_day[r["day"]].append(i)
    test_idx = [i for i, r in enumerate(rows) if r["day"] >= split]
    means, above = [], 0
    for _ in range(reps):
        fake = list(rows)
        for name in comps:
            for idx in by_day.values():
                idx = [i for i in idx if rows[i]["comps"].get(name) is not None]
                for i, j in zip(idx, rng.permutation(idx)):
                    lift = rows[j]["comps"][name] / np.maximum(rows[j]["market"], 1e-15)
                    fake[i] = dict(fake[i], comps=dict(fake[i]["comps"], **{name: SH._norm(rows[i]["market"] * lift)}))
        ftr = [r for r in fake if r["day"] < split]
        g = SH.block_range([rows[i] for i in test_idx], lin_diff([fake[i] for i in test_idx], lin_fit(ftr, base_names), base))
        means.append(g["mean"])
        above += g["low_95"] > 0
    return {"reps": reps, "real_mean": real["mean"], "shuffles_as_good": int(sum(m >= real["mean"] for m in means)),
            "p": round((1 + sum(m >= real["mean"] for m in means)) / (reps + 1), 4),
            "shuffles_with_range_above_zero": int(above), "shuffle_mean": round(float(np.mean(means)), 5)}


# ------------------------------------------------------------------ second_window

def _ts(r):
    return V.utc(r["kickoff_utc"]).timestamp()


def two_windows(rows, grid_of, universe):
    by_day = defaultdict(list)
    for r in rows:
        if (universe == "all" or r["big"]) and r["n_books"] >= C.MIN_BOOKS and C.eligible(r["probs"]) \
                and r.get("core", True):
            by_day[r["day"]].append(r)
    rules = ("first_window", "second_window", "better_of_two")
    out = {k: {"days": 0, "five": 0, "ten": 0, "expected_five": 0.0, "expected_ten": 0.0, "per_day": []} for k in rules}
    span = WINDOW_MIN * 60
    for day, items in sorted(by_day.items()):
        items = sorted(items, key=lambda r: (_ts(r), str(r["fixture_id"])))
        g = {r["fixture_id"]: grid_of(r) for r in items}
        near = []
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = items[i], items[j]
                if len(set(a["teams"]) | set(b["teams"])) < 4 or abs(_ts(b) - _ts(a)) > span:
                    continue
                near.append((min(_ts(a), _ts(b)), max(_ts(a), _ts(b)), a, b))
        if not near:
            continue
        t0 = min(p[0] for p in near)
        w1 = [p for p in near if p[1] <= t0 + span]
        later = [p[0] for p in near if p[0] > t0 + span]
        w2 = [p for p in near if later and p[0] >= min(later) and p[1] <= min(later) + span]

        def best(window):
            top = None
            for _, _, a, b in window:
                lines = M.five_lines(g[a["fixture_id"]], g[b["fixture_id"]], k=10)
                cov = sum(x["joint_probability"] for x in lines[:5])
                if top is None or cov > top[0]:
                    top = (cov, a, b, lines)
            return top

        chosen = {"first_window": best(w1)}
        if w2:
            chosen["second_window"] = best(w2)
            chosen["better_of_two"] = max(chosen["first_window"], chosen["second_window"], key=lambda p: p[0])
        for rule, pick in chosen.items():
            cov, a, b, lines = pick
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
    # the same days for a fair comparison: days that had both windows
    both = {d["day"] for d in out["second_window"]["per_day"]}
    f = [d for d in out["first_window"]["per_day"] if d["day"] in both]
    out["first_window_on_days_with_two"] = {"days": len(f), "five": sum(d["five"] for d in f),
                                            "ten": sum(d["ten"] for d in f),
                                            "expected_five": round(sum(d["five_cov"] for d in f), 3)}
    return out


# ------------------------------------------------------------------ report

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache")
    ap.add_argument("--short-cache")
    ap.add_argument("--out")
    args = ap.parse_args()
    args.cache, args.out, args.short_cache = (str(Path(p).resolve()) if p else None
                                              for p in (args.cache, args.out, args.short_cache))
    os.chdir(ROOT)                            # V.ROOT is the relative "data" folder
    extend_model()
    live, half_life, raw, rows, rows_shape = BB.load_rows(args.cache)
    hl_short = SHORT_HALF_LIFE if half_life != SHORT_HALF_LIFE else SHORT_ALT
    sg = short_grids(raw, {r["fixture_id"] for r in rows}, hl_short, args.short_cache)
    for r in rows:
        r["comps"][SHORT] = sg.get(r["fixture_id"]) if r["comps"].get("history") is not None else None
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
    rep = {"generated_for": "auto research 2026-12-26", "written_at_utc": datetime.now(timezone.utc).isoformat(),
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

    # linear_pool: only V51's grid sources can be pooled linearly; anything else live is reported
    w_names = [n for n in base_names if n.startswith("w_")]
    other = [n for n in base_names if not n.startswith("w_")]
    lw = lin_fit(train, w_names)
    grids["linear_pool"] = lambda r, lw=lw: lin_grid(r, lw)
    lin = {"status": "tested", "sources": [n[2:] for n in w_names], "live_terms_not_pooled": other,
           "fit": {k: v for k, v in lw.items() if v}, "geometric_fit_same_days": {k: base[k] for k in w_names},
           "gain_vs_v51_unseen_all": lin_report(test, lw, base),
           "gain_vs_v51_unseen_big": lin_report([r for r in test if r["big"]], lw, base),
           "gain_vs_v51_build": lin_report(train, lw, base),
           "walk_forward_vs_v51": lin_walk_forward(rows, base_names, test_days),
           "gain_vs_market_unseen": SH.block_range(test, lin_loglik(lin_stack(test, [k[2:] for k in lw]), lw)
                                                    - SH.log_probs(test, grids["market"])),
           "shape_unseen": {"linear_pool": DY.shape_count(test, grids["linear_pool"]),
                            "v51": DY.shape_count(test, grids["v51"])}}
    if other:
        lin["note"] = "V51's non-grid live terms are left out of the linear pool, so it is compared without them"
    if lin["gain_vs_v51_unseen_all"]["low_95"] > 0:
        lin["placebo"] = lin_placebo(rows, split, w_names, base, lin["gain_vs_v51_unseen_all"])
    rep["methods"]["linear_pool"] = lin

    # two_memories
    names = list(M.GROUPS[SHORT])
    trainable = set(M.active_params(train))
    entry = {"half_life_short": hl_short, "half_life_live": half_life,
             "build_games_with_it": sum(M._has(r, SHORT) for r in train),
             "unseen_games_with_it": sum(M._has(r, SHORT) for r in test)}
    rep["methods"]["two_memories"] = entry
    if not all(n in trainable for n in names):
        entry["status"] = "too_few_build_games"
    else:
        p = M.fit(train, active=base_names + names)["params"]
        grids["two_memories"] = lambda r, p=p: R._grid(r, p)
        layer = SH.v52_weight(train, p)
        entry.update({"status": "tested", "fit": {k: v for k, v in p.items() if v},
                      "own_params": {k: p[k] for k in names},
                      "gain_vs_v51_unseen_all": B.gain_vs(test, p, base),
                      "gain_vs_v51_unseen_big": B.gain_vs([r for r in test if r["big"]], p, base),
                      "gain_vs_v51_build": B.gain_vs(train, p, base),
                      "walk_forward_vs_v51": B.walk_forward(rows, base_names, names, test_days),
                      "v52_layer": layer,
                      "gain_vs_v52_unseen_all": SH.block_range(
                          test, SH.log_probs(test, lambda r, p=p, layer=layer: SH.v52_grid(r, p, layer)) - lp52)})
        if entry["gain_vs_v51_unseen_all"]["low_95"] > 0:
            entry["placebo"] = DY.placebo(rows, split, base_names, SHORT, PLACEBO_REPS)

    # doubles, one a day, on UNSEEN days
    rep["doubles_unseen_big"] = B.daily_doubles(test, grids, "big")
    rep["doubles_unseen_all"] = B.daily_doubles(test, grids, "all")

    # second_window
    rep["methods"]["second_window"] = {
        "status": "tested", "window_minutes": WINDOW_MIN,
        "doubles_unseen_all": two_windows(test, grids["v51"], "all"),
        "doubles_unseen_big": two_windows(test, grids["v51"], "big"),
        "doubles_build_all": two_windows(train, grids["v51"], "all")}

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
