"""Measure what the exact five-double can actually achieve, from archived data only.

This is a measurement tool, not a model and not a new prediction version. It
answers one question with the repository's own frozen forecasts and verified
regulation-time results: how much probability can five joint scorelines hold,
and how many lines a given coverage target would need.

Nothing here refits, reselects or rewrites a locked prediction. Every number
comes from grids that were frozen before their kickoff and from settled
results in ``data/v47_pro_five/results``.

Run:  python3 exact_five_ceiling_audit.py [--json out.json]
"""
from __future__ import annotations

import argparse
import glob
import itertools
import json
import math
import os
import statistics
from collections import defaultdict

import numpy as np

G = 11
TAIL = G - 1
ROOT = "data/v47_pro_five"
RESULTS = f"{ROOT}/results"
SNAPSHOTS = "data/prematch/snapshots"

_cache: dict[str, tuple[int, int] | None] = {}


def settled(fixture_id) -> tuple[int, int] | None:
    """Verified regulation-time score, or None when the match is not settled."""
    fid = str(fixture_id)
    if fid in _cache:
        return _cache[fid]
    path = f"{RESULTS}/{fid}.json"
    value = None
    if os.path.exists(path):
        with open(path) as fh:
            row = json.load(fh)
        if row.get("home_goals") is not None and row.get("away_goals") is not None:
            value = (int(row["home_goals"]), int(row["away_goals"]))
    _cache[fid] = value
    return value


# --------------------------------------------------------------- archived doubles

def archived_doubles() -> list[dict]:
    """Every archived five-line set, de-duplicated to one entry per decision.

    The same calendar day appears in several archives (v51/v52, big/world), and
    overlapping sets are not independent daily predictions. A decision is keyed
    by day, fixture pair and the five lines themselves.
    """
    seen: dict[tuple, dict] = {}
    for folder in sorted(glob.glob(f"{ROOT}/*sets")):
        if not os.path.isdir(folder):
            continue
        for path in sorted(glob.glob(f"{folder}/*.json")):
            try:
                with open(path) as fh:
                    row = json.load(fh)
            except (OSError, ValueError):
                continue
            fixtures = row.get("fixtures") or []
            lines = ((row.get("five") or {}).get("lines")) or []
            if len(fixtures) != 2 or not lines or not isinstance(fixtures[0], dict):
                continue
            ids = tuple(str(f.get("fixture_id")) for f in fixtures)
            finals = [settled(i) for i in ids]
            if any(f is None for f in finals):
                continue
            picked = [(x.get("score1"), x.get("score2")) for x in lines]
            key = (os.path.basename(path)[:10], ids, tuple(sorted(picked)))
            if key in seen:
                continue
            actual = (f"{finals[0][0]}-{finals[0][1]}", f"{finals[1][0]}-{finals[1][1]}")
            seen[key] = {
                "day": key[0],
                "source": os.path.basename(folder),
                "fixture_ids": list(ids),
                "actual": actual,
                "lines": picked,
                "hit": actual in picked,
                "estimated_coverage": float((row.get("five") or {}).get("estimated_coverage") or 0.0),
            }
    return sorted(seen.values(), key=lambda r: (r["day"], r["source"]))


def poisson_binomial_tail(probs: list[float], at_most: int) -> float:
    """Exact P(X <= at_most) when each decision has its own hit probability."""
    dist = [1.0]
    for p in probs:
        p = min(max(p, 0.0), 1.0)
        nxt = [0.0] * (len(dist) + 1)
        for i, mass in enumerate(dist):
            nxt[i] += mass * (1.0 - p)
            nxt[i + 1] += mass * p
        dist = nxt
    return float(sum(dist[: at_most + 1]))


def calibration(rows: list[dict]) -> dict:
    hits = sum(r["hit"] for r in rows)
    expected = sum(r["estimated_coverage"] for r in rows)
    days = len({r["day"] for r in rows})
    out = {
        "decisions": len(rows),
        "distinct_days": days,
        "observed_hits": hits,
        "expected_hits": round(expected, 3),
        "observed_over_expected": round(hits / expected, 3) if expected else None,
    }
    if rows:
        out["poisson_binomial_p_at_most_observed"] = round(
            poisson_binomial_tail([r["estimated_coverage"] for r in rows], hits), 5)
    return out


# --------------------------------------------------------------- per-leg coverage

def leg_rows() -> list[tuple[tuple[int, int], list[tuple[tuple[int, int], float]]]]:
    """Settled fixtures with their newest strictly pre-kickoff snapshot grid."""
    rows = []
    for folder in sorted(glob.glob(f"{SNAPSHOTS}/*")):
        actual = settled(os.path.basename(folder))
        if actual is None:
            continue
        snaps = sorted(glob.glob(f"{folder}/*.json"))
        if not snaps:
            continue
        try:
            with open(snaps[-1]) as fh:
                snap = json.load(fh)
        except (OSError, ValueError):
            continue
        top = snap.get("double_top10_scores")
        if not isinstance(top, list) or not top:
            continue
        kickoff, captured = snap.get("kickoff_utc"), snap.get("captured_at_utc")
        if kickoff and captured and captured > kickoff:
            continue                      # never grade on a post-kickoff capture
        probs = sorted((((int(h), int(a)), float(p)) for h, a, p in top),
                       key=lambda kv: -kv[1])
        rows.append((actual, probs))
    return rows


def leg_curve(rows, ks=(1, 2, 3, 4, 5, 6, 8, 10)) -> list[dict]:
    n = len(rows)
    out = []
    for k in ks:
        predicted = sum(sum(p for _, p in pr[:k]) for _, pr in rows) / n
        observed = sum(actual in [s for s, _ in pr[:k]] for actual, pr in rows) / n
        se = math.sqrt(max(observed * (1 - observed), 1e-12) / n)
        out.append({"scorelines": k, "predicted": round(predicted, 4),
                    "observed": round(observed, 4), "observed_se": round(se, 4), "n": n})
    return out


# --------------------------------------------------------------- lines to a target

def lines_needed(targets=(0.20, 0.30, 0.50, 0.70, 0.90)) -> dict:
    """How many joint lines the engine's own selected pairs would need."""
    per_day, top5 = [], []
    for path in sorted(glob.glob(f"{ROOT}/v52_sets/*.json")):
        with open(path) as fh:
            row = json.load(fh)
        fixtures = row.get("fixtures") or []
        if len(fixtures) != 2 or not isinstance(fixtures[0], dict):
            continue
        grids = [fixtures[0].get("v52_grid"), fixtures[1].get("v52_grid")]
        if not all(isinstance(g, list) for g in grids):
            continue
        qa, qb = (np.asarray(g, dtype=float)[: G - 1, : G - 1] for g in grids)
        joint = np.sort(np.outer(qa.ravel(), qb.ravel()).ravel())[::-1]
        cum = np.cumsum(joint)
        entry = {"day": os.path.basename(path)[:10], "top5_coverage": round(float(cum[4]), 4)}
        for t in targets:
            entry[f"lines_for_{int(t * 100)}pct"] = int(np.searchsorted(cum, t) + 1)
        per_day.append(entry)
        top5.append(float(cum[4]))
    summary = {"days": len(per_day)}
    if per_day:
        summary["mean_top5_coverage"] = round(statistics.mean(top5), 4)
        summary["best_day_top5_coverage"] = round(max(top5), 4)
        for t in targets:
            key = f"lines_for_{int(t * 100)}pct"
            summary[f"median_{key}"] = int(statistics.median(e[key] for e in per_day))
    return {"per_day": per_day, "summary": summary}


# --------------------------------------------------------------- certification

def certify_selection() -> dict:
    """Arm E equals exhaustive enumeration, and never names the folded tail."""
    import v52_model as L

    rng = np.random.default_rng(20261220)
    mismatches = tail_hits = 0
    trials = 40
    cells = [(h, a) for h in range(G) for a in range(G) if h != TAIL and a != TAIL]
    for _ in range(trials):
        qa = rng.gamma(0.6, size=(G, G)); qa /= qa.sum()
        qb = rng.gamma(0.6, size=(G, G)); qb /= qb.sum()
        joint = [(float(qa[sa]) * float(qb[sb]), sa, sb)
                 for sa, sb in itertools.product(cells, repeat=2)]
        joint.sort(key=lambda r: (-r[0], r[1], r[2]))
        exhaustive = [(sa, sb) for _, sa, sb in joint[:5]]
        chosen = L.lines_top(qa, qb)
        mismatches += chosen != exhaustive
        tail_hits += any(TAIL in sa or TAIL in sb for sa, sb in chosen)
    return {"trials": trials, "mismatches_vs_exhaustive": mismatches,
            "folded_tail_selected": tail_hits,
            "certified": mismatches == 0 and tail_hits == 0}


def archived_integrity() -> dict:
    """Frozen grids: mass, finiteness, duplicates, folded tail in the official five."""
    checked = problems = 0
    detail = []
    for path in sorted(glob.glob(f"{ROOT}/v52_sets/*.json")):
        with open(path) as fh:
            row = json.load(fh)
        fixtures = row.get("fixtures") or []
        if len(fixtures) != 2 or not isinstance(fixtures[0], dict):
            continue
        grids = [fixtures[0].get("v52_grid"), fixtures[1].get("v52_grid")]
        if not all(isinstance(g, list) for g in grids):
            continue
        checked += 1
        qa, qb = (np.asarray(g, dtype=float) for g in grids)
        lines = [(x.get("score1"), x.get("score2"))
                 for x in ((row.get("five") or {}).get("lines") or [])]
        issues = []
        if not (np.isfinite(qa).all() and np.isfinite(qb).all()):
            issues.append("non_finite_grid")
        # Archived grids are stored rounded to six decimals, so 121 cells can
        # drift by ~6e-5 from one. Anything beyond that is a real mass error.
        for name, q in (("home_leg", qa), ("away_leg", qb)):
            if abs(q.sum() - 1.0) > 1e-4:
                issues.append(f"{name}_mass_{q.sum():.6f}")
        if len(lines) != len(set(lines)):
            issues.append("duplicate_lines")
        if any(str(TAIL) in s.split("-") for pair in lines for s in pair):
            issues.append("folded_tail_as_exact_score")
        if issues:
            problems += 1
            detail.append({"day": os.path.basename(path)[:10], "issues": issues})
    return {"sets_checked": checked, "sets_with_problems": problems, "detail": detail}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", help="also write the full report to this path")
    args = ap.parse_args()

    doubles = archived_doubles()
    cal = calibration(doubles)
    legs = leg_rows()
    curve = leg_curve(legs) if legs else []
    need = lines_needed()
    report = {"archived_double_calibration": cal, "per_leg_coverage": curve,
              "lines_needed": need, "selection_certification": certify_selection(),
              "archived_grid_integrity": archived_integrity()}

    print("=== archived five-double settlement (de-duplicated decisions) ===")
    for k, v in cal.items():
        print(f"  {k}: {v}")
    if curve:
        print("\n=== single match: predicted vs observed exact-score coverage ===")
        print(f"  {'lines':>6}{'predicted':>12}{'observed':>11}{'+/-':>8}")
        for r in curve:
            print(f"  {r['scorelines']:>6}{r['predicted']:>11.1%}{r['observed']:>11.1%}"
                  f"{r['observed_se']:>8.1%}")
    s = need["summary"]
    if s.get("days"):
        print("\n=== joint lines needed, on the pairs the engine itself selected ===")
        print(f"  mean coverage of five lines: {s['mean_top5_coverage']:.1%}"
              f"   best archived day: {s['best_day_top5_coverage']:.1%}")
        for t in (20, 30, 50, 70, 90):
            print(f"  median lines for {t}%: {s[f'median_lines_for_{t}pct']}")
    print("\n=== certification ===")
    for k, v in report["selection_certification"].items():
        print(f"  {k}: {v}")
    for k, v in report["archived_grid_integrity"].items():
        if k != "detail":
            print(f"  {k}: {v}")
    for d in report["archived_grid_integrity"]["detail"]:
        print(f"    {d['day']}: {', '.join(d['issues'])}")

    if args.json:
        with open(args.json, "w") as fh:
            json.dump(report, fh, indent=2, sort_keys=True)
        print(f"\nwrote {args.json}")


if __name__ == "__main__":
    main()
