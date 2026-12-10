"""Prospective same-pair V45 ticket diversity test; never production."""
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
from v42_research_trial import _implementation, _metric, _mean_interval, _references
from professional_double_optimizer import optimal_five
from v44_early_history import _once, digest
from v45_lineups import _atomic_status
from v10_prospective import utc
from source_capture_clock import capture_clock

VERSION = "v45-diversified-five-v1"
TRIAL = "v45_diversified_trial"
METHODS = ("paired_control", "diversified")
MIN_REVIEW_PAIRS = 100
PROTOCOL = {"version": VERSION, "same_daily_pair": True,
            "evidence_cutoff": "original_v45_decision",
            "single_leg_transform": "unchanged_grids_max_two_repetitions_per_leg",
            "minimum_lead_minutes": 15, "minimum_review_pairs": MIN_REVIEW_PAIRS,
            "comparison_subgroup": "different_ticket_sets_before_outcome",
            "automatic_promotion": False}


def protocol(folder, now, register=False):
    path = Path(folder)/"protocol.json"
    here = Path(__file__).resolve().parent
    names = ("v45_diversified_trial.py", "v43_prediction.py", "v45_daily_selection.py",
             "v45_data_intelligence.py", "v45_sportmonks_evidence.py",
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
        raise ValueError("diversified_protocol_mismatch")
    return row


def diversified_five(first, second):
    """Exact maximum mass with at most two occurrences of each leg score.

    Restrict to each leg's five highest positive cells: any solution using
    a lower cell can replace it with an unused leading cell without reducing
    mass or violating the cap. At most 25 choose 5 combinations.
    """
    from itertools import combinations
    def leading(raw):
        g=np.asarray(raw,dtype=float)
        if (g.ndim!=2 or not np.isfinite(g).all() or np.any(g<0)
                or not np.isclose(g.sum(),1,rtol=0,atol=1e-12)):
            raise ValueError("normalized_full_grid_required")
        return sorted(((float(p),h,a) for (h,a),p in np.ndenumerate(g) if p>0),
                      key=lambda x:(-x[0],x[1],x[2]))[:5]
    left,right=leading(first),leading(second)
    cells=sorted([{"score1":f"{h}-{a}","score2":f"{j}-{k}",
                   "first_probability":p,"second_probability":q,
                   "joint_probability":p*q}
                  for p,h,a in left for q,j,k in right],
                 key=lambda r:(-r["joint_probability"],r["score1"],r["score2"]))
    best=None
    mass=-1.
    for combo in combinations(cells,5):
        if any(max(Counter(t[k] for t in combo).values())>2 for k in ("score1","score2")):
            continue
        total=math.fsum(t["joint_probability"] for t in combo)
        if total>mass:
            best,mass=combo,total
    return list(best) if best is not None else None


def arms(grids,bundles,*,frozen_control=None):
    if len(grids)!=2 or len(bundles)!=2:
        raise ValueError("exactly_two_legs_required")
    control=integrated.combine_grids(grids,bundles)
    if control["status"]!="issued":
        raise ValueError("component_calculation_abstained")
    if frozen_control is not None:
        if digest(control)!=digest(frozen_control) and not daily._bounded_grid_replay(control,frozen_control):
            raise ValueError("parent_control_changed")
        control=frozen_control
    matrices=control["full_score_grids"]
    tickets=diversified_five(*matrices)
    feasible=tickets is not None
    if not feasible:
        tickets=control["five_doubles"]
    def keys(rows):
        return {(t["score1"],t["score2"]) for t in rows}
    changed=keys(tickets)!=keys(control["five_doubles"])
    if not changed:
        tickets=control["five_doubles"]
    coverage=math.fsum(t["joint_probability"] for t in tickets)
    if coverage>control["estimated_coverage"]+1e-12:
        raise ValueError("constrained_mass_exceeds_unconstrained")
    challenger={"full_score_grids":matrices,"five_doubles":tickets,
                "estimated_coverage":coverage,"constraint_feasible":feasible,
                "different_treatment_by_leg":[changed,changed],
                "coverage_cost":max(0.,control["estimated_coverage"]-coverage)}
    return {"paired_control":control,"diversified":challenger}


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
    computed=arms([m["score_matrix"] for m in models],bundles,frozen_control=parent["forecast"])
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
    scored=[]; pending=0; invalid=0; seen=set(); treatments=Counter()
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
            if seen&identities:
                raise ValueError("repeated_fixture")
            seen.update(identities)
            changed=row["arms"]["diversified"]["different_treatment_by_leg"]
            informative=any(changed)
            treatment="different_ticket_treatment" if informative else "identical_ticket_treatment"
            treatments[treatment]+=1
            actual=[daily._final(m,finals.get(daily._identity(m)),now) for m in models]
            if any(s is None for s in actual):
                pending+=1
                continue
            scored.append({"day":path.stem,"informative_comparison":informative,
                           "different_treatment_by_leg":changed,
                           "actual_scores":[f"{h}-{a}" for h,a in actual],
                           "metrics":{k:_metric(row["arms"][k],actual) for k in METHODS}})
        except daily.BAD:
            invalid+=1
    all_matched=summarize(scored)
    return {"version":VERSION,"registered_at_utc":p["registered_at_utc"],
            "as_of_utc":now.isoformat(),"freeze":dict(counts),"matched_verified_pairs":len(scored),
            "pending_pairs":pending,"invalid_records":invalid,"result_conflicts":len(conflicts),
            "metrics":all_matched["metrics"],
            "paired_differences":all_matched["paired_differences"],
            "comparison":{"all_matched_pairs":all_matched,
                          "different_ticket_treatment_only":summarize(
                              [r for r in scored if r["informative_comparison"]]),
                          "authenticated_treatment_counts":dict(treatments),
                          "current_label":"Current V45 (original frozen control)",
                          "challenger_label":"Diversified challenger",
                          "comparison_scope":"same prospective pairs and grids; constrained versus unconstrained tickets"},
            "rows":scored,"minimum_review_pairs":MIN_REVIEW_PAIRS,
            "review_sample_met":len(scored)>=MIN_REVIEW_PAIRS,
            "automatic_promotion":False,"external_requests":0}


def summarize(scored):
    """Common-pair metrics; distinguish equal outcomes from actual model wins."""
    metrics={}
    for name in METHODS:
        rows=[r["metrics"][name] for r in scored]
        n=len(rows); hits=sum(r["hit"] for r in rows)
        metrics[name]={"verified_pairs":n,"hits":hits,"hit_rate":hits/n if n else None,
                       "wilson_95":daily.wilson(hits,n),
                       **{k:math.fsum(r[k] for r in rows)/n if n else None
                          for k in ("score_log_loss","outcome_brier","set_brier_descriptive","estimated_coverage")}}
    delta={k:_mean_interval([float(r["metrics"]["diversified"][k])-float(r["metrics"]["paired_control"][k])
                             for r in scored])
           for k in ("hit","score_log_loss","outcome_brier","set_brier_descriptive")}
    outcomes=Counter()
    for row in scored:
        a,b=(row["metrics"][k]["hit"] for k in METHODS)
        outcomes["both_hit" if a and b else "current_only" if a else
                 "challenger_only" if b else "both_miss"]+=1
    return {"matched_verified_pairs":len(scored),"metrics":metrics,"paired_differences":delta,
            "head_to_head":{k:outcomes[k] for k in ("both_hit","current_only","challenger_only","both_miss")}}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze",action="store_true")
    args=parser.parse_args()
    report=run(freeze=args.freeze)
    if report["invalid_records"]:
        raise SystemExit("Diversified trial integrity failure")
    _atomic_status(Path("data")/TRIAL/"status.json",report)
    print(json.dumps(report,indent=2,allow_nan=False))
