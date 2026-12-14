"""Strict as-of production replay, with separate operational and ideal-clock results.

V52's own candidate builder, evidence timestamps, weight history, eligibility,
ranker and Sydney lock walker are reused. Historical dates before registration
are counterfactual, never production records. Missing scheduler receipts are
not inferred from match results. No write occurs outside the V52.2 report.
"""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

import numpy as np
import v47_pro_five as V
import v51_full_evidence as F
import v51_settle as S
import v52_live as Live
import v52_2_model as C

MINUTES = 60
GRACE = timedelta(minutes=10)
REGISTERED = "2026-12-14"


def leg(model):
    f = model["row"]["forecast"]
    return {k: f[k] for k in ("fixture_id", "home_team_id", "away_team_id", "kickoff_utc")}


def read(path):
    try:
        rec = json.loads(Path(path).read_text())
        return rec if isinstance(rec, dict) else {}
    except (OSError, ValueError):
        return {}


def intact(rec):
    return bool(rec.get("record_sha256") and V.digest(
        {k:v for k,v in rec.items() if k!="record_sha256"}) == rec["record_sha256"])


def observed(root, day, series, now, finals):
    base = Path(root)/V.OUT_NAME
    rec = read(base/(series+"_sets")/(day+".json"))
    if rec:
        if not intact(rec):
            return {"status":"invalid_record"}
        try:
            at=V.utc(rec["decision_cutoff_utc"])
            published=V.utc(rec["predicted_at_utc"])
            legs=rec["fixtures"]
            lead=timedelta(minutes=int(rec["lock_minutes_before_first_kickoff"]))
            grace=timedelta(minutes=int(rec["grace_minutes"]))
            if (len(legs)!=2 or min(V.utc(l["kickoff_utc"]) for l in legs)-lead!=at
                    or not at<=published<=at+grace
                    or any(V.utc(l["kickoff_utc"])-published<=V.MIN_LEAD for l in legs)):
                return {"status":"invalid_lock"}
            lines=[(x["score1"],x["score2"],x["joint_probability"]) for x in rec["five"]["lines"]]
            if len(lines)!=5 or len({(a,b) for a,b,p in lines})!=5:
                return {"status":"invalid_lines"}
        except (KeyError,TypeError,ValueError):
            return {"status":"unreconstructable_record"}
        return {"status":"issued", "cutoff":at.isoformat(),"published":published.isoformat(),
                "fixture_ids":[str(l["fixture_id"]) for l in legs],
                "five":lines, "grade":grade(root,legs,lines,published,now,finals)}
    outcome=read(base/(series+"_outcomes")/"big"/(day+".json"))
    if outcome and intact(outcome):
        return {"status":outcome.get("status"),"receipt":outcome}
    return {"status":"missing_scheduler_or_record_evidence"}


def grade(root, legs, lines, at, now, finals):
    states=[S.leg_state(root,l,at,finals,now) for l in legs]
    state=S.pair_state(states)
    actual=tuple(s["score"] for s in states)
    hit=actual in {(a,b) for a,b,p in lines} if state=="verified" else None
    # Historical V52 lines may label a folded category as exact. Flag separately,
    # preserve the original outcome and never count a synthetic 10+ hit.
    tail=any(max(C.parse(s))>=C.G-1 for a,b,p in lines for s in (a,b))
    return {"status":state,"actual":list(actual),"hit":hit,
            "folded_tail_in_lines":tail,"coverage":sum(p for a,b,p in lines),
            "event_scores":C.event_scores(sum(p for a,b,p in lines),hit)
            if hit is not None and not tail else None}


class ResearchSlates:
    def __init__(self, source, params=None, *, tail_safe=False):
        self.source=source
        self.params=params
        self.tail_safe=tail_safe
        self.cache={}

    def rows_at(self,at):
        return self.source.rows_at(at)

    def model(self,row,at):
        key=(str(row["forecast"]["fixture_id"]),at)
        if key not in self.cache:
            original=self.source.model(row,at)
            m=dict(original)
            q=C.grid(m["matrix"])
            if self.params is not None:
                q=C.apply(q,m.get("core_evidence"),self.params)
            if self.tail_safe:
                # Preserve unconditional probability mass; only remove invalid
                # exact-line candidates, not the tail mass from the grid.
                m["probs"]={(h,a):float(q[h,a]) for h in range(C.G-1) for a in range(C.G-1)}
            m["matrix"]=q
            self.cache[key]=m
        return self.cache[key]


def replay_day(root, day, now, finals, *, method="v52", params=None, draws=None,
               source=None, instants=None, live=False):
    """One ideal-clock choice per day; publication evidence is separate.

    V52 baseline uses unchanged production code. Research policies share its
    candidate/evidence gates. A scheduler timestamp is required to assert
    actual issuance. No outcomes are passed to any selection routine.
    """
    if method not in ("v51","v52","exact_safe","conditional","posterior","early_eligible"):
        raise ValueError("unknown method")
    if method=="conditional" and params is None:
        return {"status":"insufficient_training"}
    if method=="posterior" and not draws:
        return {"status":"insufficient_training"}
    first,last=F.day_window(day,MINUTES)
    if now<last and not live:
        return {"status":"incomplete_day"}
    until=min(now,last)
    if until<first:
        return {"status":"waiting"}
    engine=F if method=="v51" else Live.E
    if source is None:
        source=F.Slates(root) if method=="v51" else (
            Live.Slates(root,minutes=MINUTES) if day>=REGISTERED else Live.E.Slates(root))
    slates=source
    if method in ("exact_safe","conditional"):
        slates=ResearchSlates(source,params if method=="conditional" else None,tail_safe=True)
    if method in ("v51","v52","exact_safe","conditional"):
        log={}
        walk=engine.walk_day(slates,"big",day,until,MINUTES,log,instants=instants)
        if walk["state"]!="decided":
            return {"status":"waiting" if walk["state"]=="waiting" else "no_pick_insufficient_evidence" if any(
                x["pairs_without_core"] for x in log.get("instants",[])) else "no_eligible_pair",
                "instants_examined":len(log.get("instants",[]))}
        at=walk["at"]
        ranked=walk["result"]["ranked"]
        _,a,b,raw=ranked[0]
        lines=[(x["score1"],x["score2"],x["joint_probability"]) for x in raw[:5]]
        candidate_count=len(ranked)
    else:
        todo=instants if instants is not None else engine.lock_instants(
            slates,"big",day,first-timedelta(microseconds=1),until,MINUTES)
        chosen=None
        for at in sorted(set(todo)):
            if not first<=at<=until:
                continue
            res=engine.evaluate_instant(slates,"big",day,at,MINUTES)
            choices=[]
            for _,a,b,raw in res["ranked"]:
                due=min(V.utc(leg(a)["kickoff_utc"]),V.utc(leg(b)["kickoff_utc"]))-timedelta(minutes=MINUTES)
                if method=="early_eligible" and due!=at:
                    continue
                if method=="posterior":
                    pairs=[(C.apply(a["matrix"],a.get("core_evidence"),w),
                            C.apply(b["matrix"],b.get("core_evidence"),w)) for w in draws]
                    lines=C.top_five(C.posterior_joint(pairs))
                else:
                    lines=C.top_five(C.joint(a["matrix"],b["matrix"]))
                choices.append((sum(x[2] for x in lines),str(leg(a)["fixture_id"]),
                                str(leg(b)["fixture_id"]),due,a,b,lines))
            choices.sort(key=lambda x:(-x[0],x[1],x[2]))
            if choices and choices[0][3]==at:
                _,_,_,_,a,b,lines=choices[0]
                candidate_count=len(res["ranked"])
                chosen=True
                break
        if not chosen:
            return {"status":"waiting" if until<last else "no_eligible_pair"}
    legs=[leg(a),leg(b)]
    if len(lines)!=5 or len({(x,y) for x,y,p in lines})!=5:
        raise RuntimeError("five unique combinations required")
    if any(V.utc(l["kickoff_utc"])-timedelta(minutes=MINUTES)<at for l in legs):
        raise RuntimeError("late decision")
    scores=grade(root,legs,lines,at,now,finals)
    out={"status":"ideal_clock_choice","method":method,"cutoff":at.isoformat(),
         "fixture_ids":[str(l["fixture_id"]) for l in legs],"fixtures":legs,"five":lines,
         "eligible_pairs":candidate_count,"grade":scores,
         "counterfactual_before_registration":day<REGISTERED,
         "operational_issuance_proven":False}
    if hasattr(source,"weights"):
        weights=source.weights(at)
        out["v51_weights_sha256"]=weights.get("file_sha256")
    out["v52_layer_sha256"]=[(m.get("v52_layer") or {}).get("file_sha256") for m in (a,b)]
    out["selected_grids"]=[C.grid(m["matrix"]).tolist() for m in (a,b)]
    if method=="v52" and all(k in a and k in b for k in ("v51_matrix","market")):
        out["canonical_arms"]=C.standardized_arms(a,b)
    if not scores["folded_tail_in_lines"]:
        if method=="posterior":
            j=C.posterior_joint([(C.apply(a["matrix"],a.get("core_evidence"),w),
                                 C.apply(b["matrix"],b.get("core_evidence"),w)) for w in draws])
            marginals=[j.sum(axis=1).reshape(C.G,C.G),j.sum(axis=0).reshape(C.G,C.G)]
            out["selected_grids"]=[q.tolist() for q in marginals]
            out["line_metrics"]=C.line_metrics(lines,*marginals)
        else:
            out["line_metrics"]=C.line_metrics(lines,a["matrix"],b["matrix"])
    return out


def window_audit(day):
    # The live implementation adds 24 hours after converting to UTC, which
    # differs on Sydney DST transition dates. Replay deliberately reproduces
    # the deployed policy rather than silently repairing it in the comparator.
    first,last=F.day_window(day,MINUTES)
    midnight=datetime.fromisoformat(day).replace(tzinfo=V.SYDNEY)
    civil_last=(midnight+timedelta(days=1)).astimezone(timezone.utc)-timedelta(minutes=MINUTES)
    return {"live_first":first.isoformat(),"live_last":last.isoformat(),
            "civil_last":civil_last.isoformat(),"difference_minutes":(last-civil_last).total_seconds()/60}


def compare_day(root, day, now, finals, params=None, draws=None):
    methods=("v51","v52","exact_safe","conditional","posterior","early_eligible")
    # Share expensive as-of computation across V52 variants. The production
    # lock discovery is identical, so compute it once without looking at finals.
    first,last=F.day_window(day,MINUTES)
    source=Live.Slates(root,minutes=MINUTES) if day>=REGISTERED else Live.E.Slates(root)
    instants=Live.E.lock_instants(source,"big",day,first-timedelta(microseconds=1),last,MINUTES)
    outputs={}
    for m in methods:
        outputs[m]=replay_day(root,day,now,finals,method=m,params=params,draws=draws,
                              source=None if m=="v51" else source,
                              instants=None if m=="v51" else instants)
    actual={s:observed(root,day,s,now,finals) for s in ("v51","v52")}
    baseline=outputs["v52"]
    if actual["v52"]["status"]=="issued" and baseline["status"]=="ideal_clock_choice":
        rec=actual["v52"]
        parity={"same_cutoff":rec["cutoff"]==baseline["cutoff"],
                "same_fixtures":rec["fixture_ids"]==baseline["fixture_ids"],
                "same_lines":[x[:2] for x in rec["five"]]==[x[:2] for x in baseline["five"]]}
        frozen=read(Path(root)/V.OUT_NAME/"v52_sets"/(day+".json"))
        if parity["same_fixtures"]:
            try:
                delta=[float(np.max(np.abs(C.grid(l["v52_grid"])-C.grid(q))))
                       for l,q in zip(frozen["fixtures"],baseline["selected_grids"])]
                parity["rounded_grid_max_abs_error"]=delta
                parity["grid_within_rounding_tolerance"]=all(d<=2e-6 for d in delta)
                parity["same_v51_weights_sha256"]=(frozen.get("weights") or {}).get("file_sha256")==baseline.get("v51_weights_sha256")
                parity["same_v52_layer_sha256"]=[(l.get("v52_layer") or {}).get("file_sha256") for l in frozen["fixtures"]]==baseline["v52_layer_sha256"]
            except (ValueError,KeyError,TypeError):
                parity["grid_comparison"]="unavailable"
    else:
        parity={"status":"not_comparable"}
    return {"day":day,"ideal_clock":outputs,"observed":actual,"production_parity":parity,
            "sydney_window_audit":window_audit(day)}
