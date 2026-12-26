"""Synthetic tests; never claim empirical model improvement."""
from datetime import datetime,timedelta,timezone
import json
import numpy as np
import pytest
import v45_diversified_trial as trial
import v45_daily_selection as daily
from forecast_ledger import append_file_record

NOW=datetime(2035,1,1,tzinfo=timezone.utc)

def grid():
    return np.outer([.30,.35,.20,.10,.04,.01],[.40,.30,.17,.08,.04,.01])

def test_diversification_cap_coverage_and_grid_preservation():
    from copy import deepcopy
    from collections import Counter
    base=trial.arms([grid(),grid().T],[{},{}])
    control=base["paired_control"]
    before=deepcopy(control)
    challenger=trial.arms([grid(),grid().T],[{},{}],frozen_control=control)["diversified"]
    assert control==before
    assert challenger["full_score_grids"]==before["full_score_grids"]
    picks=challenger["five_doubles"]
    assert len({(p["score1"],p["score2"]) for p in picks})==5
    assert all(max(Counter(p[k] for p in picks).values())<=2 for k in ("score1","score2"))
    assert challenger["estimated_coverage"]<=control["estimated_coverage"]+1e-12
    assert challenger["estimated_coverage"]==pytest.approx(sum(p["joint_probability"] for p in picks))
    assert challenger["constraint_feasible"] is True


def test_constrained_optimizer_matches_full_brute_force_small_grid():
    from itertools import combinations
    from collections import Counter
    a=np.array([[.55,.25],[.15,.05]])
    b=np.array([[.6,.22],[.12,.06]])
    cells=[(i,j,float(p*q)) for i,p in enumerate(a.ravel()) for j,q in enumerate(b.ravel())]
    best=max(sum(t[2] for t in group) for group in combinations(cells,5)
             if max(Counter(t[0] for t in group).values())<=2
             and max(Counter(t[1] for t in group).values())<=2)
    result=trial.diversified_five(a,b)
    assert sum(t["joint_probability"] for t in result)==pytest.approx(best)
    assert result==trial.diversified_five(a,b)
    assert trial.diversified_five([[1.,0.],[0.,0.]],b) is None
    with pytest.raises(ValueError):
        trial.diversified_five([[1.,1.],[0.,0.]],b)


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
    assert report["metrics"]["diversified"]["verified_pairs"]==1
    assert sum(report["comparison"]["all_matched_pairs"]["head_to_head"].values())==1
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
    rows=[{"metrics":{"paired_control":metric(a),"diversified":metric(b)}}
          for a,b in [(True,True),(True,False),(False,True),(False,False),(False,True)]]
    report=trial.summarize(rows)
    assert report["matched_verified_pairs"]==5
    assert report["head_to_head"]=={"both_hit":1,"current_only":1,"challenger_only":2,"both_miss":1}
    assert report["metrics"]["paired_control"]["hits"]==2
    assert report["metrics"]["diversified"]["hits"]==3
    assert report["paired_differences"]["hit"]["mean"]==pytest.approx(.2)
    assert trial.summarize([])["metrics"]["diversified"]["hit_rate"] is None


def test_protocol_is_write_once(tmp_path):
    folder=tmp_path/trial.TRIAL
    trial.protocol(folder,NOW,register=True)
    path=folder/"protocol.json"
    before=path.read_bytes()
    trial.protocol(folder,NOW,register=True)
    assert path.read_bytes()==before
    altered=json.loads(before)
    altered["protocol"]["single_leg_transform"]="wrong"
    path.write_text(json.dumps(altered))
    with pytest.raises(ValueError,match="diversified_protocol_mismatch"):
        trial.protocol(folder,NOW,register=True)
