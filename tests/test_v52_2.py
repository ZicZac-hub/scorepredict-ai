from datetime import datetime, timedelta, timezone
import json

import numpy as np
import pytest

import v47_pro_five as V
import v51_full_evidence as F
import v52_live as Live
import v52_2_model as C
import v52_2_replay as R
import v52_2_research as Q


def test_tail_never_sold_as_exact_and_no_renormalization():
    a=np.zeros((11,11));a[10,0]=.9;a[0,0]=.1
    b=np.zeros((11,11));b[0,0]=.6;b[0,1]=.4
    lines=C.top_five(C.joint(a,b))
    assert len(lines)==len({(x,y) for x,y,p in lines})==5
    assert lines[:2]==[("0-0","0-0",pytest.approx(.06)),("0-0","0-1",pytest.approx(.04))]
    assert sum(p for a,b,p in lines)==pytest.approx(.1)
    with pytest.raises(ValueError):
        C.exact_label((10,0))
    assert C.cell((14,2))==(10,2)


def test_joint_shared_uncertainty_is_not_product_of_marginals():
    a=np.zeros((11,11));a[0,0]=1
    b=np.zeros((11,11));b[1,0]=1
    j=C.posterior_joint([(a,a),(b,b)])
    i,k=0,11
    assert j[i,i]==pytest.approx(.5)
    assert j[i,k]==0
    assert C.joint((a+b)/2,(a+b)/2)[i,k]==pytest.approx(.25)
    assert np.isclose(j.sum(),1)
    assert np.allclose(C.posterior_joint([(a,b),(a,b)]),C.joint(a,b))


def test_grid_rejects_invalid_and_calibration_is_normalized():
    q=np.zeros((11,11));q[0,0]=.4;q[1,0]=.6
    for w in ([0]*6,[.2,.1,-.1,.2,.1,.1]):
        p=C.apply(q,True,w)
        assert np.isfinite(p).all() and p.min()>=0
        assert np.isclose(p.sum(),1)
    with pytest.raises(ValueError): C.grid(np.full((11,11),np.nan))
    with pytest.raises(ValueError): C.grid(np.full((11,11),-1))
    assert C.event_scores(.1,True)["brier"]==pytest.approx(.81)


def test_orientation_and_deterministic_ties():
    a=np.ones((11,11)); b=np.ones((11,11))
    lines=C.top_five(C.joint(a,b))
    assert [(x,y) for x,y,p in lines]==[("0-0",f"0-{i}") for i in range(5)]
    q=np.zeros((11,11));q[3,1]=1
    assert C.top_five(C.joint(q,q))[0][:2]==("3-1","3-1")


def test_calibration_cannot_train_on_future_receipt_or_holdout():
    at=datetime(2027,2,1,tzinfo=timezone.utc)
    first=F.day_window(Q.HOLDOUT_START,R.MINUTES)[0]
    earlier={"day":"2027-01-14","verified":first-timedelta(seconds=1),"issued":first-timedelta(hours=2)}
    late={**earlier,"verified":first+timedelta(seconds=1)}
    held={**earlier,"day":Q.HOLDOUT_START}
    assert Q.training([earlier,late,held],at)==[earlier]


def test_missing_evidence_is_not_zero():
    rows=[{"day":"2026-12-14","league":"39","teams":["1","2"],
           "evidence":{"lineups":{"found":False},"history":{"games":20}}}]
    counts=Q.evidence_audit(rows)["league:39"]
    assert counts["lineups:explicitly_unavailable"]==1
    assert counts["xg:not_recorded"]==1
    assert counts["history:observed"]==1
    assert Q.evidence_queue({"league:39":counts})[0]["status"]=="advisory_only"


class Slates:
    def __init__(self,day):
        first,_=F.day_window(day,60)
        self.day=day
        self.first=first+timedelta(hours=5)
        self.second=self.first+timedelta(hours=2)
        self.rows=[]
        for i,lock in enumerate((self.first,self.second),1):
            self.rows.append({"forecast":{"fixture_id":str(i),"home_team_id":str(i*2),
              "away_team_id":str(i*2+1),"home_team":f"Team {i*2}","away_team":f"Team {i*2+1}",
              "kickoff_utc":(lock+timedelta(hours=1)).isoformat()}})
    def rows_at(self,at):
        return {"big":{self.day:self.rows}}
    def model(self,row,at):
        q=np.zeros((11,11));q[0,0]=.45;q[1,0]=.30;q[0,1]=.25
        return {"row":row,"matrix":q,"probs":{(h,a):float(q[h,a]) for h in range(11) for a in range(11)},
                "core_evidence":True}


def test_one_daily_pair_reuses_live_walk_and_never_uses_result(tmp_path):
    day="2026-12-14";s=Slates(day);_,last=F.day_window(day,60)
    instants=[s.first,s.second]
    live=Live.E.walk_day(s,"big",day,last,60,{},instants=instants)
    replay=R.replay_day(tmp_path,day,last,{},source=s,instants=instants)
    assert replay["cutoff"]==live["at"].isoformat()
    expected=live["result"]["ranked"][0][3][:5]
    assert replay["five"]==[(x["score1"],x["score2"],x["joint_probability"]) for x in expected]
    assert replay["grade"]["status"]=="pending"
    assert not replay["operational_issuance_proven"]
    assert len(replay["five"])==5
    assert R.replay_day(tmp_path,day,last,{},method="conditional",source=s,instants=instants)["status"]=="insufficient_training"


def test_later_fixture_unavailable_at_shared_cutoff(tmp_path):
    day="2026-12-14";s=Slates(day);_,last=F.day_window(day,60)
    s.rows_at=lambda at:{"big":{day:s.rows[:1] if at<=s.first else s.rows}}
    out=R.replay_day(tmp_path,day,last,{},source=s,instants=[s.first,s.second])
    assert out["status"]=="no_eligible_pair"


def test_missing_operational_receipt_is_not_treated_as_issued(tmp_path):
    now=datetime(2026,12,15,tzinfo=timezone.utc)
    assert R.observed(tmp_path,"2026-12-14","v52",now,{})["status"]=="missing_scheduler_or_record_evidence"


def test_research_cannot_auto_promote(tmp_path):
    now=datetime(2026,12,15,tzinfo=timezone.utc)
    assert Q.prospective(tmp_path,now,{})["promotion_approved"] is False


def test_research_output_disables_archive_writes(monkeypatch, tmp_path):
    report = {"training_inventory": {"v51": 267}, "one_pair_per_day": {}, "prospective": {}}
    seen = []

    def fake_run(*, now, days, write, layer_max_cutoffs):
        seen.append((days, write, layer_max_cutoffs))
        return report

    monkeypatch.setattr(Q, "run", fake_run)
    output = tmp_path / "artifact" / "latest.json"
    Q.main(["--day", "2026-12-12", "--output", str(output)])

    assert seen == [(["2026-12-12"], False, 8)]
    assert json.loads(output.read_text(encoding="utf-8")) == report


def test_research_layer_uses_identical_live_application(monkeypatch,tmp_path):
    import v52_2_layer as Layer
    import v51_model as M
    q=np.ones((11,11));q[1,0]=20;q[0,1]=15;q[0,0]=10;q=C.grid(q)
    raw=M.to_probs(q)
    params={"w_dc":0.35}
    monkeypatch.setattr(Live.F51,"leg_model",lambda *args,**kw:{"matrix":q,"market":q,
                       "info":{},"feats":{},"core_evidence":True})
    monkeypatch.setattr(Live,"layer_at",lambda *args:{"params":params})
    at=datetime(2026,12,13,tzinfo=timezone.utc)
    actual=Live.leg_model(tmp_path,{"probs":raw},at,{})["matrix"]
    research=Layer.apply(q,raw,params)
    assert np.allclose(actual,research,atol=1e-10)


def test_sydney_dst_window_parity_after_production_repair():
    assert R.window_audit("2026-12-14")["difference_minutes"]==0
    assert R.window_audit("2027-04-04")["difference_minutes"]==0
    assert R.window_audit("2027-10-03")["difference_minutes"]==0


def test_compact_evidence_aliases_and_providers():
    ev=Q.normalized_evidence({"evidence":{"history_expected_goals":[1.2,0.8],
                                            "lineups_confirmed":False},
                              "data_sources":{"players":"API-Football","provider_xg":None}})
    assert ev["history"]==[1.2,0.8]
    assert ev["lineups"] is False
    assert ev["players"]["provider"]=="API-Football"
    assert ev["xg_provider"]=={"found":False}
