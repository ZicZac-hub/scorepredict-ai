"""Beside the official five: the balanced five and the pairs ranked 6 to 10, each with its own record. The official lines never move."""
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import balanced_five
import v65_beside as beside
import v65_double as engine
import v65_model as X
import v65_site as site
import zz_agent_v65 as shared
import zz_agent_watch as watch
from v64_model import goal_grid
from zz_agent_tools import read, write

DAY = "2090-01-01"
NOW = datetime(2089, 12, 31, 13, tzinfo=timezone.utc)
FIRST = NOW + timedelta(hours=6)
A, B = (goal_grid(h, a, {"size": 40., "rho": -.03}).tolist() for h, a in ((1.7, .7), (1.5, .8)))


def official(a, b):
    return [[X.text(x), X.text(y)] for _, x, y in X.lines(a, b)]


@pytest.fixture
def locked(tmp_path):
    legs = [{"grid": q, "fixture": {"fixture_id": str(i), "home_team": "H"+str(i), "away_team": "A"+str(i), "kickoff_utc": FIRST.isoformat()}} for i, q in enumerate((A, B))]
    rec = engine.seal({"day": DAY, "prediction_engine": "V65", "version": engine.NAMED, "status": "frozen", "cutoff": NOW.isoformat(), "issued": NOW.isoformat(), "legs": legs, "lines": official(A, B), "coverage": .1,
                       "v65": {"state": engine.COMBINED, "matches": [{"v64": {"grid": q}, "why": None} for q in (A, B)]}, "v63_reference": {"legs": [{"grid": q, "market_grid": q} for q in (A, B)]}})
    write(tmp_path/"zz_agents/exact_five_big/decisions"/(DAY + ".json"), rec)
    return rec, shared.sets(tmp_path, NOW)[0], beside.path(tmp_path, DAY)


# ------------------------------------------------------------------ what is worked out

def test_the_balanced_five_is_the_shared_rule_and_the_second_five_are_ranks_six_to_ten():
    got = beside.fives((A, B), official(A, B))
    rows, step = balanced_five.five(A, B)
    assert got["balanced"]["lines"] == [[X.text(r[1]), X.text(r[2])] for r in rows] and got["balanced"]["step"] == step == "both teams"
    order = [[X.text(r[1]), X.text(r[2])] for r in balanced_five.ranked(A, B, 10)]
    assert got["second"]["lines"] == order[5:] and got["balanced"]["coverage"] == pytest.approx(sum(r[0] for r in rows), abs=1e-9)
    assert 0 < got["second"]["coverage"] < got["official"]["coverage"]


def test_where_the_rule_is_too_dear_the_official_five_stand():
    strong = goal_grid(4., .15, {"size": 40., "rho": -.03})
    lines = official(strong, B)
    got = beside.fives((strong, B), lines)
    assert got["balanced"]["step"] == "rule B" and got["balanced"]["lines"] == lines


# ------------------------------------------------------------------ sealed once, before the first kickoff

def test_only_a_real_official_lock_seen_before_the_kickoff_is_written_and_only_once(tmp_path, locked):
    rec, item, path = locked
    for diff in ({"locked": False}, {"track": "unofficial"}, {"engine": "V63"}, {"sha256": "other"}):
        beside.capture(tmp_path, {**item, **diff}, NOW)
    beside.capture(tmp_path, item, FIRST)
    assert not path.exists() and beside.grade(tmp_path, rec, ["1-0", "1-0"]) is None
    beside.capture(tmp_path, item, NOW)
    data = path.read_bytes()
    beside.capture(tmp_path, item, NOW + timedelta(minutes=1))
    assert path.read_bytes() == data and engine.slate.intact(read(path)) and Path("v65/beside", DAY + ".json") in watch.write_once(tmp_path/"zz_agents")
    assert read(tmp_path/"zz_agents/exact_five_big/decisions"/(DAY + ".json")) == rec


def test_each_of_the_two_has_its_own_result(tmp_path, locked):
    rec, item, path = locked
    beside.capture(tmp_path, item, NOW)
    x = read(path)
    new = next(line for line in x["fives"]["balanced"]["lines"] if line not in rec["lines"])
    old = next(line for line in rec["lines"] if line not in x["fives"]["balanced"]["lines"])
    assert beside.grade(tmp_path, rec, new)["balanced"] and not beside.grade(tmp_path, rec, new)["official"]
    assert beside.grade(tmp_path, rec, old)["official"] and not beside.grade(tmp_path, rec, old)["balanced"]
    assert beside.grade(tmp_path, rec, x["fives"]["second"]["lines"][3])["second"]
    rows = [beside.grade(tmp_path, rec, s) for s in (new, old, rec["lines"][0], ["7-7", "7-7"])]
    t = beside.table(rows)
    assert t["days"] == 4 and t["official"]["hits"] == 2 and t["balanced"]["hits"] == 2 and t["balanced"]["gained"] == 1 and t["balanced"]["lost"] == 1
    assert t["second"]["hits"] == sum(r["second"] for r in rows) and t["balanced"]["expected"] == pytest.approx(4*x["fives"]["balanced"]["coverage"])


@pytest.mark.parametrize("diff", [{"at": FIRST.isoformat()}, {"source": "different"}, {"fives": {}}])
def test_a_changed_record_is_refused(tmp_path, locked, diff):
    rec, item, path = locked
    beside.capture(tmp_path, item, NOW)
    saved = {k: v for k, v in read(path).items() if k != "record_sha256"}
    write(path, engine.seal({**saved, **diff}))
    with pytest.raises(ValueError):
        beside.grade(tmp_path, rec, rec["lines"][0])


# ------------------------------------------------------------------ the page

def test_the_page_shows_the_balanced_five_with_its_own_record_and_never_as_the_pick(tmp_path, locked, monkeypatch):
    rec, item, path = locked
    monkeypatch.setattr(site, "_critic", lambda *a: [])
    assert beside.view(tmp_path, rec) is None                        # nothing was sealed for this day: nothing is made up afterwards
    beside.capture(tmp_path, item, NOW)
    write(tmp_path/"zz_agents/v65/scoreboard.json", {"beside": beside.table([{"official": True, "balanced": False, "second": False, "coverage": {"official": .1, "balanced": .09, "second": .05}}])})
    x = beside.view(tmp_path, rec)
    assert x["lines"] == read(path)["fives"]["balanced"]["lines"] and x["is_the_pick"] is False and x["record"] == {"won": 0, "lost": 1, "official_won": 1, "expected": .09} and x["result"] is None
    assert beside.view(tmp_path, rec, x["lines"][2])["result"] == "won" and beside.view(tmp_path, rec, ["7-7", "7-7"])["result"] == "lost"
    assert beside.of_grids((A, B), official(A, B))["provisional"] is True
