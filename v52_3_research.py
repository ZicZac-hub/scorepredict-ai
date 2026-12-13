"""Bounded offline audit; no production writes, API spend or sealed outcomes."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import v47_pro_five as V
import v52_2_research as R
from v52_3_intelligence import day_window, SEALED_START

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
            "result_inventory_count":len(finals),"v522_report":report,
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
