"""Bounded offline audit; no production writes, API spend or sealed outcomes."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import v47_pro_five as V
import v52_2_research as R
from v52_3_intelligence import day_window, SEALED_START

def transfer_audit(rows):
    """Fixed temperature-only chronological V51 development experiment.
    Does not claim V52 transfer accuracy; genuine V52 observations are required.
    """
    import math
    import v52_2_model as C
    daily=[]
    for day in sorted({r["day"] for r in rows if r["v51"] is not None}):
        test=[r for r in rows if r["day"]==day and r["v51"] is not None]
        at=min(r["cutoff"] for r in test)
        train=[r for r in R.training(rows,at) if r["v51"] is not None and r["day"]<day]
        if len(train)<200:
            continue
        params=C.fit(train,"v51",active=(0,),min_games=200)
        base=[]; challenger=[]
        for r in test:
            cell=C.cell(r["actual"])
            base.append(-math.log(max(float(r["v51"][cell]),1e-12)))
            q=C.apply(r["v51"],r["core"],params)
            challenger.append(-math.log(max(float(q[cell]),1e-12)))
        daily.append({"day":day,"training_games":len(train),"test_games":len(test),
                      "baseline_log_loss":sum(base)/len(base),
                      "challenger_log_loss":sum(challenger)/len(challenger)})
    return {"status":"v51_development_only" if daily else "insufficient_chronological_data",
            "test_days":len(daily),"test_games":sum(d["test_games"] for d in daily),
            "daily":daily,"v52_transfer_validated":False}

def run(root, now, max_days):
    # Restrict the entire audit to pre-holdout time; do not call the inherited
    # dataset after the seal starts (it may load settled results before filtering).
    if now >= day_window(SEALED_START)[0]:
        return {"status":"sealed: offline runner disabled until separate protocol review",
                "production_approved":False}
    rows, finals=R.dataset(root,now)
    sources={s:sum(r[s] is not None for r in rows) for s in ("v51","v52","market")}
    daily=Counter(r["day"] for r in rows)
    end=now.astimezone(__import__("zoneinfo").ZoneInfo("Australia/Sydney")).date()
    days=[str(end-timedelta(days=i)) for i in range(max_days,0,-1)]
    # Inherited replay is bounded and deliberately no new providers.
    report=R.run(root=root,now=now,days=days,write=False,layer_max_cutoffs=2)
    return {"status":"research_only","training_inventory":sources,"days_with_verified_games":dict(daily),
            "official_v52_registered":"2026-12-14","requested_replay_days":days,
            "result_inventory_count":len(finals),"transfer_audit":transfer_audit(rows),"v522_report":report,
            "production_approved":False,
            "note":"No new models fitted against official V52 outcomes; no promotion."}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--max-days",type=int,default=2,choices=range(1,4))
    p.add_argument("--output",default="/tmp/v523-report.json")
    args=p.parse_args()
    result=run(V.ROOT,datetime.now(timezone.utc),args.max_days)
    Path(args.output).write_text(json.dumps(result,default=str,indent=2,allow_nan=False))
    print(json.dumps({k:v for k,v in result.items() if k!="v522_report"},default=str))
