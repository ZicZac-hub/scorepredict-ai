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


def test_parent_api_fallback_preserves_existing_components_and_cutoff(monkeypatch,tmp_path):
    from v45_sportmonks_evidence import parent_api_fallback
    import v42_research_trial
    cutoff=datetime(2026,12,4,5,tzinfo=timezone.utc)
    original,near=models()
    original.update(kickoff_utc=(cutoff+timedelta(hours=5)).isoformat())
    near.update(kickoff_utc=original["kickoff_utc"])
    monkeypatch.setattr("v45_sportmonks_evidence.read_file_records",lambda *a,**k:[original])
    observed=(cutoff-timedelta(minutes=5)).isoformat()
    item={"reference":{"path":"parent.json","snapshot_sha256":"hash","captured_at_utc":observed},
          "value":{"ready":True}}
    def checked(model,*,provider_root,cutoff):
        assert model==original and provider_root==tmp_path/"v21_sources"
        return {"xg":item,"market":item,"lineup":item}
    monkeypatch.setattr(v42_research_trial,"_components",checked)
    bundle={"xg":None,"market":None,"lineup":None}
    quality={"score":35,"points":{"history":35,"xg":0,"market":0,"lineup":0},
             "statuses":{"history":"ready","xg":"missing_or_stale","market":"missing_or_stale",
                         "lineup":"window_not_open"},"evidence_captured_utc":{}}
    b,q=parent_api_fallback(bundle,quality,near,root=tmp_path,cutoff=cutoff)
    assert q["score"]==80 and b["lineup"] is None
    assert b["xg"]["reference"]["original_forecast_id"]=="original"
    assert b["market"]["reference"]["applied_to_input_digest"]=="new-input"
    assert bundle["xg"] is None and quality["score"]==35
    existing={"reference":{"provider":"Sportmonks"},"value":{"ready":True}}
    b,q=parent_api_fallback(dict(bundle,xg=existing),
        dict(quality,points=dict(quality["points"],xg=25),score=60),
        near,root=tmp_path,cutoff=cutoff)
    assert b["xg"]==existing and q["score"]==80
    for model,when in ((near,cutoff-timedelta(hours=2)),
                       (dict(near,home_team_id="wrong"),cutoff),
                       (dict(near,early_original_forecast_id="wrong"),cutoff)):
        assert parent_api_fallback(bundle,quality,model,root=tmp_path,cutoff=when)==(bundle,quality)
    monkeypatch.setattr(v42_research_trial,"_components",
                        lambda *a,**k:{"xg":None,"market":None,"lineup":item})
    assert parent_api_fallback(bundle,quality,near,root=tmp_path,cutoff=cutoff)==(bundle,quality)
