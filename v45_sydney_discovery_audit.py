"""Bounded, read-only V45 discovery audit; never creates forecasts."""
import argparse
import json
import os
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

SYDNEY = ZoneInfo("Australia/Sydney")


def utc(value):
    result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("missing timezone")
    return result.astimezone(timezone.utc)


def audit(day, now, request, supported_league_ids):
    """Two UTC dates cover one Sydney day; request returns metadata envelope."""
    now = utc(now)
    if type(day) is not date or day < now.astimezone(SYDNEY).date():
        raise ValueError("target must be today or future Sydney date")
    start = datetime.combine(day, time.min, SYDNEY).astimezone(timezone.utc)
    end = datetime.combine(day + timedelta(days=1), time.min, SYDNEY).astimezone(timezone.utc)
    dates = sorted({start.date(), (end - timedelta(microseconds=1)).date()})
    rows, conflicts, receipts = {}, set(), []
    invalid = 0
    for source_date in dates:
        receipt = {"utc_date": source_date.isoformat(), "status": "failed"}
        receipts.append(receipt)
        try:
            envelope = request(source_date.isoformat())
            data, metadata = envelope["data"], envelope["metadata"]
            fetched = utc(metadata["fetched_at_utc"])
            if (metadata.get("freshness_known") is not True
                    or metadata.get("stale") is not False
                    or not -60 <= (now - fetched).total_seconds() <= 900
                    or not isinstance(data, list)):
                receipt["status"] = "stale_or_invalid_response"
                continue
            receipt.update(status="ok", fetched_at_utc=fetched.isoformat(), returned=len(data))
        except Exception as exc:
            receipt["error_type"] = type(exc).__name__
            if receipt["error_type"] in ("ProviderQuotaError", "ProviderAccessError"):
                break
            continue
        for raw in data:
            try:
                f, league, teams = raw["fixture"], raw["league"], raw["teams"]
                kickoff = utc(f["date"])
                if not start <= kickoff < end or kickoff <= now or f["status"]["short"] != "NS":
                    continue
                fid, lid = int(f["id"]), int(league["id"])
                home, away = int(teams["home"]["id"]), int(teams["away"]["id"])
                if min(fid, lid, home, away) <= 0 or home == away:
                    raise ValueError("invalid identity")
                row = {"fixture_id": fid, "league_id": lid, "league": str(league["name"]),
                       "home_team_id": home, "away_team_id": away,
                       "home_team": str(teams["home"]["name"]), "away_team": str(teams["away"]["name"]),
                       "kickoff_utc": kickoff.isoformat(), "supported": lid in supported_league_ids,
                       "forecast_qualified": False}
                signature = (lid, home, away, kickoff)
                if fid in rows and rows[fid][0] != signature:
                    conflicts.add(fid)
                else:
                    rows[fid] = (signature, row)
            except (KeyError, TypeError, ValueError, OverflowError):
                invalid += 1
    fixtures = sorted((v[1] for k, v in rows.items() if k not in conflicts),
                      key=lambda r: (r["kickoff_utc"], r["fixture_id"]))
    return {"sydney_date": day.isoformat(), "as_of_utc": now.isoformat(),
            "scope": "provider_listed_fixtures_only", "forecast_qualified": False,
            "complete_date_requests": len(receipts) == len(dates) and all(r["status"] == "ok" for r in receipts),
            "adapter_calls": len(receipts), "max_adapter_calls": 2, "receipts": receipts,
            "invalid_rows": invalid, "conflicting_fixture_ids": sorted(conflicts),
            "supported_fixture_count": sum(r["supported"] for r in fixtures),
            "additional_fixture_count": sum(not r["supported"] for r in fixtures),
            "fixtures": fixtures}


def main():
    from api_football import LEAGUES, _request
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", help="Sydney date; defaults to tomorrow")
    parser.add_argument("--live", action="store_true", help="Explicit opt-in to at most two adapter calls")
    args = parser.parse_args()
    if not args.live:
        parser.error("--live is required")
    now = datetime.now(timezone.utc)
    day = date.fromisoformat(args.date) if args.date else now.astimezone(SYDNEY).date() + timedelta(days=1)
    if not now.astimezone(SYDNEY).date() <= day <= now.astimezone(SYDNEY).date() + timedelta(days=2):
        parser.error("date must be within today and the next two Sydney days")
    key = os.environ.get("API_FOOTBALL_KEY")
    if not key:
        parser.error("API_FOOTBALL_KEY not configured")
    result = audit(day, now, lambda d: _request(key, "/fixtures", {"date": d, "timezone": "UTC"},
                   with_metadata=True, max_cache_age_seconds=900), set(LEAGUES.values()))
    print(json.dumps(result, indent=2, sort_keys=True))
    if not result["complete_date_requests"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
