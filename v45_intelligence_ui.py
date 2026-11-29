"""V45 verification dashboard backed by the repository evidence archives."""
from datetime import datetime, timezone
from functools import lru_cache

from sydney_display import sydney_timestamp
from v45_data_intelligence import evaluate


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
    for row in reversed(report["rows"][-7:]):
        with st.expander(f"{row['day']} · {_label(row['status'])}", expanded=row == report["rows"][-1]):
            for fixture, quality, actual in zip(row["fixtures"], row["quality"], row["actual_scores"]):
                st.write(f"{fixture['home_team']} vs {fixture['away_team']} · Evidence {quality['score']}/100 · Final {actual or 'Pending'}")
            st.dataframe(row["five_doubles"], hide_index=True, use_container_width=True)
            st.caption(f"Estimated joint coverage {row['estimated_coverage']:.2%}; not measured accuracy.")
            if row["hit"] is not None:
                st.write("Hit" if row["hit"] else "Miss")


def render(st):
    clock = datetime.now(timezone.utc)
    report = _report(int(clock.timestamp() // 60))
    st.caption(f"Archive checked {sydney_timestamp(report['as_of_utc'])} · Kickoffs in the next 24 hours")
    _daily_selection(st)
    st.subheader("Match information quality")
    st.caption("Points reflect evidence available at the check time. History 35, historical shot xG 25, bookmaker data 20, cross-checked starting XIs 20. Lineup collection opens 60 minutes before kickoff.")
    fixtures = report["fixtures"]
    if fixtures:
        st.dataframe([
            {"Fixture": f"{row['home']} vs {row['away']}", "Competition": row["competition"],
             "Kickoff": sydney_timestamp(row["kickoff_utc"]), "Quality / 100": row["score"],
             "History": _label(row["statuses"]["history"]), "Historical xG": _label(row["statuses"]["xg"]),
             "Markets": _label(row["statuses"]["market"]), "Starting XIs": _label(row["statuses"]["lineup"])}
            for row in fixtures
        ], hide_index=True, use_container_width=True)
    else:
        st.info("No eligible archived forecast in the next 24 hours.")
    if report["conflicting_fixture_identities"]:
        st.warning(f"Excluded {report['conflicting_fixture_identities']} conflicting fixture identities.")

    st.subheader("Collection and provider access")
    collection = report["collection"]
    capture = collection["capture"]
    st.write(f"Published pre-match collection · {_label(capture['status'])}")
    if capture["timestamp_utc"]:
        st.caption(sydney_timestamp(capture["timestamp_utc"]))
    observation = (report["sportmonks"].get("last_provider_observation") or {})
    if observation.get("reason"):
        st.write(f"Sportmonks historical xG · {_label(observation['reason'])}")
        if observation.get("at_utc"):
            st.caption(f"Last archived provider response · {sydney_timestamp(observation['at_utc'])}")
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
