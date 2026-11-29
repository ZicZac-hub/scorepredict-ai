from datetime import datetime, timedelta, timezone
import json

import v43_daily_same_pair as daily


def packet(now):
    first = now + timedelta(hours=2)
    second = first + timedelta(hours=1)
    def leg(i, kickoff):
        return {"provider":"API-Football","fixture_id":str(i),
                "home_team_id":str(i*2),"away_team_id":str(i*2+1),
                "kickoff_utc":kickoff.isoformat()}
    return {"mode":"prospective","status":"frozen_pre_kickoff","sydney_date":"2026-11-30",
            "captured_at_utc":(now-timedelta(hours=4)).isoformat(),
            "first":leg(1,first),"second":leg(2,second)}


def test_missing_fresh_source_abstains(tmp_path,monkeypatch):
    now=datetime(2026,11,29,11,tzinfo=timezone.utc)
    monkeypatch.setattr(daily,"source_row",lambda *args:None)
    assert daily.capture(packet(now),root=tmp_path,clock=lambda:now)=="missing_fresh_baseline"
    assert not list(tmp_path.rglob("*.json"))


def test_capture_preserves_and_rejects_tampering(tmp_path,monkeypatch):
    now=datetime(2026,11,29,11,tzinfo=timezone.utc)
    original=packet(now)
    def source(leg,*args):
        return {"source_forecast":dict(leg,forecast_id="ref-"+leg["fixture_id"],input_digest="input"),
                "frozen_at_utc":(now-timedelta(hours=1)).isoformat()}
    def model(*args,**kwargs):
        return {"status":"issued","estimated_coverage":.05,
                "five_doubles":[{"score1":f"{i}-0","score2":"1-0","joint_probability":.01}
                                for i in range(5)],
                "full_score_grids":[],
                "lineage":{"component_sources":[{},{}],"evidence_used":{"xg":False}}}
    monkeypatch.setattr(daily,"source_row",source)
    monkeypatch.setattr(daily,"forecast_pair",model)
    assert daily.capture(original,root=tmp_path,clock=lambda:now)=="issued"
    assert daily.capture(original,root=tmp_path,clock=lambda:now)=="preserved"
    result=daily.read_latest(original,root=tmp_path,now=now)
    assert result["model_promoted"] is False
    assert result["lineage"]["evidence_used"]["xg"] is False
    assert daily.read_latest(original,root=tmp_path,now=now-timedelta(seconds=1)) is None
    assert daily.capture(original,root=tmp_path,clock=lambda:now+timedelta(hours=2))=="outside_window"
    other=dict(original,second=dict(original["second"],fixture_id="different"))
    assert daily.read_latest(other,root=tmp_path,now=now) is None
    path=next(tmp_path.rglob("*.json"))
    data=json.loads(path.read_text())
    data["estimated_coverage"]=.7
    path.write_text(json.dumps(data))
    assert daily.read_latest(original,root=tmp_path,now=now) is None


def test_source_selection_ignores_stale_future_wrong_team_and_prefers_recent(monkeypatch):
    now=datetime(2026,11,29,11,tzinfo=timezone.utc)
    leg=packet(now)["first"]
    base=dict(leg, model_key="v8",home_team="A",away_team="B",
              input_digest="input",top10_scores=[[0,0,1]],score_matrix=[[1]])
    def rec(fid,delta,**kwargs):
        return dict(base,forecast_id=fid,captured_at_utc=(now+delta).isoformat(),**kwargs)
    records=[rec("old",timedelta(days=-3)),rec("future",timedelta(seconds=1)),
             rec("eligible",timedelta(hours=-2)),rec("newest",timedelta(hours=-1))]
    records.append(dict(rec("wrong",timedelta(minutes=-1)),away_team_id="wrong"))
    monkeypatch.setattr(daily,"read_file_records",lambda **kwargs:records)
    row=daily.source_row(leg,now,daily.SOURCE_ROOT)
    assert row["source_forecast"]["forecast_id"]=="newest"
