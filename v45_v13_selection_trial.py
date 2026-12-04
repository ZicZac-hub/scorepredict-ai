"""Prospective V13-style selection-only ablation on unchanged V45 score grids."""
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
from double_score_selection import select_diversified, select_balanced
from professional_double_optimizer import optimal_five
from v42_research_trial import _implementation, _metric, _mean_interval, _references
from v44_early_history import _once, digest
from v45_lineups import _atomic_status
from v10_prospective import utc
from source_capture_clock import capture_clock

VERSION = "v45-v13-selection-ablation-v2"
TRIAL = "v45_v13_selection_trial_v2"
METHODS = ("v45_control", "v13_style_diversified", "v13_style_balanced")
MIN_REVIEW_PAIRS = 100
PROTOCOL = {"version":VERSION,"methods":list(METHODS),"same_daily_pair":True,
            "evidence_cutoff":"original_v45_decision",
            "comparison":"selection_only_identical_frozen_v45_grids_not_full_v13_model",
            "candidate_scores_per_leg":10,"balanced_diversity_weight":0.18,
            "missing_evidence":"record_abstention_no_substitution",
            "primary_cohort":"all_three_issued_and_verified",
            "secondary_cohort":"each_challenger_and_control_both_issued_and_verified",
            "minimum_lead_minutes":15,"minimum_review_pairs":MIN_REVIEW_PAIRS,
            "automatic_promotion":False}


def protocol(folder, now, register=False):
    path = Path(folder)/"protocol.json"
    here = Path(__file__).resolve().parent
    names = ("v45_v13_selection_trial.py", "double_score_selection.py",
             "v43_prediction.py", "v45_daily_selection.py",
             "professional_double_optimizer.py", "v45_sportmonks_evidence.py",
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
        raise ValueError("v13_selection_protocol_mismatch")
    return row


def _options(grid):
    arr=np.asarray(grid,dtype=float)
    if (arr.ndim!=2 or min(arr.shape)<1 or max(arr.shape)>256
            or not np.isfinite(arr).all() or np.any(arr<0)
            or abs(float(arr.sum())-1)>1e-6):
        raise ValueError("normalized_full_grid_required")
    ids=np.argsort(-arr.ravel(),kind="stable")[:10]
    return [(f"{int(i//arr.shape[1])}-{int(i%arr.shape[1])}",float(arr.ravel()[i]))
            for i in ids if arr.ravel()[i]>0]


def arms(models, bundles, parent, root, cutoff):
    """Change only the score selection policy; never change the pair or grid."""
    control=parent["forecast"]
    computed=integrated.combine_grids([m["score_matrix"] for m in models],bundles)
    if not _same_arm(computed,control) or control["status"]!="issued":
        raise ValueError("parent_control_changed")
    grids=control["full_score_grids"]
    options=[{"score1":s1,"score2":s2,"first_probability":p,
              "second_probability":q,"joint_probability":p*q}
             for s1,p in _options(grids[0]) for s2,q in _options(grids[1])]
    optimum=math.fsum(t["joint_probability"] for t in optimal_five(*grids))
    if len(options)<5 or not math.isclose(control["estimated_coverage"],optimum,
                                          abs_tol=1e-12,rel_tol=0):
        raise ValueError("invalid_parent_optimal_coverage")
    fields={"score1":"score1","score2":"score2","probability":"joint_probability"}
    output={"v45_control":control}
    for name,choices in (
        ("v13_style_diversified",select_diversified(options,5,**fields)),
        ("v13_style_balanced",select_balanced(options,5,diversity_weight=.18,**fields))):
        if len(choices)!=5 or len({(t["score1"],t["score2"]) for t in choices})!=5:
            raise ValueError("five_distinct_scores_required")
        coverage=math.fsum(t["joint_probability"] for t in choices)
        if coverage>optimum+1e-12:
            raise ValueError("selection_exceeds_probability_optimum")
        output[name]={"status":"issued","full_score_grids":grids,
                      "five_doubles":choices,"estimated_coverage":coverage,
                      "model_mass_cost":max(0.,optimum-coverage),
                      "distinct_leg_scores":[len({t[k] for t in choices})
                                             for k in ("score1","score2")]}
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
            "all_three_matched":complete,"paired_against_v45":paired,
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
                          for k in ("score_log_loss","outcome_brier","estimated_coverage","set_brier_descriptive")}}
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
                    for k in ("hit","estimated_coverage","set_brier_descriptive")}}
    return {"matched_verified_pairs":n,"metrics":metrics,"comparisons":comparisons}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze",action="store_true")
    args=parser.parse_args()
    report=run(freeze=args.freeze)
    if report["invalid_records"]:
        raise SystemExit("V13 selection trial integrity failure")
    _atomic_status(Path("data")/TRIAL/"status.json",report)
    print(json.dumps(report,indent=2,allow_nan=False))
