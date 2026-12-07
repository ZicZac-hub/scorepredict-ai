"""V48 daily pair: ONE pair a day, two exact-score bets, money check, deep research.

The owner's format (7 Dec 2026): two bets on the same pair.

* **Bet 1 · Five:** the five most likely exact-score doubles.
* **Bet 2 · Ten:** the same five plus the next five (the ten most likely
  doubles). If one of the top five comes in, both bets win.

* Pair: of all same-day senior league games with real bookmaker prices, the
  two matches whose five most likely joint scorelines carry the highest
  chance (the Five is the main bet).
* Money check: each line's real double price at the best single bookmaker and
  the median bookmaker, payouts and expected return, per bet.
* Research dossier: price movement, bookmaker agreement, league record, both
  teams' recent results, and, when collected, up to three seasons of each
  team's matches (100+ games), a history-only score model checked against the
  bookmakers' lines, head-to-head and injuries. No numerical weight.

Measured on 2,294 settled, priced games (19 Sydney days, prices 20 minutes
before kickoff, ``python v48_value_research.py``): the best pair of each day
won the Five on 2 of 19 days (prices said 12%) and the Ten on 3 of 19 (prices
said 21%); at the best bookmaker they returned 0.59 and 0.53 per unit staked.
Over the 30 best pairs of each day the Ten won 19.1% (prices said 18.2%).
Neither can reach 70%.

Same write-once, joint-daily-lock and 90-minute grading rules as the other
V47 sets. It never changes them.
"""
from collections import defaultdict
from datetime import datetime, timezone
from itertools import combinations
import json
from pathlib import Path

from five_double_accuracy import wilson

SET_DIR = "pair_sets"
MODE = "daily_five_plus_ten"
FIVE = 5
TEN = 10            # Bet 2 = Bet 1's five + the next five
LINES = TEN
MAX_WEEKLY_LOSSES = 2
SIBLING_DIRS = ("sets", "result_sets", "exact70_sets", SET_DIR)
CUSTOM_DIR = "custom_sets"   # one-off sets the owner asked for (e.g. 7 Dec 2026)
BETS = ("five", "ten")


def _v():
    import v47_pro_five
    return v47_pro_five


def rank_pairs(rows):
    """Same-day senior league pairs ranked by the chance of their five best lines.

    Returns (five-line chance, first leg, second leg, five most likely lines).
    """
    v = _v()
    ranked = []
    for a, b in combinations(rows, 2):
        if not (a["market"] and b["market"] and v._distinct(a, b)):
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


def _body(root, day, ranked, cutoff):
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
    return {"version": v.VERSION + "-daily-pair", "mode": MODE, "sydney_date": day,
            "fixtures": legs, "five": bets["five"], "ten": bets["ten"],
            "eligible_pairs": len(ranked), "dossier": dossier, "dossier_weight": 0.0}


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
        ranked = rank_pairs(live)
        summary["eligible_pairs"] = len(ranked)
        if not ranked:
            summary["status"] = ("no_valid_pair" if sum(bool(r["market"]) for r in live) >= 2
                                 else "waiting_for_bookmaker_prices")
            continue
        first = ranked[0][1]
        decision = v.utc(first["forecast"]["kickoff_utc"]) - v.DECISION_LEAD
        sibling = any((base / d / f"{day}.json").exists() for d in SIBLING_DIRS if d != SET_DIR)
        if (cutoff < decision and not sibling) or not publish:
            body = _body(root, day, ranked, cutoff)
            summary["status"] = "preview"
            summary["preview"] = {**body, "status": "provisional_preview", "official_frozen": False,
                                  "observed_at_utc": cutoff.isoformat(),
                                  "freezes_at_utc": decision.isoformat()}
            continue
        predicted = observed()
        if any(v.utc(r["forecast"]["kickoff_utc"]) - predicted <= v.MIN_LEAD for r in ranked[0][1:3]):
            summary["status"] = "decision_expired_retry"
            continue
        body = _body(root, day, ranked, cutoff)
        record = {**body, "status": "frozen", "official_frozen": True, "prospective": True,
                  "cutoff_utc": cutoff.isoformat(), "predicted_at_utc": predicted.isoformat(),
                  "locked_by": "joint_daily_lock" if sibling and cutoff < decision else "own_first_kickoff"}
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
    verified = [r for r in rows if r[name]["hit"] is not None]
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
            scores = []
            for leg in rec["fixtures"]:
                goals = v._final(leg, finals.get(("API-Football", leg["fixture_id"])), cutoff)
                scores.append(f"{goals[0]}-{goals[1]}" if goals else None)
            void = any(v._world().is_void(root, leg["fixture_id"]) for leg in rec["fixtures"])
            row = {"day": path.stem, "fixtures": [{k: f.get(k) for k in (
                "fixture_id", "home_team", "away_team", "kickoff_utc", "competition")} for f in rec["fixtures"]],
                "actual_scores": scores}
            for name in BETS:
                bet = rec[name]
                hit = None if void else grade(bet["lines"], scores)
                row[name] = {"hit": hit, "estimated_coverage": bet["estimated_coverage"],
                             "lines": [f"{p['score1']} & {p['score2']}" for p in bet["lines"]],
                             "money": bet_money(bet, scores, hit)}
            row["status"] = "void" if void else (
                "verified" if all(row[n]["hit"] is not None for n in BETS) else "pending")
            rows.append(row)
        except v.BAD:
            invalid += 1
    return {"mode": MODE, "rows": rows, "five": _summary(rows, "five"), "ten": _summary(rows, "ten"),
            "max_weekly_losses": MAX_WEEKLY_LOSSES,
            "pending_sets": sum(r["status"] == "pending" for r in rows),
            "void_sets": sum(r["status"] == "void" for r in rows), "invalid_records": invalid,
            "target_70_percent_possible": False}
