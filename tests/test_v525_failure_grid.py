import numpy as np
import v52_failures as F

def test_primary_failure_diagnosis_uses_actual_primary_grid():
    old=np.zeros((11,11)); old[1,0]=.8; old[3,0]=.2
    new=np.zeros((11,11)); new[1,0]=.2; new[3,0]=.8
    legs=[{"v52_grid":old.tolist(),"v525_grid":new.tolist()} for _ in range(2)]
    record={"fixtures":legs,"v525_primary":{"status":"v525_primary"}}
    report=F.analyse(record,["3-0","3-0"])
    assert all(x["grid"]=="v525_grid" and x["rank"]==1 for x in report["legs"])
    record["v525_primary"]["status"]="fallback_v52"
    report=F.analyse(record,["3-0","3-0"])
    assert all(x["grid"]=="v52_grid" and x["rank"]==2 for x in report["legs"])

def test_missing_primary_grid_is_not_replaced_by_baseline():
    old=np.zeros((11,11)); old[1,0]=1.
    record={"fixtures":[{"v52_grid":old.tolist()} for _ in range(2)],"v525_primary":{"status":"v525_primary"}}
    report=F.analyse(record,["3-0","3-0"])
    assert all(x["grid"] is None for x in report["legs"])
