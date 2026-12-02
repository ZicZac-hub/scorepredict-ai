"""Offline common-cohort integrity checks; not empirical accuracy."""
from datetime import datetime,timedelta,timezone
import json
import numpy as np
import pytest
import v45_common_pair_comparison as trial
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


def test_missing_sources_do_not_become_fabricated_challenger(tmp_path,monkeypatch):
    models=[model(1),model(2)]
    bundles=[{"xg":None,"market":None,"lineup":None} for _ in models]
    control=trial.integrated.combine_grids([m["score_matrix"] for m in models],bundles)
    monkeypatch.setattr(trial.v44,"receipt_for",lambda *a:None)
    result=trial.arms(models,bundles,{"forecast":control},tmp_path,NOW)
    assert result["v45_control"]==control
    assert result["v40_poisson_xg"]["status"]=="abstained"
    assert result["v44_ratings_blend"]["status"]=="abstained"
    assert result["v41_unified"]["status"]=="issued"


def test_same_cohort_counts_exclude_missing_arms():
    def metric(hit):
        return {"hit":hit,"score_log_loss":2.0,"outcome_brier":.5,
                "estimated_coverage":.1}
    a,b,c,d=trial.METHODS
    rows=[{"metrics":{a:metric(True),b:metric(False),c:metric(True),d:metric(False)}},
          {"metrics":{a:metric(False),c:metric(True)}}]
    complete=trial.summarize(rows)
    assert complete["matched_verified_pairs"]==1
    assert all(m["verified_pairs"]==1 for m in complete["metrics"].values())
    paired=trial.summarize(rows,(a,c))
    assert paired["matched_verified_pairs"]==2
    assert paired["metrics"][c]["hits"]==2
    assert paired["comparisons"][c]["head_to_head"]["challenger_only"]==1
    assert trial.summarize([])["metrics"][a]["hit_rate"] is None


def test_frozen_comparison_no_backfill_and_pending_not_loss(tmp_path,monkeypatch):
    def evidence(*args,**kwargs):
        return {"xg":None,"market":None,"lineup":None},{"score":55,"statuses":{"history":"ready"},"points":{"history":35,"lineup":20}}
    monkeypatch.setattr(daily,"_evidence",evidence)
    monkeypatch.setattr(trial.v44,"receipt_for",lambda *a:None)
    for fid in (1,2):
        assert append_file_record(model(fid),root=tmp_path/"v10_prospective",kind="forecasts")
    earlier=NOW-timedelta(minutes=1)
    trial.run(root=tmp_path,now=earlier,clock=lambda:earlier,freeze=True)
    daily.freeze(root=tmp_path,now=NOW,clock=lambda:NOW)
    report=trial.run(root=tmp_path,now=NOW,clock=lambda:NOW,freeze=True)
    assert report["freeze"]["issued"]==1 and report["pending_pairs"]==1
    assert report["invalid_records"]==0
    assert report["all_four_matched"]["matched_verified_pairs"]==0
    assert report["abstentions_by_method"]["v40_poisson_xg"]==1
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
    assert report["all_four_matched"]["matched_verified_pairs"]==0
    assert report["paired_against_v45"]["v41_unified"]["matched_verified_pairs"]==1
    assert report["paired_against_v45"]["v41_unified"]["metrics"]["v45_control"]["hits"]==1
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


def test_all_four_policies_issue_when_both_legs_qualify(tmp_path,monkeypatch):
    models=[model(1),model(2)]
    xg={"value":{"ready":True,"expected_goal_indicators":[2.0,1.1]},
        "reference":{"snapshot_sha256":"synthetic"}}
    bundles=[{"xg":xg,"market":None,"lineup":None} for _ in models]
    control=trial.integrated.combine_grids([m["score_matrix"] for m in models],bundles)
    monkeypatch.setattr(trial.v44,"receipt_for",lambda model,*a:(
        NOW,model["fixture_id"],{"fixture":{},"history":[],"as_of_utc":NOW.isoformat(),
                                  "receipt_sha256":"synthetic-"+model["fixture_id"]}))
    monkeypatch.setattr(trial.v44.ratings,"predict",lambda *a:{"status":"ready","grid":grid()})
    output=trial.arms(models,bundles,{"forecast":control},tmp_path,NOW)
    assert set(output)==set(trial.METHODS)
    for arm in output.values():
        assert arm["status"]=="issued"
        assert len({(t["score1"],t["score2"]) for t in arm["five_doubles"]})==5
        assert all(np.asarray(g).sum()==pytest.approx(1) for g in arm["full_score_grids"])
    assert len(output["v44_ratings_blend"]["history_receipts"])==2
