"""Read-only counts of identity-bound pre-match injury observations.

An empty report does not certify player availability. No player names, provider
requests, player-impact weights, historical forecast edits or model promotion.
"""
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re

from forecast_ledger import _forecast
from v10_prospective import utc
from v21_provider_evidence import valid_snapshot

IDENTITY = ("provider", "fixture_id", "forecast_id", "input_digest",
            "home_team_id", "away_team_id", "kickoff_utc")


def evaluate(*, root=Path("data"), now=None):
    root = Path(root)
    clock = utc(now or datetime.now(timezone.utc))
    counts = Counter()
    fixtures, fresh, entries = set(), set(), set()
    source = root/"v21_sources"
    for path in sorted([*source.glob("*.json"), *(source/"versions").glob("*.json")]):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(record, dict) or "source_forecast" not in record:
                continue
            counts["source_packets_checked"] += 1
            ref = record["source_forecast"]
            snap = record["provider_snapshot"]
            fid, sha = str(ref["fixture_id"]), ref["forecast_id"]
            if (ref["provider"] != "API-Football" or not re.fullmatch(r"[1-9][0-9]*", fid)
                    or not isinstance(sha, str) or not re.fullmatch(r"[a-f0-9]{64}", sha)):
                raise ValueError("invalid_source_identity")
            model = _forecast(json.loads((root/"v10_prospective"/"forecasts"/
                                "API-Football"/fid/(sha+".json")).read_text(encoding="utf-8")))
            if (model.get("model_key") not in ("v8","v8_near")
                    or any(str(ref[k]) != str(model[k]) for k in IDENTITY)
                    or utc(model["captured_at_utc"]) > clock):
                raise ValueError("mismatched_original")
            fixture = {"provider":"API-Football", "id":fid, "utcDate":model["kickoff_utc"],
                       "homeTeam":{"id":model["home_team_id"]},
                       "awayTeam":{"id":model["away_team_id"]}}
            if not valid_snapshot(snap, fixture, now=clock):
                raise ValueError("invalid_snapshot")
            counts["authenticated_packets"] += 1
            event = (fid, utc(model["kickoff_utc"]).isoformat(),
                     str(model["home_team_id"]), str(model["away_team_id"]))
            observations = set()
            for row in snap.get("reported_injuries") or []:
                if not isinstance(row, dict):
                    continue
                team, name = str(row.get("team_id")), row.get("player")
                if team in event[2:] and isinstance(name, str) and name.strip():
                    observations.add((team, " ".join(name.casefold().split())))
            if not observations:
                continue
            counts["authenticated_packets_with_injury_reports"] += 1
            fixtures.add(event)
            entries.update((event, *item) for item in observations)
            if clock < utc(model["kickoff_utc"]) and clock-utc(snap["captured_at_utc"]) <= timedelta(hours=3):
                fresh.add(event)
        except (OSError, ValueError, TypeError, KeyError, AttributeError, ArithmeticError):
            counts["rejected_source_packets"] += 1
    return {"checked_at_utc":clock.isoformat(),
            **{key:counts[key] for key in ("source_packets_checked","authenticated_packets",
                    "authenticated_packets_with_injury_reports","rejected_source_packets")},
            "distinct_fixtures_with_archived_injury_reports":len(fixtures),
            "distinct_fixture_team_player_observations":len(entries),
            "upcoming_fixtures_with_recent_injury_reports":len(fresh),
            "recent_capture_max_hours":3,
            "missing_reports_do_not_establish_availability":True,
            "source_report_not_independent_medical_verification":True,
            "numerical_player_weight":0,
            "external_requests":0}
