"""A pair the owner named is the day's only candidate, and every other V57 rule still applies."""
from datetime import timedelta
from types import SimpleNamespace

import pytest

import v47_worldwide as W
import v57_big_five as D
import v59_owner_pair as O
import zz_agent_tools as tools
from test_zz_agent_v57 import DAY, KO, NOW, PATH, base, context, decision, game, lineups, quotes, save, write
from zz_agent_tools import read

NAMED = {DAY: {"asked": "2026-12-20T09:00:00+00:00", "games": (
    {"home_team_id": "10", "away_team_id": "11", "home_team": "Team 10", "away_team": "Team 11"},
    {"home_team_id": "12", "away_team_id": "13", "home_team": "Team 12", "away_team": "Team 13"})}}


@pytest.fixture
def pool(tmp_path, monkeypatch):
    monkeypatch.setattr(O, "PAIRS", NAMED)
    monkeypatch.setattr(base.V, "load_quotes", lambda *_: quotes())
    lineups(monkeypatch, confirmed=(1, 2, 5, 6))
    for i in (1, 2):
        save(tmp_path, i)                      # an ordinary big-league pair, never taken on a named day
    for i in (5, 6):
        save(tmp_path, i, big=False)
    return tmp_path


def test_named_pair_is_the_only_candidate_and_is_sealed_with_the_owners_choice(pool):
    out = D.select(context(pool))["metrics"]["slates"][0]
    rec = decision(pool)
    assert out["status"] == "saved" and out["pool"] == rec["pool"] == O.POOL
    assert [leg["fixture"]["fixture_id"] for leg in rec["legs"]] == ["5", "6"]
    assert rec["owner_pair"] == O.record(DAY) and len({tuple(x) for x in rec["lines"]}) == 5
    registration = read(D.folder(pool) / "registration.json")
    assert D.validate(pool, rec, DAY, registration, NOW)
    for change in ({"owner_pair": None}, {"pool": "big_leagues"}, {"lines": rec["lines"][::-1]}):
        body = {k: v for k, v in {**rec, **change}.items() if k != "record_sha256"}
        assert not D.validate(pool, base.seal(body), DAY, registration, NOW)


def test_only_the_floor_is_waived(pool, monkeypatch):
    monkeypatch.setattr(D.slate, "five_of", lambda a, b: None)
    assert D.select(context(pool))["metrics"]["slates"][0]["status"] == "waiting"      # no five lines at all
    monkeypatch.undo()
    monkeypatch.setattr(O, "PAIRS", NAMED)
    lineups(monkeypatch, confirmed=(5, 6))
    monkeypatch.setattr(base.V, "load_quotes", lambda *_: quotes(ages=(35, 45)))       # two bookmakers only
    assert "price" in D.select(context(pool))["summary"] and not decision(pool)
    monkeypatch.setattr(base.V, "load_quotes", lambda *_: quotes())
    lineups(monkeypatch, confirmed=())
    assert "lineups" in D.select(context(pool))["summary"] and not decision(pool)
    D.select(context(pool, KO - 19*D.MINUTE))                                          # past the deadline
    assert not decision(pool)


def test_low_chance_blocks_a_big_league_pair_but_not_the_named_one(pool, monkeypatch):
    legs, _ = D.scan(pool, NOW, DAY, 0.)
    monkeypatch.setattr(D.slate, "five_of", lambda a, b: (.03, [(0, (0, 0), (0, i), 0, 0) for i in range(5)]))
    assert D.rank(legs, NOW)[0] is None and D.rank(legs, NOW, D.floor(DAY))[0]["coverage"] == .03
    assert D.floor("2026-12-24") == D.RULES["min_coverage"]


def test_failed_named_pair_has_no_fallback(pool):
    for i in (5, 6):
        (pool / PATH / f"{i}.json").unlink()
    D.select(context(pool))
    assert not decision(pool)
    D.select(context(pool, NOW + timedelta(days=1)))
    assert decision(pool)["status"] == "skipped" and "owner" in decision(pool)["reason"]


def test_live_loop_wakes_on_frozen_matches(pool, tmp_path):
    """The preview drops a match an hour before kickoff, before the decision window opens."""
    assert tools.big_five_window_open(pool, NOW) and tools.big_five_pending(pool, game(5, big=False))
    assert not tools.big_five_window_open(pool, NOW - 40*D.MINUTE)
    for i in (1, 2, 5, 6):
        (pool / PATH / f"{i}.json").unlink()
    save(pool, 7, big=False)
    assert not tools.big_five_window_open(pool, NOW)


def item(fid, home, away, league=547, ko=KO):
    return {"fixture": {"id": fid, "date": ko.isoformat(), "status": {"short": "NS"}, "timezone": "UTC"},
            "league": {"id": league, "name": "Super Cup", "country": "Italy", "season": 2026},
            "teams": {"home": {"id": home, "name": f"Team {home}"}, "away": {"id": away, "name": f"Team {away}"}},
            "goals": {"home": None, "away": None}, "score": {"fulltime": {"home": None, "away": None}}}


def test_fixture_list_keeps_named_matches_and_asks_again_while_one_is_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(O, "PAIRS", NAMED)
    start, replies = KO - timedelta(hours=6), []
    def fetch(params):
        replies.append(params["date"])
        return feed if params["date"] == KO.date().isoformat() else []
    feed = [item(60, 10, 11), item(61, 90, 91)]
    W.refresh_fixture_lists(tmp_path, start, fetch, set())
    assert set(W.world_fixture_index(tmp_path)) == {"60"}                              # not the other cup tie
    first = len(replies)
    W.refresh_fixture_lists(tmp_path, start + timedelta(minutes=10), fetch, set())
    assert len(replies) == first
    feed.append(item(62, 12, 13))
    W.refresh_fixture_lists(tmp_path, start + timedelta(minutes=31), fetch, set())
    assert set(W.world_fixture_index(tmp_path)) == {"60", "62"}
    done = len(replies)
    W.refresh_fixture_lists(tmp_path, start + timedelta(minutes=90), fetch, set())     # found: normal six hours
    assert len(replies) == done


def test_prices_and_evidence_come_first_until_the_decision(tmp_path, monkeypatch):
    import v51_sources as S
    monkeypatch.setattr(O, "PAIRS", NAMED)
    games = [{**game(i, big=False), "status": "NS"} for i in (5, 6)]
    monkeypatch.setattr(O, "fixtures", lambda *a: games)
    asked = []
    monkeypatch.setattr(S, "refresh_odds", lambda root, api, f, now: asked.append(f["fixture_id"]) or True)
    monkeypatch.setattr(S, "collect_leg", lambda *a, **kw: {"new_lists": 1, "new_parts": ["injuries"]})
    api = SimpleNamespace(ready=True, calls=0, priority=False)
    assert O.prepare(tmp_path, NOW, api) == {"named": 2, "prices": 2, "evidence": 2}
    assert asked == ["5", "6"] and api.priority is False
    monkeypatch.setattr(base.V, "_last_capture", lambda *a: NOW - 5*D.MINUTE)
    assert O.prepare(tmp_path, NOW, api)["prices"] == 0
    assert O.prepare(tmp_path, KO - 20*D.MINUTE, api)["named"] == 0                    # too late to enter
    write(D.folder(tmp_path) / "decisions" / (DAY + ".json"), {"status": "frozen"})
    assert O.prepare(tmp_path, NOW, api)["named"] == 0


def test_a_named_day_is_prepared_from_the_evening_before(tmp_path, monkeypatch):
    """22 Dec 21:17 Sydney: thirty hours ahead is already the 24th. The 23rd is the day that matters."""
    import v51_sources as S
    from datetime import datetime, timezone
    at = datetime(2026, 12, 22, 10, 17, tzinfo=timezone.utc)
    assert O.days_ahead(at) == ["2026-12-22", "2026-12-23", "2026-12-24"]
    monkeypatch.setattr(O, "fixtures", lambda root, now, day: [
        {"fixture_id": "1", "kickoff_utc": "2026-12-22T20:00:00+00:00"}] if day == "2026-12-23" else [])
    monkeypatch.setattr(S, "refresh_odds", lambda *a: True)
    monkeypatch.setattr(S, "collect_leg", lambda *a, **kw: {"new_lists": 0, "new_parts": []})
    assert O.prepare(tmp_path, at, SimpleNamespace(ready=True, calls=0, priority=False))["prices"] == 1


def test_the_real_entry():
    found = O.PAIRS["2026-12-23"]
    inter = {"home_team_id": 505, "away_team_id": 487, "kickoff_utc": "2026-12-22T20:00:00Z"}
    assert O.matches(inter) and O.matches(inter, "2026-12-23") and not O.matches(inter, "2026-12-22")
    assert not O.matches({**inter, "kickoff_utc": "2026-12-24T20:00:00Z"})             # another day's meeting
    assert not O.matches({**inter, "home_team_id": 487, "away_team_id": 505})
    assert len(found["games"]) == 2 and not O.missing([], NOW, NOW.date())
