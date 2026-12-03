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
    for hours, expected in [(49,None),(48,"h48"),(25,"h48"),(24,"h24"),(6,"h6"),(2,"h1"),(.75,None),(0,None),(-1,None)]:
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


def test_staged_planner_readiness_preserves_due_order_and_limits(monkeypatch,tmp_path):
    import v45_staged_refresh as staged
    f=fixture()
    later=fixture(8)
    later["id"]=2
    future=fixture(30)
    future["id"]=3
    no_original=fixture(4)
    no_original["id"]=4
    ready=fixture(3)
    ready["id"]=5
    near_missing=fixture(4)
    near_missing["id"]=6
    def entry(f,key,stamp):
        return dict(row(f,key,stamp),fixture_id=str(f["id"]))
    records=[entry(f,"v8",NOW-timedelta(days=5)),
             entry(f,"v8_near",NOW-timedelta(hours=30)),
             entry(later,"v8",NOW-timedelta(days=5)),
             entry(later,"v8_near",NOW-timedelta(hours=30)),
             entry(ready,"v8",NOW-timedelta(days=5)),
             entry(ready,"v8_near",NOW-timedelta(minutes=5)),
             entry(near_missing,"v8",NOW-timedelta(days=5))]
    monkeypatch.setattr(staged,"read_file_records",lambda *a,**kw:records)
    fixtures=[(staged.utc(f["utcDate"]),f,"PL") for f in
              (later,future,no_original,ready,near_missing,f)]
    diagnostics={}
    selected=staged.plan(fixtures,now=NOW,root=tmp_path,limit=1,diagnostics=diagnostics)
    assert selected==staged.plan(fixtures,now=NOW,root=tmp_path,limit=1)
    assert [item[1]["id"] for item in selected]==[1]
    assert diagnostics["fixture_readiness"]=={
        "due":2,"missing_identity_matched_original":2,
        "phase_already_refreshed":1,"waiting_for_original_near_forecast":1}
    assert diagnostics["due_by_phase"]=={"h24":1,"h6":1}
    assert diagnostics["due_fixtures"]==2 and diagnostics["deferred_by_limit"]==1
    assert diagnostics["planned_fixture_ids"]==["1"]



def test_bounded_refresh_prioritizes_expired_evidence_backed_fixture(monkeypatch,tmp_path):
    import v45_staged_refresh as staged
    import v45_sportmonks_evidence as sportmonks

    first=fixture(4)
    second=fixture(5)
    second["id"]=2
    def entry(f,key,stamp):
        return dict(row(f,key,stamp),fixture_id=str(f["id"]),
                    forecast_id=f'{f["id"]}-{key}')
    records=[entry(f,key,stamp) for f in (first,second)
             for key,stamp in (("v8",NOW-timedelta(days=5)),
                               ("v8_near",NOW-timedelta(hours=30)))]
    monkeypatch.setattr(staged,"read_file_records",lambda *a,**kw:records)
    monkeypatch.setattr(sportmonks,"sportmonks_component",
                        lambda model,**kw: {"reference":{}} if model["fixture_id"]=="2" else None)
    targets=[(staged.utc(f["utcDate"]),f,"PL") for f in (first,second)]
    diagnostics={}
    chosen=staged.plan(targets,now=NOW,root=tmp_path,limit=1,diagnostics=diagnostics)
    assert [item[1]["id"] for item in chosen]==[2]
    assert diagnostics["due_fixtures"]==2
    assert diagnostics["deferred_by_limit"]==1
    assert diagnostics["evidence_backed_expired_due"]==1
    assert diagnostics["evidence_backed_expired_planned"]==1
    assert staged.plan(targets,now=NOW,root=tmp_path,limit=0)==[]
    monkeypatch.setattr(sportmonks,"sportmonks_component",lambda *a,**kw:None)
    assert [item[1]["id"] for item in staged.plan(
        targets,now=NOW,root=tmp_path,limit=1)]==[1]
    # A fresh forecast outside the current phase must not receive expired priority.
    records.append(entry(second,"v8_near",NOW-timedelta(hours=10)))
    monkeypatch.setattr(sportmonks,"sportmonks_component",lambda *a,**kw:{"reference":{}})
    assert not staged._evidence_backed_expired_forecast(second,records,NOW,tmp_path)


def test_early_48h_phase_can_prepare_first_near_but_not_without_original():
    f=fixture(36)
    original=row(f,"v8",NOW-timedelta(days=2))
    assert _due(f,[original],NOW)=="h48"
    assert _due(f,[],NOW) is None
    assert _due(f,[original,row(f,"v8_near",NOW-timedelta(hours=1))],NOW) is None
    assert _due(dict(f,provider_status="FT"),[original],NOW) is None
    assert _due(f,[dict(original,home_team_id="wrong")],NOW) is None


def test_early_slot_reserved_without_displacing_urgent_or_exceeding_budget(monkeypatch,tmp_path):
    import v45_staged_refresh as staged
    from pathlib import Path
    fixtures=[fixture(h) for h in (1,5,36)]
    records=[]
    for i,f in enumerate(fixtures,1):
        f["id"]=i
        records.extend(dict(row(f,key,NOW-timedelta(days=3)),fixture_id=str(i))
                       for key in ("v8","v8_near"))
    monkeypatch.setattr(staged,"read_file_records",lambda *a,**kw:records)
    targets=[(staged.utc(f["utcDate"]),f,"PL") for f in fixtures]
    assert [x[1]["id"] for x in staged.plan(targets,now=NOW,root=tmp_path,limit=2)]==[1,3]
    assert [x[1]["id"] for x in staged.plan(targets,now=NOW,root=tmp_path,limit=1)]==[1]
    assert staged.plan(targets,now=NOW,root=tmp_path,limit=0)==[]
    workflow=Path(".github/workflows/prematch-evidence.yml").read_text()
    assert "vars.V45_EARLY_BACKFILL_ENABLED != 'false' && '2' || '0'" in workflow
    from v45_daily_selection import MAX_AGE, DECISION_LEAD, MIN_LEAD
    assert MAX_AGE==timedelta(hours=24)
    assert DECISION_LEAD==timedelta(hours=2)
    assert MIN_LEAD==timedelta(minutes=15)
