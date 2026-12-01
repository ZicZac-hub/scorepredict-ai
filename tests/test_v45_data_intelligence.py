from datetime import datetime, timedelta, timezone

import pytest

import v45_data_intelligence as v45


NOW = datetime(2026, 11, 28, 10, tzinfo=timezone.utc)
MODEL = {"captured_at_utc": NOW - timedelta(hours=1),
         "kickoff_utc": NOW + timedelta(minutes=30)}


def test_quality_uses_fixed_weights_and_only_cross_checked_lineups(monkeypatch):
    monkeypatch.setattr(v45, "history_status", lambda *args: "ready")
    monkeypatch.setattr(v45, "_components", lambda *args, **kwargs: {
        "xg": {"reference": {"captured_at_utc": NOW.isoformat()}}, "market": None})
    monkeypatch.setattr(v45, "status_for", lambda *args, **kwargs: {"status": "confirmed"})
    report = v45.fixture_quality(MODEL, cutoff=NOW)
    assert report["score"] == 60
    assert report["statuses"]["lineup"] == "confirmed"
    assert report["points"]["lineup"] == 0
    monkeypatch.setattr(v45, "status_for", lambda *args, **kwargs: {"status": "verified"})
    assert v45.fixture_quality(MODEL, cutoff=NOW)["score"] == 80


def test_lineup_waiting_and_post_kickoff_cannot_score(monkeypatch):
    monkeypatch.setattr(v45, "history_status", lambda *args: "missing_exact_history_receipt")
    monkeypatch.setattr(v45, "_components", lambda *args, **kwargs: {"xg": None, "market": None})
    monkeypatch.setattr(v45, "status_for", lambda *args, **kwargs: {"status": "missing"})
    earlier = NOW - timedelta(minutes=45)
    assert v45.fixture_quality(MODEL, cutoff=earlier)["statuses"]["lineup"] == "window_not_open"
    assert v45.fixture_quality(MODEL, cutoff=NOW)["statuses"]["lineup"] == "missing"
    with pytest.raises(ValueError, match="before kickoff"):
        v45.fixture_quality(MODEL, cutoff=MODEL["kickoff_utc"])


def test_report_prefers_selector_qualified_source_and_reports_sportmonks(monkeypatch,tmp_path):
    import json
    import v45_daily_selection as selector
    common={"provider":"API-Football","fixture_id":"1","home_team_id":"10",
            "away_team_id":"20","home_team":"Home","away_team":"Away","competition":"PL",
            "kickoff_utc":(NOW+timedelta(hours=3)).isoformat(),"score_basis":"regulation"}
    older=dict(common,model_key="v8",forecast_id="older",
               captured_at_utc=(NOW-timedelta(hours=3)).isoformat())
    newer=dict(common,model_key="v8_near",forecast_id="newer",
               captured_at_utc=(NOW-timedelta(hours=1)).isoformat())
    directory=tmp_path/"v10_prospective"/"forecasts"/"API-Football"/"1"
    directory.mkdir(parents=True)
    for row in (older,newer):
        (directory/(row["forecast_id"]+".json")).write_text(json.dumps(row))
    monkeypatch.setattr(v45,"_forecast",lambda row:row)
    monkeypatch.setattr(v45,"collection_health",lambda **kw:{})
    monkeypatch.setattr(v45,"archived_health",lambda **kw:{})
    monkeypatch.setattr(v45,"read",lambda path:{})
    def evidence(model,root,cutoff):
        good=model["forecast_id"]=="older"
        return ({"xg":{"reference":{"provider":"Sportmonks"}} if good else None},
                {"score":60 if good else 80,
                 "statuses":{"history":"ready" if good else "missing"}})
    monkeypatch.setattr(selector,"_evidence",evidence)
    result=v45.evaluate(root=tmp_path,now=NOW)["fixtures"]
    assert len(result)==1
    assert result[0]["forecast_id"]=="older"
    assert result[0]["score"]==60
    assert result[0]["xg_provider"]=="Sportmonks"
    assert result[0]["selector_eligible"] is True
    assert result[0]["selector_qualified"] is True


def test_market_readiness_reads_current_v2_separately_from_legacy(tmp_path,monkeypatch):
    import json
    for folder, version in (("v45_market_trial","v1"),("v45_market_trial_v2","v2")):
        path=tmp_path/folder/"status.json"
        path.parent.mkdir()
        path.write_text(json.dumps({"version":version}))
    monkeypatch.setattr(v45,"collection_health",lambda **kw:{})
    monkeypatch.setattr(v45,"archived_health",lambda **kw:{})
    report=v45.evaluate(root=tmp_path,now=NOW)
    assert report["automatic_market_trial"]["version"]=="v2"
    assert report["automatic_market_trial_legacy"]["version"]=="v1"
