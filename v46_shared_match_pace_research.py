"""Research-only shared Gamma match-pace comparison on archived score grids.

A common latent pace induces positive score dependence and overdispersion.
Use a fixed dispersion prior, identical expected goal rates for every arm,
and verified same-event results. This is retrospective, not a new forecast.
"""
from datetime import datetime, timezone
import json
import math
import numpy as np
from v10_prospective import utc
from verified_result_index import index_verified_results
from five_double_accuracy import _final
from v44_bayesian_rate_calibration import means, predictive
from v44_single_calibration import _metrics
from v44_family_pool_research import _grid
import v44_market_ablation as archive
import v42_research_trial as sources

SHAPE = 20.
SUPPORT = 40
ARMS = ("archived_control","independent_poisson","independent_gamma","shared_gamma")


def distributions(home, away):
    if not all(math.isfinite(x) and 0<x<=10 for x in (home,away)):
        raise ValueError("invalid_goal_means")
    h,a=np.indices((SUPPORT,SUPPORT))
    den=SHAPE+home+away
    factorial=np.array([math.lgamma(k+1) for k in range(SUPPORT)])
    gamma=np.array([math.lgamma(SHAPE+k)-math.lgamma(SHAPE)
                    for k in range(2*SUPPORT-1)])
    shared=np.exp(gamma[h+a]-factorial[h]-factorial[a]
                  +SHAPE*math.log(SHAPE/den)+h*math.log(home/den)+a*math.log(away/den))
    k=np.arange(SUPPORT)
    poisson=np.outer(np.exp(-home+k*np.log(home)-factorial),
                     np.exp(-away+k*np.log(away)-factorial))
    independent=np.outer(predictive(home,SHAPE,SHAPE),predictive(away,SHAPE,SHAPE))
    result={}
    for name,grid in zip(ARMS[1:],(poisson,independent,shared)):
        mass=float(grid.sum())
        if not np.isfinite(grid).all() or abs(1-mass)>1e-8:
            raise ValueError("insufficient_predictive_support")
        result[name]=grid/mass
    return result


def compare(grid, actual):
    base=_grid(grid)
    arms={"archived_control":base,**distributions(*means(base))}
    metrics={}
    for name,p in arms.items():
        h,a=np.indices(p.shape)
        metrics[name]={**_metrics(p,actual),
                       "over_3_5_brier":float((p[h+a>=4].sum()-int(sum(actual)>=4))**2)}
    return metrics


def evaluate(*,source_root=sources.SOURCE_ROOT,prematch_root=sources.PREMATCH_ROOT,now=None):
    clock=utc(now or datetime.now(timezone.utc))
    matches,counts,rejections=archive.match_archive(source_root,clock)
    finals,conflicts,result_rejections=index_verified_results(source_root,prematch_root,clock)
    rows=[]; seen=set(); excluded=0
    for control,market in matches:
        key=(str(control["provider"]),str(control["fixture_id"]))
        actual=_final(control,finals.get(key),clock)
        if actual is None or _final(market,finals.get(key),clock)!=actual or key in seen:
            continue
        seen.add(key)
        try:
            metrics=compare(control["score_matrix"],actual)
        except (ValueError,TypeError,ArithmeticError):
            excluded+=1
            continue
        rows.append({"identity":list(key),"actual":list(actual),"metrics":metrics})
    n=len(rows)
    fields=("exact_log_loss","score_brier","outcome_brier","top_score_hit","over_3_5_brier")
    comparison={name:{field:math.fsum(r["metrics"][name][field] for r in rows)/n if n else None
                      for field in fields} for name in ARMS}
    deltas={field:comparison["shared_gamma"][field]-comparison["independent_gamma"][field]
            if n else None for field in fields}
    return {"study":"fixed_shared_gamma_match_pace_v1","checked_at_utc":clock.isoformat(),
            "prior_shape":SHAPE,"verified_matched_fixtures":n,"invalid_grid_exclusions":excluded,
            "result_conflicts":len(conflicts),"comparisons":comparison,
            "shared_minus_independent_gamma":deltas,"rows":rows,
            "retrospective_only":True,"model_promoted":False,
            "external_requests":0,"target_70_percent_proven":False}


if __name__=="__main__":
    print(json.dumps(evaluate(),indent=2,allow_nan=False))
