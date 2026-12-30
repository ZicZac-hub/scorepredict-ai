"""Probe Sportmonks fixture access and xG coverage with redacted diagnostics."""

import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re

import requests

from sportmonks_probability_research import API_ROOT
from sportmonks_xg_research import (EXPECTED_GOALS_TYPE, _safe_message_class, _xg_pair,
                                    _successful_xg_observation, safe_access_failure)
from sportmonks_xg_validation import _xg_number
from v44_collection_health import read, utc


ROOT = Path("data")
FIXTURE_ID_ENV = "V45_SPORTMONKS_FIXTURE_ID"
HTTP_FAILURES = {
    401: "authentication_failed",
    403: "subscription_denied",
    404: "resource_not_found",
    429: "rate_limited",
}
STOP_REASONS = {
    "authentication_failed", "rate_limited", "provider_server_error", "network_error",
}
ARCHIVED_REASONS = {
    "disabled", "sportmonks_token_missing", "no_frozen_forecasts_within_48_hours",
    "no_configured_sportmonks_competitions", "no_forecasts_in_configured_sportmonks_competitions",
    "eligible_forecasts_already_checked", "daily_request_budget_exhausted",
    "past_kickoff_not_valid_for_research", "invalid_historical_response",
    "collection_finished_after_kickoff", "genuine_xg_unavailable_subscription_or_coverage",
    "genuine_sportmonks_xg_captured", "request_budget_exhausted_mid_research",
    "provider_access_subscription_or_network_error", "source_error",
    "provider_access_or_subscription", "provider_quota_or_rate_limit",
    "provider_invalid_request", "unclassified_provider_message", "provider_reported_error",
    "discovery_request_budget_exhausted", "invalid_discovery_response",
    "invalid_cached_discovery", "discovery_pagination_incomplete",
    "ambiguous_cross_provider_fixture", "no_unique_cross_provider_fixture_match",
}


def _id(value):
    if type(value) is int:
        return value if value > 0 else None
    if isinstance(value, str) and re.fullmatch(r"[1-9][0-9]{0,19}", value):
        return int(value)
    return None


def _step(status, http_status=None):
    return {"status": status, "http_status": http_status}


def _read_response(get, token, path, params=None):
    try:
        response = get(
            f"{API_ROOT}{path}",
            headers={"Authorization": token, "Accept": "application/json"},
            params=params, timeout=20, allow_redirects=False,
        )
    except requests.RequestException:
        return _step("network_error"), None
    code = response.status_code
    if type(code) is not int or not 100 <= code <= 599:
        return _step("invalid_response"), None
    if code != 200:
        default = "provider_server_error" if code >= 500 else "unexpected_http_status"
        return _step(HTTP_FAILURES.get(code, default), code), None
    try:
        body = response.json()
    except ValueError:
        return _step("invalid_response", code), None
    if not isinstance(body, dict):
        return _step("invalid_response", code), None
    message_class = _safe_message_class(body.get("message"))
    if message_class == "provider_quota_or_rate_limit":
        return _step("rate_limited", code), None
    if message_class in {"provider_access_or_subscription", "provider_invalid_request"}:
        return _step(message_class, code), None
    if body.get("error") or body.get("errors"):
        return _step("provider_reported_error", code), None
    return _step("available", code), body.get("data")


def _fixture_xg_status(fixture):
    fields = (fixture.get("xgfixture"), fixture.get("expected"))
    if any(entries is not None and not isinstance(entries, list) for entries in fields):
        return "invalid_response"
    if not any(fields):
        return "xg_missing"
    try:
        if _xg_pair(fixture) is not None:
            return "available"
    except (AttributeError, TypeError, ValueError, OverflowError):
        return "invalid_response"
    return "xg_pair_unverified"


def _is_team_xg(row):
    if not isinstance(row, dict) or _id(row.get("type_id")) != EXPECTED_GOALS_TYPE:
        return False
    value = row.get("data")
    return bool(_id(row.get("fixture_id")) and _id(row.get("participant_id"))
                and row.get("location") in ("home", "away") and isinstance(value, dict)
                and _xg_number(value.get("value")))


def probe_xg_feed(*, environ=None, request=None, now=None):
    """One read-only call to the documented team xG endpoint; no forecast writes."""
    env = os.environ if environ is None else environ
    token = env.get("SPORTMONKS_API_TOKEN") or env.get("THIRD_FOOTBALL_API_KEY")
    report = {"report_type": "v45_sportmonks_direct_xg_probe_v1",
              "checked_at_utc": utc(now or datetime.now(timezone.utc)).isoformat(),
              "token_present": bool(token), "requests_this_run": 0,
              "team_xg_feed": _step("not_checked"), "xg_access": "unconfirmed",
              "valid_team_xg_rows": 0, "valid_two_team_fixtures": 0}
    if not token:
        report["status"] = "sportmonks_token_missing"
        return report
    report["requests_this_run"] = 1
    step, rows = _read_response(request or requests.get, token, "/expected/fixtures",
                                {"per_page": 50})
    report["team_xg_feed"] = step
    if step["status"] == "available":
        if not isinstance(rows, list):
            step["status"] = "invalid_response"
        else:
            valid = [row for row in rows if _is_team_xg(row)]
            report["valid_team_xg_rows"] = len(valid)
            pairs = {}
            for row in valid:
                fixture = pairs.setdefault(_id(row["fixture_id"]), {})
                side = fixture.setdefault(row["location"], set())
                side.add((_id(row["participant_id"]), float(row["data"]["value"])))
            report["valid_two_team_fixtures"] = sum(
                len(sides.get("home", ())) == 1 and len(sides.get("away", ())) == 1
                and next(iter(sides["home"]))[0] != next(iter(sides["away"]))[0]
                for sides in pairs.values())
            if valid:
                report["xg_access"] = "observed"
            else:
                step["status"] = "xg_not_observed"
    elif step["status"] in ("subscription_denied", "provider_access_or_subscription"):
        report["xg_access"] = "restricted"
    report["status"] = step["status"]
    return report


def probe_sportmonks(*, fixture_id=None, environ=None, request=None, now=None):
    """Check one known fixture with up to four requests and no automatic retries.

    A recent completed fixture in a target league is the best coverage sample.
    Positive xG observations establish access to the observed data. Empty data
    leaves entitlement unresolved unless an independent route reports denial.
    """
    environ = os.environ if environ is None else environ
    requested = fixture_id if fixture_id is not None else environ.get(FIXTURE_ID_ENV)
    fixture_id = _id(requested)
    token = environ.get("SPORTMONKS_API_TOKEN") or environ.get("THIRD_FOOTBALL_API_KEY")
    report = {
        "report_type": "v45_sportmonks_provider_probe_v1",
        "checked_at_utc": utc(now or datetime.now(timezone.utc)).isoformat(),
        "status": "fixture_not_configured" if requested in (None, "") else "invalid_fixture_id",
        "fixture_id": fixture_id,
        "token_present": bool(token),
        "requests_this_run": 0,
        "league_access": _step("not_checked"),
        "fixture_access": _step("not_checked"),
        "fixture_xg": _step("not_checked"),
        "team_xg_feed": _step("not_checked"),
        "xg_access": "unconfirmed",
    }
    if fixture_id is None:
        return report
    if not token:
        report["status"] = "sportmonks_token_missing"
        return report

    def check(field, path, params=None):
        report["requests_this_run"] += 1
        step, data = _read_response(request or requests.get, token, path, params)
        report[field] = step
        return step, data

    leagues, data = check("league_access", "/leagues", {"per_page": 1})
    if leagues["status"] != "available":
        report["status"] = leagues["status"]
        return report
    if not isinstance(data, list) or any(not isinstance(league, dict) or not _id(league.get("id"))
                                         for league in data):
        leagues["status"] = report["status"] = "invalid_response"
        return report
    if not data:
        leagues["status"] = "no_leagues_returned"

    fixture_path = f"/fixtures/{fixture_id}"
    fixture, data = check("fixture_access", fixture_path)
    if fixture["status"] == "available":
        if isinstance(data, dict) and _id(data.get("id")) == fixture_id:
            fixture.update({field: _id(data.get(field))
                            for field in ("league_id", "season_id", "state_id")})
            xg, xg_data = check("fixture_xg", fixture_path, {"include": "participants;xGFixture"})
            if xg["status"] == "available":
                xg["status"] = (_fixture_xg_status(xg_data)
                                if isinstance(xg_data, dict) and _id(xg_data.get("id")) == fixture_id
                                else "invalid_response")
        else:
            fixture["status"] = "invalid_response"

    fixture_xg_status = report["fixture_xg"]["status"]
    if fixture_xg_status == "available":
        report["xg_access"] = "observed"
    elif not STOP_REASONS.intersection({fixture["status"], fixture_xg_status}):
        feed, data = check("team_xg_feed", "/expected/fixtures", {"per_page": 10})
        if feed["status"] == "available":
            if not isinstance(data, list):
                feed["status"] = "invalid_response"
            elif not any(_is_team_xg(row) for row in data):
                feed["status"] = "xg_not_observed"
        if feed["status"] == "available":
            report["xg_access"] = "observed"
        elif {"subscription_denied", "provider_access_or_subscription"}.intersection(
                {fixture_xg_status, feed["status"]}):
            # Some provider denials arrive in a successful HTTP envelope.
            # An independently observed xG route still takes precedence.
            report["xg_access"] = "restricted"
    report["status"] = "checked"
    return report


def _archive_entry(item, counters):
    if not item:
        return None
    try:
        at = utc(item.get("at_utc")).isoformat()
    except (ValueError, TypeError, OverflowError):
        return None
    reason = item.get("reason")
    entry = {"at_utc": at, "reason": reason if isinstance(reason, str)
             and reason in ARCHIVED_REASONS else "unclassified"}
    entry.update(safe_access_failure(item))
    for field in counters:
        value = item.get(field)
        entry[field] = value if type(value) is int and value >= 0 else None
    return entry


def _freshness(entry, clock):
    """Report publication freshness, not an inferred live provider outage."""
    if not entry:
        return {"status": "missing", "age_minutes": None}
    try:
        age = clock - utc(entry["at_utc"])
        if age < timedelta(0):
            return {"status": "future_timestamp", "age_minutes": None}
        return {"status": "stale" if age > timedelta(hours=1) else "fresh",
                "age_minutes": int(age.total_seconds() // 60)}
    except (ValueError, TypeError, KeyError, OverflowError):
        return {"status": "invalid_timestamp", "age_minutes": None}


def fixture_attempt_health(model, *, root=ROOT, now=None):
    """Read the exact original's checkpoint; never schedule or authorize a retry."""
    from v45_sportmonks_evidence import _source_original
    clock = utc(now or datetime.now(timezone.utc))
    root = Path(root)
    result = {"status": "no_matched_original", "last_reason": None,
              "attempts": [], "requests_this_run": 0,
              "subscription_entitlement_verified": False}
    original = _source_original(model, root, clock, allow_near=True)
    if original is None:
        return result
    try:
        fixture = str(original["fixture_id"])
        forecast = original["forecast_id"]
        captured = utc(original["captured_at_utc"])
        kickoff = utc(original["kickoff_utc"])
        if (_id(fixture) is None or not isinstance(forecast,str)
                or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}",forecast)
                or not captured <= clock < kickoff):
            return result
    except (ValueError,TypeError,KeyError,OverflowError):
        return result
    stem = "API-Football_" + fixture + "_" + forecast
    folder = root / "sportmonks_xg" / "attempts"
    invalid = 0
    for phase, suffix in (("initial",""),("refresh","_refresh")):
        path = folder / (stem + suffix + ".json")
        if not path.exists():
            continue
        raw = read(path)
        try:
            at = utc(raw["attempted_at_utc"])
            retry = utc(raw["next_retry_at_utc"])
            count = raw["attempt_count"]
            terminal = raw["terminal"]
            reason = raw["last_reason"]
            if (raw["forecast_id"] != forecast or str(raw["api_football_fixture_id"]) != fixture
                    or not captured <= at <= clock or at >= kickoff or retry < at
                    or type(count) is not int or not 1 <= count <= 5
                    or type(terminal) is not bool):
                raise ValueError("invalid_checkpoint")
            allowed = ARCHIVED_REASONS | {"attempt_reserved","refresh_source_identity_changed",
                "invalid_refresh_packet","insufficient_budget_for_complete_refresh",
                "run_request_budget_exhausted"}
            safe_reason = reason if isinstance(reason,str) and reason in allowed else "unclassified"
            state = ("terminal" if terminal else
                     "window_closed_before_retry" if retry >= kickoff-timedelta(minutes=45)
                     or clock >= kickoff-timedelta(minutes=45) else
                     "cooldown" if retry > clock else "checkpoint_retry_due")
            result["attempts"].append({"phase":phase,"status":state,"last_reason":safe_reason,
                "attempt_count":count,"attempted_at_utc":at.isoformat(),
                "next_retry_at_utc":retry.isoformat(),"terminal":terminal})
        except (TypeError,ValueError,KeyError,AttributeError,OverflowError):
            invalid += 1
    result["invalid_checkpoints"] = invalid
    if result["attempts"]:
        latest = max(result["attempts"],key=lambda row:(row["attempted_at_utc"],row["phase"]))
        result.update(status=latest["status"],last_reason=latest["last_reason"],
                      latest_phase=latest["phase"],next_retry_at_utc=latest["next_retry_at_utc"],
                      attempted_at_utc=latest["attempted_at_utc"])
    else:
        result["status"] = "invalid_checkpoint" if invalid else "no_archived_attempt"
    return result


def archived_health(root=ROOT, now=None):
    """Separate collector heartbeat, provider response and observed xG access."""
    root = Path(root) / "sportmonks_xg"
    clock = utc(now or datetime.now(timezone.utc))
    raw = read(root / "status.json")
    latest = _archive_entry(raw,
                            ("requests_this_run", "daily_requests_used", "daily_request_limit"))
    observation = _archive_entry(read(root / "last_provider_observation.json"),
                                 ("requests_this_run", "matched_future_fixtures",
                                  "matched_historical_xg_fixtures", "captured"))
    success = _successful_xg_observation(raw, clock)
    return {"report_type": "v45_archived_sportmonks_health_v1", "latest_run": latest,
            "last_provider_observation": observation,
            "last_successful_xg_capture": success,
            "collector_freshness": _freshness(latest, clock),
            "provider_observation_freshness": _freshness(observation, clock),
            "subscription_entitlement_verified": False,
            "requests_this_run": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture-id", help="Sportmonks ID of a recent completed fixture")
    parser.add_argument("--feed-only", action="store_true", help="One direct xG access request")
    arguments = parser.parse_args()
    report = probe_xg_feed() if arguments.feed_only else probe_sportmonks(fixture_id=arguments.fixture_id)
    print(json.dumps(report, indent=2))
