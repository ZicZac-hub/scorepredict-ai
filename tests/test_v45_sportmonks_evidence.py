from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
from v45_sportmonks_evidence import fallback, sportmonks_component
from sportmonks_xg_research import parse_history, _matched_future
from test_sportmonks_xg_research import historical, original, next_match, NOW, KICK


def test_twelve_history_rows_retains_venue_samples():
    rows = [historical(100+i, NOW-timedelta(days=i+3),
                       31 if i>=5 else 80, 80 if i>=5 else 31) for i in range(13)]
    history = parse_history(rows, 31, NOW, KICK)
    assert len(history) == 12
    assert sum(row["home_team_id"] == "31" for row in history) >= 3


def test_ipswich_alias_is_exact_not_reserve():
    forecast = dict(original(), home_team="Ipswich")
    fixture = next_match()
    fixture["participants"][0]["name"] = "Ipswich Town"
    assert _matched_future(forecast, [fixture])["fixture_id"] == 54321
    fixture["participants"][0]["name"] = "Ipswich Town U21"
    assert _matched_future(forecast, [fixture]) is None


def test_no_double_weight(monkeypatch, tmp_path):
    def forbidden(*args, **kwargs):
        raise AssertionError("No second xG source when existing one qualifies")
    monkeypatch.setattr("v45_sportmonks_evidence.sportmonks_component", forbidden)
    bundle = {"xg": {"reference": {}, "value": {}}}
    assert fallback(bundle, {}, {}, root=tmp_path, cutoff=NOW) == (bundle, {})


def test_fallback_updates_quality_only_once(monkeypatch, tmp_path):
    component = {"reference": {"provider":"Sportmonks", "captured_at_utc":NOW.isoformat()},
                 "value": {"ready": True}}
    monkeypatch.setattr("v45_sportmonks_evidence.sportmonks_component", lambda *a, **k: component)
    quality = {"score":35, "points":{"history":35,"xg":0,"market":0,"lineup":0},
               "statuses":{"history":"ready","xg":"missing_or_stale"},
               "evidence_captured_utc":{}}
    bundle, updated = fallback({"xg":None},quality,{},root=tmp_path,cutoff=NOW)
    assert bundle["xg"] == component
    assert updated["score"] == 60
    assert quality["score"] == 35
    assert fallback(bundle,updated,{},root=tmp_path,cutoff=NOW) == (bundle,updated)


def test_source_adapter_requires_exact_original_and_pre_match_profile(monkeypatch,tmp_path):
    path = tmp_path/"sportmonks_xg"/"forecasts"/"receipt.json"
    path.parent.mkdir(parents=True)
    packet = {"source_forecast_id":"original-xyz","captured_at_utc":NOW.isoformat()}
    path.write_text(json.dumps(packet))
    model = original()
    monkeypatch.setattr("v45_sportmonks_evidence.profile",lambda p,m,c:{"ready":True})
    component = sportmonks_component(model,root=tmp_path,cutoff=NOW)
    assert component["reference"]["provider"] == "Sportmonks"
    assert sportmonks_component(dict(model, forecast_id="different"),root=tmp_path,cutoff=NOW) is None
    assert sportmonks_component(dict(model, model_key="v8_near"),root=tmp_path,cutoff=NOW) is None
    monkeypatch.setattr("v45_sportmonks_evidence.profile",lambda p,m,c:{"ready":False})
    assert sportmonks_component(model,root=tmp_path,cutoff=NOW) is None
