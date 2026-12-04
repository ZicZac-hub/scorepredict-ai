"""Future-only common-pair comparison of V45 and numerical V40/V41/V44 policies."""
import argparse
from collections import Counter
from datetime import timedelta
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import v45_daily_selection as daily
import v43_prediction as integrated
import v40_poisson_xg_ablation_v2 as v40
import v41_unified_trial_v2 as v41
import v44_ratings_prospective as v44
from v42_research_trial import _implementation, _metric, _mean_interval, _references
from v44_early_history import _once, digest
from v45_lineups import _atomic_status
from v10_prospective import utc
from source_capture_clock import capture_clock

VERSION = "v45-common-pair-model-comparison-v2"
TRIAL = "v45_common_pair_comparison_v2"
METHODS = ("v45_control", "v40_poisson_xg", "v41_unified", "v44_ratings_blend")
MIN_REVIEW_PAIRS = 100
PROTOCOL = {"version":VERSION,"methods":list(METHODS),"same_daily_pair":True,
            "evidence_cutoff":"original_v45_decision",
            "comparison":"numerical_policies_adapted_to_v45_sources_not_native_version_records",
            "missing_evidence":"record_abstention_no_substitution",
            "primary_cohort":"all_four_issued_and_verified",
            "secondary_cohort":"each_challenger_and_control_both_issued_and_verified",
            "minimum_lead_minutes":15,"minimum_review_pairs":MIN_REVIEW_PAIRS,
            "automatic_promotion":False}


def protocol(folder, now, register=False):
    path = Path(folder)/"protocol.json"
    here = Path(__file__).resolve().parent
    names = ("v45_common_pair_comparison.py", "v43_prediction.py", "v45_daily_selection.py",
             "v40_poisson_xg_ablation_v2.py", "v41_unified_trial_v2.py",
             "v44_ratings_prospective.py", "v44_score_driven_research.py",
             "v44_early_history_audit.py", "v44_pair_transfer_research.py",
             "v44_family_pool_research.py", "history_pipeline.py", "v45_sportmonks_evidence.py",
             "sportmonks_xg_shadow.py", "sportmonks_xg_validation.py",
             "v44_early_history.py", "v44_live_evidence_diagnostics.py",
             "v45_lineups.py", "source_capture_clock.py", "verified_result_index.py")
    body = {"protocol": PROTOCOL, "implementation_sha256": {
        **_implementation(), **{n:hashlib.sha256((here/n).read_bytes()).hexdigest() for n in names}}}
    if register and not path.exists():
        row = {**body, "registered_at_utc": now.isoformat()}
        _once(path, {**row, "sha256": digest(row)})
    row = json.loads(path.read_text())
    if (any(row.get(k) != v for k,v in body.items())
            or row["sha256"] != digest({k:v for k,v in row.items() if k!="sha256"})
            or utc(row["registered_at_utc"]) > now):
        raise ValueError("common_pair_protocol_mismatch")
    return row


def arms(models, bundles, parent, root, cutoff):
    """Compare numerical policies on the original V45 cutoff, not their old cohorts."""
    control=parent["forecast"]
    computed=integrated.combine_grids([m["score_matrix"] for m in models],bundles)
    if not _same_arm(computed,control):
        raise ValueError("parent_control_changed")
    output={"v45_control":control}
    output["v40_poisson_xg"]=v40._arms(models,bundles)["poisson_xg"]
    output["v41_unified"]=v41._arms(models,bundles)["unified_final"]
    # The rating experiment requires the exact authenticated history on BOTH legs.
    receipts=[]
    challenger=[]
    try:
        for model in models:
            match=v44.receipt_for(model,cutoff,Path(root)/"v44_early_history")
            if match is None:
                raise ValueError("missing_exact_early_history")
            _,key,receipt=match
            prediction=v44.ratings.predict(receipt["fixture"],receipt["history"],receipt["as_of_utc"])
            if prediction["status"]!="ready":
                raise ValueError("insufficient_qualified_team_history")
            challenger.append(prediction["grid"])
            receipts.append({"receipt_key":key,"receipt_sha256":receipt["receipt_sha256"]})
        blended=[v44.ratings._blend(v44._grid(m["score_matrix"]),g)
                 for m,g in zip(models,challenger)]
        arm=v44._arm(blended)
        arm["full_score_grids"]=[np.asarray(g).tolist() for g in arm["full_score_grids"]]
        output["v44_ratings_blend"]={**arm,"status":"issued","history_receipts":receipts}
    except daily.BAD:
        output["v44_ratings_blend"]={"status":"abstained","reason":"qualified_exact_history_unavailable"}
    return output


def _read_parent(path, root, now, valid_days):
    parent = json.loads(path.read_text())
    if (path.stem not in valid_days or parent["version"]!=daily.VERSION
            or parent["record_sha256"]!=digest({k:v for k,v in parent.items() if k!="record_sha256"})):
        raise ValueError("parent_not_authenticated")
    predicted, decision = map(utc,(parent["predicted_at_utc"],parent["cutoff_utc"]))
    models = daily._sources(root/"v10_prospective",
                           dict(zip(("first","second"),parent["fixtures"])),predicted)
    if not decision<=predicted<=now or not daily._distinct(*models):
        raise ValueError("invalid_parent_time_or_identity")
    bundles = [daily._evidence(m,root,decision)[0] for m in models]
    if _references(bundles)!=parent["component_sources"]:
        raise ValueError("parent_evidence_changed")
    # Grade the exact original tickets and probabilities, not a replayed control.
    computed=arms(models,bundles,parent,root,decision)
    return parent,models,computed


def _same_arm(left,right):
    return digest(left)==digest(right) or daily._bounded_grid_replay(left,right)


def run(*, root=Path("data"), now=None, clock=None, freeze=False):
    root=Path(root)
    now, observed=capture_clock(now,clock)
    folder=root/TRIAL
    p=protocol(folder,now,register=freeze)
    registration=utc(p["registered_at_utc"])
    parent_dir=root/"v45_daily_selection"/"sets"
    valid_days={r["day"] for r in daily.evaluate(root=root,now=now)["rows"]}
    counts=Counter()
    if freeze:
        for path in sorted(parent_dir.glob("*.json")):
            dest=folder/"trials"/path.name
            if dest.exists():
                continue
            try:
                # Never calculate a challenger on a historical, pre-registration pair.
                raw=json.loads(path.read_text())
                if utc(raw["predicted_at_utc"])<registration:
                    counts["pre_registration_excluded"]+=1
                    continue
                if any(utc(f["kickoff_utc"])-now<=daily.MIN_LEAD for f in raw["fixtures"]):
                    counts["missed_pre_match_window"]+=1
                    continue
                parent,models,computed=_read_parent(path,root,now,valid_days)
                ended=observed()
                if any(utc(m["kickoff_utc"])-ended<=daily.MIN_LEAD for m in models):
                    counts["missed_pre_match_window"]+=1
                    continue
                body={"version":VERSION,"day":path.stem,"protocol_sha256":p["sha256"],
                      "parent_sha256":parent["record_sha256"],
                      "predicted_at_utc":ended.isoformat(),"arms":computed}
                counts["issued"]+=int(_once(dest,{**body,"sha256":digest(body)}))
            except daily.BAD:
                counts["invalid_parent"]+=1
    finals,conflicts,_=daily._result_index(root/"v10_prospective",root/"prematch")
    scored=[]; pending=0; invalid=0; seen=set(); seen_events=set(); issued_counts=Counter(); abstentions=Counter()
    for path in sorted((folder/"trials").glob("*.json")):
        try:
            row=json.loads(path.read_text())
            parent,models,computed=_read_parent(parent_dir/path.name,root,now,valid_days)
            issued=utc(row["predicted_at_utc"])
            if (row["version"]!=VERSION or row["day"]!=path.stem
                    or row["protocol_sha256"]!=p["sha256"]
                    or row["parent_sha256"]!=parent["record_sha256"]
                    or row["sha256"]!=digest({k:v for k,v in row.items() if k!="sha256"})
                    or not registration<=utc(parent["predicted_at_utc"])<=issued<=now
                    or any(utc(m["kickoff_utc"])-issued<=daily.MIN_LEAD for m in models)
                    or set(row["arms"])!=set(METHODS)
                    or not all(_same_arm(computed[k],row["arms"][k]) for k in METHODS)):
                raise ValueError("invalid_trial")
            identities={daily._identity(m) for m in models}
            events={(utc(m["kickoff_utc"]), " ".join(m["home_team"].casefold().split()),
                     " ".join(m["away_team"].casefold().split())) for m in models}
            if seen&identities or seen_events&events:
                raise ValueError("repeated_fixture")
            seen.update(identities)
            seen_events.update(events)
            for name,arm in row["arms"].items():
                if arm["status"]=="issued":
                    issued_counts[name]+=1
                else:
                    abstentions[name]+=1
            actual=[daily._final(m,finals.get(daily._identity(m)),now) for m in models]
            if any(s is None for s in actual):
                pending+=1
                continue
            scored.append({"day":path.stem,
                           "actual_scores":[f"{h}-{a}" for h,a in actual],
                           "metrics":{k:_metric(row["arms"][k],actual) for k in METHODS
                                      if row["arms"][k]["status"]=="issued"}})
        except daily.BAD:
            invalid+=1
    complete=summarize(scored,METHODS)
    paired={name:summarize(scored,("v45_control",name)) for name in METHODS[1:]}
    return {"version":VERSION,"registered_at_utc":p["registered_at_utc"],
            "as_of_utc":now.isoformat(),"freeze":dict(counts),
            "settled_trial_days":len(scored),"pending_pairs":pending,
            "invalid_records":invalid,"result_conflicts":len(conflicts),
            "issued_by_method":dict(issued_counts),"abstentions_by_method":dict(abstentions),
            "all_four_matched":complete,"paired_against_v45":paired,
            "rows":scored,"minimum_review_pairs":MIN_REVIEW_PAIRS,
            "review_sample_met":complete["matched_verified_pairs"]>=MIN_REVIEW_PAIRS,
            "automatic_promotion":False,"external_requests":0}


def summarize(scored, methods=METHODS):
    """Only common issued, settled rows enter each explicitly named denominator."""
    common=[r for r in scored if all(k in r["metrics"] for k in methods)]
    n=len(common)
    metrics={}
    comparisons={}
    for name in methods:
        rows=[r["metrics"][name] for r in common]
        hits=sum(r["hit"] for r in rows)
        metrics[name]={"verified_pairs":n,"hits":hits,"hit_rate":hits/n if n else None,
                       "wilson_95":daily.wilson(hits,n),
                       **{k:math.fsum(r[k] for r in rows)/n if n else None
                          for k in ("score_log_loss","outcome_brier","estimated_coverage")}}
        if name!="v45_control":
            outcomes=Counter()
            for row in common:
                a,b=(row["metrics"][k]["hit"] for k in ("v45_control",name))
                outcomes["both_hit" if a and b else "control_only" if a else
                         "challenger_only" if b else "both_miss"]+=1
            comparisons[name]={"head_to_head":{k:outcomes[k] for k in
                                ("both_hit","control_only","challenger_only","both_miss")},
                "paired_differences":{k:_mean_interval([float(r["metrics"][name][k])-
                    float(r["metrics"]["v45_control"][k]) for r in common])
                    for k in ("hit","score_log_loss","outcome_brier")}}
    return {"matched_verified_pairs":n,"metrics":metrics,"comparisons":comparisons}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze",action="store_true")
    args=parser.parse_args()
    report=run(freeze=args.freeze)
    if report["invalid_records"]:
        raise SystemExit("Common-pair trial integrity failure")
    _atomic_status(Path("data")/TRIAL/"status.json",report)
    print(json.dumps(report,indent=2,allow_nan=False))
