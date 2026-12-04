"""V24 spends its odds budget on the leagues and dates the app actually forecasts."""
from datetime import datetime, timedelta, timezone
import json

import v24_bulk_market_capture as bulk

NOW = datetime(2032, 11, 3, 3, tzinfo=timezone.utc)


def forecast(fid, competition, hours, model_key="v8"):
    return {"provider": "API-Football", "fixture_id": str(fid), "forecast_id": f"f{fid}",
            "input_digest": f"d{fid}", "model_key": model_key, "competition": competition,
            "home_team_id": str(fid * 10), "away_team_id": str(fid * 10 + 1),
            "home_team": f"H{fid}", "away_team": f"A{fid}",
            "kickoff_utc": (NOW + timedelta(hours=hours)).isoformat(),
            "captured_at_utc": (NOW - timedelta(hours=1)).isoformat()}


def test_targets_group_by_league_and_date_soonest_first(tmp_path):
    rows = [forecast(1, "PL", 30), forecast(2, "PL", 31), forecast(3, "BSA", 5),
            forecast(4, "XYZ", 6), forecast(5, "SA", 100), forecast(6, "PD", -1),
            forecast(7, "FL1", 8, model_key="v13")]
    targets = bulk.league_targets(tmp_path, NOW, rows)
    day = lambda h: (NOW + timedelta(hours=h)).date().isoformat()
    assert targets == [(day(5), 71, 2032), (day(30), 39, 2032)]


def test_recently_catalogued_fixtures_are_not_requested_again(tmp_path):
    folder = tmp_path / "fixtures" / "1"
    folder.mkdir(parents=True)
    (folder / "x.json").write_text(json.dumps({"captured_at_utc": (NOW - timedelta(hours=2)).isoformat()}))
    assert bulk.league_targets(tmp_path, NOW, [forecast(1, "PL", 30)]) == []
    (folder / "x.json").write_text(json.dumps({"captured_at_utc": (NOW - timedelta(hours=20)).isoformat()}))
    assert len(bulk.league_targets(tmp_path, NOW, [forecast(1, "PL", 30)])) == 1


def test_european_season_label_uses_season_start_year():
    assert bulk._season("PL", datetime(2033, 2, 1, tzinfo=timezone.utc)) == 2032
    assert bulk._season("PL", datetime(2032, 8, 1, tzinfo=timezone.utc)) == 2032
    assert bulk._season("BSA", datetime(2033, 5, 1, tzinfo=timezone.utc)) == 2033


def test_capture_requests_forecast_league_pages_before_worldwide_pages(tmp_path, monkeypatch):
    calls = []

    def fake(key, endpoint, params):
        calls.append(dict(params))
        return {"metadata": {"fetched_at_utc": (NOW - timedelta(minutes=1)).isoformat(),
                             "stale": False}, "data": []}

    rows = [forecast(1, "PL", 30), forecast(2, "BSA", 5)]
    summary = bulk.capture(now=NOW, enabled=True, api_key="k", root=tmp_path / "market",
                           source_root=tmp_path / "sources", original_root=tmp_path / "orig",
                           request=fake, originals=rows, max_per_run=2, daily_limit=8)
    assert calls[0] == {"league": 71, "season": 2032, "page": 1,
                        "date": (NOW + timedelta(hours=5)).date().isoformat()}
    assert calls[1]["league"] == 39
    assert summary["queries"] == 2
    assert len(summary["league_targets"]) == 2
    # Next run with the remaining budget moves on to worldwide date pages.
    bulk.capture(now=NOW + timedelta(minutes=1), enabled=True, api_key="k", root=tmp_path / "market",
                 source_root=tmp_path / "sources", original_root=tmp_path / "orig",
                 request=fake, originals=rows, max_per_run=2, daily_limit=8)
    assert "league" not in calls[2]
