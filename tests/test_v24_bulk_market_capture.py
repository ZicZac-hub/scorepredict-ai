"""V24 source-wide market capture: real identity, quotas, page handling, no hindsight."""
from datetime import datetime,timedelta,timezone
import json
from pathlib import Path

import pytest

import v24_bulk_market_capture as bulk
import v23_early_odds as early
from v10_prospective import utc

NOW=datetime(2032,7,3,3,tzinfo=timezone.utc)


def setup_fixture():
    date=bulk._day_priority(NOW)[0]
    kickoff=datetime.fromisoformat(date).replace(tzinfo=timezone.utc)+timedelta(hours=15)
    source={"provider":"API-Football","fixture_id":"5001",
            "forecast_id":"v8_original_5001","input_digest":"real_saved_digest_5001",
            "model_key":"v8","home_team_id":"101","away_team_id":"102",
            "home_team":"Home","away_team":"Away","competition":"PL",
            "kickoff_utc":kickoff.isoformat(),
            "captured_at_utc":(NOW-timedelta(hours=2)).isoformat()}
    return source


def market_item(fid, kickoff):
    return {"fixture":{"id":fid,"date":utc(kickoff).isoformat()},
            "league":{"id":39},
            "bookmakers":[{"name":"Verified Book","bets":[
                {"name":"Match Winner","values":[
                    {"value":"Home","odd":"2.25"},
                    {"value":"Draw","odd":"3.30"},
                    {"value":"Away","odd":"3.50"}]},
                {"name":"Goals Over/Under","values":[
                    {"value":"Over 2.5","odd":"1.85"},
                    {"value":"Under 2.5","odd":"2.07"}]},
                {"name":"Both Teams Score","values":[
                    {"value":"Yes","odd":"1.78"},
                    {"value":"No","odd":"2.20"}]}]}]}


def provider_response(items):
    return {"metadata":{"fetched_at_utc":
                            (NOW-timedelta(minutes=2)).isoformat(),
                         "stale":False,"cache_status":"network"},
            "data":items}


def test_daily_budget_broad_capture_and_write_once_source_binding(monkeypatch,tmp_path):
    source=setup_fixture()
    monkeypatch.setattr(bulk,"original_model",lambda root,leg:source)
    dates=[]
    def fake(key,endpoint,params):
        assert endpoint=="/odds"
        dates.append(params["date"])
        first=bulk._day_priority(NOW)[0]
        return provider_response(
            [market_item(5001,source["kickoff_utc"])]
            if params["date"]==first else [])
    summary=bulk.capture(now=NOW,enabled=True,api_key="fake-test-key",
                         root=tmp_path/"market",source_root=tmp_path/"sources",
                         original_root=tmp_path/"original",
                         request=fake,originals=[source],
                         max_per_run=2,daily_limit=2)
    assert summary["queries"]==2
    assert summary["new_catalog_fixtures"]==["5001"]
    assert summary["new_source_bindings"]==["5001"]
    assert summary["binding"]["v8_checked"]==1
    packet_file=next((tmp_path/"sources"/"versions").glob("*.json"))
    before=packet_file.read_text()
    record=json.loads(before)
    assert record["source_forecast"]["forecast_id"]==source["forecast_id"]
    assert "1x2" in record["provider_snapshot"]["multi_market"]
    assert "over_2_5" in record["provider_snapshot"]["multi_market"]
    assert "btts_yes" in record["provider_snapshot"]["multi_market"]
    assert record["provider_snapshot"]["captured_at_utc"]<source["kickoff_utc"]
    repeated=bulk.capture(now=NOW,enabled=True,api_key="fake-test-key",
                          root=tmp_path/"market",source_root=tmp_path/"sources",
                          original_root=tmp_path/"original",
                          request=fake,originals=[source],
                          max_per_run=2,daily_limit=2)
    assert repeated["queries"]==0
    assert packet_file.read_text()==before


def test_catalog_collects_before_any_original_model_exists(tmp_path):
    date=bulk._day_priority(NOW)[0]
    kickoff=datetime.fromisoformat(date).replace(tzinfo=timezone.utc)+timedelta(hours=15)
    calls=[]
    def fake(key,endpoint,params):
        calls.append(params)
        if params["date"]==date:
            return provider_response([market_item(6001,kickoff)])
        return provider_response([])
    report=bulk.capture(now=NOW,enabled=True,api_key="fake",
                        root=tmp_path/"market",source_root=tmp_path/"sources",
                        original_root=tmp_path/"original",request=fake,
                        originals=[],max_per_run=1,daily_limit=1)
    assert report["queries"]==1
    assert report["new_catalog_fixtures"]==["6001"]
    assert report["binding"]["v8_checked"]==0
    assert not list((tmp_path/"sources").rglob("*.json"))
    assert list((tmp_path/"market"/"fixtures"/"6001").glob("*.json"))


def test_rejects_wrong_teams_kickoff_league_tamper_and_post_kickoff(monkeypatch,tmp_path):
    source=setup_fixture()
    item=market_item(5001,source["kickoff_utc"])
    fid=bulk._save_fixture_market(item,clock=NOW,
                fetched=(NOW-timedelta(minutes=2)).isoformat(),
                root=tmp_path,query_date=bulk._day_priority(NOW)[0])
    assert fid=="5001"
    path=next((tmp_path/"fixtures"/"5001").glob("*.json"))
    market=json.loads(path.read_text())
    assert bulk._valid_catalog(market,source,NOW)
    wrong_league={**source,"competition":"SA"}
    assert not bulk._valid_catalog(market,wrong_league,NOW)
    wrong_date={**source,"kickoff_utc":
                (utc(source["kickoff_utc"])+timedelta(days=1)).isoformat()}
    assert not bulk._valid_catalog(market,wrong_date,NOW)
    after={**source,"kickoff_utc":(NOW-timedelta(hours=1)).isoformat()}
    assert not bulk._valid_catalog(market,after,NOW)
    tampered={**market,"fixture_id":"9999"}
    assert not bulk._valid_catalog(tampered,source,NOW)


def test_multi_page_and_request_budget(monkeypatch,tmp_path):
    first=bulk._day_priority(NOW)[0]
    kickoff=datetime.fromisoformat(first).replace(tzinfo=timezone.utc)+timedelta(hours=15)
    calls=[]
    def fake(key,endpoint,params):
        calls.append((params["date"],params["page"]))
        if params["date"]!=first:
            return provider_response([])
        if params["page"]==1:
            return provider_response([market_item(i,kickoff) for i in range(100,110)])
        if params["page"]==2:
            return provider_response([market_item(i,kickoff) for i in range(110,112)])
        raise AssertionError("Must not request page 3 after fewer than 10 results")
    report=bulk.capture(now=NOW,enabled=True,api_key="test",
                        root=tmp_path/"market",source_root=tmp_path/"sources",
                        original_root=tmp_path/"original",request=fake,
                        originals=[],max_per_run=2,daily_limit=2)
    assert calls==[(first,1),(first,2)]
    assert report["queries"]==2
    assert len(report["new_catalog_fixtures"])==12
    assert len(list((tmp_path/"market"/"fixtures").glob("*/*.json")))==12


def test_opt_out_does_not_call_provider(tmp_path):
    def forbidden(*args,**kwargs):
        raise AssertionError("No API request without opt-in")
    result=bulk.capture(now=NOW,enabled=False,api_key="test",
                        root=tmp_path/"market",source_root=tmp_path/"sources",
                        original_root=tmp_path/"original",
                        request=forbidden,originals=[])
    assert result["queries"]==0
    assert result["reason"]=="not_enabled_or_api_key_missing"


def test_individual_v8_forecasts_no_longer_require_an_existing_double(monkeypatch,tmp_path):
    source=setup_fixture()
    source["kickoff_utc"]=(NOW+timedelta(hours=8)).isoformat()
    monkeypatch.setattr("v10_prospective.read_latest",
                        lambda root={}: {("API-Football","5001","v8"):source})
    monkeypatch.setattr(early,"original_model",lambda root,leg:source)
    found=early.eligible_legs(tmp_path,NOW)
    assert [x["fixture_id"] for x in found]==["5001"]


def test_v45_candidate_market_uses_existing_quota_and_no_repeat(monkeypatch,tmp_path):
    monkeypatch.setenv("V45_CANDIDATE_MARKET_ENABLED","true")
    source=setup_fixture()
    source["kickoff_utc"]=(NOW+timedelta(hours=2)).isoformat()
    monkeypatch.setattr(bulk,"original_model",lambda root,leg:source)
    monkeypatch.setattr("v42_research_trial._components",lambda *a,**k:{"market":None})
    calls=[]
    def fake(key,endpoint,params):
        calls.append(params)
        result=provider_response([market_item(5001,source["kickoff_utc"])])
        result["metadata"]["provider"]="API-Football"
        return result
    kwargs=dict(now=NOW,enabled=True,api_key="fake",root=tmp_path/"market",
                source_root=tmp_path/"sources",original_root=tmp_path/"original",
                request=fake,originals=[source],max_per_run=2,daily_limit=2,
                clock=lambda:NOW)
    report=bulk.capture(**kwargs)
    assert calls==[{"fixture":5001}]
    assert report["v45_candidate_market"]["reason"]=="captured"
    assert report["queries"]==1 and report["requests_used_today"]==1
    assert report["new_source_bindings"]==["5001"]
    assert bulk.capture(**kwargs)["queries"]==0
    assert len(calls)==1


def test_v45_candidate_reserve_blocks_broad_spending(monkeypatch,tmp_path):
    monkeypatch.setenv("V45_CANDIDATE_MARKET_ENABLED","true")
    def forbidden(*args,**kwargs):
        raise AssertionError("Do not spend reserved candidate slots on broad dates")
    report=bulk.capture(now=NOW,enabled=True,api_key="fake",root=tmp_path,
                        request=forbidden,originals=[],daily_limit=2,clock=lambda:NOW)
    assert report["queries"]==0


def test_v45_candidate_requires_five_minute_provider_cache(monkeypatch,tmp_path):
    monkeypatch.setenv("V45_CANDIDATE_MARKET_ENABLED","true")
    source=setup_fixture()
    source["kickoff_utc"]=(NOW+timedelta(hours=2)).isoformat()
    monkeypatch.setattr(bulk,"original_model",lambda root,leg:source)
    monkeypatch.setattr("v42_research_trial._components",lambda *a,**k:{"market":None})
    calls=[]
    def fake(key,endpoint,params,*,with_metadata=False,max_cache_age_seconds=None):
        calls.append((params,max_cache_age_seconds))
        assert with_metadata
        assert max_cache_age_seconds==300
        result=provider_response([market_item(5001,source["kickoff_utc"])])
        result["metadata"]["provider"]="API-Football"
        return result
    monkeypatch.setattr(bulk,"_request",fake)
    report=bulk.capture(now=NOW,enabled=True,api_key="synthetic",root=tmp_path/"market",
                        original_root=tmp_path/"original",source_root=tmp_path/"sources",
                        originals=[source],max_per_run=1,daily_limit=2,clock=lambda:NOW)
    assert calls==[({"fixture":5001},300)]
    assert report["v45_candidate_market"]["reason"]=="captured"
    assert report["new_source_bindings"]==["5001"]
    assert report["queries"]==1


def test_catalog_binds_staged_near_versions_without_extra_provider_calls(monkeypatch,tmp_path):
    from v42_research_trial import _components
    source=setup_fixture()
    source["kickoff_utc"]=(NOW+timedelta(hours=2)).isoformat()
    staged=dict(source,model_key="v8_near",forecast_id="staged_5001",
                input_digest="staged_digest_5001",captured_at_utc=(NOW-timedelta(minutes=20)).isoformat(),
                refresh_policy="v45-staged-freshness-v1")
    future=dict(staged,forecast_id="future_5001",captured_at_utc=(NOW+timedelta(minutes=1)).isoformat())
    monkeypatch.setattr(bulk,"read_latest",lambda root:{"earliest":source})
    monkeypatch.setattr("forecast_ledger.read_file_records",lambda *a,**k:[source,staged,future])
    monkeypatch.setattr(bulk,"original_model",lambda root,leg:leg)
    root=tmp_path/"market"
    sources=tmp_path/"sources"
    assert bulk._save_fixture_market(market_item(5001,source["kickoff_utc"]),clock=NOW,
                  fetched=(NOW-timedelta(minutes=2)).isoformat(),root=root,
                  query_date=NOW.date().isoformat())=="5001"
    report=bulk.bind_catalog(now=NOW,root=root,source_root=sources,original_root=tmp_path/"original")
    assert report["v8_checked"]==2
    assert len(report["new_bindings"])==2
    assert _components(source,provider_root=sources,cutoff=NOW)["market"]
    assert _components(staged,provider_root=sources,cutoff=NOW)["market"]
    assert not _components(future,provider_root=sources,cutoff=NOW)["market"]
    assert bulk.bind_catalog(now=NOW,root=root,source_root=sources,
                         original_root=tmp_path/"original")["new_bindings"]==[]


def test_candidate_priority_prefers_history_ready_version_over_earlier_unready_fixture(monkeypatch,tmp_path):
    old = dict(setup_fixture(), kickoff_utc=(NOW+timedelta(hours=2)).isoformat())
    ready = dict(old, forecast_id="ready_5001", input_digest="ready_digest",
                 model_key="v8_near", captured_at_utc=(NOW-timedelta(minutes=20)).isoformat())
    earlier = dict(old, fixture_id="5002", forecast_id="unready_5002",
                   home_team_id="201", away_team_id="202",
                   kickoff_utc=(NOW+timedelta(hours=1)).isoformat())
    monkeypatch.setattr("v44_live_evidence_diagnostics.history_status",
                        lambda row,*a: "ready" if row is ready else "missing_exact_history_receipt")
    monkeypatch.setattr("v42_research_trial._components",
                        lambda row,**k: {"market": {"existing":True} if row is old else None})
    calls=[]
    def fake(key,endpoint,params):
        calls.append(params)
        response=provider_response([market_item(5001,ready["kickoff_utc"])])
        response["metadata"]["provider"]="API-Football"
        return response
    result=bulk._candidate_market(tmp_path/"market",NOW,2,fake,"synthetic",lambda:NOW,
                                  tmp_path/"original",tmp_path/"sources",[earlier,old,ready])
    assert calls==[{"fixture":5001}]
    assert result["history_ready_at_selection"] is True
    assert result["history_ready_missing_market"]==1
    assert result["reason"]=="captured"
    assert bulk._day_count(tmp_path/"market",NOW)==1


def test_candidate_skips_conflicting_identity_and_already_covered_ready_version(monkeypatch,tmp_path):
    old=dict(setup_fixture(),kickoff_utc=(NOW+timedelta(hours=2)).isoformat())
    conflict=dict(old,forecast_id="conflict",home_team_id="999")
    covered=dict(old,fixture_id="5002",forecast_id="covered",home_team_id="201",away_team_id="202")
    unready=dict(covered,forecast_id="unready")
    monkeypatch.setattr("v44_live_evidence_diagnostics.history_status",
                        lambda row,*a: "missing_exact_history_receipt" if row is unready else "ready")
    monkeypatch.setattr("v42_research_trial._components",
                        lambda row,**k: {"market": {"existing":True} if row is covered else None})
    def forbidden(*args,**kwargs):
        raise AssertionError("Conflicting or already covered fixture must not consume requests")
    result=bulk._candidate_market(tmp_path/"market",NOW,2,forbidden,"synthetic",lambda:NOW,
                                  tmp_path/"original",tmp_path/"sources",[old,conflict,covered,unready])
    assert result["queries"]==0
    assert result["conflicting_fixture_identities"]==1
    assert result["history_ready_missing_market"]==0


def test_candidate_prefers_missing_supplement_over_already_xg_ready(monkeypatch,tmp_path):
    early=dict(setup_fixture(),kickoff_utc=(NOW+timedelta(hours=1)).isoformat())
    later=dict(early,fixture_id="5002",forecast_id="later_5002",
               input_digest="later_digest",home_team_id="201",away_team_id="202",
               kickoff_utc=(NOW+timedelta(hours=2)).isoformat())
    monkeypatch.setattr("v44_live_evidence_diagnostics.history_status",lambda *a:"ready")
    monkeypatch.setattr("v42_research_trial._components",
                        lambda row,**k:{"market":None,"xg":None})
    monkeypatch.setattr("v45_sportmonks_evidence.sportmonks_component",
                        lambda row,**k: {"reference":{"provider":"Sportmonks"}} if row is early else None)
    calls=[]
    def fake(key,endpoint,params):
        calls.append(params)
        response=provider_response([market_item(5002,later["kickoff_utc"])])
        response["metadata"]["provider"]="API-Football"
        return response
    result=bulk._candidate_market(tmp_path/"market",NOW,2,fake,"synthetic",lambda:NOW,
                                  tmp_path/"original",tmp_path/"sources",[early,later])
    assert calls==[{"fixture":5002}]
    assert result["history_ready_missing_market"]==2
    assert result["history_ready_missing_market_and_xg"]==1
    assert result["qualified_xg_already_available"] is False
    assert result["reason"]=="captured"
    assert bulk._day_count(tmp_path/"market",NOW)==1


def test_candidate_prioritizes_valid_preview_within_existing_quota(monkeypatch,tmp_path):
    from zoneinfo import ZoneInfo
    kickoff=NOW+timedelta(hours=2,minutes=40)
    target=dict(setup_fixture(),kickoff_utc=kickoff.isoformat())
    other=dict(target,fixture_id="5002",forecast_id="other",home_team_id="201",away_team_id="202")
    second=dict(target,fixture_id="5003",forecast_id="second",home_team_id="301",away_team_id="302")
    day=kickoff.astimezone(ZoneInfo("Australia/Sydney")).date().isoformat()
    folder=tmp_path/"v45_daily_selection"
    folder.mkdir()
    body={"sydney_date":day,"status":"provisional_preview","research_only":True,
          "official_frozen":False,"observed_at_utc":NOW.isoformat(),
          "decision_window_opens_utc":(kickoff-timedelta(hours=2)).isoformat(),
          "fixtures":[target,second]}
    path=folder/"status.json"
    def save(packet):
        path.write_text(json.dumps({"scan":{"days":{day:{"preview":packet}}}}))
    valid={**body,"preview_sha256":bulk._hash(body)}
    save(valid)
    keys=bulk._preview_market_keys(tmp_path/"original",NOW)
    assert ("5001",kickoff,"101","102") in keys
    assert ("5002",kickoff,"201","202") not in keys
    assert not bulk._preview_market_keys(tmp_path/"original",kickoff-timedelta(hours=2))
    save({**valid,"preview_sha256":"wrong"})
    assert not bulk._preview_market_keys(tmp_path/"original",NOW)
    save(valid)
    monkeypatch.setattr("v44_live_evidence_diagnostics.history_status",lambda *a:"ready")
    monkeypatch.setattr("v42_research_trial._components",lambda *a,**k:{"market":None,"xg":None})
    monkeypatch.setattr("v45_sportmonks_evidence.sportmonks_component",
                        lambda row,**k: {"reference":{"provider":"Sportmonks"}} if row is target else None)
    calls=[]
    def fake(key,endpoint,params):
        calls.append(params)
        response=provider_response([market_item(5001,kickoff)])
        response["metadata"]["provider"]="API-Football"
        return response
    result=bulk._candidate_market(tmp_path/"market",NOW,2,fake,"synthetic",lambda:NOW,
                                  tmp_path/"original",tmp_path/"sources",[other,target])
    assert calls==[{"fixture":5001}]
    assert result["preview_priority"] is True
    assert result["history_ready_preview_missing_market"]==1
    assert result["reason"]=="captured"
    assert bulk._day_count(tmp_path/"market",NOW)==1
    (folder/"sets").mkdir()
    (folder/"sets"/(day+".json")).write_text("{}")
    assert not bulk._preview_market_keys(tmp_path/"original",NOW)
