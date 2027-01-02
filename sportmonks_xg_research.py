"""Independent, quota-capped historical Sportmonks genuine-xG source capture.

API-Football fixture IDs and Sportmonks fixture/team IDs are never conflated.
We match only a uniquely identified *future* fixture, then use Sportmonks team
IDs for historical matches from that same source. No new subscription is bought,
no production prediction is changed, and results are pre-match append-only.
"""
import json
import math
import os
import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse, parse_qs

import requests

from persist_prematch import load_json, write_json
from source_capture_clock import capture_clock
from sportmonks_xg_validation import validate_packet
from v10_prospective import ROOT as ORIGINAL_ROOT, read_latest, utc
from sportmonks_probability_research import (
    API_ROOT, _get, _kickoff, _name,
)

ROOT = Path("data/sportmonks_xg")
DEFAULT_DAILY_REQUESTS = 4
MAX_DAILY_REQUESTS = 48
MAX_PER_RUN = 8
MAX_FORECASTS_PER_RUN = 1
REFRESH_LEAD = timedelta(hours=18)
XG_MAX_AGE = timedelta(hours=24)
MAX_HISTORY_DAYS = 90
MAX_HISTORY_PER_TEAM = 12
MAX_DISCOVERY_PAGES = 8  # Hard stop on pagination; incomplete scans never certify a match.
DISCOVERY_CACHE_HOURS = 36
MAX_ATTEMPTS_PER_FORECAST = 3
MATCH_POLICY = "fresh-unmatched-recovery-v1"
RETRY_MINUTES = 45
EXPECTED_GOALS_TYPE = 5304  # Sportmonks EXPECTED_GOALS, not xGOT or xPTS.


class RequestBudgetExhausted(Exception):
    pass


def _http_status_category(exc):
    """Redacted HTTP error category, never persist response text or headers."""
    response = getattr(exc, "response", None)
    code = getattr(response, "status_code", None)
    if type(code) is not int:
        return "not_reported"
    if code in (401, 403):
        return "authentication_or_permission"
    if code == 429:
        return "rate_limited"
    if 400 <= code < 500:
        return "other_client_error"
    if 500 <= code < 600:
        return "provider_server_error"
    return "other_http_status"


def safe_access_failure(status):
    """Keep only the request phase and one of two HTTP codes. Older observations lack the code."""
    if status.get("http_status_category") != "authentication_or_permission":
        return {}
    code = status.get("access_http_status")
    stage = status.get("access_stage")
    result = {"http_status_category": "authentication_or_permission"}
    if type(code) is int and code in (401, 403) and stage in ("fixture_discovery", "historical_xg"):
        result.update(access_http_status=code, access_stage=stage)
    return result


def _safe_provider_observation(status):
    """Keep only allowlisted, non-sensitive descriptors after a real request."""
    schema = status.get("fixture_discovery_response_schema")
    schema = schema if isinstance(schema, dict) else {}
    allowed_kinds = ("object", "list", "dict", "str", "int", "bool",
                     "NoneType", "float", "tuple")
    allowed_categories = (
        "absent", "verified_empty_message", "provider_access_or_subscription",
        "provider_quota_or_rate_limit", "provider_invalid_request",
        "unclassified_provider_message")
    classification = schema.get("message_class")
    return {
        "at_utc": status["at_utc"],
        "reason": status["reason"],
        "requests_this_run": status["requests_this_run"],
        "response_shape": {
            "data_kind": schema.get("data_kind") if schema.get("data_kind") in allowed_kinds else "unknown",
            "row_count": schema.get("row_count") if type(schema.get("row_count")) is int else None,
            "pagination_kind": schema.get("pagination_kind") if schema.get("pagination_kind") in allowed_kinds else "unknown",
            "message_class": classification if classification in allowed_categories else "not_recorded",
        },
        "http_status_category": status.get("http_status_category", "not_reported"),
        **safe_access_failure(status),
        "matched_future_fixtures": status["matched_future_fixtures"],
        "matched_historical_xg_fixtures": status["matched_historical_xg_fixtures"],
        "captured": status["captured"],
    }


def _successful_xg_observation(report, now):
    """Recover an actual reported capture, not a subscription entitlement claim."""
    if not isinstance(report, dict):
        return None
    candidates = []
    prior = report.get("last_successful_xg_capture")
    if isinstance(prior, dict):
        candidates.append(prior)
    # Older batch reports can record a genuine first capture even when the
    # second fixture was unmatched. The timestamp is the report observation,
    # not a reconstructed exact provider response time.
    attempts = report.get("batch_attempts")
    attempts = attempts if isinstance(attempts, list) else [report]
    for attempt in attempts:
        if (isinstance(attempt, dict) and attempt.get("captured") == 1
                and attempt.get("reason") == "genuine_sportmonks_xg_captured"):
            candidates.append({
                "reported_at_utc": report.get("at_utc"),
                "fixture_id": attempt.get("selected_forecast_fixture_id"),
                "historical_xg_team_counts": attempt.get("historical_xg_team_counts"),
                "historical_xg_venue_counts": attempt.get("historical_xg_venue_counts"),
                "venue_qualified_both_teams": attempt.get("venue_qualified_both_teams"),
            })
    valid = []
    for candidate in candidates:
        try:
            at = utc(candidate["reported_at_utc"])
            fixture = candidate["fixture_id"]
            counts = candidate["historical_xg_team_counts"]
            venues = candidate["historical_xg_venue_counts"]
            qualified = candidate["venue_qualified_both_teams"]
            if (at > now or not isinstance(fixture, str) or not fixture.isdigit()
                    or not isinstance(counts, dict) or not isinstance(venues, dict)
                    or set(counts) != {"home", "away"} or set(venues) != {"home", "away"}
                    or any(type(counts[k]) is not int or type(venues[k]) is not int
                           or not 0 <= venues[k] <= counts[k] <= 24 for k in counts)
                    or sum(counts.values()) == 0 or type(qualified) is not bool
                    or qualified != (min(counts.values()) >= 6 and min(venues.values()) >= 3)):
                continue
            safe = {"reported_at_utc": at.isoformat(), "fixture_id": fixture,
                    "historical_xg_team_counts": counts, "historical_xg_venue_counts": venues,
                    "venue_qualified_both_teams": qualified}
            valid.append((at, safe))
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
            continue
    return max(valid, key=lambda row: row[0])[1] if valid else None


def eligible_originals(rows, now):
    """Only genuinely frozen v8 forecasts 45 minutes to 48 hours ahead."""
    chosen = {}
    for row in rows.values() if isinstance(rows, dict) else rows:
        try:
            if (row.get("provider") != "API-Football" or
                row.get("model_key") != "v8" or
                not row.get("forecast_id") or not row.get("input_digest") or
                not row.get("home_team") or not row.get("away_team")):
                continue
            target = utc(row["kickoff_utc"])
            frozen = utc(row["captured_at_utc"])
            if not frozen <= now < target or not (
                    timedelta(minutes=45) < target-now <= timedelta(hours=48)):
                continue
            key = str(row["fixture_id"])
            prior = chosen.get(key)
            if prior is None or frozen < utc(prior["captured_at_utc"]):
                chosen[key] = row
        except (KeyError, TypeError, ValueError):
            continue
    return sorted(chosen.values(), key=lambda r: (
        utc(r["kickoff_utc"]), str(r["fixture_id"])))


# Small, reviewed *whole-name* alias groups; never delete junior,
# women's, reserve or geographic qualifiers or use fuzzy edit distances.
_ALIAS_GROUPS = (
    ("coritiba", "coritiba fc", "coritiba foot ball club"),
    ("santos", "santos fc", "santos futebol clube"),
    ("corinthians", "corinthians paulista", "sc corinthians paulista"),
    ("cruzeiro", "cruzeiro ec", "cruzeiro esporte clube"),
    ("sao paulo", "sao paulo fc", "sao paulo futebol clube"),
    ("manchester city", "manchester city fc", "man city"),
    ("athletic club", "athletic club bilbao", "athletic bilbao"),
    ("palmeiras", "sociedade esportiva palmeiras", "se palmeiras"),
    ("fluminense", "fluminense fc", "fluminense football club"),
    ("vasco da gama", "vasco da gama rj", "cr vasco da gama"),
    ("botafogo", "botafogo fr", "botafogo de futebol e regatas"),
    ("ipswich", "ipswich town", "ipswich town fc"),
    # Verified live discovery 2026-11-30: exact opponent and kickoff.
    ("coventry", "coventry city", "coventry city fc"),
    # Both archived Sportmonks discovery scopes matched this exact senior
    # fixture, 19722083, at 2026-12-02T20:15Z (API-Football 1557488).
    ("bournemouth", "afc bournemouth"),
    ("brighton", "brighton & hove albion"),
    ("leeds", "leeds united", "leeds united fc"),
    ("tottenham", "tottenham hotspur", "tottenham hotspur fc"),
    ("nottingham forest", "nottingham forest fc"),
    # Archived completed Sportmonks date and team discovery, 2026-12-01:
    # 19722075 / API-Football 1557495 and 19732516 / 1570555.
    # Exact opponent, senior sides and UTC kickoffs matched in both scopes.
    ("newcastle", "newcastle united"),
    ("barcelona", "fc barcelona"),
    ("atletico madrid", "atlético de madrid"),
    ("ac milan", "milan", "ac milan fc"),
    ("inter", "inter milan", "internazionale", "fc internazionale milano"),
    # Archived complete team/date discovery, 2026-12-03: senior fixtures
    # 19713487 / API-Football 1550218 and 19732602 / 1570473.
    ("as roma", "roma"),
    ("alaves", "deportivo alaves"),
)
_ALIASES = { _name(variant): _name(group[0])
             for group in _ALIAS_GROUPS for variant in group }


def _team_key(value):
    """Case/accent-insensitive *exact* names or expressly reviewed aliases."""
    name = _name(value)
    return _ALIASES.get(name, name)


def _fixture_candidates(forecast, rows):
    target = utc(forecast["kickoff_utc"])
    expected = {side: _team_key(forecast.get(side+"_team"))
                for side in ("home","away")}
    if not all(expected.values()):
        return [], False
    matches = {}
    signatures = {}
    conflicts = set()
    for row in rows:
        if not isinstance(row,dict):
            continue
        at = _kickoff(row)
        if at is None or abs((at-target).total_seconds()) > 300:
            continue
        try:
            fid = int(row["id"])
        except (KeyError,TypeError,ValueError,OverflowError):
            continue
        participants = row.get("participants")
        if not isinstance(participants,list):
            continue
        sides = {}
        for part in participants:
            if not isinstance(part,dict) or not isinstance(part.get("meta"),dict):
                continue
            side = part["meta"].get("location")
            if side not in ("home","away"):
                continue
            name = _team_key(part.get("name"))
            try:
                tid = int(part["id"])
            except (KeyError,ValueError,TypeError,OverflowError):
                continue
            if side in sides and sides[side] != (name,tid):
                sides[side] = None
            elif side not in sides:
                sides[side] = (name,tid)
        if any(sides.get(side) is None for side in ("home","away")):
            continue
        if not all(sides[side][0] for side in ("home","away")):
            continue
        if sides["home"][1] == sides["away"][1]:
            continue
        # Check contradictory observations even when the other observation
        # fails the requested team-name match. Otherwise a correct-looking
        # row could hide a conflicting duplicate with the very same ID.
        signature = (sides["home"], sides["away"])
        if fid in signatures and signatures[fid] != signature:
            conflicts.add(fid)
        signatures.setdefault(fid, signature)
        if any(sides[side][0] != expected[side] for side in ("home","away")):
            continue
        candidate={"fixture_id":fid,
                   "home_team_id":sides["home"][1],
                   "away_team_id":sides["away"][1]}
        matches[fid]=candidate
    # Conflicting unrelated fixtures must not block an otherwise unique
    # identity. Only contradictions involving a matching ID are material.
    conflicts.intersection_update(matches)
    return [row for fid,row in matches.items() if fid not in conflicts],bool(conflicts)


def _matched_future(forecast, rows):
    """Only one unambiguous source fixture, preserving Sportmonks team IDs."""
    matches,conflict=_fixture_candidates(forecast,rows)
    return matches[0] if len(matches)==1 and not conflict else None


def _safe_message_class(message):
    """Only a fixed category leaves this function; never retain provider text."""
    if not isinstance(message, str) or not message.strip():
        return "absent"
    msg = " ".join(message.casefold().split())
    # Order matters: "no data ... subscription denied" is NOT a valid empty page.
    if any(fragment in msg for fragment in (
        "unauthorized", "unauthorised", "not authorized", "not authorised",
        "forbidden", "access denied", "not allowed", "subscription",
        "not subscribed", "your plan", "not included in your plan",
        "missing permission", "invalid token", "invalid api key",
        "authentication failed", "auth failed", "entitlement",
    )):
        return "provider_access_or_subscription"
    if any(fragment in msg for fragment in (
        "rate limit", "too many requests", "quota exceeded",
        "request limit", "credits exhausted",
    )):
        return "provider_quota_or_rate_limit"
    if any(fragment in msg for fragment in (
        "invalid filter", "unsupported filter", "invalid parameter",
        "invalid date", "malformed request", "validation failed",
    )):
        return "provider_invalid_request"
    if any(fragment in msg for fragment in (
        "no results", "no fixtures", "no data found", "no data available",
        "no matches found", "no records found", "nothing found",
    )):
        return "verified_empty_message"
    return "unclassified_provider_message"


def _schema_diagnostic(body):
    """Allowlisted shape descriptors ONLY: no names, credentials, URLs or cursors."""
    if not isinstance(body, dict):
        return {"body_kind":type(body).__name__,"reason":"non_object_response"}
    rows=body.get("data")
    pagination=body.get("pagination")
    pag=pagination if isinstance(pagination,dict) else {}
    return {
        "body_kind":"object",
        "data_kind":type(rows).__name__,
        "row_count":len(rows) if isinstance(rows,list) else None,
        "pagination_kind":type(pagination).__name__,
        "has_more_kind":type(pag.get("has_more")).__name__,
        "next_cursor_present":bool(isinstance(pag.get("next_cursor"),str)
                                   and pag["next_cursor"]),
        "next_page_present":bool(pag.get("next_page")),
        "message_present":isinstance(body.get("message"),str),
        "message_class":_safe_message_class(body.get("message")),
        "error_present":bool(body.get("error") or body.get("errors")),
    }


def _next_page_number(raw, current):
    """Parse only a number from a Sportmonks next_page URL; never follow it."""
    if not isinstance(raw,str) or len(raw)>2048:
        return None
    target=urlparse(raw)
    if target.scheme!="https" or target.hostname!="api.sportmonks.com":
        return None
    try:
        pages=parse_qs(target.query).get("page",[])
        number=int(pages[0]) if len(pages)==1 else None
        if number is not None and number==current+1:
            return number
    except (ValueError,TypeError):
        pass
    return None


def _decode_page(body, current_page):
    """Parse *documented* Sportmonks v3 cursor / legacy page pagination.

    Do not infer completion from a short, nonempty list or silently assume
    that missing pagination means has_more=False.
    """
    diag=_schema_diagnostic(body)
    # A provider rejection is never a successful page, even when the
    # envelope has pagination or nonempty data. Do not spend more calls
    # or accept partial identity evidence from an explicitly denied request.
    if diag.get("message_class") in (
        "provider_access_or_subscription", "provider_quota_or_rate_limit",
        "provider_invalid_request",
    ):
        return None,None,diag["message_class"],diag
    if not isinstance(body,dict) or not isinstance(body.get("data"),list):
        return None,None,"invalid_discovery_response",diag
    rows=body["data"]
    if body.get("error") or body.get("errors"):
        return None,None,"provider_reported_error",diag
    pagination=body.get("pagination")
    if not isinstance(pagination,dict):
        # Sportmonks sometimes documents an explicit "no results" message.
        # This permits only a truly empty page, not a potentially truncated list.
        classification=diag["message_class"]
        if not rows and classification=="verified_empty_message":
            return rows,{"mode":"terminal","more":False},None,diag
        if not rows and classification in (
            "provider_access_or_subscription",
            "provider_quota_or_rate_limit",
            "provider_invalid_request",
            "unclassified_provider_message",
        ):
            return None,None,classification,diag
        return None,None,"invalid_discovery_response",diag
    flag=pagination.get("has_more")
    if flag is not None and type(flag) is not bool:
        return None,None,"invalid_discovery_response",diag
    cursor=pagination.get("next_cursor")
    cursor=cursor if isinstance(cursor,str) and 0<len(cursor)<=2048 else None
    next_page=_next_page_number(pagination.get("next_page"),current_page)
    if flag is False:
        if cursor or next_page:
            return None,None,"invalid_discovery_response",diag
        return rows,{"mode":"terminal","more":False},None,diag
    if flag is None and not (cursor or next_page):
        return None,None,"invalid_discovery_response",diag
    if cursor:
        return rows,{"mode":"cursor","more":True,"cursor":cursor},None,diag
    if next_page is not None:
        return rows,{"mode":"page","more":True,"page":next_page},None,diag
    # Legacy v3 page mode documents has_more=true and page=N+1. Cursor
    # mode should supply next_cursor, so no undocumented token is invented.
    if flag is True:
        return rows,{"mode":"page","more":True,"page":current_page+1},None,diag
    return None,None,"invalid_discovery_response",diag


def _query_pages(forecast, now, root, call, *, recovery=False):
    """Use verified Sportmonks cursor/legacy page modes, bounded and resumable.

    The last page must be observed before confirming unique fixture identity.
    Persist only allowlisted shape diagnostics and cached fixture observations,
    NEVER API credentials, raw next_page URLs or cursors in public status.
    """
    day=utc(forecast["kickoff_utc"]).date().isoformat()
    url=f"{API_ROOT}/fixtures/date/{day}"
    phases=(("team", {"filters":"participantSearch:"+str(forecast["home_team"])}),
            ("date", {}))
    summary={"pages_read":0,"cached_pages_used":0,"scope":None,
             "candidates_seen":0,"response_schema":None}
    for scope,extra in phases:
        fixtures=[]
        marker=hashlib.sha256((day+"|"+scope+"|"+
               extra.get("filters","") + ("|"+MATCH_POLICY if recovery else "")).encode()).hexdigest()[:16]
        folder=Path(root)/"discovery"/day/marker
        cursor=None
        next_page=1
        for count in range(1,MAX_DISCOVERY_PAGES+1):
            # Cursor pagination MUST NOT be mixed with per_page or page.
            request_cursor_hash=(hashlib.sha256(cursor.encode()).hexdigest()
                                 if cursor else None)
            key=folder/("page_"+str(count)+".json")
            prior=load_json(key,{})
            cache_state=prior.get("pagination_state")
            # This project persists discovery caches in a PUBLIC repository.
            # Legacy cached cursor values must not remain in committed files.
            if isinstance(cache_state,dict) and "cursor" in cache_state:
                prior=dict(prior)
                cache_state={k:v for k,v in cache_state.items()
                             if k in ("mode","more","page")}
                prior["pagination_state"]=cache_state
                write_json(key,prior)
            captured=prior.get("fetched_at_utc")
            try:
                fresh=bool(captured and 0 <= (now-utc(captured)).total_seconds()
                           <= DISCOVERY_CACHE_HOURS*3600 and
                           prior.get("request_cursor_sha256")==request_cursor_hash
                           and isinstance(cache_state,dict)
                           # A cursor page cannot be resumed from a public
                           # cache without the opaque token. Refetch that page
                           # to obtain the token only in process memory.
                           and cache_state.get("mode")!="cursor")
            except (ValueError,TypeError):
                fresh=False
            if fresh:
                rows=prior["data"]
                state=prior["pagination_state"]
                diag=prior.get("schema")
                summary["cached_pages_used"]+=1
            else:
                params={"include":"participants",**extra}
                if cursor is not None:
                    params["cursor"]=cursor
                else:
                    params.update({"per_page":50,"page":next_page})
                try:
                    response=call(url,params)
                except RequestBudgetExhausted:
                    return None,"discovery_request_budget_exhausted",summary
                rows,state,error,diag=_decode_page(response,next_page)
                summary["response_schema"]=diag
                summary["scope"]=scope
                if error:
                    return None,error,summary
                # Discovery caches are committed to a PUBLIC repository.
                # Retain the cursor only in memory within this workflow run;
                # persist safe state and an irreversible request cursor hash.
                safe_state={k:v for k,v in state.items()
                            if k in ("mode","more","page")}
                write_json(key,{"fetched_at_utc":now.isoformat(),
                                "request_cursor_sha256":request_cursor_hash,
                                "data":rows,"pagination_state":safe_state,
                                "schema":diag,"scope":scope})
            if not isinstance(rows,list) or not isinstance(state,dict):
                return None,"invalid_cached_discovery",summary
            summary["response_schema"]=diag
            summary["pages_read"]+=1
            summary["scope"]=scope
            fixtures.extend(rows)
            if not state.get("more"):
                matches,conflict=_fixture_candidates(forecast,fixtures)
                summary["candidates_seen"]=len(matches)
                if conflict or len(matches)>1:
                    return None,"ambiguous_cross_provider_fixture",summary
                if len(matches)==1:
                    return matches[0],"source_identity_matched",summary
                break
            if state.get("mode")=="cursor":
                cursor=state.get("cursor")
                if not isinstance(cursor,str) or not cursor:
                    return None,"invalid_cached_discovery",summary
            elif state.get("mode")=="page":
                cursor=None
                try:
                    following=int(state["page"])
                except (ValueError,KeyError,TypeError):
                    return None,"invalid_cached_discovery",summary
                if following<=next_page:
                    return None,"invalid_cached_discovery",summary
                next_page=following
            else:
                return None,"invalid_cached_discovery",summary
        else:
            return None,"discovery_pagination_incomplete",summary
    return None,"no_unique_cross_provider_fixture_match",summary


def _xg_pair(item):
    """Accept only unambiguous 5304 xG for both Sportmonks team IDs."""
    try:
        fid = str(int(item["id"]))
    except (KeyError, TypeError, ValueError):
        return None
    participants = {}
    for part in item.get("participants") or []:
        location = (part.get("meta") or {}).get("location")
        if location not in ("home", "away") or location in participants:
            return None
        try:
            participants[location] = str(int(part["id"]))
        except (KeyError, ValueError, TypeError):
            return None
    if len(participants) != 2 or participants["home"] == participants["away"]:
        return None
    entries = item.get("xgfixture") or item.get("expected") or []
    found = {}
    for entry in entries:
        if not isinstance(entry, dict) or str(entry.get("type_id")) != str(EXPECTED_GOALS_TYPE):
            continue
        if str(entry.get("fixture_id", fid)) != fid:
            return None
        side = entry.get("location")
        tid = str(entry.get("participant_id", ""))
        if side not in participants or participants[side] != tid or side in found:
            return None
        value = (entry.get("data") or {}).get("value")
        if isinstance(value, bool):
            return None
        try:
            number = float(value)
        except (ValueError, TypeError):
            return None
        if not math.isfinite(number) or number < 0 or number > 15:
            return None
        found[side] = number
    if set(found) != {"home", "away"}:
        return None
    return {"home_xg": found["home"], "away_xg": found["away"],
            "home_team_id": participants["home"],
            "away_team_id": participants["away"]}


def parse_history(items, team_id, as_of, target_kickoff, *, venue_side=None):
    """Keep only pre-cutoff, completed 90-minute historical genuine xG pairs."""
    found = {}
    team_id = str(team_id)
    for item in items:
        if not isinstance(item, dict):
            continue
        at = _kickoff(item)
        if (at is None or at+timedelta(hours=3) > as_of or
                at >= target_kickoff):
            continue
        try:
            # Sportmonks state 5 = FT (regular time), exclude abandoned/AET.
            if int(item.get("state_id", (item.get("state") or {}).get("id", -1))) != 5:
                continue
        except (ValueError, TypeError):
            continue
        pair = _xg_pair(item)
        if pair is None or team_id not in (pair["home_team_id"],
                                          pair["away_team_id"]):
            continue
        source_fixture_id = str(item["id"])
        result = {
            "sportmonks_fixture_id": source_fixture_id,
            "kickoff_utc": at.isoformat(), "source": "Sportmonks",
            "type_id": EXPECTED_GOALS_TYPE,
            "home_team_id": pair["home_team_id"],
            "away_team_id": pair["away_team_id"],
            "home_xg": pair["home_xg"], "away_xg": pair["away_xg"],
            "available_before_target_kickoff": True,
        }
        previous = found.get(source_fixture_id)
        if previous is not None and previous != result:
            found[source_fixture_id] = None
        elif source_fixture_id not in found:
            found[source_fixture_id] = result
    valid = [r for r in found.values() if r is not None]
    # Apply the existing V45 admissible xG range and venue sampling
    # BEFORE truncating the provider history. An older genuine venue row
    # must not be discarded by twelve newer opposite-venue observations.
    if venue_side is not None:
        if venue_side not in ("home", "away"):
            raise ValueError("unsupported_venue_side")
        return _venue_sample(valid, team_id, venue_side)
    return sorted(valid, key=lambda r:(r["kickoff_utc"],
                 r["sportmonks_fixture_id"]), reverse=True)[:MAX_HISTORY_PER_TEAM]


def _venue_sample(rows, team_id, side):
    unique, conflicts = {}, set()
    for row in rows:
        fid = row["sportmonks_fixture_id"]
        if fid in unique and unique[fid] != row:
            conflicts.add(fid)
        unique.setdefault(fid, row)
    ordered = sorted((row for fid, row in unique.items()
                      if fid not in conflicts
                      and 0 <= row["home_xg"] <= 8 and 0 <= row["away_xg"] <= 8),
                     key=lambda r:(r["kickoff_utc"], r["sportmonks_fixture_id"]), reverse=True)
    venue = [r for r in ordered if str(r[side+"_team_id"]) == str(team_id)
             and 0 <= r["home_xg"] <= 8 and 0 <= r["away_xg"] <= 8][:3]
    selected = {r["sportmonks_fixture_id"] for r in venue}
    sample = venue + [r for r in ordered if r["sportmonks_fixture_id"] not in selected][:MAX_HISTORY_PER_TEAM-len(venue)]
    return sorted(sample,key=lambda r:(r["kickoff_utc"],r["sportmonks_fixture_id"]),reverse=True)


def _historical_pages(url, call, diagnostics, *, max_pages=2):
    """Read bounded historical pages, retaining only safe shape diagnostics.

    A partial history is usable only as an explicitly incomplete sample;
    downstream validation still requires genuine completed match observations.
    """
    rows = []
    page = 1
    cursor = None
    for _ in range(max(0, min(2, max_pages))):
        params = {"include":"participants;state;xGFixture", "order":"desc"}
        if cursor is None:
            params.update({"per_page":50,"page":page})
        else:
            params["cursor"] = cursor
        payload = call(url, params)
        diag = _schema_diagnostic(payload)
        diagnostics.append(diag)
        if diag.get("message_class") in ("provider_access_or_subscription",
                                        "provider_quota_or_rate_limit","provider_invalid_request"):
            return None, diag["message_class"]
        if not isinstance(payload,dict) or not isinstance(payload.get("data"),list):
            return None, "invalid_historical_response"
        if diag["error_present"]:
            return None, "provider_reported_error"
        rows.extend(payload["data"])
        if "pagination" not in payload:
            return rows, "pagination_not_reported"
        _, state, error, _ = _decode_page(payload, page)
        if error:
            return None, "invalid_historical_response"
        if not state["more"]:
            return rows, "complete"
        if state["mode"] == "cursor":
            cursor = state["cursor"]
        elif state["mode"] == "page":
            cursor = None
            page = state["page"]
        else:
            return None, "invalid_historical_response"
    return rows, "bounded_partial"


def prioritize_daily_legs(candidates, original_root, now):
    """Prioritize eligible daily pair legs, without expanding subscription scope.

    Read only frozen originals, verify exact fixture/kickoff identity, and do
    not select a replacement pair or access an additional provider endpoint.
    """
    from zoneinfo import ZoneInfo
    daily = set()
    for path in sorted((Path(original_root)/"doubles").glob("*.json")):
        try:
            packet = json.loads(path.read_text(encoding="utf-8"))
            if (packet.get("mode") != "prospective" or
                    packet.get("status") != "frozen_pre_kickoff" or
                    packet.get("sydney_date") != path.stem):
                continue
            legs = [packet[side] for side in ("first", "second")]
            times = [utc(leg["kickoff_utc"]) for leg in legs]
            captured = utc(packet["captured_at_utc"])
            if (not captured <= now < min(times) or
                    any(t.astimezone(ZoneInfo("Australia/Sydney")).date().isoformat()
                        != path.stem for t in times) or
                    any(leg.get("provider") != "API-Football" for leg in legs) or
                    str(legs[0]["fixture_id"]) == str(legs[1]["fixture_id"])):
                continue
            daily.update((leg["provider"], str(leg["fixture_id"]), kickoff,
                          str(leg["home_team_id"]), str(leg["away_team_id"]))
                         for leg,kickoff in zip(legs,times))
        except (OSError,ValueError,TypeError,KeyError,AttributeError,OverflowError):
            continue
    # V45's first preview is write-once, while the status preview can
    # be newer. Both are scheduling hints only, not forecast approval.
    # Prefer the latest valid preview per Sydney day, and only before
    # the official decision window. Never expand the configured leagues.
    previews = {}
    folder = Path(original_root).parent/"v45_daily_selection"
    packets = []
    for path in sorted((folder/"first_previews").glob("*.json")):
        try:
            packets.append((path.stem,json.loads(path.read_text(encoding="utf-8"))))
        except (OSError,ValueError):
            continue
    try:
        report = json.loads((folder/"status.json").read_text(encoding="utf-8"))
        packets.extend((day,summary.get("preview")) for day,summary in report["scan"]["days"].items())
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        pass
    for day,packet in packets:
        try:
            if not isinstance(packet,dict):
                continue
            body={k:v for k,v in packet.items() if k!="preview_sha256"}
            checksum=hashlib.sha256(json.dumps(body,sort_keys=True,separators=(",",":"),
                                               allow_nan=False).encode()).hexdigest()
            legs=packet["fixtures"]
            stamp=utc(packet["observed_at_utc"])
            times=[utc(leg["kickoff_utc"]) for leg in legs]
            if (packet.get("preview_sha256")!=checksum or packet.get("sydney_date")!=day
                    or packet.get("status")!="provisional_preview"
                    or packet.get("official_frozen") is not False
                    or packet.get("research_only") is not True
                    or len(legs)!=2 or not stamp<=now<min(times)
                    or now-stamp>timedelta(hours=12)
                    or any(t.astimezone(ZoneInfo("Australia/Sydney")).date().isoformat()!=day for t in times)
                    or any(leg.get("provider")!="API-Football" for leg in legs)
                    or len({str(leg["fixture_id"]) for leg in legs})!=2
                    or len({str(leg[k]) for leg in legs for k in ("home_team_id","away_team_id")})!=4
                    or (folder/"sets"/(day+".json")).exists()):
                continue
            keys={(leg["provider"],str(leg["fixture_id"]),kickoff,
                   str(leg["home_team_id"]),str(leg["away_team_id"]))
                  for leg,kickoff in zip(legs,times)}
            if day not in previews or stamp>previews[day][0]:
                previews[day]=(stamp,keys)
        except (OSError,ValueError,TypeError,KeyError,AttributeError,OverflowError):
            continue
    for _,keys in previews.values():
        daily.update(keys)

    def priority(row):
        try:
            key = (row["provider"],str(row["fixture_id"]),utc(row["kickoff_utc"]),
                   str(row["home_team_id"]),str(row["away_team_id"]))
            return key in daily
        except (ValueError,TypeError,KeyError):
            return False
    prioritized = [row for row in candidates if priority(row)]
    other = [row for row in candidates if not priority(row)]
    return prioritized+other, len(prioritized)


def _refresh_candidate(path, attempt, forecast, now):
    """One fresh observation for incomplete or expiring historical xG."""
    if attempt.exists():
        return None
    try:
        packet = json.loads(path.read_text(encoding="utf-8"))
        kickoff = utc(forecast["kickoff_utc"])
        captured = utc(packet["captured_at_utc"])
        if (not timedelta(minutes=45) < kickoff - now <= REFRESH_LEAD
                or now - captured < timedelta(minutes=RETRY_MINUTES)
                or not validate_packet(packet, [forecast])["valid"]):
            return None
        # Recompute venue coverage from actual rows, including older receipts
        # without venue count metadata. Do not trust a summary flag.
        for side in ("home", "away"):
            team = str(packet["sportmonks_"+side+"_team_id"])
            rows = [r for r in packet["historical_xg"]
                    if team in (str(r["home_team_id"]), str(r["away_team_id"]))
                    and 0 <= r["home_xg"] <= 8 and 0 <= r["away_xg"] <= 8]
            venue = sum(str(r[side+"_team_id"]) == team for r in rows)
            if len(rows) < 6 or venue < 3:
                return packet
        return packet if kickoff - captured > XG_MAX_AGE else None
    except (OSError, ValueError, TypeError, KeyError, AttributeError, ArithmeticError):
        return None


def prioritize_expiring_xg(candidates, root, now, daily_count=0):
    """Schedule valid, due xG renewals before new discovery within each tier.

    Keep frozen daily legs first, original order otherwise, and all existing
    request limits and one-shot refresh checks. No external calls here.
    """
    root = Path(root)
    def urgent(item):
        stem = "API-Football_"+str(item["fixture_id"])+"_"+str(item["forecast_id"])
        path = root/"forecasts"/(stem+".json")
        attempt = root/"attempts"/(stem+"_refresh.json")
        if not path.is_file() or (root/"refreshes"/path.name).exists():
            return False
        packet = _refresh_candidate(path, attempt, item, now)
        if packet is None:
            return False
        try:
            # Preserve xG through the earliest V45 decision window.
            return utc(packet["captured_at_utc"])+XG_MAX_AGE <= (
                utc(item["kickoff_utc"])-timedelta(hours=2))
        except (ValueError, TypeError, KeyError, ArithmeticError):
            return False

    prioritized = []
    count = 0
    for group in (candidates[:daily_count], candidates[daily_count:]):
        due, other = [], []
        for item in group:
            (due if urgent(item) else other).append(item)
        prioritized.extend(due+other)
        count += len(due)
    return prioritized, count


def _valid_request_outcome(reservation, outcome, *, now):
    """A filename alone is not proof of a completed provider request."""
    try:
        reserved = json.loads(reservation.read_text(encoding="utf-8"))
        receipt = json.loads(outcome.read_text(encoding="utf-8"))
        if not isinstance(reserved, dict) or not isinstance(receipt, dict):
            return False
        if receipt.get("reservation") != reservation.name:
            return False
        start = utc(reserved["reserved_at_utc"])
        end = utc(receipt["completed_at_utc"])
        if not start <= end <= now:
            return False
        kind = receipt.get("outcome")
        fields = {"reservation", "completed_at_utc", "outcome"}
        if kind == "response_received":
            return (set(receipt) == fields | {"response_schema"}
                    and isinstance(receipt["response_schema"], dict)
                    and isinstance(receipt["response_schema"].get("body_kind"), str))
        if kind == "request_exception":
            return (set(receipt) == fields | {"http_status_category"}
                    and receipt["http_status_category"] in {
                        "not_reported", "authentication_or_permission", "rate_limited",
                        "other_client_error", "provider_server_error", "other_http_status"})
        return kind == "request_or_decode_error" and set(receipt) == fields
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError):
        return False


def capture(*, now=None, environ=None, root=ROOT, original_root=ORIGINAL_ROOT,
            request=None, clock=None, originals=None,
            daily_limit=None, max_per_run=MAX_PER_RUN):
    """One immutable multi-provider xG research packet with bounded requests.

    The bound is for Sportmonks calls. We do not make API-Football HTTP calls.
    """
    started, observed = capture_clock(now, clock)
    env = os.environ if environ is None else environ
    root = Path(root)
    token = env.get("SPORTMONKS_API_TOKEN") or env.get("THIRD_FOOTBALL_API_KEY")
    active = str(env.get("SPORTMONKS_XG_ENABLED", "")).lower() == "true"
    if daily_limit is None:
        try:
            daily_limit = int(env.get("SPORTMONKS_XG_DAILY_REQUESTS") or
                              DEFAULT_DAILY_REQUESTS)
        except (TypeError, ValueError):
            daily_limit = DEFAULT_DAILY_REQUESTS
    daily_limit = max(0, min(MAX_DAILY_REQUESTS, int(daily_limit)))
    day_path = root/"requests"/started.date().isoformat()
    used = len(list(day_path.glob("*.json")))
    receipt_path = root/"request_outcomes"/started.date().isoformat()
    previous_report = load_json(root/"status.json", {})
    status = {
        "at_utc": started.isoformat(), "enabled": active,
        "token_present": bool(token), "provider": "Sportmonks",
        "scope": "independent_historical_xg_shadow_only",
        "daily_request_limit": daily_limit, "daily_requests_used": used,
        "requests_this_run": 0, "eligible_frozen_forecasts": 0,
        "matched_future_fixtures": 0, "matched_historical_xg_fixtures": 0,
        "captured": 0, "reason": "", "subscription_confirmed": False,
        "no_production_model_changes": True,
        "fixture_discovery_pages":0, "fixture_discovery_cached_pages":0,
        "fixture_discovery_scope":None,"attempt_number":0,
    }
    attempt_path=None
    attempt_number=0
    recovery=False
    refresh_packet=None

    def finish(reason):
        status["reason"] = reason
        status["daily_requests_used"] = used
        reservations = {p.name for p in day_path.glob("*.json")}
        outcomes = {p.name for p in receipt_path.glob("*.json")}
        checked_at = observed()
        valid = {name for name in reservations & outcomes
                 if _valid_request_outcome(day_path/name, receipt_path/name, now=checked_at)}
        status["request_receipts"] = {
            "reserved": len(reservations),
            "outcome_recorded": len(valid),
            "outcome_unknown": len(reservations - valid),
        }
        status["invalid_request_outcomes"] = len(outcomes - valid)
        if attempt_path is not None:
            delay=(24*60 if reason in (
                "provider_access_subscription_or_network_error",
                "provider_access_or_subscription", "provider_quota_or_rate_limit",
                "provider_invalid_request", "provider_reported_error",
                "source_error", "invalid_discovery_response")
                   else RETRY_MINUTES)
            terminal=(reason=="genuine_sportmonks_xg_captured" or
                      reason=="ambiguous_cross_provider_fixture" or
                      reason=="past_kickoff_not_valid_for_research" or
                      refresh_packet is not None or
                      attempt_number>=MAX_ATTEMPTS_PER_FORECAST)
            write_json(attempt_path, {
                "forecast_id":forecast["forecast_id"],
                "api_football_fixture_id":str(forecast["fixture_id"]),
                "attempted_at_utc":started.isoformat(),
                "attempt_count":attempt_number,
                "last_reason":reason,
                "match_policy":MATCH_POLICY,
                "next_retry_at_utc":(
                    started+timedelta(minutes=delay)).isoformat(),
                "terminal":terminal,
            })
        # Keep the most recent ACTUAL provider-request diagnosis even when
        # 15-minute no-call jobs overwrite current-run status with quota/idle.
        # Never persist provider response text, URLs, headers, tokens or cursors.
        if status["requests_this_run"] > 0:
            observation = _safe_provider_observation(status)
            write_json(root/"last_provider_observation.json", observation)
        else:
            observation = load_json(root/"last_provider_observation.json", {})
        status["last_provider_observation"] = observation or None
        status["last_successful_xg_capture"] = _successful_xg_observation(
            {**status, "last_successful_xg_capture": _successful_xg_observation(previous_report, checked_at)},
            checked_at)
        status["subscription_entitlement_verified"] = False  # Not a plan metadata query.
        write_json(root/"status.json", status)
        return status

    if not active:
        return finish("disabled")
    if not token:
        return finish("sportmonks_token_missing")
    candidates = eligible_originals(originals if originals is not None
                                    else read_latest(original_root), started)
    status["eligible_frozen_forecasts"] = len(candidates)
    from collections import Counter
    status["eligible_by_competition"] = dict(sorted(Counter(str(r.get("competition") or "unknown").upper() for r in candidates).items()))
    if not candidates:
        return finish("no_frozen_forecasts_within_48_hours")
    # Scope the limited subscription before spending any request budget.
    # Use local API-Football competition codes, not Sportmonks numeric IDs.
    configured = env.get("SPORTMONKS_XG_COMPETITIONS", "")
    if configured:
        allowed = {code.strip().upper() for code in configured.split(",") if code.strip()}
        if not allowed:
            return finish("no_configured_sportmonks_competitions")
        candidates = [row for row in candidates
                      if str(row.get("competition", "")).upper() in allowed]
        status["subscription_competitions"] = sorted(allowed)
        status["subscription_eligible_forecasts"] = len(candidates)
        status["outside_configured_scope_by_competition"] = {code:n for code,n in status["eligible_by_competition"].items() if code not in allowed}
        status["outside_configured_scope_forecasts"] = sum(status["outside_configured_scope_by_competition"].values())
        if not candidates:
            return finish("no_forecasts_in_configured_sportmonks_competitions")
    candidates, daily_count = prioritize_daily_legs(candidates, original_root, started)
    status["eligible_daily_pair_legs"] = daily_count
    candidates, expiring_count = prioritize_expiring_xg(candidates, root, started, daily_count)
    status["expiring_xg_refresh_candidates"] = expiring_count
    selected = None
    for item in candidates:
        path = root/"forecasts"/(
            "API-Football_"+str(item["fixture_id"])+"_"+str(item["forecast_id"])+".json")
        attempt = root/"attempts"/(
            "API-Football_"+str(item["fixture_id"])+"_"+str(item["forecast_id"])+".json")
        if path.exists():
            refreshed = root/"refreshes"/path.name
            refresh_attempt = root/"attempts"/(path.stem+"_refresh.json")
            if refreshed.exists():
                continue
            old_packet = _refresh_candidate(path, refresh_attempt, item, started)
            if old_packet is not None:
                selected = (item, refreshed, refresh_attempt, 0)
                refresh_packet = old_packet
                recovery = True
                break
            continue
        previous=load_json(attempt,{})
        try:
            count=int(previous.get("attempt_count",1)) if previous else 0
            retry_at=previous.get("next_retry_at_utc") or (
                (utc(previous["attempted_at_utc"])+
                 timedelta(minutes=RETRY_MINUTES)).isoformat()
                if previous.get("attempted_at_utc") else None)
            ready=retry_at is None or utc(retry_at)<=started
        except (TypeError,ValueError,KeyError):
            # Corrupt checkpoints never authorize unbounded retry traffic.
            continue
        # One fresh, quota-bound recheck of legacy terminal no-match records.
        # Never reopen ambiguity, successful packets, access errors or new attempts.
        legacy_recovery = (previous.get("terminal") is True and
            count == MAX_ATTEMPTS_PER_FORECAST and ready and
            previous.get("last_reason") == "no_unique_cross_provider_fixture_match" and
            "match_policy" not in previous)
        # Reopen only the exact original for which the archived Sportmonks
        # discovery demonstrated the newly reviewed Coventry alias. One
        # additional attempt, never a general retry reset.
        reviewed_alias_recovery = (
            previous.get("terminal") is True and
            count == MAX_ATTEMPTS_PER_FORECAST + 1 and ready and
            previous.get("last_reason") == "no_unique_cross_provider_fixture_match" and
            previous.get("match_policy") == MATCH_POLICY and
            str(item.get("fixture_id")) == "1557491" and
            item.get("forecast_id") == "a61b4ec5d6705741b68c6c78c7a7936885cbbe72fc89625c61b95bab3109aae6" and
            _team_key(item.get("home_team")) == "coventry" and
            _team_key(item.get("away_team")) == "ipswich")
        # Exactly one retry for the archived Bologna/Roma terminal mismatch;
        # the Alaves original is still on its ordinary bounded retry path.
        roma_alias_recovery = (
            previous.get("terminal") is True and
            count == MAX_ATTEMPTS_PER_FORECAST and ready and
            previous.get("last_reason") == "no_unique_cross_provider_fixture_match" and
            previous.get("match_policy") == MATCH_POLICY and
            str(item.get("fixture_id")) == "1550218" and
            item.get("forecast_id") == "51853663a6591446854fcd36e43201997e303ff7e330a86acb87eeed5979da7d" and
            _team_key(item.get("home_team")) == "bologna" and
            _team_key(item.get("away_team")) == "as roma")
        if (legacy_recovery or reviewed_alias_recovery or roma_alias_recovery or not previous or (not previous.get("terminal") and
            count<MAX_ATTEMPTS_PER_FORECAST and ready)):
            selected = (item, path, attempt, count)
            recovery = legacy_recovery or reviewed_alias_recovery or roma_alias_recovery
            break
    if selected is None:
        return finish("eligible_forecasts_already_checked")
    if used >= daily_limit or used >= MAX_DAILY_REQUESTS:
        return finish("daily_request_budget_exhausted")
    # A refresh is a one-shot opportunity and needs two team-history calls
    # even when discovery is cached. Do not reserve it if the remaining
    # capacity cannot possibly complete both legs of the source request.
    per_run = min(MAX_PER_RUN, max(0, int(max_per_run)))
    available = min(per_run, daily_limit - used)
    if available <= 0:
        return finish("run_request_budget_exhausted")
    if refresh_packet is not None and available < 2:
        return finish("insufficient_budget_for_complete_refresh")
    forecast, destination, attempt_path, previous_attempts = selected
    attempt_number=previous_attempts+1
    status["attempt_number"]=attempt_number
    status["legacy_unmatched_recovery"]=recovery and refresh_packet is None
    status["fresh_xg_refresh"]=refresh_packet is not None
    status["selected_forecast_fixture_id"]=str(forecast["fixture_id"])

    def call(url, params):
        nonlocal used
        reserved_at = observed()
        if reserved_at.date() != started.date():
            status["request_budget_day_changed"] = True
            raise RequestBudgetExhausted
        if used >= daily_limit or status["requests_this_run"] >= per_run:
            raise RequestBudgetExhausted
        # A call reservation survives failed requests and scheduled reruns.
        day_path.mkdir(parents=True, exist_ok=True)
        marker = day_path/(f"{used:03d}_sportmonks.json")
        with marker.open("x", encoding="utf-8") as output:
            output.write(json.dumps({"reserved_at_utc":reserved_at.isoformat(),
                                     "endpoint":url.replace(API_ROOT, "")})+"\n")
        used += 1
        status["requests_this_run"] += 1
        # The quota reservation is immutable. Record the outcome separately;
        # a crash or receipt-write failure remains an unknown reservation.
        receipt = {"reservation": marker.name}
        try:
            body = _get(token, url, params=params, request=request)
            receipt.update(outcome="response_received",
                           response_schema=_schema_diagnostic(body))
            return body
        except requests.RequestException as exc:
            # The immutable outcome format and daily reservation accounting stay unchanged.
            # A discovery response does not demonstrate access to the separate xG include.
            category = _http_status_category(exc)
            if category == "authentication_or_permission":
                status["access_http_status"] = exc.response.status_code
                status["access_stage"] = ("historical_xg" if "xGFixture" in params.get("include", "").split(";")
                                          else "fixture_discovery")
            receipt.update(outcome="request_exception", http_status_category=category)
            raise
        except Exception:
            receipt.update(outcome="request_or_decode_error")
            raise
        finally:
            try:
                receipt["completed_at_utc"] = observed().isoformat()
                receipt_path.mkdir(parents=True, exist_ok=True)
                with (receipt_path/marker.name).open("x", encoding="utf-8") as output:
                    output.write(json.dumps(receipt, sort_keys=True)+"\n")
            except OSError:
                # Never retry a provider call because recording it failed.
                status["request_receipt_write_failed"] = True

    # Reservation persists across workflow runs, including failed requests.
    # A prior run's marker is compatible with the new bounded retry counter.
    write_json(attempt_path, {
        "forecast_id":forecast["forecast_id"],
        "api_football_fixture_id":str(forecast["fixture_id"]),
        "attempted_at_utc":started.isoformat(),
        "attempt_count":attempt_number,
        "last_reason":"attempt_reserved",
        "match_policy":MATCH_POLICY,
        "next_retry_at_utc":(
            started+timedelta(minutes=RETRY_MINUTES)).isoformat(),
        "terminal":refresh_packet is not None or attempt_number>=MAX_ATTEMPTS_PER_FORECAST,
    })
    try:
        match,discovery_reason,discovery_meta=_query_pages(
            forecast,started,root,call,recovery=recovery)
        status["fixture_discovery_pages"]=discovery_meta["pages_read"]
        status["fixture_discovery_cached_pages"]=discovery_meta[
            "cached_pages_used"]
        status["fixture_discovery_scope"]=discovery_meta["scope"]
        status["fixture_discovery_candidates"]=discovery_meta[
            "candidates_seen"]
        # Safe schema-only metadata: do not write response bodies, cursors,
        # raw URLs, provider messages, fixture names or API credentials.
        status["fixture_discovery_response_schema"]=discovery_meta.get(
            "response_schema")
        if match is None:
            return finish(discovery_reason)
        if refresh_packet is not None and any(
                str(match[key]) != str(refresh_packet["sportmonks_"+key])
                for key in ("fixture_id", "home_team_id", "away_team_id")):
            return finish("refresh_source_identity_changed")
        status["matched_future_fixtures"] = 1
        cutoff = observed()
        if cutoff >= utc(forecast["kickoff_utc"]):
            return finish("past_kickoff_not_valid_for_research")
        since=(cutoff-timedelta(days=MAX_HISTORY_DAYS)).date().isoformat()
        until=(cutoff-timedelta(days=1)).date().isoformat()
        evidence = {}
        status["history_response_shapes"] = {}
        status["history_page_status"] = {}
        for side in ("home", "away"):
            tid = match[side+"_team_id"]
            shapes = status["history_response_shapes"][side] = []
            items, page_status = _historical_pages(
                f"{API_ROOT}/fixtures/between/{since}/{until}/{tid}", call, shapes)
            status["history_page_status"][side] = page_status
            if items is None:
                return finish(page_status)
            evidence[side]=parse_history(items,tid,observed(),
                                         utc(forecast["kickoff_utc"]),venue_side=side)
        # A repeated 90-day query can return exactly the same deficient
        # sample. On a one-shot refresh only, search one older page for
        # each deficient side using remaining existing request capacity.
        if refresh_packet is not None:
            status["extended_history"] = {}
            for side in ("home", "away"):
                tid = str(match[side+"_team_id"])
                rows = [r for r in evidence[side]
                        if 0 <= r["home_xg"] <= 8 and 0 <= r["away_xg"] <= 8]
                venue = sum(str(r[side+"_team_id"]) == tid for r in rows)
                if len(rows) >= 6 and venue >= 3:
                    continue
                if used >= daily_limit or status["requests_this_run"] >= per_run:
                    status["extended_history"][side] = "budget_unavailable"
                    continue
                older_since=(cutoff-timedelta(days=2*MAX_HISTORY_DAYS)).date().isoformat()
                older_until=(cutoff-timedelta(days=MAX_HISTORY_DAYS+1)).date().isoformat()
                shapes = []
                older, older_status = _historical_pages(
                    f"{API_ROOT}/fixtures/between/{older_since}/{older_until}/{tid}",
                    call, shapes, max_pages=1)
                status["extended_history"][side] = older_status
                if older is None:
                    # Stop additional requests on provider rejection. The
                    # original packet is immutable and remains available.
                    break
                extra = parse_history(older, tid, observed(), utc(forecast["kickoff_utc"]),
                                      venue_side=side)
                # Choose up to twelve real recent rows, preserving at least
                # three venue rows if available rather than dropping them
                # when the newest twelve are venue-imbalanced.
                evidence[side] = _venue_sample(evidence[side]+extra, tid, side)
        finished=observed()
        if finished >= utc(forecast["kickoff_utc"]):
            return finish("collection_finished_after_kickoff")
        # A shared head-to-head may appear in both provider queries. Never
        # overwrite conflicting observations or count the same match twice.
        merged = {}
        conflicts = set()
        for side in ("home", "away"):
            for row in evidence[side]:
                fid = row["sportmonks_fixture_id"]
                if fid in merged and merged[fid] != row:
                    conflicts.add(fid)
                merged.setdefault(fid, row)
        for fid in conflicts:
            merged.pop(fid, None)
        counts = {}
        venues = {}
        for side in ("home", "away"):
            tid = str(match[side+"_team_id"])
            counts[side] = sum(tid in (r["home_team_id"], r["away_team_id"])
                               for r in merged.values())
            venues[side] = sum(tid == r[side+"_team_id"] for r in merged.values())
        status["historical_xg_team_counts"] = counts
        status["historical_xg_venue_counts"] = venues
        status["venue_qualified_both_teams"] = min(counts.values()) >= 6 and min(venues.values()) >= 3
        status["conflicting_historical_fixtures_excluded"] = len(conflicts)
        status["matched_historical_xg_fixtures"] = len(merged)
        if not merged:
            return finish("genuine_xg_unavailable_subscription_or_coverage")
        status["subscription_confirmed"] = True  # Valid xG, not a plan entitlement query.
        record={
            "schema": 1, "provider": "Sportmonks", "research_only": True,
            "forecast_provider": "API-Football",
            "source_forecast_id":forecast["forecast_id"],
            "source_input_digest":forecast["input_digest"],
            "api_football_fixture_id":str(forecast["fixture_id"]),
            "sportmonks_fixture_id":str(match["fixture_id"]),
            "sportmonks_home_team_id":str(match["home_team_id"]),
            "sportmonks_away_team_id":str(match["away_team_id"]),
            "home_team":forecast["home_team"],
            "away_team":forecast["away_team"],
            "kickoff_utc":forecast["kickoff_utc"],
            "captured_at_utc":finished.isoformat(),
            "xg_type_id":EXPECTED_GOALS_TYPE,
            "historical_xg":list(merged.values()),
            "historical_xg_home_count":counts["home"],
            "historical_xg_away_count":counts["away"],
            "both_teams_six_xg":min(counts.values()) >= 6,
            "historical_xg_home_venue_count":venues["home"],
            "historical_xg_away_venue_count":venues["away"],
            "both_teams_venue_qualified":status["venue_qualified_both_teams"],
            "source_identity_policy":"reviewed_whole_name_aliases_and_kickoff_within_5min",
            "source_discovery_scope":status["fixture_discovery_scope"],
            "source_discovery_pages":status["fixture_discovery_pages"],
            "historical_source":"Sportmonks_fixture_5304_both_participants",
            "historical_page_status":status["history_page_status"],
            "not_api_football_xg":True,
            "not_automatically_promoted":True,
        }
        if refresh_packet is not None and not validate_packet(record, [forecast])["valid"]:
            return finish("invalid_refresh_packet")
        destination.parent.mkdir(parents=True,exist_ok=True)
        with destination.open("x",encoding="utf-8") as output:
            output.write(json.dumps(record,sort_keys=True,indent=2,allow_nan=False)+"\n")
        status["captured"]=1
        return finish("genuine_sportmonks_xg_captured")
    except RequestBudgetExhausted:
        # Discovery pages already fetched remain cached for controlled retry.
        return finish("request_budget_exhausted_mid_research")
    except requests.RequestException as exc:
        status["error_type"]=type(exc).__name__
        status["http_status_category"]=_http_status_category(exc)
        return finish("provider_access_subscription_or_network_error")
    except (ValueError, TypeError, KeyError, OSError) as exc:
        status["error_type"]=type(exc).__name__
        return finish("source_error")
    except Exception as exc:
        # Missing xG add-on, subscription, rate limit and network failures
        # remain observable but must never reveal auth tokens/response bodies.
        status["error_type"]=type(exc).__name__
        return finish("provider_access_subscription_or_network_error")


def capture_batch(*, now=None, clock=None, root=ROOT, max_per_run=MAX_PER_RUN, **kwargs):
    """At most two successful fixture opportunities within the original HTTP cap."""
    start, observed = capture_clock(now, clock)
    cap = min(MAX_PER_RUN, max(0, int(max_per_run)))
    first = capture(now=start, clock=observed, root=root, max_per_run=cap, **kwargs)
    reports = [first]
    remaining = cap - first["requests_this_run"]
    daily_remaining = first["daily_request_limit"] - first["daily_requests_used"]
    instant = observed()
    # A definitive identity miss is not a provider outage. The first
    # fixture's persisted cooldown prevents immediate reselection, so a
    # second eligible fixture may use remaining capacity. Never continue
    # after access, quota, transport, ambiguity or incomplete-scan failures.
    # Keep the original two-attempt, daily and per-run caps.
    can_continue = (first["captured"] == 1 or
                    (first["reason"] == "no_unique_cross_provider_fixture_match"
                     and first.get("requests_this_run", 0) > 0))
    if (can_continue and remaining >= 5 and daily_remaining >= 5
            and instant.date() == start.date()):
        second = capture(now=instant, clock=observed, root=root,
                         max_per_run=remaining, **kwargs)
        reports.append(second)
    last = reports[-1]
    actual = [r for r in reports if r["requests_this_run"]]
    selected = actual[-1] if actual else last
    # The final attempted fixture can fail after an earlier successful capture.
    # Keep last-provider diagnostics, but do not erase evidence of access in
    # this batch or conflate a fixture identity miss with subscription denial.
    successes = [r for r in reports if r["captured"] == 1]
    report = {**last, **selected,
              "batch_outcome": ("partial_success" if successes and len(successes)<len(reports)
                                else "success" if successes else "no_capture"),
              "subscription_confirmed": any(r.get("subscription_confirmed") is True
                                            for r in reports),
              "successful_fixture_ids": [r["selected_forecast_fixture_id"] for r in successes
                                         if r.get("selected_forecast_fixture_id")],
              "daily_requests_used":last["daily_requests_used"],
              "requests_this_run":sum(r["requests_this_run"] for r in reports),
              "captured":sum(r["captured"] for r in reports),
              "matched_historical_xg_fixtures":sum(r["matched_historical_xg_fixtures"] for r in reports),
              "matched_future_fixtures":sum(r["matched_future_fixtures"] for r in reports),
              "last_successful_xg_capture": last.get("last_successful_xg_capture"),
              "subscription_entitlement_verified": False,
              "batch_attempts":[{k:r.get(k) for k in (
                  "selected_forecast_fixture_id","reason","captured","requests_this_run",
                  "historical_xg_team_counts","historical_xg_venue_counts",
                  "venue_qualified_both_teams")} for r in reports]}
    write_json(Path(root)/"status.json",report)
    return report


if __name__ == "__main__":
    print(json.dumps(capture_batch(),indent=2))
