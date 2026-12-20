"""Were both matches' line-ups known at one common instant? Prospective, versioned apart.

For every official pair that locks after the first live run of this version it writes once, at
60, 40 and 20 minutes before the EARLIER kickoff, what was known about both matches by that
instant: ``data/v47_pro_five/v55/snapshots/<day>_<minutes>.json``. Same-kickoff and staggered
pairs are counted apart: when the first match is an hour away, the second one's line-up can
still be hours off, and no later answer may be borrowed for it.

Makes no request and changes no prediction. Protocol: ``research/v55_lineup_timing_protocol.json``.
"""
from datetime import datetime, timedelta, timezone
import hashlib
from pathlib import Path

import v47_pro_five as V
import v51_sources as S
import v55_collection as C

VERSION = "v55-lineup-timing-v1"
SUB = "v55"
PROTOCOL = Path(__file__).with_name("research") / "v55_lineup_timing_protocol.json"
SNAPSHOTS = (60, 40, 20)
GRACE = timedelta(minutes=10)
REVIEW_DAY = "2027-03-13"


def base(root):
    return Path(root) / V.OUT_NAME / SUB


def _sha(path):
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def _once(path, body):
    body = {**body, "protocol_sha256": _sha(PROTOCOL)}
    body["record_sha256"] = V.digest(body)
    return V._once(Path(path), body)


def intact(rec):
    return isinstance(rec, dict) and V.digest({k: v for k, v in rec.items() if k != "record_sha256"}) == rec.get("record_sha256")


def registered_from(root, now=None):
    """Instant of the first live run; written once. Earlier locks never enter the test."""
    path = base(root) / "registration.json"
    rec = S._read(path)
    if rec is None and now is not None:
        _once(path, {"version": VERSION, "registered_at_utc": V.utc(now).isoformat()})
        rec = S._read(path)
    return V.utc(rec["registered_at_utc"]) if rec else None


def first_kickoff(rec):
    return min(V.utc(f["kickoff_utc"]) for f in rec["fixtures"])


def snapshot(root, rec, minutes, at, now):
    kind, gap = C.pair_kind(rec)
    legs = []
    for leg in rec["fixtures"]:
        body = C.leg_report(root, leg, at)
        body["minutes_to_own_kickoff"] = S._minutes(V.utc(leg["kickoff_utc"]) - at)
        body["lineups"].pop("published_later", None)        # nothing from after the instant
        legs.append(body)
    return {"version": VERSION, "status": "frozen", "official": False, "sydney_date": rec["sydney_date"],
            "minutes_before_first_kickoff": minutes, "cutoff_utc": V.utc(at).isoformat(),
            "written_at_utc": V.utc(now).isoformat(), "official_record_sha256": rec["record_sha256"],
            "kind": kind, "gap_minutes": gap, "legs": legs, "both_lineups": all(x["lineups"]["found"] for x in legs)}


def freeze(root, now=None):
    """Write each snapshot that is due; a run after the grace keeps the missed one and why."""
    now = V.utc(now or datetime.now(timezone.utc))
    start, done = registered_from(root, now), []
    for day, rec in C.official_records(root).items():
        if V.utc(rec["decision_cutoff_utc"]) <= start:
            continue
        for minutes in SNAPSHOTS:
            path = base(root) / "snapshots" / f"{day}_{minutes}.json"
            at = first_kickoff(rec) - timedelta(minutes=minutes)
            if path.exists() or now < at:
                continue
            if now <= at + GRACE:
                body = snapshot(root, rec, minutes, at, now)
            else:
                kind, gap = C.pair_kind(rec)
                body = {"version": VERSION, "status": "missed", "official": False, "sydney_date": day,
                        "minutes_before_first_kickoff": minutes, "cutoff_utc": at.isoformat(),
                        "written_at_utc": now.isoformat(), "official_record_sha256": rec["record_sha256"],
                        "kind": kind, "gap_minutes": gap, "reason": "no_run_within_10_minutes",
                        "late_by_minutes": S._minutes(now - at)}
            done.append((day, minutes, body["status"] if _once(path, body) else "exists"))
    return done


def accuracy(root, days, now):
    """Five-line hits, predicted coverage and calibration of the official pairs of ``days``.
    Sealed until the review day; missing and unsettled days stay in the count."""
    if V.sydney_day(now) < REVIEW_DAY:
        return {"status": "sealed", "opens": REVIEW_DAY}
    import v52_live as live
    rows = {r["day"]: r for r in live.grade_doubles(root, now)[0]}
    done = [rows[d] for d in days if d in rows and rows[d]["status"] == "verified"]
    hits = sum(bool(r["five"]["hit"]) for r in done)
    expected = sum(float(r["five"]["estimated_coverage"]) for r in done)
    return {"status": "open", "days": len(days), "settled": len(done), "missing_or_unsettled": len(days) - len(done),
            "five_line_hits": hits, "predicted_hits": round(expected, 3),
            "mean_predicted_coverage": round(expected / len(done), 5) if done else None,
            "hit_rate": round(hits / len(done), 5) if done else None,
            "calibration_gap": round((hits - expected) / len(done), 5) if done else None}


def report(root, now=None):
    """Prospective counts only. Historical days are in ``v55_collection.historical``."""
    now = V.utc(now or datetime.now(timezone.utc))
    start = registered_from(root)
    out = {"kind": "prospective", "version": VERSION, "registered_at_utc": start.isoformat() if start else None,
           "review_day": REVIEW_DAY, "snapshots": {}, "invalid_records": 0}
    if start is None:
        return {**out, "status": "not_started"}
    records = {d: r for d, r in C.official_records(root).items() if V.utc(r["decision_cutoff_utc"]) > start}
    days = {}
    for path in sorted((base(root) / "snapshots").glob("*.json")):
        rec = S._read(path)
        if not intact(rec) or (records.get(rec["sydney_date"]) or {}).get("record_sha256") != rec["official_record_sha256"]:
            out["invalid_records"] += 1
            continue
        days.setdefault(rec["minutes_before_first_kickoff"], []).append(rec)
    for minutes in SNAPSHOTS:
        rows = days.get(minutes) or []
        item = out["snapshots"][str(minutes)] = {"written": len(rows), "missed": sum(r["status"] == "missed" for r in rows)}
        for kind in ("same_kickoff", "staggered"):
            mine = [r for r in rows if r["kind"] == kind and r["status"] == "frozen"]
            reasons = {}
            for r in mine:
                for leg in r["legs"]:
                    why = leg["lineups"]["source"] or leg["lineups"]["reason"]
                    reasons[why] = reasons.get(why, 0) + 1
            item[kind] = {"days": len(mine), "both_lineups": sum(r["both_lineups"] for r in mine),
                          "legs_with_lineups": sum(x["lineups"]["found"] for r in mine for x in r["legs"]),
                          "missed": sum(r["kind"] == kind and r["status"] == "missed" for r in rows),
                          "why": dict(sorted(reasons.items())),
                          "all_four_teams_with_measured_xg": sum(all(
                              t["measured_xg"] for x in r["legs"] for t in x["measured_xg"].values()) for r in mine)}
    first = min((V.sydney_day(start), *records), default=None)
    last = V.sydney_day(now)
    have, day = set(records), datetime.fromisoformat(first)
    want = []
    while day.date().isoformat() <= last:
        want.append(day.date().isoformat())
        day += timedelta(days=1)
    out["official_days"] = len(have)
    out["days_without_an_official_pair"] = [d for d in want if d not in have and d != last]
    out["accuracy"] = {kind: accuracy(root, [d for d, r in records.items() if C.pair_kind(r)[0] == kind], now)
                       for kind in ("same_kickoff", "staggered")}
    return {**out, "status": "running"}
