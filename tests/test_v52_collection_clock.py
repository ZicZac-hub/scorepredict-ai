from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
import v51_full_evidence as F
import v51_sources as S


NOW = datetime(2026,12,15,0,tzinfo=timezone.utc)


@pytest.mark.parametrize("both_locked", [False, True])
def test_legacy_lock_does_not_starve_future_games(tmp_path, monkeypatch, both_locked):
    monkeypatch.setenv("V52_ENABLED","true")
    monkeypatch.setenv("V51_LOCK_MINUTES","60")
    day = F.V.sydney_day(NOW)
    for folder in ([F.SET_DIR,"v52_sets"] if both_locked else [F.SET_DIR]):
        path=tmp_path/F.V.OUT_NAME/folder/f"{day}.json"
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text("{}")
    rows=[{"forecast":{"fixture_id":str(n),"kickoff_utc":(NOW+timedelta(minutes=n)).isoformat()}}
          for n in (40,60,70,75)]
    monkeypatch.setattr(F,"leg_model",lambda root,row,*args: {"row":row})
    monkeypatch.setattr(F,"rank_pairs",lambda models,**kw: [(1,*models,[])] if models else [])
    calls=[]
    monkeypatch.setattr(F,"_collect_one",lambda root,row,*args:calls.append(row["forecast"]["fixture_id"]))
    report={"odds_refreshed":0,"errors":[]}
    api=SimpleNamespace(ready=False,priority=False)
    def outage(*args):
        raise ValueError("bad response")
    monkeypatch.setattr(S,"refresh_odds",outage)
    F.collect(tmp_path,NOW,{"big":{day:rows},"world":{}},{},api,SimpleNamespace(ready=True),report)
    assert len(report["errors"]) == (0 if both_locked else 2)
    assert not api.priority
    assert calls==["70","75"]
    assert report["priority_legs"]==(0 if both_locked else 2)


def test_late_response_is_unavailable_at_decision(tmp_path,monkeypatch):
    api=S.ApiFootball("unused",None)
    late=NOW+timedelta(seconds=20)
    api.receipt_clock=lambda:late
    monkeypatch.setattr(S.ApiFootball,"ready",property(lambda self:True))
    monkeypatch.setattr(api,"get",lambda *args,**kw:[{}])
    observed=[]
    monkeypatch.setattr(S.V,"_save_quotes",lambda out,fx,raw,stamp,fetched,*args: observed.append((stamp,fetched)) or 1)
    assert S.refresh_odds(tmp_path,api,{"fixture_id":"12"},NOW)
    assert observed==[(late,late.isoformat())]
    S.save_part(tmp_path,"live","12","injuries",{"teams":{}},S.receipt_time(api,NOW))
    assert S.latest_part(tmp_path,"12","injuries",NOW) is None
    assert S.latest_part(tmp_path,"12","injuries",late)
    assert S.receipt_time(api,late+timedelta(seconds=1)) > late
