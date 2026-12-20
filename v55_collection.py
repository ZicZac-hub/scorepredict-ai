"""What was asked for, what came back, what it cost. Nothing here predicts anything.

* ``Log``: one line per line-up request of the live loop (fixture, league, season, source,
  endpoint, request and response time, time left to the cutoff and to kickoff, age of a cached
  answer, reason code) and counts of injury answers per league. Reason codes only: no names,
  no keys, no provider text.
* ``note_usage`` / ``reconcile``: the account's own request counter beside every job's ledger,
  once per live cycle. What no ledger explains is shown as untracked, with the time it was
  spent: on 19 Dec 2026 three passes of the saved-forecast re-scoring, which had no ledger,
  spent about 2,300 requests and the day's 7,500 were gone at 19:20 UTC.
* ``account_mode``: who may still ask when the shared day runs out: everyone, then only the
  official pair, then only final results.

Reports: ``python v55_collection.py --report`` (reads saved files, no requests).
"""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

import v47_pro_five as V
import v51_sources as S

VERSION = "v55-collection-v1"
LOG_DIR = "collection_log"
USAGE_DIR = "account_usage"
RESCORE_DIR = Path("prematch") / "request_usage"      # written by update_saved_forecasts.py
COLUMNS = ("fixture_id", "league_id", "season", "source", "endpoint", "requested_at_utc", "received_at_utc",
           "minutes_to_cutoff", "minutes_to_kickoff", "cache_status", "cache_age_seconds", "outcome", "home", "away")

BACKGROUND_SHARE = 0.85       # v51_full_evidence.LIVE_ACCOUNT_SHARE: background live work stops here
RESULTS_RESERVE = 150         # the last requests of the account's day belong to final results
USAGE_STEP = 100              # an unexplained rise of this much between two cycles is listed
LEDGERS = {"live evidence (V51/V52)": "requests_live", "price checks (V54)": "requests_prices",
           "late windows (V53)": "requests_v53", "shadow arms (V51)": "requests_shadow",
           "research back-fill (V51)": "requests_research", "statistics back-fill (V51)": "requests_stats"}


class Log:
    """The day's collection log of one worker (one file per UTC day, appended every cycle)."""

    def __init__(self, root, now, job):
        self.path = S.base(root) / LOG_DIR / job / f"{V.utc(now).date().isoformat()}.json"
        saved = S._read(self.path) or {}
        self.rows = list(saved.get("rows") or ()) if saved.get("columns") == list(COLUMNS) else []
        self.counts = dict(saved.get("counts") or {})
        self.dirty = False

    def add(self, **row):
        self.rows.append([row.get(c) for c in COLUMNS])
        self.count(row.get("source") or "unknown", row.get("league_id"), row.get("outcome"))

    def count(self, what, league_id, outcome):
        per = self.counts.setdefault(str(what), {}).setdefault(str(league_id), {})
        per[str(outcome)] = per.get(str(outcome), 0) + 1
        self.dirty = True

    def save(self):
        if self.dirty:
            S._write(self.path, {"version": VERSION, "columns": list(COLUMNS), "rows": self.rows, "counts": self.counts})
            self.dirty = False


def log_rows(root, day=None):
    """Every logged request as a dict, oldest first."""
    out = []
    for path in sorted((S.base(root) / LOG_DIR).glob(f"*/{day or '*'}.json")):
        rec = S._read(path) or {}
        out += [{**dict(zip(rec.get("columns") or (), row)), "worker": path.parent.name} for row in rec.get("rows") or ()]
    return sorted(out, key=lambda r: r.get("received_at_utc") or r.get("requested_at_utc") or "")


# --------------------------------------------------------------- account usage

def account_mode(account, *, share=BACKGROUND_SHARE, reserve=RESULTS_RESERVE):
    """"normal", "urgent_only" (the official pair) or "results_only". Unknown usage: normal."""
    try:
        used, limit = int(account["used_today"]), int(account["limit_day"])
    except (KeyError, TypeError, ValueError):
        return "normal"
    if used >= limit - reserve:
        return "results_only"
    return "normal" if used < share * limit else "urgent_only"


def _sent(ledger, provider="api_football"):
    """Requests one ledger really sent: its count less the answers served from the local cache."""
    used = int((ledger.get("counts") or {}).get(provider, 0))
    return used, max(0, used - int((ledger.get("cached_answers") or {}).get(provider, 0)))


def ledger_totals(root, day):
    """{job: requests} of one UTC day from every ledger the repository has."""
    out = {}
    for name, folder in LEDGERS.items():
        rec = S._read(S.base(root) / folder / f"{day}.json")
        if rec:
            out[name] = _sent(rec)[1]
    v47 = S._read(Path(root) / V.OUT_NAME / "requests" / f"{day}.json")
    if v47:
        kinds = v47.get("by_kind") or {}
        results = sum(int(kinds.get(k, 0)) for k in ("finals", "recheck", "research"))
        live = int(v47.get("live_requests", 0))
        out["results and settlement (V47)"] = results + live
        out["early prices, lists and archive (V47)"] = max(0, int(v47.get("requests", 0)) - results)
    rescore = S._read(Path(root) / RESCORE_DIR / f"{day}.json")
    if rescore:
        out["saved-forecast re-scoring"] = sum(int(p.get("requests", 0)) for p in rescore.get("passes") or ())
    return out


def note_usage(root, now, account, *, mode=None):
    """Append the account's counter and every ledger as they stand this cycle."""
    if not isinstance(account, dict):
        return None
    now = V.utc(now)
    day = now.date().isoformat()
    path = S.base(root) / USAGE_DIR / f"{day}.json"
    rec = S._read(path) or {"version": VERSION, "day_utc": day, "rows": []}
    row = {"at": now.isoformat(), "used": account.get("used_today"), "limit": account.get("limit_day"),
           "tracked": sum(ledger_totals(root, day).values()), "mode": mode or account_mode(account)}
    if account.get("error"):
        row["error"] = account["error"]
    rec["rows"].append(row)
    S._write(path, rec)
    return row


def refusals(root, day):
    """Refusals of one UTC day by cause, over every ledger."""
    out = {}
    for folder in LEDGERS.values():
        rec = S._read(S.base(root) / folder / f"{day}.json") or {}
        for kind, row in ((rec.get("refusals") or {}).get("api_football") or {}).items():
            have = out.setdefault(kind, {"count": 0, "first_at_utc": row["first_at_utc"]})
            have["count"] += row["count"]
            have["first_at_utc"] = min(have["first_at_utc"], row["first_at_utc"])
        # Ledgers written before refusals were kept by cause name the provider's error field.
        if not rec.get("refusals"):
            for label, n in ((rec.get("errors") or {}).get("api_football") or {}).items():
                if label.startswith("ProviderQuotaError"):
                    kind = "daily" if label.endswith(":requests") else "per_minute" if "rateLimit" in label else "unknown"
                    have = out.setdefault(kind, {"count": 0, "first_at_utc": None})
                    have["count"] += n
    return out


def reconcile(root, day, rows=None):
    """One UTC day: what the account used, what the ledgers explain, and when the rest was spent.

    Website visits use the same key and leave no trace here: they are part of ``untracked``."""
    saved = S._read(S.base(root) / USAGE_DIR / f"{day}.json") or {}
    rows = saved.get("rows") or [] if rows is None else rows
    seen = [r for r in rows if type(r.get("used")) is int]
    jobs = ledger_totals(root, day)
    tracked = sum(jobs.values())
    used = max((r["used"] for r in seen), default=None)
    limit = next((r["limit"] for r in reversed(seen) if r.get("limit")), None)
    jumps = []
    for a, b in zip(seen, seen[1:]):
        rise = (b["used"] - a["used"]) - ((b.get("tracked") or 0) - (a.get("tracked") or 0))
        if rise >= USAGE_STEP:
            jumps.append({"from": a["at"], "to": b["at"], "unexplained": rise})
    refused = refusals(root, day)
    first_error = next((r["at"] for r in rows if r.get("error") == "ProviderQuotaError"), None)
    exhausted = bool(refused.get("daily")) or bool(first_error and used is not None and limit and used >= 0.97 * limit)
    return {"day_utc": day, "account_used": used, "account_limit": limit, "jobs": jobs, "tracked": tracked,
            "untracked": None if used is None else max(0, used - tracked),
            "untracked_rises": jumps, "refusals": refused,
            "daily_allowance_exhausted": exhausted, "account_refused_from": first_error,
            "cycles_seen": len(rows), "cycles_by_mode": {m: sum(r.get("mode") == m for r in rows)
                                                          for m in ("normal", "urgent_only", "results_only")}}


# --------------------------------------------------------------- report over the frozen official picks

XI_BY = ("lineups", "goal_api", S.LATE_GOAL_PART)


def lineup_state(root, leg, at, *, league_id=None):
    """Line-ups of one match as known at ``at`` from stored receipts, or why there were none."""
    fid, kickoff, at = str(leg["fixture_id"]), V.utc(leg["kickoff_utc"]), V.utc(at)
    out = {"found": False, "source": None, "received_at_utc": None}
    for part in XI_BY:
        rec = S.latest_part(root, fid, part, at)
        teams = (rec or {}).get("teams") if part == "lineups" else S.confirmed_goal_lineups(rec)
        if teams:
            return {"found": True, "source": "api_football" if part == "lineups" else "goal_api",
                    "received_at_utc": rec["seen_at_utc"], "reason": "complete",
                    "age_minutes": S._minutes(at - V.utc(rec["seen_at_utc"]))}
    checks = [r for r in (S._read(p) for p in sorted(S._evidence_dir(root, fid, "live").glob("lineups_*.json"))) if r]
    before = [r for r in checks if V.utc(r["seen_at_utc"]) <= at]
    later = next((r for r in checks if r.get("teams") and V.utc(r["seen_at_utc"]) > at), None)
    out["checks"] = len(before)
    if before:
        out["last_check_utc"] = before[-1]["seen_at_utc"]
        # Answers kept before 20 Dec 2026 hold only the parsed result: an empty one does not say why.
        out["reason"] = before[-1].get("outcome") or "unknown_old_record"
    elif kickoff - at > S.LINEUP_FROM:
        out["reason"] = "own_kickoff_too_far"
    else:
        failed = [r for r in log_rows(root) if r["fixture_id"] == fid and (r.get("received_at_utc") or "") <= at.isoformat()]
        out["reason"] = failed[-1]["outcome"] if failed else "not_checked"
    if later:
        out["published_later"] = {"received_at_utc": later["seen_at_utc"],
                                  "minutes_before_own_kickoff": S._minutes(kickoff - V.utc(later["seen_at_utc"])),
                                  "minutes_after_this_instant": S._minutes(V.utc(later["seen_at_utc"]) - at)}
    return out


def newest_price(root, fixture_id, at):
    """Receipt time of the newest price capture of this match by ``at``."""
    stamps = []
    for path in (Path(root) / V.OUT_NAME / "odds" / str(fixture_id)).glob("*.json"):
        try:
            seen = V.utc(S._read(path)["observed_at_utc"])
        except (KeyError, TypeError, *V.BAD):
            continue
        if seen <= at:
            stamps.append(seen)
    return max(stamps, default=None)


def leg_report(root, leg, at):
    """Evidence of one official leg as of ``at``: line-ups, measured xG, injuries and data ages."""
    import v50_big_games as v50
    at = V.utc(at)
    lid = v50.league_id(leg)
    lid = leg.get("league_id") if lid is None else lid
    ev = S.evidence(root, leg, at, league_id=lid)
    inj = S.latest_part(root, leg["fixture_id"], "injuries", at)
    newest = [r.get("newest_receipt_utc") for r in ev["inputs"]["history_lists"] if r.get("newest_receipt_utc")]
    price = newest_price(root, leg["fixture_id"], at)
    return {"fixture_id": str(leg["fixture_id"]), "match": f"{leg['home_team']} v {leg['away_team']}",
            "league_id": lid, "competition": leg.get("competition"), "kickoff_utc": V.utc(leg["kickoff_utc"]).isoformat(),
            "lineups": lineup_state(root, leg, at, league_id=lid), "measured_xg": ev["xg_coverage"],
            "injuries": {"status": ev["injuries"]["status"],
                         "listed": [len(((inj or {}).get("teams") or {}).get(s) or ()) for s in ("home", "away")]
                         if inj else None},
            "age_minutes": {"injuries": S._minutes(at - V.utc(inj["seen_at_utc"])) if inj else None,
                            "newest_team_result": S._minutes(at - V.utc(max(newest))) if newest else None,
                            "prices": S._minutes(at - price) if price else None}}


def official_records(root, first=None, last=None):
    out = {}
    for path in sorted((Path(root) / V.OUT_NAME / "v52_sets").glob("*.json")):
        if (first is None or path.stem >= first) and (last is None or path.stem <= last):
            rec = S._read(path)
            if rec and rec.get("fixtures"):
                out[path.stem] = rec
    return out


def pair_kind(record):
    ks = [V.utc(f["kickoff_utc"]) for f in record["fixtures"]]
    gap = int((max(ks) - min(ks)).total_seconds() // 60)
    return ("same_kickoff" if gap == 0 else "staggered"), gap


def historical(root, first, last):
    """Diagnosis of already frozen official picks. Reconstructed from stored receipts, never
    counted with the prospective report (``v55_pairs``)."""
    days = {}
    for day, rec in official_records(root, first, last).items():
        kind, gap = pair_kind(rec)
        at = rec["decision_cutoff_utc"]
        legs = [leg_report(root, leg, at) for leg in rec["fixtures"]]
        frozen = [((leg.get("v51_evidence") or {}).get("lineups") or {}).get("found") for leg in rec["fixtures"]]
        component = [bool((leg.get("v51_evidence") or {}).get("xg_provider")) for leg in rec["fixtures"]]
        days[day] = {"cutoff_utc": at, "kind": kind, "gap_minutes": gap, "legs": legs,
                     "lineups_in_record": frozen, "xg_component_in_record": component,
                     "both_lineups": all(x["lineups"]["found"] for x in legs)}
    legs = [x for d in days.values() for x in d["legs"]]
    skipped = {p.stem: (S._read(p) or {}).get("status") for p in sorted(
        (Path(root) / V.OUT_NAME / "v52_outcomes" / "big").glob("*.json")) if first <= p.stem <= last}
    want = [(datetime.fromisoformat(first) + timedelta(days=i)).date().isoformat()
            for i in range((datetime.fromisoformat(last) - datetime.fromisoformat(first)).days + 1)]
    return {"kind": "historical_diagnostic", "first_day": first, "last_day": last, "days": days,
            "summary": {"days": len(days), "legs": len(legs),
                        "legs_with_lineups_at_cutoff": sum(x["lineups"]["found"] for x in legs),
                        "days_with_both_lineups": sum(d["both_lineups"] for d in days.values()),
                        "legs_with_xg_component": sum(sum(d["xg_component_in_record"]) for d in days.values()),
                        "days_with_measured_xg_for_all_four_teams": sum(all(
                            t["measured_xg"] for x in d["legs"] for t in x["measured_xg"].values()) for d in days.values()),
                        "injury_status": {s: sum(x["injuries"]["status"] == s for x in legs)
                                          for s in sorted({x["injuries"]["status"] for x in legs})},
                        "same_kickoff_days": sum(d["kind"] == "same_kickoff" for d in days.values()),
                        "gaps_minutes": sorted(d["gap_minutes"] for d in days.values() if d["gap_minutes"])},
            "missed_or_skipped_days": {**skipped, **{d: "no_record" for d in want if d not in days and d not in skipped}}}


def coverage_by_league(root, league_ids, now):
    """What each league's feed really delivered, beside what the provider declares.

    Statistics and xG: finished matches of the last half year. Line-ups and injuries: matches
    this app locked, with how many ever got two confirmed elevens and any listed player."""
    want = {str(x) for x in league_ids if x is not None}
    out = {lid: {"declared": S.league_coverage(root, lid, now), "statistics": S.observed_statistics(root, lid, now),
                 "lineups": {"matches_checked": 0, "confirmed": 0, "earliest_minutes_before_kickoff": None},
                 "injuries": {"matches_checked": 0, "with_a_listed_player": 0}} for lid in sorted(want, key=int)}
    seen = set()
    for folder in ("v52_game_sets", "v51_game_sets", "v52_sets"):
        for path in sorted((Path(root) / V.OUT_NAME / folder).rglob("*.json")):
            rec = S._read(path) or {}
            for leg in rec.get("fixtures") or [rec.get("fixture") or {}]:
                fid, lid = str(leg.get("fixture_id")), str(leg.get("league_id"))
                if lid not in want or fid in seen:
                    continue
                seen.add(fid)
                parts = S._evidence_dir(root, fid, "live")
                checks = [r for r in map(S._read, sorted(parts.glob("lineups_*.json"))) if r]
                if checks:
                    row = out[lid]["lineups"]
                    row["matches_checked"] += 1
                    first = next((r for r in checks if r.get("teams")), None)
                    if first:
                        lead = S._minutes(V.utc(leg["kickoff_utc"]) - V.utc(first["seen_at_utc"]))
                        row["confirmed"] += 1
                        row["earliest_minutes_before_kickoff"] = max(lead, row["earliest_minutes_before_kickoff"] or lead)
                listed = [r for r in map(S._read, sorted(parts.glob("injuries_*.json"))) if r]
                if listed:
                    out[lid]["injuries"]["matches_checked"] += 1
                    out[lid]["injuries"]["with_a_listed_player"] += any(
                        any((r.get("teams") or {}).values()) for r in listed)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--from-day", default="2026-12-14")
    ap.add_argument("--to-day", default="2026-12-20")
    ap.add_argument("--usage-day")
    args = ap.parse_args()
    if not args.report:
        print(json.dumps({"status": "nothing_to_do"}))
        return
    out = {"generated_at_utc": datetime.now(timezone.utc).isoformat(),
           "historical": historical(V.ROOT, args.from_day, args.to_day)}
    out["leagues"] = coverage_by_league(V.ROOT, {x["league_id"] for d in out["historical"]["days"].values()
                                                 for x in d["legs"]}, datetime.now(timezone.utc))
    if args.usage_day:
        out["usage"] = reconcile(V.ROOT, args.usage_day)
    import v55_pairs
    out["prospective"] = v55_pairs.report(V.ROOT)
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
