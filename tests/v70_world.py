"""A small made-up football world for V70's tests: results, fixture lists and exact-score odds in the archive's own form."""
from datetime import timedelta
import json

import pytest

import v70_config as C
import v70_worker as W
from v67_world import fixtures, price_lists, prices, put, results, true_rates

DAY = "2027-01-09"                                             # the Sydney match day of most tests
MINE, OTHER = "Bet365", "Bravo"
LEAGUE = {"id": 1, "country": "Testland", "league": "First Division"}
LIMIT = C.LEAST_CHANCE                                         # the real one


@pytest.fixture(autouse=True)
def low_limit(monkeypatch):
    """The best pair of this world has about 8%. The tests of the 10% limit set their own."""
    monkeypatch.setattr(C, "LEAST_CHANCE", .05)


def lists(root, day, rows, at):
    """Both of the provider's date lists that a Sydney day lies in, also when one has no match."""
    dates = {C.midnight(day).date().isoformat(): [], (C.midnight(C.later(day, 1)) - timedelta(seconds=1)).date().isoformat(): []}
    for r in rows:
        dates.setdefault(r["kickoff_utc"][:10], []).append(r)
    for date, some in dates.items():
        put(root/"zz_agents/v66/raw"/f"{date}-{at.strftime('%Y%m%dT%H%M%S%f')}.json", {"date": date, "fetched_at_utc": at.isoformat(), "provider": "API-Football", "fixtures": some})


def yesterday(day, at):
    """One finished match of two teams that do not play today, so that the stored results are fresh."""
    return {"fixture_id": "90", "kickoff_utc": (at - timedelta(hours=5)).isoformat(), "home_team_id": "23", "away_team_id": "24", "home_team": "Home Y", "away_team": "Away Y", "league": "First Division", "league_id": 1, "country": "Testland", "season": 2026,
            "status": "FT", "regulation_score": {"home": 1, "away": 0}}


def odds(root, row, at, books=(MINE, OTHER), without=(), main=True):
    """One stored answer with every score up to 6-6, but for ``without`` in the owner's list. ``main``: with his match-result and goal prices."""
    got = price_lists(true_rates(int(row["home_team_id"]), int(row["away_team_id"])), books=books, seed=int(row["fixture_id"]))
    if MINE in got:
        got[MINE] = ({s: p for s, p in got[MINE][0].items() if s not in without}, got[MINE][1] if main else {})
    return prices(root, row, at, lists=got)


def world(root, day=DAY, *, hours=6, count=8, hours_before=7, books=(MINE, OTHER), priced=None, main=None, first_day=None, leagues=(LEAGUE,)):
    """Everything V70 needs to make a card for ``day``. Returns the day's fixture rows."""
    at = C.midnight(day) - timedelta(hours=hours_before)
    results(root, at)
    rows = fixtures(C.midnight(day), count, hours)
    lists(root, day, [*rows, yesterday(day, at)], at)
    with_main = [r["fixture_id"] for r in (rows if main is None else main(rows))]
    for r in rows if priced is None else priced(rows):
        odds(root, r, at, books, main=r["fixture_id"] in with_main)
    s = C.make_settings([MINE], first_day or day, at - timedelta(days=1), leagues=leagues)
    C.write(root, root/"v70/settings.json", s)
    C.write(root, root/"v70/protocol.json", C.make_protocol(first_day or day, at - timedelta(days=1), s["sha256"]))
    C.write(root, root/"v70/switch.json", {"mode": "shadow"})
    return rows


def at(moment):
    return lambda: moment


def go(root, moment, env=None):
    return W.run(root, at(moment), env or {})


def locked(root, day=DAY, **kw):
    """(rows, the sealed card) of a day that was locked at midnight."""
    rows = world(root, day, **kw)
    go(root, C.midnight(day) + timedelta(seconds=20))
    return rows, json.loads((root/"v70/decisions"/f"{day}.json").read_text())


def finish(root, day, rows, scores, when, status="FT"):
    """A newer list of the day in which these matches have ended. ``scores``: {fixture id: (home, away)}, or None for a match that was called off."""
    done = [r if r["fixture_id"] not in scores else {**r, "status": status if scores[r["fixture_id"]] else "PST", "regulation_score": dict(zip(("home", "away"), scores[r["fixture_id"]] or (None, None)))} for r in rows]
    lists(root, day, done, when)
    return done


def scores_of(rec, line):
    return {f["fixture_id"]: tuple(map(int, s.split("-"))) for f, s in zip(rec["fixtures"], line)}
