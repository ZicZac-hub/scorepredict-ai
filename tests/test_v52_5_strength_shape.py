import numpy as np
import v52_5_strength_shape as S
import v52_score_shape as B

def grid(strong=True):
    q = np.zeros((11,11))
    q[1,0],q[2,0],q[3,0],q[4,0] = (.25,.2,.15,.1) if strong else (.10,.06,.03,.01)
    q[0,0],q[1,1],q[2,2] = .05,.10,.05
    q[0,1] = 1-q.sum()
    return q

def test_groups_partition_exact_cells():
    assert np.array_equal(np.sum(S.GROUPS,axis=0),B.EXACT.astype(int))

def test_calibration_preserves_wdl_tail_and_home_away_symmetry():
    q=grid()
    q[10,10]=.02
    q[1,0]-=.02
    ratios=np.ones((3,3,len(S.GROUPS)))
    ratios[0,2,7]=1.35
    out=S.apply(q,ratios)
    assert np.isclose(out.sum(),1)
    assert np.allclose(out[~B.EXACT],q[~B.EXACT])
    for mask in B.OUTCOMES:
        assert np.isclose(out[mask].sum(),q[mask].sum())
    assert out[3,0]>q[3,0]
    assert np.allclose(S.apply(q.T,ratios),out.T)

def test_strength_bands_learn_separately_and_small_sample_abstains():
    q=grid()
    w=grid(False)
    rows=[("2026-12-14",q,(3,0))]*80+[("2026-12-14",w,(1,0))]*80
    ratios,counts=S.fit(rows)
    assert counts[0,2]==80 and counts[0,0]==80
    assert ratios[0,2,7]>ratios[0,0,7]
    assert S.calibrate(rows)[0] is None

def test_five_lines_certified_and_tail_abstention():
    q=grid()
    lines,cov=S.exact_five(q,q)
    assert len(lines)==len(set(lines))==5
    assert np.isclose(cov,sum(q[a]*q[b] for a,b in lines))
    t=q*.5
    t[10,10]=.5
    assert S.exact_five(t,q) is None

def test_chronological_gate_rejects_reversal():
    q=grid()
    rows=[(f"2026-12-{d:02}",q,(3,0) if d<18 else (1,0))
          for d in range(14,20) for _ in range(60)]
    params,meta=S.calibrate(rows)
    assert params is None
    assert meta["status"]=="chronological_gate_failed"


def test_paired_results_distinguishes_unavailable_and_matched_days():
    lines=[["1-0","2-0"],["2-0","2-0"],["3-0","1-0"],["0-0","0-0"],["1-1","1-1"]]
    arm={"status":"shadow_eligible","five":lines,"challenger_coverage":.1}
    result=S.paired_results([
        ("2026-12-14",["2-0","2-0"],{"hit":False,"estimated_coverage":.08},arm),
        ("2026-12-15",["0-0","1-0"],{"hit":True,"estimated_coverage":.08},None)])
    assert result["matched_days"]==1 and result["unavailable_days"]==1
    assert result["challenger_only_hits"]==1 and result["baseline_hits"]==0
    assert result["promotion_allowed"] is False


def test_primary_policy_is_forward_only_and_has_explicit_fallback():
    from datetime import datetime, timedelta
    q=grid()
    cutoff=datetime.fromisoformat(S.PRIMARY_FROM_UTC)
    ratios=np.ones((3,3,len(S.GROUPS)))
    ratios[0,2,7]=1.35
    shadow={"status":"shadow_eligible","ratios":ratios.tolist()}
    assert S.primary_lines(q,q,shadow,cutoff-timedelta(seconds=1)) is None
    assert S.primary_lines(q,q,{"status":"insufficient_history"},cutoff) is None
    lines=S.primary_lines(q,q,shadow,cutoff)
    assert len(lines)==10 and len({(x["score1"],x["score2"]) for x in lines[:5]})==5
    expected,_=S.exact_five(S.apply(q,ratios),S.apply(q,ratios))
    assert [(x["score1"],x["score2"]) for x in lines[:5]]==[
        (f"{a[0]}-{a[1]}",f"{b[0]}-{b[1]}") for a,b in expected]
    assert all(np.isclose(x["first_probability"]*x["second_probability"],x["joint_probability"]) for x in lines)


def test_bias_diagnostics_counts_high_score_underprediction_without_forcing_scores():
    q = grid()
    rows = [("2026-12-14", q, (3,0)), ("2026-12-14", q.T, (0,3)),
            ("2026-12-15", q, (1,1)), ("2026-12-15", q, (10,0))]
    report = S.bias_diagnostics(rows)
    all_games = report["all"]
    assert all_games["games"] == 3
    assert report["60_plus"]["games"] == 3
    assert all_games["events"]["win_3plus_clean"]["observed"] == 2
    assert np.isclose(all_games["events"]["win_3plus_clean"]["expected"], .75)
    assert all_games["events"]["win_3plus_clean"]["observed_minus_expected_rate"] > 0
    assert all_games["events"]["win_1_0"]["observed"] == 0
    assert all_games["events"]["win_1_0"]["observed_minus_expected_rate"] < 0
    assert report["below_45"]["events"]["draw_1_1"]["observed_minus_expected_rate"] is None


def test_calibrated_candidate_comparison_uses_exact_five_and_excludes_unresolved_tail():
    q = grid()
    other = grid(False)
    tail = q * .5
    tail[10,10] = .5
    ratios = np.ones((3,3,len(S.GROUPS)))
    candidates = [("a", "b", q, other), ("a", "c", q, q), ("a", "d", q, tail)]
    result = S.rank_calibrated_pairs(candidates, ratios)
    assert result["candidate_pairs"] == 3 and result["certified_pairs"] == 2
    assert result["research_only"] is True
    expected = max((S.exact_five(q, x)[1], fid) for fid,x in (("b", other),("c",q)))
    assert np.isclose(result["best"]["estimated_coverage"], expected[0])
    assert len({tuple(x) for x in result["best"]["five"]}) == 5
    assert result == S.rank_calibrated_pairs(reversed(candidates), ratios)

import pytest

def test_snapshot_consistency():
    ratios = np.ones((3,3,len(S.GROUPS)))
    pair = ("a","b",grid(),grid(False))
    result = S.rank_calibrated_pairs([pair, ("b","a",grid(False),grid())], ratios)
    assert result["candidate_pairs"] == 1
    with pytest.raises(ValueError, match="conflicting_fixture"):
        S.rank_calibrated_pairs([pair, ("a","c",grid(False),grid())], ratios)


@pytest.mark.parametrize("stage", ["apply","_bet","_prediction","concentration","leg_marginal_coverage","success"])
def test_atomic_activation(monkeypatch, stage):
    from datetime import datetime
    import v52_live as live
    import v48_daily_pair as daily
    q = grid()
    base = {"fixtures":[{},{}],"five":{"old":True},"ten":{},
            "v52":{"selection_arms":{}, "concentration":{}, "leg_marginal_coverage":{}}}
    monkeypatch.setattr(live,"_body",lambda *a:base)
    monkeypatch.setattr(live,"_score_shape_shadow",lambda *a:{})
    monkeypatch.setattr(live,"_strength_shape_shadow",lambda *a:dict(status="shadow_eligible",
        ratios=np.ones((3,3,len(S.GROUPS))), challenger_coverage=.2))
    def fail(*a, **kw):
        raise RuntimeError()
    if stage != "success":
        monkeypatch.setattr({"apply":S,"_bet":daily,"_prediction":live.F51}.get(stage,live.L),stage,fail)
    def leg(fid):
        return dict(matrix=q,row={"forecast":{"fixture_id":fid}})
    out=live._freeze_pair_body(None,None,[(0,leg(1),leg(2),None)],datetime.fromisoformat(S.PRIMARY_FROM_UTC),{},60)
    assert base["fixtures"] == [{},{}] and base["five"] == {"old":True}
    if stage == "success":
        assert out["v525_primary"]["status"] == "v525_primary"
    else:
        assert out is base and out["v525_primary"]["reason"] == "activation_error"
        assert "selection_arm" not in out["v52"]
