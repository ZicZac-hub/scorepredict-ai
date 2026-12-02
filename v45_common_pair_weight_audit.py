"""Read-only chronological family-weight audit of authenticated V45 common pairs.

Replayed mixtures are NOT newly issued prospective forecasts. No provider calls,
archive edits, or model promotion. Correlated V45/V41 share one family budget.
"""
from collections import Counter
from datetime import datetime,timezone
import json
import math
from pathlib import Path

import numpy as np
import v45_common_pair_comparison as common
import v45_daily_selection as daily
from v44_early_history import digest
from v44_family_pool_research import family_pool,_likelihood,_weights,MIN_TRAIN_PAIRS
from professional_double_optimizer import optimal_five
from v42_research_trial import _metric,_mean_interval
from v45_lineups import _atomic_status
from v10_prospective import utc

VERSION="v45-common-pair-family-weight-audit-v1"
ROOT=Path("data")
FAMILIES={"integrated_correlated":("v45_control","v41_unified"),
          "poisson_xg":("v40_poisson_xg",),"historical_ratings":("v44_ratings_blend",)}
MIN_HOLDOUT=50
METHODS=("frozen_v45","equal_family","learned_family")


def load_cases(root,now):
    """Authenticate source trials through the existing full replay validator."""
    root=Path(root)
    folder=root/common.TRIAL
    if not (folder/"protocol.json").exists():
        return [],{"status":"awaiting_common_pair_registration"}
    try:
        report=common.run(root=root,now=now,freeze=False)
    except daily.BAD:
        return [],{"status":"common_pair_protocol_or_archive_unavailable"}
    if report["invalid_records"]:
        return [],{"status":"common_pair_integrity_failure",
                   "invalid_records":report["invalid_records"]}
    finals,_,_=daily._result_index(root/"v10_prospective",root/"prematch")
    cases=[]; rejected=Counter()
    for row in report["rows"]:
        if set(row["metrics"])!=set(common.METHODS):
            rejected["incomplete_family_roster"]+=1
            continue
        try:
            day=row["day"]
            record=json.loads((folder/"trials"/(day+".json")).read_text())
            parent=json.loads((root/"v45_daily_selection"/"sets"/(day+".json")).read_text())
            if (record["sha256"]!=digest({k:v for k,v in record.items() if k!="sha256"})
                    or parent["record_sha256"]!=digest({k:v for k,v in parent.items() if k!="record_sha256"})
                    or record["parent_sha256"]!=parent["record_sha256"]):
                raise ValueError("archive_digest_changed")
            # Use the original selection cutoff, not the later challenger
            # publication time, to determine which training finals were known.
            decision=utc(parent["cutoff_utc"])
            issued=utc(record["predicted_at_utc"])
            legs=parent["fixtures"]
            if len(legs)!=2 or not decision<=issued<min(utc(f["kickoff_utc"]) for f in legs):
                raise ValueError("invalid_decision_order")
            identities=[(str(f["provider"]),str(f["fixture_id"])) for f in legs]
            results=[finals.get(key) for key in identities]
            actual=[daily._final(f,r,now) for f,r in zip(legs,results)]
            if any(a is None for a in actual) or ["%d-%d"%a for a in actual]!=row["actual_scores"]:
                raise ValueError("settlement_changed")
            known=max(utc(r["verified_at_utc"]) for r in results)
            if not max(utc(f["kickoff_utc"]) for f in legs)<known<=now:
                raise ValueError("invalid_final_availability")
            arms=record["arms"]
            if any(arms[k]["status"]!="issued" or
                   _metric(arms[k],actual)!=row["metrics"][k] for k in common.METHODS):
                raise ValueError("metrics_changed")
            pools=family_pool({family:{k:arms[k]["full_score_grids"] for k in members}
                               for family,members in FAMILIES.items()})
            cases.append({"day":day,"decision":decision,"known":known,
                          "identities":identities,"names":tuple(pools),
                          "grids":np.stack(list(pools.values())),"actual":actual,
                          "control":row["metrics"]["v45_control"],
                          "trial_sha256":record["sha256"]})
        except daily.BAD:
            rejected["invalid_or_changed_trial"]+=1
    return cases,{"status":"authenticated_common_pairs","rejections":dict(rejected),
                  "settled_trial_days":report["settled_trial_days"],
                  "pending_pairs":report["pending_pairs"]}


def _mixed_metric(grids,weights,actual):
    matrix=np.tensordot(weights,grids,axes=1)
    choices=optimal_five(*matrix)
    if len(choices)!=5:
        raise ValueError("five_distinct_supported_scores_required")
    return _metric({"full_score_grids":matrix,"five_doubles":choices,
                    "estimated_coverage":math.fsum(p["joint_probability"] for p in choices)},actual)


def audit(cases):
    prepared=sorted(cases,key=lambda c:(c["decision"],c["day"]))
    seen=set(); history=[]; rows=[]; max_prior=0
    roster=tuple(sorted(FAMILIES))
    for c in prepared:
        identities=set(c["identities"])
        if (len(identities)!=2 or identities&seen or c["names"]!=roster
                or not c["decision"]<c["known"]):
            raise ValueError("invalid_or_repeated_common_pair")
        seen.update(identities)
        prior=[lik for known,lik in history if known<c["decision"]]
        max_prior=max(max_prior,len(prior))
        if len(prior)>=MIN_TRAIN_PAIRS:
            equal=np.full(len(roster),1/len(roster))
            weights=_weights(prior,len(roster))
            metrics={"frozen_v45":c["control"],
                     "equal_family":_mixed_metric(c["grids"],equal,c["actual"]),
                     "learned_family":_mixed_metric(c["grids"],weights,c["actual"])}
            rows.append({"day":c["day"],"decision_utc":c["decision"].isoformat(),
                         "trial_sha256":c["trial_sha256"],"training_pairs":len(prior),
                         "weights":dict(zip(roster,map(float,weights))),"metrics":metrics})
        history.append((c["known"],_likelihood(c["grids"],c["actual"])))
    n=len(rows)
    summary={}
    for method in METHODS:
        ms=[r["metrics"][method] for r in rows]
        hits=sum(m["hit"] for m in ms)
        summary[method]={"matched_holdout_pairs":n,"hits":hits,
                         "hit_rate":hits/n if n else None,"wilson_95":daily.wilson(hits,n),
                         **{k:math.fsum(m[k] for m in ms)/n if n else None
                            for k in ("score_log_loss","outcome_brier","set_brier_descriptive")}}
    deltas={m:{k:_mean_interval([float(r["metrics"][m][k])-
                                  float(r["metrics"]["frozen_v45"][k]) for r in rows])
               for k in ("hit","score_log_loss","outcome_brier","set_brier_descriptive")}
            for m in METHODS[1:]}
    return {"authenticated_complete_pairs":len(prepared),"maximum_available_training_pairs":max_prior,
            "minimum_training_pairs":MIN_TRAIN_PAIRS,"minimum_holdout_pairs":MIN_HOLDOUT,
            "matched_holdout_pairs":n,"holdout_minimum_met":n>=MIN_HOLDOUT,
            "metrics":summary,"paired_differences_vs_frozen_v45":deltas,"rows":rows}


def evaluate(*,root=ROOT,now=None):
    clock=utc(now or datetime.now(timezone.utc))
    cases,source=load_cases(root,clock)
    return {"version":VERSION,"as_of_utc":clock.isoformat(),"source":source,
            "families":FAMILIES,"comparison_scope":"retrospective_chronological_replay_only",
            "automatic_promotion":False,"external_requests":0,
            "target_70_percent_proven":False,**audit(cases)}


if __name__=="__main__":
    report=evaluate()
    _atomic_status(ROOT/"v45_common_pair_weight_audit"/"status.json",report)
    print(json.dumps(report,indent=2,allow_nan=False))
