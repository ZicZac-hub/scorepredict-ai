"""Freeze conflict rules: keep FIRST valid published pick, never rewrite."""
from datetime import datetime,timedelta,timezone
from zoneinfo import ZoneInfo
from reconcile_capture_conflicts import valid_freeze


def test_daily_pick_first_publication_must_be_pre_kickoff():
    now=datetime.now(timezone.utc)
    day=(now+timedelta(hours=2)).astimezone(ZoneInfo("Australia/Sydney")).date().isoformat()
    path="data/daily_picks/"+day+".json"
    row={"prediction_date":day,
         "status":"frozen_in_capture_workflow",
         "captured_at_utc":now.isoformat(),
         "kickoff_utc":(now+timedelta(hours=2)).isoformat(),
         "exact_score":[1,0]}
    assert valid_freeze(path,row)
    bad={**row,"captured_at_utc":(now+timedelta(hours=3)).isoformat()}
    assert not valid_freeze(path,bad)
    assert not valid_freeze(path,{**row,"exact_score":["1","0"]})
    assert not valid_freeze("data/daily_picks/2000-01-01.json",row)


def test_five_double_original_is_pre_match_and_unique():
    # Fixed Sydney noon means both +2h and +4h fixtures belong to one
    # Sydney date, regardless of when GitHub Actions happens to run.
    now=datetime(2026,11,14,12,0,tzinfo=ZoneInfo("Australia/Sydney")).astimezone(timezone.utc)
    day=(now+timedelta(hours=2)).astimezone(ZoneInfo("Australia/Sydney")).date().isoformat()
    assert (now+timedelta(hours=4)).astimezone(ZoneInfo("Australia/Sydney")).date().isoformat()==day
    path="data/v10_prospective/doubles/"+day+".json"
    packet={"sydney_date":day,
            "status":"frozen_pre_kickoff","captured_at_utc":now.isoformat(),
            "first":{"fixture_id":10,
                     "kickoff_utc":(now+timedelta(hours=2)).isoformat()},
            "second":{"fixture_id":11,
                      "kickoff_utc":(now+timedelta(hours=4)).isoformat()},
            "five_doubles":[{"score1":str(x)+"-0","score2":"1-1"}
                            for x in range(5)]}
    assert valid_freeze(path,packet)
    assert not valid_freeze(path,{**packet,"sydney_date":"1900-01-01"})
    assert not valid_freeze(path,{**packet,"five_doubles":packet["five_doubles"][:4]})
    assert not valid_freeze(path,{**packet,
         "first":{**packet["first"],"fixture_id":11}})
    assert not valid_freeze(path,{**packet,
         "captured_at_utc":(now+timedelta(hours=3)).isoformat()})


def test_restored_reports_only_accept_head_and_known_generated_paths(monkeypatch):
    import pytest
    import reconcile_capture_conflicts as module
    report="data/v35_continuous_challengers/status.json"
    calls=[]
    def fake(*args):
        calls.append(args)
        if args==("diff","--name-only","--diff-filter=U"):
            return report+"\n"
        if args[0]=="rev-parse":
            return "head-blob"
        return ""
    monkeypatch.setattr(module,"_git",fake)
    module.reconcile_restored_reports()
    assert ("checkout","--ours","--",report) in calls
    assert ("add","--",report) in calls
    calls.clear()
    def unsafe(*args):
        calls.append(args)
        return "data/prematch/snapshots/original.json\n"
    monkeypatch.setattr(module,"_git",unsafe)
    with pytest.raises(RuntimeError,match="Unverified autostash conflict"):
        module.reconcile_restored_reports()
    assert len(calls)==1
