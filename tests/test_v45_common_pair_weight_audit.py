"""Synthetic chronology tests; no empirical accuracy claim."""
from datetime import datetime,timedelta,timezone
import numpy as np
import pytest
import v45_common_pair_weight_audit as audit

NOW=datetime(2035,1,1,tzinfo=timezone.utc)

def case(i,*,known=None):
    decision=NOW+timedelta(days=i)
    a=np.outer([.4,.3,.15,.1,.05],[.4,.3,.15,.1,.05])
    b=np.outer([.1,.5,.2,.1,.1],[.5,.2,.15,.1,.05])
    c=np.outer([.2,.2,.2,.2,.2],[.2,.2,.2,.2,.2])
    grids=np.stack([np.stack([g,g]) for g in (a,b,c)])
    actual=[(0,0),(0,0)]
    return {"day":str(i),"decision":decision,
            "known":known or decision+timedelta(hours=6),
            "identities":[("API-Football",str(i*2)),("API-Football",str(i*2+1))],
            "names":tuple(sorted(audit.FAMILIES)),"grids":grids,"actual":actual,
            "control":audit._mixed_metric(grids,np.array([1.,0.,0.]),actual),
            "trial_sha256":str(i)}

def test_empty_archive_is_pending(tmp_path):
    report=audit.evaluate(root=tmp_path,now=NOW)
    assert report["source"]["status"]=="awaiting_common_pair_registration"
    assert report["matched_holdout_pairs"]==0
    assert report["metrics"]["learned_family"]["hit_rate"] is None
    assert report["automatic_promotion"] is False
    assert report["external_requests"]==0

def test_walk_forward_requires_actual_prior_verified_results():
    # Two older trials have results verified after the target decision.
    # Neither may enter its training data, even though available today.
    n=audit.MIN_TRAIN_PAIRS
    target=NOW+timedelta(days=n+2)
    rows=[case(i) for i in range(n)]
    rows += [case(n,known=target),case(n+1,known=target+timedelta(days=1)),case(n+2)]
    report=audit.audit(rows)
    selected=next(r for r in report["rows"] if r["day"]==str(n+2))
    assert selected["training_pairs"]==n
    assert sum(selected["weights"].values())==pytest.approx(1)
    assert all(w>0 for w in selected["weights"].values())
    assert report["holdout_minimum_met"] is False

def test_future_outcome_cannot_change_earlier_weights():
    rows=[case(i) for i in range(audit.MIN_TRAIN_PAIRS+2)]
    first=audit.audit(rows)["rows"][0]
    rows[-1]["actual"]=[(4,4),(4,4)]
    second=audit.audit(rows)["rows"][0]
    assert first==second
    assert first["training_pairs"]==audit.MIN_TRAIN_PAIRS

def test_duplicate_fixture_and_wrong_roster_rejected():
    a,b=case(0),case(1)
    b["identities"][0]=a["identities"][0]
    with pytest.raises(ValueError,match="invalid_or_repeated"):
        audit.audit([a,b])
    b=case(1)
    b["names"]=("incorrect",)
    with pytest.raises(ValueError,match="invalid_or_repeated"):
        audit.audit([a,b])

def test_correlated_models_share_one_family():
    assert len(audit.FAMILIES)==3
    assert audit.FAMILIES["integrated_correlated"]==("v45_control","v41_unified")
    assert set(k for group in audit.FAMILIES.values() for k in group)==set(audit.common.METHODS)
