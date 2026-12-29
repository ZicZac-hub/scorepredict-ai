"""The second sources: tied to the right match or set aside, never copied into a forecast, never taken for more than they are."""
from datetime import timedelta
import json

import pytest

import v67_agents as A
import v67_config as C
import v67_football as F
import v67_sources as Q
import v67_worker as W
from v67_world import NAMING, REPO, price_lists, put, results, settings, true_rates, world

OURS = {"fixture_id": "100", "home_team": "Côte d'Or FC", "away_team": "Away 0", "kickoff_utc": "2026-12-30T19:00:00+00:00", "competition": "First Division"}


def stored(root, games, change=lambda x: x, name="a", at=None):
    """A stored Sportmonks answer about the two teams of the last game, with four earlier matches of theirs. Their team n is our n + 500."""
    last = games[-1]
    mine = [g for g in games[:-12] if {g[2], g[3]} & {last[2], last[3]}][-4:]
    rows = [{"home_team_id": str(int(g[2]) + 500), "away_team_id": str(int(g[3]) + 500), "home_xg": 1.25, "away_xg": .75, "kickoff_utc": g[1], "sportmonks_fixture_id": "9" + g[0], "type_id": 5304, "source": "Sportmonks"} for g in mine]
    put(root / "sportmonks_xg/forecasts" / f"{name}.json", change({"provider": "Sportmonks", "xg_type_id": 5304, "api_football_fixture_id": last[0], "captured_at_utc": (at or NAMING - timedelta(hours=9)).isoformat(), "sportmonks_home_team_id": str(int(last[2]) + 500), "sportmonks_away_team_id": str(int(last[3]) + 500), "historical_xg": rows}))
    return [int(g[0]) for g in mine]


def seen(root, at=NAMING):
    return Q.second_xg(root, F.results(root, at)[0], at)


def test_expected_goals_are_tied_by_team_side_and_kickoff(tmp_path):
    want = stored(tmp_path, results(tmp_path, NAMING))
    got, why = seen(tmp_path)
    assert sorted(got) == sorted(want) and why == {} and all(x["source"] == "Sportmonks 5304" and x["received"] for x in got.values())
    assert seen(tmp_path, NAMING - timedelta(hours=10)) == ({}, {})                                  # nothing before its receipt


@pytest.mark.parametrize("change, reason", [
    (lambda r: r["historical_xg"][0].update(kickoff_utc="2026-01-01T00:00:00+00:00"), "fits no match"),
    (lambda r: r["historical_xg"][0].update(home_team_id=r["historical_xg"][0]["away_team_id"], away_team_id=r["historical_xg"][0]["home_team_id"]), "fits no match"),
    (lambda r: r["historical_xg"][0].update(home_xg=-1), "no usable value"),
    (lambda r: r["historical_xg"][0].update(kickoff_utc=None), "unreadable")])
def test_what_cannot_be_tied_is_set_aside_with_its_reason(tmp_path, change, reason):
    want = stored(tmp_path, results(tmp_path, NAMING), lambda r: change(r) or r)
    got, why = seen(tmp_path)
    assert len(got) == len(want) - 1 and why == {reason: 1}


def test_contradictions_are_named_and_weigh_nothing(tmp_path):
    want = stored(tmp_path, results(tmp_path, NAMING))
    second = seen(tmp_path)[0]
    first = {str(want[0]): (1.3, .7, 4., 3.), str(want[1]): (3.4, .7, 4., 3.)}
    got = Q.agreement(second, first)
    assert got["matches"] == 2 and got["contradictions"] == [want[1]] and got["weight_in_forecast"] == 0
    s = C.settings(tmp_path) if (tmp_path / "v67").exists() else (settings(tmp_path), C.settings(tmp_path))[1]
    before = F.Football(tmp_path, NAMING, s["football"]).training
    stored(tmp_path, results(tmp_path, NAMING), lambda r: [x.update(home_xg=9.) for x in r["historical_xg"]] and r)
    assert F.Football(tmp_path, NAMING, s["football"]).training == before


def test_a_second_price_answer_must_be_about_the_same_match():
    theirs = {**OURS, "home_team": "Cote d Or", "competition": None}
    assert Q.same_match({**OURS, "kickoff_utc": "2026-12-30T19:04:00Z"}, OURS) is None
    assert Q.same_match(theirs, OURS) == "other teams" and Q.same_match(theirs, OURS, {"Cote d Or": "Côte d'Or FC"}) is None
    assert "other way round" in Q.same_match({**OURS, "home_team": OURS["away_team"], "away_team": OURS["home_team"]}, OURS)
    assert Q.same_match({**OURS, "kickoff_utc": "2026-12-30T20:00:00Z"}, OURS) == "another kickoff" and Q.same_match({**OURS, "competition": "Cup"}, OURS) == "another competition"
    assert "missing" in Q.same_match({}, OURS)


def feed(**change):
    book = {"name": "Foxtrot", "market": "correct_score", "period": "90min", "updated_utc": (NAMING - timedelta(minutes=20)).isoformat(), "prices": {"1-0": 7.5, "0-0": 9, "1-1": 1.0, "x": 4}}
    return {"provider": "Second", "match": OURS, "bookmakers": [{**book, **change}]}


def test_only_exact_scores_of_ninety_minutes_come_in():
    rows, why = Q.second_prices(feed(), OURS, NAMING)
    assert why is None and [(r["score"], r["decimal_odds"]) for r in rows] == [([1, 0], 7.5), ([0, 0], 9.)] and {r["provider"] for r in rows} == {"Second"} and all(r["updated_at_utc"] < r["observed_at_utc"] for r in rows)
    for bad in ({"market": "half_time_score"}, {"period": "120min"}, {"suspended": True}, {"updated_utc": (NAMING + timedelta(minutes=1)).isoformat()}):
        assert Q.second_prices(feed(**bad), OURS, NAMING) == ([], "no exact-score prices of the 90 minutes")


def test_the_same_bookmaker_or_a_copied_list_is_no_second_opinion():
    lists = {k: v[0] for k, v in price_lists(true_rates(1, 2), books=("Alpha", "Bravo", "Foxtrot", "Golf"), spread=.06).items()}
    first = {k: lists[k] for k in ("Alpha", "Bravo")}
    kept, refused = Q.independent(first, {"ALPHA ": lists["Golf"], "Foxtrot": lists["Foxtrot"], "Copy": {s: p*1.002 for s, p in lists["Bravo"].items()}, "Golf": lists["Golf"]})
    assert sorted(kept) == ["Foxtrot", "Golf"] and refused == {"ALPHA ": "the same bookmaker as Alpha", "Copy": "the same prices as Bravo"}


def test_the_second_price_feed_is_off_and_nothing_reads_it():
    assert Q.SECOND_PRICES is None
    text = {p.name: p.read_text(encoding="utf-8") for p in REPO.glob("v67_*.py")}
    assert {n for n, t in text.items() if "v67_sources" in t} == {"v67_agents.py"} and not [n for n, t in text.items() if n != "v67_sources.py" and "second_prices" in t]


@pytest.mark.parametrize("kind, state", [("authentication_or_permission", "unsupported by the subscription"), ("rate_limit", "rate limited"), ("network", "failed"), (None, "no answer on record")])
def test_every_endpoint_says_what_was_really_answered(tmp_path, kind, state):
    if kind:
        put(tmp_path / "sportmonks_xg/last_provider_observation.json", {"http_status_category": kind, "at_utc": NAMING.isoformat(), "captured": 0})
    got = Q.access(tmp_path, NAMING)
    assert got["Sportmonks"]["expected goals (type 5304)"]["state"].startswith(state) and got["Sportmonks"]["line-ups"]["state"] == "no answer on record" and got["second price feed"]["exact-score prices"]["state"] == "off"


def test_the_worker_looks_once_a_day_and_a_fault_costs_nothing(tmp_path, monkeypatch):
    world(tmp_path)
    W.run(tmp_path, lambda: NAMING, {}, only=["zz-update"])
    first = (tmp_path / "v67/usage/sources.json").read_bytes()
    monkeypatch.setattr(Q, "report", lambda *a: 1/0)
    W.run(tmp_path, lambda: NAMING + timedelta(hours=1), {}, only=["zz-update"])
    assert (tmp_path / "v67/usage/sources.json").read_bytes() == first
    states, _ = W.run(tmp_path, lambda: NAMING + timedelta(hours=25), {}, only=["zz-update"])
    rec = C.read(A.report_path(tmp_path, "zz-update"))
    assert states["zz-update"]["status"] == "successful" and "ZeroDivisionError" in " ".join(rec["problems"])
