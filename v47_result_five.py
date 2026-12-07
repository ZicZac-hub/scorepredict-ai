"""V47-R Result Five Double: five home/draw/away combinations on two matches.

Why this exists: no model can reach a 70% hit rate with five *exact-score*
combinations (even perfect knowledge of scoring rates caps it at about 9-20%
for real matches). Measured on 709 settled, bookmaker-priced fixtures
(24,725 same-day pairs), five *result* combinations won 78.8% on average.
Choosing the pair with the highest chance won 15 of 16 days (94%), and the
top-decile pairs won 89.4% (92.8% estimated).

It uses the same V47 inputs (bookmaker correct-score prices, margin removed,
median of books, sharpened, blended with V8 where it exists), the same
post-lineup re-pricing and the same lock time (20 minutes before the first
kickoff). Sets are write-once and graded on 90-minute finals. It never
changes the exact-score V47 pick.
"""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from itertools import combinations
import json
from pathlib import Path

from five_double_accuracy import wilson

SET_DIR = "result_sets"
OUTCOMES = ("H", "D", "A")
LABEL = {"H": "Home win", "D": "Draw", "A": "Away win"}
TARGET = 0.70
# Play-day rule: only play when the best pair's estimated chance is at least this.
# Estimates at the very top run a little high (top tenth: 92.8% est, 89.4% won).
DEFAULT_PLAY_COVERAGE = 0.88
MAX_WEEKLY_LOSSES = 2


def play_threshold(environ=None):
    import os
    env = os.environ if environ is None else environ
    try:
        value = float(env.get("V47R_MIN_COVERAGE") or DEFAULT_PLAY_COVERAGE)
    except (TypeError, ValueError):
        value = DEFAULT_PLAY_COVERAGE
    return min(max(value, 0.0), 1.0)


def _v():
    import v47_pro_five
    return v47_pro_five


def outcome(score):
    h, a = score
    return "H" if h > a else ("D" if h == a else "A")


def result_probs(probs):
    out = Counter()
    for score, p in probs.items():
        out[outcome(score)] += p
    total = sum(out.values())
    return {k: out[k] / total for k in OUTCOMES}


def optimal_five(first, second, k=5):
    joint = sorted(((first[a] * second[b], a, b) for a in OUTCOMES for b in OUTCOMES),
                   key=lambda r: (-r[0], r[1], r[2]))[:k]
    rows = [{"result1": a, "result2": b, "first_probability": first[a],
             "second_probability": second[b], "joint_probability": p} for p, a, b in joint]
    return rows, sum(r["joint_probability"] for r in rows)


def rank_pairs(rows):
    v = _v()
    ranked = []
    for a, b in combinations(rows, 2):
        if not (a["market"] and b["market"] and v._distinct(a, b)):
            continue
        if v.sydney_day(a["forecast"]["kickoff_utc"]) != v.sydney_day(b["forecast"]["kickoff_utc"]):
            continue
        first, second = sorted((a, b), key=lambda r: (v.utc(r["forecast"]["kickoff_utc"]),
                                                      str(r["forecast"]["fixture_id"])))
        five, coverage = optimal_five(result_probs(first.get("result_basis") or first["probs"]),
                                      result_probs(second.get("result_basis") or second["probs"]))
        ranked.append((coverage, first, second, five))
    ranked.sort(key=lambda r: (-r[0], str(r[1]["forecast"]["fixture_id"]),
                               str(r[2]["forecast"]["fixture_id"])))
    return ranked


def _exact_for_pair(first, second):
    """Optional exact-score five double for the same (daily) pair."""
    five, coverage = _v().optimal_five(first["probs"], second["probs"])
    return {"five_doubles": five, "coverage": coverage}


def _leg(row):
    leg = _v()._leg(row)
    leg.pop("calibrated_grid", None)
    leg["result_probabilities"] = result_probs(row.get("result_basis") or row["probs"])
    return leg


def freeze(*, root=None, now=None, publish=True, worldwide=None):
    v = _v()
    root = Path(root or v.ROOT)
    out = root / v.OUT_NAME / SET_DIR
    cutoff, observed = v.capture_clock(now)
    rows = v.candidate_rows(root, cutoff, worldwide=worldwide)
    by_day = defaultdict(list)
    for row in rows:
        by_day[v.sydney_day(row["forecast"]["kickoff_utc"])].append(row)
    days = {}
    for day, day_rows in sorted(by_day.items()):
        summary = {"fixtures": len(day_rows)}
        days[day] = summary
        path = out / f"{day}.json"
        if path.exists():
            summary["status"] = "already_frozen"
            continue
        live = [r for r in day_rows if v.utc(r["forecast"]["kickoff_utc"]) - cutoff > v.MIN_LEAD]
        ranked = rank_pairs(live)
        summary["eligible_pairs"] = len(ranked)
        if not ranked:
            summary["status"] = "waiting_for_bookmaker_prices"
            continue
        coverage, first, second, five = ranked[0]
        decision = v.utc(first["forecast"]["kickoff_utc"]) - v.DECISION_LEAD
        body = {"version": v.VERSION + "-result", "mode": "result_five_double", "sydney_date": day,
                "fixtures": [_leg(first), _leg(second)], "five_doubles": five,
                "estimated_coverage": coverage, "target": TARGET, "eligible_pairs": len(ranked),
                "play": coverage >= play_threshold(), "play_threshold": play_threshold(),
                "exact_five_for_pair": _exact_for_pair(first, second)}
        # Joint daily lock: if today's exact-score set is already locked, lock now too,
        # so both sets are final before the first picked match starts.
        sibling = any((root / v.OUT_NAME / d / f"{day}.json").exists()
                      for d in ("sets", "exact70_sets", "pair_sets"))
        if (cutoff < decision and not sibling) or not publish:
            summary["status"] = "preview"
            summary["preview"] = {**body, "status": "provisional_preview", "official_frozen": False,
                                  "observed_at_utc": cutoff.isoformat(),
                                  "freezes_at_utc": decision.isoformat()}
            continue
        predicted = observed()
        if any(v.utc(r["forecast"]["kickoff_utc"]) - predicted <= v.MIN_LEAD for r in (first, second)):
            summary["status"] = "decision_expired_retry"
            continue
        record = {**body, "status": "frozen", "official_frozen": True, "prospective": True,
                  "cutoff_utc": cutoff.isoformat(), "predicted_at_utc": predicted.isoformat(),
                  "locked_by": "joint_daily_lock" if sibling and cutoff < decision else "own_first_kickoff"}
        record["record_sha256"] = v.digest(record)
        summary["status"] = "frozen" if v._once(path, record) else "already_frozen"
        summary["frozen"] = record
    return {"checked_at_utc": cutoff.isoformat(), "days": days}


def evaluate(*, root=None, now=None):
    v = _v()
    root = Path(root or v.ROOT)
    cutoff = v.utc(now or datetime.now(timezone.utc))
    finals = v._results(root)
    rows, invalid = [], 0
    for path in sorted((root / v.OUT_NAME / SET_DIR).glob("*.json")):
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
            body = {k: val for k, val in rec.items() if k != "record_sha256"}
            if v.digest(body) != rec["record_sha256"] or rec["sydney_date"] != path.stem:
                raise ValueError("record_integrity")
            if not v.utc(rec["predicted_at_utc"]) < min(v.utc(f["kickoff_utc"]) for f in rec["fixtures"]):
                raise ValueError("not_pre_kickoff")
            results, scores = [], []
            for leg in rec["fixtures"]:
                goals = v._final(leg, finals.get(("API-Football", leg["fixture_id"])), cutoff)
                scores.append(f"{goals[0]}-{goals[1]}" if goals else None)
                results.append(outcome(goals) if goals else None)
            void = any(v._world().is_void(root, leg["fixture_id"]) for leg in rec["fixtures"])
            hit = (any([p["result1"], p["result2"]] == results for p in rec["five_doubles"])
                   if None not in results and not void else None)
            exact = rec.get("exact_five_for_pair") or {}
            exact_hit = (any([p["score1"], p["score2"]] == scores for p in exact.get("five_doubles", []))
                         if exact and None not in scores and not void else None)
            rows.append({"day": path.stem, "fixtures": [{k: f[k] for k in (
                "fixture_id", "home_team", "away_team", "kickoff_utc", "competition")} for f in rec["fixtures"]],
                "five_doubles": rec["five_doubles"], "estimated_coverage": rec["estimated_coverage"],
                "actual_scores": scores, "actual_results": results, "hit": hit,
                "exact_hit": exact_hit, "play": rec.get("play", True),
                "status": "void" if void else ("verified" if hit is not None else "pending")})
        except v.BAD:
            invalid += 1
    verified = [r for r in rows if r["hit"] is not None]
    hits = sum(r["hit"] for r in verified)
    played = [r for r in verified if r.get("play", True)]
    weeks = defaultdict(lambda: {"wins": 0, "losses": 0})
    for r in played:
        year, week, _ = datetime.fromisoformat(r["day"]).isocalendar()
        weeks[f"{year}-W{week:02d}"]["wins" if r["hit"] else "losses"] += 1
    weekly = [{"week": k, **val, "within_limit": val["losses"] <= MAX_WEEKLY_LOSSES}
              for k, val in sorted(weeks.items())]
    return {"mode": "result_five_double", "rows": rows, "verified_sets": len(verified), "hits": hits,
            "played_sets": len(played), "played_hits": sum(r["hit"] for r in played),
            "exact_on_pair": {"verified": sum(r["exact_hit"] is not None for r in rows),
                              "hits": sum(bool(r["exact_hit"]) for r in rows)},
            "weekly": weekly, "max_weekly_losses": MAX_WEEKLY_LOSSES,
            "pending_sets": sum(r["status"] == "pending" for r in rows),
            "void_sets": sum(r["status"] == "void" for r in rows), "invalid_records": invalid,
            "hit_rate": hits / len(verified) if verified else None,
            "expected_hits_from_model": sum(r["estimated_coverage"] for r in verified),
            "wilson_95": wilson(hits, len(verified)), "target": TARGET}


def backtest(rows):
    """Result-mode check on settled rows built by v47_backtest (key 'v47')."""
    v = _v()
    by_day = defaultdict(list)
    for r in rows:
        by_day[r["day"]].append(r)
    pairs, best = [], {}
    for day, items in by_day.items():
        for a, b in combinations(items, 2):
            if not v._distinct(a, b):
                continue
            five, cov = optimal_five(result_probs(a.get("v47_result") or a["v47"]),
                                         result_probs(b.get("v47_result") or b["v47"]))
            act = [outcome(a["actual"]), outcome(b["actual"])]
            hit = any([p["result1"], p["result2"]] == act for p in five)
            pairs.append((cov, hit))
            if day not in best or cov > best[day][0]:
                best[day] = (cov, hit)
    if not pairs:
        return None
    pairs.sort()
    size = max(1, len(pairs) // 10)
    deciles = []
    for i in range(10):
        seg = pairs[i * size:(i + 1) * size] if i < 9 else pairs[9 * size:]
        if seg:
            deciles.append({"decile": i + 1, "pairs": len(seg),
                            "mean_estimated": round(sum(c for c, _ in seg) / len(seg), 4),
                            "actual_hit_rate": round(sum(h for _, h in seg) / len(seg), 4)})
    hits = sum(h for _, h in best.values())
    return {"same_day_pairs": len(pairs), "pair_hit_rate": round(sum(h for _, h in pairs) / len(pairs), 4),
            "best_pair_days": len(best), "best_pair_hits": hits,
            "best_pair_hit_rate": round(hits / len(best), 4), "best_pair_wilson_95": wilson(hits, len(best)),
            "best_pair_mean_estimated": round(sum(c for c, _ in best.values()) / len(best), 4),
            "deciles": deciles}
