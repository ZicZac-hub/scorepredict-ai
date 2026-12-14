"""Read-only inventory and point-in-time archive adapter for V52.4 research."""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

import v44_early_history as Early
import v47_pro_five as V
import v51_settle as Settle
import v52_2_model as Model
import v52_2_replay as Replay
import website_routing as Routing
from v52_3_intelligence import SEALED_START, day_window, utc

PROVIDER = "API-Football"
LEAD = timedelta(minutes=60)
ARCHIVE_ERRORS = (AttributeError, KeyError, OSError, TypeError, ValueError)


def _development_cutoff(value):
    at = utc(value)
    if at >= day_window(SEALED_START)[0]:
        raise ValueError("development archive is bounded before the sealed cohort")
    return at


def _provider_id(value):
    if type(value) not in (str, int) or not str(value).isascii() or not str(value).isdecimal():
        raise ValueError("invalid API-Football identifier")
    if int(value) <= 0:
        raise ValueError("invalid API-Football identifier")
    return str(int(value))


def _identity(leg):
    fid, home, away = (
        _provider_id(leg[key])
        for key in ("fixture_id", "home_team_id", "away_team_id")
    )
    if home == away:
        raise ValueError("identical teams")
    return fid, home, away


class HistoryArchive:
    """Verified local history receipts, usable only after their capture time.

    The original collector's history as-of filter is independently checked by
    its loader. Its estimated result availability is never used as receipt
    time. The local hashes attest capture integrity and carry no claim of
    an independently signed provider response.
    """

    def __init__(self, root, until):
        self.until = _development_cutoff(until)
        base = Path(root) / "v44_early_history"
        self.receipts = Counter()
        self._facts = defaultdict(dict)
        for path in sorted((base / "receipts").glob("*.json")):
            preview = Replay.read(path)
            try:
                captured = utc(preview["captured_at_utc"])
                if captured >= self.until:
                    self.receipts["outside_development_cutoff"] += 1
                    continue
                receipt = Early.load(path, root=base, now=self.until)
                fixture = receipt["fixture"]
                if fixture["provider"] != PROVIDER or V.sydney_day(fixture["utcDate"]) >= SEALED_START:
                    self.receipts["outside_archive_scope"] += 1
                    continue
                league = _provider_id(fixture["competition"]["id"])
                self.receipts["verified_local_receipt"] += 1
            except ARCHIVE_ERRORS:
                self.receipts["unverified_local_receipt"] += 1
                continue
            for match in receipt["history"]:
                try:
                    self._add(match, captured, league, receipt["receipt_sha256"])
                except ARCHIVE_ERRORS:
                    self.receipts["invalid_history_observation"] += 1

    def _add(self, match, captured, league, receipt_sha256):
        kickoff = utc(match["utcDate"])
        fid = _provider_id(match["id"])
        home = _provider_id(match["homeTeam"]["id"])
        away = _provider_id(match["awayTeam"]["id"])
        goals = match["score"]["fullTime"]
        h, a = goals["home"], goals["away"]
        season = match["season"]
        if (not kickoff < captured or match["provider"] != PROVIDER or home == away
                or _provider_id(match["competition"]["id"]) != league
                or match["status"] != "FINISHED"
                or match.get("score_basis") != "regulation"
                or match["score"]["duration"] != "REGULAR"
                or any(type(x) is not int or x < 0 for x in (h, a))
                or type(season) is not int):
            raise ValueError("unverified history observation")
        signature = kickoff, home, away, league, season, h, a
        facts = self._facts[fid]
        original = facts.get(signature)
        if original is None or captured < original["verified_at"]:
            facts[signature] = {
                "fixture_id": fid, "kickoff": kickoff, "verified_at": captured,
                "home": home, "away": away, "league_id": league, "season": season,
                "home_goals": h, "away_goals": a, "provider": PROVIDER, "status": match["status"],
                "score_basis": match["score_basis"],
                "evidence_class": "legacy_local_history_receipt", "receipt_sha256": receipt_sha256,
            }

    def rows_at(self, cutoff):
        """Yield distinct regulation results, excluding conflicts visible as of cutoff."""
        rows, _ = self.snapshot_at(cutoff)
        yield from rows

    def snapshot_at(self, cutoff):
        """Return clean observations and fixture conflicts visible at the cutoff."""
        cutoff = _development_cutoff(cutoff)
        if cutoff > self.until:
            raise ValueError("cutoff exceeds the archive inventory bound")
        rows, conflicts = [], set()
        for fid in sorted(self._facts):
            eligible = [row for row in self._facts[fid].values() if row["verified_at"] < cutoff]
            if len(eligible) == 1:
                rows.append(dict(eligible[0]))
            elif len(eligible) > 1:
                conflicts.add(fid)
        return rows, conflicts

    def summary(self):
        rows = list(self.rows_at(self.until))
        return {
            "receipts": dict(self.receipts),
            "distinct_fixtures": len(rows),
            "conflicting_fixtures": len(self._facts) - len(rows),
            "leagues": len({r["league_id"] for r in rows}),
            "seasons": dict(sorted(Counter(str(r["season"]) for r in rows).items())),
            "oldest_kickoff": min((r["kickoff"].isoformat() for r in rows), default=None),
            "newest_kickoff": max((r["kickoff"].isoformat() for r in rows), default=None),
            "first_receipt": min((r["verified_at"].isoformat() for r in rows), default=None),
            "last_first_receipt": max((r["verified_at"].isoformat() for r in rows), default=None),
            "interpretation": "Historical results with local receipts, never pre-match market data or issued predictions.",
        }


def _grid_status(record, key):
    if record.get(key) is None:
        return "missing"
    try:
        Model.grid(record[key])
    except (ValueError, TypeError):
        return "invalid"
    return "present"


def _frozen_games(root, as_of, finals, version):
    stats, states, days, conditions = Counter(), Counter(), Counter(), Counter()
    by_day, verified = defaultdict(Counter), set()
    first_available = None
    archive = root / V.OUT_NAME
    for path in sorted((archive / f"{version}_game_sets").glob("*/*.json")):
        day = path.parent.name
        if day >= SEALED_START:
            continue
        days[day] += 1
        stats["archive_files"] += 1
        rec = Replay.read(path)
        try:
            if not Replay.intact(rec):
                states["hash_mismatch_or_unreadable"] += 1
                continue
            fixture = rec["fixture"]
            fid, _, _ = _identity(fixture)
            kickoff, at, issued = map(utc, (fixture["kickoff_utc"], rec["cutoff_utc"], rec["predicted_at_utc"]))
            if fid != path.stem or rec["sydney_date"] != day or day != V.sydney_day(kickoff):
                states["fixture_path_mismatch"] += 1
                continue
            if rec.get("status") != "frozen" or rec.get("prospective") is not True:
                states["invalid_freeze_status"] += 1
                continue
            if issued > as_of:
                states["issued_after_audit_cutoff"] += 1
                continue
            if version == "v52" and at < utc(Routing.V52_START_UTC):
                states["before_per_game_registration"] += 1
                continue
            if fixture["provider"] != PROVIDER or not at <= issued < kickoff:
                states["invalid_cutoff_or_provider"] += 1
                continue
            stats["intact_pre_kickoff_freezes"] += 1
            by_day[day]["intact_pre_kickoff_freezes"] += 1
            first_available = min(first_available, issued) if first_available else issued
            grids = ("v51_grid", "market_grid", "v52_grid") if version == "v52" else ("v51_grid", "market_grid")
            statuses = [_grid_status(rec, key) for key in grids]
            for key, status in zip(grids, statuses):
                stats[f"{key}_{status}"] += 1
            league = _provider_id(fixture["league_id"]) if fixture.get("league_id") is not None else None
            if league is None:
                conditions["missing_frozen_competition_id"] += 1
            if at != kickoff - LEAD:
                conditions["recorded_cutoff_differs_from_60_minute_lock"] += 1
            result = finals.get((PROVIDER, fid))
            result_league = result.get("league_id") if result is not None else None
            if result is not None and result_league is None:
                conditions["missing_result_competition_id"] += 1
            if result_league is not None and league is not None and _provider_id(result_league) != league:
                state = "competition_mismatch"
            else:
                settlement = Settle.leg_state(root, fixture, issued, finals, as_of)
                state = settlement["state"]
                if state == "verified" and not result.get("verified_at_utc"):
                    state = "missing_result_receipt"
                elif state != "verified":
                    state = settlement.get("reason", state)
            states[state] += 1
            by_day[day][state] += 1
            if state == "verified" and all(status == "present" for status in statuses):
                verified.add(fid)
                if at == kickoff - LEAD and league is not None and result_league is not None:
                    stats["comparable_cutoff_and_competition"] += 1
        except ARCHIVE_ERRORS:
            states["invalid_record_fields"] += 1
    missed = Counter()
    for path in sorted((archive / f"{version}_game_missed").glob("*/*.json")):
        if path.parent.name >= SEALED_START:
            continue
        rec = Replay.read(path)
        if Replay.intact(rec):
            try:
                if utc(rec["decision_cutoff_utc"]) <= as_of:
                    missed[rec.get("status", "unknown")] += 1
            except ARCHIVE_ERRORS:
                missed["invalid_cutoff"] += 1
    doubles = 0
    for path in sorted((archive / f"{version}_sets").glob("*.json")):
        if path.stem >= SEALED_START:
            continue
        rec = Replay.read(path)
        try:
            if Replay.intact(rec) and utc(rec["predicted_at_utc"]) <= as_of:
                doubles += 1
        except ARCHIVE_ERRORS:
            conditions["unreadable_daily_freeze"] += 1
    return {
        "records": dict(stats), "settlement_and_rejections": dict(states),
        "records_by_sydney_day": dict(days), "statuses_by_day": {d: dict(v) for d, v in by_day.items()},
        "recorded_missed_games": dict(missed),
        "comparability_gaps": dict(conditions),
        "usable_grid_and_verified_result": len(verified),
        "first_issued": first_available.isoformat() if first_available else None,
        "daily_double_files_as_of": doubles,
    }, verified


def _archive_markets(root, as_of):
    outcomes, markets, ids = Counter(), Counter(), set()
    archive = root / V.OUT_NAME
    for path in sorted((archive / "archive" / "odds").glob("*.json")):
        if path.stem >= SEALED_START:
            continue
        for fid, rec in (Replay.read(path).get("fixtures") or {}).items():
            try:
                kickoff = utc(rec["kickoff_utc"])
                received = utc(rec["observed_at_utc"])
                if received > as_of or V.sydney_day(kickoff) >= SEALED_START:
                    continue
                ids.add(fid)
                cutoff = kickoff - LEAD
                source_times = [utc(book["update_utc"]) for book in rec.get("books", {}).values()]
                if received <= cutoff and any(t <= received for t in source_times):
                    outcomes["received_with_source_by_lock"] += 1
                elif any(t <= cutoff for t in source_times):
                    outcomes["prelock_source_but_late_receipt"] += 1
                else:
                    outcomes["no_prelock_source_and_receipt"] += 1
            except ARCHIVE_ERRORS:
                outcomes["unverifiable_timestamps"] += 1
    timed = set()
    for path in sorted((archive / "odds").glob("*/*.json")):
        rec = Replay.read(path)
        try:
            if not Replay.intact(rec) or path.parent.name != rec["fixture_id"]:
                outcomes["invalid_live_snapshot_hash_or_path"] += 1
                continue
            received = utc(rec["observed_at_utc"])
            if received > as_of:
                continue
            quote = rec["correct_score_market_quotes"][0]
            kickoff = utc(quote["kickoff_utc"])
            if V.sydney_day(kickoff) >= SEALED_START:
                continue
            if (quote["provider"] != PROVIDER or quote["fixture_id"] != rec["fixture_id"]
                    or not utc(quote["updated_at_utc"]) <= received <= kickoff - LEAD):
                outcomes["live_snapshot_outside_lock_or_identity_mismatch"] += 1
                continue
            timed.add(rec["fixture_id"])
            outcomes["live_snapshot_verified_local_hash_and_times"] += 1
            for name in {q["market"] for q in V.other_market_quotes(rec.get("other_markets"), rec["observed_at_utc"])
                         if utc(q["updated_at_utc"]) <= received}:
                markets[name] += 1
        except (*ARCHIVE_ERRORS, IndexError):
            outcomes["unverifiable_live_snapshot"] += 1
    finals, archived_statuses = set(), Counter()
    for path in sorted((archive / "archive" / "results").glob("*.json")):
        if path.stem >= SEALED_START:
            continue
        batch = Replay.read(path)
        for fid, result in (batch.get("fixtures") or {}).items():
            try:
                kickoff = utc(result["kickoff_utc"])
                received = utc(batch["fetched_at_utc"])
                if received > as_of or V.sydney_day(kickoff) >= SEALED_START:
                    continue
                if _identity(result)[0] != fid:
                    archived_statuses["fixture_identity_mismatch"] += 1
                    continue
                status = result.get("status")
                score = result.get("regulation_score") or {}
                if (kickoff < received and status in Settle.FINISHED
                        and all(type(score.get(side)) is int and score[side] >= 0 for side in ("home", "away"))):
                    finals.add(fid)
                else:
                    archived_statuses[status or "unknown"] += 1
            except ARCHIVE_ERRORS:
                archived_statuses["invalid_result_fields"] += 1
    return {
        "backfill_fixture_ids": len(ids), "live_timestamp_qualified_fixture_ids": len(timed),
        "timing": dict(outcomes), "live_snapshots_with_complete_quote_sets": dict(markets),
        "backfill_result_fixture_ids": len(finals),
        "backfill_price_ids_also_in_regulation_results": len(ids & finals),
        "backfill_other_result_statuses": dict(archived_statuses),
        "qualification": (
            "Local file integrity and snapshot timing based on the first correct-score quote. "
            "Original raw response and full fixture identity are absent."
        ),
    }


def inventory(root, as_of, *, history=None):
    root, as_of = Path(root), _development_cutoff(as_of)
    finals = V._results(root)
    results = Counter()
    for key, row in finals.items():
        if key[0] != PROVIDER:
            continue
        try:
            kickoff = utc(row["kickoff_utc"])
            if kickoff >= as_of or V.sydney_day(kickoff) >= SEALED_START:
                continue
            if not row.get("verified_at_utc"):
                results["missing_receipt"] += 1
                continue
            received = utc(row["verified_at_utc"])
            if kickoff < received <= as_of:
                results["timely_receipt"] += 1
            elif as_of < received:
                results["receipt_after_audit_cutoff"] += 1
            else:
                results["invalid_receipt_time"] += 1
        except ARCHIVE_ERRORS:
            results["invalid_receipt_time"] += 1
    v51, v51_ids = _frozen_games(root, as_of, finals, "v51")
    v52, v52_ids = _frozen_games(root, as_of, finals, "v52")
    history = HistoryArchive(root, as_of) if history is None else history
    return {
        "as_of_utc": as_of.isoformat(),
        "v52_board_lock_registration": Routing.V52_START_UTC,
        "v52_daily_registration_sydney": Routing.V52_FROM_DAY,
        "V51": v51, "V52": v52,
        "matched_verified_grid_fixtures": len(v51_ids & v52_ids),
        "result_receipts": dict(results),
        "market_inventory": _archive_markets(root, as_of),
        "historical_result_receipts": history.summary(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=V.ROOT)
    parser.add_argument("--as-of", default=datetime.now(timezone.utc).isoformat())
    args = parser.parse_args()
    print(json.dumps(inventory(args.root, args.as_of), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
