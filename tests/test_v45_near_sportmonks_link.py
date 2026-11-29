from datetime import datetime, timedelta, timezone
import json
from v45_sportmonks_evidence import _source_original, sportmonks_component

NOW = datetime(2026,11,30,12,tzinfo=timezone.utc)

def models():
    original = {"provider":"API-Football","fixture_id":"1","model_key":"v8",
                "forecast_id":"original","input_digest":"old-input",
                "home_team_id":"11","away_team_id":"22","home_team":"A","away_team":"B",
                "competition":"PL","kickoff_utc":(NOW+timedelta(hours=2)).isoformat(),
                "captured_at_utc":(NOW-timedelta(days=5)).isoformat()}
    near = dict(original, model_key="v8_near", forecast_id="new",
                input_digest="new-input", early_original_forecast_id="original",
                captured_at_utc=(NOW-timedelta(hours=1)).isoformat())
    return original,near


def test_near_link_is_opt_in_and_exact(monkeypatch,tmp_path):
    original,near=models()
    monkeypatch.setattr("v45_sportmonks_evidence.read_file_records",lambda *a,**k:[original])
    assert _source_original(near,tmp_path,NOW,False) is None
    assert _source_original(near,tmp_path,NOW,True) == original
    for key,value in [("home_team_id","99"),("away_team","Other"),("competition","SA"),
                      ("early_original_forecast_id","wrong"),
                      ("kickoff_utc",(NOW+timedelta(hours=4)).isoformat()),
                      ("captured_at_utc",(NOW+timedelta(minutes=1)).isoformat())]:
        assert _source_original(dict(near,**{key:value}),tmp_path,NOW,True) is None


def test_duplicate_original_rejected(monkeypatch,tmp_path):
    original,near=models()
    monkeypatch.setattr("v45_sportmonks_evidence.read_file_records",lambda *a,**k:[original,original])
    assert _source_original(near,tmp_path,NOW,True) is None


def test_fresh_grid_uses_authenticated_original_not_relabelled_packet(monkeypatch,tmp_path):
    original,near=models()
    monkeypatch.setattr("v45_sportmonks_evidence.read_file_records",lambda *a,**k:[original])
    path=tmp_path/"sportmonks_xg"/"forecasts"/"packet.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"source_forecast_id":"original","captured_at_utc":
                                (NOW-timedelta(hours=3)).isoformat()}))
    def checked(packet,model,cutoff):
        assert model==original and cutoff==NOW
        return {"ready":True}
    monkeypatch.setattr("v45_sportmonks_evidence.profile",checked)
    component=sportmonks_component(near,root=tmp_path,cutoff=NOW,allow_near=True)
    assert component["reference"]["original_forecast_id"]=="original"
    assert component["reference"]["applied_to_forecast_id"]=="new"
    assert component["reference"]["applied_to_input_digest"]=="new-input"
    assert sportmonks_component(near,root=tmp_path,cutoff=NOW) is None
