"""V48 daily pair: ONE pair a day, two exact-score bets, money check, deep research.

The owner's format (7 Dec 2026): two bets on the same pair.

* **Bet 1 · Five:** the five most likely exact-score doubles.
* **Bet 2 · Ten:** the same five plus the next five (the ten most likely
  doubles). If one of the top five comes in, both bets win.

* Pair: the two same-day senior league matches with the highest combined
  probability across their five most likely score pairs. Each match must
  have pre-match correct-score prices from at least three bookmakers.
* Money check: each line's real double price at the best single bookmaker and
  the median bookmaker, payouts and expected return, per bet.
* Research dossier: price movement, bookmaker agreement, league record, both
  teams' recent results, and, when collected, up to three seasons of each
  team's matches (100+ games), a history-only score model checked against the
  bookmakers' lines, head-to-head and injuries. No numerical weight.

The prospective review uses 100 eligible automated sets frozen before
kickoff and checks whether at least 70 win with the five lines. A set
contributes to accuracy once both regulation-time results are verified.
See ``v48_value_research.py`` for the historical replay using a shared cutoff
for both matches.
"""
from collections import defaultdict
from datetime import datetime, timezone
from itertools import combinations
import json
import math
from pathlib import Path
import re

from five_double_accuracy import wilson
import v48_bookmaker_challenger as bookmaker_challenger
from v48_score_diagnostics import coverage_frontier, score_attribution

SET_DIR = "pair_sets"
MODE = "daily_five_plus_ten"
FIVE = 5
TEN = 10            # Bet 2 = Bet 1's five + the next five
LINES = TEN
MAX_WEEKLY_LOSSES = 2
SIBLING_DIRS = ("sets", "result_sets", "exact70_sets", SET_DIR)
CUSTOM_DIR = "custom_sets"   # one-off sets the owner asked for (e.g. 7 Dec 2026)
BETS = ("five", "ten")
REVIEW_SIZE = 100
REVIEW_TARGET_HITS = 70
SCORE_LABEL = re.compile(r"(0|[1-9][0-9]*)-(0|[1-9][0-9]*)")


def _v():
    import v47_pro_five
    return v47_pro_five


def rank_pairs(rows):
    """Same-day senior league pairs ranked by the chance of their five best lines.

    Returns (five-line chance, first leg, second leg, five most likely lines).
    """
    v = _v()
    rows = [row for row in rows if _has_bookmaker_depth(row["market"])]
    ranked = []
    for a, b in combinations(rows, 2):
        if not v._distinct(a, b):
            continue
        if not (a.get("exact_pool", True) and b.get("exact_pool", True)):
            continue
        if v.sydney_day(a["forecast"]["kickoff_utc"]) != v.sydney_day(b["forecast"]["kickoff_utc"]):
            continue
        first, second = sorted((a, b), key=lambda r: (v.utc(r["forecast"]["kickoff_utc"]),
                                                      str(r["forecast"]["fixture_id"])))
        five, coverage = v.optimal_five(first["probs"], second["probs"])
        ranked.append((coverage, first, second, five))
    ranked.sort(key=lambda r: (-r[0], str(r[1]["forecast"]["fixture_id"]),
                               str(r[2]["forecast"]["fixture_id"])))
    return ranked


def official_ranking(root, rows, day, cutoff):
    """The official ranking for a Sydney day and the policy that produced it.

    From v50_big_games.BIG_OFFICIAL_FROM_DAY the owner's official pair comes
    from researched big games (v50_big_games.official_ranking). Before that day,
    or if that method fails or finds no pair, the original V48 rule is used.
    """
    try:
        import v50_big_games as big
        if day >= big.BIG_OFFICIAL_FROM_DAY:
            ranked, policy = big.official_ranking(root, rows, day, cutoff)
            if ranked:
                return ranked, policy
            return [], {"name": "latest_approval_pending", "reason": "no_big_or_v49_pair"}
    except Exception as exc:  # noqa: BLE001  the day's official pick must never be lost
        if day >= "2026-12-11":
            return [], {"name": "latest_approval_pending", "reason": f"big_games_error: {type(exc).__name__}"}
        return rank_pairs(rows), {"name": "classic_v48", "reason": f"big_games_error: {type(exc).__name__}"}
    return rank_pairs(rows), None


def _has_bookmaker_depth(market):
    books = (market or {}).get("bookmakers") or ()
    return len(set(books)) >= _v()._world().MIN_BOOKS_WORLD


def split(lines):
    """Bet 1 (top five) and Bet 2 (top ten, which includes Bet 1's five)."""
    return {"five": lines[:FIVE], "ten": lines[:TEN]}


def _bet(root, legs, lines, cutoff):
    import v48_money
    try:
        money = v48_money.exact_money(root, legs, lines, cutoff)
    except Exception:  # noqa: BLE001  optional extra, never blocks the pick
        money = None
    return {"lines": lines, "line_count": len(lines),
            "estimated_coverage": sum(x["joint_probability"] for x in lines), "money": money}


def _body(root, day, ranked, cutoff, policy=None):
    import v48_dossier
    v = _v()
    _, first, second, _ = ranked[0]
    lines, _ = v.optimal_five(first["probs"], second["probs"], k=LINES)  # the ten most likely
    legs = []
    for row in (first, second):
        leg = v._leg(row)
        leg.pop("calibrated_grid", None)
        leg["season"] = row["forecast"].get("season")
        legs.append(leg)
    bets = {name: _bet(root, legs, group, cutoff) for name, group in split(lines).items()}
    try:
        dossier = v48_dossier.build(root, legs, cutoff, lines=lines)
    except Exception:  # noqa: BLE001
        dossier = None
    body = {"version": v.VERSION + "-daily-pair", "mode": MODE, "sydney_date": day,
            "fixtures": legs, "five": bets["five"], "ten": bets["ten"],
            "coverage_frontier": coverage_frontier(first["probs"], second["probs"]),
            "eligible_pairs": len(ranked), "dossier": dossier, "dossier_weight": 0.0}
    try:
        first_leg, second_leg = legs
        challenger = bookmaker_challenger.select_lines(
            first["probs"], second["probs"],
            first_quotes=v.load_quotes(root, first_leg["fixture_id"]),
            second_quotes=v.load_quotes(root, second_leg["fixture_id"]),
            first_kickoff=first_leg["kickoff_utc"], second_kickoff=second_leg["kickoff_utc"], cutoff=cutoff,
        )
    except v.BAD:
        challenger = None
    if challenger:
        body["bookmaker_challenger"] = challenger
    if policy:
        body["policy"] = policy
        if policy.get("name") in ("big_games_researched", "fallback_all_leagues_v49"):
            try:
                import v50_big_games as big
                view = big.analyst(root, day, cutoff)
                for leg, row in zip(legs, (first, second)):
                    leg["research"] = big.leg_research(root, row, view, cutoff)
            except Exception:  # noqa: BLE001  extra information only
                pass
    return body


def freeze(*, root=None, now=None, publish=True, worldwide=None):
    v = _v()
    root = Path(root or v.ROOT)
    base = root / v.OUT_NAME
    out = base / SET_DIR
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
        if (base / CUSTOM_DIR / f"{day}.json").exists():
            # The owner already locked their own pair for this day: keep one pair a day.
            summary["status"] = "owner_custom_set"
            continue
        live = [r for r in day_rows if v.utc(r["forecast"]["kickoff_utc"]) - cutoff > v.MIN_LEAD]
        ranked, policy = official_ranking(root, live, day, cutoff)
        summary["eligible_pairs"] = len(ranked)
        if policy:
            summary["policy"] = policy.get("name")
        if not ranked:
            priced = sum(_has_bookmaker_depth(r["market"]) for r in live)
            summary["status"] = ("no_valid_pair" if priced >= 2
                                 else "waiting_for_bookmaker_prices")
            continue
        first = ranked[0][1]
        decision = v.lock_at(day, first["forecast"]["kickoff_utc"])
        sibling = any((base / d / f"{day}.json").exists() for d in SIBLING_DIRS if d != SET_DIR)
        if (cutoff < decision and not sibling) or not publish:
            body = _body(root, day, ranked, cutoff, policy)
            summary["status"] = "preview"
            summary["preview"] = {**body, "status": "provisional_preview", "official_frozen": False,
                                  "observed_at_utc": cutoff.isoformat(),
                                  "freezes_at_utc": decision.isoformat()}
            continue
        body = _body(root, day, ranked, cutoff, policy)
        predicted = observed()
        if any(v.utc(r["forecast"]["kickoff_utc"]) - predicted <= v.MIN_LEAD for r in ranked[0][1:3]):
            summary["status"] = "decision_expired_retry"
            continue
        record = {**body, "status": "frozen", "official_frozen": True, "prospective": True,
                  "cutoff_utc": cutoff.isoformat(), "predicted_at_utc": predicted.isoformat(),
                  "locked_by": ("joint_daily_lock" if sibling and cutoff < decision
                                else v.lock_reason(cutoff, first["forecast"]["kickoff_utc"]))}
        record = json.loads(json.dumps(record, allow_nan=False))  # canonical JSON before hashing
        record["record_sha256"] = v.digest(record)
        summary["status"] = "frozen" if v._once(path, record) else "already_frozen"
        summary["frozen"] = record
    return {"checked_at_utc": cutoff.isoformat(), "days": days, "bets": {"five": FIVE, "ten": TEN}}


def grade(lines, scores):
    """True/False/None for one bet; a miss is known once one leg is outside every line."""
    if None not in scores:
        return any([p["score1"], p["score2"]] == scores for p in lines)
    if (scores[0] is not None and scores[0] not in {p["score1"] for p in lines}) or (
            scores[1] is not None and scores[1] not in {p["score2"] for p in lines}):
        return False
    return None


def bet_money(bet, scores, hit):
    """Units won or lost staking 1 on every priced line at the best bookmaker."""
    priced = [x for x in ((bet.get("money") or {}).get("lines") or []) if "best_price" in x]
    if not priced or hit is None:
        return None
    back = sum(x["best_price"] for x in priced if [x["score1"], x["score2"]] == scores) if hit else 0.0
    return {"staked": len(priced), "returned": round(back, 2), "profit": round(back - len(priced), 2)}


def _summary(rows, name):
    verified = [r for r in rows if r["status"] == "verified"]
    hits = sum(r[name]["hit"] for r in verified)
    weeks = defaultdict(lambda: {"wins": 0, "losses": 0})
    for r in verified:
        year, week, _ = datetime.fromisoformat(r["day"]).isocalendar()
        weeks[f"{year}-W{week:02d}"]["wins" if r[name]["hit"] else "losses"] += 1
    money = [r[name]["money"] for r in verified if r[name]["money"]]
    return {"verified_sets": len(verified), "hits": hits,
            "hit_rate": hits / len(verified) if verified else None,
            "expected_hits_from_model": sum(r[name]["estimated_coverage"] for r in verified),
            "wilson_95": wilson(hits, len(verified)),
            "weekly": [{"week": k, **val, "within_limit": val["losses"] <= MAX_WEEKLY_LOSSES}
                       for k, val in sorted(weeks.items())],
            "money": {"sets": len(money), "staked": sum(m["staked"] for m in money),
                      "returned": round(sum(m["returned"] for m in money), 2),
                      "profit": round(sum(m["profit"] for m in money), 2)}}


def _validate_lines(bet, count):
    picks = {(line["score1"], line["score2"]) for line in bet["lines"]}
    probabilities = [line["joint_probability"] for line in bet["lines"]]
    if (len(bet["lines"]) != count or len(picks) != count
            or any(not SCORE_LABEL.fullmatch(score) for pick in picks for score in pick)
            or not all(type(p) in (int, float) and 0 < p <= 1 for p in probabilities)
            or not 0 < bet["estimated_coverage"] <= 1
            or not math.isclose(bet["estimated_coverage"], sum(probabilities))):
        raise ValueError("invalid_bet")


def _validate_record(rec, day):
    v = _v()
    body = {key: value for key, value in rec.items() if key != "record_sha256"}
    if (v.digest(body) != rec["record_sha256"] or rec["sydney_date"] != day
            or rec["mode"] != MODE or rec["status"] != "frozen"
            or rec["official_frozen"] is not True or rec["prospective"] is not True):
        raise ValueError("record_integrity")
    legs = rec["fixtures"]
    if (len(legs) != 2 or len({str(leg["fixture_id"]) for leg in legs}) != 2
            or any(leg["provider"] != "API-Football" or v.sydney_day(leg["kickoff_utc"]) != day
                   for leg in legs)):
        raise ValueError("fixture_identity")
    cutoff = v.utc(rec["cutoff_utc"])
    predicted = v.utc(rec["predicted_at_utc"])
    if not cutoff <= predicted < min(v.utc(leg["kickoff_utc"]) for leg in legs):
        raise ValueError("not_pre_kickoff")
    for name, count in (("five", FIVE), ("ten", TEN)):
        bet = rec[name]
        if bet["line_count"] != count:
            raise ValueError("invalid_bet")
        _validate_lines(bet, count)
    if rec["five"]["lines"] != rec["ten"]["lines"][:FIVE]:
        raise ValueError("bets_do_not_match")
    return predicted


def _target_review(rows):
    """Follow the first 100 eligible automatic sets, keeping pending sets in place."""
    eligible = sorted(
        (r for r in rows if r["target_eligible"] and r["status"] != "void"),
        key=lambda r: (r["predicted_at_utc"], r["day"]),
    )
    cohort, used_fixtures = [], set()
    for row in eligible:
        fixtures = {str(leg["fixture_id"]) for leg in row["fixtures"]}
        if used_fixtures.intersection(fixtures):
            continue
        cohort.append(row)
        used_fixtures.update(fixtures)
        if len(cohort) == REVIEW_SIZE:
            break
    verified = [r for r in cohort if r["status"] == "verified"]
    hits = sum(r["five"]["hit"] for r in verified)
    complete = len(verified) == REVIEW_SIZE
    met = complete and hits >= REVIEW_TARGET_HITS
    status = "collecting"
    if complete:
        status = "met" if met else "below_target"
    elif len(cohort) == REVIEW_SIZE:
        status = "waiting_for_verification"
    return {"cohort_size": REVIEW_SIZE, "target_hits": REVIEW_TARGET_HITS,
            "issued": len(cohort), "verified": len(verified), "hits": hits,
            "hit_rate": hits / len(verified) if verified else None,
            "wilson_95": wilson(hits, len(verified)),
            "complete": complete, "met": met, "status": status}


def _challenger_row(rec, scores, verified):
    challenger = rec.get("bookmaker_challenger")
    if not isinstance(challenger, dict) or challenger.get("method") != bookmaker_challenger.METHOD:
        return None
    try:
        _validate_lines(challenger, FIVE)
    except _v().BAD:
        return None
    return {"hit": grade(challenger["lines"], scores) if verified else None}


def evaluate(*, root=None, now=None):
    v = _v()
    root = Path(root or v.ROOT)
    cutoff = v.utc(now or datetime.now(timezone.utc))
    finals = v._results(root)
    rows, invalid = [], 0
    for path in sorted((root / v.OUT_NAME / SET_DIR).glob("*.json")):
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
            predicted = _validate_record(rec, path.stem)
            if predicted > cutoff:
                continue
            scores = []
            for leg in rec["fixtures"]:
                goals = v._final(leg, finals.get(("API-Football", str(leg["fixture_id"]))), cutoff)
                scores.append(f"{goals[0]}-{goals[1]}" if goals else None)
            void = any(v._world().is_void(root, leg["fixture_id"], kickoff=leg["kickoff_utc"], as_of=cutoff)
                       for leg in rec["fixtures"])
            row = {"day": path.stem, "predicted_at_utc": predicted.isoformat(),
                   "target_eligible": all(_has_bookmaker_depth(leg) for leg in rec["fixtures"]),
                   "fixtures": [{k: f.get(k) for k in (
                "fixture_id", "home_team", "away_team", "kickoff_utc", "competition")} for f in rec["fixtures"]],
                "actual_scores": scores}
            for name in BETS:
                bet = rec[name]
                hit = None if void else grade(bet["lines"], scores)
                row[name] = {"hit": hit, "estimated_coverage": bet["estimated_coverage"],
                             "lines": [f"{p['score1']} & {p['score2']}" for p in bet["lines"]],
                             "money": bet_money(bet, scores, hit)}
            row["status"] = "void" if void else ("pending" if None in scores else "verified")
            if row["status"] == "verified":
                row["five_attribution"] = score_attribution(rec["five"]["lines"], scores)
            challenger = _challenger_row(rec, scores, row["status"] == "verified")
            if challenger is not None:
                row["bookmaker_challenger"] = challenger
            rows.append(row)
        except v.BAD:
            invalid += 1
    shadow = [row for row in rows if "bookmaker_challenger" in row and row["status"] != "void"]
    matched = bookmaker_challenger.summarize(
        (row["five"]["hit"], row["bookmaker_challenger"]["hit"]) for row in shadow
        if row["status"] == "verified"
    )
    return {"mode": MODE, "rows": rows, "five": _summary(rows, "five"), "ten": _summary(rows, "ten"),
            "max_weekly_losses": MAX_WEEKLY_LOSSES,
            "pending_sets": sum(r["status"] == "pending" for r in rows),
            "void_sets": sum(r["status"] == "void" for r in rows), "invalid_records": invalid,
            "target_review": _target_review(rows),
            "bookmaker_challenger": {**matched, "frozen_sets": len(shadow)}}
