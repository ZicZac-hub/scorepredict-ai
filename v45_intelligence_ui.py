"""V45 verification dashboard backed by the repository evidence archives."""
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from v44_collection_health import read, timestamp

from sydney_display import sydney_timestamp
from v45_data_intelligence import evaluate
from v45_research_comparison_ui import render as render_research_comparison


@lru_cache(maxsize=3)
def _report(minute):
    return evaluate(now=datetime.fromtimestamp(minute * 60, timezone.utc))


def _label(status):
    return str(status or "unavailable").replace("_", " ").capitalize()


def _impact_rows(comparisons):
    sources = {"market": "Bookmaker markets", "historical_xg": "Historical shot xG"}
    cohorts = {"single_fixtures": "Single matches at T−15 min",
               "early_five_doubles": "Early five-double replay",
               "late_five_doubles": "Late five-double replay",
               "archived_v9_fixtures": "Older V9 single matches"}
    rows = []
    for source, results in comparisons.items():
        for cohort, report in results.items():
            models = report["models"]
            loss_key = "score_log_loss" if cohort.endswith("five_doubles") else "exact_log_loss"
            rows.append({"Source": sources[source], "Cohort": cohorts[cohort],
                         "Qualified": report["qualified_inputs"], "Comparable": report["matched"],
                         "Log loss without": models["baseline"][loss_key],
                         "Log loss with": models["with_source"][loss_key],
                         "Hits without": models["baseline"]["hits"] if report["matched"] else None,
                         "Hits with": models["with_source"]["hits"] if report["matched"] else None,
                         "Status": _label(report["status"])})
    return rows


def _automatic_market(st, capture, trial):
    st.subheader("Automatic market trial")
    st.caption("The scheduled collector checks both original fixtures around 30 and 15 minutes before the earlier kickoff. The trial tests the market adjustment on the same score grids.")
    if capture:
        st.write(f"Published odds status · {_label(capture['reason'])}")
        st.caption(f"{sydney_timestamp(capture['checked_at_utc'])} · {capture['requests']} requests · {len(capture['receipts'])} receipts")
    if not trial:
        st.info("The first scheduled trial report is pending.")
        return
    metrics = st.columns(3)
    cover = trial["paired_market_coverage"]
    metrics[0].metric("Both fixtures qualified", f"{cover:.1%}" if cover is not None else "Pending")
    metrics[1].metric("Matched settled pairs", trial["matched_verified_pairs"])
    metrics[2].metric("Skipped pairs", trial["skipped_pairs"])
    st.caption(f"{trial['pending_kickoff_pairs']} awaiting kickoff · {trial['pending_verification_pairs']} awaiting verified finals · {trial['missed_windows']} missed decision windows")
    if trial["invalid_receipts"]:
        st.warning(f"Excluded {trial['invalid_receipts']} trial records that failed verification.")
    if trial["matched_verified_pairs"]:
        st.dataframe([
            {"Forecast": label, "Five-double hits": trial["metrics"][name]["hits"],
             "Exact-score log loss": trial["metrics"][name]["score_log_loss"]}
            for name, label in (("baseline", "Base forecast"), ("with_market", "Market-adjusted forecast"))
        ], hide_index=True, use_container_width=True)


def _comparison_rows(report):
    """Display only matched prospective statistics; missing samples are not losses."""
    rows=[]
    for name,label in (("paired_control","Current V45"),("independent_leg","Independent-leg challenger")):
        m=report["metrics"][name]
        n=m["verified_pairs"]
        if n!=report["matched_verified_pairs"]:
            raise ValueError("comparison_sample_mismatch")
        rows.append({"Model":label,"Verified pairs":n,"Hits":m["hits"] if n else None,
                     "Hit rate":f"{m['hit_rate']:.1%}" if n and m["hit_rate"] is not None else "Pending",
                     "Exact-score log loss":m["score_log_loss"] if n else None,
                     "Outcome Brier":m["outcome_brier"] if n else None})
    return rows


def _independent_comparison(st, *, root=Path("data"), now=None):
    st.subheader("Current V45 vs independent-leg challenger")
    st.caption("Same prospectively frozen fixtures and verified results. Lifetime V45 wins are not included in the matched comparison.")
    folder=Path(root)/"v45_independent_leg_trial_v2"
    expected_version="v45-independent-leg-evidence-v2"
    if not folder.exists():
        st.caption("V2 publication pending. The following V1 comparison is a separate historical cohort.")
        folder=Path(root)/"v45_independent_leg_trial"
        expected_version="v45-independent-leg-evidence-v1"
    protocol=read(folder/"protocol.json")
    report=read(folder/"status.json")
    if not protocol or not report:
        st.info("Awaiting the first published independent-leg research report.")
        return
    try:
        if (report["version"]!=expected_version
                or protocol["protocol"]["version"]!=report["version"]
                or protocol["registered_at_utc"]!=report["registered_at_utc"]):
            raise ValueError("comparison_protocol_mismatch")
        st.caption(f"Separate research cohort: {report['version']}")
        comparison=report["comparison"]
        full=comparison["all_matched_pairs"]
        informative=comparison["different_evidence_treatment_only"]
        if full["matched_verified_pairs"]!=report["matched_verified_pairs"]:
            raise ValueError("comparison_sample_mismatch")
        full_rows=_comparison_rows(full)
        informative_rows=_comparison_rows(informative)
        head=full["head_to_head"]
        if sum(head[k] for k in ("both_hit","both_miss","current_only","challenger_only"))!=full["matched_verified_pairs"]:
            raise ValueError("comparison_count_mismatch")
        freshness=timestamp(report,"as_of_utc",now or datetime.now(timezone.utc),timedelta(minutes=45))
        st.caption(f"Registered {sydney_timestamp(report['registered_at_utc'])} · Published {sydney_timestamp(report['as_of_utc'])}")
        if freshness["status"]!="within_grace":
            st.warning("The published comparison is not fresh. This does not establish a failed workflow.")
        cols=st.columns(3)
        cols[0].metric("Matched verified pairs",report["matched_verified_pairs"])
        cols[1].metric("Pending pairs",report["pending_pairs"])
        cols[2].metric("Invalid records",report["invalid_records"])
        st.dataframe(full_rows,hide_index=True,use_container_width=True)
        st.write(f"Both hit: {head['both_hit']} · Current only: {head['current_only']} · Challenger only: {head['challenger_only']} · Both miss: {head['both_miss']}")
        with st.expander("Different applied evidence only"):
            st.caption("This subgroup is determined before results, not selected by wins.")
            st.dataframe(informative_rows,hide_index=True,use_container_width=True)
        if not report["matched_verified_pairs"]:
            st.info("Registered and collecting. No matched verified outcomes yet.")
        st.caption("Research only. No automatic promotion; a larger verified sample is required.")
    except (KeyError,ValueError,TypeError,AttributeError,ArithmeticError):
        st.warning("Published comparison is inconsistent or unreadable. Results are withheld.")



def _calibration_audit(st, *, root=Path("data")):
    st.subheader("V45 exact-score calibration")
    report = read(root / "v45_calibration_audit" / "status.json")
    if report is None:
        st.info("Awaiting the first published calibration audit.")
        return
    try:
        if (report["version"] != "v45-chronological-calibration-audit-v1"
                or report["research_only"] is not True or report["automatic_promotion"] is not False):
            raise ValueError("calibration_report_mismatch")
        summary = report["summary"]
        validation = report["calibration_validation"]
        sample = summary["verified_independent_days"]
        hits = summary["hits"]
        if type(sample) is not int or type(hits) is not int or not 0 <= hits <= sample:
            raise ValueError("invalid_calibration_counts")
        coverage = summary["mean_estimated_joint_coverage"]
        published = sydney_timestamp(report["as_of_utc"])
        event_rows = []
        for key, label in (("draw", "Draw"), ("over_3_5", "Four or more goals")):
            event = report.get("score_shape", {}).get(key)
            if event is not None and sample:
                if event["fixtures"] != 2 * sample:
                    raise ValueError("calibration_event_sample_mismatch")
                event_rows.append({
                    "Event": label, "Verified fixtures": event["fixtures"],
                    "Mean forecast": f"{event['mean_probability']:.1%}",
                    "Observed rate": f"{event['observed_rate']:.1%}", "Brier score": event["brier"],
                })
        status = validation["status"]
        if status == "historical_chronological_validation_only":
            detail = (
                f"Historical holdout · {validation['holdout_days']} days · "
                f"exact-score log loss change {validation['mean_exact_log_loss_delta']:+.4f} "
                "(negative favors the adjustment)."
            )
        elif status == "training_finals_not_verified_before_holdout":
            detail = "Training results could not be verified as of the first holdout forecast."
        elif status == "insufficient_days":
            detail = (
                f"{summary['training_plus_holdout_days_needed']} more verified days needed "
                "for the chronological training and holdout split."
            )
        else:
            raise ValueError("unknown_calibration_status")
        rendered_coverage = "Pending" if coverage is None else f"{coverage:.2%}"
        replay_rows = []
        replay = report.get("archived_market_weight") or {}
        if replay.get("status") == "retrospective_holdout":
            replay_caption = (
                f"{replay['training_fixtures']} earlier training fixtures and "
                f"{replay['holdout_fixtures']} holdout fixtures · "
                f"Learned V9 weight {replay['market_weight']:.0%}"
            )
            for key, label in (("v8_control", "V8 control"), ("v9_market", "V9 market"),
                               ("learned_blend", "Learned blend")):
                metrics = replay["comparison"][key]
                replay_rows.append({
                    "Forecast": label, "Exact-score log loss": metrics["exact_log_loss"],
                    "Top-score hit rate": f"{metrics['top_score_hit']:.1%}",
                })
    except (KeyError, ValueError, TypeError, AttributeError):
        st.warning("Published calibration diagnostics are inconsistent or unreadable.")
        return

    st.caption(f"Published {published} · Authenticated daily selections with independently verified results")
    columns = st.columns(3)
    columns[0].metric("Verified days", sample)
    columns[1].metric("Five-double hits", f"{hits}/{sample}" if sample else "Pending")
    columns[2].metric("Mean forecast coverage", rendered_coverage)
    st.write(detail)
    if event_rows:
        st.dataframe(event_rows, hide_index=True, use_container_width=True)
    if replay_rows:
        with st.expander("Archived market-weight holdout"):
            st.caption(replay_caption)
            st.dataframe(replay_rows, hide_index=True, use_container_width=True)
            st.caption("Historical single fixtures. Lower log loss is better.")
            exploration = replay.get("low_score_exploration") or {}
            if exploration.get("status") == "exploratory_reused_holdout":
                st.caption("Low-goal challenger: exploratory historical replay, not a prospective prediction or promotion.")
                st.write(f"Training-only low-goal log weight: {exploration['selected_log_weight']:+.2f} · Equal-day log loss change vs market: {exploration['equal_day_log_loss_delta_vs_market']:+.4f}")
                event_rows = []
                for name, metrics in exploration["comparison"].items():
                    for event, values in metrics["events"].items():
                        if values["fixtures"]:
                            event_rows.append({
                                "Model": name, "Event": event, "Fixtures": values["fixtures"],
                                "Forecast": f"{values['mean_probability']:.1%}",
                                "Observed": f"{values['observed_rate']:.1%}",
                                "Brier": values["brier"],
                            })
                if event_rows:
                    st.dataframe(event_rows, hide_index=True, use_container_width=True)


def _daily_selection(st):
    import json
    from pathlib import Path
    st.subheader("V45 Daily Five-Double Research")
    st.caption("One experimental selection per Sydney day, ranked across qualified archived fixtures. No guaranteed accuracy.")
    try:
        report = json.loads(Path("data/v45_daily_selection/status.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        st.info("Awaiting the first daily research scan.")
        return
    metrics = st.columns(3)
    metrics[0].metric("Verified pairs", report["verified_pairs"])
    metrics[1].metric("Hits", report["hits"])
    metrics[2].metric("Pending", report["pending_pairs"])
    if report.get("invalid_records"):
        st.warning("Some records failed reproducibility checks and were excluded.")
    for day, row in sorted(report.get("scan", {}).get("days", {}).items()):
        st.write(f"{day}: {row['scanned_fixtures']} scanned · {row['qualified_fixtures']} qualified · {row['eligible_pairs']} pairs compared · {_label(row['status'])}")
        preview = row.get("preview")
        if preview and row.get("status") == "waiting_for_daily_decision":
            st.info("Early preview — provisional scores may change. Not an official frozen prediction.")
            for fixture, quality in zip(preview["fixtures"], preview["quality"]):
                st.write(f"{fixture['home_team']} vs {fixture['away_team']} · Evidence {quality['score']}/100")
            st.dataframe(preview["five_doubles"], hide_index=True, use_container_width=True)
            st.caption(f"Estimated coverage {preview['estimated_coverage']:.2%}; not measured accuracy. Official decision window opens {sydney_timestamp(preview['decision_window_opens_utc'])}.")
    preflight=report.get("scan",{}).get("upcoming_preflight") or {}
    if preflight:
        counts=preflight.get("counts",{})
        st.caption(f"48-hour readiness only · {sum(counts.values())} archived fixtures · {counts.get('outside_24h_selection_window',0)} outside the selection window")
        with st.expander("Upcoming fixture readiness"):
            st.dataframe([{"Fixture ID":r["fixture_id"],"Sydney day":r["sydney_date"],
                           "Window opens":sydney_timestamp(r["selection_window_opens_utc"]),
                           "Status":_label(r["status"])}
                          for r in preflight.get("fixtures",[])],
                         hide_index=True,use_container_width=True)
    for row in reversed(report["rows"][-7:]):
        with st.expander(f"{row['day']} · {_label(row['status'])}", expanded=row == report["rows"][-1]):
            for fixture, quality, actual in zip(row["fixtures"], row["quality"], row["actual_scores"]):
                st.write(f"{fixture['home_team']} vs {fixture['away_team']} · Evidence {quality['score']}/100 · Final {actual or 'Pending'}")
            st.dataframe(row["five_doubles"], hide_index=True, use_container_width=True)
            st.caption(f"Estimated joint coverage {row['estimated_coverage']:.2%}; not measured accuracy.")
            try:
                first = json.loads((Path("data/v45_daily_selection/first_previews") / (row["day"] + ".json")).read_text(encoding="utf-8"))
                st.caption("Original early preview (audit only; never counted as an official prediction).")
                for fixture in first["fixtures"]:
                    st.write(f"{fixture['home_team']} vs {fixture['away_team']}")
                st.dataframe(first["five_doubles"], hide_index=True, use_container_width=True)
                original = [(p["score1"], p["score2"]) for p in first["five_doubles"]]
                final = [(p["score1"], p["score2"]) for p in row["five_doubles"]]
                same_fixtures = [f["fixture_id"] for f in first["fixtures"]] == [f["fixture_id"] for f in row["fixtures"]]
                st.caption("Preview and final score selections unchanged." if same_fixtures and original == final else "Final selection differs from the early preview.")
            except (OSError, ValueError, KeyError, TypeError):
                pass
            if row["hit"] is not None:
                st.write("Hit" if row["hit"] else "Miss")


def render(st):
    clock = datetime.now(timezone.utc)
    report = _report(int(clock.timestamp() // 60))
    st.caption(f"Archive checked {sydney_timestamp(report['as_of_utc'])} · Kickoffs in the next 24 hours")
    _daily_selection(st)
    render_research_comparison(st,now=clock)
    _independent_comparison(st,now=clock)
    _calibration_audit(st)
    st.subheader("Match information quality")
    st.caption("Points reflect evidence available at the check time. History 35, historical shot xG 25, bookmaker data 20, cross-checked starting XIs 20. Lineup collection opens 60 minutes before kickoff.")
    fixtures = report["fixtures"]
    if fixtures:
        st.dataframe([
            {"Fixture": f"{row['home']} vs {row['away']}", "Competition": row["competition"],
             "Kickoff": sydney_timestamp(row["kickoff_utc"]), "Quality / 100": row["score"],
             "History": _label(row["statuses"]["history"]), "Historical xG": _label(row["statuses"]["xg"]),
             "Markets": _label(row["statuses"]["market"]), "Starting XIs": _label(row["statuses"]["lineup"]),
             "Sportmonks attempt": _label((row.get("sportmonks_attempt") or {}).get("status")),
             "Sportmonks reason": _label((row.get("sportmonks_attempt") or {}).get("last_reason"))}
            for row in fixtures
        ], hide_index=True, use_container_width=True)
    else:
        st.info("No eligible archived forecast in the next 24 hours.")
    blocked = [r for r in fixtures if (r.get("sportmonks_attempt") or {}).get("attempts")]
    if blocked:
        with st.expander("Sportmonks fixture attempt and retry detail"):
            st.caption("Archived checkpoints only. Retry due is not a promise of access, capacity or a new request. Current qualified evidence takes precedence over past attempt failures.")
            st.dataframe([{"Fixture": f"{r['home']} vs {r['away']}",
                           "Phase": a["phase"], "Status": _label(a["status"]),
                           "Reason": _label(a["last_reason"]), "Attempts": a["attempt_count"],
                           "Next retry checkpoint": sydney_timestamp(a["next_retry_at_utc"])}
                          for r in blocked for a in r["sportmonks_attempt"]["attempts"]],
                         hide_index=True,use_container_width=True)
    if report["conflicting_fixture_identities"]:
        st.warning(f"Excluded {report['conflicting_fixture_identities']} conflicting fixture identities.")

    st.subheader("Collection and provider access")
    collection = report["collection"]
    capture = collection["capture"]
    st.write(f"Published pre-match collection · {_label(capture['status'])}")
    if capture["timestamp_utc"]:
        st.caption(sydney_timestamp(capture["timestamp_utc"]))
    health = report["sportmonks"]
    freshness = health.get("collector_freshness") or {}
    latest = health.get("latest_run") or {}
    if latest.get("at_utc"):
        st.caption(f"Last published Sportmonks collection · {sydney_timestamp(latest['at_utc'])}")
    if freshness.get("status") == "stale":
        st.warning("Sportmonks collection report is older than one hour. Current provider access and collection are unverified.")
    elif freshness.get("status") in ("missing", "future_timestamp", "invalid_timestamp"):
        st.warning("No trustworthy current Sportmonks collection timestamp is available.")
    success = health.get("last_successful_xg_capture") or {}
    if success.get("reported_at_utc"):
        counts = success["historical_xg_team_counts"]
        st.caption(f"Last reported successful xG capture · {sydney_timestamp(success['reported_at_utc'])} · home {counts['home']}, away {counts['away']} historical observations. Subscription entitlement is not independently verified.")
    observation = (health.get("last_provider_observation") or {})
    if observation.get("reason"):
        st.write(f"Sportmonks historical xG · {_label(observation['reason'])}")
        if observation.get("at_utc"):
            st.caption(f"Last archived provider response · {sydney_timestamp(observation['at_utc'])}")
    if observation.get("http_status_category") == "authentication_or_permission":
        phase = "historical xG" if observation.get("access_stage") == "historical_xg" else "fixture discovery"
        if observation.get("access_http_status") == 401:
            st.caption(f"The last {phase} request failed authentication (HTTP 401). Check the configured Sportmonks token.")
        elif observation.get("access_http_status") == 403:
            st.caption(f"Sportmonks denied the last {phase} request (HTTP 403). Check access to that resource and competition.")
        else:
            st.caption("The archive groups token and permission failures together for this request. Its exact HTTP code is unknown.")
    probe = report["sportmonks_probe"]
    if probe:
        with st.expander("Sportmonks fixture and xG coverage probe"):
            st.json(probe)
    else:
        st.caption("A separate Sportmonks fixture and xG probe is awaiting configuration or its first published run.")
    lineup = report["lineup_collection"]
    if lineup:
        with st.expander("Latest confirmed-lineup collection run"):
            st.json(lineup)
    else:
        st.caption("No V45 lineup collection run has been published.")

    _automatic_market(st, report["automatic_market_capture"], report["automatic_market_trial"])

    with st.expander("Historical coverage and source impact"):
        st.caption("Recheck archived history and compare forecasts with and without each numerical source on the same verified matches.")
        if st.button("Audit history and source impact", key="v45_audit"):
            from v45_history import evaluate as history_audit
            from v45_source_impact import evaluate as impact_audit

            with st.spinner("Authenticating receipts and comparing matched forecasts…"):
                st.session_state["v45_audits"] = (history_audit(now=clock), impact_audit(now=clock))
        audits = st.session_state.get("v45_audits")
        if audits:
            history, impact = audits
            st.metric("Recovered historical results", history["recovered_historical_fixtures"])
            st.dataframe([{"Original pair evidence": _label(status), "Count": count}
                          for status, count in history["original_pair_legs"].items()],
                         hide_index=True, use_container_width=True)
            st.write("Matched forecast comparisons")
            st.dataframe(_impact_rows(impact["comparisons"]), hide_index=True, use_container_width=True)
            st.caption("Starting XIs and AI reviews are contextual. Their effect on forecast accuracy remains unmeasured.")
