"""V52.2 research runner. Read-only to all pre-existing prediction data.
No provider calls, no secret access, no production promotion.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path

import numpy as np
import v47_pro_five as V
import v51_full_evidence as F
import v52_live as Live
import v52_2_model as C
import v52_2_replay as R

REGISTERED = "2026-12-14"
HOLDOUT_START = "2027-01-15"
HOLDOUT_END = "2027-07-15"   # exclusive, sealed until the last day has settled
MIN_TRAIN=200
MIN_PAIRED_DAYS=150
METHODS=("v51","v52","exact_safe","conditional","posterior","early_eligible")
ENDPOINTS={"history":"history","venue":"venue","h2h":"head_to_head","injuries":"injuries",
           "lineups":"lineups","players":"players","formations":"formations","xg":"xg_provider",
           "common":"common_opponents","similar":"similar_opponents","prediction":"api_football_prediction",
           "referee":"referee","venue_context":"venue_context","match_statistics":"match_statistics"}


def folder(root):
    return Path(root)/V.OUT_NAME/"v52_2_research"


def safe_grid(value):
    try:
        return C.grid(value)
    except (ValueError,TypeError):
        return None


def normalized_evidence(rec):
    """V51/V52 every-game snapshots store compact summaries, not full dossiers.
    Map only fields that actually exist, never infer missing statistics."""
    ev=dict(rec.get("evidence") or {})
    aliases={"history":"history_expected_goals","venue":"venue_expected_goals",
             "head_to_head":"head_to_head_meetings","injuries":"injuries_missing",
             "lineups":"lineups_confirmed"}
    for name,key in aliases.items():
        if name not in ev and key in ev:
            ev[name]=ev[key]
    sources=rec.get("data_sources") or {}
    for name,key in (("history","team_history"),("head_to_head","head_to_head"),
                     ("injuries","injuries"),("players","players"),("lineups","lineups"),
                     ("api_football_prediction","outside_prediction"),("xg_provider","provider_xg")):
        if key in sources:
            if sources[key] is not None:
                ev[name]={"provider":sources[key],"observed":True}
            elif name not in ev or ev[name] is None:
                ev[name]={"found":False}
    return ev


def dataset(root, now):
    """Intact frozen every-game records, not reconstructed historical odds.
    V51-only games never impersonate V52 games. A genuine V52 record carries
    all three grids and replaces a same-fixture V51 record for paired research.
    """
    finals=V._results(root)
    indexed={}
    for mod in (F,Live.E):
        for item in mod.grade_games(root,now,finals,from_day="0000"):
            rec=item["record"]
            if rec.get("sydney_date","")>=HOLDOUT_START:
                continue  # never expose confirmatory outcomes to the fitting or diagnostic dataset
            if item["final"] in (None,"void"):
                continue
            try:
                leg=rec["fixture"]
                fid=str(leg["fixture_id"])
                ko=V.utc(leg["kickoff_utc"])
                issued=V.utc(rec["predicted_at_utc"])
                cutoff=V.utc(rec["cutoff_utc"])
                verified=V.utc(finals[("API-Football",fid)]["verified_at_utc"])
                if not cutoff<=issued<ko<verified<=now:
                    continue
                if rec["sydney_date"]!=V.sydney_day(ko):
                    continue
                ev=normalized_evidence(rec)
                indexed[fid]={"fid":fid,"day":rec["sydney_date"],"issued":issued,"cutoff":cutoff,
                              "verified":verified,"actual":C.parse(item["final"]),
                              "v52":safe_grid(rec.get("v52_grid")),
                              "v51":safe_grid(rec.get("v51_grid")),
                              "market":safe_grid(rec.get("market_grid")),
                              "core":bool(ev.get("core_evidence")),
                              "league":str(leg.get("league_id") or "unknown"),
                              "teams":[str(leg.get("home_team_id")),str(leg.get("away_team_id"))],
                              "evidence":ev,"big":bool(leg.get("big")),
                              "weights_sha256":(rec.get("weights") or {}).get("file_sha256"),
                              "layer_sha256":(rec.get("v52_layer") or {}).get("file_sha256")}
            except (ValueError,TypeError,KeyError,OSError):
                continue
    return list(indexed.values()),finals


def training(rows, at):
    holdout_cutoff=F.day_window(HOLDOUT_START,R.MINUTES)[0]
    at=min(at,holdout_cutoff)
    return [r for r in rows if r["day"]<HOLDOUT_START and r["verified"]<at and r["issued"]<at]


def count_source(rows, source):
    return sum(r[source] is not None for r in rows)


def calibration_summary(entries):
    if not entries:
        return {"games":0}
    losses=[]; hits=[]; draw_expected=0.; draws=0; zero=0.; zero_observed=0
    for r,q in entries:
        actual=C.cell(r["actual"])
        losses.append(-math.log(max(float(q[actual]),1e-12)))
        top=np.unravel_index(np.argmax(np.where(C.TAIL,-1,q)),q.shape)
        hits.append(tuple(top)==r["actual"])
        draw_expected+=float(np.trace(q)-q[-1,-1])
        draws+=r["actual"][0]==r["actual"][1]
        zero+=float(q[0,0]);zero_observed+=r["actual"]==(0,0)
    return {"games":len(entries),"log_loss_folded_category":float(np.mean(losses)),
            "exact_top1_hits":int(sum(hits)),"draw_expected_excluding_ambiguous_tail":draw_expected,
            "draw_observed":int(draws),"zero_zero_expected":zero,"zero_zero_observed":int(zero_observed)}


def calibration(rows):
    """Fixed candidates on the same paired V52 cohort, chronological receipt split.
    No final holdout data used or opened here. Earlier V51 and market fits are
    explicitly transfer experiments, not V52 training samples.
    """
    scored=defaultdict(list)
    gain=defaultdict(list)
    day_rows=[r for r in rows if r["v52"] is not None and r["v51"] is not None
              and r["market"] is not None and r["day"]<HOLDOUT_START]
    for day in sorted({r["day"] for r in day_rows}):
        test=[r for r in day_rows if r["day"]==day]
        at=min(r["cutoff"] for r in test)
        train=training(rows,at)
        if count_source(train,"v52")<MIN_TRAIN:
            continue
        # Same feature definition at fit and application. Temperature-only
        # is a prespecified control; conditional corrections are exploratory.
        fits={"temperature":C.fit(train,"v52",active=(0,)),
              "conditional":C.fit(train,"v52"),
              "market_transfer":C.fit(train,"market"),
              "v51_transfer":C.fit(train,"v51")}
        daily=defaultdict(list)
        for r in test:
            base=r["v52"]
            scored["v52"].append((r,base))
            target=C.cell(r["actual"])
            for name,w in fits.items():
                q=C.apply(base,r["core"],w)
                scored[name].append((r,q))
                daily[name].append(math.log(max(float(q[target]),1e-12))-
                                   math.log(max(float(base[target]),1e-12)))
        for name,vals in daily.items():
            gain[name].append(float(np.mean(vals)))
    return {"scope":"development only; same V52 fixtures, folded-category loss",
            "metrics":{n:calibration_summary(v) for n,v in scored.items()},
            "day_block_gain":{n:{"days":len(v),"mean":float(np.mean(v)),
                                  "ci95":C.block_interval(v)} for n,v in gain.items()},
            "note":"No test days means insufficient frozen V52 history; no claim of improvement."}


def evidence_audit(rows):
    """Coverage by league/team/season. Missing, explicitly unavailable and
    observed are separate. Frozen snapshots alone cannot prove provider outage."""
    groups=defaultdict(Counter)
    for r in rows:
        season=str(int(r["day"][:4])-(int(r["day"][5:7])<7))
        keys=["all","league:"+r["league"],"season_start:"+season]+["team:"+t for t in r["teams"]]
        for group in keys:
            tally=groups[group];tally["games"]+=1
            for name,field in ENDPOINTS.items():
                value=r["evidence"].get(field)
                status=("not_recorded" if field not in r["evidence"] or value is None else
                        "explicitly_unavailable" if value is False or isinstance(value,dict) and value.get("found") is False
                        else "observed" if value else "empty_or_unknown")
                tally[name+":"+status]+=1
    return {k:dict(v) for k,v in sorted(groups.items())}


def evidence_queue(coverage):
    """Advisory queue only, never consumes the finals/near-lock budget.
    Prioritize missing core observations, then historically under-covered
    league endpoints. Provider restriction/availability needs separate proof.
    """
    priority=("history","venue","lineups","injuries","players","match_statistics",
              "xg","formations","referee","venue_context","h2h","common","similar","prediction")
    tasks=[]
    for group,counts in coverage.items():
        if not group.startswith("league:"):
            continue
        for order,endpoint in enumerate(priority):
            missing=sum(counts.get(endpoint+":"+s,0) for s in
                        ("not_recorded","explicitly_unavailable","empty_or_unknown"))
            if missing:
                tasks.append({"league":group.split(":",1)[1],"endpoint":endpoint,
                              "missing":missing,"priority":order,
                              "status":"advisory_only"})
    tasks.sort(key=lambda x:(x["priority"],-x["missing"],x["league"]))
    return tasks[:100]


def prior_audit(root):
    root=Path(root)
    report=R.read(root/"diagnostics"/"v52_1_providers.json")
    # Only status classifications, not credentials, model payloads or secrets.
    ai={k:{"state":v.get("state"),"list_models":v.get("list_models"),
           "last_live_call_error":(v.get("last_live_call_error") or {}).get("reason")}
        for k,v in (report.get("ai_providers") or {}).items()}
    prior_dir=root.parent/"research"/"v52"
    archive=R.read(prior_dir/"historical_audit.json")
    try:
        versions=json.loads((prior_dir/"version_registry.json").read_text())
        registry=[{"version":v.get("version"),"status":v.get("status"),
                   "evidence_class":v.get("evidence_class"),
                   "original":v.get("original_prospective_five_doubles")} for v in versions]
    except (OSError,ValueError,TypeError,AttributeError):
        registry=[]
    return {"checked_at":report.get("checked_at_utc"),"ai":ai,
            "version_inventory":registry,"archived_series":archive.get("series",[]),
            "historical_counts_are_not_production_replay":True,
            "status":"existing diagnostic; not a new API test",
            "prior_version_registry":"research/v52/version_registry.json",
            "prior_historical_audit":"research/v52/historical_audit.json"}


def failures(root, now, finals):
    """Audits immutable V51/V52 daily selections. Actual ranks are computed
    from stored grids only; missing challenger grids remain unknown."""
    out=[]
    for series in ("v51","v52"):
        for path in sorted((Path(root)/V.OUT_NAME/(series+"_sets")).glob("*.json")):
            if path.stem>=HOLDOUT_START: # final cohort kept sealed
                continue
            obs=R.observed(root,path.stem,series,now,finals)
            g=obs.get("grade") or {}
            if g.get("status")!="verified" or g.get("hit"):
                continue
            rec=R.read(path)
            actual=g["actual"]; lines=obs["five"]
            covered=[actual[i] in {l[i] for l in lines} for i in (0,1)]
            legs=[]
            for leg,score in zip(rec["fixtures"],actual):
                s=C.parse(score)
                ranks={}
                for name in ("v51","v52"):
                    q=safe_grid(leg.get(name+"_grid"))
                    if q is None or max(s)>=C.G-1:
                        ranks[name]=None
                    else:
                        cells=sorted(((float(q[h,a]),h,a) for h in range(C.G-1) for a in range(C.G-1)),
                                     key=lambda x:(-x[0],x[1],x[2]))
                        ranks[name]=next(i+1 for i,(_,h,a) in enumerate(cells) if (h,a)==s)
                legs.append({"fixture_id":leg["fixture_id"],"actual":score,"exact_rank":ranks,
                             "v52_1_rank":None,"v52_2_rank":None,
                             "evidence_quality":(leg.get("v51_evidence") or {}).get("evidence_quality")})
            out.append({"day":path.stem,"series":series,"legs":legs,
                        "classification":"combination_selection_miss" if all(covered) else "one_or_both_scores_not_covered",
                        "individual_leg_coverage":covered,
                        "cause_not_proven":"Ordinary statistical uncertainty remains possible; not proof of a model bug."})
    return out


def summarize_replay(days):
    methods={}
    for m in METHODS:
        entries=[d["ideal_clock"][m] for d in days]
        issued=[x for x in entries if x.get("status")=="ideal_clock_choice"]
        done=[x for x in issued if x["grade"]["status"]=="verified"]
        scored=[x["grade"]["event_scores"] for x in done if x["grade"]["event_scores"] is not None]
        hits=sum(x["grade"]["hit"] for x in done)
        bins=[]
        for lo,hi in ((0,.05),(.05,.07),(.07,.09),(.09,1.000001)):
            cohort=[x["grade"] for x in done if lo<=x["grade"]["coverage"]<hi and not x["grade"]["folded_tail_in_lines"]]
            bins.append({"range":[lo,hi],"days":len(cohort),
                         "expected":sum(x["coverage"] for x in cohort),"hits":sum(x["hit"] for x in cohort)})
        methods[m]={"days":len(days),"ideal_issued":len(issued),"settled":len(done),"hits":hits,
                    "hit_rate":hits/len(done) if done else None,
                    "issuance_rate":len(issued)/len(days) if days else None,
                    "statuses":dict(Counter(x.get("status") for x in entries)),
                    "joint_event_brier":float(np.mean([s["brier"] for s in scored])) if scored else None,
                    "joint_event_log_loss":float(np.mean([s["log_loss"] for s in scored])) if scored else None,
                    "reliability":bins,
                    "small_large_slates":{label:{"issued":sum(test(x["eligible_pairs"]) for x in issued),
                                                 "settled":sum(test(x["eligible_pairs"]) for x in done),
                                                 "hits":sum(x["grade"]["hit"] for x in done if test(x["eligible_pairs"]))}
                                          for label,test in (("small_lt10",lambda n:n<10),("large_ge10",lambda n:n>=10))}}
        common=[]
        for day in days:
            a=day["ideal_clock"][m];b=day["ideal_clock"]["v52"]
            if (a.get("grade") or {}).get("status")== (b.get("grade") or {}).get("status")=="verified":
                common.append(int(a["grade"]["hit"])-int(b["grade"]["hit"]))
        methods[m]["paired_daily_hit_gain"]={"days":len(common),"mean":float(np.mean(common)) if common else None,
                                               "ci95":C.block_interval(common)}
    return methods


def _write_shadow(root, day, pick, issued):
    base=folder(root)/"shadow"
    path=base/(day+".json")
    rec={"protocol":C.PROTOCOL,"day":day,"published_at_utc":issued.isoformat(),**pick,
         "production":False,"cohort":"confirmatory" if day>=HOLDOUT_START else "development"}
    rec=json.loads(json.dumps(rec,allow_nan=False))
    rec["record_sha256"]=V.digest(rec)
    base.mkdir(parents=True,exist_ok=True)
    V._once(path,rec)
    return {"status":rec["status"],"day":day}


def shadow(root, now):
    """Independently freeze one conditional research pair per Sydney day.
    No prior-day forecast is issued after the deadline. The fitted daily plan
    must exist before its decision cutoff; a late training run is not hidden.
    """
    day=V.sydney_day(now+timedelta(minutes=R.MINUTES))
    previous=(datetime.fromisoformat(day)-timedelta(days=1)).date().isoformat()
    if REGISTERED<=previous<HOLDOUT_END and not (folder(root)/"shadow"/(previous+".json")).exists():
        _write_shadow(root,previous,{"status":"closed_without_record",
                      "reason":"No archived shadow issuance; scheduler/eligibility not independently distinguished."},now)
    if not REGISTERED<=day<HOLDOUT_END:
        return {"status":"outside_registration"}
    if (folder(root)/"shadow"/(day+".json")).exists():
        return {"status":"already_recorded"}
    first,last=F.day_window(day,R.MINUTES)
    if now<first:
        return {"status":"waiting"}
    plans=folder(root)/"plans"
    plan_path=plans/(day+".json")
    plan=R.read(plan_path)
    if not plan:
        rows,_=dataset(root,now)
        train=training(rows,first)
        count=count_source(train,"v52")
        params=C.fit(train,"v52") if count>=MIN_TRAIN else None
        plan={"protocol":C.PROTOCOL,"day":day,"training_rows":count,"params":params,
              "fitted_at_utc":datetime.now(timezone.utc).isoformat()}
        plan["record_sha256"]=V.digest(plan)
        plans.mkdir(parents=True,exist_ok=True)
        V._once(plan_path,plan)
        plan=R.read(plan_path)
    if not R.intact(plan) or plan.get("protocol")!=C.PROTOCOL:
        return {"status":"invalid_plan"}
    params=plan["params"]
    if params is None:
        return _write_shadow(root,day,{"status":"insufficient_training",
                            "training_rows":plan["training_rows"]},datetime.now(timezone.utc))
    pick=R.replay_day(root,day,now,{},method="conditional",params=params,live=True)
    if pick["status"]=="waiting":
        return pick
    issued=datetime.now(timezone.utc)
    if pick["status"]=="ideal_clock_choice":
        at=V.utc(pick["cutoff"])
        if (V.utc(plan["fitted_at_utc"])>at or issued>at+R.GRACE
                or any(V.utc(l["kickoff_utc"])-issued<=V.MIN_LEAD for l in pick["fixtures"])):
            pick={"status":"missed_lock","cutoff":at.isoformat(),
                  "reason":"Training or publication was after its allowed cutoff."}
        else:
            pick={k:v for k,v in pick.items() if k!="grade"}
            pick.update(status="frozen_shadow",operational_issuance_proven=False,
                        local_freeze_proven=True,remote_publication_receipt_verified=False,
                        fit_params=params,training_rows=plan["training_rows"],plan_sha256=plan["record_sha256"])
    return _write_shadow(root,day,pick,issued)


def prospective(root, now, finals):
    # The holdout is not graded before the predetermined end plus a settlement buffer.
    sealed=now<V.utc(HOLDOUT_END+"T00:00:00+00:00")+timedelta(days=2)
    records=defaultdict(list)
    for path in sorted((folder(root)/"shadow").glob("*.json")):
        r=R.read(path)
        if R.intact(r) and r.get("protocol")==C.PROTOCOL:
            records[r.get("cohort","unknown")].append(r)
    report={}
    for cohort,rows in records.items():
        tally={"records":len(rows),"statuses":dict(Counter(r["status"] for r in rows))}
        if cohort=="confirmatory" and sealed:
            report[cohort]={**tally,"sealed":True}
            continue
        matched=[]
        failures=[]
        for r in rows:
            if r["status"]!="frozen_shadow":
                continue
            g=R.grade(root,r["fixtures"],r["five"],V.utc(r["published_at_utc"]),now,finals)
            if g["status"]=="verified" and not g["hit"]:
                ranks=[]
                for score,q in zip(g["actual"],r.get("selected_grids") or []):
                    s=C.parse(score);q=C.grid(q)
                    order=sorted(((float(q[h,a]),h,a) for h in range(C.G-1) for a in range(C.G-1)),key=lambda x:(-x[0],x[1],x[2]))
                    ranks.append(next((i+1 for i,(_,h,a) in enumerate(order) if (h,a)==s),None))
                covered=[g["actual"][i] in {line[i] for line in r["five"]} for i in (0,1)]
                failures.append({"day":r["day"],"actual":g["actual"],"ranks":ranks,
                                 "classification":"combination_selection_miss" if all(covered) else "score_not_covered"})
            baseline=R.observed(root,r["day"],"v52",now,finals).get("grade") or {}
            if g["status"]==baseline.get("status")=="verified":
                matched.append(int(g["hit"])-int(baseline["hit"]))
        tally.update(paired_days=len(matched),hit_gain=float(np.mean(matched)) if matched else None,
                     ci95=C.block_interval(matched),sealed=False,failures=failures)
        report[cohort]=tally
    return {"cohorts":report,"promotion_approved":False,
            "minimum_paired_days":MIN_PAIRED_DAYS,
            "reason":"No automated promotion; independent holdout, adequate power, remote publication receipts and explicit owner approval required."}


def run(root=V.ROOT, now=None, days=(), *, write=True, layer_max_cutoffs=8):
    now=V.utc(now or datetime.now(timezone.utc))
    rows,finals=dataset(root,now)
    history=[]
    for day in days:
        if day>=HOLDOUT_START:
            continue
        first,last=F.day_window(day,R.MINUTES)
        if last>now:
            continue
        train=training(rows,first)
        params=C.fit(train,"v52") if count_source(train,"v52")>=MIN_TRAIN else None
        draws=C.bootstrap_params([r for r in train if r["v52"] is not None],samples=8)
        history.append(R.compare_day(root,day,now,finals,params,draws))
    coverage=evidence_audit(rows)
    import v52_2_layer as layer
    strict, parity=layer.reconstruct(root,rows,max_cutoffs=layer_max_cutoffs)
    layer_report={"input_parity":parity,"comparison":layer.compare(strict)}
    report={"protocol":C.PROTOCOL,"generated_at_utc":now.isoformat(),
            "production_unchanged":True,"registry":C.REGISTRY,
            "training_inventory":{"v51":count_source(rows,"v51"),"v52":count_source(rows,"v52"),
                                  "market":count_source(rows,"market")},
            "calibration":calibration(rows),"original_layer_research":layer_report,"replay_days":history,
            "one_pair_per_day":summarize_replay(history),"evidence_coverage":coverage,
            "advisory_evidence_queue":evidence_queue(coverage),"providers":prior_audit(root),
            "failure_investigation":failures(root,now,finals),"prospective":prospective(root,now,finals),
            "prior_all_pair_research":"data/v47_pro_five/v52/REPORT.md and v52_1/REPORT.md; not pooled with daily picks",
            "remote_publication_receipt_verified":False,
            "power_note":"For a paired binary gain d, approximate n = (1.96+0.84)^2 * discordance / d^2; e.g. d=.04 and discordance=.15 requires about 735 paired days. Actual paired interval and issuance matter.",
            "blocked":["historical run receipts for unissued days", "unarchived historical versions",
                       "new evidence acquisition and authenticated long-term odds not present",
                       "referee/player/goalkeeper incremental validation", "league holdout and multiple-test confirmatory gate",
                       "V52.1 per-leg challenger grids absent in old records"]}
    if write:
        base=folder(root);base.mkdir(parents=True,exist_ok=True)
        text=json.dumps(report,indent=1,sort_keys=True,allow_nan=False)+"\n"
        stamp=now.strftime("%Y%m%dT%H%M%S%fZ")
        (base/"reports").mkdir(exist_ok=True)
        with (base/"reports"/(stamp+".json")).open("x") as f:f.write(text)
        (base/"latest.json").write_text(text)
    return report


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--day",action="append",default=[])
    mode=ap.add_mutually_exclusive_group()
    mode.add_argument("--shadow",action="store_true")
    mode.add_argument("--output",type=Path,help="Write only the report to this path")
    ap.add_argument("--layer-max-cutoffs",type=int,default=8)
    args=ap.parse_args(argv)
    now=datetime.now(timezone.utc)
    if args.shadow:
        result=shadow(V.ROOT,now)
    else:
        # One bounded historical day per scheduled run; explicit dates for larger audits.
        days=args.day or [V.sydney_day(now-timedelta(days=1))]
        report=run(now=now,days=days,write=args.output is None,
                   layer_max_cutoffs=max(0,args.layer_max_cutoffs))
        if args.output is not None:
            args.output.parent.mkdir(parents=True,exist_ok=True)
            args.output.write_text(json.dumps(report,indent=1,sort_keys=True,allow_nan=False)+"\n",
                                   encoding="utf-8")
        result={k:report[k] for k in ("training_inventory","one_pair_per_day","prospective")}
    print(json.dumps(result,allow_nan=False))


if __name__=="__main__":
    main()
