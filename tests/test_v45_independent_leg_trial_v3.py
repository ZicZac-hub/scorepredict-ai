"""Synthetic tests; never claim empirical model improvement."""
from datetime import datetime,timedelta,timezone
import json
import numpy as np
import pytest
import v45_independent_leg_trial_v3 as trial
import v45_daily_selection as daily
from forecast_ledger import append_file_record

NOW=datetime(2035,1,1,tzinfo=timezone.utc)

def grid():
    return np.outer([.30,.35,.20,.10,.04,.01],[.40,.30,.17,.08,.04,.01])

def test_one_sided_evidence_only_changes_qualified_leg():
    xg={"xg":{"value":{"ready":True,"expected_goal_indicators":[3,1]},
              "reference":{"snapshot_sha256":"synthetic"}}}
    ordinary=trial.arms([grid(),grid().T],[{},{}])
    one=trial.arms([grid(),grid().T],[xg,{}])
    for field in ("full_score_grids","five_doubles","estimated_coverage"):
        assert one["paired_control"][field]==ordinary["paired_control"][field]
    # Sources remain auditable even when the paired policy does not use them.
    assert one["paired_control"]["lineage"]["evidence_used"]["xg"] is False
    assert one["paired_control"]["lineage"]["component_sources"][0]["xg"]==xg["xg"]["reference"]
    assert one["independent_leg"]["different_treatment_by_leg"]==[True,False]
    a=one["independent_leg"]
    assert a["evidence_used_by_leg"][0]["xg"] is True
    assert a["evidence_used_by_leg"][1]["xg"] is False
    assert a["full_score_grids"][0]!=ordinary["independent_leg"]["full_score_grids"][0]
    assert a["full_score_grids"][1]==ordinary["independent_leg"]["full_score_grids"][1]
    assert all(np.asarray(g).sum()==pytest.approx(1) for g in a["full_score_grids"])
    assert len({(t["score1"],t["score2"]) for t in a["five_doubles"]})==5
    assert a["estimated_coverage"]==pytest.approx(sum(t["joint_probability"] for t in a["five_doubles"]))

def test_symmetric_evidence_matches_control():
    xg={"xg":{"value":{"ready":True,"expected_goal_indicators":[3,1]},
              "reference":{"snapshot_sha256":"synthetic"}}}
    r=trial.arms([grid(),grid().T],[xg,xg])
    for a,b in zip(r["paired_control"]["full_score_grids"],r["independent_leg"]["full_score_grids"]):
        assert np.allclose(a,b,rtol=0,atol=1e-12)
    assert r["independent_leg"]["estimated_coverage"]==r["paired_control"]["estimated_coverage"]
    assert r["independent_leg"]["five_doubles"]==r["paired_control"]["five_doubles"]
    assert r["independent_leg"]["different_treatment_by_leg"]==[False,False]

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
    assert report["metrics"]["independent_leg"]["hits"]==1
    assert report["comparison"]["all_matched_pairs"]["head_to_head"]["both_hit"]==1
    assert report["comparison"]["different_evidence_treatment_only"]["matched_verified_pairs"]==0
    assert report["comparison"]["authenticated_treatment_counts"]=={"identical_evidence_treatment":1}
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
    rows=[{"metrics":{"paired_control":metric(a),"independent_leg":metric(b)}}
          for a,b in [(True,True),(True,False),(False,True),(False,False),(False,True)]]
    report=trial.summarize(rows)
    assert report["matched_verified_pairs"]==5
    assert report["head_to_head"]=={"both_hit":1,"current_only":1,"challenger_only":2,"both_miss":1}
    assert report["metrics"]["paired_control"]["hits"]==2
    assert report["metrics"]["independent_leg"]["hits"]==3
    assert report["paired_differences"]["hit"]["mean"]==pytest.approx(.2)
    assert trial.summarize([])["metrics"]["independent_leg"]["hit_rate"] is None


def test_new_cohort_preserves_original_protocol(tmp_path):
    import v45_independent_leg_trial_v2 as old
    assert old.TRIAL != trial.TRIAL and old.VERSION != trial.VERSION
    old_folder=tmp_path/old.TRIAL
    new_folder=tmp_path/trial.TRIAL
    old.protocol(old_folder,NOW,register=True)
    before=(old_folder/"protocol.json").read_bytes()
    new=trial.protocol(new_folder,NOW,register=True)
    assert "v45_independent_leg_trial_v3.py" in new["implementation_sha256"]
    with pytest.raises(ValueError,match="independent_leg_protocol_mismatch"):
        trial.protocol(old_folder,NOW,register=True)
    assert (old_folder/"protocol.json").read_bytes()==before
