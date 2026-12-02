"""Display separate, matched V45 research cohorts without combining denominators."""
from datetime import datetime,timedelta,timezone
import math
from pathlib import Path

from v44_collection_health import read,timestamp,utc
from v44_early_history import digest
from sydney_display import sydney_timestamp

CONTROL="v45_control"
STUDIES=(
    ("v45_common_pair_comparison","v45-common-pair-model-comparison-v1",
     "all_four_matched","Four-model prospective comparison",
     {CONTROL:"Original V45","v40_poisson_xg":"V40 Poisson + xG",
      "v41_unified":"V41 unified","v44_ratings_blend":"V44 historical ratings"}),
    ("v45_v13_selection_trial","v45-v13-selection-ablation-v1",
     "all_three_matched","V13-style prospective selection comparison",
     {CONTROL:"Original V45","v13_style_diversified":"Diversified selection",
      "v13_style_balanced":"Balanced selection"}),
)
WEIGHT_LABELS={"frozen_v45":"Original frozen V45","equal_family":"Equal family weights",
               "learned_family":"Chronologically learned weights"}
BAD=(KeyError,ValueError,TypeError,AttributeError,ArithmeticError)


def _count(n):
    if type(n) is not int or n<0:
        raise ValueError("invalid_count")
    return n


def _finite(value,low=0,high=None):
    if type(value) not in (int,float) or not math.isfinite(value) or value<low or (high is not None and value>high):
        raise ValueError("invalid_metric")
    return value


def _rows(metrics,n,labels,*,count_key="verified_pairs"):
    n=_count(n)
    if set(metrics)!=set(labels):
        raise ValueError("wrong_model_roster")
    rows=[]
    for name,label in labels.items():
        m=metrics[name]
        hits=_count(m["hits"])
        if _count(m[count_key])!=n or hits>n:
            raise ValueError("inconsistent_denominator")
        rate=m["hit_rate"]
        interval=m["wilson_95"]
        loss=m["score_log_loss"]
        brier=m["outcome_brier"]
        if n:
            if not math.isclose(_finite(rate,0,1),hits/n,rel_tol=0,abs_tol=1e-12):
                raise ValueError("inconsistent_hit_rate")
            if not isinstance(interval,list) or len(interval)!=2:
                raise ValueError("missing_confidence_interval")
            lo,hi=(_finite(v,0,1) for v in interval)
            if not lo<=rate+1e-12 or not rate<=hi+1e-12:
                raise ValueError("invalid_confidence_interval")
            _finite(loss);_finite(brier,0,2)
        elif hits or any(v is not None for v in (rate,interval,loss,brier)):
            raise ValueError("empty_cohort_has_results")
        rows.append({"Model":label,"Verified pairs":n,"Hits":hits if n else None,
                     "Hit rate":f"{rate:.1%}" if n else "Pending",
                     "95% interval":f"{lo:.1%}–{hi:.1%}" if n else "Pending",
                     "Exact-score log loss":loss,"Outcome Brier":brier})
    return rows


def _cohort(data,labels):
    n=_count(data["matched_verified_pairs"])
    rows=_rows(data["metrics"],n,labels)
    if set(data["comparisons"])!=set(labels)-{CONTROL}:
        raise ValueError("comparison_roster_mismatch")
    for name,comparison in data["comparisons"].items():
        head=comparison["head_to_head"]
        both,control,challenger,miss=(_count(head[k]) for k in
            ("both_hit","control_only","challenger_only","both_miss"))
        if both+control+challenger+miss!=n or both+control!=data["metrics"][CONTROL]["hits"] or both+challenger!=data["metrics"][name]["hits"]:
            raise ValueError("head_to_head_mismatch")
    return n,rows


def _validated_study(protocol,report,version,key,labels,clock):
    if (report["version"]!=version or protocol["protocol"]["version"]!=version
            or report["registered_at_utc"]!=protocol["registered_at_utc"]
            or protocol["sha256"]!=digest({k:v for k,v in protocol.items() if k!="sha256"})
            or protocol["protocol"]["methods"]!=list(labels)
            or report["automatic_promotion"] is not False
            or protocol["protocol"]["automatic_promotion"] is not False
            or not utc(report["registered_at_utc"])<=utc(report["as_of_utc"])<=clock
            or _count(report["invalid_records"])!=0):
        raise ValueError("study_integrity_failure")
    total=_count(report["settled_trial_days"])
    pending=_count(report["pending_pairs"])
    complete,rows=_cohort(report[key],labels)
    if complete>total:
        raise ValueError("invalid_complete_count")
    paired=[]
    if set(report["paired_against_v45"])!=set(labels)-{CONTROL}:
        raise ValueError("invalid_paired_roster")
    for name in list(labels)[1:]:
        subset={CONTROL:labels[CONTROL],name:labels[name]}
        n,table=_cohort(report["paired_against_v45"][name],subset)
        if not complete<=n<=total:
            raise ValueError("invalid_matched_count")
        paired.append((labels[name],table))
    availability=[]
    for name,label in labels.items():
        issued=_count(report["issued_by_method"].get(name,0))
        abstained=_count(report["abstentions_by_method"].get(name,0))
        if issued+abstained!=total+pending or (name==CONTROL and abstained):
            raise ValueError("invalid_availability")
        availability.append({"Model":label,"Issued":issued,"Abstained":abstained})
    return complete,rows,paired,availability


def _freshness(st,report,clock):
    st.caption(f"Published {sydney_timestamp(report['as_of_utc'])}")
    if timestamp(report,"as_of_utc",clock,timedelta(minutes=60))["status"]!="within_grace":
        st.warning("Published report is not fresh; live collection is not confirmed.")


def render(st,*,root=Path("data"),now=None):
    root=Path(root)
    clock=utc(now or datetime.now(timezone.utc))
    st.subheader("Unified V45 model research results")
    st.caption("Published research reports. Cohorts may overlap: never add their wins or rank unequal samples as if they were identical. Estimated coverage is not observed accuracy.")
    for folder,version,key,title,labels in STUDIES:
        with st.expander(title):
            protocol=read(root/folder/"protocol.json")
            report=read(root/folder/"status.json")
            if not protocol or not report:
                st.info("Awaiting the first registered and published report.")
                continue
            try:
                n,rows,paired,availability=_validated_study(protocol,report,version,key,labels,clock)
                _freshness(st,report,clock)
                cols=st.columns(3)
                cols[0].metric("All methods matched",n)
                cols[1].metric("Pending pairs",report["pending_pairs"])
                cols[2].metric("Settled trial days",report["settled_trial_days"])
                st.dataframe(rows,hide_index=True,use_container_width=True)
                if not n:
                    st.info("No fully matched verified outcomes yet; not a zero percent win rate.")
                st.caption("Pairwise matched comparisons may use a different denominator.")
                for label,table in paired:
                    st.write(f"Original V45 vs {label}")
                    st.dataframe(table,hide_index=True,use_container_width=True)
                st.caption("Evidence availability: issued and abstained counts are not wins or losses.")
                st.dataframe(availability,hide_index=True,use_container_width=True)
            except BAD:
                st.warning("Published comparison failed consistency checks. Results withheld.")
    with st.expander("Chronological family-weight audit (historical replay)"):
        report=read(root/"v45_common_pair_weight_audit"/"status.json")
        if report is None:
            st.info("Awaiting the first published weight audit.")
            return
        try:
            if (report["version"]!="v45-common-pair-family-weight-audit-v1"
                    or report["comparison_scope"]!="retrospective_chronological_replay_only"
                    or report["automatic_promotion"] is not False
                    or utc(report["as_of_utc"])>clock):
                raise ValueError("weight_audit_identity")
            n=_count(report["matched_holdout_pairs"])
            if n>_count(report["authenticated_complete_pairs"]):
                raise ValueError("invalid_holdout_count")
            rows=_rows(report["metrics"],n,WEIGHT_LABELS,count_key="matched_holdout_pairs")
            _freshness(st,report,clock)
            st.caption("Replayed mixtures are not prospectively issued predictions or evidence of production improvement.")
            st.write(f"Complete pairs: {report['authenticated_complete_pairs']} · Evaluated holdouts: {n} · Minimum holdout review: {report['minimum_holdout_pairs']}")
            st.dataframe(rows,hide_index=True,use_container_width=True)
        except BAD:
            st.warning("Published weight audit failed consistency checks. Results withheld.")
