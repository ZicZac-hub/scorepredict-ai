import hashlib
import json
from datetime import datetime, timezone, timedelta

from forecast_ledger import _forecast
from injury_evidence_coverage import evaluate, IDENTITY

NOW=datetime(2032,7,3,3,tzinfo=timezone.utc)

def archive(root):
    model=_forecast({"provider":"API-Football","fixture_id":"123",
        "model_key":"v8","model_version":"v8","horizon":"rolling",
        "home_team_id":"21","away_team_id":"22","input_digest":"synthetic",
        "captured_at_utc":(NOW-timedelta(hours=2)).isoformat(),
        "evidence_as_of_utc":(NOW-timedelta(hours=2)).isoformat(),
        "kickoff_utc":(NOW+timedelta(hours=1)).isoformat(),
        "score_matrix":[[1.0]]})
    path=root/"v10_prospective"/"forecasts"/"API-Football"/"123"/(model["forecast_id"]+".json")
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(model))
    folder=root/"v21_sources"/"versions"
    folder.mkdir(parents=True)
    packet={"status":"captured_pre_kickoff","provider":"API-Football","fixture_id":"123",
        "home_team_id":"21","away_team_id":"22","kickoff_utc":model["kickoff_utc"],
        "captured_at_utc":(NOW-timedelta(minutes=20)).isoformat(),
        "reported_injuries":[{"team_id":"21","player":"Example Player"},
                             {"team_id":"21","player":" example player "},
                             {"team_id":"99","player":"Wrong Team"}]}
    packet["snapshot_sha256"]=hashlib.sha256(json.dumps(packet,sort_keys=True,
                    separators=(",",":"),allow_nan=False).encode()).hexdigest()
    record={"source_forecast":{k:model[k] for k in IDENTITY},"provider_snapshot":packet}
    for name in ("one","two"):
        (folder/(name+".json")).write_text(json.dumps(record))
    return folder,record

def test_deduplicates_and_distinguishes_historical_from_recent(tmp_path):
    folder,record=archive(tmp_path)
    report=evaluate(root=tmp_path,now=NOW)
    assert report["authenticated_packets_with_injury_reports"]==2
    assert report["distinct_fixtures_with_archived_injury_reports"]==1
    assert report["distinct_fixture_team_player_observations"]==1
    assert report["upcoming_fixtures_with_recent_injury_reports"]==1
    assert report["numerical_player_weight"]==0
    assert "Example Player" not in str(report)
    assert evaluate(root=tmp_path,now=NOW+timedelta(hours=4))["upcoming_fixtures_with_recent_injury_reports"]==0

def test_tampered_and_future_packets_are_excluded(tmp_path):
    folder,record=archive(tmp_path)
    record["provider_snapshot"]["reported_injuries"].append({"team_id":"22","player":"tampered"})
    (folder/"one.json").write_text(json.dumps(record))
    assert evaluate(root=tmp_path,now=NOW)["rejected_source_packets"]==1
    assert evaluate(root=tmp_path,now=NOW-timedelta(hours=1))["authenticated_packets"]==0

def test_empty_archive_does_not_certify_availability(tmp_path):
    report=evaluate(root=tmp_path,now=NOW)
    assert report["distinct_fixture_team_player_observations"]==0
    assert report["missing_reports_do_not_establish_availability"] is True
