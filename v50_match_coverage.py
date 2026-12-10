"""Write-once, fixture-level forecasts using the latest match engine."""
import math
from pathlib import Path
from datetime import datetime, timezone
import json

DIR = "v50_match_sets"


def approved_grid(row, view, big):
    """Validate latest-method output; no unsupported fixtures or synthetic scores."""
    if not row.get("probs"):
        return None
    home, away, _ = big._factors(view, row)
    probs = big.smoothed(row) if (home, away) == (1.0, 1.0) else big.adjusted(row["probs"], home, away)
    if not probs or any(not math.isfinite(p) or p < 0 for p in probs.values()):
        return None
    if abs(sum(probs.values()) - 1) > 1e-6:
        return None
    return probs


def freeze(root, rows, cutoff, observed, v, big):
    """Save eligible new fixtures once, strictly before kickoff. No provider calls."""
    base = Path(root) / v.OUT_NAME
    views = {}
    count = 0
    for row in rows:
        try:
            f = row["forecast"]
            fid = str(f["fixture_id"])
            if not fid.isdigit():
                continue
            path = base / DIR / (fid + ".json")
            if path.exists():
                continue
            ko = v.utc(f["kickoff_utc"])
            if ko - cutoff <= v.MIN_LEAD or v.utc(f["captured_at_utc"]) > cutoff:
                continue
            day = v.sydney_day(ko)
            if day not in views:
                views[day] = big.analyst(root, day, cutoff)
            probs = approved_grid(row, views[day], big)
            if probs is None:
                continue
            leg = big._leg(row)
            home, draw, away = big.win_chances(probs)
            leg["v50_prediction"] = {
                "top_scores": [{"score": big._label(s), "probability": p}
                               for s, p in big._top(probs, 7)],
                "home_win": home, "draw": draw, "away_win": away}
            issued = observed()
            if ko - issued <= v.MIN_LEAD:
                continue
            record = {"version": big.VERSION, "sydney_date": day, "fixtures": [leg],
                      "predicted_at_utc": issued.isoformat(), "cutoff_utc": cutoff.isoformat(),
                      "approval": "validated_latest_grid", "prospective": True}
            record = json.loads(json.dumps(record, allow_nan=False))
            record["record_sha256"] = v.digest(record)
            count += bool(v._once(path, record))
        except v.BAD:
            continue
    return count


def records(root, cutoff, v, big):
    """Read only authenticated frozen predictions and independently graded finals."""
    root = Path(root)
    finals = v._results(root)
    for path in sorted((root / v.OUT_NAME / DIR).glob("*.json")):
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
            leg, = rec["fixtures"]
            if (v.digest({k: x for k, x in rec.items() if k != "record_sha256"}) != rec["record_sha256"]
                or rec["version"] != big.VERSION or rec["approval"] != "validated_latest_grid"
                or str(leg["fixture_id"]) != path.stem
                or not v.utc(rec["predicted_at_utc"]) <= cutoff
                or not v.utc(rec["predicted_at_utc"]) < v.utc(leg["kickoff_utc"])):
                continue
            score = big._score(root, leg, finals, cutoff)
            yield rec, {"games": [{"fixture_id": str(leg["fixture_id"]), "actual_score": score}]}
        except v.BAD:
            continue
