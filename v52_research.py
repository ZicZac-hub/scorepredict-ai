"""V52 research job: fit and validate the V52 layer on settled games, earlier days only.

Run by ``.github/workflows/v52-research.yml`` (and by hand: ``python v52_research.py``).
It never changes a locked prediction. It writes:

* ``data/v47_pro_five/v52/weights.json`` - the layer the live V52 uses from now on,
  fitted on every settled game, terms chosen on a chronological inner split;
* ``data/v47_pro_five/v52/weights_history/<fitted_at>.json`` - write-once copies, so
  each lock uses the layer that was in force at its cutoff;
* ``data/v47_pro_five/v52/research.json`` and ``REPORT.md`` - the walk-forward test
  (refitted every day on earlier days only), per-game scores, daily double rates on
  every same-day pair, the selection arms A-G, and low/high-goal calibration.

Settled games: ``v51_research.settled`` (priced senior league games with verified
regulation scores), priced 60 minutes before kickoff like the live lock. The base grid is
V51's full-evidence grid, the grid the live layer is applied to, rebuilt for each settled
game with evidence weights fitted on earlier, already public results (``v53_replay``).
"""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path

import numpy as np

import v52_model as L
import v51_model as M
import v54_goals

FINAL_DAYS = 7
MIN_TRAIN = 500                  # walk-forward starts once this many games are settled before the day
ARM_PAIRS_PER_DAY = 300          # sampled same-day pairs per day for the (slower) selection arms
SEED = 52
BOOT = 4000


def _base_dir(root):
    import v47_pro_five as V
    return Path(root) / V.OUT_NAME / "v52"


# --------------------------------------------------------------- data

def build_dataset(root, *, rows=None, last_day=None, base="live"):
    """Settled games as arrays for the layer. Each game: its base grid, DC/NB/BIV grids, the
    real score's cell, its Sydney day, league, big-game flag and books.

    ``base``: "live" is the grid the live lock applies the layer to, V51's full-evidence grid
    rebuilt with weights from earlier days (``v53_replay.live_base``; the market base where a
    game has no evidence). "market" is the base used until 18 Dec 2026."""
    import v49_dc_challenger as C
    import v51_research as R
    import v53_replay as P
    rows = rows if rows is not None else R.settled(root, last_day=last_day)
    rows = sorted(rows, key=lambda r: (r["day"], r["kickoff_utc"], str(r["fixture_id"])))
    full = P.live_base(root, rows) if base == "live" else {}
    goals = v54_goals.settled(root, rows)
    seen, X, lb, y, meta, bases, comps_all = set(), [], [], [], [], [], []
    for r in rows:
        if r["fixture_id"] in seen:
            continue
        seen.add(r["fixture_id"])
        try:
            held = full.get(str(r["fixture_id"]))
            base = held["grid"] if held else M.to_matrix(C.smooth(r["probs"]))
            lines = goals.get(str(r["fixture_id"]))
            comps = L.components(base, r["probs"], goals=lines["grid"] if lines else None)
        except Exception:  # noqa: BLE001  an unusable grid is left out and counted
            continue
        x, l = L.design(base, comps)
        X.append(x.astype(np.float64))
        lb.append(l)
        y.append(L.cell(r["actual"]))
        bases.append(base)
        comps_all.append(comps)
        meta.append({"fixture_id": str(r["fixture_id"]), "day": r["day"], "league_id": r.get("league_id"),
                     "big": bool(r.get("big")), "n_books": int(r.get("n_books") or 0),
                     "actual": list(r["actual"]), "kickoff_utc": r["kickoff_utc"],
                     "base": "full_evidence" if held else "market", "core": bool(held and held["core"]),
                     "goal_lines": bool(lines)})
    return {"X": np.array(X), "lb": np.array(lb), "y": np.array(y, dtype=int), "meta": meta,
            "days": [m["day"] for m in meta], "bases": bases, "comps": comps_all,
            "known": np.array([P.known_at(m["kickoff_utc"]).timestamp() for m in meta])}


def train_mask(ds, day):
    """Games a decision on ``day`` may learn from: an earlier day whose result was already
    public at the day's first possible lock."""
    import v53_replay as P
    earlier = np.array(ds["days"]) < day
    return earlier & (ds["known"] < P.day_start(day).timestamp()) if "known" in ds else earlier


def subset(ds, mask):
    idx = np.flatnonzero(mask)
    return {"X": ds["X"][idx], "lb": ds["lb"][idx], "y": ds["y"][idx], "days": [ds["days"][i] for i in idx]}


# --------------------------------------------------------------- scoring

def _rank(q, c):
    flat = q.ravel()
    return int((flat > flat[c]).sum()) + 1


def _wdl(q):
    h, d, a = M.outcome(q)
    return max((("home", h), ("draw", d), ("away", a)), key=lambda x: x[1])[0]


def _real(actual):
    h, a = actual
    return "home" if h > a else "away" if h < a else "draw"


def game_scores(q, actual):
    c = L.cell(actual)
    return {"log_loss": -math.log(max(float(q.ravel()[c]), 1e-15)), "brier": M.brier(q, tuple(actual)),
            "rps": M.rps(q, tuple(actual)), "rank": _rank(q, c), "wdl": _wdl(q) == _real(actual),
            "top5_mass": float(np.sort(q.ravel())[-5:].sum()), "p_actual": float(q.ravel()[c])}


def bootstrap(values, reps=BOOT, seed=SEED):
    arr = np.asarray(values, dtype=float)
    if not len(arr):
        return {"days": 0}
    rng = np.random.default_rng(seed)
    means = np.sort(arr[rng.integers(0, len(arr), (reps, len(arr)))].mean(axis=1))
    return {"days": int(len(arr)), "mean": round(float(arr.mean()), 6),
            "low_95": round(float(means[int(0.025 * reps)]), 6),
            "high_95": round(float(means[int(0.975 * reps) - 1]), 6),
            "better_days": int((arr > 0).sum()), "worse_days": int((arr < 0).sum())}


def _top5_lines(qa, qb):
    return L.lines_top(qa, qb)


def day_pairs(games):
    """All same-day pairs of eligible games: hits and expected hits of the top-5 lines.
    ``games``: [(grid, actual)]."""
    hits, exp, n = 0, 0.0, 0
    tops = [(L.top_cells(q, 5), tuple(a)) for q, a in games]
    for (ta, aa), (tb, ab) in L.all_pairs(tops):
        joint = sorted(((pa * pb, sa, sb) for sa, pa in ta for sb, pb in tb), key=lambda r: (-r[0], r[1], r[2]))[:5]
        exp += sum(r[0] for r in joint)
        hits += any((sa, sb) == (aa, ab) for _, sa, sb in joint)
        n += 1
    return {"pairs": n, "hits": hits, "expected": exp}


# --------------------------------------------------------------- walk-forward

def walk_forward(ds, *, min_train=MIN_TRAIN, final_days=FINAL_DAYS, arms=True, arm_pairs=ARM_PAIRS_PER_DAY,
                 selector=None):
    selector = selector or L.production
    days = sorted(set(ds["days"]))
    day_arr = np.array(ds["days"])
    test_days, seen = [], 0
    for d in days:
        if seen >= min_train:
            test_days.append(d)
        seen += int((day_arr == d).sum())
    final = set(test_days[-final_days:])
    per_game, per_day, fits, arm_rows, cal = [], {}, {}, defaultdict(lambda: defaultdict(list)), []
    rng = np.random.default_rng(SEED)
    for d in test_days:
        train = subset(ds, train_mask(ds, d))
        sel = selector(train)
        fits[d] = {"groups": sel["groups"], "params": sel["params"], "games": sel["games"],
                   "inner_gain_per_game": (sel.get("inner") or {}).get("gain_per_game")}
        idx = np.flatnonzero(day_arr == d)
        pool_base, pool_v52, pool_big_base, pool_big_v52, arm_games = [], [], [], [], []
        for i in idx:
            base = ds["bases"][i]
            q52 = L.apply(base, ds["comps"][i], sel["params"])
            meta = ds["meta"][i]
            sb, s52 = game_scores(base, meta["actual"]), game_scores(q52, meta["actual"])
            per_game.append({"day": d, "fixture_id": meta["fixture_id"], "big": meta["big"],
                             "base": sb, "v52": s52})
            mk_b, mk_v = L.markets(base), L.markets(q52)
            cal.append({"day": d, "actual": meta["actual"], "base": mk_b, "v52": mk_v})
            if meta["n_books"] >= 4:
                pool_base.append((base, meta["actual"]))
                pool_v52.append((q52, meta["actual"]))
                arm_games.append((i, q52))
                if meta["big"]:
                    pool_big_base.append((base, meta["actual"]))
                    pool_big_v52.append((q52, meta["actual"]))
        per_day[d] = {"base": day_pairs(pool_base), "v52": day_pairs(pool_v52),
                      "big_base": day_pairs(pool_big_base), "big_v52": day_pairs(pool_big_v52)}
        if arms and len(arm_games) >= 2:
            pairs = list(L.all_pairs(range(len(arm_games))))
            if len(pairs) > arm_pairs:
                pick = rng.choice(len(pairs), arm_pairs, replace=False)
                pairs = [pairs[j] for j in sorted(pick)]
            for ia, ib in pairs:
                (i, qa), (j, qb) = arm_games[ia], arm_games[ib]
                ens_a = [ds["bases"][i], qa, ds["comps"][i]["dc"], ds["comps"][i]["nb"], ds["comps"][i]["biv"]]
                ens_b = [ds["bases"][j], qb, ds["comps"][j]["dc"], ds["comps"][j]["nb"], ds["comps"][j]["biv"]]
                res = L.selection_arms(qa, qb, q51a=ds["bases"][i], q51b=ds["bases"][j], ens_a=ens_a, ens_b=ens_b)
                actual = (tuple(ds["meta"][i]["actual"]), tuple(ds["meta"][j]["actual"]))
                for arm, lines in res.items():
                    arm_rows[arm][d].append((actual in [tuple(l) for l in lines], L.coverage(lines, qa, qb),
                                             L.concentration(lines)["depends_on_one_outcome"]))
    return {"test_days": test_days, "final_days": sorted(final), "per_game": per_game, "per_day": per_day,
            "fits": fits, "arms": {a: dict(v) for a, v in arm_rows.items()}, "calibration": cal}


def summarise(wf):
    out = {"test_days": [wf["test_days"][0], wf["test_days"][-1]] if wf["test_days"] else None,
           "final_days": wf["final_days"]}
    segs = {"all": set(wf["test_days"]), "final": set(wf["final_days"]),
            "development": set(wf["test_days"]) - set(wf["final_days"])}
    for seg, days in segs.items():
        rows = [g for g in wf["per_game"] if g["day"] in days]
        if not rows:
            continue
        s = {}
        for who in ("base", "v52"):
            s[who] = {"games": len(rows),
                      "log_loss": round(float(np.mean([g[who]["log_loss"] for g in rows])), 5),
                      "brier": round(float(np.mean([g[who]["brier"] for g in rows])), 5),
                      "rps": round(float(np.mean([g[who]["rps"] for g in rows])), 5),
                      "top1_hits": int(sum(g[who]["rank"] == 1 for g in rows)),
                      "top5_hits": int(sum(g[who]["rank"] <= 5 for g in rows)),
                      "top7_hits": int(sum(g[who]["rank"] <= 7 for g in rows)),
                      "wdl_correct": int(sum(g[who]["wdl"] for g in rows)),
                      "expected_top5": round(float(sum(g[who]["top5_mass"] for g in rows)), 2)}
        daily = defaultdict(list)
        for g in rows:
            daily[g["day"]].append(g["base"]["log_loss"] - g["v52"]["log_loss"])
        s["log_loss_gain_per_game_by_day"] = bootstrap([np.mean(v) for _, v in sorted(daily.items())])
        big = [g for g in rows if g["big"]]
        bd = defaultdict(list)
        for g in big:
            bd[g["day"]].append(g["base"]["log_loss"] - g["v52"]["log_loss"])
        s["big_games"] = {"games": len(big), "log_loss_gain_by_day": bootstrap([np.mean(v) for v in bd.values()]),
                          "top5_hits_base": int(sum(g["base"]["rank"] <= 5 for g in big)),
                          "top5_hits_v52": int(sum(g["v52"]["rank"] <= 5 for g in big))}
        for who, key in (("all_pairs", ""), ("big_pairs", "big_")):
            b = [wf["per_day"][d][key + "base"] for d in sorted(days)]
            v = [wf["per_day"][d][key + "v52"] for d in sorted(days)]
            diffs = [(y["hits"] / y["pairs"] - x["hits"] / x["pairs"]) * 100 for x, y in zip(b, v) if x["pairs"]]
            s[who] = {"pairs": sum(x["pairs"] for x in b),
                      "base_hits": sum(x["hits"] for x in b), "v52_hits": sum(x["hits"] for x in v),
                      "base_expected": round(sum(x["expected"] for x in b), 1),
                      "v52_expected": round(sum(x["expected"] for x in v), 1),
                      "v52_minus_base_rate_points_by_day": bootstrap(diffs)}
        arms = {}
        for arm, by_day in wf["arms"].items():
            rows_ = [x for d in sorted(days) for x in by_day.get(d, [])]
            if not rows_:
                continue
            prod = wf["arms"][L.PRODUCTION_ARM]
            diffs = []
            for d in sorted(days):
                a, p = by_day.get(d, []), prod.get(d, [])
                if a and p:
                    diffs.append((np.mean([x[0] for x in a]) - np.mean([x[0] for x in p])) * 100)
            arms[arm] = {"pairs": len(rows_), "hits": int(sum(x[0] for x in rows_)),
                         "hit_rate": round(float(np.mean([x[0] for x in rows_])), 5),
                         "mean_v52_coverage": round(float(np.mean([x[1] for x in rows_])), 5),
                         "share_depending_on_one_outcome": round(float(np.mean([x[2] for x in rows_])), 4),
                         "minus_production_points_by_day": bootstrap(diffs)}
        s["selection_arms"] = arms
        out[seg] = s
    groups = defaultdict(int)
    for f in wf["fits"].values():
        for g in f["groups"]:
            groups[g] += 1
    out["walk_forward_group_use"] = {g: f"{n} of {len(wf['fits'])} days" for g, n in sorted(groups.items())}
    out["walk_forward_fits"] = wf["fits"]
    return out


BANDS = (0.0, 0.05, 0.08, 0.11, 0.15, 1.0)


def calibration_tables(cal):
    """Predicted against observed for the low-goal and high-goal engines."""
    def obs(name, actual):
        h, a = actual
        return {"0-0": h == 0 and a == 0, "1-1": h == 1 and a == 1, "draw": h == a, "under_1_5": h + a < 2,
                "under_2_5": h + a < 3, "four_plus": h + a >= 4, "both_score": h > 0 and a > 0}[name]

    def pred(name, mk):
        return {"0-0": mk["low_goal"]["0-0"], "1-1": mk["low_goal"]["1-1"], "draw": mk["draw"],
                "under_1_5": mk["low_goal"]["under_1_5"], "under_2_5": mk["low_goal"]["under_2_5"],
                "four_plus": mk["high_goal"]["four_plus_goals"], "both_score": mk["both_teams_score"]}[name]
    out = {}
    for name in ("0-0", "1-1", "draw", "under_1_5", "under_2_5", "four_plus", "both_score"):
        row = {}
        for who in ("base", "v52"):
            p = np.array([pred(name, c[who]) for c in cal])
            o = np.array([obs(name, c["actual"]) for c in cal], dtype=float)
            e, n = float(p.sum()), len(p)
            sd = math.sqrt(float((p * (1 - p)).sum())) or 1.0
            row[who] = {"games": n, "expected": round(e, 1), "observed": int(o.sum()),
                        "observed_over_expected": round(float(o.sum()) / e, 3) if e else None,
                        "z": round((float(o.sum()) - e) / sd, 2)}
        out[name] = row
    # 0-0 by predicted band (the low-goal engine)
    bands = []
    p = np.array([c["v52"]["low_goal"]["0-0"] for c in cal])
    pb = np.array([c["base"]["low_goal"]["0-0"] for c in cal])
    o = np.array([obs("0-0", c["actual"]) for c in cal], dtype=float)
    for lo, hi in zip(BANDS[:-1], BANDS[1:]):
        m = (p >= lo) & (p < hi)
        if m.any():
            bands.append({"v52_predicted_0_0": f"{lo:.2f}-{hi:.2f}", "games": int(m.sum()),
                          "v52_mean": round(float(p[m].mean()), 4), "base_mean": round(float(pb[m].mean()), 4),
                          "observed": round(float(o[m].mean()), 4)})
    out["zero_zero_by_band"] = bands
    return out


# --------------------------------------------------------------- layer variants (multiple-testing aware)

def _fixed(groups, ridge=L.RIDGE):
    def fn(data):
        names = [f for g in groups for f in L.GROUPS[g]]
        if len(data["y"]) < L.MIN_TRAIN_GAMES:
            return {"games": len(data["y"]), "groups": [], "params": {}}
        return {"games": len(data["y"]), "groups": list(groups),
                "params": L.fit(data["X"], data["lb"], data["y"], names, ridge=ridge)}
    return fn


# Every layer variant tried on these settled days is listed here and reported, so the
# production choice is read with a correction for having looked at several.
VARIANTS = {
    "production": lambda d: L.production(d),
    "production_dc_pool": lambda d: L.select_and_fit(d),
    "all_terms_forward_selection": lambda d: L.select_and_fit(d, groups=tuple(L.GROUPS), min_gain=1e-5),
    "conservative_forward_selection": lambda d: L.select_and_fit(d, groups=tuple(L.GROUPS), min_gain=5e-4,
                                                                 ridge=50.0, max_groups=2),
    "low_goal_and_draw_fixed": _fixed(("low_goal", "draw")),
}


def sign_test(better, worse):
    """One-sided sign test: chance of at least ``better`` better days of better + worse."""
    n = better + worse
    if not n:
        return 1.0
    return sum(math.comb(n, k) for k in range(better, n + 1)) / 2 ** n


def holm(pvalues, alpha=0.05):
    order = sorted(pvalues, key=pvalues.get)
    out, m, stop = {}, len(order), False
    for i, name in enumerate(order):
        threshold = alpha / (m - i)
        ok = (not stop) and pvalues[name] < threshold
        stop = stop or not ok
        out[name] = {"p_one_sided_sign_test": round(pvalues[name], 5), "holm_threshold": round(threshold, 5),
                     "significant_after_holm": ok}
    return out


def variant_comparison(ds):
    out, pvals = {}, {}
    for name, fn in VARIANTS.items():
        wf = walk_forward(ds, arms=False, selector=fn)
        s = summarise(wf)
        a = s.get("all") or {}
        g = a.get("log_loss_gain_per_game_by_day") or {}
        out[name] = {seg: {"log_loss_gain_per_game_by_day": (s.get(seg) or {}).get("log_loss_gain_per_game_by_day"),
                           "five_double_rate_points_by_day": ((s.get(seg) or {}).get("all_pairs") or {})
                           .get("v52_minus_base_rate_points_by_day"),
                           "big_pair_hits": {k: ((s.get(seg) or {}).get("big_pairs") or {}).get(k)
                                             for k in ("pairs", "base_hits", "v52_hits")}}
                     for seg in ("development", "final", "all")}
        out[name]["terms_used"] = s["walk_forward_group_use"]
        pvals[name] = sign_test(g.get("better_days", 0), g.get("worse_days", 0))
    tests = holm(pvals)
    for name in out:
        out[name]["multiple_testing"] = tests[name]
    return out


# --------------------------------------------------------------- live weights

def fit_live(ds, now):
    sel = L.production(ds)
    days = sorted(set(ds["days"]))
    body = {"version": "v52-layer-v1", "fitted_at_utc": now.isoformat(), "fitted_through_day": days[-1] if days else None,
            "games": sel["games"], "days": sel["days"], "groups": sel["groups"], "params": sel["params"],
            "params_without_goal_lines": sel["params_without_goal_lines"], "goal_lines": sel["goal_lines"],
            "goal_lines_version": v54_goals.VERSION,
            "inner": sel.get("inner"), "reason": sel.get("reason"), "rule": sel["rule"],
            "base_in_research": ("V51 full-evidence grid rebuilt with weights from earlier days, priced 60 minutes "
                                 "before kickoff (market base where a game has no evidence)"),
            "base_counts": {k: sum(m.get("base") == k for m in ds.get("meta") or ())
                            for k in ("full_evidence", "market")},
            "base_live": "V51 full-evidence grid",
            "ridge": L.RIDGE, "nb_size": L.NB_SIZE, "min_gain_per_game": L.MIN_GAIN}
    raw = json.dumps(body, sort_keys=True, separators=(",", ":"), allow_nan=False)
    body["file_sha256"] = hashlib.sha256(raw.encode()).hexdigest()
    return body


def write_weights(root, body):
    base = _base_dir(root)
    (base / "weights_history").mkdir(parents=True, exist_ok=True)
    stamp = body["fitted_at_utc"].replace(":", "").replace("+0000", "Z")
    hist = base / "weights_history" / f"{stamp}.json"
    if not hist.exists():
        hist.write_text(json.dumps(body, indent=1, sort_keys=True) + "\n")
    (base / "weights.json").write_text(json.dumps(body, indent=1, sort_keys=True) + "\n")


def load_weights(root, as_of=None):
    """The V52 layer in force at ``as_of`` (latest history entry fitted by then)."""
    import v47_pro_five as V
    base = _base_dir(root)
    cands = []
    for p in sorted((base / "weights_history").glob("*.json")):
        try:
            rec = json.loads(p.read_text())
            cands.append((V.utc(rec["fitted_at_utc"]), rec))
        except (OSError, ValueError, KeyError, *V.BAD):
            continue
    if as_of is not None:
        cands = [c for c in cands if c[0] <= V.utc(as_of)]
    if not cands:
        return {"version": "v52-layer-v1", "params": {}, "groups": [], "measured": False,
                "file_sha256": None, "fitted_at_utc": None,
                "reason": "no V52 layer fitted by this cutoff: V52 equals V51's grid"}
    rec = dict(max(cands, key=lambda c: c[0])[1])
    rec["measured"] = True
    return rec


# --------------------------------------------------------------- report

def _ci(x, scale=1.0, d=4):
    if not x or not x.get("days"):
        return "n/a"
    f = f"{{:+.{d}f}}"
    return (f"{f.format(x['mean'] * scale)} ({f.format(x['low_95'] * scale)} to {f.format(x['high_95'] * scale)}), "
            f"{x['days']} days")


def report_md(rep):
    s = rep["summary"]
    w = rep["live_weights"]
    lines = ["# V52 research: calibration layer, low/high-goal engines and five-line selection", "",
             f"Generated {rep['generated_at_utc']}. Settled games: {rep['games']} "
             f"({rep['days'][0]} to {rep['days'][-1]}). Walk-forward test days: "
             f"{s['test_days'][0] if s.get('test_days') else 'n/a'} to {s['test_days'][1] if s.get('test_days') else 'n/a'}; "
             f"final segment = last {FINAL_DAYS} days. Every number below is out of sample: the layer was "
             "refitted each day on earlier days only, its terms chosen on an inner split of those days.", "",
             "**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and "
             "prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. "
             "(Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)", "",
             "## 1. Layer in force for new predictions", "",
             f"* Fitted {w['fitted_at_utc']} on {w['games']} games through {w['fitted_through_day']}.",
             f"* Terms switched on: {', '.join(w['groups']) or 'none (V52 grid = V51 grid)'}.",
             f"* Parameters: {json.dumps(w['params'])}.",
             f"* Inner split gain: {(w.get('inner') or {}).get('gain_per_game')} nats per game.", "",
             "## 2. V52 against its base, walk-forward", "",
             "| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |",
             "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for seg in ("development", "final", "all"):
        x = s.get(seg)
        if not x:
            continue
        b, v = x["base"], x["v52"]
        lines.append(f"| {seg} | {b['games']} | {b['log_loss']} / {v['log_loss']} | {b['brier']} / {v['brier']} | "
                     f"{b['rps']} / {v['rps']} | {b['top1_hits']} / {v['top1_hits']} | {b['top5_hits']} / "
                     f"{v['top5_hits']} | {b['wdl_correct']} / {v['wdl_correct']} |")
    lines += ["", "Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:", ""]
    for seg in ("development", "final", "all"):
        x = s.get(seg)
        if x:
            lines.append(f"* {seg}: {_ci(x['log_loss_gain_per_game_by_day'], 1, 5)}; big games only "
                         f"({x['big_games']['games']}): {_ci(x['big_games']['log_loss_gain_by_day'], 1, 5)}")
    lines += ["", "## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)", "",
              "| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |",
              "| --- | --- | --- | --- | --- |"]
    for seg in ("development", "final", "all"):
        x = s.get(seg)
        if x:
            for k, lab in (("all_pairs", "all leagues"), ("big_pairs", "big games")):
                y = x[k]
                lines.append(f"| {seg}, {lab} | {y['pairs']} | {y['base_hits']} / {y['v52_hits']} | "
                             f"{y['base_expected']} / {y['v52_expected']} | {_ci(y['v52_minus_base_rate_points_by_day'], 1, 3)} |")
    lines += ["", "## 4. Five-line selection arms (same sampled pairs, V52 grids)", "",
              "Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its "
              "daily gain has a 95% range above zero on unseen days.", "",
              "| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for seg in ("development", "final", "all"):
        x = s.get(seg)
        if not x:
            continue
        for arm in L.ARMS:
            a = x["selection_arms"].get(arm)
            if a:
                lines.append(f"| {arm} | {seg} | {a['pairs']} | {a['hits']} | {a['hit_rate']} | {a['mean_v52_coverage']} | "
                             f"{a['share_depending_on_one_outcome']} | {_ci(a['minus_production_points_by_day'], 1, 3)} |")
    lines += ["", "## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)", "",
              "| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |", "| --- | --- | --- | --- |"]
    for name, row in rep["calibration"].items():
        if name == "zero_zero_by_band":
            continue
        b, v = row["base"], row["v52"]
        lines.append(f"| {name} | {b['games']} | {b['expected']} / {b['observed']} ({b['z']}) | "
                     f"{v['expected']} / {v['observed']} ({v['z']}) |")
    lines += ["", "0-0 by V52's predicted chance:", "", "| Band | Games | V52 mean | Base mean | Observed |",
              "| --- | --- | --- | --- | --- |"]
    for b in rep["calibration"]["zero_zero_by_band"]:
        lines.append(f"| {b['v52_predicted_0_0']} | {b['games']} | {b['v52_mean']} | {b['base_mean']} | {b['observed']} |")
    lines += ["", "## 6. Terms chosen across the walk-forward days", ""]
    for g, n in s["walk_forward_group_use"].items():
        lines.append(f"* {g}: {n}")
    lines += ["", "## 7. Every layer variant tried (Holm correction over all of them)", "",
              "| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | "
              "Big-pair hits base / variant | Sign-test p | Significant after Holm |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    for name, v in (rep.get("layer_variants") or {}).items():
        a, f = v["all"], v["final"]
        mt = v["multiple_testing"]
        bp = a["big_pair_hits"]
        lines.append(f"| {name} | {_ci(a['log_loss_gain_per_game_by_day'], 1, 5)} | "
                     f"{_ci(f['log_loss_gain_per_game_by_day'], 1, 5)} | {_ci(a['five_double_rate_points_by_day'], 1, 3)} | "
                     f"{bp['base_hits']} / {bp['v52_hits']} of {bp['pairs']} | {mt['p_one_sided_sign_test']} | "
                     f"{'yes' if mt['significant_after_holm'] else 'no'} |")
    lines += ["", "## 8. Reading", "", rep["reading"], ""]
    return "\n".join(lines)


def reading(s):
    a = s.get("all") or {}
    g = (a.get("log_loss_gain_per_game_by_day") or {})
    p = ((a.get("all_pairs") or {}).get("v52_minus_base_rate_points_by_day") or {})
    parts = []
    if g.get("days"):
        if g["low_95"] > 0:
            parts.append("The V52 layer lowers the log loss of the real score on unseen days (95% range above zero).")
        elif g["mean"] > 0:
            parts.append("The V52 layer lowers the log loss on average on unseen days, but the 95% range includes zero.")
        else:
            parts.append("The V52 layer does not lower the log loss on unseen days.")
    if p.get("days"):
        if p["low_95"] > 0:
            parts.append("Its five most likely lines hit more same-day pairs than the base (95% range above zero).")
        else:
            parts.append("Its effect on the five-double hit rate is not distinguishable from zero on these days.")
    tests = [v.get("multiple_testing") or {} for v in (s.get("_variants") or {}).values()]
    if tests:
        if any(t.get("significant_after_holm") for t in tests):
            parts.append("At least one layer variant stays significant after a Holm correction for every variant tried.")
        else:
            parts.append("After a Holm correction for every layer variant tried, none is significant: the gain is "
                         "small and could come from having looked at several variants.")
    parts.append("No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% "
                 "of outcomes by the model's own numbers. V52 is not research-approved until its prospective "
                 "locked picks beat V51 and the market on predeclared metrics with an adequate sample.")
    return " ".join(parts)


def run(root=None, *, now=None, write=True, rows=None):
    import v47_pro_five as V
    root = Path(root or V.ROOT)
    now = now or datetime.now(timezone.utc)
    ds = build_dataset(root, rows=rows)
    wf = walk_forward(ds)
    s = summarise(wf)
    weights = fit_live(ds, now)
    days = sorted(set(ds["days"]))
    variants = variant_comparison(ds)
    rep = {"layer_variants": variants,"generated_at_utc": now.isoformat(), "games": len(ds["y"]), "days": [days[0], days[-1]] if days else [],
           "summary": s, "calibration": calibration_tables(wf["calibration"]) if wf["calibration"] else {},
           "live_weights": weights, "research_only": True, "no_locked_prediction_changed": True}
    rep["reading"] = reading({**s, "_variants": variants})
    if write:
        base = _base_dir(root)
        base.mkdir(parents=True, exist_ok=True)
        write_weights(root, weights)
        (base / "research.json").write_text(json.dumps(rep, indent=1, sort_keys=True, default=str) + "\n")
        (base / "REPORT.md").write_text(report_md(rep) + "\n")
    return rep


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args()
    rep = run(write=not args.no_write)
    print(json.dumps({"games": rep["games"], "layer": rep["live_weights"]["groups"],
                      "params": rep["live_weights"]["params"], "reading": rep["reading"]}, indent=1))


if __name__ == "__main__":
    main()
