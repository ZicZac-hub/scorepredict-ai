"""Synthetic V13-style selection ablation, not empirical performance."""
from datetime import datetime,timedelta,timezone
import json
import numpy as np
import pytest
import v45_v13_selection_trial as trial
import v45_daily_selection as daily
from forecast_ledger import append_file_record

NOW=datetime(2035,1,1,tzinfo=timezone.utc)

def grid():
    return np.outer([.30,.35,.20,.10,.04,.01],[.40,.30,.17,.08,.04,.01])

def model(fid):
    return {"provider":"API-Football","fixture_id":str(fid),"model_key":"v8",
            "model_version":"synthetic-v8","input_digest":f"synthetic-{fid}",
            "home_team_id":str(fid*10+1),"away_team_id":str(fid*10+2),
            "home_team":f"Home {fid}","away_team":f"Away {fid}","competition":"PL",
            "kickoff_utc":(NOW+timedelta(minutes=75+fid*5)).isoformat(),
            "captured_at_utc":(NOW-timedelta(minutes=30)).isoformat(),
            "evidence_as_of_utc":(NOW-timedelta(minutes=30)).isoformat(),
            "score_basis":"regulation","score_matrix":grid().tolist()}



def test_diversity_changes_only_selection(tmp_path):
    models=[model(1),model(2)]
    bundles=[{"xg":None,"market":None,"lineup":None} for _ in models]
    control=trial.integrated.combine_grids([m["score_matrix"] for m in models],bundles)
    arms=trial.arms(models,bundles,{"forecast":control},tmp_path,NOW)
    assert arms["v45_control"]==control
    for name in trial.METHODS[1:]:
        arm=arms[name]
        assert arm["status"]=="issued"
        assert arm["full_score_grids"]==control["full_score_grids"]
        assert len({(t["score1"],t["score2"]) for t in arm["five_doubles"]})==5
        assert arm["estimated_coverage"]<=control["estimated_coverage"]+1e-12
        assert arm["model_mass_cost"]>=0
        for t in arm["five_doubles"]:
            h,a=map(int,t["score1"].split("-"))
            j,k=map(int,t["score2"].split("-"))
            assert t["joint_probability"]==pytest.approx(
                arm["full_score_grids"][0][h][a]*arm["full_score_grids"][1][j][k])
    assert min(arms["v13_style_diversified"]["distinct_leg_scores"])>=1
    assert arms["v13_style_diversified"]["five_doubles"]!=control["five_doubles"]


def test_same_cohort_counts_and_no_zero_for_missing_samples():
    def metric(hit,p):
        return {"hit":hit,"score_log_loss":2.0,"outcome_brier":.5,
                "estimated_coverage":p,"set_brier_descriptive":(p-hit)**2}
    a,b,c=trial.METHODS
    rows=[{"metrics":{a:metric(True,.1),b:metric(False,.08),c:metric(True,.09)}},
          {"metrics":{a:metric(False,.1),b:metric(True,.08),c:metric(False,.09)}}]
    result=trial.summarize(rows)
    assert result["matched_verified_pairs"]==2
    assert result["comparisons"][b]["head_to_head"]=={
        "both_hit":0,"control_only":1,"challenger_only":1,"both_miss":0}
    assert result["comparisons"][b]["paired_differences"]["estimated_coverage"]["mean"]==pytest.approx(-.02)
    assert trial.summarize([])["metrics"][a]["hit_rate"] is None


def test_frozen_comparison_no_rewrite_and_pending_not_loss(tmp_path,monkeypatch):
    def evidence(*args,**kwargs):
        return {"xg":None,"market":None,"lineup":None},{"score":55,"statuses":{"history":"ready"},"points":{"history":35,"lineup":20}}
    monkeypatch.setattr(daily,"_evidence",evidence)
    for fid in (1,2):
        assert append_file_record(model(fid),root=tmp_path/"v10_prospective",kind="forecasts")
    earlier=NOW-timedelta(minutes=1)
    trial.run(root=tmp_path,now=earlier,clock=lambda:earlier,freeze=True)
    daily.freeze(root=tmp_path,now=NOW,clock=lambda:NOW)
    report=trial.run(root=tmp_path,now=NOW,clock=lambda:NOW,freeze=True)
    assert report["freeze"]["issued"]==1 and report["pending_pairs"]==1
    assert report["invalid_records"]==0
    assert report["all_three_matched"]["matched_verified_pairs"]==0
    path=next((tmp_path/trial.TRIAL/"trials").glob("*.json"))
    before=path.read_bytes()
    parent=next((tmp_path/"v45_daily_selection"/"sets").glob("*.json"))
    original=parent.read_bytes()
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
    assert report["invalid_records"]==0 and report["settled_trial_days"]==1
    assert report["all_three_matched"]["matched_verified_pairs"]==1
    assert report["all_three_matched"]["metrics"]["v45_control"]["hits"]==1
    assert report["automatic_promotion"] is False
    assert path.read_bytes()==before and parent.read_bytes()==original


def test_pre_registration_pair_is_excluded(tmp_path,monkeypatch):
    monkeypatch.setattr(daily,"_evidence",lambda *a,**kw:(
        {"xg":None,"market":None,"lineup":None},{"score":55,"statuses":{"history":"ready"},"points":{}}))
    for fid in (1,2):
        assert append_file_record(model(fid),root=tmp_path/"v10_prospective",kind="forecasts")
    daily.freeze(root=tmp_path,now=NOW,clock=lambda:NOW)
    later=NOW+timedelta(minutes=1)
    report=trial.run(root=tmp_path,now=later,clock=lambda:later,freeze=True)
    assert report["freeze"]["pre_registration_excluded"]==1
    assert not list((tmp_path/trial.TRIAL/"trials").glob("*.json"))
