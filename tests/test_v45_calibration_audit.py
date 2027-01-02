from datetime import datetime,timezone
import numpy as np
import pytest
import v45_calibration_audit as audit

NOW=datetime(2035,1,1,tzinfo=timezone.utc)

def test_score_rank_and_outside_support_are_counted():
    g=[[.4,.3],[.2,.1]]
    m=audit.leg_metrics(g,(0,1))
    assert m["actual_rank"]==2
    assert m["actual_probability"]==.3
    assert audit.leg_metrics(g,(9,0))["outside_or_zero_support"]
    assert audit.leg_metrics(g,(9,0))["actual_probability"]==0
    assert audit.leg_metrics(g,(9,0))["exact_log_loss"]>30
    with pytest.raises(ValueError):
        audit.leg_metrics([[.5,.5],[.5,.5]],(0,0))

def test_calibration_preserves_support_and_identity():
    g=np.array([[.4,.3],[.3,0.]])
    assert np.array_equal(audit.transform(g,1.,0.),g)
    for t in audit.TEMPERATURES:
        for b in audit.GOAL_TILTS:
            out=audit.transform(g,t,b)
            assert out[1,1]==0.
            assert out.sum()==pytest.approx(1)
    with pytest.raises(ValueError):
        audit.transform(g,2.,0.)

def test_fit_requires_independent_days():
    case={"day":"same","grids":[[[.4,.3],[.2,.1]]]*2,"actual":[(0,0),(0,0)]}
    with pytest.raises(ValueError):
        audit.fit([case]*audit.MIN_TRAIN_DAYS)
    train=[dict(case,day=str(i)) for i in range(audit.MIN_TRAIN_DAYS)]
    params=audit.fit(train)
    assert params["temperature"] in audit.TEMPERATURES
    assert params["goal_tilt"] in audit.GOAL_TILTS

def test_empty_archive_does_not_claim_calibration(tmp_path,monkeypatch):
    monkeypatch.setattr(audit.daily,"evaluate",lambda **kw:{"rows":[],"invalid_records":0})
    r=audit.evaluate(root=tmp_path,now=NOW)
    assert r["summary"]["observed_hit_rate"] is None
    assert r["calibration_validation"]["status"]=="insufficient_days"
    assert r["automatic_promotion"] is False
    assert not list(tmp_path.iterdir())

def test_holdout_rejects_training_not_verified_at_cutoff(tmp_path,monkeypatch):
    from datetime import timedelta
    cases=[{"day":str(i),"record_sha256":str(i),
            "predicted_at_utc":(NOW+timedelta(days=i)).isoformat()}
           for i in range(audit.MIN_TRAIN_DAYS+audit.MIN_HOLDOUT_DAYS)]
    monkeypatch.setattr(audit.daily,"evaluate",lambda **kw:{"rows":[]})
    monkeypatch.setattr(audit,"_read_cases",lambda *a:([],{}))
    assert audit._holdout(cases,tmp_path,NOW)["status"]=="training_finals_not_verified_before_holdout"


def test_score_shape_compares_forecast_mass_with_verified_outcomes(tmp_path, monkeypatch):
    grid = np.zeros((3, 3))
    grid[0, 0], grid[1, 0], grid[2, 2] = .4, .4, .2
    legs = [audit.leg_metrics(grid, score) for score in ((1, 0), (2, 2))]
    case = {"legs": legs, "coverage": .1, "hit": False}
    monkeypatch.setattr(audit.daily, "evaluate", lambda **kw: {"invalid_records": 0})
    monkeypatch.setattr(audit, "_read_cases", lambda *args: ([case], {}))
    shape = audit.evaluate(root=tmp_path, now=NOW)["score_shape"]
    assert shape["draw"] == pytest.approx({
        "fixtures": 2, "mean_probability": .6, "observed_rate": .5, "brier": .26,
    })
    assert shape["over_3_5"] == pytest.approx({
        "fixtures": 2, "mean_probability": .2, "observed_rate": .5, "brier": .34,
    })


@pytest.mark.parametrize("actual,reason",[
    (["0-0","1-0"],"hit"),
    (["0-0","2-0"],"combination_not_covered"),
    (["0-0","3-0"],"second_score_not_covered"),
    (["3-0","1-0"],"first_score_not_covered"),
    (["3-0","3-0"],"neither_score_covered"),
])
def test_miss_attribution_distinguishes_marginal_and_joint_coverage(actual,reason):
    choices=[{"score1":a,"score2":b} for a,b in [
        ("0-0","1-0"),("1-0","2-0"),("1-0","1-0"),
        ("1-1","1-0"),("1-1","2-0")]]
    result=audit.miss_attribution(choices,actual)
    assert result["reason"]==reason
    assert result["joint_score_covered"]==(reason=="hit")
    assert result["distinct_first_scores"]==3
    assert result["distinct_second_scores"]==2

def test_low_score_metrics_are_calculated_from_original_grid():
    grid=np.zeros((3,3))
    grid[0,0],grid[1,1],grid[2,2]=.2,.3,.5
    result=audit.leg_metrics(grid,(0,0))
    assert result["goalless_probability"]==pytest.approx(.2)
    assert result["under_2_5_probability"]==pytest.approx(.5)
    assert result["goalless_observed"] is True
    assert result["under_2_5_observed"] is True
    result=audit.leg_metrics(grid,(2,2))
    assert not result["goalless_observed"]
    assert not result["under_2_5_observed"]

def test_miss_attribution_rejects_duplicate_pairs():
    with pytest.raises(ValueError):
        audit.miss_attribution([{"score1":"0-0","score2":"0-0"}]*5,["0-0","0-0"])
