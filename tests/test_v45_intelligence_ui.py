from datetime import datetime,timezone
import json
import pytest
from v45_intelligence_ui import _comparison_rows,_independent_comparison

NOW=datetime(2035,1,1,tzinfo=timezone.utc)

def metrics(n,hits):
    return {"verified_pairs":n,"hits":hits,"hit_rate":hits/n if n else None,
            "score_log_loss":2.0 if n else None,"outcome_brier":.5 if n else None}

def cohort(n=0):
    return {"matched_verified_pairs":n,
            "metrics":{"paired_control":metrics(n,0),"independent_leg":metrics(n,n)},
            "head_to_head":{"both_hit":0,"both_miss":0,"current_only":0,"challenger_only":n}}

def test_missing_sample_is_pending_not_zero_percent():
    rows=_comparison_rows(cohort())
    assert all(r["Hits"] is None and r["Hit rate"]=="Pending" for r in rows)
    rows=_comparison_rows(cohort(2))
    assert rows[0]["Hit rate"]=="0.0%" and rows[1]["Hit rate"]=="100.0%"

def test_mismatched_cohort_is_withheld():
    data=cohort(2)
    data["metrics"]["paired_control"]["verified_pairs"]=1
    with pytest.raises(ValueError,match="sample_mismatch"):
        _comparison_rows(data)

class Panel:
    def __init__(self):
        self.warnings=[];self.tables=[];self.info_messages=[]
    def subheader(self,*a):pass
    def caption(self,*a):pass
    def write(self,*a):pass
    def metric(self,*a):pass
    def columns(self,n):return [self]*n
    def dataframe(self,rows,**kw):self.tables.append(rows)
    def info(self,s):self.info_messages.append(s)
    def warning(self,s):self.warnings.append(s)
    def expander(self,*a):return self
    def __enter__(self):return self
    def __exit__(self,*a):return False

def test_published_comparison_registration_and_missing_report(tmp_path):
    panel=Panel()
    _independent_comparison(panel,root=tmp_path,now=NOW)
    assert panel.info_messages and not panel.tables
    folder=tmp_path/"v45_independent_leg_trial"
    folder.mkdir()
    version="v45-independent-leg-evidence-v1"
    protocol={"protocol":{"version":version},"registered_at_utc":NOW.isoformat()}
    report={"version":version,"registered_at_utc":NOW.isoformat(),"as_of_utc":NOW.isoformat(),
            "matched_verified_pairs":0,"pending_pairs":0,"invalid_records":0,
            "comparison":{"all_matched_pairs":cohort(),"different_evidence_treatment_only":cohort()}}
    (folder/"protocol.json").write_text(json.dumps(protocol))
    (folder/"status.json").write_text(json.dumps(report))
    panel=Panel()
    _independent_comparison(panel,root=tmp_path,now=NOW)
    assert len(panel.tables)==2 and not panel.warnings
    assert any("No matched" in msg for msg in panel.info_messages)
    report["registered_at_utc"]="wrong"
    (folder/"status.json").write_text(json.dumps(report))
    panel=Panel()
    _independent_comparison(panel,root=tmp_path,now=NOW)
    assert panel.warnings and not panel.tables
