"""Read-only display of truly frozen automated ZicZac five-double picks.

The automatic capture job runs outside Streamlit and archives predictions
before kickoff. This view never invents a new pair or overwrites one after
the game has started. Displayed coverage is a model estimate, not a win rate.
"""
from datetime import datetime,timezone,timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import json
import math
import re

SYDNEY=ZoneInfo("Australia/Sydney")
ROOT=Path("data/v10_prospective")
RESULTS=ROOT/"performance.json"


def _time(value):
    try:
        d=datetime.fromisoformat(str(value).replace("Z","+00:00"))
        return d.replace(tzinfo=timezone.utc) if d.tzinfo is None else d.astimezone(timezone.utc)
    except (ValueError,TypeError,OverflowError):
        return None


def read_upcoming(root=ROOT,now=None,mode="original",target_day=None,*,pre_kickoff_only=False):
    now=_time(now or datetime.now(timezone.utc))
    if now is None:
        return None
    today=now.astimezone(SYDNEY).date().isoformat()
    options=[]
    if mode not in ("original","robust_v14"):
        return None
    subdir="robust_doubles" if mode=="robust_v14" else "doubles"
    expected_mode="prospective_robust_v14" if mode=="robust_v14" else "prospective"
    coverage_field="lower_envelope_score" if mode=="robust_v14" else "estimated_coverage"
    for path in sorted((Path(root)/subdir).glob("*.json")):
        if path.stem<today or (target_day is not None and path.stem!=str(target_day)):
            continue
        try:
            packet=json.loads(path.read_text(encoding="utf-8"))
            if packet.get("mode")!=expected_mode or packet.get("status")!="frozen_pre_kickoff":
                continue
            captured=_time(packet["captured_at_utc"])
            first=_time(packet["first"]["kickoff_utc"])
            second=_time(packet["second"]["kickoff_utc"])
            if (not captured or not first or not second
                    or captured>now or captured>=min(first,second)
                    or first.astimezone(SYDNEY).date().isoformat()!=path.stem
                    or second.astimezone(SYDNEY).date().isoformat()!=path.stem
                    or max(first,second)<=now
                    or (pre_kickoff_only and min(first,second)<=now)
                    or packet.get("sydney_date")!=path.stem):
                continue
            scores=packet["five_doubles"]
            if (not isinstance(scores,list) or len(scores)!=5
                    or any(not isinstance(x,dict) or any(not isinstance(x.get(k),str)
                           or not re.fullmatch(r"[0-9]+-[0-9]+",x[k])
                           for k in ("score1","score2")) for x in scores)
                    or len({(x["score1"],x["score2"]) for x in scores})!=5
                    or not 0<float(packet.get(coverage_field,0))<1):
                continue
            fields=("v7_joint","v8_joint") if mode=="robust_v14" else ("joint_probability",)
            values={k:[float(x[k]) for x in scores] for k in fields}
            if any(not math.isfinite(v) or not 0<=v<=1 for vs in values.values() for v in vs):
                continue
            if mode=="original" and not math.isclose(math.fsum(values["joint_probability"]),
                    float(packet[coverage_field]),rel_tol=1e-6,abs_tol=1e-9):
                continue
            options.append((packet["sydney_date"],first,packet))
        except (OSError,TypeError,ValueError,KeyError,AttributeError,OverflowError):
            continue
    return sorted(options,key=lambda item:(item[0],item[1]))[0][2] if options else None


def result_status(packet,report_path=RESULTS):
    try:
        report=json.loads(Path(report_path).read_text(encoding="utf-8"))
        section=("v14_independently_selected_five_doubles"
                 if packet.get("mode")=="prospective_robust_v14"
                 else "five_doubles")
        for result in (report.get(section) or {}).get("rows") or []:
            if result.get("sydney_date")==packet["sydney_date"]:
                return result
    except (OSError,ValueError,TypeError):
        pass
    return {"status":"awaiting_verified_results"}


def read_daily_revision(packet, report_path, now=None):
    """Only display same-pair, time-safe, separate upcoming revisions."""
    import math
    import re
    now=_time(now or datetime.now(timezone.utc))
    try:
        original=_time(packet["captured_at_utc"])
        kickoffs=[_time(packet[s]["kickoff_utc"]) for s in ("first","second")]
        if not now or not original or any(k is None for k in kickoffs) or now>=min(kickoffs):
            return None
        # Runtime rescoring can replace latest_report.json with an incomplete
        # run. Read the append-only per-day archive independently as well.
        report_path=Path(report_path)
        rows=[]
        try:
            report=json.loads(report_path.read_text(encoding="utf-8"))
            if isinstance(report,dict) and isinstance(report.get("revisions"),list):
                rows.extend(report["revisions"])
        except (OSError,ValueError,TypeError):
            pass
        daily=report_path.parent/"daily_revisions"/packet["sydney_date"]
        for path in daily.glob("*.json"):
            try:
                row=json.loads(path.read_text(encoding="utf-8"))
                if isinstance(row,dict) and row.get("revision_id")==path.stem:
                    rows.append(row)
            except (OSError,ValueError,TypeError):
                continue
        candidates=[]
        for row in rows:
            try:
                if (row.get("original_pair_key")!="frozen_daily:"+packet["sydney_date"]
                    or row.get("mode")!="upcoming"
                    or row.get("excluded_from_original_accuracy") is not True
                    or row.get("original_was_pre_kickoff") is not True
                    or _time(row.get("original_captured_at_utc"))!=original):
                    continue
                if any(str(row.get(s+"_fixture_id"))!=str(packet[s]["fixture_id"])
                       or row.get(s+"_provider")!=packet[s]["provider"]
                       or _time(row.get(s+"_kickoff_utc"))!=k
                       for s,k in zip(("first","second"),kickoffs)):
                    continue
                at=_time(row.get("rescored_at_utc"))
                cutoffs=[_time(t) for t in row["history_as_of_utc"]]
                if (not at or not original<at<=now or at>=min(kickoffs)
                    or len(cutoffs)!=2 or any(t is None or not original<t<=at for t in cutoffs)
                    or now-min(cutoffs)>timedelta(hours=48)):
                    continue
                scores=row["updated_five_doubles"]
                probs=[float(v["probability"]) for v in scores]
                if (len(scores)!=5 or len({(v["score1"],v["score2"]) for v in scores})!=5
                    or any(not isinstance(v[k],str) or not re.fullmatch(r"[0-9]+-[0-9]+",v[k])
                           for v in scores for k in ("score1","score2"))
                    or any(not math.isfinite(p) or not 0<p<=1 for p in probs)
                    or not 0<sum(probs)<=1
                    or not math.isclose(sum(probs),float(row["estimated_coverage"]),abs_tol=1e-9)
                    or len(row.get("leg_revision_ids",[]))!=2 or not all(row["leg_revision_ids"])):
                    continue
                candidates.append((at,row))
            except (TypeError,ValueError,KeyError,AttributeError):
                continue
        return max(candidates,key=lambda x:x[0])[1] if candidates else None
    except (OSError,TypeError,ValueError,KeyError,AttributeError):
        return None


def render_daily_revision(st, packet, report_path, now):
    st.markdown("#### Latest recalculated five doubles")
    revision=read_daily_revision(packet,report_path,now)
    if revision is None:
        st.info("No eligible fresh revision for both matches yet. The original scores below are archived research, not a new xG forecast.")
        return
    st.caption("Model: "+" / ".join(map(str,revision.get("updated_models") or ["archived revision"]))+" · recalculated "+_time(revision["rescored_at_utc"]).astimezone(SYDNEY).strftime("%d %b %Y · %I:%M %p")+" Sydney · separate research revision")
    st.caption("History cutoffs: "+ " / ".join(_time(t).astimezone(SYDNEY).strftime("%d %b %I:%M %p") for t in revision["history_as_of_utc"]))
    st.metric("Revised estimated coverage",f"{float(revision['estimated_coverage']):.2%}")
    st.caption("Not verified accuracy. This revision does not establish that Sportmonks xG or confirmed lineups were used.")
    st.dataframe([{"Double":i,"Match 1":v["score1"],"Match 2":v["score2"],
                   "Joint estimate":f"{float(v['probability']):.2%}"}
                  for i,v in enumerate(revision["updated_five_doubles"],1)],
                 hide_index=True,use_container_width=True)
    st.caption("Original forecast and its result are tracked separately.")


def render_advanced_daily(st, packet, root, now):
    from v43_daily_same_pair import read_latest
    st.markdown("#### V43 advanced same-pair research")
    row = read_latest(packet, root=Path(root).parent/"v43_daily_same_pair", now=now)
    if row is None:
        st.info("No qualified fresh V43 same-pair forecast yet. Both source forecasts must be under 48 hours old; the scheduled research runs within three hours of the first kickoff. Available earlier-model revisions are shown separately below.")
        return
    st.caption("Generated "+_time(row["predicted_at_utc"]).astimezone(SYDNEY).strftime("%d %b %Y · %I:%M %p")+" Sydney · experimental; original unchanged")
    used = row["lineage"]["evidence_used"]
    st.caption("Numerical inputs: V41/V42 statistical blend · shot xG: "+("used on both legs" if used.get("xg") else "not used")+" · market: "+("used on both legs" if used.get("market") else "not used")+" · lineups and AI: not numerical inputs")
    st.caption("Underlying source times: "+" / ".join(_time(t).astimezone(SYDNEY).strftime("%d %b · %I:%M %p") for t in row["source_times_utc"]))
    st.metric("Experimental estimated coverage",f"{row['estimated_coverage']:.2%}")
    st.dataframe([{"Double":i,"Match 1":v["score1"],"Match 2":v["score2"],
                   "Joint estimate":f"{v['joint_probability']:.2%}"}
                  for i,v in enumerate(row["five_doubles"],1)],
                 hide_index=True,use_container_width=True)
    st.caption("Not verified accuracy or a promoted production model. Earlier research revisions and the original forecast remain separate.")


def default_research_date(root=ROOT,now=None):
    """Prefer a wholly pre-kickoff pair today or tomorrow in Sydney."""
    now=_time(now or datetime.now(timezone.utc))
    if now is None:
        return "Next available"
    day=now.astimezone(SYDNEY).date()
    for label,target in (("Today",day),("Tomorrow",day+timedelta(days=1))):
        if read_upcoming(root,now=now,target_day=target.isoformat(),pre_kickoff_only=True):
            return label
    return "Next available"


def render(st,root=ROOT):
    st.subheader("⚡ Automatically Frozen Five Doubles")
    st.caption("Created by ZicZac's pre-match research workflow; no manual research button needed.")
    from five_double_accuracy_ui import render as render_diagnosis
    render_diagnosis(st)
    now=datetime.now(timezone.utc)
    today=now.astimezone(SYDNEY).date().isoformat()
    tomorrow=(now.astimezone(SYDNEY).date()+timedelta(days=1)).isoformat()
    choices=["Today","Tomorrow","Next available"]
    selection=st.radio("Frozen research date (Sydney)",choices,
                       index=choices.index(default_research_date(root,now)),
                       format_func=lambda choice: choice+(" · "+today if choice=="Today" else " · "+tomorrow if choice=="Tomorrow" else ""),
                       horizontal=True,key="frozen_double_date_"+today)
    target={"Today":today,"Tomorrow":tomorrow,"Next available":None}[selection]
    packet=read_upcoming(root,now=now,target_day=target,pre_kickoff_only=selection=="Next available")
    if not packet:
        st.info("No qualified frozen five-double selection for this date yet. Missing predictions are not replaced by another day or invented.")
        return
    day=packet["sydney_date"]
    status="Today's research" if day==today else "Tomorrow's research" if day==tomorrow else "Next scheduled research"
    st.markdown("**"+status+" · "+day+" (Sydney)**")
    st.caption("Frozen at "+_time(packet["captured_at_utc"]).astimezone(SYDNEY).strftime("%d %b · %I:%M %p")+" Sydney · original exact scores cannot be edited after kickoff.")
    c1,c2=st.columns(2)
    for col,label,leg in ((c1,"Match 1",packet["first"]),(c2,"Match 2",packet["second"])):
        with col:
            st.markdown("**"+label+"**")
            st.write(str(leg.get("home_team") or "Home")+" vs "+str(leg.get("away_team") or "Away"))
            t=_time(leg["kickoff_utc"])
            st.caption(t.astimezone(SYDNEY).strftime("%a %d %b · %I:%M %p"))
            source=leg.get("model_key","v8")
            st.caption("Research source: "+("Latest verified pre-kickoff form" if source=="v8_near" else "Original frozen v8 research"))
    render_advanced_daily(st,packet,root,now)
    render_daily_revision(st,packet,Path(root).parent/"prematch"/"double_rescores"/"latest_report.json",now)
    st.markdown("#### Original frozen five doubles")
    source_times=[_time(item.get("captured_at_utc")) for item in (packet.get("selected_forecasts") or {}).values() if isinstance(item,dict)]
    source_times=[t for t in source_times if t is not None]
    if source_times:
        oldest=min(source_times)
        st.caption("Oldest underlying forecast: "+oldest.astimezone(SYDNEY).strftime("%d %b %Y · %I:%M %p")+" Sydney")
        if now-oldest>timedelta(hours=48):
            st.warning("Underlying forecast is more than 48 hours old. This is the original archived research, not refreshed lineup or xG analysis.")
    if min(_time(packet["first"]["kickoff_utc"]),_time(packet["second"]["kickoff_utc"]))<=now:
        st.info("At least one match has started. Displaying archived research only, not a new pre-match prediction.")
    st.metric("Five-double estimated coverage",f"{float(packet['estimated_coverage']):.2%}")
    st.caption("The figure above is the mathematical probability assigned to five distinct combinations assuming both matches are independent. It is NOT measured accuracy or a guaranteed win.")
    for index,item in enumerate(packet["five_doubles"],1):
        with st.container(border=True):
            a,b,c=st.columns([1,2,2])
            a.markdown("**#"+str(index)+"**")
            b.metric("Match 1",item["score1"])
            c.metric("Match 2",item["score2"])
            st.caption("Estimated chance both exact scores occur: "+f"{float(item['joint_probability']):.2%}")
    result=result_status(packet,Path(root)/"performance.json")
    if result.get("status")=="verified":
        if result.get("hit"):
            st.success("Verified: at least one of the five doubles matched BOTH final 90-minute scores.")
        else:
            st.warning("Verified: none of the five doubles matched both exact scores.")
        st.caption("Verified final scores: "+", ".join(result.get("actual_scores") or []))
    else:
        st.caption("Status: awaiting independent verification of both completed matches. Pending is not a loss.")
    if packet.get("challenger_exclusions"):
        with st.expander("Research model comparison availability"):
            st.caption("Other models are shown only when their pre-kickoff evidence is genuinely comparable.")
            st.write(packet["challenger_exclusions"])
    st.caption("Original frozen selection · every result is graded after completion · alternative models remain experimental.")
    alternate=read_upcoming(root,now=now,mode="robust_v14",target_day=day)
    if alternate:
        st.divider()
        st.markdown("#### 🧪 V14 Robust Agreement · separately frozen auto double")
        st.caption("Experimental, independent pair selection using genuine "
                   "full V7 and V8 pre-match distributions. The pair below "
                   "may differ from the original V8 pair. It is never "
                   "retroactively generated after kickoff.")
        st.write("Match 1: **"+str(alternate["first"]["home_team"])+
                 " vs "+str(alternate["first"]["away_team"])+"**")
        st.write("Match 2: **"+str(alternate["second"]["home_team"])+
                 " vs "+str(alternate["second"]["away_team"])+"**")
        st.metric("Conservative lower-envelope model score",
                  f"{float(alternate['lower_envelope_score']):.2%}")
        st.caption("This is NOT a calibrated probability, verified accuracy "
                   "or guaranteed lower bound on the true outcome.")
        for number,option in enumerate(alternate["five_doubles"],1):
            st.markdown("**Robust Double "+str(number)+":** "+
                        str(option["score1"])+" & "+str(option["score2"]))
            st.caption("V7 joint: "+f"{float(option['v7_joint']):.2%}"+
                       " · V8 joint: "+f"{float(option['v8_joint']):.2%}")
        checked=result_status(alternate,Path(root)/"performance.json")
        if checked.get("status")=="verified":
            st.caption("Independently verified V14 result: "+
                       ("HIT" if checked.get("hit") else "MISS")+
                       " · actual scores "+", ".join(checked.get("actual_scores") or []))
        else:
            st.caption("V14 pending: both full-time scores must be independently verified.")
