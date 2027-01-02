"""Sportmonks genuine xG: cross-provider identity, no leakage, no fake coverage."""
import json
from datetime import datetime,timedelta,timezone
from pathlib import Path

import requests

from sportmonks_xg_research import (
    _xg_pair, _matched_future, eligible_originals, parse_history, capture,
)

NOW=datetime(2032,8,16,10,tzinfo=timezone.utc)
KICK=NOW+timedelta(hours=20)


def original():
    return {
        "provider":"API-Football", "fixture_id":"321",
        "forecast_id":"original-xyz", "input_digest":"preserved-digest",
        "model_key":"v8", "home_team":"Home FC", "away_team":"Away United",
        "home_team_id":"11","away_team_id":"22",
        "captured_at_utc":(NOW-timedelta(hours=1)).isoformat(),
        "kickoff_utc":KICK.isoformat(),
    }


def next_match():
    return {
        "id":54321,"starting_at_timestamp":int(KICK.timestamp()),
        "participants":[
            {"id":31,"name":"Home FC","meta":{"location":"home"}},
            {"id":32,"name":"Away United","meta":{"location":"away"}},
        ],
    }


def historical(fid,at,home,away,xhome=1.4,xaway=0.8,state_id=5,
               xg_type=5304):
    return {
        "id":fid,"starting_at_timestamp":int(at.timestamp()),
        "state_id":state_id,
        "participants":[
            {"id":home,"name":"Alpha","meta":{"location":"home"}},
            {"id":away,"name":"Beta","meta":{"location":"away"}},
        ],
        "xgfixture":[
            {"fixture_id":fid,"type_id":xg_type,"participant_id":home,
             "location":"home","data":{"value":xhome}},
            {"fixture_id":fid,"type_id":xg_type,"participant_id":away,
             "location":"away","data":{"value":xaway}},
        ],
    }


def test_type_5304_only_with_both_verified_participants():
    item=historical(101,NOW-timedelta(days=3),31,80)
    assert _xg_pair(item)["home_xg"]==1.4
    assert _xg_pair(historical(101,NOW-timedelta(days=3),31,80,
                               xg_type=5305)) is None
    item["xgfixture"][0]["participant_id"]=999
    assert _xg_pair(item) is None


def test_cross_provider_match_rejects_wrong_teams_kickoff_and_ambiguity():
    right=next_match()
    assert _matched_future(original(),[right])=={
        "fixture_id":54321,"home_team_id":31,"away_team_id":32}
    wrong=next_match()
    wrong["participants"][1]["name"]="Different Club"
    assert _matched_future(original(),[wrong]) is None
    wrong_date=next_match()
    wrong_date["starting_at_timestamp"]+=1200
    assert _matched_future(original(),[wrong_date]) is None
    second=next_match()
    second["id"]=54322
    assert _matched_future(original(),[right,second]) is None


def test_only_finished_past_xg_without_future_leak():
    old=historical(100,NOW-timedelta(days=5),31,80)
    new=historical(101,NOW-timedelta(minutes=30),31,81)
    extra=historical(102,NOW-timedelta(days=6),31,82,state_id=7)
    wrong=historical(103,NOW-timedelta(days=7),66,67)
    rows=parse_history([old,new,extra,wrong],31,NOW,KICK)
    assert len(rows)==1
    assert rows[0]["sportmonks_fixture_id"]=="100"
    assert rows[0]["home_xg"]==1.4


def test_collect_source_matched_real_historical_xg_with_request_limit(tmp_path):
    calls=[]
    home=historical(900,NOW-timedelta(days=5),31,80)
    away=historical(901,NOW-timedelta(days=4),70,32)
    fixture=next_match()
    class Response:
        status_code=200
        def __init__(self,body):self.body=body
        def raise_for_status(self):pass
        def json(self):return self.body
    def get(url,**kwargs):
        calls.append((url,kwargs["params"]))
        if "/fixtures/date/" in url:
            return Response({"data":[fixture],"pagination":{"has_more":False}})
        if url.endswith("/31"):
            return Response({"data":[home]})
        if url.endswith("/32"):
            return Response({"data":[away]})
        raise AssertionError(url)
    env={"SPORTMONKS_XG_ENABLED":"true",
         "THIRD_FOOTBALL_API_KEY":"secret-value"}
    rows={("API-Football","321","v8"):original()}
    s=capture(now=NOW,root=tmp_path,originals=rows,
              environ=env,request=get,clock=lambda:NOW)
    assert s["reason"]=="genuine_sportmonks_xg_captured"
    assert s["captured"]==1
    assert s["requests_this_run"]==3
    assert s["daily_requests_used"]==3
    assert s["request_receipts"] == {"reserved":3, "outcome_recorded":3, "outcome_unknown":0}
    receipts = list((tmp_path/"request_outcomes"/NOW.date().isoformat()).glob("*.json"))
    assert len(receipts) == 3
    assert all(json.loads(p.read_text())["outcome"] == "response_received" for p in receipts)
    assert all("secret-value" not in p.read_text() for p in receipts)
    files=list((tmp_path/"forecasts").glob("*.json"))
    assert len(files)==1
    data=json.loads(files[0].read_text())
    assert data["source_input_digest"]=="preserved-digest"
    assert data["api_football_fixture_id"]=="321"
    assert data["sportmonks_fixture_id"]=="54321"
    assert data["historical_xg_home_count"]==1
    assert data["historical_xg_away_count"]==1
    assert {x["sportmonks_fixture_id"] for x in data["historical_xg"]}=={"900","901"}
    assert data["not_automatically_promoted"]
    assert "secret-value" not in json.dumps(s)
    assert "secret-value" not in files[0].read_text()
    assert "/fixtures/900" not in str(calls)
    # A scheduled retry cannot overwrite or requery the same forecast.
    second=capture(now=NOW+timedelta(minutes=15),root=tmp_path,
                   originals=rows,environ=env,request=get,
                   clock=lambda:NOW+timedelta(minutes=15))
    assert second["reason"]=="eligible_forecasts_already_checked"
    assert len(calls)==3


def test_missing_token_or_disabled_do_not_attempt_any_calls(tmp_path):
    def denied(*args,**kwargs):
        raise AssertionError("No request without token")
    env={"SPORTMONKS_XG_ENABLED":"true"}
    s=capture(now=NOW,root=tmp_path,originals=[original()],
              environ=env,request=denied)
    assert s["reason"]=="sportmonks_token_missing"
    assert s["token_present"] is False
    assert s["requests_this_run"]==0


def test_unsupported_addon_reports_uncertainty_and_never_fakes_xg(tmp_path):
    class Denied:
        status_code=403
        def raise_for_status(self):
            raise requests.HTTPError("403 subscription")
        def json(self):
            raise AssertionError("Should not inspect unapproved data")
    env={"SPORTMONKS_XG_ENABLED":"true","SPORTMONKS_API_TOKEN":"secret"}
    calls=[]
    def denied(*args,**kwargs):
        calls.append(True)
        return Denied()
    s=capture(now=NOW,root=tmp_path,originals=[original()],
              environ=env,request=denied)
    assert s["reason"]=="provider_access_subscription_or_network_error"
    assert not list((tmp_path/"forecasts").glob("*.json"))
    assert s["subscription_confirmed"] is False
    assert s["requests_this_run"]==1
    assert len(calls)==1
    assert "secret" not in json.dumps(s)


def test_quota_zero_makes_no_paid_calls(tmp_path):
    env={"SPORTMONKS_XG_ENABLED":"true","SPORTMONKS_API_TOKEN":"secret"}
    def no_call(*args,**kwargs):
        raise AssertionError("Quota exhausted")
    s=capture(now=NOW,root=tmp_path,originals=[original()],
              environ=env,request=no_call,daily_limit=0)
    assert s["reason"]=="daily_request_budget_exhausted"
    assert s["requests_this_run"]==0


def test_wrong_match_names_cannot_be_relabelled_as_xg(tmp_path):
    class Response:
        status_code=200
        def raise_for_status(self):pass
        def json(self):
            wrong=next_match()
            wrong["participants"][0]["name"]="Unrelated"
            return {"data":[wrong],"pagination":{"has_more":False}}
    calls=[]
    def fake(*args,**kwargs):
        calls.append(args[0])
        return Response()
    env={"SPORTMONKS_XG_ENABLED":"true","SPORTMONKS_API_TOKEN":"secret"}
    s=capture(now=NOW,root=tmp_path,originals=[original()],
              environ=env,request=fake,clock=lambda:NOW)
    assert s["reason"]=="no_unique_cross_provider_fixture_match"
    assert s["captured"]==0
    assert len(calls)==2  # Targeted search then fallback date scan.


def test_reviewed_aliases_match_actual_clubs_but_never_juniors():
    from sportmonks_xg_research import _team_key
    forecast=dict(original(),home_team="Coritiba",away_team="Santos")
    fixture=next_match()
    fixture["participants"][0]["name"]="Coritiba Foot Ball Club"
    fixture["participants"][1]["name"]="Santos FC"
    assert _matched_future(forecast,[fixture])=={
        "fixture_id":54321,"home_team_id":31,"away_team_id":32}
    fixture["participants"][1]["name"]="Santos U20"
    assert _matched_future(forecast,[fixture]) is None
    assert _team_key("Santos Laguna") != _team_key("Santos")


def test_filtered_pagination_finds_second_page_but_only_after_complete_scan(tmp_path):
    from sportmonks_xg_research import _query_pages
    fixture=next_match()
    calls=[]
    def call(url,params):
        calls.append(dict(params))
        if params["page"]==1:
            return {"data":[],"pagination":{"has_more":True}}
        return {"data":[fixture],"pagination":{"has_more":False}}
    found,reason,meta=_query_pages(original(),NOW,tmp_path,call)
    assert reason=="source_identity_matched"
    assert found["fixture_id"]==54321
    assert [x["page"] for x in calls]==[1,2]
    assert all(x["per_page"]==50 for x in calls)
    # Subsequent pass reuses persisted, timestamped pages instead of re-billing.
    def forbidden(*args,**kwargs):
        raise AssertionError("Replayed discovery should come from cache")
    repeat,why,rec=_query_pages(original(),NOW+timedelta(minutes=15),
                                tmp_path,forbidden)
    assert repeat==found
    assert why=="source_identity_matched"
    assert rec["cached_pages_used"]==2


def test_ambiguous_second_page_is_not_accepted_as_unique(tmp_path):
    from sportmonks_xg_research import _query_pages
    first=next_match()
    second=next_match()
    second["id"]=54322
    def call(url,params):
        return {"data":[first] if params["page"]==1 else [second],
                "pagination":{"has_more":params["page"]==1}}
    match,reason,_=_query_pages(original(),NOW,tmp_path,call)
    assert match is None
    assert reason=="ambiguous_cross_provider_fixture"


def test_nonexhaustive_paginated_scan_cannot_confirm_identity(tmp_path):
    from sportmonks_xg_research import _query_pages
    calls=[]
    def call(url,params):
        calls.append(params["page"])
        return {"data":[next_match()] if params["page"]==1 else [],
                "pagination":{"has_more":True}}
    found,reason,_=_query_pages(original(),NOW,tmp_path,call)
    assert found is None
    assert reason=="discovery_pagination_incomplete"
    assert len(calls)==8


def test_legacy_unmatched_marker_retries_after_cooldown_then_stops_at_three(tmp_path):
    env={"SPORTMONKS_XG_ENABLED":"true","SPORTMONKS_API_TOKEN":"secret"}
    forecast=original()
    marker=tmp_path/"attempts"/"API-Football_321_original-xyz.json"
    marker.parent.mkdir(parents=True,exist_ok=True)
    marker.write_text(json.dumps({"forecast_id":"original-xyz",
        "api_football_fixture_id":"321",
        "attempted_at_utc":(NOW-timedelta(hours=1)).isoformat()}))
    calls=[]
    class Response:
        status_code=200
        def raise_for_status(self): pass
        def json(self):
            return {"data":[],"pagination":{"has_more":False}}
    def empty(*args,**kwargs):
        calls.append(True)
        return Response()
    status=capture(now=NOW,root=tmp_path,originals=[forecast],
                   environ=env,request=empty,clock=lambda:NOW)
    assert status["attempt_number"]==2
    assert status["reason"]=="no_unique_cross_provider_fixture_match"
    assert len(calls)==2
    # Early return on the same frozen fixture: no extra API calls.
    again=capture(now=NOW+timedelta(minutes=10),root=tmp_path,
                  originals=[forecast],environ=env,request=empty,
                  clock=lambda:NOW+timedelta(minutes=10))
    assert again["reason"]=="eligible_forecasts_already_checked"
    assert len(calls)==2
    later=NOW+timedelta(minutes=50)
    third=capture(now=later,root=tmp_path,originals=[forecast],
                  environ=env,request=empty,clock=lambda:later)
    assert third["attempt_number"]==3
    assert third["reason"]=="no_unique_cross_provider_fixture_match"
    assert json.loads(marker.read_text())["terminal"]
    final=capture(now=later+timedelta(hours=2),root=tmp_path,
                  originals=[forecast],environ=env,request=empty,
                  clock=lambda:later+timedelta(hours=2))
    assert final["reason"]=="eligible_forecasts_already_checked"


def test_matching_other_forecast_never_reuses_wrong_team_alias(tmp_path):
    fake=next_match()
    fake["participants"][0]["name"]="Coritiba U20"
    fake["participants"][1]["name"]="Santos FC"
    forecast=dict(original(),home_team="Coritiba",away_team="Santos")
    assert _matched_future(forecast,[fake]) is None


def test_last_real_provider_error_survives_following_quota_only_runs(tmp_path):
    """Save safe cause, not only an overwritten 'daily budget exhausted'."""
    secret="DO-NOT-PERSIST-THIS-SECRET"
    env={"SPORTMONKS_XG_ENABLED":"true", "SPORTMONKS_API_TOKEN":secret}
    forecasts=[original(), dict(original(),fixture_id="322",
                                 forecast_id="original-second")]
    class Reply:
        status_code=200
        def raise_for_status(self): pass
        def json(self):
            return {"data":[], "message":"Subscription required "+secret}
    calls=[]
    def denied(*args,**kwargs):
        calls.append(1)
        return Reply()
    first=capture(now=NOW,root=tmp_path,originals=forecasts,
                  environ=env,request=denied,clock=lambda:NOW,daily_limit=1)
    assert first["reason"]=="provider_access_or_subscription"
    observation=first["last_provider_observation"]
    assert observation["response_shape"]["message_class"]=="provider_access_or_subscription"
    assert observation["requests_this_run"]==1
    receipts = list((tmp_path/"request_outcomes"/NOW.date().isoformat()).glob("*.json"))
    assert len(receipts) == 1
    receipt = json.loads(receipts[0].read_text())
    assert receipt["response_schema"]["message_class"] == "provider_access_or_subscription"
    assert secret not in receipts[0].read_text()
    assert secret not in json.dumps(first)
    later=NOW+timedelta(minutes=15)
    second=capture(now=later,root=tmp_path,originals=forecasts,
                   environ=env,request=denied,clock=lambda:later,daily_limit=1)
    assert second["reason"]=="daily_request_budget_exhausted"
    assert second["last_provider_observation"]==observation
    assert len(calls)==1
    assert json.loads((tmp_path/"last_provider_observation.json").read_text())==observation
    assert secret not in (tmp_path/"last_provider_observation.json").read_text()
    assert secret not in (tmp_path/"status.json").read_text()


def test_http_403_category_is_preserved_without_response_text(tmp_path):
    secret="PRIVATE-HTTP-TOKEN"
    env={"SPORTMONKS_XG_ENABLED":"true", "SPORTMONKS_API_TOKEN":secret}
    class Denied:
        status_code=403
        def raise_for_status(self):
            raise requests.HTTPError("Provider said "+secret,response=self)
    result=capture(now=NOW,root=tmp_path,originals=[original()],
                   environ=env,request=lambda *a,**k:Denied(),
                   clock=lambda:NOW)
    assert result["reason"]=="provider_access_subscription_or_network_error"
    assert result["http_status_category"]=="authentication_or_permission"
    assert result["last_provider_observation"]["http_status_category"]=="authentication_or_permission"
    assert result["last_provider_observation"]["access_stage"] == "fixture_discovery"
    assert result["last_provider_observation"]["access_http_status"] == 403
    receipts = list((tmp_path/"request_outcomes"/NOW.date().isoformat()).glob("*.json"))
    assert len(receipts) == 1
    receipt = json.loads(receipts[0].read_text())
    assert receipt["outcome"] == "request_exception"
    assert receipt["http_status_category"] == "authentication_or_permission"
    assert secret not in receipts[0].read_text()
    assert secret not in json.dumps(result)
    assert secret not in (tmp_path/"last_provider_observation.json").read_text()


def test_starter_scope_skips_outside_leagues_before_provider_call(tmp_path):
    outside = dict(original(), competition="BSA")
    calls = []
    def forbidden(*args, **kwargs):
        calls.append(True)
        raise AssertionError("Outside subscription must not consume calls")
    env = {"SPORTMONKS_XG_ENABLED": "true", "SPORTMONKS_API_TOKEN": "secret",
           "SPORTMONKS_XG_COMPETITIONS": "PL,PD,BL1,SA,FL1"}
    status = capture(now=NOW, root=tmp_path, originals=[outside], environ=env,
                     request=forbidden, clock=lambda: NOW)
    assert status["reason"] == "no_forecasts_in_configured_sportmonks_competitions"
    assert status["subscription_eligible_forecasts"] == 0
    assert status["requests_this_run"] == 0 and not calls


def test_starter_scope_uses_explicit_sportmonks_token(tmp_path):
    outside = dict(original(), competition="BSA", fixture_id="320")
    inside = dict(original(), competition="PL")
    class Denied:
        def raise_for_status(self):
            raise requests.HTTPError("denied")
    calls = []
    def get(url, **kwargs):
        calls.append(kwargs)
        return Denied()
    env = {"SPORTMONKS_XG_ENABLED": "true", "SPORTMONKS_API_TOKEN": "new-token",
           "THIRD_FOOTBALL_API_KEY": "legacy-token", "SPORTMONKS_XG_COMPETITIONS": "PL"}
    status = capture(now=NOW, root=tmp_path, originals=[outside, inside], environ=env,
                     request=get, clock=lambda: NOW)
    assert status["subscription_eligible_forecasts"] == 1
    assert status["selected_forecast_fixture_id"] == "321"
    assert len(calls) == 1
    assert calls[0]["headers"]["Authorization"] == "new-token"
    assert "new-token" not in json.dumps(status)


def test_history_pages_read_second_page_and_classify_provider_errors():
    from sportmonks_xg_research import _historical_pages
    calls = []
    shapes = []
    def call(url, params):
        calls.append(params)
        if params["page"] == 1:
            return {"data": [], "pagination": {"has_more": True}}
        return {"data": [historical(900,NOW-timedelta(days=4),31,80)],
                "pagination": {"has_more": False}}
    rows, status = _historical_pages("unused", call, shapes)
    assert status == "complete" and len(rows) == 1
    assert [p["page"] for p in calls] == [1,2]
    assert len(shapes) == 2
    rows, status = _historical_pages("unused",
        lambda *args: {"data": [], "message": "Subscription required PRIVATE"}, [])
    assert rows is None and status == "provider_access_or_subscription"


def test_history_cursor_and_bounded_partial():
    from sportmonks_xg_research import _historical_pages
    calls = []
    def call(url, params):
        calls.append(params)
        return {"data": [], "pagination": {"has_more": True, "next_cursor": "private"}}
    rows, status = _historical_pages("unused", call, [])
    assert rows == [] and status == "bounded_partial"
    assert len(calls) == 2
    assert calls[1]["cursor"] == "private" and "page" not in calls[1]


def test_daily_pair_priority_respects_exact_identity_and_existing_scope(tmp_path):
    from sportmonks_xg_research import prioritize_daily_legs
    from zoneinfo import ZoneInfo
    target = dict(original(), fixture_id="322", competition="PL")
    other = dict(original(), fixture_id="321", competition="SA")
    day = KICK.astimezone(ZoneInfo("Australia/Sydney")).date().isoformat()
    folder = tmp_path/"doubles"
    folder.mkdir()
    packet = {"mode":"prospective","status":"frozen_pre_kickoff",
              "sydney_date":day,"captured_at_utc":NOW.isoformat(),
              "first":target,"second":dict(target,fixture_id="999")}
    (folder/(day+".json")).write_text(json.dumps(packet))
    rows,count = prioritize_daily_legs([other,target],tmp_path,NOW)
    assert rows == [target,other] and count == 1
    wrong = dict(target,away_team_id="9999")
    rows,count = prioritize_daily_legs([other,wrong],tmp_path,NOW)
    assert rows == [other,wrong] and count == 0
    rows,count = prioritize_daily_legs([other],tmp_path,NOW)
    assert rows == [other] and count == 0
    rows,count = prioritize_daily_legs([other,target],tmp_path,KICK)
    assert rows == [other,target] and count == 0


def test_legacy_terminal_unmatched_gets_one_fresh_bounded_recheck(tmp_path):
    env={"SPORTMONKS_XG_ENABLED":"true","SPORTMONKS_API_TOKEN":"secret"}
    forecast=original()
    calls=[]
    class Reply:
        status_code=200
        def __init__(self, rows): self.rows=rows
        def raise_for_status(self): pass
        def json(self): return {"data":self.rows,"pagination":{"has_more":False}}
    def empty(*args,**kwargs):
        calls.append(True)
        return Reply([])
    # Populate negative discovery caches using the old matching scope.
    initial=capture(now=NOW,root=tmp_path,originals=[forecast],
                    environ=env,request=empty,clock=lambda:NOW,daily_limit=4)
    assert initial["reason"]=="no_unique_cross_provider_fixture_match"
    marker=tmp_path/"attempts"/"API-Football_321_original-xyz.json"
    old=json.loads(marker.read_text())
    old.pop("match_policy")
    old.update(attempt_count=3,terminal=True,
               next_retry_at_utc=NOW.isoformat())
    marker.write_text(json.dumps(old))
    assert len(calls)==2
    status=capture(now=NOW,root=tmp_path,originals=[forecast],
                   environ=env,request=empty,clock=lambda:NOW,daily_limit=4)
    assert status["reason"]=="no_unique_cross_provider_fixture_match"
    assert status["legacy_unmatched_recovery"] is True
    assert status["attempt_number"]==4
    assert status["requests_this_run"]==2
    assert status["fixture_discovery_cached_pages"]==0
    assert len(calls)==4
    again=NOW+timedelta(hours=1)
    status=capture(now=again,root=tmp_path,originals=[forecast],
                   environ=env,request=empty,clock=lambda:again,daily_limit=4)
    assert status["reason"]=="eligible_forecasts_already_checked"
    assert len(calls)==4


def test_reviewed_coventry_alias_preserves_exact_fixture_identity():
    row = dict(original(), home_team="Coventry", away_team="Ipswich")
    fixture = next_match()
    fixture["participants"][0]["name"] = "Coventry City"
    fixture["participants"][1]["name"] = "Ipswich Town"
    assert _matched_future(row, [fixture])["fixture_id"] == 54321
    wrong = next_match()
    wrong["participants"][0]["name"] = "Coventry City U21"
    wrong["participants"][1]["name"] = "Ipswich Town"
    assert _matched_future(row, [wrong]) is None
    fixture["starting_at_timestamp"] += 601
    assert _matched_future(row, [fixture]) is None


def test_reviewed_alias_recovery_is_exact_original_only_and_bounded(tmp_path):
    from sportmonks_xg_research import MATCH_POLICY
    fid = "a61b4ec5d6705741b68c6c78c7a7936885cbbe72fc89625c61b95bab3109aae6"
    row = dict(original(), fixture_id="1557491", forecast_id=fid,
               home_team="Coventry", away_team="Ipswich")
    folder = tmp_path / "attempts"
    folder.mkdir()
    marker = folder / ("API-Football_1557491_" + fid + ".json")
    previous = {"terminal": True, "attempt_count": 4,
                "last_reason": "no_unique_cross_provider_fixture_match",
                "match_policy": MATCH_POLICY, "next_retry_at_utc": NOW.isoformat()}
    marker.write_text(json.dumps(previous))
    env = {"SPORTMONKS_XG_ENABLED": "true", "SPORTMONKS_API_TOKEN": "synthetic"}
    calls = []
    class Reply:
        status_code = 200
        def raise_for_status(self): pass
        def json(self): return {"data": [], "pagination": {"has_more": False}}
    def get(*args, **kwargs):
        calls.append(True)
        return Reply()
    status = capture(now=NOW, root=tmp_path, originals=[row], environ=env,
                     request=get, clock=lambda: NOW, daily_limit=4)
    assert status["attempt_number"] == 5
    assert status["reason"] == "no_unique_cross_provider_fixture_match"
    assert len(calls) == 2
    later = NOW + timedelta(hours=1)
    status = capture(now=later, root=tmp_path, originals=[row], environ=env,
                     request=get, clock=lambda: later, daily_limit=4)
    assert status["reason"] == "eligible_forecasts_already_checked"
    assert len(calls) == 2
    # The same exhausted marker is not reopened for a different original.
    other = dict(row, forecast_id="different-original")
    (folder / "API-Football_1557491_different-original.json").write_text(json.dumps(previous))
    status = capture(now=later, root=tmp_path, originals=[other], environ=env,
                     request=get, clock=lambda: later, daily_limit=4)
    assert status["reason"] == "eligible_forecasts_already_checked"
    assert len(calls) == 2


def test_one_append_only_refresh_keeps_v45_xg_fresh(tmp_path):
    from v45_sportmonks_evidence import sportmonks_component
    root = tmp_path / "sportmonks_xg"
    kickoff = NOW + timedelta(hours=40)
    row = dict(original(), kickoff_utc=kickoff.isoformat())
    fixture = next_match()
    fixture["starting_at_timestamp"] = int(kickoff.timestamp())
    home = [historical(100+i, NOW-timedelta(days=i+3),
                       31 if i%2==0 else 80, 80 if i%2==0 else 31)
            for i in range(6)]
    away = [historical(200+i, NOW-timedelta(days=i+3),
                       70 if i%2==0 else 32, 32 if i%2==0 else 70)
            for i in range(6)]
    calls = []
    class Response:
        status_code = 200
        def __init__(self, rows): self.rows = rows
        def raise_for_status(self): pass
        def json(self): return {"data": self.rows, "pagination": {"has_more": False}}
    def get(url, **kwargs):
        calls.append(url)
        if "/fixtures/date/" in url:
            return Response([fixture])
        if url.endswith("/31"):
            return Response(home)
        if url.endswith("/32"):
            return Response(away)
        raise AssertionError(url)
    env = {"SPORTMONKS_XG_ENABLED": "true", "SPORTMONKS_API_TOKEN": "secret"}
    def run(at, daily_limit=36, max_per_run=8):
        return capture(now=at, root=root, originals=[row], environ=env,
                       request=get, clock=lambda:at, daily_limit=daily_limit,
                       max_per_run=max_per_run)
    assert run(NOW)["captured"] == 1
    original_path = next((root/"forecasts").glob("*.json"))
    original_bytes = original_path.read_bytes()
    assert run(NOW+timedelta(hours=1))["requests_this_run"] == 0
    later = NOW+timedelta(hours=25)
    assert sportmonks_component(row, root=tmp_path, cutoff=later) is None
    assert run(later, daily_limit=0)["reason"] == "daily_request_budget_exhausted"
    before_calls = len(calls)
    for limit, cap, reason in ((36, 0, "run_request_budget_exhausted"),
                               (1, 8, "insufficient_budget_for_complete_refresh"),
                               (36, 1, "insufficient_budget_for_complete_refresh")):
        report = run(later, daily_limit=limit, max_per_run=cap)
        assert report["reason"] == reason
        assert report["requests_this_run"] == 0
        assert not list((root/"attempts").glob("*_refresh.json"))
    assert len(calls) == before_calls
    assert not list((root/"refreshes").glob("*.json"))
    refreshed = run(later)
    assert refreshed["captured"] == 1 and refreshed["fresh_xg_refresh"]
    assert refreshed["daily_requests_used"] <= 36
    assert original_path.read_bytes() == original_bytes
    assert len(list((root/"refreshes").glob("*.json"))) == 1
    before = sportmonks_component(row, root=tmp_path, cutoff=NOW+timedelta(hours=1))
    after = sportmonks_component(row, root=tmp_path, cutoff=later)
    assert "/forecasts/" in before["reference"]["path"]
    assert "/refreshes/" in after["reference"]["path"]
    assert after["value"]["ready"]
    count = len(calls)
    assert run(later+timedelta(hours=1))["requests_this_run"] == 0
    assert len(calls) == count
    assert sportmonks_component(row, root=tmp_path, cutoff=kickoff) is None


def test_refresh_incomplete_venue_even_before_expiry(tmp_path,monkeypatch):
    import sportmonks_xg_research as collector
    row=original()
    row["kickoff_utc"]=(NOW+timedelta(hours=12)).isoformat()
    packet={"captured_at_utc":NOW.isoformat(),
            "sportmonks_home_team_id":"31","sportmonks_away_team_id":"32",
            "historical_xg":[
                {"home_team_id":"31" if i<2 else "80","away_team_id":"80" if i<2 else "31",
                 "home_xg":1.2,"away_xg":1.1} for i in range(6)]+[
                {"home_team_id":"70" if i<3 else "32","away_team_id":"32" if i<3 else "70",
                 "home_xg":1.2,"away_xg":1.1} for i in range(6)]}
    monkeypatch.setattr(collector,"validate_packet",lambda *a:{"valid":True})
    path=tmp_path/"original.json"
    marker=tmp_path/"attempt.json"
    path.write_text(json.dumps(packet))
    assert collector._refresh_candidate(path,marker,row,NOW) is None
    later=NOW+timedelta(minutes=collector.RETRY_MINUTES)
    assert collector._refresh_candidate(path,marker,row,later)==packet
    packet["historical_xg"][2].update(home_team_id="31",away_team_id="80")
    path.write_text(json.dumps(packet))
    assert collector._refresh_candidate(path,marker,row,later) is None
    packet["historical_xg"][2].update(home_team_id="80",away_team_id="31")
    path.write_text(json.dumps(packet))
    marker.write_text("{}")
    assert collector._refresh_candidate(path,marker,row,later) is None


def test_refresh_extends_only_deficient_venue_with_existing_budget(tmp_path):
    from v45_sportmonks_evidence import sportmonks_component
    root = tmp_path / "sportmonks_xg"
    kickoff = NOW + timedelta(hours=40)
    row = dict(original(), kickoff_utc=kickoff.isoformat())
    fixture = next_match()
    fixture["starting_at_timestamp"] = int(kickoff.timestamp())
    home = [historical(100+i, NOW-timedelta(days=i+3),
                       31 if i<2 else 80, 80 if i<2 else 31)
            for i in range(6)]
    away = [historical(200+i, NOW-timedelta(days=i+3),
                       70 if i<3 else 32, 32 if i<3 else 70)
            for i in range(6)]
    later = NOW+timedelta(hours=25)
    older_since = (later-timedelta(days=180)).date().isoformat()
    older_until = (later-timedelta(days=91)).date().isoformat()
    extra = historical(999, later-timedelta(days=100),31,80)
    calls = []
    class Response:
        status_code = 200
        def __init__(self, rows): self.rows=rows
        def raise_for_status(self): pass
        def json(self): return {"data": self.rows, "pagination": {"has_more":False}}
    def get(url, **kwargs):
        calls.append(url)
        if "/fixtures/date/" in url: return Response([fixture])
        if f"/between/{older_since}/{older_until}/" in url:
            assert url.endswith("/31")
            return Response([extra])
        if url.endswith("/31"): return Response(home)
        if url.endswith("/32"): return Response(away)
        raise AssertionError(url)
    env={"SPORTMONKS_XG_ENABLED":"true","SPORTMONKS_API_TOKEN":"synthetic"}
    def run(at):
        return capture(now=at,root=root,originals=[row],environ=env,
                       request=get,clock=lambda:at,daily_limit=36)
    assert run(NOW)["captured"]==1
    path=next((root/"forecasts").glob("*.json"))
    before=path.read_bytes()
    assert sportmonks_component(row,root=tmp_path,cutoff=NOW+timedelta(hours=1)) is None
    refreshed=run(later)
    assert refreshed["captured"]==1 and refreshed["fresh_xg_refresh"]
    assert refreshed["venue_qualified_both_teams"]
    assert refreshed["historical_xg_venue_counts"]=={"home":3,"away":3}
    assert refreshed["requests_this_run"]<=8
    assert sum(f"/between/{older_since}/{older_until}/" in u for u in calls)==1
    assert path.read_bytes()==before
    assert sportmonks_component(row,root=tmp_path,cutoff=later)["value"]["ready"]


def test_batch_reuses_remaining_http_budget_and_preserves_fixture_diagnostics(tmp_path,monkeypatch):
    import sportmonks_xg_research as collector
    calls=[]
    def fake(**kwargs):
        calls.append(kwargs["max_per_run"])
        second=len(calls)==2
        return {"requests_this_run":4 if second else 3,
                "daily_request_limit":36,"daily_requests_used":7 if second else 3,
                "captured":1,"matched_historical_xg_fixtures":20,
                "matched_future_fixtures":1,"reason":"genuine_sportmonks_xg_captured",
                "selected_forecast_fixture_id":"322" if second else "321",
                "venue_qualified_both_teams":True}
    monkeypatch.setattr(collector,"capture",fake)
    report=collector.capture_batch(now=NOW,clock=lambda:NOW,root=tmp_path)
    assert calls==[8,5]
    assert report["requests_this_run"]==7 and report["captured"]==2
    assert report["daily_requests_used"]==7
    assert [x["selected_forecast_fixture_id"] for x in report["batch_attempts"]]==["321","322"]
    assert json.loads((tmp_path/"status.json").read_text())==report


def test_batch_does_not_retry_failed_first_or_exceed_remaining_budget(tmp_path,monkeypatch):
    import sportmonks_xg_research as collector
    for first in (
        {"requests_this_run":3,"captured":0,"daily_requests_used":3},
        {"requests_this_run":4,"captured":1,"daily_requests_used":4},
        {"requests_this_run":3,"captured":1,"daily_requests_used":33},
    ):
        calls=[]
        def fake(**kwargs):
            calls.append(kwargs["max_per_run"])
            return {"daily_request_limit":36,"matched_historical_xg_fixtures":0,
                    "matched_future_fixtures":0,"reason":"synthetic",**first}
        monkeypatch.setattr(collector,"capture",fake)
        result=collector.capture_batch(now=NOW,clock=lambda:NOW,root=tmp_path)
        assert calls==[8]
        assert result["requests_this_run"]==first["requests_this_run"]


def test_batch_can_use_remaining_budget_after_identity_miss(tmp_path, monkeypatch):
    import sportmonks_xg_research as collector
    calls = []
    def fake(**kwargs):
        calls.append(kwargs["max_per_run"])
        second = len(calls) == 2
        return {"requests_this_run": 3 if second else 2,
                "daily_request_limit": 36, "daily_requests_used": 5 if second else 2,
                "captured": int(second), "matched_historical_xg_fixtures": 20 if second else 0,
                "matched_future_fixtures": int(second),
                "reason": "genuine_sportmonks_xg_captured" if second else "no_unique_cross_provider_fixture_match",
                "selected_forecast_fixture_id": "322" if second else "321",
                "subscription_confirmed": second}
    monkeypatch.setattr(collector, "capture", fake)
    report = collector.capture_batch(now=NOW, clock=lambda: NOW, root=tmp_path)
    assert calls == [8, 6]
    assert report["captured"] == 1
    assert report["requests_this_run"] == 5
    assert report["daily_requests_used"] == 5
    assert report["successful_fixture_ids"] == ["322"]
    assert report["batch_outcome"] == "partial_success"


def test_batch_identity_miss_never_continues_without_safe_remaining_budget(tmp_path, monkeypatch):
    import sportmonks_xg_research as collector
    for reason, used, request_count in (
        ("no_unique_cross_provider_fixture_match", 32, 2),
        ("no_unique_cross_provider_fixture_match", 4, 4),
        ("no_unique_cross_provider_fixture_match", 0, 0),
        ("ambiguous_cross_provider_fixture", 2, 2),
        ("provider_access_or_subscription", 2, 2),
        ("request_budget_exhausted_mid_research", 2, 2),
    ):
        calls = []
        def fake(**kwargs):
            calls.append(kwargs["max_per_run"])
            return {"requests_this_run": request_count, "daily_request_limit": 36,
                    "daily_requests_used": used, "captured": 0,
                    "matched_historical_xg_fixtures": 0, "matched_future_fixtures": 0,
                    "reason": reason}
        monkeypatch.setattr(collector, "capture", fake)
        report = collector.capture_batch(now=NOW, clock=lambda: NOW, root=tmp_path)
        assert calls == [8]
        assert report["requests_this_run"] == request_count


def test_discovery_rejects_provider_denial_even_with_pagination_or_data():
    from sportmonks_xg_research import _decode_page, _historical_pages
    for message, expected in (
        ("Subscription required PRIVATE", "provider_access_or_subscription"),
        ("Rate limit exceeded PRIVATE", "provider_quota_or_rate_limit"),
        ("Invalid filter PRIVATE", "provider_invalid_request"),
    ):
        for payload in (
            {"data": [], "pagination": {"has_more": False}, "message": message},
            {"data": [next_match()], "pagination": {"has_more": True}, "message": message},
            {"message": message},
        ):
            rows, state, reason, diag = _decode_page(payload, 1)
            assert rows is None and state is None and reason == expected
            assert "PRIVATE" not in json.dumps(diag)
            rows, reason = _historical_pages("unused", lambda *a: payload, [])
            assert rows is None and reason == expected


def test_structured_subscription_denial_respects_long_cooldown(tmp_path):
    env = {"SPORTMONKS_XG_ENABLED": "true", "SPORTMONKS_API_TOKEN": "PRIVATE"}
    calls = []
    class Reply:
        status_code = 200
        def raise_for_status(self): pass
        def json(self):
            return {"data": [], "message": "Subscription required",
                    "pagination": {"has_more": False}}
    def denied(*args, **kwargs):
        calls.append(1)
        return Reply()
    first = capture(now=NOW, root=tmp_path, originals=[original()],
                    environ=env, request=denied, clock=lambda: NOW, daily_limit=4)
    assert first["reason"] == "provider_access_or_subscription"
    attempt = json.loads(next((tmp_path / "attempts").glob("*.json")).read_text())
    assert datetime.fromisoformat(attempt["next_retry_at_utc"]) == NOW + timedelta(hours=24)
    later = NOW + timedelta(minutes=46)
    second = capture(now=later, root=tmp_path, originals=[original()],
                     environ=env, request=denied, clock=lambda: later, daily_limit=4)
    assert second["requests_this_run"] == 0
    assert second["daily_requests_used"] == 1
    assert len(calls) == 1
    assert not list((tmp_path / "forecasts").glob("*.json"))


def test_malformed_receipt_is_not_a_completed_request(tmp_path):
    day = NOW.date().isoformat()
    requests_dir = tmp_path/"requests"/day
    outcomes = tmp_path/"request_outcomes"/day
    requests_dir.mkdir(parents=True)
    outcomes.mkdir(parents=True)
    for i in range(4):
        name=f"{i:03d}_sportmonks.json"
        (requests_dir/name).write_text(json.dumps({"reserved_at_utc":NOW.isoformat()}))
    (outcomes/"000_sportmonks.json").write_text("{truncated")
    (outcomes/"001_sportmonks.json").write_text(json.dumps({
        "reservation":"different.json","outcome":"request_or_decode_error",
        "completed_at_utc":NOW.isoformat()}))
    (outcomes/"002_sportmonks.json").write_text(json.dumps({
        "reservation":"002_sportmonks.json","outcome":"request_exception",
        "http_status_category":"rate_limited","completed_at_utc":NOW.isoformat()}))
    (outcomes/"003_sportmonks.json").write_text(json.dumps({
        "reservation":"003_sportmonks.json","outcome":"request_or_decode_error",
        "completed_at_utc":(NOW+timedelta(hours=1)).isoformat()}))
    result=capture(now=NOW,clock=lambda:NOW,root=tmp_path,environ={})
    assert result["request_receipts"]=={"reserved":4,"outcome_recorded":1,"outcome_unknown":3}
    assert result["invalid_request_outcomes"]==3
    assert result["daily_requests_used"]==4


def test_single_capture_does_not_reserve_new_request_after_utc_midnight(tmp_path):
    start=NOW.replace(hour=23,minute=59,second=59)
    current=[start]
    calls=[]
    class Reply:
        status_code=200
        def raise_for_status(self): pass
        def json(self): return {"data":[next_match()],"pagination":{"has_more":False}}
    def get(*args,**kwargs):
        calls.append(1)
        current[0]=start+timedelta(seconds=2)
        return Reply()
    report=capture(now=start,clock=lambda:current[0],root=tmp_path,
        originals=[original()],environ={"SPORTMONKS_XG_ENABLED":"true",
        "SPORTMONKS_API_TOKEN":"test-secret"},request=get,daily_limit=36)
    assert calls==[1]
    assert report["request_budget_day_changed"] is True
    assert report["captured"]==0
    assert report["requests_this_run"]==1
    assert report["request_receipts"]=={"reserved":1,"outcome_recorded":1,"outcome_unknown":0}
    assert not (tmp_path/"requests"/current[0].date().isoformat()).exists()


def test_batch_success_is_not_erased_by_later_identity_miss(tmp_path,monkeypatch):
    import sportmonks_xg_research as collector
    calls=[]
    def fake(**kwargs):
        calls.append(kwargs["max_per_run"])
        first=len(calls)==1
        return {"requests_this_run":2,"daily_request_limit":36,
                "daily_requests_used":2 if first else 4,"captured":int(first),
                "matched_historical_xg_fixtures":20 if first else 0,
                "matched_future_fixtures":int(first),
                "reason":"genuine_sportmonks_xg_captured" if first else "no_unique_cross_provider_fixture_match",
                "subscription_confirmed":first,
                "selected_forecast_fixture_id":"321" if first else "322"}
    monkeypatch.setattr(collector,"capture",fake)
    report=collector.capture_batch(now=NOW,clock=lambda:NOW,root=tmp_path)
    assert calls==[8,6]
    assert report["batch_outcome"]=="partial_success"
    assert report["captured"]==1 and report["subscription_confirmed"] is True
    assert report["successful_fixture_ids"]==["321"]
    assert report["reason"]=="no_unique_cross_provider_fixture_match"
    assert report["requests_this_run"]==4
    assert json.loads((tmp_path/"status.json").read_text())==report


def test_archived_bournemouth_brighton_names_match_only_exact_senior_fixture():
    from copy import deepcopy
    kickoff=datetime(2026,12,2,20,15,tzinfo=timezone.utc)
    row=dict(original(), fixture_id="1557488", home_team="Bournemouth",
             away_team="Brighton", kickoff_utc=kickoff.isoformat())
    fixture={"id":19722083,"starting_at_timestamp":int(kickoff.timestamp()),
             "participants":[{"id":78,"name":"Brighton & Hove Albion",
                              "meta":{"location":"away"}},
                             {"id":52,"name":"AFC Bournemouth",
                              "meta":{"location":"home"}}]}
    assert _matched_future(row,[fixture])=={
        "fixture_id":19722083,"home_team_id":52,"away_team_id":78}
    for index,name in [(0,"Brighton & Hove Albion U21"),
                       (1,"AFC Bournemouth Women"),
                       (1,"Bournemouth reserves"),
                       (0,"Brighton and Hove Albion U18")]:
        wrong=deepcopy(fixture)
        wrong["participants"][index]["name"]=name
        assert _matched_future(row,[wrong]) is None
    wrong=deepcopy(fixture)
    wrong["starting_at_timestamp"]+=301
    assert _matched_future(row,[wrong]) is None
    wrong=deepcopy(fixture)
    wrong["participants"][0]["meta"]["location"]="home"
    assert _matched_future(row,[wrong]) is None
    duplicate=deepcopy(fixture)
    duplicate["id"]=19722084
    assert _matched_future(row,[fixture,duplicate]) is None


def test_previous_success_survives_idle_run_and_legacy_partial_batch(tmp_path):
    from sportmonks_xg_research import _successful_xg_observation
    old = {"at_utc": NOW.isoformat(), "captured": 1, "subscription_confirmed": False,
           "reason": "no_unique_cross_provider_fixture_match",
           "batch_attempts": [
               {"captured": 1, "reason": "genuine_sportmonks_xg_captured",
                "selected_forecast_fixture_id": "321",
                "historical_xg_team_counts": {"home": 10, "away": 10},
                "historical_xg_venue_counts": {"home": 5, "away": 5},
                "venue_qualified_both_teams": True},
               {"captured": 0, "reason": "no_unique_cross_provider_fixture_match",
                "selected_forecast_fixture_id": "322"}]}
    (tmp_path/"status.json").write_text(json.dumps(old))
    expected = _successful_xg_observation(old, NOW)
    assert expected["fixture_id"] == "321"
    assert expected["venue_qualified_both_teams"] is True
    for offset in (1, 2):
        later = NOW + timedelta(minutes=offset)
        report = capture(now=later, clock=lambda: later, root=tmp_path,
                         environ={}, originals=[])
        assert report["requests_this_run"] == 0
        assert report["last_successful_xg_capture"] == expected
        assert report["subscription_confirmed"] is False
        assert report["subscription_entitlement_verified"] is False


def test_success_observation_rejects_future_and_inconsistent_counts():
    from sportmonks_xg_research import _successful_xg_observation
    prior = {"reported_at_utc": NOW.isoformat(), "fixture_id": "321",
             "historical_xg_team_counts": {"home": 10, "away": 10},
             "historical_xg_venue_counts": {"home": 5, "away": 5},
             "venue_qualified_both_teams": True}
    assert _successful_xg_observation({"last_successful_xg_capture": prior}, NOW) == prior
    for changed in (
        {"reported_at_utc": (NOW+timedelta(seconds=1)).isoformat()},
        {"historical_xg_venue_counts": {"home": 11, "away": 5}},
        {"venue_qualified_both_teams": False},
        {"fixture_id": "invalid"},
    ):
        assert _successful_xg_observation(
            {"last_successful_xg_capture": dict(prior, **changed)}, NOW) is None


def test_matching_fixture_rejects_same_id_contradictory_team_observation():
    from copy import deepcopy
    right = next_match()
    conflict = deepcopy(right)
    conflict["participants"][1]["name"] = "Different Club"
    for rows in ([right, conflict], [conflict, right]):
        assert _matched_future(original(), rows) is None
    conflict = deepcopy(right)
    conflict["participants"][1]["id"] = 999
    assert _matched_future(original(), [right, conflict]) is None
    assert _matched_future(original(), [right, deepcopy(right)]) is not None


def test_unrelated_conflict_or_malformed_participant_does_not_hide_valid_match():
    from copy import deepcopy
    right = next_match()
    other = deepcopy(right)
    other["id"] = 54322
    other["participants"][0]["name"] = "Other Home"
    conflict = deepcopy(other)
    conflict["participants"][1]["name"] = "Other Away"
    malformed = deepcopy(other)
    malformed["participants"][0]["meta"] = "invalid"
    assert _matched_future(original(), [other, conflict, malformed, right]) == {
        "fixture_id": 54321, "home_team_id": 31, "away_team_id": 32}


def test_reviewed_newcastle_and_barcelona_aliases_require_exact_fixture_identity():
    for home, away, sm_home, sm_away, fid in (
            ("Newcastle", "Manchester United", "Newcastle United", "Manchester United", 19722075),
            ("Barcelona", "Atletico Madrid", "FC Barcelona", "Atlético de Madrid", 19732516)):
        forecast = dict(original(), home_team=home, away_team=away)
        fixture = next_match()
        fixture["id"] = fid
        fixture["participants"][0]["name"] = sm_home
        fixture["participants"][1]["name"] = sm_away
        assert _matched_future(forecast, [fixture]) == {
            "fixture_id": fid, "home_team_id": 31, "away_team_id": 32}
        assert _matched_future(forecast, [fixture, dict(fixture, id=fid+100)]) is None
        fixture["participants"][0]["name"] = sm_home+" U21"
        assert _matched_future(forecast, [fixture]) is None
        fixture["participants"][0]["name"] = sm_home
        fixture["participants"][1]["name"] = sm_away+" Women"
        assert _matched_future(forecast, [fixture]) is None
        fixture["participants"][1]["name"] = sm_away
        fixture["starting_at_timestamp"] += 600
        assert _matched_future(forecast, [fixture]) is None


def test_first_capture_preserves_older_venue_rows_before_sample_cap(tmp_path):
    from v45_sportmonks_evidence import sportmonks_component
    root=tmp_path/"sportmonks_xg"
    # Twelve newer opposite-venue matches and three older target-venue
    # observations. Old truncation incorrectly discarded every venue row.
    home=[historical(1000+i,NOW-timedelta(days=i+3),80,31) for i in range(12)]
    home += [historical(1100+i,NOW-timedelta(days=i+20),31,80) for i in range(3)]
    away=[historical(2000+i,NOW-timedelta(days=i+3),32,70) for i in range(12)]
    away += [historical(2100+i,NOW-timedelta(days=i+20),70,32) for i in range(3)]
    # Genuine provider observations beyond the model's existing admissible
    # range must not consume the sample or falsely count toward readiness.
    home.insert(0,historical(999,NOW-timedelta(days=2),31,80,xhome=9))
    calls=[]
    class Response:
        status_code=200
        def __init__(self, rows): self.rows=rows
        def raise_for_status(self): pass
        def json(self): return {"data":self.rows,"pagination":{"has_more":False}}
    def get(url, **kwargs):
        calls.append(url)
        if "/fixtures/date/" in url: return Response([next_match()])
        if url.endswith("/31"): return Response(home)
        if url.endswith("/32"): return Response(away)
        raise AssertionError(url)
    env={"SPORTMONKS_XG_ENABLED":"true","SPORTMONKS_API_TOKEN":"synthetic"}
    row=original()
    report=capture(now=NOW,root=root,originals=[row],environ=env,
                   request=get,clock=lambda:NOW,daily_limit=36)
    assert report["captured"]==1
    assert report["requests_this_run"]==len(calls)==3
    assert report["venue_qualified_both_teams"] is True
    assert report["historical_xg_team_counts"]=={"home":12,"away":12}
    assert report["historical_xg_venue_counts"]=={"home":3,"away":3}
    packet=json.loads(next((root/"forecasts").glob("*.json")).read_text())
    assert len(packet["historical_xg"])==24
    assert all(x["home_xg"]<=8 and x["away_xg"]<=8 for x in packet["historical_xg"])
    component=sportmonks_component(row,root=tmp_path,cutoff=NOW+timedelta(minutes=1))
    assert component["value"]["ready"] is True


def test_venue_sample_rejects_conflicting_and_post_cutoff_rows():
    good=historical(3100,NOW-timedelta(days=5),31,80)
    conflict=historical(3100,NOW-timedelta(days=5),31,80,xhome=2.5)
    future=historical(3101,NOW+timedelta(hours=1),31,80)
    extreme=historical(3102,NOW-timedelta(days=6),31,80,xhome=9)
    valid=historical(3103,NOW-timedelta(days=7),31,80)
    rows=parse_history([good,conflict,future,extreme,valid],31,NOW,KICK,venue_side="home")
    assert [r["sportmonks_fixture_id"] for r in rows]==["3103"]



def test_expiring_xg_renewal_precedes_discovery_without_crossing_daily_tier(tmp_path, monkeypatch):
    import sportmonks_xg_research as collector
    kickoff=NOW+timedelta(hours=14)
    earlier=dict(original(),fixture_id="100",kickoff_utc=(NOW+timedelta(hours=8)).isoformat())
    renewal=dict(original(),fixture_id="200",kickoff_utc=kickoff.isoformat())
    frozen=dict(original(),fixture_id="300",kickoff_utc=kickoff.isoformat())
    folder=tmp_path/"forecasts"
    folder.mkdir()
    name="API-Football_200_original-xyz.json"
    path=folder/name
    path.write_text("{}")
    packet={"captured_at_utc":(NOW-timedelta(hours=16)).isoformat()}
    monkeypatch.setattr(collector,"_refresh_candidate",lambda *a:packet)
    rows,count=collector.prioritize_expiring_xg([frozen,earlier,renewal],tmp_path,NOW,1)
    assert rows==[frozen,renewal,earlier] and count==1
    rows,count=collector.prioritize_expiring_xg([earlier,renewal],tmp_path,NOW)
    assert rows==[renewal,earlier] and count==1
    # A completed refresh must never be scheduled again.
    refreshed=tmp_path/"refreshes"
    refreshed.mkdir()
    (refreshed/name).write_text("{}")
    rows,count=collector.prioritize_expiring_xg([earlier,renewal],tmp_path,NOW)
    assert rows==[earlier,renewal] and count==0
    (refreshed/name).unlink()
    packet["captured_at_utc"]=NOW.isoformat()
    rows,count=collector.prioritize_expiring_xg([earlier,renewal],tmp_path,NOW)
    assert rows==[earlier,renewal] and count==0


def test_reviewed_roma_and_alaves_aliases_preserve_senior_identity():
    for home, away, source_home, source_away in (
        ("Bologna", "AS Roma", "Bologna", "Roma"),
        ("Alaves", "Espanyol", "Deportivo Alavés", "Espanyol"),
    ):
        row = dict(original(), home_team=home, away_team=away)
        fixture = next_match()
        fixture["participants"][0]["name"] = source_home
        fixture["participants"][1]["name"] = source_away
        assert _matched_future(row, [fixture]) == {"fixture_id": 54321, "home_team_id": 31, "away_team_id": 32}
        fixture["participants"][0]["name"] += " U21"
        assert _matched_future(row, [fixture]) is None
        fixture["participants"][0]["name"] = source_home
        fixture["starting_at_timestamp"] += 601
        assert _matched_future(row, [fixture]) is None


def test_roma_reviewed_recovery_is_one_retry_for_exact_original(tmp_path):
    from sportmonks_xg_research import MATCH_POLICY
    fid = "51853663a6591446854fcd36e43201997e303ff7e330a86acb87eeed5979da7d"
    row = dict(original(), fixture_id="1550218", forecast_id=fid,
               home_team="Bologna", away_team="AS Roma")
    folder = tmp_path / "attempts"
    folder.mkdir()
    marker = folder / ("API-Football_1550218_" + fid + ".json")
    previous = {"terminal": True, "attempt_count": 3,
                "last_reason": "no_unique_cross_provider_fixture_match",
                "match_policy": MATCH_POLICY, "next_retry_at_utc": NOW.isoformat()}
    marker.write_text(json.dumps(previous))
    env = {"SPORTMONKS_XG_ENABLED": "true", "SPORTMONKS_API_TOKEN": "synthetic"}
    calls = []
    class Reply:
        status_code = 200
        def raise_for_status(self): pass
        def json(self): return {"data": [], "pagination": {"has_more": False}}
    def get(*args, **kwargs):
        calls.append(True)
        return Reply()
    status = capture(now=NOW, root=tmp_path, originals=[row], environ=env,
                     request=get, clock=lambda: NOW, daily_limit=4)
    assert status["attempt_number"] == 4
    assert status["reason"] == "no_unique_cross_provider_fixture_match"
    assert len(calls) == 2
    later = NOW + timedelta(hours=1)
    status = capture(now=later, root=tmp_path, originals=[row], environ=env,
                     request=get, clock=lambda: later, daily_limit=4)
    assert status["reason"] == "eligible_forecasts_already_checked"
    assert len(calls) == 2
    other = dict(row, forecast_id="different-original")
    (folder / "API-Football_1550218_different-original.json").write_text(json.dumps(previous))
    status = capture(now=later, root=tmp_path, originals=[other], environ=env,
                     request=get, clock=lambda: later, daily_limit=4)
    assert status["reason"] == "eligible_forecasts_already_checked"
    assert len(calls) == 2


def test_v45_preview_prioritizes_only_exact_eligible_legs(tmp_path):
    from sportmonks_xg_research import prioritize_daily_legs
    from v44_early_history import digest
    from zoneinfo import ZoneInfo
    root=tmp_path/"v10_prospective"
    target=dict(original(),fixture_id="322",competition="PL")
    other=dict(original(),fixture_id="321",competition="SA")
    second=dict(target,fixture_id="323",home_team_id="7777",away_team_id="8888")
    day=KICK.astimezone(ZoneInfo("Australia/Sydney")).date().isoformat()
    folder=tmp_path/"v45_daily_selection"/"first_previews"
    folder.mkdir(parents=True)
    body={"sydney_date":day,"observed_at_utc":NOW.isoformat(),
          "status":"provisional_preview","official_frozen":False,"research_only":True,
          "fixtures":[target,second]}
    path=folder/(day+".json")
    path.write_text(json.dumps({**body,"preview_sha256":digest(body)}))
    assert prioritize_daily_legs([other,target],root,NOW)==([target,other],1)
    wrong=dict(target,away_team_id="9999")
    assert prioritize_daily_legs([other,wrong],root,NOW)==([other,wrong],0)
    assert prioritize_daily_legs([other],root,NOW)==([other],0)
    path.write_text(json.dumps({**body,"preview_sha256":"invalid"}))
    assert prioritize_daily_legs([other,target],root,NOW)==([other,target],0)
    path.write_text(json.dumps({**body,"preview_sha256":digest(body)}))
    sets=folder.parent/"sets"
    sets.mkdir()
    (sets/(day+".json")).write_text("{}")
    assert prioritize_daily_legs([other,target],root,NOW)==([other,target],0)


def test_history_denial_after_discovery_reports_stage_and_code_without_retry(tmp_path):
    from sportmonks_xg_research import capture_batch
    from v45_provider_health import archived_health
    secret = "DO-NOT-PUBLISH-ME"
    env = {"SPORTMONKS_XG_ENABLED": "true", "SPORTMONKS_API_TOKEN": secret}

    for status in (401, 403):
        root = tmp_path / str(status)
        calls = []

        class Reply:
            def __init__(self, code):
                self.status_code = code

            def json(self):
                return {"data": [next_match()], "pagination": {"has_more": False}}

            def raise_for_status(self):
                if self.status_code != 200:
                    raise requests.HTTPError(secret, response=self)

        def request(url, **kw):
            calls.append(url)
            return Reply(200 if "/fixtures/date/" in url else status)

        args = dict(root=root / "sportmonks_xg", now=NOW, clock=lambda: NOW, originals=[original()],
                    request=request, environ=env)
        result = capture_batch(**args)
        assert len(calls) == result["requests_this_run"] == result["request_receipts"]["outcome_recorded"] == 2
        assert result["access_http_status"] == status and result["access_stage"] == "historical_xg"
        assert result["captured"] == 0 and not result["subscription_entitlement_verified"]
        assert result["request_receipts"]["outcome_unknown"] == 0
        assert capture(**args)["requests_this_run"] == 0 and len(calls) == 2
        last = archived_health(root, now=NOW)["last_provider_observation"]
        assert last["access_http_status"] == status and last["access_stage"] == "historical_xg"
        assert secret not in json.dumps(result) and secret not in json.dumps(last)
        assert all(secret not in f.read_text() for f in root.rglob("*.json"))


def test_legacy_access_failure_does_not_infer_code_or_expose_untrusted_values():
    from sportmonks_xg_research import safe_access_failure
    old = {"http_status_category": "authentication_or_permission"}
    assert safe_access_failure(old) == old
    assert safe_access_failure({**old, "access_http_status": 403, "access_stage": "private URL"}) == old
    assert safe_access_failure({**old, "access_http_status": "401", "access_stage": "fixture_discovery"}) == old
    assert safe_access_failure({"http_status_category": "rate_limited", "access_http_status": 401}) == {}
