from datetime import datetime, timedelta, timezone
from v45_staged_refresh import phase_at, _due, fresh_sources
from history_pipeline import season_year

NOW = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)

def fixture(hours=5):
    return {"provider":"API-Football","id":1,"provider_status":"NS",
            "utcDate":(NOW+timedelta(hours=hours)).isoformat(),
            "homeTeam":{"id":10},"awayTeam":{"id":20},
            "competition":{"id":39,"code":"PL"}}

def row(f, model, captured):
    return {"provider":"API-Football","fixture_id":"1","model_key":model,
            "kickoff_utc":f["utcDate"],"home_team_id":"10","away_team_id":"20",
            "captured_at_utc":captured.isoformat()}

def test_phases_do_not_overlap_or_include_kickoff():
    for hours, expected in [(48,None),(24,"h24"),(6,"h6"),(2,"h1"),(.75,None),(0,None),(-1,None)]:
        assert phase_at(NOW+timedelta(hours=hours),NOW) == expected

def test_old_near_record_never_blocks_new_stage_but_same_phase_does():
    f=fixture()
    rows=[row(f,"v8",NOW-timedelta(days=5)),row(f,"v8_near",NOW-timedelta(hours=30))]
    assert _due(f,rows,NOW) == "h6"
    assert _due(f,rows+[row(f,"v8_near",NOW-timedelta(minutes=5))],NOW) is None
    assert _due(f,rows[:1],NOW) is None
    assert _due(dict(f,provider_status="FT"),rows,NOW) is None
    assert _due(dict(f,homeTeam={"id":99}),rows,NOW) is None

def test_freshness_requires_both_seasons_and_current_recent_data():
    f=fixture()
    season=season_year(f)
    sources=[{"provider":"API-Football","season":s,"stale":False,"freshness_known":True,
              "fetched_at_utc":(NOW-timedelta(hours=2)).isoformat()} for s in (season,season-1)]
    evidence={"provenance":{"sources":sources}}
    assert fresh_sources(f,evidence,NOW)
    sources[0]["stale"]=True
    assert not fresh_sources(f,evidence,NOW)
    sources[0]["stale"]=False
    sources[0]["fetched_at_utc"]=(NOW-timedelta(hours=7)).isoformat()
    assert not fresh_sources(f,evidence,NOW)
    sources[0]["fetched_at_utc"]=(NOW+timedelta(seconds=1)).isoformat()
    assert not fresh_sources(f,evidence,NOW)


def test_source_freshness_rejection_categories_are_explicit():
    from v45_staged_refresh import source_freshness_reason
    from copy import deepcopy
    f=fixture()
    season=season_year(f)
    base={"provenance":{"sources":[
        {"provider":"API-Football","season":s,"stale":False,"freshness_known":True,
         "fetched_at_utc":(NOW-timedelta(hours=2)).isoformat()}
        for s in (season,season-1)]}}
    assert source_freshness_reason(f,base,NOW)=="ready"
    cases=[
        ("provider","other","provider_mismatch"),
        ("source_season_mismatches",1,"source_season_mismatches"),
        ("freshness_known",False,"source_freshness_unknown"),
        ("stale",True,"source_stale_or_unverified"),
        ("fetched_at_utc",(NOW+timedelta(seconds=1)).isoformat(),"source_timestamp_after_cutoff"),
        ("fetched_at_utc",(NOW-timedelta(hours=7)).isoformat(),"current_season_source_expired"),
        ("fetched_at_utc","invalid","invalid_source_metadata"),
        ("season",season-2,"missing_or_wrong_season_sources"),
    ]
    for key,value,expected in cases:
        evidence=deepcopy(base)
        evidence["provenance"]["sources"][0][key]=value
        assert source_freshness_reason(f,evidence,NOW)==expected
        assert not fresh_sources(f,evidence,NOW)


def test_staged_refresh_uses_real_completed_observation_without_weakening_gate(monkeypatch,tmp_path):
    import v45_staged_refresh as staged
    from history_pipeline import build_evidence
    from copy import deepcopy
    f=fixture()
    start=NOW-timedelta(seconds=5)
    season=season_year(f)
    sources=[{"provider":"API-Football","season":s,"stale":False,"freshness_known":True,
              "fetched_at_utc":(NOW-timedelta(seconds=1)).isoformat()} for s in (season,season-1)]
    packet=build_evidence(f,[],start,sources)
    assert staged.source_freshness_reason(f,packet,start)=="source_timestamp_after_cutoff"
    originals=[dict(row(f,"v8",NOW-timedelta(days=5)),forecast_id="early",
                    evidence_as_of_utc=(NOW-timedelta(days=5)).isoformat()),
               dict(row(f,"v8_near",NOW-timedelta(hours=30)),forecast_id="near",
                    evidence_as_of_utc=(NOW-timedelta(hours=30)).isoformat())]
    saved=[]
    monkeypatch.setattr(staged,"read_file_records",lambda *a,**k:originals)
    monkeypatch.setattr(staged,"predict",lambda *a,**k:{
        "component_weights":{"one":.5,"two":.5},"model_version":"synthetic"})
    monkeypatch.setattr(staged,"freeze_history",lambda *a,**k:"written")
    monkeypatch.setattr(staged,"_record",lambda fixture,evidence,model,key,completed:{
        "input_digest":evidence["input_digest"],"evidence_as_of_utc":evidence["as_of_utc"]})
    monkeypatch.setattr(staged,"append_file_record",lambda row,**k:saved.append(row) or True)
    before=deepcopy(packet)
    outcome=staged.capture(f,packet,now=NOW,clock=lambda:NOW,root=tmp_path)
    assert outcome["status"]=="recorded"
    assert saved[0]["evidence_as_of_utc"]==NOW.isoformat()
    assert saved[0]["input_digest"]==build_evidence(f,[],NOW)["input_digest"]
    assert saved[0]["input_digest"]!=packet["input_digest"]
    assert packet==before
    assert saved[0]["early_original_forecast_id"]=="early"
    # Timestamps beyond real observation and stale fallbacks stay rejected.
    for key,value,reason in [
        ("fetched_at_utc",(NOW+timedelta(seconds=1)).isoformat(),"source_timestamp_after_cutoff"),
        ("stale",True,"source_stale_or_unverified")]:
        bad=deepcopy(packet)
        bad["provenance"]["sources"][0][key]=value
        result=staged.capture(f,bad,now=NOW,clock=lambda:NOW,root=tmp_path)
        assert result=={"status":"history_source_not_fresh","freshness_reason":reason}
    bad=deepcopy(packet)
    bad["input_digest"]="invalid"
    assert staged.capture(f,bad,now=NOW,clock=lambda:NOW,root=tmp_path)["status"]=="history_digest_mismatch"
    assert len(saved)==1
