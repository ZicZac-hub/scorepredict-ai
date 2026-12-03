"""Bounded staged V8-near refresh for V45, retaining original forecast records."""
from datetime import timedelta
from pathlib import Path
from forecast_ledger import append_file_record, read_file_records
from history_pipeline import build_evidence, season_year
from research_ensemble_v8 import predict
from source_capture_clock import capture_clock
from v10_prospective import ROOT, _record, utc
from v44_early_history import ROOT as HISTORY_ROOT, freeze as freeze_history

MAX_FRESHNESS = timedelta(hours=6)
WINDOWS = (("h48", timedelta(hours=24), timedelta(hours=48)),
           ("h24", timedelta(hours=6), timedelta(hours=24)),
           ("h6", timedelta(hours=2), timedelta(hours=6)),
           ("h1", timedelta(minutes=45), timedelta(hours=2)))
BAD = (ValueError, KeyError, TypeError, OSError, AttributeError, ArithmeticError)


def phase_at(kickoff, now):
    lead = utc(kickoff) - utc(now)
    return next((name for name, low, high in WINDOWS if low < lead <= high), None)


def fixture_identity(f):
    return (str(f["provider"]), str(f["id"]), utc(f["utcDate"]),
            str(f["homeTeam"]["id"]), str(f["awayTeam"]["id"]))


def record_identity(r):
    return (str(r["provider"]), str(r["fixture_id"]), utc(r["kickoff_utc"]),
            str(r["home_team_id"]), str(r["away_team_id"]))


def _due_reason(fixture, records, now):
    """Return the original due phase and a fixed, redacted readiness reason."""
    if fixture.get("provider_status") not in ("NS", "TBD") or fixture.get("provider") != "API-Football":
        return None, "unsupported_provider_or_state"
    key = fixture_identity(fixture)
    phase = phase_at(key[2], now)
    if not phase:
        lead = key[2] - utc(now)
        return None, ("window_not_open" if lead > timedelta(hours=48)
                      else "window_closed_or_started")
    matching = [r for r in records if record_identity(r) == key
                and utc(r["captured_at_utc"]) <= now]
    # Keep the original and the historical one-shot near policy intact.
    if not any(r["model_key"] == "v8" for r in matching):
        return None, "missing_identity_matched_original"
    # Early preparation can create a first near research record before the
    # official 24-hour selection window. All existing later phases still
    # require an identity-matched original near forecast.
    if phase != "h48" and not any(r["model_key"] == "v8_near" for r in matching):
        return None, "waiting_for_original_near_forecast"
    if any(r["model_key"] == "v8_near"
           and phase_at(key[2], utc(r["captured_at_utc"])) == phase for r in matching):
        return None, "phase_already_refreshed"
    return phase, "due"


def _due(fixture, records, now):
    return _due_reason(fixture, records, now)[0]


def _evidence_backed_expired_forecast(fixture, records, now, data_root):
    """Scheduling only: recover an expired forecast with still-qualified xG first.

    Never change the selector's forecast age, provider identity, or xG gates.
    """
    from v45_sportmonks_evidence import sportmonks_component

    key = fixture_identity(fixture)
    matching = [r for r in records if record_identity(r) == key
                and utc(r["captured_at_utc"]) <= now]
    if any(now - utc(r["captured_at_utc"]) <= timedelta(hours=24)
           for r in matching):
        return False
    return any(sportmonks_component(r, root=data_root, cutoff=now) is not None
               for r in matching if r["model_key"] == "v8")


def plan(fixtures, *, now, root=ROOT, limit=1, diagnostics=None):
    records = read_file_records(root, "forecasts")
    groups = {}
    for row in records:
        if row.get("model_key") in ("v8", "v8_near"):
            groups.setdefault((row["provider"], str(row["fixture_id"])), []).append(row)
    due = []
    priority_keys = set()
    counts, phases = {}, {}
    for kickoff, fixture, code in fixtures:
        try:
            rows = groups.get((fixture["provider"], str(fixture["id"])), [])
            phase, reason = _due_reason(fixture, rows, now)
            if phase:
                due.append((kickoff, fixture, code))
                phases[phase] = phases.get(phase, 0) + 1
                # Spend the existing bounded budget on evidence-backed recovery
                # before ordinary kickoff order. Invalid evidence never qualifies.
                try:
                    if _evidence_backed_expired_forecast(fixture, rows, now, Path(root).parent):
                        priority_keys.add((fixture["provider"], str(fixture["id"])))
                except BAD:
                    pass
        except BAD:
            reason = "invalid_fixture_or_forecast"
        counts[reason] = counts.get(reason, 0) + 1
    ordered = sorted(due, key=lambda item: (
        (item[1]["provider"], str(item[1]["id"])) not in priority_keys,
        item[0], str(item[1]["id"])))
    selected = ordered[:max(0, limit)]
    # Reserve one existing slot for early preparation when possible.
    # Never displace an evidence-backed expired forecast or a final h1 refresh.
    early = next((item for item in ordered
                  if phase_at(item[0], now) == "h48"), None)
    if limit >= 2 and early is not None and early not in selected:
        replace = next((i for i in range(len(selected)-1, -1, -1)
                        if phase_at(selected[i][0], now) != "h1"
                        and (selected[i][1]["provider"], str(selected[i][1]["id"])) not in priority_keys), None)
        if replace is not None:
            selected[replace] = early
    if diagnostics is not None:
        diagnostics.update({"fixture_readiness": counts, "due_by_phase": phases,
                            "due_fixtures": len(due), "planned_fixtures": len(selected),
                            "deferred_by_limit": len(due)-len(selected),
                            "evidence_backed_expired_due": len(priority_keys),
                            "evidence_backed_expired_planned": sum(
                                (item[1]["provider"], str(item[1]["id"])) in priority_keys
                                for item in selected),
                            "planned_fixture_ids": [str(item[1]["id"]) for item in selected]})
    return selected


def source_freshness_reason(fixture, evidence, cutoff):
    """Safe fixed-category diagnostics; never include provider payloads or keys."""
    sources = evidence.get("provenance", {}).get("sources", [])
    current = season_year(fixture)
    try:
        if len(sources) != 2 or {s.get("season") for s in sources} != {current, current-1}:
            return "missing_or_wrong_season_sources"
        for source in sources:
            if source.get("provider") != fixture["provider"]:
                return "provider_mismatch"
            if source.get("source_season_mismatches", 0):
                return "source_season_mismatches"
            if source.get("freshness_known") is not True:
                return "source_freshness_unknown"
            if source.get("stale") is not False:
                return "source_stale_or_unverified"
            age = cutoff - utc(source["fetched_at_utc"])
            if age < timedelta(0):
                return "source_timestamp_after_cutoff"
            if source["season"] == current and age > MAX_FRESHNESS:
                return "current_season_source_expired"
    except BAD:
        return "invalid_source_metadata"
    return "ready"


def fresh_sources(fixture, evidence, cutoff):
    return source_freshness_reason(fixture, evidence, cutoff) == "ready"


def capture(fixture, evidence, *, now=None, clock=None, root=ROOT, history_root=HISTORY_ROOT):
    started, observed = capture_clock(now, clock)
    key = fixture_identity(fixture)
    records = read_file_records(root, "forecasts", provider=key[0], fixture_id=key[1])
    records = [r for r in records if r.get("model_key") in ("v8", "v8_near")]
    phase = _due(fixture, records, started)
    if not phase:
        return {"status": "not_due"}
    cutoff = utc(evidence["as_of_utc"])
    if not cutoff <= started or started-cutoff > timedelta(minutes=15):
        return {"status": "stale_evidence_cutoff"}
    # Network responses are genuinely observed after the caller's initial
    # as-of timestamp. Rebuild only this new staged research input at the
    # actual completed observation time, never rewrite any old forecast.
    # The earlier filtered history is a conservative subset of the later
    # cutoff; no newly available results are invented or backfilled.
    freshness = source_freshness_reason(fixture, evidence, cutoff)
    if freshness == "source_timestamp_after_cutoff":
        if phase_at(key[2], cutoff) != phase:
            return {"status": "refresh_window_closed"}
        original = build_evidence(fixture, evidence["history"], cutoff)
        if original["input_digest"] != evidence["input_digest"]:
            return {"status": "history_digest_mismatch"}
        completed_freshness = source_freshness_reason(fixture, evidence, started)
        if completed_freshness != "ready":
            return {"status": "history_source_not_fresh",
                    "freshness_reason": completed_freshness}
        evidence = build_evidence(fixture, evidence["history"], started,
                                  evidence["provenance"]["sources"])
        cutoff = utc(evidence["as_of_utc"])
        freshness = source_freshness_reason(fixture, evidence, cutoff)
    if freshness != "ready":
        return {"status": "history_source_not_fresh", "freshness_reason": freshness}
    matching = [r for r in records if record_identity(r) == key
                and utc(r["captured_at_utc"]) <= started]
    if any(utc(r["evidence_as_of_utc"]) >= cutoff for r in matching):
        return {"status": "history_not_newer"}
    rebuilt = build_evidence(fixture, evidence["history"], cutoff)
    if rebuilt["input_digest"] != evidence["input_digest"]:
        return {"status": "history_digest_mismatch"}
    model = predict(fixture, rebuilt["history"], league_history=rebuilt["league_history"], as_of=cutoff)
    if model is None or len(model.get("component_weights") or {}) < 2:
        return {"status": "insufficient_history"}
    # Persist exact, independently reconstructable history before the forecast.
    receipt = freeze_history(fixture, rebuilt, root=history_root, clock=observed)
    if receipt not in ("written", "original_preserved"):
        return {"status": "history_receipt_unavailable"}
    completed = observed()
    if phase_at(key[2], completed) != phase:
        return {"status": "refresh_window_closed"}
    challenger = dict(model, model_version="ziczac-v8-near-kickoff-research-v1")
    row = _record(fixture, rebuilt, challenger, "v8_near", completed)
    row["numerical_model_version"] = model["model_version"]
    row["horizon"] = "v45_staged_" + phase
    row["early_original_forecast_id"] = min(
        (r for r in matching if r["model_key"] == "v8"),
        key=lambda r: utc(r["captured_at_utc"]))["forecast_id"]
    row["refresh_policy"] = "v45-staged-freshness-v1"
    row["refresh_history_sources"] = evidence["provenance"]["sources"]
    saved = append_file_record(row, root=root, kind="forecasts")
    return {"status": "recorded" if saved else "already_recorded", "phase": phase}


