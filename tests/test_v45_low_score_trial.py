"""Synthetic tests; never claim empirical model improvement."""
from datetime import datetime,timedelta,timezone
import json
import numpy as np
import pytest
import v45_low_score_trial as trial
import v45_daily_selection as daily
from forecast_ledger import append_file_record

NOW=datetime(2035,1,1,tzinfo=timezone.utc)

def grid():
    return np.outer([.30,.35,.20,.10,.04,.01],[.40,.30,.17,.08,.04,.01])

def test_fixed_tilt_increases_low_scores_preserves_normalization_and_control():
    from copy import deepcopy
    base=trial.arms([grid(),grid().T],[{},{}])
    control=base["paired_control"]
    before=deepcopy(control)
    actual=trial.arms([grid(),grid().T],[{},{}],frozen_control=control)
    assert control==before
    assert actual["paired_control"]==before
    challenger=actual["low_score"]
    for original,adjusted in zip(control["full_score_grids"],challenger["full_score_grids"]):
        a,b=np.asarray(original),np.asarray(adjusted)
        h,g=np.indices(a.shape)
        assert b.sum()==pytest.approx(1)
        assert b[0,0]>a[0,0]
        assert b[h+g<=1].sum()>a[h+g<=1].sum()
        assert b[h+g>1].sum()<a[h+g>1].sum()
        assert np.all(b[a==0]==0)
    assert len({(p["score1"],p["score2"]) for p in challenger["five_doubles"]})==5
    assert challenger["estimated_coverage"]==pytest.approx(sum(p["joint_probability"] for p in challenger["five_doubles"]))
    assert challenger["fixed_log_weight"]==.20


def model(fid):
    return {"provider":"API-Football","fixture_id":str(fid),"model_key":"v8",
            "model_version":"synthetic-v8","input_digest":f"synthetic-{fid}",
            "home_team_id":str(fid*10+1),"away_team_id":str(fid*10+2),
            "home_team":f"Home {fid}","away_team":f"Away {fid}","competition":"PL",
            "kickoff_utc":(NOW+timedelta(minutes=75+fid*5)).isoformat(),
            "captured_at_utc":(NOW-timedelta(minutes=30)).isoformat(),
            "evidence_as_of_utc":(NOW-timedelta(minutes=30)).isoformat(),
            "score_basis":"regulation","score_matrix":grid().tolist()}

def test_prospective_trial_freezes_once_and_grades_same_finals(tmp_path,monkeypatch):
    def evidence(*args,**kwargs):
        return {"xg":None,"market":None,"lineup":None},{"score":55,"statuses":{"history":"ready"},"points":{"history":35,"lineup":20}}
    monkeypatch.setattr(daily,"_evidence",evidence)
    for fid in (1,2):
        assert append_file_record(model(fid),root=tmp_path/"v10_prospective",kind="forecasts")
    trial.run(root=tmp_path,now=NOW-timedelta(minutes=1),clock=lambda:NOW-timedelta(minutes=1),freeze=True)
    daily.freeze(root=tmp_path,now=NOW,clock=lambda:NOW)
    result=trial.run(root=tmp_path,now=NOW,clock=lambda:NOW,freeze=True)
    assert result["freeze"]["issued"]==1 and result["pending_pairs"]==1
    assert result["invalid_records"]==0
    path=next((tmp_path/trial.TRIAL/"trials").glob("*.json"))
    before=path.read_bytes()
    parentpath=next((tmp_path/"v45_daily_selection"/"sets").glob("*.json"))
    original=parentpath.read_bytes()
    row=json.loads(original)
    pick=row["forecast"]["five_doubles"][0]
    finished=NOW+timedelta(hours=5)
    finals={}
    for leg,score in zip(row["fixtures"],(pick["score1"],pick["score2"])):
        h,a=map(int,score.split("-"))
        finals[leg["fixture_id"]]={**leg,"home_goals":h,"away_goals":a,"status":"FT",
            "score_basis":"regulation","evidence_version":2,"verified_at_utc":finished.isoformat()}
    (tmp_path/"v10_prospective"/"verified_results.json").write_text(json.dumps(finals))
    report=trial.run(root=tmp_path,now=finished,clock=lambda:finished,freeze=True)
    assert report["matched_verified_pairs"]==1
    assert report["metrics"]["paired_control"]["hits"]==1
    assert report["metrics"]["low_score"]["verified_pairs"]==1
    assert sum(report["comparison"]["all_matched_pairs"]["head_to_head"].values())==1
    assert report["comparison"]["different_grid_treatment_only"]["matched_verified_pairs"]==1
    assert report["comparison"]["authenticated_treatment_counts"]=={"different_grid_treatment":1}
    assert report["automatic_promotion"] is False
    assert path.read_bytes()==before and parentpath.read_bytes()==original

def test_pre_registration_pair_excluded(tmp_path,monkeypatch):
    monkeypatch.setattr(daily,"_evidence",lambda *a,**kw:(
        {"xg":None,"market":None,"lineup":None},{"score":55,"statuses":{"history":"ready"},"points":{}}))
    for fid in (1,2):
        assert append_file_record(model(fid),root=tmp_path/"v10_prospective",kind="forecasts")
    daily.freeze(root=tmp_path,now=NOW,clock=lambda:NOW)
    later=NOW+timedelta(minutes=1)
    report=trial.run(root=tmp_path,now=later,clock=lambda:later,freeze=True)
    assert report["freeze"]["pre_registration_excluded"]==1
    assert not list((tmp_path/trial.TRIAL/"trials").glob("*.json"))


def test_head_to_head_counts_only_common_verified_pairs():
    def metric(hit):
        return {"hit":hit,"score_log_loss":2.0,"outcome_brier":.5,
                "set_brier_descriptive":.2,"estimated_coverage":.1}
    rows=[{"metrics":{"paired_control":metric(a),"low_score":metric(b)}}
          for a,b in [(True,True),(True,False),(False,True),(False,False),(False,True)]]
    report=trial.summarize(rows)
    assert report["matched_verified_pairs"]==5
    assert report["head_to_head"]=={"both_hit":1,"current_only":1,"challenger_only":2,"both_miss":1}
    assert report["metrics"]["paired_control"]["hits"]==2
    assert report["metrics"]["low_score"]["hits"]==3
    assert report["paired_differences"]["hit"]["mean"]==pytest.approx(.2)
    assert trial.summarize([])["metrics"]["low_score"]["hit_rate"] is None


def test_protocol_is_write_once_and_rejects_tampering(tmp_path):
    folder=tmp_path/trial.TRIAL
    trial.protocol(folder,NOW,register=True)
    path=folder/"protocol.json"
    old=path.read_bytes()
    trial.protocol(folder,NOW,register=True)
    assert path.read_bytes()==old
    altered=json.loads(old)
    altered["protocol"]["single_leg_transform"]="unregistered"
    path.write_text(json.dumps(altered))
    with pytest.raises(ValueError,match="low_score_protocol_mismatch"):
        trial.protocol(folder,NOW,register=True)
