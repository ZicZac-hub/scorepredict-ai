"""V48 Daily Ten: ONE pair a day, at most ten exact-score doubles, with a money check.

The owner's format: one two-match exact-score double a day, no more than ten
doubles, everything final before the first picked match starts.

* Pair: of all same-day senior league games with real bookmaker prices, the
  two matches whose ten most likely joint scorelines carry the highest chance.
* Lines: the five most likely joint scorelines (the core five, identical to the
  exact five for that pair) plus the next five.
* Money check: each line's real double price at the best single bookmaker and
  the median bookmaker, the payout if it wins and the expected return per
  unit, all from prices published before the lock.
* Research dossier: price movement, the league's track record, both teams'
  recent finals and, when collected, form, head-to-head and injuries.
  The dossier is for the owner's judgement and carries no numerical weight.

Measured on 2,294 settled, priced games (19 Sydney days, prices 20 minutes
before kickoff, ``python v48_value_research.py``): the best pair of each day
won 4 of 19 days with ten lines (21%; the prices said 20.8%). The 30 best
pairs of each day won 18.4% (estimated 18.3%). At real bookmaker prices the
ten lines returned 0.67 per unit staked at the best bookmaker and 0.57 at the
median bookmaker. Ten exact-score lines cannot reach 70%.

Same write-once, joint-daily-lock and 90-minute grading rules as the other
V47 sets. It never changes them.
"""
from collections import defaultdict
from datetime import datetime, timezone
from itertools import combinations
import json
from pathlib import Path

from five_double_accuracy import wilson

SET_DIR = "ten_sets"
MODE = "daily_ten_exact"
LINES = 10
CORE = 5
MAX_WEEKLY_LOSSES = 2
SIBLING_DIRS = ("sets", "result_sets", "exact70_sets", SET_DIR)
CUSTOM_DIR = "custom_sets"   # one-off sets the owner asked for (e.g. 7 Dec 2026)


def _v():
    import v47_pro_five
    return v47_pro_five


def rank_pairs(rows, k=LINES):
    """Same-day senior league pairs ranked by the chance of their top-k lines."""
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
        lines, coverage = v.optimal_five(first["probs"], second["probs"], k=k)
        ranked.append((coverage, first, second, lines))
    ranked.sort(key=lambda r: (-r[0], str(r[1]["forecast"]["fixture_id"]),
                               str(r[2]["forecast"]["fixture_id"])))
    return ranked


def best_pairs(rows, now, n=1):
    """The day's leading pairs that can still be locked (for re-pricing and research)."""
    v = _v()
    by_day = defaultdict(list)
    for r in rows:
        if v.utc(r["forecast"]["kickoff_utc"]) - v.utc(now) > v.MIN_LEAD:
            by_day[v.sydney_day(r["forecast"]["kickoff_utc"])].append(r)
    return {day: rank_pairs(items)[:n] for day, items in by_day.items()}


def _body(root, day, ranked, cutoff):
    import v48_dossier
    import v48_money
    v = _v()
    coverage, first, second, lines = ranked[0]
    legs = []
    for row in (first, second):
        leg = v._leg(row)
        leg.pop("calibrated_grid", None)
        legs.append(leg)
    for i, line in enumerate(lines):
        line["core"] = i < CORE
    # Optional extras: a failure here must never block the pick itself.
    try:
        money = v48_money.exact_money(root, legs, lines, cutoff)
    except Exception:  # noqa: BLE001
        money = None
    try:
        dossier = v48_dossier.build(root, legs, cutoff)
    except Exception:  # noqa: BLE001
        dossier = None
    return {"version": v.VERSION + "-daily-ten", "mode": MODE, "sydney_date": day,
            "fixtures": legs, "lines": lines, "line_count": len(lines),
            "estimated_coverage": coverage,
            "core_coverage": sum(x["joint_probability"] for x in lines[:CORE]),
            "eligible_pairs": len(ranked), "money": money, "dossier": dossier,
            "dossier_weight": 0.0}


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
    return {"checked_at_utc": cutoff.isoformat(), "days": days, "lines": LINES}


def _money_result(rec, scores, hit):
    """Units won or lost staking 1 on every priced line at the best bookmaker."""
    money = rec.get("money") or {}
    priced = [x for x in money.get("lines") or [] if "best_price" in x]
    if not priced or hit is None:
        return None
    back = sum(x["best_price"] for x in priced if [x["score1"], x["score2"]] == scores) if hit else 0.0
    return {"staked": len(priced), "returned": round(back, 2), "profit": round(back - len(priced), 2)}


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
            hit = core_hit = None
            if not void:
                if None not in scores:
                    hit = any([p["score1"], p["score2"]] == scores for p in rec["lines"])
                    core_hit = any([p["score1"], p["score2"]] == scores for p in rec["lines"][:CORE])
                elif (scores[0] is not None and scores[0] not in {p["score1"] for p in rec["lines"]}) or (
                        scores[1] is not None and scores[1] not in {p["score2"] for p in rec["lines"]}):
                    hit = core_hit = False  # a miss is known as soon as one leg is outside every line
            rows.append({"day": path.stem, "fixtures": [{k: f.get(k) for k in (
                "fixture_id", "home_team", "away_team", "kickoff_utc", "competition")} for f in rec["fixtures"]],
                "line_count": rec["line_count"], "estimated_coverage": rec["estimated_coverage"],
                "lines": [f"{p['score1']} & {p['score2']}" for p in rec["lines"]],
                "actual_scores": scores, "hit": hit, "core_hit": core_hit,
                "money": _money_result(rec, scores, hit),
                "status": "void" if void else ("verified" if hit is not None else "pending")})
        except v.BAD:
            invalid += 1
    verified = [r for r in rows if r["hit"] is not None]
    hits = sum(r["hit"] for r in verified)
    weeks = defaultdict(lambda: {"wins": 0, "losses": 0})
    for r in verified:
        year, week, _ = datetime.fromisoformat(r["day"]).isocalendar()
        weeks[f"{year}-W{week:02d}"]["wins" if r["hit"] else "losses"] += 1
    weekly = [{"week": k, **val, "within_limit": val["losses"] <= MAX_WEEKLY_LOSSES}
              for k, val in sorted(weeks.items())]
    money = [r["money"] for r in verified if r["money"]]
    return {"mode": MODE, "rows": rows, "verified_sets": len(verified), "hits": hits,
            "core_hits": sum(bool(r["core_hit"]) for r in verified),
            "weekly": weekly, "max_weekly_losses": MAX_WEEKLY_LOSSES,
            "pending_sets": sum(r["status"] == "pending" for r in rows),
            "void_sets": sum(r["status"] == "void" for r in rows), "invalid_records": invalid,
            "hit_rate": hits / len(verified) if verified else None,
            "expected_hits_from_model": sum(r["estimated_coverage"] for r in verified),
            "wilson_95": wilson(hits, len(verified)),
            "money": {"sets": len(money), "staked": sum(m["staked"] for m in money),
                      "returned": round(sum(m["returned"] for m in money), 2),
                      "profit": round(sum(m["profit"] for m in money), 2)},
            "target_70_percent_possible": False}
