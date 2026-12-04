"""Read-only V47 validation on archived pre-kickoff forecasts and prices.

For every independently verified fixture, use the newest V8-family forecast
and the bookmaker prices that existed 35 minutes before kickoff (the V47
decision time). Compare V8, the bookmaker-only distribution and V47 on the
same fixtures, then simulate five exact-score doubles on every same-day pair
and on the single best-coverage pair per Sydney day. The first half of the
Sydney dates was used to choose the fixed V47 settings; the second half is
reported separately as the hold-out. No provider requests are made.
"""
from collections import defaultdict
from datetime import datetime, timezone
from itertools import combinations
import json
import math
from pathlib import Path

from five_double_accuracy import _final, wilson
from v44_early_history import digest
from v47_pro_five import (DECISION_LEAD, MAX_FORECAST_AGE, MODEL_KEYS, OUT_NAME, ROOT, _distinct,
                          _results, calibrated, draw_lift, grid_probs, load_quotes,
                          market_distribution, optimal_five, sydney_day, utc)


def _forecasts(root):
    best = {}
    for path in (root / "v10_prospective" / "forecasts").glob("API-Football/*/*.json"):
        try:
            row = json.loads(path.read_text(encoding="utf-8"))
            if row.get("model_key") not in MODEL_KEYS or row.get("score_basis", "regulation") != "regulation":
                continue
            decision = utc(row["kickoff_utc"]) - DECISION_LEAD
            captured = utc(row["captured_at_utc"])
            if not captured <= decision or decision - captured > MAX_FORECAST_AGE:
                continue
            fid = str(row["fixture_id"])
            if fid not in best or captured > utc(best[fid]["captured_at_utc"]):
                best[fid] = row
        except (ValueError, TypeError, KeyError, OSError):
            continue
    return best


def _metrics(rows, key):
    n = len(rows)
    if not n:
        return None
    ll = sum(-math.log(max(r[key].get(r["actual"], 0.0), 1e-4)) for r in rows) / n
    top1 = sum(max(r[key], key=r[key].get) == r["actual"] for r in rows)
    top5 = sum(r["actual"] in sorted(r[key], key=r[key].get, reverse=True)[:5] for r in rows)
    draw = sum(sum(p for s, p in r[key].items() if s[0] == s[1]) for r in rows) / n
    return {"fixtures": n, "score_log_loss": round(ll, 4), "top1_hits": top1,
            "top1_rate": round(top1 / n, 4), "top5_rate": round(top5 / n, 4),
            "mean_draw_probability": round(draw, 4)}


def _doubles(rows, key):
    by_day = defaultdict(list)
    for r in rows:
        by_day[r["day"]].append(r)
    hits = pairs = 0
    coverage = 0.0
    best = {}
    for day, items in by_day.items():
        for a, b in combinations(items, 2):
            if not _distinct(a, b):
                continue
            five, cov = optimal_five(a[key], b[key])
            act = [f"{a['actual'][0]}-{a['actual'][1]}", f"{b['actual'][0]}-{b['actual'][1]}"]
            hit = any([p["score1"], p["score2"]] == act for p in five)
            pairs += 1
            hits += hit
            coverage += cov
            if day not in best or cov > best[day][0]:
                best[day] = (cov, hit)
    best_hits = sum(h for _, h in best.values())
    return {"same_day_pairs": pairs, "pair_hit_rate": round(hits / pairs, 4) if pairs else None,
            "model_estimated_rate": round(coverage / pairs, 4) if pairs else None,
            "best_pair_days": len(best), "best_pair_hits": best_hits,
            "best_pair_wilson_95": wilson(best_hits, len(best)),
            "note": "Pairs share fixtures, so pair_hit_rate is an average, not independent trials."}


def run(root=ROOT, now=None):
    root = Path(root)
    now = utc(now or datetime.now(timezone.utc))
    finals = _results(root)
    rows = []
    for fid, fc in _forecasts(root).items():
        goals = _final({**fc, "provider": "API-Football", "fixture_id": fid},
                       finals.get(("API-Football", fid)), now)
        if goals is None:
            continue
        decision = utc(fc["kickoff_utc"]) - DECISION_LEAD
        market = market_distribution(load_quotes(root, fid), cutoff=decision, kickoff=fc["kickoff_utc"])
        if market is None:
            continue
        model = grid_probs(fc["score_matrix"])
        rows.append({"forecast": fc, "market": market, "actual": tuple(goals),
                     "day": sydney_day(fc["kickoff_utc"]),
                     "v8": model, "v8_draw_lift": draw_lift(model, 1.2),
                     "bookmakers": market["probs"], "v47": calibrated(model, market["probs"])})
    days = sorted({r["day"] for r in rows})
    split = days[len(days) // 2] if days else None
    cohorts = {"all": rows,
               "tuning_half": [r for r in rows if r["day"] < split],
               "holdout_half": [r for r in rows if r["day"] >= split]}
    report = {"generated_at_utc": now.isoformat(), "decision_lead_minutes": DECISION_LEAD.seconds // 60,
              "split_sydney_date": split, "first_day": days[0] if days else None,
              "last_day": days[-1] if days else None, "cohorts": {}}
    for name, items in cohorts.items():
        report["cohorts"][name] = {
            "single_match": {k: _metrics(items, k) for k in ("v8", "v8_draw_lift", "bookmakers", "v47")},
            "five_doubles": {k: _doubles(items, k) for k in ("v8", "bookmakers", "v47")},
            "observed_draw_rate": round(sum(r["actual"][0] == r["actual"][1] for r in items) / len(items), 4) if items else None,
        }
    hold = report["cohorts"]["holdout_half"]
    report["summary"] = {
        "fixtures": len(rows), "holdout_fixtures": hold["single_match"]["v47"]["fixtures"] if rows else 0,
        "holdout_log_loss": {k: hold["single_match"][k]["score_log_loss"] for k in ("v8", "v47")} if rows else None,
        "all_pairs_hit_rate": {k: report["cohorts"]["all"]["five_doubles"][k]["pair_hit_rate"] for k in ("v8", "v47")} if rows else None,
        "holdout_pairs_hit_rate": {k: hold["five_doubles"][k]["pair_hit_rate"] for k in ("v8", "v47")} if rows else None,
        "honest_expectation": "About 6-8% of five-double sets are expected to win (roughly 1 in 13-16). 70% is not reachable with five exact-score combinations on two matches.",
    }
    report["report_sha256"] = digest({k: v for k, v in report.items() if k != "generated_at_utc"})
    out = root / OUT_NAME
    out.mkdir(parents=True, exist_ok=True)
    path = out / "backtest.json"
    try:  # avoid a data commit when only the timestamp would change
        if json.loads(path.read_text())["report_sha256"] == report["report_sha256"]:
            return report
    except (OSError, ValueError, KeyError):
        pass
    path.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    return report


if __name__ == "__main__":
    print(json.dumps(run()["summary"], indent=1))
