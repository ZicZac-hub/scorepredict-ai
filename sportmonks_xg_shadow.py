"""Independent Sportmonks historical xG adapter for the existing V22 blend.

Only authenticated, pre-kickoff packets with sufficient venue evidence can
produce a research candidate. Never substitute provider-specific team IDs
across sources, rewrite original predictions, or promote this model.
"""
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
import hashlib
import json
import math

import numpy as np
from sportmonks_xg_validation import validate_packet
from v10_prospective import ROOT as ORIGINAL_ROOT, read_latest, utc
from v22_evidence_models import combine_goal_evidence

ROOT = Path("data/sportmonks_xg")
VERSION = "sportmonks-v22-adapter-shadow-v1"


def digest(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True, separators=(",",":"),
                                     allow_nan=False).encode()).hexdigest()


def profile(packet, original, now):
    """Reuse the fixed V22 venue/overall and attack/concession shrinkage."""
    check = validate_packet(packet, [original])
    if not check["valid"]:
        return {"ready":False,"reason":check["reason"]}
    captured = utc(packet["captured_at_utc"])
    kickoff = utc(original["kickoff_utc"])
    if not captured <= now < kickoff or now-captured > timedelta(hours=24):
        return {"ready":False,"reason":"outside_fresh_pre_match_window"}
    samples = {}
    for side in ("home", "away"):
        team = str(packet["sportmonks_"+side+"_team_id"])
        sample = []
        for row in packet["historical_xg"]:
            h,a = str(row["home_team_id"]),str(row["away_team_id"])
            xh,xa = row["home_xg"],row["away_xg"]
            # Same conservative xG range as V22, not a winsorized substitute.
            if not (0 <= xh <= 8 and 0 <= xa <= 8):
                continue
            when = utc(row["kickoff_utc"])
            if team == h:
                sample.append((when,xh,xa,"home"))
            elif team == a:
                sample.append((when,xa,xh,"away"))
        sample.sort(key=lambda x:x[0], reverse=True)
        samples[side] = sample
    def weighted(rows):
        rows = rows[:12]
        weights = [math.exp(-.12*i) for i in range(len(rows))]
        total = sum(weights)
        return [sum(r[k]*w for r,w in zip(rows,weights))/total for k in (1,2)]
    values = {}
    counts = {}
    for side, sample in samples.items():
        venue = [row for row in sample if row[3] == side]
        counts[side] = {"overall":len(sample),"venue":len(venue)}
        if len(sample) < 6 or len(venue) < 3:
            return {"ready":False,"reason":"insufficient_six_overall_three_venue","counts":counts}
        values[side] = [.65*x+.35*y for x,y in zip(weighted(venue),weighted(sample))]
    home,away = values["home"],values["away"]
    return {"ready":True,"source":"Sportmonks","counts":counts,
            "expected_goal_indicators":[.5*(home[0]+away[1]),.5*(away[0]+home[1])]}


def candidate(packet, original, *, now):
    evidence = profile(packet,original,now)
    if not evidence["ready"]:
        return evidence
    grid = np.asarray(original["score_matrix"],dtype=float)
    if (grid.ndim != 2 or not grid.size or not np.isfinite(grid).all()
            or (grid < 0).any() or abs(grid.sum()-1)>1e-6):
        return {"ready":False,"reason":"invalid_original_probability_grid"}
    adjusted = combine_goal_evidence(grid,evidence,weight=.25)
    if not adjusted["ready"]:
        return {"ready":False,"reason":adjusted["reason"]}
    return {"ready":True,"profile":evidence,"baseline":grid.tolist(),
            "with_xg":adjusted["matrix"].tolist(),"weight":.25}


def run(*, root=ROOT, original_root=ORIGINAL_ROOT, now=None, clock=None):
    now = utc(now or datetime.now(timezone.utc))
    clock = clock or (lambda: datetime.now(timezone.utc))
    originals = read_latest(original_root)
    report = {"version":VERSION,"checked_at_utc":now.isoformat(),
              "research_only":True,"model_promoted":False,
              "originals_changed":False,"external_requests":0,
              "candidates":[],"rejections":{}}
    rejected = Counter()
    for path in sorted((Path(root)/"forecasts").glob("*.json")):
        try:
            packet = json.loads(path.read_text(encoding="utf-8"))
            key = ("API-Football",str(packet["api_football_fixture_id"]),"v8")
            original = originals.get(key)
            if original is None:
                rejected["missing_original"] += 1
                continue
            result = candidate(packet,original,now=now)
            if not result["ready"]:
                rejected[result["reason"]] += 1
                continue
            completed = max(now,utc(clock()))
            if completed >= utc(original["kickoff_utc"]):
                rejected["calculation_finished_after_kickoff"] += 1
                continue
            report["candidates"].append({
                "fixture_id":original["fixture_id"],"provider":original["provider"],
                "forecast_id":original["forecast_id"],
                "original_input_digest":original["input_digest"],
                "original_sha256":digest(original),"source_packet_sha256":digest(packet),
                "source_packet":path.name,"source_captured_at_utc":packet["captured_at_utc"],
                "kickoff_utc":original["kickoff_utc"],"issued_at_utc":completed.isoformat(),
                "comparison":result})
        except (OSError,ValueError,TypeError,KeyError,AttributeError,ArithmeticError):
            rejected["invalid_source_or_grid"] += 1
    report["rejections"] = dict(rejected)
    report["candidate_count"] = len(report["candidates"])
    return report


if __name__ == "__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
