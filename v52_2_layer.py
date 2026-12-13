"""Strict paired calibration of V52's original layer on its actual live inputs.
Reconstruct only authenticated frozen games. Reject grid/weight mismatches
rather than replacing missing historical inputs with later evidence.
"""
from collections import defaultdict
import math
import numpy as np
import v47_pro_five as V
import v52_live as Live
import v52_model as L
import v52_2_model as C

PROTOCOL="v522-v52-layer-parity-v1"


def components(base,raw):
    # The same components and raw odds definition used by v52_live.leg_model.
    return L.components(base,raw)


def apply(base,raw,params):
    return L.apply(base,components(base,raw),params)


def reconstruct(root,rows,max_cutoffs=8):
    eligible=[r for r in rows if r.get("v52") is not None and r.get("v51") is not None
              and r.get("market") is not None]
    groups=defaultdict(list)
    for r in eligible:
        groups[r["cutoff"]].append(r)
    cutoffs=sorted(groups)[-max_cutoffs:] if max_cutoffs>0 else []
    source=Live.E.Slates(root)
    out=[];rejected=defaultdict(int)
    for at in cutoffs:
        candidates={str(x["forecast"]["fixture_id"]):x for x in source.all_rows_at(at)}
        for r in groups[at]:
            row=candidates.get(r["fid"])
            if row is None:
                rejected["missing_asof_candidate"]+=1
                continue
            raw=row.get("v48_probs") or row.get("probs")
            if not raw:
                rejected["missing_asof_odds"]+=1
                continue
            model=source.model(row,at)
            if bool(model.get("core_evidence"))!=r["core"]:
                rejected["core_evidence_mismatch"]+=1
                continue
            base=C.grid(model["v51_matrix"])
            market=C.grid(model["market"])
            q=C.grid(model["matrix"])
            if any(float(np.max(np.abs(a-b)))>2e-6 for a,b in
                   ((base,r["v51"]),(market,r["market"]),(q,r["v52"]))):
                rejected["frozen_grid_mismatch"]+=1
                continue
            current_weights=source.weights(at)
            layer=model.get("v52_layer") or {}
            if (r.get("weights_sha256")!=current_weights.get("file_sha256")
                    or r.get("layer_sha256")!=layer.get("file_sha256")):
                rejected["frozen_weights_mismatch"]+=1
                continue
            # Test parity using the exact same raw odds and frozen layer
            # parameters, before the game may enter the calibration dataset.
            if np.max(np.abs(apply(base,raw,layer.get("params",{}))-q))>2e-6:
                rejected["shared_application_mismatch"]+=1
                continue
            out.append({**r,"full":base,"market":market,"raw":raw})
    return out,{"frozen_eligible":len(eligible),"cutoffs_total":len(groups),
                "cutoffs_checked":len(cutoffs),"parity_passed":len(out),
                "rejections":dict(rejected),"scope":"bounded most recent cutoffs; not a complete archive"}


def design(rows,source):
    xs=[];lbs=[];ys=[];days=[]
    for r in rows:
        base=r[source]
        x,lb=L.design(base,components(base,r["raw"]))
        xs.append(x);lbs.append(lb);ys.append(L.cell(r["actual"]));days.append(r["day"])
    return {"X":np.array(xs),"lb":np.array(lbs),"y":np.array(ys,dtype=int),"days":days}


def fit(rows,source):
    if not rows:
        return {"params":{},"reason":"no authenticated input rows"}
    return L.select_and_fit(design(rows,source))


def compare(rows):
    """Same-game chronological comparison, with nested term selection in L.
    V52.2's prospective holdout is excluded by the upstream dataset."""
    per_day=defaultdict(list); counts=defaultdict(int); losses=defaultdict(list)
    fits={}
    for day in sorted({r["day"] for r in rows}):
        test=[r for r in rows if r["day"]==day]
        first=min(r["cutoff"] for r in test)
        train=[r for r in rows if r["day"]<day and r["verified"]<first]
        if len(train)<L.MIN_TRAIN_GAMES or len({r["day"] for r in train})<5:
            continue
        market=fit(train,"market")
        full=fit(train,"full")
        core={str(flag):fit([r for r in train if r["core"]==flag],"full") for flag in (True,False)}
        fits[day]={"market":market,"full":full,"conditional":core}
        gains=defaultdict(list)
        for r in test:
            q=r["full"]
            params=core[str(r["core"])]
            if params.get("games",0)<L.MIN_TRAIN_GAMES or params.get("days",0)<5:
                params=full
            grids={"production":r["v52"],"market_base_calibration":apply(r["market"],r["raw"],market["params"]),
                   "market_to_full_transfer":apply(q,r["raw"],market["params"]),
                   "full_evidence_calibration":apply(q,r["raw"],full["params"]),
                   "conditional_full_calibration":apply(q,r["raw"],params["params"])}
            cell=C.cell(r["actual"])
            baseline=-math.log(max(float(r["v52"][cell]),1e-12))
            for name,g in grids.items():
                ll=-math.log(max(float(g[cell]),1e-12))
                losses[name].append(ll);counts[name]+=1;gains[name].append(baseline-ll)
        for name,g in gains.items():
            per_day[name].append(float(np.mean(g)))
    return {"protocol":PROTOCOL,"test_days":len(fits),
            "same_fixture_metrics":{k:{"games":counts[k],"log_loss":float(np.mean(v)),
                                      "gain_vs_production_day_ci95":C.block_interval(per_day[k])}
                                    for k,v in losses.items()},
            "note":"No test days means insufficient strict parity-verified frozen games."}
