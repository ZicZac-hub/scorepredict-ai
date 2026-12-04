"""Read-only V45 numerical calibration audit; no ticket issuance or promotion."""
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np
import v45_daily_selection as daily
from v45_market_weight_replay import evaluate as market_weight_replay
from source_capture_clock import capture_clock
from v44_early_history import digest
from v45_lineups import _atomic_status
from v10_prospective import utc
from professional_double_optimizer import optimal_five

VERSION="v45-chronological-calibration-audit-v1"
MIN_TRAIN_DAYS=30
MIN_HOLDOUT_DAYS=20
# Prespecified small, regularized family. No live application.
TEMPERATURES=(.9,1.,1.1)
GOAL_TILTS=(-.05,0.,.05)
PENALTY=.1


def _grid(raw):
    g=np.asarray(raw,dtype=float)
    if (g.ndim!=2 or min(g.shape)<2 or not np.isfinite(g).all()
            or np.any(g<0) or not np.isclose(g.sum(),1.,rtol=0,atol=1e-12)):
        raise ValueError("invalid_frozen_probability_grid")
    return g


def leg_metrics(raw,actual):
    g=_grid(raw)
    h,a=actual
    if type(h) is not int or type(a) is not int or min(h,a)<0:
        raise ValueError("invalid_final_score")
    inside=h<g.shape[0] and a<g.shape[1]
    probability=float(g[h,a]) if inside else 0.
    home,away=np.indices(g.shape)
    high=float(g[home+away>=4].sum())
    draw=float(np.trace(g))
    goalless=float(g[0,0])
    under_2_5=float(g[home+away<=2].sum())
    return {"actual_probability":probability,
            "draw_probability":draw, "draw_observed":h==a,
            "goalless_probability":goalless, "goalless_observed":h==0 and a==0,
            "under_2_5_probability":under_2_5, "under_2_5_observed":h+a<=2,
            "over_3_5_probability":high, "over_3_5_observed":h+a>=4,
            "actual_rank":int(1+np.count_nonzero(g>probability)) if inside and probability>0 else None,
            "outside_or_zero_support":not inside or probability==0.,
            "exact_log_loss":-math.log(max(probability,1e-15)),
            "exact_brier":float(1+np.square(g).sum()-2*probability),
            "over_3_5_brier":(high-int(h+a>=4))**2}


def miss_attribution(choices, actual):
    """Describe the original set, without modifying choices or predicting again."""
    if len(choices)!=5 or len(actual)!=2:
        raise ValueError("invalid_set_shape")
    pairs={(p["score1"],p["score2"]) for p in choices}
    if len(pairs)!=5:
        raise ValueError("duplicate_frozen_choices")
    first=actual[0] in {a for a,b in pairs}
    second=actual[1] in {b for a,b in pairs}
    hit=tuple(actual) in pairs
    if hit:
        reason="hit"
    elif first and second:
        reason="combination_not_covered"
    elif first:
        reason="second_score_not_covered"
    elif second:
        reason="first_score_not_covered"
    else:
        reason="neither_score_covered"
    return {"reason":reason,"first_score_covered":first,
            "second_score_covered":second,"joint_score_covered":hit,
            "distinct_first_scores":len({a for a,b in pairs}),
            "distinct_second_scores":len({b for a,b in pairs})}


def transform(raw,temperature,tilt):
    g=_grid(raw)
    if temperature not in TEMPERATURES or tilt not in GOAL_TILTS:
        raise ValueError("unregistered_calibration_parameter")
    if temperature==1. and tilt==0.:
        return g.copy()
    h,a=np.indices(g.shape)
    weights=np.power(g,1./temperature)*np.exp(tilt*np.minimum(h+a,8))
    return _grid(weights/weights.sum())


def _day_loss(case,temperature,tilt):
    return math.fsum(leg_metrics(transform(g,temperature,tilt),actual)["exact_log_loss"]
                     for g,actual in zip(case["grids"],case["actual"]))/2


def fit(training):
    # Each unique Sydney day gets equal weight, not each candidate pair.
    if len({c["day"] for c in training})!=len(training) or len(training)<MIN_TRAIN_DAYS:
        raise ValueError("insufficient_independent_training_days")
    scores=[]
    for t in TEMPERATURES:
        for b in GOAL_TILTS:
            loss=math.fsum(_day_loss(c,t,b) for c in training)/len(training)
            scores.append((loss+PENALTY*((t-1.)**2+b*b),abs(t-1.)+abs(b),t,b))
    _,_,t,b=min(scores)
    return {"temperature":t,"goal_tilt":b}


def _read_cases(root,report):
    """Use only independently settled records authenticated by daily.evaluate."""
    cases=[]; seen_ids=set(); seen_events=set(); rejected=Counter()
    for row in sorted(report["rows"],key=lambda r:r["day"]):
        if row["status"]!="verified":
            continue
        try:
            path=root/"v45_daily_selection"/"sets"/(row["day"]+".json")
            frozen=json.loads(path.read_text())
            if (frozen["record_sha256"]!=digest({k:v for k,v in frozen.items() if k!="record_sha256"})
                    or frozen["sydney_date"]!=row["day"]
                    or frozen["predicted_at_utc"]!=row["predicted_at_utc"]
                    or frozen["fixtures"]!=row["fixtures"]
                    or frozen["forecast"]["five_doubles"]!=row["five_doubles"]
                    or frozen["forecast"]["estimated_coverage"]!=row["estimated_coverage"]):
                raise ValueError("frozen_record_mismatch")
            ids={(f["provider"],str(f["fixture_id"])) for f in frozen["fixtures"]}
            events={(utc(f["kickoff_utc"])," ".join(f["home_team"].casefold().split()),
                     " ".join(f["away_team"].casefold().split())) for f in frozen["fixtures"]}
            if len(ids)!=2 or len(events)!=2 or ids&seen_ids or events&seen_events:
                raise ValueError("repeat_physical_fixture")
            grids=frozen["forecast"]["full_score_grids"]
            actual=[tuple(map(int,s.split("-"))) for s in row["actual_scores"]]
            if len(grids)!=2 or len(actual)!=2 or type(row["hit"]) is not bool:
                raise ValueError("invalid_settlement_shape")
            legs=[leg_metrics(g,a) for g,a in zip(grids,actual)]
            strings=row["actual_scores"]
            hit=any([t["score1"],t["score2"]]==strings for t in row["five_doubles"])
            if hit!=row["hit"]:
                raise ValueError("settlement_hit_mismatch")
            attribution=miss_attribution(row["five_doubles"],strings)
            seen_ids.update(ids);seen_events.update(events)
            cases.append({"day":row["day"],"predicted_at_utc":row["predicted_at_utc"],
                          "record_sha256":frozen["record_sha256"],"grids":grids,"actual":actual,
                          "hit":hit,"coverage":row["estimated_coverage"],"legs":legs,
                          "miss_attribution":attribution})
        except daily.BAD:
            rejected["invalid_or_repeated_case"]+=1
    return cases,dict(rejected)


def _holdout(cases,root,now):
    # Chronological fixed first training block; no fitting on holdout outcomes.
    # Reauthenticate training as of the first holdout forecast, so a result
    # only verified later cannot leak into the training block.
    result={"status":"insufficient_days","minimum_training_days":MIN_TRAIN_DAYS,
            "minimum_holdout_days":MIN_HOLDOUT_DAYS,"automatic_promotion":False}
    if len(cases)<MIN_TRAIN_DAYS+MIN_HOLDOUT_DAYS:
        return result
    first_holdout=cases[MIN_TRAIN_DAYS]
    cutoff=utc(first_holdout["predicted_at_utc"])
    then,_=_read_cases(root,daily.evaluate(root=root,now=cutoff))
    old={c["record_sha256"] for c in then}
    training=cases[:MIN_TRAIN_DAYS]
    if any(c["record_sha256"] not in old for c in training):
        return {**result,"status":"training_finals_not_verified_before_holdout"}
    params=fit(training)
    holdout=cases[MIN_TRAIN_DAYS:MIN_TRAIN_DAYS+MIN_HOLDOUT_DAYS]
    deltas=[]; base_hits=challenger_hits=0
    for c in holdout:
        grids=[transform(g,params["temperature"],params["goal_tilt"]) for g in c["grids"]]
        choices=optimal_five(*grids)
        actual=["%d-%d"%a for a in c["actual"]]
        challenger_hits+=int(any([p["score1"],p["score2"]]==actual for p in choices))
        base_hits+=int(c["hit"])
        deltas.append(_day_loss(c,params["temperature"],params["goal_tilt"])-_day_loss(c,1.,0.))
    return {**result,"status":"historical_chronological_validation_only",
            "training_days":len(training),"holdout_days":len(holdout),
            "training_cutoff_utc":cutoff.isoformat(),"parameters":params,
            "mean_exact_log_loss_delta":math.fsum(deltas)/len(deltas),
            "original_hits":base_hits,"replay_challenger_hits":challenger_hits,
            "training_days_used":[c["day"] for c in training],
            "holdout_days_used":[c["day"] for c in holdout],
            "not_prospective_predictions":True}


def evaluate(*,root=Path("data"),now=None):
    root=Path(root)
    now,_=capture_clock(now)
    report=daily.evaluate(root=root,now=now)
    cases,rejected=_read_cases(root,report)
    n=len(cases)
    hits=sum(c["hit"] for c in cases)
    summary={"verified_independent_days":n,"hits":hits,
             "observed_hit_rate":hits/n if n else None,
             "mean_estimated_joint_coverage":math.fsum(c["coverage"] for c in cases)/n if n else None,
             "mean_exact_log_loss":math.fsum(math.fsum(l["exact_log_loss"] for l in c["legs"])/2 for c in cases)/n if n else None,
             "mean_set_brier":math.fsum((c["coverage"]-int(c["hit"]))**2 for c in cases)/n if n else None,
             "days_with_outside_or_zero_support":sum(any(l["outside_or_zero_support"] for l in c["legs"]) for c in cases),
             "training_days_needed":max(0,MIN_TRAIN_DAYS-n),
             "training_plus_holdout_days_needed":max(0,MIN_TRAIN_DAYS+MIN_HOLDOUT_DAYS-n)}
    legs=[leg for case in cases for leg in case["legs"]]
    events={}
    for name in ("draw","over_3_5","goalless","under_2_5"):
        probabilities=[leg[f"{name}_probability"] for leg in legs]
        outcomes=[leg[f"{name}_observed"] for leg in legs]
        events[name]={"fixtures":len(legs),
                      "mean_probability":math.fsum(probabilities)/len(legs) if legs else None,
                      "observed_rate":sum(outcomes)/len(legs) if legs else None,
                      "brier":math.fsum((p-y)**2 for p,y in zip(probabilities,outcomes))/len(legs) if legs else None}
    return {"version":VERSION,"as_of_utc":now.isoformat(),"summary":summary,
            "score_shape":events,
            "miss_attribution_counts":dict(Counter(c["miss_attribution"]["reason"] for c in cases
                                                   if "miss_attribution" in c)),
            "archived_market_weight":market_weight_replay(root=root,clock=now),
            "invalid_daily_records":report["invalid_records"],"case_rejections":rejected,
            "rows":[{k:v for k,v in c.items() if k!="grids"} for c in cases],
            "calibration_validation":_holdout(cases,root,now),
            "research_only":True,"automatic_promotion":False,"external_requests":0}


if __name__=="__main__":
    report=evaluate()
    _atomic_status(Path("data/v45_calibration_audit/status.json"),report)
    print(json.dumps(report,indent=2,allow_nan=False))
