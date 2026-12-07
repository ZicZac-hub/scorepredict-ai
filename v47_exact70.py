"""V47-X Exact-Score Double 70: as many exact-score lines as needed for a 70% chance.

Why this exists: the owner wants an exact-score *double* (two matches) that
hits at least 70% of days. Five lines cannot do that (about 6-13%). The only
way is more lines, so this mode picks, each Sydney day, the pair of matches
that needs the FEWEST exact-score combinations to reach a 70% estimated
chance, using the same calibrated V47 exact-score probabilities.

Measured on 1,451 settled, bookmaker-priced fixtures (19 Sydney days, prices as
they stood 20 minutes before kickoff):
  * lines needed per day: median 83 (68-109)
  * days won: 17 of 19 (89%) against 70% estimated
  * average return per 1 staked at median bookmaker prices: 0.88 (a loss)
The hit rate is real but the bookmakers' margin means it still lost money in
that test. 19 days is a small sample.

Same inputs, post-lineup re-pricing and joint daily lock as the other V47
sets (all of a day's sets are final 20 minutes before the first picked match).
Write-once, graded on 90-minute finals. It never changes the other sets.
"""
from collections import defaultdict
from datetime import datetime, timezone
from itertools import combinations
import json
import os
from pathlib import Path

from five_double_accuracy import wilson

SET_DIR = "exact70_sets"
MODE = "exact_double_70"
DEFAULT_TARGET = 0.70
DEFAULT_MAX_LINES = 120
MAX_WEEKLY_LOSSES = 2
SIBLING_DIRS = ("sets", "result_sets", "pair_sets", SET_DIR)


def _v():
    import v47_pro_five
    return v47_pro_five


def _env_float(name, default, lo, hi, environ=None):
    env = os.environ if environ is None else environ
    try:
        value = float(env.get(name) or default)
    except (TypeError, ValueError):
        value = default
    return min(max(value, lo), hi)


def target(environ=None):
    return _env_float("V47X_TARGET", DEFAULT_TARGET, 0.05, 0.99, environ)


def max_lines(environ=None):
    return int(_env_float("V47X_MAX_LINES", DEFAULT_MAX_LINES, 5, 400, environ))


def _label(score):
    return f"{score[0]}-{score[1]}"


def lines_to_target(first, second, goal, cap):
    """Fewest joint exact-score lines whose total chance reaches ``goal``.

    Under independence the most likely joint lines are drawn from each leg's
    ``cap`` most likely scores, so this is exact. Returns (lines, coverage);
    lines is None when ``cap`` lines are not enough.
    """
    a = sorted(first.items(), key=lambda x: (-x[1], x[0]))[:cap]
    b = sorted(second.items(), key=lambda x: (-x[1], x[0]))[:cap]
    joint = sorted(((pa * pb, sa, sb, pa, pb) for sa, pa in a for sb, pb in b),
                   key=lambda r: (-r[0], r[1], r[2]))
    rows, total = [], 0.0
    for p, sa, sb, pa, pb in joint:
        if len(rows) >= cap:
            return None, total
        rows.append({"score1": _label(sa), "score2": _label(sb), "first_probability": pa,
                     "second_probability": pb, "joint_probability": p})
        total += p
        if total >= goal:
            return rows, total
    return None, total


def grouped(lines):
    """Lines grouped by the first match's score, for easy placing."""
    groups = {}
    for line in lines:
        g = groups.setdefault(line["score1"], {"score1": line["score1"], "scores2": [], "chance": 0.0})
        g["scores2"].append(line["score2"])
        g["chance"] += line["joint_probability"]
    return sorted(groups.values(), key=lambda g: -g["chance"])


def rank_pairs(rows, goal=None, cap=None):
    """Same-day pairs ranked by fewest lines to reach the target, then highest chance."""
    v = _v()
    goal = target() if goal is None else goal
    cap = max_lines() if cap is None else cap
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
        lines, coverage = lines_to_target(first["probs"], second["probs"], goal, cap)
        if lines is None:
            continue
        ranked.append((len(lines), -coverage, str(first["forecast"]["fixture_id"]),
                       str(second["forecast"]["fixture_id"]), first, second, lines, coverage))
    ranked.sort(key=lambda r: r[:4])
    return [(r[7], r[4], r[5], r[6]) for r in ranked]


def day_locked_elsewhere(out, day, own):
    return any((out / d / f"{day}.json").exists() for d in SIBLING_DIRS if d != own)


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
    goal, cap = target(), max_lines()
    days = {}
    for day, day_rows in sorted(by_day.items()):
        summary = {"fixtures": len(day_rows)}
        days[day] = summary
        path = out / f"{day}.json"
        if path.exists():
            summary["status"] = "already_frozen"
            continue
        live = [r for r in day_rows if v.utc(r["forecast"]["kickoff_utc"]) - cutoff > v.MIN_LEAD]
        ranked = rank_pairs(live, goal, cap)
        summary["eligible_pairs"] = len(ranked)
        if not ranked:
            summary["status"] = ("no_pair_reaches_target"
                                 if sum(bool(r["market"]) for r in live) >= 2 else "waiting_for_bookmaker_prices")
            continue
        coverage, first, second, lines = ranked[0]
        decision = v.utc(first["forecast"]["kickoff_utc"]) - v.DECISION_LEAD
        legs = []
        for row in (first, second):
            leg = v._leg(row)
            leg.pop("calibrated_grid", None)
            legs.append(leg)
        body = {"version": v.VERSION + "-exact70", "mode": MODE, "sydney_date": day,
                "fixtures": legs, "lines": lines, "line_count": len(lines),
                "groups": grouped(lines), "estimated_coverage": coverage, "target": goal,
                "max_lines": cap, "eligible_pairs": len(ranked)}
        sibling = day_locked_elsewhere(base, day, SET_DIR)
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
    return {"checked_at_utc": cutoff.isoformat(), "days": days, "target": goal, "max_lines": cap}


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
            # A miss is known as soon as one finished leg is outside every line.
            hit = None
            if not void:
                if None not in scores:
                    hit = any([p["score1"], p["score2"]] == scores for p in rec["lines"])
                elif scores[0] is not None and scores[0] not in {p["score1"] for p in rec["lines"]}:
                    hit = False
                elif scores[1] is not None and scores[1] not in {p["score2"] for p in rec["lines"]}:
                    hit = False
            rows.append({"day": path.stem, "fixtures": [{k: f.get(k) for k in (
                "fixture_id", "home_team", "away_team", "kickoff_utc", "competition")} for f in rec["fixtures"]],
                "line_count": rec["line_count"], "estimated_coverage": rec["estimated_coverage"],
                "actual_scores": scores, "hit": hit,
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
    return {"mode": MODE, "rows": rows, "verified_sets": len(verified), "hits": hits,
            "weekly": weekly, "max_weekly_losses": MAX_WEEKLY_LOSSES,
            "pending_sets": sum(r["status"] == "pending" for r in rows),
            "void_sets": sum(r["status"] == "void" for r in rows), "invalid_records": invalid,
            "hit_rate": hits / len(verified) if verified else None,
            "expected_hits_from_model": sum(r["estimated_coverage"] for r in verified),
            "wilson_95": wilson(hits, len(verified)), "target": target()}


def backtest(rows, goal=None, cap=None):
    """Best pair per Sydney day on settled rows built by v47_backtest (key 'v47')."""
    v = _v()
    goal = target() if goal is None else goal
    cap = max_lines() if cap is None else cap
    by_day = defaultdict(list)
    for r in rows:
        by_day[r["day"]].append(r)
    days = []
    for day, items in sorted(by_day.items()):
        best = None
        for a, b in combinations(items, 2):
            if not v._distinct(a, b):
                continue
            lines, cov = lines_to_target(a["v47"], b["v47"], goal, cap)
            if lines is None:
                continue
            key = (len(lines), -cov)
            if best is None or key < best[0]:
                act = [_label(a["actual"]), _label(b["actual"])]
                best = (key, cov, len(lines), any([p["score1"], p["score2"]] == act for p in lines))
        if best:
            days.append(best[1:])
    if not days:
        return None
    hits = sum(h for _, _, h in days)
    counts = sorted(n for _, n, _ in days)
    return {"target": goal, "max_lines": cap, "days": len(days), "hits": hits,
            "hit_rate": round(hits / len(days), 4), "wilson_95": wilson(hits, len(days)),
            "mean_estimated": round(sum(c for c, _, _ in days) / len(days), 4),
            "median_lines": counts[len(counts) // 2], "min_lines": counts[0], "max_lines_used": counts[-1]}
