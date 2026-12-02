"""Dashboard validation: no ranking of incompatible samples or invented results."""
from datetime import datetime,timezone
import copy
import json
import pytest
from five_double_accuracy import wilson
from v44_early_history import digest
import v45_research_comparison_ui as ui

NOW=datetime(2035,1,1,tzinfo=timezone.utc)

def metric(n,h):
    return {"verified_pairs":n,"hits":h,"hit_rate":h/n if n else None,
            "wilson_95":wilson(h,n),"score_log_loss":2.0 if n else None,
            "outcome_brier":.5 if n else None}

def cohort(labels,n):
    return {"matched_verified_pairs":n,"metrics":{k:metric(n,n) for k in labels},
            "comparisons":{k:{"head_to_head":{"both_hit":n,"control_only":0,
                      "challenger_only":0,"both_miss":0}} for k in labels if k!=ui.CONTROL}}

def sample(n=0,pending=1):
    _,version,key,_,labels=ui.STUDIES[0]
    body={"protocol":{"version":version,"methods":list(labels),"automatic_promotion":False},
          "registered_at_utc":NOW.isoformat(),"implementation_sha256":{}}
    protocol={**body,"sha256":digest(body)}
    report={"version":version,"registered_at_utc":NOW.isoformat(),"as_of_utc":NOW.isoformat(),
            "automatic_promotion":False,"invalid_records":0,"settled_trial_days":n,
            "pending_pairs":pending,key:cohort(labels,n),
            "paired_against_v45":{k:cohort((ui.CONTROL,k),n) for k in labels if k!=ui.CONTROL},
            "issued_by_method":{k:n+pending for k in labels},"abstentions_by_method":{}}
    return protocol,report,version,key,labels

def test_zero_sample_is_pending():
    p,r,v,k,l=sample()
    n,rows,paired,availability=ui._validated_study(p,r,v,k,l,NOW)
    assert n==0 and all(row["Hit rate"]=="Pending" and row["Hits"] is None for row in rows)
    assert all(row["Issued"]==1 for row in availability)

def test_verified_sample_displays_actual_rate_and_intervals():
    p,r,v,k,l=sample(2)
    n,rows,_,_=ui._validated_study(p,r,v,k,l,NOW)
    assert n==2 and all(row["Hits"]==2 and row["Hit rate"]=="100.0%" for row in rows)
    assert all(row["95% interval"]!="Pending" for row in rows)

@pytest.mark.parametrize("defect",["denominator","rate","head","protocol","availability","invalid"])
def test_inconsistent_reports_withheld(defect):
    p,r,v,k,l=sample(2)
    if defect=="denominator": r[k]["metrics"][ui.CONTROL]["verified_pairs"]=1
    if defect=="rate": r[k]["metrics"][ui.CONTROL]["hit_rate"]=.3
    if defect=="head": r[k]["comparisons"]["v41_unified"]["head_to_head"]["both_hit"]=0
    if defect=="protocol": p["registered_at_utc"]="invalid"
    if defect=="availability": r["issued_by_method"][ui.CONTROL]=0
    if defect=="invalid": r["invalid_records"]=1
    with pytest.raises(ValueError):
        ui._validated_study(p,r,v,k,l,NOW)

def test_pairwise_cohort_can_be_larger_but_not_pooled():
    p,r,v,k,l=sample(2)
    r[k]=cohort(l,1)
    n,rows,paired,_=ui._validated_study(p,r,v,k,l,NOW)
    assert n==1
    assert all(row["Verified pairs"]==1 for row in rows)
    assert all(row["Verified pairs"]==2 for _,table in paired for row in table)
