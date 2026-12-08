"""V49 Seven: one match a day, its seven most likely exact scores (seven single bets).

Owner's goal (Dec 2026): about 7 wins in 10 days with exact scores. Five or
ten exact-score doubles cannot get there with any method (V49_NEW_METHOD_TEST.md,
sections 7-11), but one match with its seven most likely scores can:

* 2,346 settled league games, 19 Sydney days (19 Nov - 7 Dec 2026), with the
  V49 rules: won 14 of 19 days (prices said 14.4); on 150 random half-slates
  a day 80.4% (first 13 days 80.0%, last 6 days 81.3%); the 20 best matches a
  day came in 72.5% (prices said 67.8%). Reproduce: ``python v49_research.py``
  ("single_match_top_seven").
* It still pays back less than it costs on average: 0.89 per 1 staked at the
  best bookmaker over those 371 games. Expect a losing day about 1 day in 4.

The rules are V49's (smoothed probabilities, no 2-0 / 0-2 favourites, at
least four bookmakers). Of the day's senior league games, the one whose seven
most likely scores have the highest chance is picked and locked (write-once,
hashed) at 12am Sydney on its day, or 20 minutes before its kickoff if earlier. Graded on the 90-minute score.

Status: **tracked test pick**. It never changes the official V48 pair or the
V49 double; it is recorded and shown next to them.
"""
from collections import defaultdict
from datetime import datetime, timezone
import json
import statistics
from pathlib import Path

import v48_daily_pair as v48
import v49_dc_challenger as v49

VERSION = "v49-single-seven-v1"
SET_DIR = "v49_seven_sets"
MODE = "v49_single_match_top_seven"
REGISTERED_FROM_DAY = "2026-12-09"
SCORES = 7
NAME = "seven"


def _v():
    import v47_pro_five
    return v47_pro_five


def _label(score):
    return f"{score[0]}-{score[1]}"


def rank_matches(rows):
    """[(chance of the seven, row with V49 probabilities, seven most likely scores)], best first."""
    ranked = []
    for row in rows:
        market = row["market"]
        if not (market and row.get("exact_pool", True)) or not v49.eligible(row["probs"]):
            continue
        if len(market.get("bookmakers") or []) < v49.MIN_BOOKS:
            continue
        probs = v49.smooth(row["probs"])
        top = sorted(probs.items(), key=lambda kv: (-kv[1], kv[0]))[:SCORES]
        ranked.append((sum(p for _, p in top), dict(row, probs=probs, v48_probs=row["probs"]), top))
    ranked.sort(key=lambda r: (-r[0], str(r[1]["forecast"]["fixture_id"])))
    return ranked


def _money(root, leg, lines, cutoff):
    """Best and median bookmaker price of each score at the lock (1 unit on each)."""
    import v48_money
    try:
        books = v48_money.book_prices(_v().load_quotes(root, leg["fixture_id"]), cutoff=cutoff,
                                      kickoff=leg["kickoff_utc"])
    except Exception:  # noqa: BLE001  optional extra, never blocks the pick
        return None
    priced = []
    for line in lines:
        h, a = (int(x) for x in line["score"].split("-"))
        prices = {book: p[(h, a)] for book, p in books.items() if (h, a) in p and p[(h, a)] > 1}
        row = dict(line)
        if prices:
            best_book = max(prices, key=prices.get)
            row.update(best_price=round(prices[best_book], 2), best_book=best_book,
                       median_price=round(statistics.median(prices.values()), 2), books=len(prices))
        priced.append(row)
    have = [r for r in priced if "best_price" in r]
    if not have:
        return None
    return {"stake_per_line": 1, "priced_lines": len(have), "lines": priced,
            "prices_as_of_utc": _v().utc(cutoff).isoformat(),
            "expected_return_per_unit_best_book": round(
                sum(r["probability"] * r["best_price"] for r in have) / len(have), 4)}


def _body(root, day, ranked, cutoff):
    v = _v()
    coverage, row, top = ranked[0]
    leg = v._leg(row)
    leg.pop("calibrated_grid", None)
    lh, la, rho = v49.fit_dc(row["v48_probs"])
    leg["fitted_model"] = {"home_rate": round(lh, 3), "away_rate": round(la, 3), "rho": round(rho, 4)}
    lines = [{"score": _label(s), "probability": p} for s, p in top]
    return {"version": VERSION, "mode": MODE, "sydney_date": day, "fixture": leg,
            NAME: {"lines": lines, "line_count": len(lines), "estimated_coverage": coverage,
                   "money": _money(root, leg, lines, cutoff)},
            "eligible_matches": len(ranked), "official": False}


def freeze(*, root=None, now=None, publish=True, worldwide=None):
    """Lock the day's match 20 minutes before its kickoff; preview before that."""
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
        if day < REGISTERED_FROM_DAY:
            summary["status"] = "before_registration"
            continue
        live = [r for r in day_rows if v.utc(r["forecast"]["kickoff_utc"]) - cutoff > v.MIN_LEAD]
        ranked = rank_matches(live)
        summary["eligible_matches"] = len(ranked)
        if not ranked:
            summary["status"] = "no_valid_match"
            continue
        kickoff = v.utc(ranked[0][1]["forecast"]["kickoff_utc"])
        decision = v.lock_at(day, kickoff)
        if cutoff < decision or not publish:
            summary["status"] = "preview"
            summary["preview"] = {**_body(root, day, ranked, cutoff), "status": "provisional_preview",
                                  "official_frozen": False, "observed_at_utc": cutoff.isoformat(),
                                  "freezes_at_utc": decision.isoformat()}
            continue
        predicted = observed()
        if kickoff - predicted <= v.MIN_LEAD:
            summary["status"] = "decision_expired_retry"
            continue
        record = {**_body(root, day, ranked, cutoff), "status": "frozen", "official_frozen": True,
                  "prospective": True, "cutoff_utc": cutoff.isoformat(),
                  "predicted_at_utc": predicted.isoformat(), "locked_by": v.lock_reason(cutoff, kickoff)}
        record = json.loads(json.dumps(record, allow_nan=False))
        record["record_sha256"] = v.digest(record)
        summary["status"] = "frozen" if v._once(path, record) else "already_frozen"
        summary["frozen"] = record
    return {"checked_at_utc": cutoff.isoformat(), "days": days, "version": VERSION}


def evaluate(*, root=None, now=None):
    """Graded record of the locked picks (hit, units won or lost)."""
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
            leg = rec["fixture"]
            if not v.utc(rec["predicted_at_utc"]) < v.utc(leg["kickoff_utc"]):
                raise ValueError("not_pre_kickoff")
            bet = rec[NAME]
            if len(bet["lines"]) != SCORES or len({x["score"] for x in bet["lines"]}) != SCORES:
                raise ValueError("invalid_bet")
            goals = v._final(leg, finals.get(("API-Football", leg["fixture_id"])), cutoff)
            score = f"{goals[0]}-{goals[1]}" if goals else None
            void = v._world().is_void(root, leg["fixture_id"])
            picked = [x["score"] for x in bet["lines"]]
            hit = None if (void or score is None) else score in picked
            money = None
            priced = [x for x in ((bet.get("money") or {}).get("lines") or []) if "best_price" in x]
            if priced and hit is not None:
                back = sum(x["best_price"] for x in priced if x["score"] == score) if hit else 0.0
                money = {"staked": len(priced), "returned": round(back, 2), "profit": round(back - len(priced), 2)}
            rows.append({"day": path.stem, "actual_score": score,
                         "fixture": {k: leg.get(k) for k in ("fixture_id", "home_team", "away_team",
                                                             "kickoff_utc", "competition")},
                         NAME: {"hit": hit, "estimated_coverage": bet["estimated_coverage"],
                                "lines": picked, "money": money},
                         "status": "void" if void else ("verified" if hit is not None else "pending")})
        except v.BAD:
            invalid += 1
    return {"mode": MODE, "version": VERSION, "registered_from_day": REGISTERED_FROM_DAY,
            "official": False, "rows": rows, NAME: v48._summary(rows, NAME),
            "pending_sets": sum(r["status"] == "pending" for r in rows),
            "void_sets": sum(r["status"] == "void" for r in rows), "invalid_records": invalid}
