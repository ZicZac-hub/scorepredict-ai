"""Daily auto-research bench: new exact-score methods against V49 on settled days.

Research only. It never touches a locked pick, the V48 official pick or the V49
rules; it only reads settled games and writes a report.

Data: ``v48_value_research.load()`` (settled, priced senior league games with
each bookmaker's prices 20 minutes before kickoff), ``exact_pool`` rows only.
V49 probabilities come from ``v49_dc_challenger.smooth``.

The bench, for every Sydney day:
* the full slate, plus ``REPS`` random half-slates (each game kept with chance
  1/2). The half-slate draws are seeded by the day, so every method sees the
  very same sub-slates;
* each method picks ONE pair (two games, no shared team) and its 5 and 10 most
  likely joint scorelines (Five and Ten);
* we record whether the Five / Ten won, and what the prices themselves said the
  chance was (the bookmaker-led probabilities of the chosen lines).

Days on or before ``BUILD_END`` were used to make V49 (BUILD). Only later,
complete Sydney days are evidence (UNSEEN). Today's still-running day is shown
as PARTIAL and never counted.

Run: ``python research/auto/bench.py [--cache PATH] [--out PATH]``
"""
from collections import defaultdict
from datetime import datetime, timezone
import argparse
import json
import math
import pickle
import statistics
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import v47_pro_five as V  # noqa: E402
import v49_dc_challenger as C  # noqa: E402

BUILD_END = "2026-12-07"   # last Sydney day looked at when V49 was made
REPS = 150                 # random half-slates per day
SEED = 1
WIDTH = 10                 # top scores kept per game (enough for the top-10 joint lines)
# For a top-k sum of an outer product of two descending vectors, only cells with
# (a+1)(b+1) <= k can be in the top k.
CELLS = [(a, b) for a in range(WIDTH) for b in range(WIDTH) if (a + 1) * (b + 1) <= WIDTH]
CA = np.array([a for a, _ in CELLS])
CB = np.array([b for _, b in CELLS])


# ------------------------------------------------------------------ data

def _blend(probs, fitted, weight):
    """Same formula as ``C.smooth`` with a chosen weight (fit computed once)."""
    keys = set(probs) | set(fitted)
    out = {k: weight * probs.get(k, 0.0) + (1 - weight) * fitted.get(k, 0.0) for k in keys}
    total = sum(out.values())
    return {k: v / total for k, v in out.items() if v > 0}


def _top3_dispersion(row):
    """Spread between bookmakers on the consensus top three scores (stdev / mean)."""
    top3 = [s for s, _ in sorted(row["probs"].items(), key=lambda kv: (-kv[1], kv[0]))[:3]]
    masses = []
    for prices in row["books"].values():
        fair = V.devig_power({k: 1 / p for k, p in prices.items() if p > 1})
        if fair:
            masses.append(sum(fair.get(s, 0.0) for s in top3))
    if len(masses) < 2 or statistics.mean(masses) <= 0:
        return None
    return statistics.pstdev(masses) / statistics.mean(masses)


def _prepare(r):
    fitted = C.dc_grid(*C.fit_dc(r["probs"]))
    return {"fixture_id": r["fixture_id"], "day": r["day"], "actual": tuple(r["actual"]),
            "teams": tuple(str(t) for t in r["teams"]), "league": r.get("league"),
            "n_books": len(r["books"]), "raw": r["probs"], "fitted": fitted,
            "v49": C.smooth(r["probs"]), "keep": C.eligible(r["probs"]),
            "dispersion": _top3_dispersion(r)}


def load(cache=None):
    if cache and Path(cache).exists():
        with open(cache, "rb") as fh:
            return pickle.load(fh)
    import v48_value_research as R
    loaded, _ = R.load()
    pool = [r for r in loaded if r["exact_pool"]]
    try:
        from multiprocessing import Pool
        with Pool() as p:
            data = p.map(_prepare, pool, chunksize=32)
    except (OSError, ImportError):
        data = [_prepare(r) for r in pool]
    if cache:
        with open(cache, "wb") as fh:
            pickle.dump(data, fh)
    return data


# ------------------------------------------------------------------ methods
# A method: probabilities for each game, which games may be legs, and how many
# of a pair's best joint lines rank the pairs.

def v49_legs(r, min_books=C.MIN_BOOKS):
    return r["keep"] and r["n_books"] >= min_books


def method_table(data):
    build = [r["dispersion"] for r in data if r["day"] <= BUILD_END and v49_legs(r)
             and r["dispersion"] is not None]
    disp_cut = float(np.quantile(build, 0.8)) if build else math.inf   # chosen on BUILD days only
    return {
        "v48_like": {"probs": lambda r: r["raw"], "legs": lambda r: True, "rank_k": 5,
                     "note": "bookmaker-led probabilities, every game, pair by its 5 lines"},
        "v49": {"probs": lambda r: r["v49"], "legs": v49_legs, "rank_k": 10,
                "note": "V49 challenger rules (baseline)"},
        # Idea 2026-12-09 #1: smoothing weight
        "smooth_w0.3": {"probs": lambda r: _blend(r["raw"], r["fitted"], 0.3), "legs": v49_legs,
                        "rank_k": 10, "idea": "smoothing_weight",
                        "note": "V49 with 30% bookmaker / 70% fitted model"},
        "smooth_w0.7": {"probs": lambda r: _blend(r["raw"], r["fitted"], 0.7), "legs": v49_legs,
                        "rank_k": 10, "idea": "smoothing_weight",
                        "note": "V49 with 70% bookmaker / 30% fitted model"},
        # Idea 2026-12-09 #2: at least five bookmakers
        "min_books_5": {"probs": lambda r: r["v49"], "legs": lambda r: v49_legs(r, 5), "rank_k": 10,
                        "idea": "min_books_5", "note": "V49 with at least 5 bookmakers per leg"},
        # Idea 2026-12-09 #3: drop legs where bookmakers disagree most
        "low_dispersion": {"probs": lambda r: r["v49"],
                           "legs": lambda r: v49_legs(r) and r["dispersion"] is not None
                           and r["dispersion"] <= disp_cut,
                           "rank_k": 10, "idea": "bookmaker_dispersion",
                           "note": f"V49, legs dropped when bookmakers' top-3 spread > {disp_cut:.3f} "
                                   "(80th percentile of BUILD legs)"},
    }


# ------------------------------------------------------------------ bench

def _top(probs, k=WIDTH):
    return sorted(probs.items(), key=lambda kv: (-kv[1], kv[0][0], kv[0][1]))[:k]


def _lines(ta, tb, k):
    joint = sorted(((pa * pb, sa, sb) for sa, pa in ta for sb, pb in tb),
                   key=lambda x: (-x[0], x[1], x[2]))
    return joint[:k]


def _day_method(rows, masks, spec):
    """Full-day and half-slate results of one method on one day."""
    idx = [n for n, r in enumerate(rows) if spec["legs"](r)]
    empty = {"full": None, "half": {"five": None, "ten": None, "said5": None, "said10": None, "n": 0}}
    if len(idx) < 2:
        return empty
    tops = [_top(spec["probs"](rows[n])) for n in idx]
    P = np.array([[p for _, p in t] + [0.0] * (WIDTH - len(t)) for t in tops])
    i, j = np.triu_indices(len(idx), 1)
    teams = [set(rows[n]["teams"]) for n in idx]
    ok = np.array([not (teams[a] & teams[b]) for a, b in zip(i.tolist(), j.tolist())], dtype=bool)
    i, j = i[ok], j[ok]
    if not len(i):
        return empty
    cells = P[i][:, CA] * P[j][:, CB]
    score = -np.sort(-cells, axis=1)[:, :spec["rank_k"]].sum(1)
    gi, gj = np.array(idx)[i], np.array(idx)[j]
    cache = {}

    def grade(n):
        if n not in cache:
            a, b = tops[i[n]], tops[j[n]]
            ra, rb = rows[gi[n]], rows[gj[n]]
            actual = (ra["actual"], rb["actual"])
            out = {}
            for name, k in (("five", 5), ("ten", 10)):
                lines = _lines(a, b, k)
                out[name] = any((sa, sb) == actual for _, sa, sb in lines)
                out["said" + str(k)] = sum(ra["raw"].get(sa, 0.0) * rb["raw"].get(sb, 0.0)
                                           for _, sa, sb in lines)
            out["pair"] = [ra["fixture_id"], rb["fixture_id"]]
            out["scores"] = ["{}-{}".format(*ra["actual"]), "{}-{}".format(*rb["actual"])]
            cache[n] = out
        return cache[n]

    full = grade(int(np.argmax(score)))
    res = defaultdict(list)
    for mask in masks:
        valid = mask[gi] & mask[gj]
        if not valid.any():
            continue
        g = grade(int(np.argmax(np.where(valid, score, -np.inf))))
        for key in ("five", "ten", "said5", "said10"):
            res[key].append(float(g[key]))
    half = {key: (float(np.mean(v)) if v else None) for key, v in res.items()}
    half["n"] = len(res["five"])
    return {"full": full, "half": half}


def part_of(day, today):
    if day <= BUILD_END:
        return "BUILD"
    return "UNSEEN" if day < today else "PARTIAL"


def run(data, methods=None, reps=REPS, today=None):
    today = today or V.sydney_day(datetime.now(timezone.utc))
    methods = methods or method_table(data)
    by_day = defaultdict(list)
    for r in data:
        by_day[r["day"]].append(r)
    per_day = {}
    for day, rows in sorted(by_day.items()):
        rows.sort(key=lambda r: str(r["fixture_id"]))
        rng = np.random.default_rng([SEED, int(day.replace("-", ""))])
        masks = rng.random((reps, len(rows))) < 0.5
        per_day[day] = {name: _day_method(rows, masks, spec) for name, spec in methods.items()}
    report = {"run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "sydney_today": today, "build_end": BUILD_END, "reps": reps, "games": len(data),
              "methods": {n: {"note": s["note"], "idea": s.get("idea"), "rank_k": s["rank_k"]}
                          for n, s in methods.items()},
              "parts": {}, "days": {}}
    for part in ("BUILD", "UNSEEN", "PARTIAL"):
        days = [d for d in per_day if part_of(d, today) == part]
        block = {"days": len(days), "first": min(days) if days else None, "last": max(days) if days else None,
                 "games": sum(len(by_day[d]) for d in days)}
        for name in methods:
            full = [per_day[d][name]["full"] for d in days if per_day[d][name]["full"]]
            half = [per_day[d][name]["half"] for d in days if per_day[d][name]["half"]["n"]]
            block[name] = {
                "full_day": {"days": len(full), "five_wins": sum(f["five"] for f in full),
                             "ten_wins": sum(f["ten"] for f in full),
                             "prices_said_five": round(sum(f["said5"] for f in full), 2),
                             "prices_said_ten": round(sum(f["said10"] for f in full), 2)},
                "half_slates": {"days": len(half),
                                "five": round(float(np.mean([h["five"] for h in half])), 4) if half else None,
                                "ten": round(float(np.mean([h["ten"] for h in half])), 4) if half else None,
                                "prices_said_five": round(float(np.mean([h["said5"] for h in half])), 4) if half else None,
                                "prices_said_ten": round(float(np.mean([h["said10"] for h in half])), 4) if half else None}}
        report["parts"][part] = block
    for d, res in per_day.items():
        report["days"][d] = {"part": part_of(d, today), "games": len(by_day[d]),
                             **{n: ({"five": r["full"]["five"], "ten": r["full"]["ten"],
                                     "pair": r["full"]["pair"], "scores": r["full"]["scores"],
                                     "half_five": r["half"]["five"] and round(r["half"]["five"], 4),
                                     "half_ten": r["half"]["ten"] and round(r["half"]["ten"], 4)}
                                    if r["full"] else None) for n, r in res.items()}}
    report["promotion"] = {n: promotion(report, n) for n in methods if n not in ("v49", "v48_like")}
    return report


def promotion(report, name, base="v49"):
    """The owner's rule for a new TRACKED challenger (UNSEEN days only)."""
    u = report["parts"]["UNSEEN"]
    m, b = u[name], u[base]
    gap = None
    if m["half_slates"]["five"] is not None and b["half_slates"]["five"] is not None:
        gap = round(m["half_slates"]["five"] - b["half_slates"]["five"], 4)
    checks = {"unseen_days_at_least_10": u["days"] >= 10,
              "half_slate_five_beats_v49_by_3_points": gap is not None and gap >= 0.03,
              "full_day_five_wins_not_worse": m["full_day"]["five_wins"] >= b["full_day"]["five_wins"]}
    return {"unseen_days": u["days"], "half_slate_five_gap": gap, "checks": checks,
            "promote": all(checks.values())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache")
    ap.add_argument("--out")
    ap.add_argument("--reps", type=int, default=REPS)
    args = ap.parse_args()
    data = load(args.cache)
    report = run(data, reps=args.reps)
    text = json.dumps(report, indent=1, default=str)
    if args.out:
        Path(args.out).write_text(text)
    for part in ("BUILD", "UNSEEN", "PARTIAL"):
        blk = report["parts"][part]
        print(f"\n{part}: {blk['days']} days ({blk['first']} - {blk['last']}), {blk['games']} games")
        for name in report["methods"]:
            f, h = blk[name]["full_day"], blk[name]["half_slates"]
            print(f"  {name:15s} full-day Five {f['five_wins']}/{f['days']} Ten {f['ten_wins']}/{f['days']} "
                  f"(prices said {f['prices_said_five']}/{f['prices_said_ten']}) | half-slates Five {h['five']} "
                  f"Ten {h['ten']} (prices said {h['prices_said_five']}/{h['prices_said_ten']})")
    print("\npromotion:", json.dumps(report["promotion"], indent=1))


if __name__ == "__main__":
    main()
