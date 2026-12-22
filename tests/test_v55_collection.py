"""Pre-match collection: reasons, versions, retries, the pair's line-ups, and the shared allowance.

Offline: every provider answer is a fixture and every clock is controlled."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import shutil

import pytest

import api_football
import matchday_site
import update_saved_forecasts as U
import v47_pro_five as V
import v51_full_evidence as F
import v51_research as R
import v51_sources as S
import v53_slate as Z
import v55_collection as C
import v55_pairs as P

REAL = Path(__file__).resolve().parents[1] / "data"
KO = datetime(2026, 12, 21, 15, tzinfo=timezone.utc)        # first kickoff; 22 Dec in Sydney
LOCK = KO - timedelta(minutes=60)
DAY = V.sydney_day(KO)


class Clock:
    def __init__(self, now):
        self.now = now

    def __call__(self):
        return self.now


class Feed:
    """A provider double behind the real client: endpoint -> answer (or a function of the query)."""

    def __init__(self, clock, answers, takes=timedelta(0)):
        self.clock, self.answers, self.takes, self.calls = clock, answers, takes, []

    def __call__(self, key, endpoint, params, with_metadata=False, max_cache_age_seconds=None):
        self.calls.append((endpoint, dict(params)))
        self.clock.now += self.takes
        answer = self.answers.get(endpoint, [])
        answer = answer(params) if callable(answer) else answer
        if isinstance(answer, Exception):
            raise answer
        meta = {"cache_status": "network", "stale": False, "age_seconds": 0.0}
        if isinstance(answer, dict):
            answer, meta = answer["data"], {**meta, **answer["metadata"]}
        return {"data": answer, "metadata": meta}

    def asked(self, endpoint):
        return [p for e, p in self.calls if e == endpoint]


def client(root, clock, answers, *, job="live", limit=100, takes=timedelta(0), **kw):
    feed = Feed(clock, answers, takes)
    ledger = S.Ledger(root, clock.now, job, {"api_football": limit, "goal_api": 100})
    api = S.ApiFootball("key", ledger, request=feed, **kw)
    api.receipt_clock = clock
    return api, feed


def xi(team, n=11, start=0, **over):
    ids = over.get("ids") or [team * 100 + i for i in range(start, start + n)]
    return {"team": {"id": team}, "formation": "4-4-2",
            "startXI": [{"player": {"id": i, "name": f"P{i}"}} for i in ids]}


def leg(fid="1", home=1, away=2, kickoff=KO, league=39, **kw):
    return {"provider": "API-Football", "fixture_id": fid, "home_team": f"Home Town {fid}", "away_team": f"Away Park {fid}",
            "home_team_id": str(home), "away_team_id": str(away), "kickoff_utc": kickoff.isoformat(),
            "competition": "Test League", "league_id": league, **kw}


# --------------------------------------------------------------- 1. why information is missing

REASONS = [
    ([xi(1), xi(2)], "complete"),
    ([], "empty_response"),
    ([xi(1)], "one_team_only"),
    ([xi(1), xi(2, n=10)], "incomplete_starters"),
    ([xi(1), xi(2, ids=[200, 200, *range(202, 211)])], "repeated_player_ids"),
    ([xi(1), xi(2, ids=[None, *range(201, 211)])], "missing_player_ids"),
    ([xi(1), xi(9)], "team_mismatch"),
]


@pytest.mark.parametrize("answer, code", REASONS)
def test_every_line_up_answer_gets_its_reason_and_only_two_full_elevens_count(tmp_path, answer, code):
    clock = Clock(LOCK - timedelta(minutes=20))
    api, _ = client(tmp_path, clock, {"/fixtures/lineups": answer})
    log = C.Log(tmp_path, clock.now, "live")
    got = S.capture_lineups(tmp_path, leg(), clock.now, api=api, log=log, cutoff=LOCK, league_id=39)
    assert got["api_football"] == code and got["found"] is (code == "complete")
    part = S.latest_part(tmp_path, "1", "lineups", clock.now)
    assert part["outcome"] == code and bool(part["teams"]) is (code == "complete")
    assert S.parse_lineups(answer, 1, 2) == part["teams"]             # the strict rule itself is unchanged
    log.save()
    row = C.log_rows(tmp_path)[0]
    assert row["outcome"] == code and row["source"] == "api_football" and row["endpoint"] == "/fixtures/lineups"
    assert row["minutes_to_cutoff"] == 20.0 and row["minutes_to_kickoff"] == 80.0 and row["cache_age_seconds"] == 0.0
    text = json.dumps(C.log_rows(tmp_path))
    assert "P10" not in text and "Home Town" not in text and "key" not in text.replace("_key", "")


def test_an_unsupported_league_is_named_as_such_only_when_the_provider_said_so(tmp_path):
    rows = [{"league": {"id": 202}, "seasons": [{"year": 2026, "current": True, "coverage": {
        "fixtures": {"lineups": False, "statistics_fixtures": False}, "injuries": False}}]},
        {"league": {"id": 39}, "seasons": [{"year": 2026, "current": True, "coverage": {
            "fixtures": {"lineups": True, "statistics_fixtures": True}, "injuries": True}}]}]
    clock = Clock(LOCK - timedelta(minutes=20))
    api, _ = client(tmp_path, clock, {})
    before = S.capture_lineups(tmp_path, leg("5", league=202), clock.now, api=api, league_id=202)
    assert before["api_football"] == "empty_response"                 # nothing known about the league yet
    S.store_league_coverage(tmp_path, rows, clock.now)
    log = C.Log(tmp_path, clock.now, "live")
    got = S.capture_lineups(tmp_path, leg("6", league=202), clock.now, api=api, league_id=202, log=log, cutoff=LOCK)
    assert got["api_football"] == "unsupported_competition" and log.rows[0][C.COLUMNS.index("season")] == 2026
    # Known only from its own receipt time, kept once while unchanged.
    assert S.league_coverage(tmp_path, 202, clock.now - timedelta(minutes=1)) == {}
    S.store_league_coverage(tmp_path, rows, clock.now + timedelta(hours=6))
    assert len(S._coverage_files(tmp_path)) == 1


def test_league_directory_is_asked_once_a_day(tmp_path):
    clock = Clock(LOCK)
    rows = [{"league": {"id": 39}, "seasons": [{"year": 2026, "current": True, "coverage": {"fixtures": {}, "injuries": True}}]}]
    api, feed = client(tmp_path, clock, {"/leagues": rows})
    for hours in (0, 1, 23, 25):
        S.refresh_league_coverage(tmp_path, api, LOCK + timedelta(hours=hours))
        clock.now = LOCK + timedelta(hours=hours)
    assert len(feed.asked("/leagues")) == 2


def injuries(*teams):
    return [{"team": {"id": t}, "player": {"id": 7, "name": "X", "type": "Missing Fixture", "reason": "Knee"}} for t in teams]


def test_an_empty_injury_list_is_never_a_fully_fit_squad(tmp_path):
    empty, full = ({"teams": S.parse_injuries(d, 1, 2), "rows": len(d)} for d in ([], injuries(1)))
    covered, not_covered = {"injuries": True}, {"injuries": False}
    assert S.injury_status(None, covered) == "not_checked"
    assert S.injury_status(empty, covered) == "none_reported"
    assert S.injury_status(empty, not_covered) == "feed_not_covered"
    assert S.injury_status(empty, {}) == "feed_unknown"
    assert S.injury_status(full, not_covered) == "reported"
    assert S.injury_status({"teams": {"home": [], "away": []}, "rows": 3}, covered) == "team_mismatch"
    say = {s: matchday_site._injuries({"status": s, "home": [], "away": []}) for s in
           ("none_reported", "feed_not_covered", "feed_unknown", "not_checked")}
    assert [s for s, text in say.items() if "none reported" in text] == ["none_reported"]
    assert not any("fit" in text for text in say.values())
    assert matchday_site._injuries({"found": True, "home_missing": 0}) is None      # records without a status stay silent
    S.save_part(tmp_path, "live", "1", "injuries", empty, LOCK - timedelta(minutes=5))
    ev = S.evidence(tmp_path, leg(), LOCK, league_id=39)
    assert ev["injuries"]["status"] == "feed_unknown" and ev["injuries"]["found"] is True
    kinds = [w["kind"] for w in F.evidence_quality(ev, {})["warnings"]]
    assert "injuries_unknown" in kinds


def test_a_provider_error_is_not_stored_as_an_empty_answer(tmp_path):
    clock = Clock(LOCK - timedelta(minutes=20))
    stale = {"data": [], "metadata": {"cache_status": "stale_fallback", "stale": True, "age_seconds": 700}}
    for answer, code in ((RuntimeError("down"), "provider_error:RuntimeError"), (stale, "stale_cache_after_provider_error")):
        api, _ = client(tmp_path, clock, {"/fixtures/lineups": answer})
        log = C.Log(tmp_path, clock.now, "live")
        assert S.capture_lineups(tmp_path, leg(), clock.now, api=api, log=log, cutoff=LOCK)["api_football"] == code
        assert S.latest_part(tmp_path, "1", "lineups", clock.now) is None and log.rows[-1][-3] == code
        S.capture_lineups(tmp_path, leg(), clock.now, api=api, log=log, cutoff=LOCK)
        assert len(log.rows) == 1                                     # not hammered within the same run


def test_old_records_with_an_empty_result_stay_unknown(tmp_path):
    S.save_part(tmp_path, "live", "1", "lineups", {"teams": {}, "source": "api_football"}, LOCK - timedelta(minutes=8))
    assert C.lineup_state(tmp_path, leg(), LOCK)["reason"] == "unknown_old_record"
    assert C.lineup_state(tmp_path, leg("2", kickoff=KO + timedelta(hours=5)), LOCK)["reason"] == "own_kickoff_too_far"
    assert C.lineup_state(tmp_path, leg("3"), LOCK)["reason"] == "not_checked"


# --------------------------------------------------------------- 2. statistics: versions and bounded retries

def stat_item(fid, home="1.4", away="0.6", empty=False, status="FT"):
    def team(tid, value):
        rows = [{"type": "Shots on Goal", "value": 4}] + ([{"type": "expected_goals", "value": value}] if value else [])
        return {"team": {"id": tid}, "statistics": rows}
    return {"fixture": {"id": int(fid), "status": {"short": status}}, "teams": {"home": {"id": 1}, "away": {"id": 2}},
            "statistics": [] if empty else [team(1, home), team(2, away)], "lineups": [], "players": []}


def history(root, n=30, league=39, xg=30, stats=30, played=KO - timedelta(days=3)):
    """``n`` finished matches of one league, ``stats`` with statistics and ``xg`` of them with xG."""
    games = [[str(1000 + i), (played - timedelta(days=3 * i)).isoformat(), "1", "2", 1, 0, league] for i in range(n)]
    for key in (f"league_{league}_2026", "team_1_2026", "team_2_2026"):
        S._write(S.base(root) / "cache_live" / f"{key}.json",
                 {"key": key, "fetched_at_utc": (played + timedelta(hours=5)).isoformat(), "games": games, "names": {}})
    for i, g in enumerate(games):
        teams = {} if i >= stats else {s: {"shots": 9.0, **({"xg": 1.0} if i < xg else {"xg": None})} for s in ("home", "away")}
        S.store_statistics(root, g[0], {"teams": teams, "players": {}, "source": "test"}, played + timedelta(hours=6), "research")
    return {g[0]: (g[1], league) for g in games}


def test_an_empty_answer_is_followed_by_a_valid_one_and_both_keep_their_receipt_times(tmp_path):
    games = history(tmp_path)
    fid, first = "500", KO - timedelta(days=2)
    games[fid] = ((KO - timedelta(days=2, hours=4)).isoformat(), 39)
    S.store_statistics(tmp_path, fid, {"teams": {}, "players": {}, "source": "test"}, first, "live")
    assert S.stats_due(tmp_path, fid, first + timedelta(hours=23), kickoff=games[fid][0], league_id=39) == (False, "waiting")
    clock = Clock(first + timedelta(hours=25))
    api, feed = client(tmp_path, clock, {"/fixtures": [stat_item(fid)]})
    out = S.fixture_details(tmp_path, api, [fid], clock.now, job="live", games=games)
    assert out["retried"] == out["filled_by_retry"] == 1 and len(feed.calls) == 1
    # Each forecast reads the newest usable version it could have had; the empty one is not deleted.
    assert S.stats_record(tmp_path, fid, clock.now)["teams"]["home"]["xg"] == 1.4
    early = S.stats_record(tmp_path, fid, clock.now - timedelta(seconds=1))
    assert early["teams"] == {} and early["fetched_at_utc"] == first.isoformat()
    saved = json.loads((S.base(tmp_path) / "cache_live" / f"stats_{fid}.json").read_text())
    assert [v["fetched_at_utc"] for v in saved["versions"]] == [first.isoformat()]
    # Complete now: never asked again.
    S.fixture_details(tmp_path, api, [fid], clock.now + timedelta(days=9), job="live", games=games)
    assert len(feed.calls) == 1


def test_a_later_answer_never_enters_an_earlier_forecast_and_an_empty_one_never_replaces_a_usable_one(tmp_path):
    games = history(tmp_path, xg=29)                  # match 1029 has statistics without xG
    fid, at = "1000", LOCK
    old = S.stats_record(tmp_path, fid)
    S.store_statistics(tmp_path, fid, {"teams": {"home": {"xg": 9.0}, "away": {"xg": 9.0}}, "players": {}}, at + timedelta(minutes=1), "live")
    ev = S.evidence(tmp_path, leg(), at, league_id=39)
    assert ev["stats"][fid]["home"]["xg"] == 1.0                       # research received later stays out
    assert S.evidence(tmp_path, leg(), at + timedelta(minutes=2), league_id=39)["stats"][fid]["home"]["xg"] == 9.0
    for job in ("live", "research"):
        S.store_statistics(tmp_path, fid, {"teams": {}, "players": {}}, at + timedelta(hours=2), job)
    assert S.cached(tmp_path, f"stats_{fid}")["teams"]["home"]["xg"] == 9.0
    # The same holds for the reader before this change, so going back to it loses nothing.
    S.store_statistics(tmp_path, "1029", {"teams": {}, "players": {}}, at + timedelta(hours=3), "live")
    files = [S._read(folder / "stats_1029.json") for folder in S._cache_dirs(tmp_path)]
    assert max(files, key=lambda r: r["fetched_at_utc"])["teams"] and S.stats_history(tmp_path, "1029")[0] == 1
    assert S.stats_record(tmp_path, fid, at)["fetched_at_utc"] == old["fetched_at_utc"]
    assert ev["xg_coverage"]["home"] == {"recent_matches": 20, "with_statistics": 20, "measured_xg": 20}
    assert games


def test_retries_stop_after_two_over_both_workers(tmp_path):
    games = history(tmp_path)
    fid, t = "500", KO - timedelta(days=6)
    games[fid] = ((t - timedelta(hours=4)).isoformat(), 39)
    S.store_statistics(tmp_path, fid, {"teams": {}, "players": {}}, t, "research")
    clock, asked = Clock(t), 0
    for hours, job in ((1, "live"), (25, "live"), (26, "research"), (60, "research"), (98, "research"), (99, "live"), (900, "live")):
        clock.now = t + timedelta(hours=hours)
        api, feed = client(tmp_path, clock, {"/fixtures": [stat_item(fid, empty=True)]}, job=job)
        S.fixture_details(tmp_path, api, [fid], clock.now, job=job, games=games)
        asked += len(feed.calls)
    assert asked == 2 and S.stats_history(tmp_path, fid)[0] == 2       # at 25 h by one worker, at 98 h by the other
    assert S.stats_retry_hours({"V51_STATS_RETRY_HOURS": "6,12"}) == (6.0, 12.0)
    assert S.stats_retry_hours({"V51_STATS_RETRY_HOURS": "x"}) == S.STATS_RETRY_HOURS


def test_no_retry_where_the_league_has_no_statistics_or_no_xg(tmp_path):
    late = KO + timedelta(days=4)
    games = history(tmp_path, league=202, stats=0, xg=0)
    assert S.stats_due(tmp_path, "1000", late, kickoff=games["1000"][0], league_id=202) == (False, "league_not_covered")
    other = tmp_path / "b"
    games = history(other, league=186, stats=20, xg=0)                 # statistics, but never expected goals
    assert S.stats_due(other, "1000", late, kickoff=games["1000"][0], league_id=186) == (False, "league_xg_not_observed")
    assert S.stats_due(other, "1025", KO + timedelta(days=2), kickoff=(KO - timedelta(days=3)).isoformat(),
                       league_id=186) == (True, "empty_answer")
    # The provider's statistics flag alone is not evidence of xG.
    S.store_league_coverage(other, [{"league": {"id": 186}, "seasons": [{"year": 2026, "current": True, "coverage": {
        "fixtures": {"statistics_fixtures": True}}}]}], KO)
    assert S.stats_due(other, "1000", late, kickoff=games["1000"][0], league_id=186)[1] == "league_xg_not_observed"
    third = tmp_path / "c"
    games = history(third, xg=29)
    assert S.stats_due(third, "1029", late, kickoff=(KO - timedelta(days=3)).isoformat(), league_id=39) == (True, "xg_missing")
    assert S.stats_due(third, "1029", late, kickoff=games["1029"][0], league_id=39) == (False, "too_old")


def test_the_stored_empty_example_is_tunisian_and_is_not_asked_again():
    """stats_1607481, stored empty on 13 Dec 2026: 68 of the league's 70 recent answers are empty."""
    rec = S.cached(REAL, "stats_1607481")
    assert rec["empty"] is True and rec["fetched_at_utc"].startswith("2026-12-13T07:59:17")
    now = datetime(2026, 12, 20, 0, 10, tzinfo=timezone.utc)
    seen = S.observed_statistics(REAL, 202, now)
    assert seen["answered"] >= S.OBSERVED_MIN and seen["with_xg"] == 0
    assert S.stats_due(REAL, "1607481", now, kickoff="2026-11-28T13:00:00+00:00", league_id=202) == (False, "league_not_covered")


def test_ids_missing_from_a_batch_are_tracked_apart_and_the_rest_is_kept(tmp_path):
    clock = Clock(KO)
    ids = [str(i) for i in range(1, 24)]
    api, feed = client(tmp_path, clock, {"/fixtures": lambda p: [stat_item(f) for f in p["ids"].split("-") if f not in ("3", "22")]})
    out = S.fixture_details(tmp_path, api, ids + ids, KO, job="live")
    assert [len(p["ids"].split("-")) for p in feed.asked("/fixtures")] == [20, 3]          # unique, at most 20
    assert out["games"] == 21 and out["absent"] == 2 and set(S._absent(tmp_path)) == {"3", "22"}
    assert S.cached(tmp_path, "stats_3") is None
    S.fixture_details(tmp_path, api, ids, KO + timedelta(hours=1), job="research")
    assert len(feed.calls) == 2                                        # not asked again every cycle, by either job
    for hours in (25, 99, 300, 900):
        clock.now = KO + timedelta(hours=hours)
        S.fixture_details(tmp_path, api, ids, clock.now, job="live")
    assert [p["ids"] for p in feed.asked("/fixtures")[2:]] == ["3-22", "3-22"]


def test_an_entirely_empty_batch_is_a_fault_and_costs_no_match_its_retries(tmp_path):
    clock, ids = Clock(KO), [str(i) for i in range(1, 31)]
    api, feed = client(tmp_path, clock, {"/fixtures": []})
    assert S.fixture_details(tmp_path, api, ids, KO, job="live")["stopped"] == "empty_batch" and len(feed.calls) == 1
    feed.answers["/fixtures"] = lambda p: [stat_item(f) for f in p["ids"].split("-")]
    clock.now = KO + timedelta(minutes=10)
    assert S.fixture_details(tmp_path, api, ids[:20], clock.now, job="live")["requests"] == 0
    clock.now = KO + timedelta(minutes=61)
    assert S.fixture_details(tmp_path, api, ids[:20], clock.now, job="live")["games"] == 20 and S._absent(tmp_path) == {}


def test_only_a_retry_that_brought_something_new_counts_as_filled(tmp_path):
    """First live round, 20 Dec 2026: 24 of 24 were reported as filled, 15 had improved."""
    games = history(tmp_path)
    first = KO - timedelta(days=3)
    teams = {side: {"shots_on_target": 4.0} for side in ("home", "away")}
    before = {"501": {}, "502": teams, "503": teams, "504": {}, "505": {}}
    for fid, had in before.items():
        games[fid] = ((first - timedelta(hours=4)).isoformat(), 39)
        S.store_statistics(tmp_path, fid, {"teams": had, "players": {}}, first, "live")
    clock = Clock(first + timedelta(hours=30))
    later = {"501": stat_item("501", None, None),             # empty, now statistics without xG: filled
             "502": stat_item("502"),                         # xG was missing, now there: filled
             "503": stat_item("503", None, None),             # the same answer again: not filled
             "504": stat_item("504", empty=True),             # still empty: not filled
             "505": stat_item("505")}                         # empty, now complete: filled once
    api, _ = client(tmp_path, clock, {"/fixtures": list(later.values())})
    out = S.fixture_details(tmp_path, api, list(before), clock.now, job="live", games=games)
    assert out["retried"] == 5 and out["filled_by_retry"] == 3


def test_single_match_statistics_can_be_stored(tmp_path):
    """The one-match collector called a helper that did not exist and failed on every use."""
    clock = Clock(KO)
    api, _ = client(tmp_path, clock, {"/fixtures/statistics": stat_item("9")["statistics"]})
    assert S.match_statistics(tmp_path, api, "9", 1, 2, KO) is True
    assert S.stats_record(tmp_path, "9")["teams"]["away"]["xg"] == 0.6 and S.match_statistics(tmp_path, api, "9", 1, 2, KO) is False


def test_research_back_fill_retries_recent_incomplete_matches_after_the_missing_ones(tmp_path, monkeypatch):
    games = history(tmp_path, xg=20, stats=28)                         # 1028, 1029 empty but old
    S.store_statistics(tmp_path, "1001", {"teams": {}, "players": {}}, KO - timedelta(days=3), "live")
    asked = {}
    monkeypatch.setattr(R.S, "fixture_details", lambda root, api, ids, now, **kw: asked.update(ids=ids, **kw) or {
        "games": 0, "requests": 0, "with_xg": 0})
    row = {"kickoff_utc": KO.isoformat(), "league_id": 39, "teams": ["1", "2"], "big": True, "day": DAY}
    class Api:
        ready = True
    R._match_statistics(tmp_path, [row], KO, Api(), {"errors": []}, 5, per_team=25)
    assert set(asked["games"]) == {str(1000 + i) for i in range(20, 25)} and asked["games"]["1020"][1] == 39
    assert games


# --------------------------------------------------------------- 3. both line-ups of the official pair

class Goal:
    """The fallback client's transport: one day list and one line-ups answer."""

    def __init__(self, clock, fixture, lineups, kickoff=None, takes=timedelta(0)):
        self.clock, self.lineups, self.calls, self.takes = clock, lineups, [], takes
        self.item = {"id": "g1", "homeTeam": {"name": fixture["home_team"]}, "awayTeam": {"name": fixture["away_team"]},
                     "date": (kickoff or V.utc(fixture["kickoff_utc"])).isoformat()}

    def get(self, url, params=None, timeout=None, headers=None):
        self.calls.append(url)
        self.clock.now += self.takes
        body = self.lineups if url.endswith("/lineups") else {"success": True, "data": [self.item], "pagination": {"hasMore": False}}

        class Reply:
            status_code = 200

            @staticmethod
            def json():
                return body
        return Reply()


def goal_xi(bench=True, n=11):
    def side(tag):
        return {"startingLineups": [{"lineupPlayer": f"{tag} Player {i}", "playerId": f"{tag}{i}"} for i in range(n)],
                "substitutes": [{"lineupPlayer": f"{tag} Sub", "playerId": f"{tag}s"}] if bench else []}
    return {"success": True, "data": {"home": side("h"), "away": side("a"), "hasLineups": True}}


def goal_client(root, clock, http, job="live", limit=100, **kw):
    ledger = S.Ledger(root, clock.now, job, {"api_football": 800, "goal_api": limit})
    goal = S.GoalApi("key", ledger, session=http, **kw)
    goal.receipt_clock = clock
    return goal


def official(root, legs, lock=None, day=DAY):
    """A real frozen official record, moved to these matches."""
    rec = json.loads((REAL / V.OUT_NAME / "v52_sets" / "2026-12-20.json").read_text())
    first = min(V.utc(x["kickoff_utc"]) for x in legs)
    for old, new in zip(rec["fixtures"], legs):
        old.update(new)
    rec.update(sydney_date=day, decision_cutoff_utc=(lock or first - timedelta(minutes=60)).isoformat())
    rec.pop("record_sha256")
    rec["record_sha256"] = V.digest(rec)
    path = Path(root) / V.OUT_NAME / "v52_sets" / f"{day}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec))
    return rec, path


def test_after_the_lock_the_fallback_is_used_for_either_match_but_kept_from_the_registered_windows(tmp_path):
    legs = [leg("1"), leg("2", 3, 4)]
    official(tmp_path, legs)
    clock = Clock(KO - timedelta(minutes=45))
    api, feed = client(tmp_path, clock, {"/fixtures/lineups": lambda p: [xi(1), xi(2)] if p["fixture"] == 1 else []}, job="v53")
    http = Goal(clock, legs[1], goal_xi())
    goal = goal_client(tmp_path, clock, http)
    got = Z.capture_for_windows(tmp_path, clock.now, {}, api=api, ledger=api.ledger, goal=goal)
    assert got["outcomes"] == {"1": ["complete", "not_needed"], "2": ["empty_response", "complete"]}
    assert got["lineups_found"] == 1 and got["fallback_found"] == 1
    at = clock.now
    assert C.lineup_state(tmp_path, legs[1], at)["source"] == "goal_api"
    # The registered 40- and 20-minute windows keep API-Football's answers only.
    assert S.evidence(tmp_path, legs[1], at)["lineups"]["found"] is False
    assert S.evidence(tmp_path, legs[0], at)["lineups"]["found"] is True
    # Nothing is asked again: complete elevens are kept, the rest waits for the retry interval.
    calls = len(feed.calls), len(http.calls)
    clock.now += timedelta(minutes=5)
    Z.capture_for_windows(tmp_path, clock.now, {}, api=api, ledger=api.ledger, goal=goal)
    assert (len(feed.calls), len(http.calls)) == calls
    clock.now += timedelta(minutes=4)
    Z.capture_for_windows(tmp_path, clock.now, {}, api=api, ledger=api.ledger, goal=goal)
    assert len(feed.asked("/fixtures/lineups")) == 3 and len(http.calls) == calls[1]


@pytest.mark.parametrize("lineups, kickoff, code", [
    (goal_xi(), KO + timedelta(hours=2), "fallback_match_not_found"),
    (goal_xi(bench=False), None, "probable_eleven_only"),
    (goal_xi(n=0), None, "empty_response"),
    (goal_xi(n=9), None, "incomplete_starters"),
])
def test_a_fallback_answer_for_another_match_or_a_probable_eleven_never_counts(tmp_path, lineups, kickoff, code):
    clock = Clock(KO - timedelta(minutes=45))
    http = Goal(clock, leg(), lineups, kickoff=kickoff)
    got = S.capture_lineups(tmp_path, leg(), clock.now, goal=goal_client(tmp_path, clock, http), goal_part=S.LATE_GOAL_PART)
    assert got["goal_api"] == code and not got["found"] and not C.lineup_state(tmp_path, leg(), clock.now)["found"]


def test_probable_elevens_saved_before_the_bench_rule_are_judged_again():
    path = next((REAL / V.OUT_NAME / "v51" / "evidence" / "1557519").glob("goal_api_20261219T110405Z.json"))
    rec = json.loads(path.read_text())
    assert rec["lineups"] and S.confirmed_goal_lineups(rec) == {}


def test_a_response_that_spans_the_cutoff_belongs_to_the_later_time(tmp_path):
    clock = Clock(LOCK - timedelta(seconds=5))
    api, _ = client(tmp_path, clock, {"/fixtures/lineups": [xi(1), xi(2)]}, takes=timedelta(seconds=9))
    log = C.Log(tmp_path, LOCK, "live")
    got = S.capture_lineups(tmp_path, leg(), clock.now, api=api, log=log, cutoff=LOCK)
    assert got["api_football"] == "late_arrival" and log.rows[0][C.COLUMNS.index("minutes_to_cutoff")] == -0.1
    assert S.evidence(tmp_path, leg(), LOCK)["lineups"]["found"] is False
    state = C.lineup_state(tmp_path, leg(), LOCK)
    assert not state["found"] and state["published_later"]["minutes_after_this_instant"] == 0.1


def test_the_official_pair_is_asked_before_squads_and_histories_and_only_once(tmp_path, monkeypatch):
    legs = [leg("1"), leg("2", 3, 4)]
    clock = Clock(LOCK - timedelta(minutes=12))
    api, feed = client(tmp_path, clock, {"/fixtures/lineups": []}, takes=timedelta(seconds=1))
    pair = (KO, {"row": {"forecast": legs[0]}}, {"row": {"forecast": legs[1]}})
    monkeypatch.setattr(F, "_official_refresh", lambda *a, **k: [pair])
    monkeypatch.setattr(S, "refresh_odds", lambda root, api, f, now: api.get("/odds", {"fixture": f["fixture_id"]}) is not None)
    report = {"legs": 0, "new_lists": 0, "new_parts": {}, "odds_refreshed": 0, "errors": []}
    F.collect(tmp_path, clock.now, {"big": {}, "world": {}}, {}, api, None, report)
    order = [(e, str(p.get("fixture"))) for e, p in feed.calls]
    assert order[:4] == [("/odds", "1"), ("/odds", "2"), ("/fixtures/lineups", "1"), ("/fixtures/lineups", "2")]
    assert len(feed.asked("/fixtures/lineups")) == 2 and not report["errors"]        # the later step of the cycle does not repeat them
    assert {e for e, _ in order[4:]} >= {"/players", "/injuries"}


def test_statistics_of_the_four_official_teams_come_before_background_work(tmp_path):
    games = history(tmp_path, n=25)
    for fid in ("1000", "1001"):
        (S.base(tmp_path) / "cache_research" / f"stats_{fid}.json").unlink()
    clock = Clock(LOCK - timedelta(hours=8))
    api, feed = client(tmp_path, clock, {"/fixtures": lambda p: [stat_item(f) for f in p["ids"].split("-")]})
    report = {}
    pair = (KO, {"row": {"forecast": leg("1")}}, {"row": {"forecast": leg("2")}})
    F.official_statistics(tmp_path, clock.now, [pair], api, report)
    assert [p["ids"] for p in feed.asked("/fixtures")] == ["1000-1001"] and report["official_statistics"]["with_xg"] == 2
    assert games


# --------------------------------------------------------------- prospective pair report

def run_pair(root, legs, found_at):
    """Walk the loop's clock over the last 90 minutes; ``found_at``: {fixture: minutes before its kickoff}."""
    rec, path = official(root, legs)
    first = P.first_kickoff(rec)
    P.registered_from(root, first - timedelta(hours=9))
    kick = {x["fixture_id"]: V.utc(x["kickoff_utc"]) for x in legs}
    teams = {x["fixture_id"]: (int(x["home_team_id"]), int(x["away_team_id"])) for x in legs}
    clock = Clock(first - timedelta(minutes=59))

    def answer(p):
        fid = str(p["fixture"])
        ready = found_at.get(fid) is not None and clock.now >= kick[fid] - timedelta(minutes=found_at[fid])
        return [xi(teams[fid][0]), xi(teams[fid][1])] if ready else []
    before = path.read_bytes()
    P.freeze(root, clock.now)
    while clock.now < first + timedelta(minutes=2):
        api, _ = client(root, clock, {"/fixtures/lineups": answer}, job="v53")
        Z.capture_for_windows(root, clock.now, {}, api=api, ledger=api.ledger)
        P.freeze(root, clock.now)
        clock.now += timedelta(minutes=4)
    assert path.read_bytes() == before
    return rec, clock.now


def test_same_kickoff_pair_is_complete_at_twenty_minutes_and_a_staggered_one_is_not(tmp_path):
    same, apart = tmp_path / "same", tmp_path / "apart"
    _, now = run_pair(same, [leg("1"), leg("2", 3, 4)], {"1": 31, "2": 31})
    got = P.report(same, now)["snapshots"]
    assert [got[m]["same_kickoff"]["both_lineups"] for m in ("60", "40", "20")] == [0, 0, 1]
    second = leg("2", 3, 4, kickoff=KO + timedelta(hours=4))
    _, now = run_pair(apart, [leg("1"), second], {"1": 31, "2": 31})
    got = P.report(apart, now)["snapshots"]
    assert got["20"]["staggered"]["both_lineups"] == 0 and got["20"]["staggered"]["legs_with_lineups"] == 1
    assert got["20"]["staggered"]["why"] == {"api_football": 1, "own_kickoff_too_far": 1}
    # The second match's later line-up is never borrowed for the first match's instant.
    S.save_part(apart, "live", "2", "lineups", {"teams": {"home": {"ids": ["1"]}, "away": {"ids": ["2"]}}}, KO + timedelta(hours=3, minutes=31))
    assert P.report(apart, KO + timedelta(hours=5))["snapshots"]["20"]["staggered"]["both_lineups"] == 0


def test_missed_snapshots_and_missing_days_are_kept_with_their_reason(tmp_path):
    rec, _ = official(tmp_path, [leg("1"), leg("2", 3, 4)])
    P.registered_from(tmp_path, KO - timedelta(days=3))
    done = P.freeze(tmp_path, KO - timedelta(minutes=15))
    assert done == [(DAY, 60, "missed"), (DAY, 40, "missed"), (DAY, 20, "frozen")]
    files = {p: p.read_bytes() for p in (P.base(tmp_path) / "snapshots").glob("*.json")}
    assert P.freeze(tmp_path, KO - timedelta(minutes=1)) == [] and all(p.read_bytes() == b for p, b in files.items())
    out = P.report(tmp_path, KO + timedelta(days=1))
    assert out["snapshots"]["60"]["missed"] == 1 and "2026-12-20" in out["days_without_an_official_pair"]
    assert out["accuracy"]["same_kickoff"] == {"status": "sealed", "opens": "2027-03-13"}
    assert json.loads((P.base(tmp_path) / "snapshots" / f"{DAY}_40.json").read_text())["late_by_minutes"] == 25.0


def test_days_locked_before_registration_never_enter(tmp_path):
    official(tmp_path, [leg("1"), leg("2", 3, 4)])
    assert P.freeze(tmp_path, LOCK + timedelta(minutes=3)) == []
    assert P.report(tmp_path, KO)["official_days"] == 0


# --------------------------------------------------------------- 4. the daily allowance

def test_a_per_minute_refusal_and_an_empty_day_are_told_apart(tmp_path):
    now = datetime(2026, 12, 21, 18, tzinfo=timezone.utc)
    for fields, kind, until in ((["rateLimit"], "per_minute", now + timedelta(seconds=65)),
                                (["requests"], "daily", datetime(2026, 12, 22, tzinfo=timezone.utc)),
                                ([], "unknown", now + timedelta(minutes=20))):
        root = tmp_path / kind
        api, _ = client(root, Clock(now), {"/fixtures/lineups": api_football._quota_error("x", fields)})
        assert api.get("/fixtures/lineups", {"fixture": 1}) is None
        assert V.utc(api.ledger.paused["api_football"]) == until and api.ledger.refusals["api_football"][kind]["count"] == 1
        api.ledger.save()
        again = S.Ledger(root, now + timedelta(minutes=5), "live", {"api_football": 100})
        assert again.blocked("api_football") is (kind != "per_minute")
        assert C.refusals(root, "2026-12-21")[kind]["first_at_utc"] == now.isoformat()
        # UTC rollover: the provider's new day starts without yesterday's pause or counts.
        fresh = S.Ledger(root, datetime(2026, 12, 22, 0, 1, tzinfo=timezone.utc), "live", {"api_football": 100})
        assert not fresh.blocked("api_football") and fresh.used("api_football") == 0


def test_client_reads_the_cause_from_field_names_and_headers_only(tmp_path, monkeypatch):
    assert api_football.quota_kind(["rateLimit"]) == "per_minute" and api_football.quota_kind(["requests"]) == "daily"
    assert api_football.quota_kind(headers={"x-ratelimit-requests-remaining": "0"}) == "daily"
    assert api_football.quota_kind(headers={"X-RateLimit-Remaining": "0", "x-ratelimit-requests-remaining": "90"}) == "per_minute"
    assert api_football.quota_kind() == "unknown"
    monkeypatch.setattr(api_football, "CACHE", tmp_path)
    monkeypatch.setattr(api_football, "_QUOTA_BLOCK_UNTIL", {})
    monkeypatch.setattr(api_football, "_QUOTA_BLOCK_KIND", {})

    class Reply:
        status_code, headers = 200, {}

        def raise_for_status(self):
            pass

        def json(self):
            return {"errors": {"rateLimit": "Too many requests. secret-account-text"}}
    monkeypatch.setattr(api_football.requests, "get", lambda *a, **k: Reply())
    for _ in range(2):
        with pytest.raises(api_football.ProviderQuotaError) as err:
            api_football._request("k", "/odds", {"fixture": 1})
        assert err.value.quota_kind == "per_minute" and "secret" not in str(err.value)
    assert max(api_football._QUOTA_BLOCK_UNTIL.values()) - __import__("time").time() < 66


def test_the_last_share_of_the_day_is_for_the_pair_then_for_results():
    mode = lambda used: C.account_mode({"used_today": used, "limit_day": 7500})
    assert [mode(u) for u in (6374, 6375, 7349, 7350, 7500)] == ["normal", "urgent_only", "urgent_only", "results_only", "results_only"]
    assert C.account_mode({"error": "OSError"}) == "normal" and C.account_mode(None) == "normal"


@pytest.mark.parametrize("used, urgent", [(6400, True), (7400, False), (100, None)])
def test_background_work_stops_before_the_official_pair(tmp_path, monkeypatch, used, urgent):
    """19 Dec 2026, from 14:55 UTC: at 85% of the day the pair's own last refresh stopped as well."""
    clock = Clock(LOCK - timedelta(minutes=10))
    api, feed = client(tmp_path, clock, {}, limit=800)
    api.ledger.counts["api_football"] = 2300
    monkeypatch.setattr(F, "_api_clients", lambda *a: (api.ledger, api, None))
    monkeypatch.setattr(F.S, "account_status", lambda a: {"used_today": used, "limit_day": 7500, "active": True})
    seen = {}

    def collect(root, now, universes, weights, client_, goal, report, log=None):
        seen["api"] = client_
        if client_ is not None:
            seen["background"] = client_.ready and client_.get("/players", {}) is not None
            client_.priority = True
            seen["pair"] = client_.get("/fixtures/lineups", {"fixture": 1}) is not None
            client_.priority = False
    monkeypatch.setattr(F, "collect", collect)
    out = F.freeze(root=tmp_path, now=clock.now, publish=True, environ={}, worldwide=False)
    if urgent is False:
        assert seen["api"] is None and out["account_mode"] == "results_only"
    elif urgent:
        assert seen["pair"] is True and seen["background"] is False and out["api_football_paused"]
    row = json.loads((S.base(tmp_path) / "account_usage" / "2026-12-21.json").read_text())["rows"][0]
    assert row["used"] == used and row["mode"] == out["account_mode"]


def test_fallback_requests_are_kept_for_the_official_pair(tmp_path):
    clock = Clock(KO - timedelta(minutes=70))
    goal = goal_client(tmp_path, clock, Goal(clock, leg(), goal_xi()), limit=20, reserve=16)
    for _ in range(4):
        assert goal.get("/fixtures/g1/lineups")
    assert goal.get("/fixtures/g1/lineups") is None and goal.last["outcome"] == "budget_exhausted"
    got = S.capture_lineups(tmp_path, leg("7"), clock.now, goal=goal)
    assert got["goal_api"] == "budget_exhausted" and not got["goal_asked"]
    assert S.latest_part(tmp_path, "7", "goal_api", clock.now) is None
    goal.priority = True
    assert S.capture_lineups(tmp_path, leg(), clock.now, goal=goal)["goal_api"] == "complete"


def test_late_fallback_requests_count_in_the_one_shared_allowance(tmp_path):
    now = KO - timedelta(minutes=45)
    live = S.Ledger(tmp_path, now, "live", {"api_football": 2400, "goal_api": 100})
    live.counts.update(api_football=900, goal_api=97)
    live.save()
    env = {"API_FOOTBALL_KEY": "k", "GOAL_API_KEY": "g", "GOAL_API_ENABLED": "true"}
    api, ledger, goal, shared, stopped = Z._late_clients(tmp_path, now, env)
    goal.http = Goal(Clock(now), leg(), goal_xi())
    assert stopped is None and sum(goal.get("/fixtures/g1/lineups") is not None for _ in range(9)) == 3
    saved = S._read(live.path)
    assert saved["counts"] == {"api_football": 900, "goal_api": 100} and saved["limits"]["api_football"] == 2400
    assert ledger.used("api_football") == 0


def test_reconciliation_shows_what_no_ledger_explains_and_when(tmp_path):
    day = "2026-12-21"
    ledger = S.Ledger(tmp_path, KO, "live", {"api_football": 2400})
    ledger.autosave = True
    start = datetime(2026, 12, 21, 1, tzinfo=timezone.utc)
    for i, (ours, others) in enumerate(((10, 0), (10, 853), (10, 5))):
        for _ in range(ours):
            ledger.take("api_football")
        used = sum((10, 10, 10)[:i + 1]) + sum((0, 853, 5)[:i + 1])
        C.note_usage(tmp_path, start + timedelta(minutes=6 * i), {"used_today": used, "limit_day": 7500})
    got = C.reconcile(tmp_path, day)
    assert got["account_used"] == 888 and got["tracked"] == 30 and got["untracked"] == 858
    assert [j["unexplained"] for j in got["untracked_rises"]] == [853] and not got["daily_allowance_exhausted"]
    U.note_requests(datetime(2026, 12, 21, 1, 3, tzinfo=timezone.utc), {}, root=tmp_path / C.RESCORE_DIR)
    ledger.refused("api_football", "daily", at=KO)
    ledger.save()
    assert C.reconcile(tmp_path, day)["daily_allowance_exhausted"] is True


def test_a_re_scoring_pass_leaves_its_own_count(tmp_path, monkeypatch):
    monkeypatch.setattr(api_football, "_NETWORK", {"/fixtures": 870, "/status": 1, "/odds": 4})
    path = U.note_requests(KO, {"/fixtures": 20, "/odds": 4}, root=tmp_path / C.RESCORE_DIR)
    assert json.loads(path.read_text())["passes"][0]["by_endpoint"] == {"/fixtures": 850}
    assert C.ledger_totals(tmp_path, "2026-12-21") == {"saved-forecast re-scoring": 850}
    assert U.note_requests(KO, {"/fixtures": 870, "/odds": 4, "/status": 0}, root=tmp_path / "x") is None


def test_a_job_stopped_by_its_time_limit_still_leaves_its_count(tmp_path):
    ledger = S.Ledger(tmp_path, KO, "live", {"api_football": 5})
    ledger.autosave = True
    assert all(ledger.take("api_football") for _ in range(3))          # never saved by hand
    assert S.Ledger(tmp_path, KO, "live", {"api_football": 5}).used("api_football") == 3


# --------------------------------------------------------------- nothing frozen changes

def digest(folder):
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(folder).rglob("*.json"))}


def test_repeated_runs_leave_every_frozen_record_byte_for_byte(tmp_path):
    for name in ("v52_sets", "v53", "v51_sets"):
        shutil.copytree(REAL / V.OUT_NAME / name, tmp_path / V.OUT_NAME / name)
    frozen = digest(tmp_path / V.OUT_NAME)
    now = datetime(2026, 12, 19, 12, 20, tzinfo=timezone.utc)          # between the lock and kickoff of 20 Dec's pair
    clock = Clock(now)
    for _ in range(3):
        api, _ = client(tmp_path, clock, {"/fixtures/lineups": []}, job="v53")
        Z.capture_for_windows(tmp_path, clock.now, {}, api=api, ledger=api.ledger)
        P.freeze(tmp_path, clock.now)
        C.historical(tmp_path, "2026-12-14", "2026-12-20")
        clock.now += timedelta(minutes=5)
    after = digest(tmp_path / V.OUT_NAME)
    assert {k: after[k] for k in frozen} == frozen


def test_every_official_record_is_intact_with_exactly_five_different_joint_scores():
    records = C.official_records(REAL)
    assert {"2026-12-14", "2026-12-20"} <= set(records)
    for day, rec in records.items():
        assert V.digest({k: v for k, v in rec.items() if k != "record_sha256"}) == rec["record_sha256"]
        lines = [(x["score1"], x["score2"]) for x in rec["five"]["lines"]]
        assert len(lines) == 5 == len(set(lines)) and len(rec["fixtures"]) == 2
        assert min(V.utc(f["kickoff_utc"]) for f in rec["fixtures"]) - V.utc(rec["decision_cutoff_utc"]) == timedelta(minutes=60)


def test_the_seven_days_are_reported_as_they_were():
    got = C.historical(REAL, "2026-12-14", "2026-12-20")
    s = got["summary"]
    assert got["kind"] == "historical_diagnostic" and s["days"] == 7 and s["legs"] == 14
    assert s["legs_with_lineups_at_cutoff"] == 0 and s["legs_with_xg_component"] == 11
    assert s["injury_status"] == {"feed_unknown": 8, "reported": 6}    # eight empty lists, none of them "fit"
    assert s["same_kickoff_days"] == 4 and s["gaps_minutes"] == [180, 240, 1005]
    reasons = [x["lineups"]["reason"] for d in got["days"].values() for x in d["legs"]]
    assert reasons.count("own_kickoff_too_far") == 3 and reasons.count("unknown_old_record") == 11
    assert got["missed_or_skipped_days"] == {}


def test_registered_protocols_are_unchanged():
    root = Path(__file__).resolve().parents[1]
    slate = json.loads((REAL / V.OUT_NAME / "v53" / "slates" / "2026-12-20.json").read_text())
    assert Z._sha(Z.PROTOCOL) == slate["protocol_sha256"] and Z.VERSION == slate["version"]
    assert Z.REVIEW_DAY == P.REVIEW_DAY == json.loads((root / "research" / "v55_lineup_timing_protocol.json").read_text())["review_day"]


# --------------------------------------------------------------- 23 Dec 2026: an answer is fixed at its own instant

@pytest.mark.parametrize("stats, answer", [(4, (False, "league_not_covered")), (5, (True, "empty_answer")), (6, (True, "empty_answer"))])
def test_the_five_percent_line_itself_counts_as_covered(tmp_path, stats, answer):
    """100 answered matches: 4% is below the line, exactly 5% and 6% are not."""
    late, played = KO + timedelta(days=4), KO - timedelta(days=3)
    games = history(tmp_path, n=100, league=202, stats=stats, xg=0, played=played)
    monkey = "1099"                                   # an empty one, asked about as a recent match
    seen = S.observed_statistics(tmp_path, 202, late)
    since = sum(V.utc(ko) >= late - S.OBSERVED_DAYS for ko, _ in games.values())
    assert since < 100 and seen["answered"] == since  # the half-year window limits which matches count
    dense = tmp_path / "dense"
    rows = [[str(5000 + i), (played - timedelta(hours=i)).isoformat(), "1", "2", 1, 0, 202] for i in range(100)]
    S._write(S.base(dense) / "cache_live" / "league_202_2026.json",
             {"key": "league_202_2026", "fetched_at_utc": (played + timedelta(hours=5)).isoformat(), "games": rows, "names": {}})
    for i, g in enumerate(rows):
        teams = {s: {"shots": 9.0, "xg": None} for s in ("home", "away")} if i < stats else {}
        S.store_statistics(dense, g[0], {"teams": teams, "players": {}, "source": "test"}, played + timedelta(hours=6), "research")
    assert S.observed_statistics(dense, 202, late) == {"answered": 100, "with_statistics": stats, "with_xg": 0}
    assert S.stats_due(dense, "5099", late, kickoff=rows[99][1], league_id=202) == answer
    assert monkey in games


def test_nothing_stored_later_changes_an_earlier_answer(tmp_path):
    """New answers, retries, versions, matches and coverage statements, in both jobs' folders."""
    late, played = KO + timedelta(days=1), KO - timedelta(days=3)
    history(tmp_path, n=25, league=202, stats=1, xg=0, played=played)
    fid, kickoff = "1024", (KO - timedelta(days=20)).isoformat()
    def ask_all(at, memo=None):
        return (S.observed_statistics(tmp_path, 202, at, memo), S.stats_history(tmp_path, fid, at), S.stats_record(tmp_path, fid, at),
                S.stats_due(tmp_path, fid, at, kickoff=kickoff, league_id=202, memo=memo), S.league_coverage(tmp_path, 202, at))
    before = ask_all(late)
    assert before[0] == {"answered": 25, "with_statistics": 1, "with_xg": 0} and before[3] == (False, "league_not_covered")
    after = late + timedelta(seconds=1)
    full = {s: {"shots": 9.0, "xg": 1.0} for s in ("home", "away")}
    for i, job in ((24, "live"), (23, "research"), (22, "live"), (21, "research")):
        S.store_statistics(tmp_path, str(1000 + i), {"teams": full, "players": {}, "source": "test"}, after, job)
    S.store_statistics(tmp_path, fid, {"teams": {}, "players": {}}, after + timedelta(hours=1), "research")
    key = S.base(tmp_path) / "cache_research" / "league_202_2026.json"
    S._write(key, {"key": "league_202_2026", "fetched_at_utc": after.isoformat(), "names": {}, "games": [
        ["7000", (played - timedelta(days=1)).isoformat(), "1", "2", 1, 0, 202]]})
    S.store_statistics(tmp_path, "7000", {"teams": full, "players": {}}, played, "live")
    S.store_league_coverage(tmp_path, [{"league": {"id": 202}, "seasons": [{"year": 2026, "current": True, "coverage": {
        "fixtures": {"statistics_fixtures": True}}}]}], late + timedelta(milliseconds=400))
    memo = {}
    assert ask_all(late) == before == ask_all(late, memo) == ask_all(late, memo)
    now = ask_all(after + timedelta(hours=2), memo)                    # the same memo, a later instant: its own answer
    assert now[0] == {"answered": 26, "with_statistics": 6, "with_xg": 5} and now[1][0] == 2 and now[4]["statistics"] is True
    other = tmp_path / "other"
    history(other, n=12, league=202, stats=12, xg=12, played=played)
    assert S.observed_statistics(other, 202, late, memo)["with_xg"] == 12      # and another data folder has its own


def test_an_answer_of_this_very_cycle_is_not_asked_for_twice(tmp_path):
    clock = Clock(KO)
    api, feed = client(tmp_path, clock, {"/fixtures": lambda p: [stat_item(f) for f in p["ids"].split("-")]}, takes=timedelta(seconds=5))
    for _ in range(2):                                                 # both calls carry the cycle's start as ``now``
        S.fixture_details(tmp_path, api, ["1", "2"], KO, job="live")
    assert len(feed.calls) == 1
