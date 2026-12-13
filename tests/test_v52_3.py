import numpy as np
import pytest
from v52_3_intelligence import *

def test_sydney_dst():
    a,b=day_window("2026-10-04")
    assert (b-a).total_seconds()==23*3600
    a,b=day_window("2027-04-04")
    assert (b-a).total_seconds()==25*3600
    assert shared_cutoff("2026-12-13T10:00:00Z","2026-12-13T12:00:00Z").hour==9

def test_evidence_time_and_kind():
    row=dict(provider="API-Football",source_id="x",payload_sha256="abc",kind="prematch_odds",
             source_at="2026-12-12T01:00:00Z",received_at="2026-12-12T02:00:00Z")
    assert eligible_evidence(row,"2026-12-12T02:00:00Z")
    assert not eligible_evidence(row,"2026-12-12T01:30:00Z")
    assert not eligible_evidence(dict(row,kind="result"),"2026-12-12T03:00:00Z")
    assert not eligible_evidence(dict(row,source_at="2026-12-12T04:00:00Z"),"2026-12-12T05:00:00Z")

@pytest.mark.parametrize("method",["proportional","power"])
def test_devig(method):
    assert np.isclose(devig([2,3,3],method).sum(),1)
    with pytest.raises(ValueError): devig([1,2],method)

def test_market_reconstruction():
    p=np.full((11,11),1/121)
    q,res=reconstruct(p,[("btts",None,.4,20),("over",2.5,.5,20)])
    assert np.isclose(q.sum(),1) and np.min(q)>=0
    assert abs(res[0]) < abs(p[market_mask("btts")].sum()-.4)
    with pytest.raises(ValueError): market_mask("exact",(10,0))
    np.testing.assert_allclose(reconstruct(p,[])[0],p)

def test_team_model_time_gate():
    row=dict(fixture_id="1",home="a",away="b",home_goals=3,away_goals=0,
        provider="API-Football",status="FT",kickoff="2026-12-01T10:00:00Z",
        verified_at="2026-12-01T12:00:00Z")
    cutoff="2026-12-12T00:00:00Z"
    future=dict(row,fixture_id="2",verified_at="2026-12-15T00:00:00Z",home_goals=99)
    a=opponent_adjusted([row],cutoff)
    b=opponent_adjusted([row,future],cutoff)
    assert a==b and a["games"]==1
    assert rates(a,"a","b")[0]>rates(a,"a","b")[1]

def test_joint_failure_rank_and_overflow():
    p=np.full((11,11),1/121)
    lines=[((0,0),(0,i)) for i in range(5)]
    r=failure_ranks(p,p,(0,0),(0,4),lines)
    assert r["hit"] and r["joint_rank"]==5
    assert failure_ranks(p,p,(10,0),(0,4),lines)["joint_rank"] is None
    with pytest.raises(ValueError): failure_ranks(p,p,(0,0),(0,0),[lines[0]]*5)
