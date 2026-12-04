"""V24 broad, quota-bounded market research for API-Football fixtures.

One provider /odds?date request can return multiple fixtures (10/page).
Store timestamped odds for ALL returned fixtures, even BEFORE the V8 engine
models them. Later bind to real V8 forecasts by exact fixture identity.
Never backdate a quote, create a fake team identity, or alter original scores.

Opt-in is the EXISTING V23_EARLY_ODDS_ENABLED=true setting. The default
global budget for this separate broad collector is 12 API requests per UTC
day, at most two per run. Other GitHub workflows may consume API quota too.
"""
import hashlib
import json
import os
from datetime import datetime,timedelta,timezone
from pathlib import Path

from api_football import _request
from persist_prematch import load_json,write_json
from v10_prospective import ROOT as ORIGINAL_ROOT,read_latest,utc
from v16_pair_research import original_model
from v21_capture_sources import source_packet_path,best_packet
from v21_provider_evidence import valid_snapshot
from v22_evidence_models import parse_markets
from source_capture_clock import capture_clock

ROOT=Path("data/v24_market_catalog")
SOURCE_ROOT=Path("data/v21_sources")
MAX_PER_RUN=2
DEFAULT_DAILY_REQUESTS=12
MAX_DAILY_REQUESTS=60
MAX_PAGE=100  # pagination continues while the daily request budget permits
DATE_HORIZON=14
STALE_LIMIT_HOURS=12


def _safe_positive_int(value):
    try:
        n=int(value)
        if n>0 and str(n)==str(value):
            return n
    except (TypeError,ValueError):
        pass
    return None


def _hash(record):
    return hashlib.sha256(json.dumps(
        record,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()


def _day_priority(clock):
    """Rotate discovery dates so distant fixtures are not permanently starved."""
    today=clock.date()
    shift=(clock.toordinal()*8+clock.hour//3)%DATE_HORIZON
    offsets=[(shift+i)%DATE_HORIZON for i in range(DATE_HORIZON)]
    return [(today+timedelta(days=i)).isoformat() for i in offsets]


def _forecast_priority_dates(clock, original_root, originals=None):
    """Prioritize real frozen fixtures before rotating other catalog dates.

    This changes only provider discovery order, never prediction eligibility
    or timestamp/identity validation. A 14-day horizon is still enforced.
    """
    try:
        rows=originals if originals is not None else read_latest(original_root)
        rows=rows.values() if isinstance(rows,dict) else rows
        dates=set()
        for row in rows or []:
            try:
                if row.get("provider")!="API-Football" or row.get("model_key") not in ("v8","v8_near"):
                    continue
                kickoff=utc(row["kickoff_utc"])
                if clock+timedelta(minutes=5)<kickoff<=clock+timedelta(days=14):
                    dates.add(kickoff.date().isoformat())
            except (TypeError,KeyError,ValueError):
                continue
        # Prioritize imminent fixtures. The old full-list rotation could put
        # games a week away before today's/tomorrow's forecast dates and
        # exhaust the two-request budget before collecting near-term odds.
        # Rotate only the more distant dates to retain broad coverage.
        ordered=sorted(dates)
        urgent_cutoff=(clock+timedelta(days=2)).date().isoformat()
        urgent=[date for date in ordered if date<=urgent_cutoff]
        distant=[date for date in ordered if date>urgent_cutoff]
        if distant:
            shift=(clock.toordinal()+clock.hour//3)%len(distant)
            distant=distant[shift:]+distant[:shift]
        return urgent+distant
    except (OSError,TypeError,ValueError):
        pass
    return []


def _slot(clock):
    return clock.strftime("%Y%m%d")+"_"+str(clock.hour//3)


def _attempt(root,clock,date,page):
    return Path(root)/"requests"/clock.date().isoformat()/(
        date+"_p"+str(page)+"_slot"+_slot(clock)+".json")


def _day_count(root,clock):
    return len(list((Path(root)/"requests"/clock.date().isoformat()).glob("*.json")))


def _increment(counts,reason):
    if counts is not None:
        counts[reason]=counts.get(reason,0)+1


def _bookmakers_market(item,observed,fetch_time,diagnostics=None):
    return parse_markets([item],observed_at=observed,
                         verified_provider_fetched_at=fetch_time,
                         diagnostics=diagnostics)


def _save_fixture_market(item,*,clock,fetched,root,query_date,
                         rejection_counts=None,quote_diagnostics=None):
    def reject(reason):
        _increment(rejection_counts,reason)
        return None
    if not isinstance(item,dict):
        return reject("malformed_fixture")
    fixture=item.get("fixture") or {}
    fid=_safe_positive_int(fixture.get("id"))
    if fid is None:
        return reject("missing_or_invalid_fixture_id")
    quoted=_bookmakers_market(item,clock,fetched,diagnostics=quote_diagnostics)
    if not quoted:
        return reject("no_supported_timestamped_market")
    # Source-provided kickoff is optional. When absent, never invent it:
    # actual 90-minute fixture/time validation occurs during V8 binding.
    actual_start=fixture.get("date")
    try:
        actual_start=utc(actual_start).isoformat() if actual_start else None
    except (TypeError,ValueError):
        actual_start=None
    if actual_start is not None and utc(actual_start)<=clock:
        return reject("fixture_already_started")
    if actual_start is not None:
        # Date endpoints may be quoted in a local timezone, so permit
        # a one-day offset, but reject unrelated fixture dates.
        try:
            if abs((utc(actual_start).date()-
                    datetime.fromisoformat(query_date).date()).days)>1:
                return reject("fixture_date_does_not_match_query")
        except (TypeError,ValueError):
            return reject("invalid_query_date")
    league=item.get("league") or {}
    from correct_score_market import parse_correct_score_quotes
    price_fixture={"provider":"API-Football","id":fid,"utcDate":actual_start,
                   "homeTeam":(item.get("teams") or {}).get("home") or {},
                   "awayTeam":(item.get("teams") or {}).get("away") or {}}
    exact_prices=parse_correct_score_quotes([item],price_fixture,observed_at=clock,
                                  verified_provider_fetched_at=fetched)
    row={"schema":1,"provider":"API-Football",
         "fixture_id":str(fid),"source_fixture_kickoff_utc":actual_start,
         "source_league_id":league.get("id"),
         "query_date":query_date,
         "captured_at_utc":clock.isoformat(),
         "provider_fetched_at_utc":fetched,
         "market_types":quoted,
         "correct_score_market_quotes":exact_prices["quotes"],
         "has_verified_both_teams":False,
         "cannot_predict_without_original_model":True}
    sha=_hash(row)
    row["snapshot_sha256"]=sha
    path=Path(root)/"fixtures"/str(fid)/(sha+".json")
    path.parent.mkdir(parents=True,exist_ok=True)
    try:
        with path.open("x",encoding="utf-8") as out:
            out.write(json.dumps(row,sort_keys=True,indent=2,allow_nan=False)+"\n")
        return str(fid)
    except FileExistsError:
        return reject("identical_catalog_snapshot_preserved")


def catalog_rejection_reason(row,source,now):
    """Explain one failed binding without relaxing timestamp or identity gates."""
    try:
        if not isinstance(row,dict) or row.get("provider")!="API-Football":
            return "wrong_provider"
        if str(row["fixture_id"])!=str(source["fixture_id"]):
            return "wrong_fixture_id"
        digest=row.get("snapshot_sha256")
        if digest!=_hash({k:v for k,v in row.items() if k!="snapshot_sha256"}):
            return "snapshot_hash_mismatch"
        captured=utc(row["captured_at_utc"])
        fetched=utc(row["provider_fetched_at_utc"])
        kickoff=utc(source["kickoff_utc"])
        clock=utc(now)
        if not (fetched<=captured<=clock<kickoff):
            return "capture_or_fetch_time_outside_pre_match_window"
        if row.get("source_fixture_kickoff_utc") and (
                abs((utc(row["source_fixture_kickoff_utc"])-kickoff).total_seconds())>300):
            return "source_kickoff_mismatch"
        from api_football import LEAGUES
        source_league=LEAGUES.get(str(source.get("competition") or ""))
        observed_league=row.get("source_league_id")
        if source_league is not None and observed_league is not None and (
                str(source_league)!=str(observed_league)):
            return "source_league_mismatch"
        market=row.get("market_types") or {}
        if "1x2" not in market or not ({"over_2_5","over_3_5"} & set(market)):
            return "winner_and_goal_total_markets_required"
        for kind in ("1x2","over_2_5","over_3_5"):
            if kind not in market:
                continue
            updated=utc(market[kind]["last_source_update_utc"])
            if updated>clock or updated>kickoff:
                return "market_quote_timestamp_in_future"
            if clock-updated>timedelta(hours=STALE_LIMIT_HOURS):
                return "market_quotes_stale"
        return None
    except (TypeError,KeyError,ValueError):
        return "malformed_catalog_snapshot"


def _valid_catalog(row,source,now):
    return catalog_rejection_reason(row,source,now) is None


def _bind_packet(row,source,now):
    """Create a true source identity packet from an actual archived V8 source."""
    fixture={"id":source["fixture_id"],"provider":source["provider"],
             "utcDate":source["kickoff_utc"],
             "homeTeam":{"id":source["home_team_id"]},
             "awayTeam":{"id":source["away_team_id"]}}
    clock=utc(now)
    if not _valid_catalog(row,source,clock):
        return None
    packet={"schema":1,"status":"captured_pre_kickoff",
            "provider":"API-Football",
            "fixture_id":str(source["fixture_id"]),
            "home_team_id":str(source["home_team_id"]),
            "away_team_id":str(source["away_team_id"]),
            "kickoff_utc":source["kickoff_utc"],
            "captured_at_utc":row["captured_at_utc"],
            "market":None,"multi_market":row["market_types"],
            "correct_score_market_quotes":row.get("correct_score_market_quotes") or [],
            "confirmed_starting_xi":[],"reported_injuries":[],
            "verified_historical_fixture_xg":[],
            "available_sources":{"timestamped_multi_market":True,
                                 "timestamped_correct_score_prices":bool(row.get("correct_score_market_quotes")),
                                 "historical_xg":False,"lineups":False},
            "source_limits":{"bulk_market_catalog_sha256":row["snapshot_sha256"],
                             "provider_fetched_at_utc":row["provider_fetched_at_utc"],
                             "source_fixture_kickoff_utc":row.get("source_fixture_kickoff_utc"),
                             "does_not_claim_verified_shot_xg":True}}
    packet["snapshot_sha256"]=_hash(packet)
    if not valid_snapshot(packet,fixture,now=clock):
        return None
    record={"schema":1,
            "source_forecast":{k:source[k] for k in (
                "provider","fixture_id","forecast_id","input_digest",
                "home_team_id","away_team_id","kickoff_utc")},
            "provider_snapshot":packet,
            "not_baseline_forecast_digest":True,
            "source_scope":"audited_date_paged_API_Football_odds_source_not_an_original_forecast"}
    return record


def _market_forecasts(original_root, clock, originals=None):
    """Preserve broad earliest forecasts and include fresh staged V45 versions.

    read_latest intentionally returns the earliest V8/V8-near record, so a
    later staged near forecast needs a separate immutable market binding.
    Never modify the earliest records or look at completed results.
    """
    if originals is not None:
        return list(originals.values() if isinstance(originals,dict) else originals)
    from forecast_ledger import read_file_records
    first = read_latest(original_root)
    rows = list(first.values())
    seen = {(r["provider"],str(r["fixture_id"]),r["forecast_id"]) for r in rows}
    for row in read_file_records(original_root, "forecasts"):
        try:
            if (row.get("provider") != "API-Football"
                    or row.get("model_key") != "v8_near"
                    or row.get("refresh_policy") != "v45-staged-freshness-v1"
                    or row.get("score_basis","regulation") != "regulation"
                    or not timedelta(0) <= clock-utc(row["captured_at_utc"]) <= timedelta(hours=24)
                    or not timedelta(minutes=5) < utc(row["kickoff_utc"])-clock <= timedelta(hours=24)):
                continue
            key=(row["provider"],str(row["fixture_id"]),row["forecast_id"])
            if key not in seen:
                rows.append(row)
                seen.add(key)
        except (KeyError,TypeError,ValueError):
            continue
    return rows


def bind_catalog(*,now,root=ROOT,original_root=ORIGINAL_ROOT,
                 source_root=SOURCE_ROOT,originals=None):
    """Bind ALL supported saved V8 fixtures to authentic pre-match market data.

    Catalog collection is independent of whether the football model has
    already analysed a fixture; binding waits for its immutable V8 identity.
    """
    clock=utc(now)
    forecasts=_market_forecasts(original_root,clock,originals)
    found={}
    summary={"v8_checked":0,"v8_with_catalog":0,"new_bindings":[],
             "missing_catalog":0,"out_of_window":0,
             "fixtures_without_catalog":0,"catalog_snapshot_rejections":{}}
    for row in forecasts or []:
        try:
            if row.get("model_key") not in ("v8","v8_near") or (
                    row.get("provider")!="API-Football"):
                continue
            kickoff=utc(row["kickoff_utc"])
            if not (clock+timedelta(minutes=5)<kickoff<=clock+timedelta(days=14)):
                summary["out_of_window"]+=1
                continue
            source=original_model(original_root,row)
            if (not source or str(source.get("input_digest"))!=
                    str(row.get("input_digest")) or utc(source["captured_at_utc"])>clock):
                continue
            key=(str(source["provider"]),str(source["fixture_id"]),
                 str(source["forecast_id"]))
            found.setdefault(key,source)
        except (KeyError,TypeError,ValueError):
            continue
    for source in found.values():
        summary["v8_checked"]+=1
        fid=str(source["fixture_id"])
        folder=Path(root)/"fixtures"/fid
        accepted=[]
        paths=sorted(folder.glob("*.json"))
        if not paths:
            summary["fixtures_without_catalog"]+=1
        for path in paths:
            row=load_json(path,{})
            reason=catalog_rejection_reason(row,source,clock)
            if reason is None:
                accepted.append(row)
            else:
                _increment(summary["catalog_snapshot_rejections"],reason)
        if not accepted:
            summary["missing_catalog"]+=1
            continue
        summary["v8_with_catalog"]+=1
        freshest=max(accepted,key=lambda item:(
            item["market_types"]["1x2"]["last_source_update_utc"],
            item["captured_at_utc"]))
        record=_bind_packet(freshest,source,clock)
        if record is None:
            continue
        base=source_packet_path(source_root,source)
        packet=record["provider_snapshot"]
        path=Path(source_root)/"versions"/(
            base.stem+"_"+packet["snapshot_sha256"][:16]+".json")
        path.parent.mkdir(parents=True,exist_ok=True)
        try:
            with path.open("x",encoding="utf-8") as out:
                out.write(json.dumps(record,sort_keys=True,indent=2,
                                     allow_nan=False)+"\n")
            summary["new_bindings"].append(fid)
        except FileExistsError:
            pass
    return summary


def _preview_market_keys(original_root, clock):
    """Checksum-verified current preview scheduling hints, never approval."""
    from zoneinfo import ZoneInfo
    folder = Path(original_root).parent / "v45_daily_selection"
    keys = set()
    try:
        report = json.loads((folder / "status.json").read_text(encoding="utf-8"))
        days = report["scan"]["days"]
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return keys
    for day, summary in days.items():
        try:
            p = summary.get("preview")
            if not isinstance(p, dict):
                continue
            legs = p["fixtures"]
            times = [utc(f["kickoff_utc"]) for f in legs]
            stamp = utc(p["observed_at_utc"])
            decision = utc(p["decision_window_opens_utc"])
            if (p["preview_sha256"] != _hash({k:v for k,v in p.items() if k != "preview_sha256"})
                    or p["sydney_date"] != day or p["status"] != "provisional_preview"
                    or p["official_frozen"] is not False or p["research_only"] is not True
                    or len(legs) != 2 or not stamp <= clock < decision
                    or clock-stamp > timedelta(hours=12)
                    or not decision <= min(times)-timedelta(hours=2)
                    or any(t.astimezone(ZoneInfo("Australia/Sydney")).date().isoformat() != day for t in times)
                    or any(f["provider"] != "API-Football" for f in legs)
                    or len({str(f["fixture_id"]) for f in legs}) != 2
                    or len({str(f[k]) for f in legs for k in ("home_team_id","away_team_id")}) != 4
                    or (folder/"sets"/(day+".json")).exists()):
                continue
            keys.update((str(f["fixture_id"]), t, str(f["home_team_id"]), str(f["away_team_id"]))
                        for f,t in zip(legs,times))
        except (OSError, ValueError, TypeError, KeyError, AttributeError, ArithmeticError):
            continue
    return keys


def _candidate_market(root, clock, daily_budget, request, key, observed,
                      original_root, source_root, originals):
    """Use at most one existing broad slot for a near-decision missing market."""
    from v42_research_trial import _components
    from v45_sportmonks_evidence import sportmonks_component
    from api_football import LEAGUES
    report = {"queries": 0, "saved": [], "reason": "no_eligible_candidate"}
    if _day_count(root, clock) >= daily_budget:
        report["reason"] = "daily_budget_exhausted"
        return report
    rows = originals if originals is not None else read_latest(original_root)
    rows = rows.values() if isinstance(rows, dict) else rows
    from v44_live_evidence_diagnostics import history_status
    candidates = {}
    for row in rows or []:
        try:
            fid = _safe_positive_int(row["fixture_id"])
            kickoff = utc(row["kickoff_utc"])
            if (not fid or row["provider"] != "API-Football"
                    or row["model_key"] not in ("v8", "v8_near")
                    or row["competition"] not in LEAGUES
                    or row.get("score_basis", "regulation") != "regulation"
                    or not timedelta(minutes=15) < kickoff-clock <= timedelta(hours=3)
                    or not timedelta(0) <= clock-utc(row["captured_at_utc"]) <= timedelta(hours=24)):
                continue
            identity = (kickoff, str(row["home_team_id"]), str(row["away_team_id"]),
                        row["competition"])
            candidates.setdefault(fid, []).append((identity, row))
        except (OSError, TypeError, ValueError, KeyError, AttributeError):
            continue
    eligible = []
    conflicts = 0
    preview_keys = _preview_market_keys(original_root, clock)
    for fid, group in candidates.items():
        if len({identity for identity, _ in group}) != 1:
            conflicts += 1
            continue
        records = []
        for identity, row in group:
            try:
                bundle = _components(row, provider_root=source_root, cutoff=clock)
                market = bool(bundle["market"])
                history = history_status(row, clock, Path(source_root).parent/"v44_early_history") == "ready"
                # Qualified xG can already satisfy the supplemental evidence gate.
                # Prefer missing supplementary data over enriching that fixture.
                xg = bool(bundle.get("xg"))
                if history and not xg and not market:
                    xg = bool(sportmonks_component(row, root=Path(source_root).parent,
                                                  cutoff=clock, allow_near=True))
                records.append((row, history, market, xg))
            except (OSError, TypeError, ValueError, KeyError, AttributeError, ArithmeticError):
                continue
        # A market on an older, history-ineligible forecast must not hide
        # a fresh history-ready forecast of the same physical match.
        ready = [record for record in records if record[1]]
        relevant = ready or records
        if not relevant or any(record[2] for record in relevant):
            continue
        row = max(relevant, key=lambda record: (utc(record[0]["captured_at_utc"]),
                                                record[0]["forecast_id"]))[0]
        already_xg = any(record[3] for record in ready)
        eligible.append((not bool(ready), already_xg, identity[0], fid, row))
    report["conflicting_fixture_identities"] = conflicts
    report["history_ready_missing_market"] = sum(not missing for missing, *_ in eligible)
    report["history_ready_missing_market_and_xg"] = sum(not missing and not xg for missing, xg, *_ in eligible)
    def is_preview(candidate):
        _, _, kickoff, fid, row = candidate
        return (str(fid), kickoff, str(row["home_team_id"]), str(row["away_team_id"])) in preview_keys

    report["history_ready_preview_missing_market"] = sum(not item[0] and is_preview(item) for item in eligible)
    # Prefer ready preview legs during the existing predecision window,
    # then preserve the ordinary missing-supplement scheduling policy.
    for missing_history, already_xg, kickoff, fid, row in sorted(
            eligible, key=lambda x:(x[0], not is_preview(x), *x[1:4])):
        marker = Path(root)/"requests"/clock.date().isoformat()/f"v45_candidate_{fid}.json"
        previous = Path(root)/"requests"/(clock.date()-timedelta(days=1)).isoformat()/marker.name
        if marker.exists() or previous.exists():
            continue
        stamp = observed()
        if stamp.date() != clock.date() or not timedelta(minutes=15) < kickoff-stamp <= timedelta(hours=3):
            continue
        if _day_count(root, stamp) >= daily_budget:
            break
        marker.parent.mkdir(parents=True, exist_ok=True)
        try:
            with marker.open("x", encoding="utf-8") as out:
                out.write(json.dumps({"fixture_id":fid,"reserved_at_utc":stamp.isoformat()})+"\n")
        except FileExistsError:
            continue
        report.update(queries=1, fixture_id=str(fid),
                      history_ready_at_selection=not missing_history,
                      qualified_xg_already_available=already_xg,
                      preview_priority=is_preview((missing_history, already_xg, kickoff, fid, row)))
        try:
            response = (request(key,"/odds",{"fixture":fid},with_metadata=True,
                                max_cache_age_seconds=300)
                        if request is _request else request(key,"/odds",{"fixture":fid}))
            meta = response.get("metadata") or {}
            fetched = meta.get("fetched_at_utc")
            finished = observed()
            if (meta.get("provider") != "API-Football" or meta.get("stale") is not False
                    or not fetched or not timedelta(0) <= finished-utc(fetched) <= timedelta(minutes=5)
                    or finished >= kickoff):
                report["reason"] = "stale_or_unverified_response"
                return report
            data = response.get("data")
            matched = [item for item in data if isinstance(item,dict)
                       and _safe_positive_int((item.get("fixture") or {}).get("id")) == fid] if isinstance(data,list) else []
            if len(matched) != 1:
                report["reason"] = "missing_or_ambiguous_fixture"
                return report
            item = matched[0]
            if utc(item["fixture"]["date"]) != kickoff or (
                    (item.get("league") or {}).get("id") is not None
                    and str(item["league"]["id"]) != str(LEAGUES[row["competition"]])):
                report["reason"] = "fixture_identity_mismatch"
                return report
            for side in ("home","away"):
                team = ((item.get("teams") or {}).get(side) or {}).get("id")
                if team is not None and str(team) != str(row[side+"_team_id"]):
                    report["reason"] = "fixture_identity_mismatch"
                    return report
            saved = _save_fixture_market(item, clock=finished, fetched=fetched,
                        root=root, query_date=kickoff.date().isoformat())
            report.update(saved=[saved] if saved else [], reason="captured" if saved else "no_qualified_market")
        except Exception as exc:
            report.update(reason="provider_or_source_error", error_type=type(exc).__name__,
                          stop=type(exc).__name__ in ("ProviderQuotaError","ProviderAccessError"))
        return report
    return report


CALENDAR_YEAR_LEAGUES={"BSA"}
LEAGUE_REFRESH_HOURS=12


def _season(code,kickoff):
    kickoff=utc(kickoff)
    if code in CALENDAR_YEAR_LEAGUES:
        return kickoff.year
    return kickoff.year if kickoff.month>=7 else kickoff.year-1


def _recent_catalog(root,fixture_id,clock):
    for path in (Path(root)/"fixtures"/str(fixture_id)).glob("*.json"):
        try:
            captured=utc(load_json(path,{})["captured_at_utc"])
            if timedelta(0)<=clock-captured<=timedelta(hours=LEAGUE_REFRESH_HOURS):
                return True
        except (KeyError,TypeError,ValueError):
            continue
    return False


def league_targets(root,clock,originals):
    """(date, league, season) queries covering the fixtures this app forecasts.

    Worldwide /odds?date pages return about 10 fixtures from every country per
    page; with a small daily budget they almost never reached the forecast
    leagues (4 Dec status: 0 of 247 forecasts matched). League-scoped pages
    return only that competition's fixtures for the date. Soonest first.
    """
    from api_football import LEAGUES
    groups={}
    for row in originals or []:
        try:
            if row.get("provider")!="API-Football" or row.get("model_key") not in ("v8","v8_near"):
                continue
            code=str(row.get("competition") or "")
            if code not in LEAGUES:
                continue
            kickoff=utc(row["kickoff_utc"])
            if not clock+timedelta(minutes=5)<kickoff<=clock+timedelta(hours=72):
                continue
            if _recent_catalog(root,row["fixture_id"],clock):
                continue
            target=(kickoff.date().isoformat(),LEAGUES[code],_season(code,kickoff))
            groups[target]=min(groups.get(target,kickoff),kickoff)
        except (KeyError,TypeError,ValueError):
            continue
    return [target for target,_ in sorted(groups.items(),key=lambda item:(item[1],item[0]))]


def _request_dates(root,clock,max_requests,daily_budget,request,key,observation_time=None,priority_dates=None,league_queries=None):
    run={"queries":0,"new_catalog_fixtures":[],"empty_pages":0,
         "skipped_stale":0,"provider_errors":[],"attempts":[],
         "provider_fixture_rows":0,"catalog_rejection_counts":{},"quote_diagnostics":{}}
    rotation=_day_priority(clock)
    days=list(dict.fromkeys(list(priority_dates or [])+rotation))
    # League-scoped pages for forecast fixtures come first; worldwide date
    # pages only use whatever budget is left.
    queries=[(f"{date}_L{league}",{"league":league,"season":season,"date":date})
             for date,league,season in (league_queries or [])]
    queries+=[(date,{"date":date}) for date in days]
    run["league_queries_planned"]=len(league_queries or [])
    # Marker ledger bounds cumulative UTC-day spending across all runs.
    remaining=max(0,min(max_requests,daily_budget-_day_count(root,clock)))
    for date,base_params in queries:
        if run["queries"]>=remaining:
            break
        # Allow pagination within the strictly bounded per-run and daily
        # request budgets. A one-page cap silently skipped page 2 even when
        # the provider reported more results, causing incomplete coverage.
        for page in range(1,MAX_PAGE+1):
            if run["queries"]>=remaining:
                break
            marker=_attempt(root,clock,date,page)
            # Reuse completed page attempts from ANY collection slot today.
            # Otherwise every new slot re-fetches page 1 and never advances.
            prior_files=sorted(
                (Path(root)/"requests"/clock.date().isoformat()).glob(
                    date+"_p"+str(page)+"_slot*.json"))
            if prior_files:
                prior=load_json(prior_files[-1],{})
                if prior.get("result_count",0)<10:
                    break
                continue
            if page>1:
                # Previous page may have been fetched in another three-hour
                # slot. A slot-specific lookup would strand pagination at
                # page 1 forever and waste the daily request budget.
                previous_files=sorted(
                    (Path(root)/"requests"/clock.date().isoformat()).glob(
                        date+"_p"+str(page-1)+"_slot*.json"))
                previous=(load_json(previous_files[-1],{})
                          if previous_files else {})
                if not previous or previous.get("result_count",0)<10:
                    break
            # Do not spend tomorrow's UTC budget against today's marker.
            # The next scheduled run starts with its own correctly dated budget.
            reserved = observation_time() if observation_time is not None else clock
            if reserved.date() != clock.date():
                run["stopped_for_utc_day_rollover"] = True
                return run
            if _day_count(root, reserved) >= daily_budget:
                run["stopped_for_daily_budget"] = True
                return run
            marker.parent.mkdir(parents=True,exist_ok=True)
            try:
                with marker.open("x",encoding="utf-8") as file:
                    file.write(json.dumps({"status":"attempt_reserved",
                                           "date":date,"page":page,
                                           "reserved_at_utc":reserved.isoformat()})+"\n")
            except FileExistsError:
                continue
            run["queries"]+=1
            run["attempts"].append({"date":base_params["date"],"page":page,
                                    **({"league":base_params["league"]} if "league" in base_params else {})})
            try:
                params={**base_params,"page":page}
                if request is _request:
                    envelope=request(key,"/odds",params,
                                     with_metadata=True)
                    meta=envelope.get("metadata") or {}
                    if meta.get("stale") or not meta.get("fetched_at_utc"):
                        run["skipped_stale"]+=1
                        results=[]
                        fetched=None
                    else:
                        fetched=meta["fetched_at_utc"]
                        results=envelope.get("data") or []
                else:
                    # Test/provider-adapter callbacks may supply an auditable
                    # response envelope. Never assign the current clock as
                    # a fictitious provider fetch time.
                    result=request(key,"/odds",params)
                    if isinstance(result,dict):
                        meta=result.get("metadata") or {}
                        fetched=(None if meta.get("stale") else
                                 meta.get("fetched_at_utc"))
                        results=(result.get("data") or []) if fetched else []
                    else:
                        fetched=None
                        results=result
                if not isinstance(results,list):
                    results=[]
                observed=observation_time() if observation_time is not None else clock
                run["provider_fixture_rows"]+=len(results)
                page_saved=[]
                rejections={}
                quotes={}
                for item in results:
                    saved=_save_fixture_market(item,clock=observed,fetched=fetched,
                                               root=root,query_date=base_params["date"],
                                               rejection_counts=rejections,
                                               quote_diagnostics=quotes)
                    if saved is not None:
                        run["new_catalog_fixtures"].append(saved)
                        page_saved.append(saved)
                for name,counts in (("catalog_rejection_counts",rejections),("quote_diagnostics",quotes)):
                    for reason,count in counts.items():
                        run[name][reason]=run[name].get(reason,0)+count
                write_json(marker,{"date":date,"page":page,
                                   "reserved_at_utc":reserved.isoformat(),
                                   "result_count":len(results),
                                   "source_response_available":bool(results),
                                   "saved_market_fixture_count":len(page_saved),
                                   "catalog_rejection_counts":rejections,
                                   "quote_diagnostics":quotes})
                if len(results)<10:
                    run["empty_pages"]+=int(not results)
                    break
            except Exception as exc:
                # A failed call still consumes one request reservation; later
                # runs can safely move to other date windows instead.
                run["provider_errors"].append({"date":date,"page":page,
                                               "kind":type(exc).__name__})
                write_json(marker,{"date":date,"page":page,
                                   "result_count":0,"provider_error_type":type(exc).__name__,
                                   "reserved_at_utc":reserved.isoformat()})
                # Stop for the whole run on access/quota failure. Subsequent
                # fixture dates cannot fix a provider-wide credential issue;
                # repeated calls would only consume more allowance.
                if type(exc).__name__ in ("ProviderQuotaError","ProviderAccessError"):
                    run["stopped_for_provider_limit"]=True
                    return run
                break
    return run


def capture(*,now=None,enabled=None,api_key=None,root=ROOT,
            original_root=ORIGINAL_ROOT,source_root=SOURCE_ROOT,
            request=None,max_per_run=MAX_PER_RUN,daily_limit=None,
            originals=None,clock=None):
    clock,observation_time=capture_clock(now,clock)
    active=(os.environ.get("V23_EARLY_ODDS_ENABLED")=="true"
            if enabled is None else bool(enabled))
    key=api_key if api_key is not None else os.environ.get("API_FOOTBALL_KEY","")
    status={"at_utc":clock.isoformat(),"enabled":active,
            "request_budget_per_run":max_per_run,
            "request_budget_date_utc":clock.date().isoformat(),
            "requests_used_today":_day_count(root,clock),
            "new_catalog_fixtures":[],"queries":0,
            "new_source_bindings":[]}
    if not active or not key:
        status["reason"]="not_enabled_or_api_key_missing"
        return status
    if daily_limit is None:
        try:
            daily_limit=int(os.environ.get("V24_DAILY_ODDS_REQUESTS",
                                           DEFAULT_DAILY_REQUESTS))
        except (ValueError,TypeError):
            daily_limit=DEFAULT_DAILY_REQUESTS
    daily_limit=max(0,min(MAX_DAILY_REQUESTS,int(daily_limit)))
    status["daily_limit"]=daily_limit
    cb=request or _request
    originals=_market_forecasts(original_root,clock,originals)
    priority_dates=_forecast_priority_dates(clock,original_root,originals)
    status["forecast_priority_dates"]=priority_dates
    cap=min(MAX_PER_RUN,max(0,int(max_per_run)))
    candidate={"queries":0,"saved":[],"reason":"not_enabled"}
    if cap and os.environ.get("V45_CANDIDATE_MARKET_ENABLED") == "true":
        candidate=_candidate_market(root,clock,daily_limit,cb,key,observation_time,
                                    original_root,source_root,originals)
    # Keep two of the existing broad slots for imminent V45 candidates.
    # A candidate reservation counts toward both limits; no additional spend.
    broad_limit=daily_limit
    if os.environ.get("V45_CANDIDATE_MARKET_ENABLED") == "true":
        used_candidates=len(list((Path(root)/"requests"/clock.date().isoformat()).glob("v45_candidate_*.json")))
        broad_limit=max(0,daily_limit-max(0,min(2,daily_limit)-used_candidates))
    targets=league_targets(root,clock,originals)
    status["league_targets"]=[{"date":d,"league":l,"season":y} for d,l,y in targets]
    run=_request_dates(root,clock,0 if candidate.get("stop") else cap-candidate["queries"],
                       broad_limit,cb,key,observation_time,priority_dates=priority_dates,
                       league_queries=targets)
    run["queries"]+=candidate["queries"]
    run["new_catalog_fixtures"]=candidate["saved"]+run["new_catalog_fixtures"]
    status.update(run)
    status["v45_candidate_market"]=candidate
    status["requests_used_today"]=_day_count(root,clock)
    completed=observation_time()
    status["completed_at_utc"]=completed.isoformat()
    bound=bind_catalog(now=completed,root=root,original_root=original_root,
                       source_root=source_root,originals=originals)
    status["binding"]=bound
    status["new_source_bindings"]=bound["new_bindings"]
    # Distinguish absence of matching fixture markets from a model failure.
    # Keep this diagnostic free of secrets and unverified accuracy claims.
    status["coverage_health"]={
        "eligible_frozen_forecasts":bound["v8_checked"],
        "matched_market_forecasts":bound["v8_with_catalog"],
        "unmatched_market_forecasts":bound["missing_catalog"],
        "fixtures_without_catalog":bound["fixtures_without_catalog"],
        "catalog_snapshot_rejections":bound["catalog_snapshot_rejections"],
        "new_identity_validated_packets":len(bound["new_bindings"]),
        "provider_request_errors":len(run.get("provider_errors",[])),
        "reason":("no_eligible_frozen_forecasts" if not bound["v8_checked"] else
                  "market_not_matched_to_frozen_fixtures" if not bound["v8_with_catalog"] else
                  "market_available_for_some_fixtures"),
        "does_not_establish_accuracy_gain":True,
    }
    status["all_supported_odds_not_guaranteed"]=True
    status["note"]="Date pages capped by quota, market availability, original fixture identity and kickoff"
    write_json(Path(root)/"status.json",status)
    return status


if __name__=="__main__":
    print(json.dumps(capture(),indent=2))
