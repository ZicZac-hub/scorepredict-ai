"""The week ahead: V65's favourites are researched early, are never a pick, and never touch the official choice."""
from datetime import timedelta
import json
from pathlib import Path

import pytest

import matchday_site as M
import v47_pro_five as V
import v56_official as site
import v57_big_five as D
import v59_owner_pair as O
import v60_ahead as ahead_of
import v65_early as E
import v65_week as W
import zz_agent_matches as matches
import zz_agent_news as news
import zz_agent_tools as tools
from test_v65_early import leg
from test_zz_agent_v57 import context
from v65_help import put, release
from zz_agent_tools import read

pytestmark = pytest.mark.v56_site
HOUR, MIN = timedelta(hours=1), timedelta(minutes=1)
NOW = V.utc("2027-01-10T02:00:00+00:00")                       # Sunday 1 pm in Sydney
SATURDAY = "2027-01-16"
KO = O.midnight(SATURDAY) + 14*HOUR


@pytest.fixture
def week(tmp_path, monkeypatch):
    monkeypatch.setattr(E, "DATA", tmp_path)
    monkeypatch.setattr(O, "PAIRS", {})
    monkeypatch.setattr(O, "EXTRAS", {})
    put(tmp_path / "v65/early.json", {"mode": "on", "approved_by_owner": "2026-12-28"})
    release(tmp_path, monkeypatch, "2027-01-01")
    monkeypatch.setattr(E, "lock_near", lambda r, now: False)
    return tmp_path


def _list(root, rows, at=NOW, whole=True):
    for date in {r["kickoff_utc"][:10] for r in rows}:
        put(W._base(root) / f"{date}.json", {"date": date, "fetched_at_utc": at.isoformat(), "whole": whole, "listed": len(rows), "fixtures": [r for r in rows if r["kickoff_utc"][:10] == date]})


def _row(i, five, ko=KO, books=7, fresh=7):
    return {**leg(i, .1, ko)["fixture"], "status": "NS", "books": books, "fresh": fresh, "five": five, "provider": "API-Football"}


def test_the_week_is_the_days_that_still_wait_for_their_name():
    assert W.days(NOW) == [f"2027-01-{d}" for d in range(12, 18)]                       # the 11th was due yesterday evening
    assert W.days(E.opens("2027-01-12")) == [f"2027-01-{d}" for d in range(13, 18)]
    assert E.opens(SATURDAY) == O.midnight(SATURDAY) - 30*HOUR and E.days(NOW) == ["2027-01-10", "2027-01-11", "2027-01-12"]


def test_a_sweep_keeps_known_leagues_with_prices_and_counts_what_is_fresh(week, monkeypatch):
    put(week / V.OUT_NAME / "league_profile.json", {"leagues": {"10": {"mean_top_score_probability": .2}}})
    sent = []

    def fixture(i, league, name="League"):
        return {"fixture": {"id": i, "date": KO.isoformat(), "status": {"short": "NS"}}, "league": {"id": league, "name": name, "country": "X", "season": 2026},
                "teams": {"home": {"id": 2*i, "name": f"H{i}"}, "away": {"id": 2*i + 1, "name": f"A{i}"}}, "goals": {}, "score": {"fulltime": {"home": None, "away": None}}}

    def odds(i, ages):
        scores = [f"{h}:{a}" for h in range(5) for a in range(5)]
        return {"fixture": {"id": i, "date": KO.isoformat()}, "league": {"id": 10}, "update": (NOW - min(ages)*HOUR).isoformat(),
                "bookmakers": [{"id": n, "name": f"book {n}", "bets": [{"id": 10, "name": "Exact Score", "update": (NOW - age*HOUR).isoformat(), "values": [{"value": s, "odd": str(6 + 2*k)} for k, s in enumerate(scores)]}]}
                               for n, age in enumerate(ages)]}

    class Api:
        ready, urgent_only, calls = True, False, 0

        def get(self, endpoint, params, max_age=600):
            self.calls += 1
            sent.append((endpoint, dict(params)))
            if params.get("date") != KO.date().isoformat():
                return []
            if endpoint == "/fixtures":
                return [fixture(1, 10), fixture(2, 10), fixture(3, 99), fixture(4, 10, "Women League"), fixture(5, 10)]
            return [odds(1, (1, 2, 3)), odds(2, (1, 9, 10)), odds(3, (1, 1, 1)), odds(4, (1, 1, 1))]
    monkeypatch.setattr(W.early, "switched_on", lambda *a: True)
    assert W._sweep(week, NOW, Api(), KO.date().isoformat())
    saved = read(W._base(week) / f"{KO.date()}.json")
    assert [(f["fixture_id"], f["books"], f["fresh"]) for f in saved["fixtures"]] == [("1", 3, 3), ("2", 3, 1)] and saved["whole"] and saved["listed"] == 3
    assert sent[1] == ("/odds", {"date": KO.date().isoformat(), "bet": 10})
    # One date a cycle, no priority, and nothing once the day's requests are used.
    api, account = Api(), {"used_today": 100, "limit_day": 7500}
    monkeypatch.setattr(W, "_sweep", lambda root, now, a, date: a.get("/fixtures", {"date": date}) is not None)
    got = W.collect(week, NOW, api, account)
    assert got["dates"] == 1 and got["requests"] == 1 and read(W._base(week) / "requests.json") == {NOW.date().isoformat(): 1}
    assert W.collect(week, NOW, api, {"used_today": 5000, "limit_day": 7500})["status"] == "no room"
    put(W._base(week) / "requests.json", {NOW.date().isoformat(): W.DAILY})
    assert W.collect(week, NOW, api, account)["status"] == "daily limit"


def test_full_lists_are_asked_once_a_day_and_again_only_when_they_were_too_old(week, monkeypatch):
    f = _row(1, .6)
    assert W.wanted(week, f, NOW)
    put(week / V.OUT_NAME / "odds/1" / f"{NOW - 6*HOUR:%Y%m%dT%H%M%SZ}_late.json", {})
    import v62_prices as P
    monkeypatch.setattr(P, "for_fixture", lambda *a: {"ok": True})
    assert not W.wanted(week, f, NOW) and W.wanted(week, f, NOW + 15*HOUR)
    monkeypatch.setattr(P, "for_fixture", lambda *a: {"ok": False})
    assert W.wanted(week, f, NOW) and not W.wanted(week, f, NOW - 2*HOUR) and not W.wanted(week, {**f, "fresh": 2}, NOW)


def _plan(monkeypatch, *legs):
    monkeypatch.setattr(E, "legs", lambda root, now, day, pool=None, age=None: ([x for x in legs if x["fixture"]["fixture_id"] in pool], {"listed": len(pool), "priced": len(pool)}))


def test_a_favourite_stays_until_a_clearly_better_pair_appears(week, monkeypatch):
    _list(week, [_row(i, .5 - i/100) for i in (1, 2, 3)] + [_row(4, .9, books=2)])
    assert [f["fixture_id"] for f in W.shortlist(week, NOW, SATURDAY)] == ["1", "2", "3"]          # three bookmakers at least
    _plan(monkeypatch, leg(1, .15, KO), leg(2, .15, KO), leg(3, .149, KO))
    out = W.task(context(week, NOW))
    plan = W.saved(week)["days"][SATURDAY]
    assert "a favourite for 1 of 6 days" in out["summary"] and [g["fixture_id"] for g in plan["games"]] == ["1", "2"] and plan["hours_ahead"] == 145.0
    assert plan["coverage"] >= .05 and len(plan["provisional_lines"]) == 5 and "legs" not in plan
    _plan(monkeypatch, leg(1, .15, KO), leg(2, .15, KO), leg(3, .151, KO))                        # hardly better: the research goes on
    W.task(context(week, NOW + 7*HOUR))
    assert [g["fixture_id"] for g in W.saved(week)["days"][SATURDAY]["games"]] == ["1", "2"] and W.saved(week)["days"][SATURDAY]["since"] == NOW.isoformat()
    _plan(monkeypatch, leg(1, .15, KO), leg(2, .15, KO), leg(3, .19, KO))
    W.task(context(week, NOW + 14*HOUR))
    assert "3" in [g["fixture_id"] for g in W.saved(week)["days"][SATURDAY]["games"]]
    kept = [read(p) for p in sorted((week / "zz_agents/v65/weekly").glob("*.json"))]
    assert len(kept) == 2 and all(r["official"] is False and r["record_sha256"] for r in kept)      # one file for each new favourite
    from archive_tools import integrity
    assert integrity.LOCKED.match(f"data/zz_agents/v65/weekly/{SATURDAY}_20270110T020000Z.json")


def test_a_favourite_is_never_a_pick_and_is_researched_first(week, monkeypatch):
    _list(week, [_row(i, .5) for i in (1, 2)])
    _plan(monkeypatch, leg(1, .15, KO), leg(2, .15, KO))
    W.task(context(week, NOW))
    assert O.pair(SATURDAY) is None and site.named_by(SATURDAY) is None and D.pool_of(SATURDAY) == "every_league" and not list((week / "zz_agents").glob("exact_five_big/decisions/*"))
    assert [f["fixture_id"] for f in ahead_of.first(week, NOW)] == ["1", "2"] == [f["fixture_id"] for f in W.favourites(week, NOW)]
    assert [(why, f["fixture_id"]) for why, f in matches.targets(week, NOW)] == [("planned", "1"), ("planned", "2")]
    assert not news.targets(week, NOW) and [f["fixture_id"] for f in news.targets(week, KO - 100*HOUR)] == ["1", "2"]
    assert news.wait_for(100*HOUR) == 24*HOUR and news.wait_for(40*HOUR) == 8*HOUR and news.wait_for(29*HOUR) == 3*HOUR and news.DAY_LIMIT == 48


def test_the_page_tells_named_from_favourite(week, monkeypatch):
    _list(week, [_row(i, .5) for i in (1, 2)])
    _plan(monkeypatch, leg(1, .15, KO), leg(2, .15, KO))
    W.task(context(week, NOW))
    rows = {r["day"]: r for r in W.view(week, NOW)}
    assert rows[SATURDAY]["state"] == "favourite" and rows[SATURDAY]["estimate"] > 5 and rows["2027-01-13"]["state"] == "open" and json.loads(json.dumps(rows))
    at = E.opens(SATURDAY) + E.WAIT
    monkeypatch.setattr(E, "legs", lambda *a, **k: ([leg(i, .15, KO) for i in (1, 2, 3, 4)], {"listed": 40, "priced": 12}))
    E.task(context(week, at))
    row = next(r for r in W.view(week, at) if r["day"] == SATURDAY)
    assert row["state"] == "named" and row["teams"] and SATURDAY in site.open_days(at) and SATURDAY not in site.open_days(NOW)
    assert (KO - at)/HOUR > 24 and M._week(week, at) == W.view(week, at)
    text = (Path(M.__file__).parent / "matchday_web/app.js").read_text(encoding="utf-8")
    assert "The week ahead" in text and "A favourite is not a pick" in text


def test_switched_off_it_asks_and_shows_nothing(week):
    put(week / "v65/early.json", {"mode": "off"})
    api = type("Api", (), {"ready": True, "urgent_only": False, "calls": 0})()
    assert W.collect(week, NOW, api, {"used_today": 0, "limit_day": 7500})["status"] == "no room"
    assert W.task(context(week, NOW))["metrics"] == {"on": False} and W.view(week, NOW) is None
    assert ("zz-pairs", "week_plan") in tools.TIMEOUTS
