"""V70's card: one a day, sealed once and in time, from what was stored at that moment, or an honest "no card"."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
import pytest

import v70_config as C
import v70_data as D
import v70_model as M
import v69_model as N
import v70_results as R
import v70_validation as V
import v70_worker as W
from v70_world import DAY, LEAGUE, LIMIT, MINE, at, finish, go, lists, locked, low_limit, odds, scores_of, world  # noqa: F401  low_limit works by being here

REPO = Path(__file__).resolve().parents[1]


def put_prices(root, row, moment, rates):
    """A newer answer of both bookmakers that expects these goals."""
    from v67_world import price_lists, prices
    prices(root, row, moment, lists=price_lists(rates, books=(MINE, "Bravo"), seed=int(row["fixture_id"])))


NIGHT = C.midnight(DAY)
MINUTE, HOUR = timedelta(minutes=1), timedelta(hours=1)
S20 = timedelta(seconds=20)


def read(root, name):
    return json.loads((root/"v70"/name).read_text())


def files(root):
    return sorted(p.relative_to(root/"v70").as_posix() for p in (root/"v70").rglob("*.json"))


# ------------------------------------------------------------------ one card

def test_one_card_at_midnight_with_everything_it_needs(tmp_path):
    rows, rec = locked(tmp_path)
    assert W.faults(rec) == [] and W.saved(tmp_path, DAY) == ("card", rec) and rec["route"] == "midnight" and rec["cutoff"] == NIGHT.isoformat() and rec["issued"] == (NIGHT + S20).isoformat()
    assert len(rec["fixtures"]) == 2 and len({tuple(x) for x in rec["lines"]}) == 5 == len(rec["odds"]) and rec["bookmaker"] == MINE and rec["testing"] and rec["official"] is False
    assert all(f["league"] == "First Division" and f["kickoff_utc"] for f in rec["fixtures"]) and len(rec["next_pairs"]) == 5 and [x["source"] for x in rec["sources"]] == ["prices"]*2
    assert rec["counts"] == {"listed": 8, "not_started": 8, "senior_leagues": 8, "dates_fine": 8, "without_a_fixed_kickoff": 0, "from_prices": 8, "from_football": 0, "usable_in_my_leagues": 8, "with_my_bookmakers": 8, "refused": 0}
    assert rec["coverage"] == pytest.approx(sum(rec["chances"])) and rec["needed_to_break_even"] == pytest.approx(sum(1/o for o in rec["odds"]))
    assert rec["expected_back_per_100"] == pytest.approx(100*sum(c*o for c, o in zip(rec["chances"], rec["odds"]))/5)
    assert rec["next_pairs"] == sorted(rec["next_pairs"], key=lambda p: -p["coverage"]) and rec["next_pairs"][0]["coverage"] <= rec["coverage"] + 1e-12
    assert W.check(tmp_path, NIGHT + HOUR) == []


def test_the_card_is_the_likeliest_pair_of_the_price_forecasts(tmp_path):
    _, rec = locked(tmp_path)
    got = D.day(tmp_path, DAY, NIGHT)
    best = max((sum(c for *_, c in N.five_lines(got["tables"][i], got["tables"][j])), i, j) for i in range(8) for j in range(i + 1, 8))
    assert rec["coverage"] == pytest.approx(best[0]) and {f["fixture_id"] for f in rec["fixtures"]} == {str(got["matches"][k]["f"]["id"]) for k in best[1:]}
    for f, x, grid in zip(rec["fixtures"], rec["sources"], rec["grids"]):
        assert x["main"] == D.main_prices(tmp_path, f["fixture_id"], C.utc(f["kickoff_utc"]), NIGHT) and np.allclose(grid, M.tables([x["main"]["prices"]], M.shape())[0][0]) and x["rates"] == pytest.approx(M.rates(x["main"]["prices"]))


def test_prices_change_the_card_and_football_does_not(tmp_path):
    """V69 would give the same card whatever these prices say. V70 follows them."""
    rows = world(tmp_path)
    for r in rows[2:4]:                                                    # two matches that now look like a dull 0-0
        put_prices(tmp_path, r, NIGHT - HOUR, (.55, .45))
    go(tmp_path, NIGHT + S20)
    assert {f["fixture_id"] for f in read(tmp_path, f"decisions/{DAY}.json")["fixtures"]} == {"102", "103"}


def test_a_match_without_main_market_prices_falls_back_on_v69(tmp_path):
    world(tmp_path, count=2, main=lambda rows: rows[:1])
    go(tmp_path, NIGHT + S20)
    rec = read(tmp_path, f"decisions/{DAY}.json")
    other = next(x for x in rec["sources"] if x["source"] == "football")
    assert sorted(x["source"] for x in rec["sources"]) == ["football", "prices"] and other["main"] is None and len(other["x"]) == 18 and W.faults(rec) == []


def test_later_passes_and_a_second_writer_change_nothing(tmp_path):
    _, rec = locked(tmp_path)
    path = tmp_path/"v70/decisions"/f"{DAY}.json"
    before = path.read_bytes()
    for moment in (MINUTE, 11*MINUTE, HOUR, 4*HOUR, 5*HOUR, 9*HOUR):
        go(tmp_path, NIGHT + moment)
    s = C.settings(tmp_path)
    found = W.look(tmp_path, DAY, NIGHT, s)
    assert W.seal_card(tmp_path, DAY, found, s, at(NIGHT + MINUTE), "midnight") == (False, "this day is sealed already")
    assert C.write(tmp_path, path, {"by": "another writer"}, once=True) is False
    assert path.read_bytes() == before and [x for x in files(tmp_path) if x.startswith(("decisions", "skips"))] == [f"decisions/{DAY}.json"]


def test_two_writers_at_the_same_moment_make_one_card(tmp_path, monkeypatch):
    world(tmp_path)
    s = C.settings(tmp_path)
    found = W.look(tmp_path, DAY, NIGHT, s)
    monkeypatch.setattr(W, "closed", lambda root, day: False)            # both looked before either wrote
    first = W.seal_card(tmp_path, DAY, found, s, at(NIGHT + S20), "midnight")
    kept = (tmp_path/"v70/decisions"/f"{DAY}.json").read_bytes()
    assert first == (True, None) and W.seal_card(tmp_path, DAY, found, s, at(NIGHT + 2*S20), "midnight") == (False, "another writer was first")
    assert (tmp_path/"v70/decisions"/f"{DAY}.json").read_bytes() == kept


@pytest.mark.parametrize("harm", ["lines", "seal", "text", "resealed"])
def test_a_damaged_card_is_never_replaced_graded_or_called_genuine(tmp_path, harm):
    rows, rec = locked(tmp_path)
    path = tmp_path/"v70/decisions"/f"{DAY}.json"
    path.write_text("{" if harm == "text" else json.dumps({**rec, "sha256": "0"*64} if harm == "seal" else {**rec, "lines": [["5-5", "5-5"]]*5} if harm == "lines" else C.seal({**rec, "lines": [["5-5", "5-5"], *rec["lines"][1:]]})))
    before = path.read_bytes()
    finish(tmp_path, DAY, rows, scores_of(rec, rec["lines"][0]), NIGHT + 12*HOUR)
    for moment in (MINUTE, 11*MINUTE, 5*HOUR, 13*HOUR):
        go(tmp_path, NIGHT + moment)
    assert path.read_bytes() == before and not (tmp_path/"v70/skips").exists() and read(tmp_path, f"results/{DAY}.json")["card"]["state"] == "pending"       # as it was before the harm
    assert W.saved(tmp_path, DAY) == ("damaged", None) and read(tmp_path, "scoreboard.json")["damaged"] == [DAY] and any(f"decisions/{DAY}" in x for x in W.check(tmp_path, NIGHT + 13*HOUR))


# ------------------------------------------------------------------ the evening, 11 pm and midnight

def test_the_hourly_preview_is_no_card(tmp_path):
    world(tmp_path)
    assert go(tmp_path, C.opens(DAY) - MINUTE) == ({"validation": f"{V.VERSION} is in force"}, C.opens(DAY)) and not (tmp_path/"v70/previews").exists()
    for n in range(5):
        for late in (S20, 30*MINUTE):                                    # the second pass of the same hour has nothing to do
            go(tmp_path, C.opens(DAY) + n*HOUR + late)
        p = read(tmp_path, f"previews/{DAY}.json")
        assert len(p["looks"]) == n + 1 and p["label"] == "not locked, can change" and p["locked"] is False and len(p["card"]["lines"]) == 5
    assert not W.closed(tmp_path, DAY) and W.next_step(tmp_path, C.settings(tmp_path), C.opens(DAY) + 4*HOUR + MINUTE) == C.early(DAY)


def test_at_11_pm_a_card_with_a_match_before_1_am_is_sealed(tmp_path):
    world(tmp_path, hours=0)                                             # kickoffs from midnight, two every half hour
    go(tmp_path, C.early(DAY) + S20)
    rec = read(tmp_path, f"decisions/{DAY}.json")
    assert rec["route"] == "early" and rec["cutoff"] == C.early(DAY).isoformat() and C.utc(rec["first_kickoff"]) < C.one_am(DAY) and W.faults(rec) == []


def test_a_match_at_midnight_itself_can_be_on_the_11_pm_card(tmp_path):
    world(tmp_path, hours=0, count=4)
    lists(tmp_path, DAY, [{**r, "kickoff_utc": NIGHT.isoformat()} for r in json.loads(next((tmp_path/"zz_agents/v66/raw").glob(f"{NIGHT.date()}-*.json")).read_text())["fixtures"] if r["status"] == "NS"] + [], NIGHT - 2*HOUR)
    found = W.look(tmp_path, DAY, W.cutoff(DAY, C.early(DAY) + S20), C.settings(tmp_path))
    assert found["card"] and {f["kickoff_utc"] for f in found["card"]["fixtures"]} == {NIGHT.isoformat()}


def test_at_11_pm_a_later_card_waits_for_midnight(tmp_path):
    rows = world(tmp_path, hours=1)                                      # the first kickoff is at 1 am sharp
    go(tmp_path, C.early(DAY) + S20)
    assert not W.closed(tmp_path, DAY) and read(tmp_path, f"previews/{DAY}.json")["looks"][-1]["state"] == "card"
    go(tmp_path, C.early(DAY) + 30*MINUTE)
    assert len(read(tmp_path, f"previews/{DAY}.json")["looks"]) == 1
    for r in rows:
        odds(tmp_path, r, NIGHT - 5*MINUTE)                              # what arrives until midnight counts
    go(tmp_path, NIGHT + S20)
    rec = read(tmp_path, f"decisions/{DAY}.json")
    assert rec["route"] == "midnight" and rec["odds_received"] == [(NIGHT - 5*MINUTE).isoformat()]*2


def test_a_failed_11_pm_look_is_tried_again(tmp_path, monkeypatch):
    world(tmp_path, hours=0)
    real = V.day
    monkeypatch.setattr(V, "day", lambda *a, **k: 1/0)
    go(tmp_path, C.early(DAY) + S20)
    assert read(tmp_path, f"previews/{DAY}.json")["looks"][-1]["state"] == "failed" and "ZeroDivisionError" in read(tmp_path, f"previews/{DAY}.json")["why"][0]
    monkeypatch.setattr(V, "day", real)
    go(tmp_path, C.early(DAY) + 5*MINUTE)
    assert not W.closed(tmp_path, DAY)
    go(tmp_path, C.early(DAY) + 11*MINUTE)
    rec = read(tmp_path, f"decisions/{DAY}.json")
    assert rec["route"] == "early" and C.utc(rec["first_kickoff"]) >= C.utc(rec["cutoff"]) + HOUR


# ------------------------------------------------------------------ the retry and "no card"

def test_tried_again_every_ten_minutes_and_the_matches_start_an_hour_later(tmp_path):
    rows = world(tmp_path, hours=1, priced=lambda rows: [])
    go(tmp_path, NIGHT + S20)
    assert not W.closed(tmp_path, DAY) and "has all five lines at Bet365" in read(tmp_path, f"previews/{DAY}.json")["why"][-1]
    for r in rows:
        odds(tmp_path, r, NIGHT + 12*MINUTE)
    for n in (5, 9):
        go(tmp_path, NIGHT + n*MINUTE)
    assert len(read(tmp_path, f"previews/{DAY}.json")["looks"]) == 1
    go(tmp_path, NIGHT + 11*MINUTE)                                      # the odds arrive a minute later
    assert not W.closed(tmp_path, DAY)
    go(tmp_path, NIGHT + 22*MINUTE)
    rec = read(tmp_path, f"decisions/{DAY}.json")
    assert rec["route"] == "retry" and rec["cutoff"] == (NIGHT + 22*MINUTE).isoformat() and C.utc(rec["first_kickoff"]) >= NIGHT + 82*MINUTE
    assert W.faults(rec) == []


def test_at_4_am_the_day_is_closed_with_its_reason_and_never_filled_in(tmp_path):
    rows = world(tmp_path, hours=8, priced=lambda rows: [])
    moment = NIGHT + S20
    while moment < C.ends(DAY):
        go(tmp_path, moment)
        moment += 10*MINUTE
    assert len(read(tmp_path, f"previews/{DAY}.json")["looks"]) == 24 and not W.closed(tmp_path, DAY)
    assert W.next_step(tmp_path, C.settings(tmp_path), C.ends(DAY) - MINUTE) == C.ends(DAY)
    go(tmp_path, C.ends(DAY) + S20)
    skip = read(tmp_path, f"skips/{DAY}.json")
    assert W.saved(tmp_path, DAY) == ("no card", skip) and skip["why"] == ["no pair of two matches that start at least an hour later has all five lines at Bet365 in the chosen leagues"]
    before = (tmp_path/"v70/skips"/f"{DAY}.json").read_bytes()
    for r in rows:
        odds(tmp_path, r, C.ends(DAY) + 5*MINUTE)
    for n in (10, 30, 120):
        go(tmp_path, C.ends(DAY) + n*MINUTE)
    assert (tmp_path/"v70/skips"/f"{DAY}.json").read_bytes() == before and not (tmp_path/"v70/decisions").exists()


def test_a_night_without_a_run_says_so(tmp_path):
    world(tmp_path)
    go(tmp_path, C.ends(DAY) + 2*24*HOUR + 5*HOUR)
    assert [x for x in files(tmp_path) if x.startswith("skips")] == [f"skips/{C.later(DAY, n)}.json" for n in range(3)]
    assert "V70 made no look" in read(tmp_path, f"skips/{DAY}.json")["why"][0]
    assert read(tmp_path, "scoreboard.json")["scheduled_days"] == 3


def test_nothing_is_made_for_a_day_before_the_first_one(tmp_path):
    world(tmp_path, first_day=C.later(DAY, 1))
    for moment in (C.opens(DAY) + S20, C.early(DAY) + S20, NIGHT + S20, C.ends(DAY) + S20):
        go(tmp_path, moment)
    assert files(tmp_path) == ["protocol.json", "settings.json", "switch.json", "validation.json"]


# ------------------------------------------------------------------ what is checked before a seal

def test_old_lists_results_and_odds_make_no_card(tmp_path):
    for name, hours, word in (("lists", 17, "the fixture list of"), ("odds", 13, "the bookmaker's update is 13.5 hours old, more than 12")):
        root = tmp_path/name
        world(root, hours_before=hours)
        go(root, NIGHT + S20)
        assert not W.closed(root, DAY) and any(word in x for x in read(root, f"previews/{DAY}.json")["why"]), name


def test_old_results_stop_the_football_forecast_and_not_the_prices(tmp_path):
    for name, main in (("prices", lambda rows: rows), ("football", lambda rows: [])):
        root = tmp_path/name
        rows = world(root, hours_before=30)
        lists(root, DAY, rows, NIGHT - HOUR)
        for r in rows:
            odds(root, r, NIGHT - HOUR, main=bool(main(rows)))
        go(root, NIGHT + S20)
        assert W.closed(root, DAY) == (name == "prices") and not (root/"v70/forecasts").exists()           # V69 could not be compared fairly that night
    assert read(root, f"previews/{DAY}.json")["why"] == ["only 0 usable matches in the chosen leagues, at least 2 are needed", "the newest stored result is 30.0 hours old, more than 24"]


def test_a_missing_list_makes_no_card(tmp_path):
    world(tmp_path)
    next((tmp_path/"zz_agents/v66/raw").glob(f"{DAY}-*.json")).unlink()
    go(tmp_path, NIGHT + S20)
    assert not W.closed(tmp_path, DAY) and read(tmp_path, f"previews/{DAY}.json")["why"] == [f"there is no stored fixture list of {DAY}"]


def test_two_usable_matches_are_enough_and_one_is_not(tmp_path):
    for count in (1, 2):
        root = tmp_path/str(count)
        world(root, count=count)
        go(root, NIGHT + S20)
        assert W.closed(root, DAY) == (count == 2)
    assert read(tmp_path/"1", f"previews/{DAY}.json")["why"] == ["only 1 usable matches in the chosen leagues, at least 2 are needed"]


@pytest.mark.parametrize("change, word", [({"status": "PST"}, "no longer marked as not started"), ({"status": "1H"}, "no longer marked as not started"), ({"kickoff_utc": (NIGHT + 9*HOUR).isoformat()}, "another kickoff"), ({"home_team_id": "20"}, "other teams"), (None, "not in the newest fixture list")])
def test_both_matches_are_read_again_right_before_the_seal(tmp_path, change, word):
    rows, s = world(tmp_path), C.settings(tmp_path)
    found = W.look(tmp_path, DAY, NIGHT, s)
    one = found["card"]["fixtures"][0]["fixture_id"]
    lists(tmp_path, DAY, [x for r in rows for x in ([r] if r["fixture_id"] != one else [{**r, **change}] if change else [])], NIGHT + timedelta(seconds=10))
    done, why = W.seal_card(tmp_path, DAY, found, s, at(NIGHT + S20), "midnight")
    assert not done and word in why and not W.closed(tmp_path, DAY)


def test_the_bookmakers_newest_list_must_still_have_all_five(tmp_path):
    rows, s = world(tmp_path), C.settings(tmp_path)
    found = W.look(tmp_path, DAY, NIGHT, s)
    one, gone = found["card"]["fixtures"][0]["fixture_id"], tuple(map(int, found["card"]["lines"][0][0].split("-")))
    odds(tmp_path, next(r for r in rows if r["fixture_id"] == one), NIGHT + timedelta(seconds=10), without=(gone,))
    done, why = W.seal_card(tmp_path, DAY, found, s, at(NIGHT + S20), "midnight")
    assert not done and "exact-score prices of" in why and "do not stand any more" in why


def test_a_look_that_took_too_long_is_not_sealed(tmp_path):
    world(tmp_path, hours=1, count=4)
    s = C.settings(tmp_path)
    found = W.look(tmp_path, DAY, NIGHT, s)
    done, why = W.seal_card(tmp_path, DAY, found, s, at(C.utc(found["card"]["fixtures"][0]["kickoff_utc"]) - 44*MINUTE), "midnight")
    assert not done and "too close" in why


def test_a_card_that_fails_its_own_check_is_a_failed_look_and_no_crash(tmp_path):
    """Odds that were just young enough at midnight, a newer list right after it, and a look that starts five minutes late."""
    rows = world(tmp_path, hours=8, hours_before=7, priced=lambda rows: [])
    for r in rows:
        odds(tmp_path, r, NIGHT - 12*HOUR + 34*MINUTE)                    # the bookmaker set them half an hour before
        odds(tmp_path, r, NIGHT + 2*MINUTE)
    go(tmp_path, NIGHT + 5*MINUTE)
    p = read(tmp_path, f"previews/{DAY}.json")
    assert not W.closed(tmp_path, DAY) and p["looks"][-1]["state"] == "failed" and "failed its own check" in p["why"][0]
    go(tmp_path, NIGHT + 15*MINUTE)
    assert W.saved(tmp_path, DAY)[0] == "card"


def test_nothing_is_sealed_after_4_am(tmp_path):
    world(tmp_path, hours=8)
    s = C.settings(tmp_path)
    found = W.look(tmp_path, DAY, C.ends(DAY) - S20, s)
    assert W.seal_card(tmp_path, DAY, found, s, at(C.ends(DAY)), "retry") == (False, "it is past 4 am") and W.seal_card(tmp_path, DAY, found, s, at(C.ends(DAY) - timedelta(seconds=1)), "retry") == (True, None)


def test_a_match_without_a_fixed_time_cannot_block_the_day(tmp_path):
    """V69 waits all night when its likeliest pair has such a match. V70 leaves it out first and takes the next pair."""
    best = [f["fixture_id"] for f in locked(tmp_path/"all")[1]["fixtures"]]
    root = tmp_path/"one"
    rows = world(root)
    lists(root, DAY, [{**r, "status": "TBD"} if r["fixture_id"] == best[0] else r for r in rows], NIGHT - HOUR)
    go(root, NIGHT + S20)
    rec = read(root, f"decisions/{DAY}.json")
    assert best[0] not in [f["fixture_id"] for f in rec["fixtures"]] and rec["counts"]["without_a_fixed_kickoff"] == 1 and W.faults(rec) == []


def test_a_kickoff_that_is_no_longer_fixed_stops_the_seal(tmp_path):
    rows, s = world(tmp_path), C.settings(tmp_path)
    found = W.look(tmp_path, DAY, NIGHT, s)
    lists(tmp_path, DAY, [{**r, "status": "TBD"} for r in rows], NIGHT + timedelta(seconds=10))
    done, why = W.seal_card(tmp_path, DAY, found, s, at(NIGHT + S20), "midnight")
    assert not done and "has no fixed kickoff time yet" in why


def test_prices_that_are_taken_back_stop_the_seal(tmp_path):
    rows, s = world(tmp_path), C.settings(tmp_path)
    found = W.look(tmp_path, DAY, NIGHT, s)
    one = found["card"]["fixtures"][0]["fixture_id"]
    path = next((tmp_path/"v47_pro_five/odds"/one).glob("*.json"))
    rec = json.loads(path.read_text())
    from v66_data import digest
    rec["observed_at_utc"] = (NIGHT + timedelta(seconds=10)).isoformat()
    rec["other_markets"][MINE]["1x2"]["suspended"] = True
    rec["record_sha256"] = digest({k: v for k, v in rec.items() if k != "record_sha256"})
    (path.parent/"newer.json").write_text(json.dumps(rec))
    done, why = W.seal_card(tmp_path, DAY, found, s, at(NIGHT + S20), "midnight")
    assert not done and "do not stand any more" in why


def test_only_the_owners_bookmaker_counts_for_the_bet_and_only_bet365_for_the_scores(tmp_path):
    world(tmp_path, books=("Bravo", "Charlie"))
    go(tmp_path, NIGHT + S20)
    p = read(tmp_path, f"previews/{DAY}.json")
    assert p["card"] is None and p["counts"]["from_prices"] == 0 and p["counts"]["from_football"] == 8 and p["counts"]["with_my_bookmakers"] == 0 and not W.closed(tmp_path, DAY)


# ------------------------------------------------------------------ the owner's leagues

def two_leagues(root, monkeypatch, mine):
    """Eight matches, the first four of another league, and a card that may come from ``mine`` alone."""
    second = {"id": 2, "country": "Farland", "league": "Second League"}
    rows = world(root, leagues=[x for x in (LEAGUE, second) if x["id"] in mine])
    lists(root, DAY, [*({**r, "league_id": 2, "league": "Second League", "country": "Farland"} for r in rows[:4]), *rows[4:], {**rows[0], "fixture_id": "91", "home_team_id": "21", "away_team_id": "22", "kickoff_utc": (NIGHT - 6*HOUR).isoformat(), "status": "FT", "regulation_score": {"home": 1, "away": 0}}], NIGHT - 2*HOUR)
    go(root, NIGHT + S20)
    return read(root, f"decisions/{DAY}.json")


def test_only_matches_of_the_owners_leagues_are_on_the_card(tmp_path, monkeypatch):
    every, one, two = (two_leagues(tmp_path/str(n), monkeypatch, mine) for n, mine in enumerate(((1, 2), (1,), (2,))))
    for rec, leagues in ((every, {1, 2}), (one, {1}), (two, {2})):
        assert {f["league_id"] for f in rec["fixtures"]} <= leagues and rec["my_leagues"] == sorted(leagues) and W.faults(rec) == [] and rec["counts"]["usable_in_my_leagues"] == 4*len(leagues)
    assert every["coverage"] == max(x["coverage"] for x in (every, one, two)) and len({tuple(f["fixture_id"] for f in x["fixtures"]) for x in (one, two)}) == 2
    wrong = C.seal({**one, "my_leagues": [2]})
    assert W.faults(wrong) == ["a match is not from the owner's leagues"] and all({*p["fixture_ids"]} <= {"104", "105", "106", "107"} for p in one["next_pairs"])


def test_without_a_match_in_the_owners_leagues_there_is_no_card(tmp_path):
    world(tmp_path, leagues=[{"id": 39, "country": "England", "league": "Premier League"}])
    go(tmp_path, NIGHT + S20)
    p = read(tmp_path, f"previews/{DAY}.json")
    assert not W.closed(tmp_path, DAY) and p["card"] is None and p["why"] == ["only 0 usable matches in the chosen leagues, at least 2 are needed"] and p["counts"]["usable_in_my_leagues"] == 0


def test_a_new_list_changes_the_preview_at_the_next_pass_and_no_locked_card(tmp_path):
    world(tmp_path)
    now = C.opens(DAY) + 5*MINUTE
    go(tmp_path, now)
    s = C.settings(tmp_path)
    C.write(tmp_path, tmp_path/"v70/settings.json", C.make_settings([MINE], DAY, now, leagues=[{"id": 39, "country": "England", "league": "Premier League"}]))
    go(tmp_path, now + 5*MINUTE)
    assert [x["state"] for x in read(tmp_path, f"previews/{DAY}.json")["looks"]] == ["card", "no card"]
    go(tmp_path, now + 10*MINUTE)
    assert len(read(tmp_path, f"previews/{DAY}.json")["looks"]) == 2
    C.write(tmp_path, tmp_path/"v70/settings.json", s)
    go(tmp_path, NIGHT + S20)
    before = (tmp_path/"v70/decisions"/f"{DAY}.json").read_bytes()
    W.change_leagues(tmp_path, ["39"], NIGHT + MINUTE)
    go(tmp_path, NIGHT + HOUR)
    assert (tmp_path/"v70/decisions"/f"{DAY}.json").read_bytes() == before and W.check(tmp_path, NIGHT + HOUR) == []


def test_the_list_of_leagues(tmp_path):
    assert C.clean_leagues(C.LEAGUES) == sorted(C.LEAGUES, key=lambda x: x["id"]) and len(C.LEAGUES) == 45 and all(N.senior(x["country"], x["league"], x["id"]) for x in C.LEAGUES)
    assert {186, 200, 202, 233, 288} < {x["id"] for x in C.LEAGUES} and not {x["country"] for x in C.LEAGUES} & {"Ethiopia", "Senegal", "Kenya", "Zambia", "Benin"}          # not before the owner has seen their odds
    for bad in ([], [{"id": "39", "country": "a", "league": "b"}], [LEAGUE, LEAGUE], [{"id": 1, "country": "", "league": "b"}]):
        with pytest.raises(ValueError):
            C.clean_leagues(bad)
    world(tmp_path)
    now = NIGHT - 5*HOUR
    assert [x["id"] for x in W.change_leagues(tmp_path, ["40", " 39", "1", "39"], now)] == [1, 39, 40]
    s = C.settings(tmp_path)
    assert s["bookmakers"] == [MINE] and s["first_day"] == DAY and s["changes"] == [{"at": now.isoformat(), "leagues_added": [39, 40], "leagues_removed": []}] and s["leagues"][0] == LEAGUE
    for bad in (["999999"], ["x"], [""]):
        with pytest.raises(ValueError):
            W.change_leagues(tmp_path, bad, now)
    assert C.settings(tmp_path) == s
    W.change_books(tmp_path, ["Bravo"], now)
    assert C.settings(tmp_path)["leagues"] == s["leagues"]


# ------------------------------------------------------------------ the 10% limit

def test_the_limit_is_ten_percent():
    assert LIMIT == C.RULES["least_chance"] == .10


def test_only_a_card_at_or_above_the_limit_is_sealed(tmp_path, monkeypatch):
    chance = locked(tmp_path/"free")[1]["coverage"]
    for name, limit, sealed in (("at", chance, True), ("above", chance + 1e-9, False)):
        monkeypatch.setattr(C, "LEAST_CHANCE", limit)
        root = tmp_path/name
        world(root)
        for moment in (NIGHT - 3*HOUR, NIGHT + S20, NIGHT + 12*MINUTE):
            go(root, moment)
        p = read(root, f"previews/{DAY}.json")
        assert [x["state"] for x in p["looks"]] == (["card"]*2 if sealed else ["no card"]*3) and W.closed(root, DAY) == sealed == bool(p["card"])
        if sealed:
            rec = read(root, f"decisions/{DAY}.json")
            assert rec["least_chance"] == limit <= rec["coverage"] and W.faults(rec) == []
            continue
        assert len(p["why"]) == 1 and f"has a stated chance of {int(10000*chance)/100:.2f}%" in p["why"][0]
        go(root, C.ends(DAY) + S20)
        assert read(root, f"skips/{DAY}.json")["why"] == p["why"] and not (root/"v70/decisions").exists() and W.check(root, C.ends(DAY) + HOUR) == []


def test_below_the_limit_nothing_is_sealed_at_11_pm(tmp_path, monkeypatch):
    world(tmp_path, hours=0)
    monkeypatch.setattr(C, "LEAST_CHANCE", .5)
    go(tmp_path, C.early(DAY) + S20)
    assert not W.closed(tmp_path, DAY) and read(tmp_path, f"previews/{DAY}.json")["why"][0].endswith("At least 50% is needed")


def test_a_likelier_pair_that_is_priced_in_the_night_can_still_be_the_card(tmp_path, monkeypatch):
    best = locked(tmp_path/"all")[1]
    some = [f["fixture_id"] for f in best["fixtures"]]
    root = tmp_path/"late"
    rows = world(root, priced=lambda rows: [r for r in rows if r["fixture_id"] not in some])
    monkeypatch.setattr(C, "LEAST_CHANCE", best["coverage"] - 1e-9)
    go(root, NIGHT + S20)
    assert not W.closed(root, DAY)
    for r in rows:
        if r["fixture_id"] in some:
            odds(root, r, NIGHT + 5*MINUTE)
    go(root, NIGHT + 12*MINUTE)
    rec = read(root, f"decisions/{DAY}.json")
    assert [f["fixture_id"] for f in rec["fixtures"]] == some and rec["route"] == "retry" and W.faults(rec) == []


def test_the_closed_day_says_when_each_reason_was_given(tmp_path, monkeypatch):
    world(tmp_path, hours=1.5)
    monkeypatch.setattr(C, "LEAST_CHANCE", .5)
    for minutes in (*range(0, 240, 10), 241):
        go(tmp_path, NIGHT + minutes*MINUTE + S20)
    rec = read(tmp_path, f"skips/{DAY}.json")
    assert len(rec["why"]) > 1 and rec["why"][0].startswith("at 00:00: the likeliest pair") and all(w.startswith("at 0") for w in rec["why"]) and W.check(tmp_path, C.ends(DAY) + HOUR) == []


def test_the_check_knows_the_limit(tmp_path):
    rec = locked(tmp_path)[1]
    for wrong in (.5, .04):
        assert W.faults(C.seal({**rec, "least_chance": wrong})) == ["its stated chance is below the limit, or its limit is not the sealed one"]


def test_the_check_works_the_scores_out_again_from_the_prices(tmp_path):
    rec = locked(tmp_path)[1]
    def but(**k):                                                           # the first match's source with something else in it
        return C.seal({**rec, "sources": [{**rec["sources"][0], **k}, rec["sources"][1]]})
    main = rec["sources"][0]["main"]
    other = {**main, "prices": {**main["prices"], "1x2": {**main["prices"]["1x2"], "Home": main["prices"]["1x2"]["Home"] + .05}}}
    assert W.faults(but(main=other))[0] == "a score table does not follow from its prices or from V69's numbers"
    for bad in ({"bookmaker": "Bravo"}, {"received": (NIGHT - 13*HOUR).isoformat()}, {"received": (NIGHT + S20).isoformat()}, {"updated": NIGHT.isoformat()}):
        assert W.faults(but(main={**main, **bad}))[0].startswith("its match-result and goal prices are not Bet365's from the right time"), bad


# ------------------------------------------------------------------ what arrives later

def test_what_arrives_after_the_moment_of_the_look_changes_nothing(tmp_path):
    """A result, a price and a list that came after midnight, but before the look ran, are not seen. After the lock nothing moves."""
    a, b = tmp_path/"a", tmp_path/"b"
    _, rec = locked(a)
    rows = world(b)
    late = NIGHT + timedelta(seconds=10)
    for r in rows:
        odds(b, r, late, without=())
    lists(b, DAY, [*rows, {**rows[0], "fixture_id": "91", "home_team_id": "1", "away_team_id": "22", "kickoff_utc": (NIGHT - 6*HOUR).isoformat(), "status": "FT", "regulation_score": {"home": 9, "away": 0}}], late)
    go(b, NIGHT + S20)
    got = read(b, f"decisions/{DAY}.json")
    same = ("fixtures", "lines", "chances", "odds", "grids", "odds_received", "counts", "cutoff")
    assert {k: got[k] for k in same} == {k: rec[k] for k in same}
    before = (b/"v70/decisions"/f"{DAY}.json").read_bytes()
    for r in rows:
        odds(b, r, NIGHT + 30*MINUTE)
    finish(b, DAY, rows, scores_of(rec, rec["lines"][0]), NIGHT + 12*HOUR)
    for moment in (40*MINUTE, 3*HOUR, 13*HOUR):
        go(b, NIGHT + moment)
    assert (b/"v70/decisions"/f"{DAY}.json").read_bytes() == before


# ------------------------------------------------------------------ the nights the clocks change

@pytest.mark.parametrize("day, offset_before, hours", [("2027-04-04", 11, 5), ("2027-10-03", 10, 3)])
def test_the_nights_the_clocks_change(tmp_path, day, offset_before, hours):
    start = C.midnight(day)
    assert start == datetime.fromisoformat(day).replace(tzinfo=timezone.utc) - offset_before*HOUR and C.ends(day) - start == hours*HOUR
    assert start - C.early(day) == HOUR and start - C.opens(day) == 6*HOUR and C.one_am(day) - start == HOUR
    assert C.ends(day).astimezone(C.SYDNEY).hour == 4 and [C.open_day(x) for x in (C.opens(day) - MINUTE, C.opens(day), C.ends(day) - MINUTE, C.ends(day))] == [None, day, day, None]
    after = C.later(day, 1)
    assert C.opens(after).astimezone(C.SYDNEY).strftime("%H:%M") == "18:00" and C.midnight(after) - start == (20 + hours)*HOUR        # a day of 25 hours, and one of 23
    rows = world(tmp_path, day, hours=8, priced=lambda rows: [])
    moment, looks = start + S20, 0
    while moment < C.ends(day):
        go(tmp_path, moment)
        moment, looks = moment + 10*MINUTE, looks + 1
    assert looks == 6*hours == len(read(tmp_path, f"previews/{day}.json")["looks"]) and not W.closed(tmp_path, day)
    go(tmp_path, C.ends(day) + S20)
    assert W.saved(tmp_path, day)[0] == "no card"
    other = tmp_path/"card"
    _, rec = locked(other, day)
    assert rec["route"] == "midnight" and W.faults(rec) == [] and all(C.sydney_day(f["kickoff_utc"]) == day for f in rec["fixtures"])
    assert rows


# ------------------------------------------------------------------ the night's list: single matches, V70 beside V69

def test_every_priced_match_of_every_league_is_sealed_once_in_the_night(tmp_path):
    rows = world(tmp_path, count=8, main=lambda rows: rows[:6], leagues=[{"id": 39, "country": "England", "league": "Premier League"}])
    go(tmp_path, C.early(DAY) + S20)
    assert not (tmp_path/"v70/forecasts").exists()
    did, _ = go(tmp_path, NIGHT + S20)
    rec = read(tmp_path, f"forecasts/{DAY}.json")
    assert "match forecasts sealed" in did["look"] and not W.closed(tmp_path, DAY)                     # no card that night, and still a list
    assert [m["fixture_id"] for m in rec["matches"]] == [r["fixture_id"] for r in rows[:6]] and all(len(m["x"]) == 18 for m in rec["matches"]) and W.forecasts(tmp_path, DAY) == rec and W.forecast_faults(rec) == []
    before = (tmp_path/"v70/forecasts"/f"{DAY}.json").read_bytes()
    for n in (11, 22, 60):
        go(tmp_path, NIGHT + n*MINUTE)
    assert (tmp_path/"v70/forecasts"/f"{DAY}.json").read_bytes() == before


def test_a_card_sealed_at_11_pm_still_gets_its_list_at_midnight(tmp_path):
    world(tmp_path, hours=0)
    go(tmp_path, C.early(DAY) + S20)
    card = (tmp_path/"v70/decisions"/f"{DAY}.json").read_bytes()
    shown = read(tmp_path, f"previews/{DAY}.json")
    assert W.next_step(tmp_path, C.settings(tmp_path), C.early(DAY) + MINUTE) == NIGHT
    did, after = go(tmp_path, NIGHT + S20)
    now, p = read(tmp_path, f"forecasts/{DAY}.json"), read(tmp_path, f"previews/{DAY}.json")
    assert did["look"] == f"{DAY}: the card was sealed before, match forecasts sealed" and after == C.opens(C.later(DAY, 1))
    assert now["cutoff"] == NIGHT.isoformat() and all(C.utc(m["kickoff_utc"]) > NIGHT + S20 for m in now["matches"]) and len(now["matches"]) == 6          # two had kicked off at midnight itself
    assert (tmp_path/"v70/decisions"/f"{DAY}.json").read_bytes() == card and p["card"] == shown["card"] and p["looks"][-1]["only"] == "match forecasts" and W.check(tmp_path, NIGHT + HOUR) == []


def test_a_list_that_was_changed_is_reported_and_not_used(tmp_path):
    locked(tmp_path)
    path = tmp_path/"v70/forecasts"/f"{DAY}.json"
    rec = json.loads(path.read_text())
    one = rec["matches"][0]
    for bad in ({**rec, "matches": []}, C.seal({**rec, "issued": (NIGHT + 7*HOUR).isoformat()}), C.seal({**rec, "matches": [one, one]}), C.seal({**rec, "matches": [{**one, "x": [1.]}]}),
                C.seal({**rec, "matches": [{**one, "main": {**one["main"], "received": (NIGHT - 13*HOUR).isoformat()}}]}), C.seal({**rec, "matches": [{**one, "main": None}]})):
        path.write_text(json.dumps(bad))
        assert W.forecasts(tmp_path, DAY) is None and any(x.startswith("forecasts/") for x in W.check(tmp_path, NIGHT + 8*HOUR))


# ------------------------------------------------------------------ the first pass after the release

def test_the_first_pass_starts_it_and_no_later_one_does(tmp_path):
    C.write(tmp_path, tmp_path/"v70/switch.json", {"mode": "shadow", "note": "as it was released"})
    assert W.check(tmp_path, NIGHT) == []
    did, after = go(tmp_path, C.opens(DAY) - 3*HOUR)
    s = C.settings(tmp_path)
    assert did == {"started": f"the first card can be for {DAY}", "validation": f"{V.VERSION} is in force"} and after == C.opens(DAY) and s["first_day"] == DAY and s["bookmakers"] == ["Bet365"] and len(s["leagues"]) == 45 and read(tmp_path, "switch.json")["note"] == "as it was released"
    go(tmp_path, C.opens(DAY) - 2*HOUR)
    assert C.settings(tmp_path) == s
    (tmp_path/"v70/settings.json").unlink()                                 # lost later: a fault for a person, never a new start
    with pytest.raises(ValueError):
        go(tmp_path, C.opens(DAY) - HOUR)


def test_switched_off_it_does_not_start(tmp_path):
    C.write(tmp_path, tmp_path/"v70/switch.json", {"mode": "off"})
    assert go(tmp_path, NIGHT) == (None, None) and files(tmp_path) == ["switch.json"]


# ------------------------------------------------------------------ where it may write and what it may open

def test_it_writes_only_below_its_own_folder(tmp_path):
    (tmp_path/"v65").mkdir()
    (tmp_path/"v70").mkdir()
    (tmp_path/"v70/link").symlink_to(tmp_path/"v65")
    for path in (tmp_path/"v65/weights.json", tmp_path/"v70/../v65/x.json", tmp_path/"v70.json", tmp_path/"v70/link/x.json", tmp_path/"v70", Path("/tmp/v70/x.json")):
        with pytest.raises(PermissionError):
            C.write(tmp_path, path, {})
    assert list((tmp_path/"v65").iterdir()) == [] and C.write(tmp_path, tmp_path/"v70/previews/x.json", {})
    with pytest.raises(ValueError):
        C.path_of(tmp_path, "decisions", "../../v65/x")


def test_a_whole_day_touches_no_other_file(tmp_path):
    rows, rec = locked(tmp_path)
    finish(tmp_path, DAY, rows, scores_of(rec, rec["lines"][2]), NIGHT + 12*HOUR)
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file() and "v70" not in p.parts}
    go(tmp_path, NIGHT + 13*HOUR)
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file() and "v70" not in p.parts} == before


WATCH = '''
import json, sys
sys.path[:0] = [{repo!r}, {tests!r}]
opened, sent = [], []
sys.addaudithook(lambda e, a: opened.append(str(a[0])) if e == "open" else sent.append(e) if e.startswith("socket.connect") or e.startswith("urllib") else None)
from datetime import timedelta
from pathlib import Path
import v70_config as C, v70_worker as W
root, day = Path({root!r}), {day!r}
opened.clear()
C.LEAST_CHANCE = .05                         # as in the other tests of this world
for moment in (C.opens(day), C.early(day), C.midnight(day)):
    W.run(root, lambda: moment + timedelta(seconds=20), {{}})
print(json.dumps({{"opened": [x for x in opened if x.startswith(str(root))], "sent": sent}}))
'''


def test_before_its_lock_it_opens_no_forecast_of_another_engine_and_sends_nothing(tmp_path):
    root = tmp_path/"data"
    world(root)
    traps = [root/p for p in ("zz_agents/exact_five_big/decisions", "zz_agents/v65/week", "zz_agents/v66/decisions", "zz_agents/v66/previews", "v67/decisions", "v67/selections", "v67/combined", "v68/decisions", "v68/engines", "v68/outlook", "v68/pairs", "v68/helper")]
    for folder in traps:
        folder.mkdir(parents=True)
        (folder/f"{DAY}.json").write_text('{"trap": true}')
    got = subprocess.run([sys.executable, "-c", WATCH.format(repo=str(REPO), tests=str(REPO/"tests"), root=str(root), day=DAY)], capture_output=True, text=True, check=True, env={k: v for k, v in os.environ.items() if "KEY" not in k and "TOKEN" not in k})
    seen = json.loads(got.stdout.splitlines()[-1])
    assert (root/"v70/decisions"/f"{DAY}.json").exists() and seen["sent"] == []
    assert seen["opened"] and [x for x in seen["opened"] if any(x.startswith(str(t)) for t in traps)] == []
    kinds = {Path(x).relative_to(root).parts[:3] for x in seen["opened"]}
    assert {k[0] for k in kinds} <= {"v70", "v47_pro_five", "zz_agents", "v67", "v68", "v24_market_catalog", "v21_sources"}
    assert {k for k in kinds if k[0] == "zz_agents"} <= {("zz_agents", "v66", "raw"), ("zz_agents", "v66", "teams")} and {k[1] for k in kinds if k[0] in ("v67", "v68")} <= {"fixtures", "bookmakers"}


def test_the_code_names_no_other_engine_and_no_key():
    for path in REPO.glob("v70_*.py"):
        words = path.read_text(encoding="utf-8")
        assert "import v68" not in words and "from v68" not in words and "import requests" not in words and "urllib" not in words, path.name
        assert not [w for w in ("API_FOOTBALL", "ANTHROPIC", "OPENAI", "TELEGRAM_", "secrets") if w in words], path.name
    flow = (REPO/".github/workflows/v70-testing.yml").read_text(encoding="utf-8")
    assert "secrets." not in flow and "V70_ENGINE" in flow and "group: ${{" in flow and "cancel-in-progress: false" in flow


# ------------------------------------------------------------------ the switch and the settings

def test_the_switch_and_the_variable_stop_it(tmp_path):
    world(tmp_path)
    for env in ({"V70_ENGINE": "off"}, {"V70_ENGINE": "OFF"}, {"V70_ENGINE": "official"}):
        assert W.run(tmp_path, at(NIGHT + S20), env) == (None, None)
    for text in ('{"mode": "off"}', '{"mode": "official"}', "{", "[]", ""):
        (tmp_path/"v70/switch.json").write_text(text)
        assert W.run(tmp_path, at(NIGHT + S20), {}) == (None, None)
    (tmp_path/"v70/switch.json").unlink()
    assert W.run(tmp_path, at(NIGHT + S20), {"V70_ENGINE": "shadow"}) == (None, None) and files(tmp_path) == ["protocol.json", "settings.json"]
    assert C.MODES == ("off", "shadow")


def test_saved_records_stay_when_it_is_switched_off(tmp_path):
    _, rec = locked(tmp_path)
    C.write(tmp_path, tmp_path/"v70/switch.json", {"mode": "off"})
    assert go(tmp_path, NIGHT + 30*HOUR) == (None, None) and W.saved(tmp_path, DAY) == ("card", rec) and W.check(tmp_path, NIGHT + 60*HOUR) == []


def test_settings_changed_by_hand_or_another_kit_are_refused(tmp_path, monkeypatch):
    world(tmp_path)
    s = read(tmp_path, "settings.json")
    for bad in ({**s, "bookmakers": ["Unibet"]}, C.seal({**s, "rules": {**s["rules"], "lines": 6}}), C.seal({**s, "kit": {}}), C.seal({**s, "bookmakers": []})):
        (tmp_path/"v70/settings.json").write_text(json.dumps(bad))
        with pytest.raises(ValueError):
            go(tmp_path, NIGHT + S20)
        assert W.check(tmp_path, NIGHT + S20)
    (tmp_path/"v70/settings.json").write_text(json.dumps(s))
    monkeypatch.setitem(C.KIT, "v69_model.py", "0"*64)
    with pytest.raises(ValueError):
        go(tmp_path, NIGHT + S20)
    assert not W.closed(tmp_path, DAY)


def test_the_kits_files_are_the_sealed_ones(tmp_path):
    assert C.kit_problems() == [] and C.ODDS_AGE == D.ODDS_AGE and C.LEAST_MATCHES == M.LEAST_MATCHES == 2
    for name in C.KIT:
        shutil.copy(REPO/name, tmp_path/name)
    (tmp_path/"v70_shape.json").write_text("{}")
    assert C.kit_problems(tmp_path) == ["v70_shape.json is not the sealed file of the kit"]


def test_the_owner_can_change_his_bookmakers(tmp_path):
    world(tmp_path)
    now = NIGHT - 5*HOUR
    assert W.change_books(tmp_path, ["bravo", " Bet365 "], now) == ["Bravo", "Bet365"]
    s = C.settings(tmp_path)
    assert s["bookmakers"] == ["Bravo", "Bet365"] and s["first_day"] == DAY and s["changes"] == [{"at": now.isoformat(), "from": ["Bet365"], "to": ["Bravo", "Bet365"]}]
    for bad in (["Nobody"], [" "]):
        with pytest.raises(ValueError):
            W.change_books(tmp_path, bad, now)
    assert C.settings(tmp_path) == s
    go(tmp_path, NIGHT + S20)
    rec = read(tmp_path, f"decisions/{DAY}.json")
    assert rec["my_bookmakers"] == ["Bravo", "Bet365"] and rec["settings_sha256"] == s["sha256"]
    W.change_books(tmp_path, ["Bet365"], NIGHT + HOUR)
    assert W.saved(tmp_path, DAY) == ("card", rec) and W.check(tmp_path, NIGHT + 2*HOUR) == []


@pytest.mark.parametrize("clock, day", [("2027-01-01T17:59:00+11:00", "2027-01-02"), ("2027-01-01T18:00:00+11:00", "2027-01-03"), ("2027-01-01T23:30:00+11:00", "2027-01-03"), ("2027-01-02T01:00:00+11:00", "2027-01-03")])
def test_the_first_day_is_the_first_whose_6_pm_is_ahead(tmp_path, clock, day):
    s = W.start(tmp_path, ["Bet365"], C.utc(clock))
    p = C.protocol(tmp_path)
    assert s["first_day"] == day == p["starts_with_day"] and C.settings(tmp_path) == s and C.mode(tmp_path, {}) == "shadow" and p["settings_sha256"] == s["sha256"]
    assert p["first_question"]["review_after"] == {"days": 28, "matches": 1000, "both": True}
    with pytest.raises(ValueError):
        W.start(tmp_path, ["Unibet"], C.utc(clock))
    assert C.settings(tmp_path) == s and W.check(tmp_path, C.utc(clock)) == []


def test_before_the_start_nothing_is_wrong(tmp_path):
    assert W.check(tmp_path, NIGHT) == [] and W.run(tmp_path, at(NIGHT), {}) == (None, None)


def test_the_check_finds_a_day_that_was_forgotten(tmp_path):
    world(tmp_path)
    assert W.check(tmp_path, C.ends(DAY) + 7*HOUR) == [] and W.check(tmp_path, C.ends(DAY) + 9*HOUR) == [f'{DAY} has neither a card nor a "no card"']


# ------------------------------------------------------------------ a fault in the counting, and the loop

def test_a_fault_in_the_grading_does_not_cost_the_card(tmp_path, monkeypatch):
    world(tmp_path)
    monkeypatch.setattr(R, "update", lambda *a: 1/0)
    did, _ = go(tmp_path, NIGHT + S20)
    assert "card sealed" in did["look"] and "ZeroDivisionError" in did["grading_stopped"]


def test_a_run_does_not_hand_over_just_before_a_look():
    assert W.may_stop(None, 0) and W.may_stop(3600, 0) and not W.may_stop(600, 0) and not W.may_stop(600, 1400) and W.may_stop(600, 1600)
    assert W.pause(None) == W.PAUSE == W.pause(7200) and W.pause(100) == 102 and W.pause(-5) == 15


def loop(monkeypatch, refresh=lambda: None, run=lambda: ({}, None)):
    """The workflow's loop without a repository. Returns what was published."""
    sent = []
    monkeypatch.setattr(W, "refresh", refresh)
    monkeypatch.setattr(W, "run", run)
    monkeypatch.setattr(W, "publish", lambda: sent.append(1) or True)
    monkeypatch.setattr(W.time, "sleep", lambda s: None)
    return sent


def fail(*a, **k):
    raise RuntimeError("no connection")


def test_the_loop_goes_on_with_old_data_but_not_for_ever(monkeypatch):
    done = []
    sent = loop(monkeypatch, fail, lambda: (done.append(1) or {}, None))
    with pytest.raises(RuntimeError):
        W.watch(60)
    assert len(done) == W.TRIES and len(sent) == W.TRIES + 1                # the last one right before the job ends


def test_one_bad_pass_does_not_end_the_night(monkeypatch):
    passes = []

    def run():
        passes.append(1)
        return 1/0 if len(passes) in (1, 2, 4) else (None, None) if len(passes) == 6 else ({}, None)
    loop(monkeypatch, run=run)
    assert W.watch(60) is False and len(passes) == 6
    sent = loop(monkeypatch, run=lambda: 1/0)
    with pytest.raises(ZeroDivisionError):
        W.watch(60)
    assert len(sent) == W.TRIES + 1


@pytest.mark.parametrize("end", ["newer code", "switched off"])
def test_what_could_not_be_sent_is_sent_before_the_job_leaves(monkeypatch, end):
    passes = []

    def run():
        passes.append(1)
        if end == "newer code":
            monkeypatch.setattr(C, "code_mark", lambda: "another")
        return ({}, None) if len(passes) == 1 or end == "newer code" else (None, None)
    sent = loop(monkeypatch, run=run)
    assert W.watch(60) is (end == "newer code") and len(passes) == (1 if end == "newer code" else 2) and len(sent) == 2


def test_after_a_bad_pass_the_next_look_is_still_known(monkeypatch):
    """Right before midnight a run does not hand over, also when its last pass failed."""
    waits, passes, soon = [], [], W._now() + 4*MINUTE

    def run():
        passes.append(1)
        return 1/0 if len(passes) == 2 else (None, None) if len(passes) == 3 else ({}, soon)
    loop(monkeypatch, run=run)
    monkeypatch.setattr(W.time, "sleep", waits.append)
    assert W.watch(0) is False and len(passes) == 3 and 120 <= waits[1] <= 300


def test_a_git_command_that_hangs_is_one_that_failed(tmp_path, monkeypatch):
    def hang(*a, **k):
        raise subprocess.TimeoutExpired(a[0], k["timeout"])
    monkeypatch.setattr(W.subprocess, "run", hang)
    monkeypatch.setattr(W.time, "sleep", lambda s: None)
    (tmp_path/"data/v70").mkdir(parents=True)
    (tmp_path/".git").mkdir()
    (tmp_path/".git/index.lock").touch()
    monkeypatch.chdir(tmp_path)
    assert W.git("fetch").returncode and W.publish(tries=1) is False and W.ahead() is None
    with pytest.raises(RuntimeError):
        W.refresh(tries=1)
    assert not (tmp_path/".git/index.lock").exists()


# ------------------------------------------------------------------ two overlapping runs and one repository

def git(where, *args):
    return subprocess.run(("git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args), cwd=where, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def clones(tmp_path):
    main, seed = tmp_path/"main.git", tmp_path/"seed"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(main))
    git(tmp_path, "clone", "-q", str(main), str(seed))
    (seed/"data/v70").mkdir(parents=True)
    (seed/"data/v70/switch.json").write_text('{"mode": "shadow"}')
    (seed/"official.json").write_text("1")
    git(seed, "checkout", "-q", "-B", "main")
    git(seed, "add", ".")
    git(seed, "commit", "-q", "-m", "start")
    git(seed, "push", "-q", "origin", "main")
    out = []
    for name in ("one", "two"):
        git(tmp_path, "clone", "-q", "--depth", "1", "file://" + str(main), str(tmp_path/name))
        for k, v in (("user.name", "t"), ("user.email", "t@example.com")):
            git(tmp_path/name, "config", k, v)
        out.append(tmp_path/name)
    return main, out


def put(where, name, value):
    path = where/"data/v70"/name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


def show(main, name):
    return json.loads(git(main, "show", f"main:{name}"))


def test_the_first_sealed_day_on_main_stays(clones, monkeypatch):
    main, (one, two) = clones
    monkeypatch.setattr(W.time, "sleep", lambda s: None)
    for where, who in ((one, "first"), (two, "second")):
        put(where, f"decisions/{DAY}.json", {"by": who})
        put(where, f"{'decisions' if who == 'first' else 'skips'}/2027-01-10.json", {"by": who})         # a card on main, "no card" in the other run
        put(where, f"previews/{DAY}.json", {"by": who})
        put(where, "previews/2027-01-11.json", {"by": who})
        (where/"official.json").write_text(who)
        monkeypatch.chdir(where)
        assert W.publish()
    assert show(main, f"data/v70/decisions/{DAY}.json") == {"by": "first"} and show(main, f"data/v70/previews/{DAY}.json") == {"by": "first"} and show(main, "data/v70/previews/2027-01-11.json") == {"by": "second"}
    assert git(main, "ls-tree", "-r", "--name-only", "main").splitlines() == ["data/v70/decisions/2027-01-09.json", "data/v70/decisions/2027-01-10.json", "data/v70/previews/2027-01-09.json", "data/v70/previews/2027-01-11.json", "data/v70/switch.json", "official.json"]
    assert git(main, "show", "main:official.json") == "1"                       # nothing outside its folder was sent


def test_what_belongs_to_a_dropped_card_is_dropped_with_it(clones, monkeypatch):
    """Two whole runs that sealed the same day in two clones. Main keeps the first card, and its grade follows from that card."""
    main, (one, two) = clones
    monkeypatch.setattr(W.time, "sleep", lambda s: None)
    for where, late in ((one, 5), (two, 25)):
        rows = world(where/"data")
        W.run(where/"data", at(NIGHT + timedelta(seconds=late)), {})
        monkeypatch.chdir(where)
        assert W.publish()
    card, grade = show(main, f"data/v70/decisions/{DAY}.json"), show(main, f"data/v70/results/{DAY}.json")
    assert card["issued"] == (NIGHT + timedelta(seconds=5)).isoformat() and grade["record"] == card["sha256"]
    finish(two/"data", DAY, rows, scores_of(card, card["lines"][0]), NIGHT + 12*HOUR)
    W.run(two/"data", at(NIGHT + 13*HOUR), {})
    b = json.loads((two/"data/v70/scoreboard.json").read_text())
    assert b["won"] == b["settled"] == 1 and b["damaged"] == [] and W.check(two/"data", NIGHT + 13*HOUR) == []


@pytest.mark.parametrize("word", ["checkout", "commit", "rev-parse", "diff", "reset"])
def test_a_fault_while_the_records_are_moved_loses_nothing(clones, monkeypatch, word):
    main, (one, two) = clones
    monkeypatch.setattr(W.time, "sleep", lambda s: None)
    put(two, "previews/2027-01-11.json", {"by": "second"})
    monkeypatch.chdir(two)
    assert W.publish()                                                            # main has moved on
    put(one, f"decisions/{DAY}.json", {"by": "first"})
    monkeypatch.chdir(one)
    real, calls = W.git, []

    def broken(*args):
        """Every such command after the first commit of this pass fails."""
        calls.append(args[0])
        bad = args[0] == word and "fetch" in calls and (word != "reset" or args[-1] == "origin/main")
        if bad and word == "reset":
            real(*args)                                                           # done, and reported as failed
        return subprocess.CompletedProcess(args, 124, "", "timeout") if bad else real(*args)
    monkeypatch.setattr(W, "git", broken)
    assert W.publish(tries=2) is False
    assert json.loads((one/"data/v70/decisions"/f"{DAY}.json").read_text()) == {"by": "first"}
    monkeypatch.setattr(W, "git", real)
    assert W.publish() and show(main, f"data/v70/decisions/{DAY}.json") == {"by": "first"} and show(main, "data/v70/previews/2027-01-11.json") == {"by": "second"}


def test_nothing_new_is_no_commit_and_a_dead_connection_loses_nothing(clones, monkeypatch):
    main, (one, two) = clones
    monkeypatch.setattr(W.time, "sleep", lambda s: None)
    monkeypatch.chdir(one)
    before = git(main, "rev-parse", "main")
    assert W.publish() and git(main, "rev-parse", "main") == before
    git(one, "remote", "set-url", "origin", "file:///nowhere")
    put(one, f"decisions/{DAY}.json", {"by": "first"})
    assert not W.publish(tries=2) and (one/"data/v70/decisions"/f"{DAY}.json").exists()
    git(one, "remote", "set-url", "origin", "file://" + str(main))
    put(two, "settings.json", {"by": "the owner"})
    monkeypatch.chdir(two)
    assert W.publish()
    monkeypatch.chdir(one)
    W.refresh()
    assert W.publish() and show(main, f"data/v70/decisions/{DAY}.json") == {"by": "first"} and show(main, "data/v70/settings.json") == {"by": "the owner"}


def test_the_first_list_of_a_night_stays_and_scores_of_another_one_are_dropped(clones, monkeypatch):
    main, (one, two) = clones
    monkeypatch.setattr(W.time, "sleep", lambda s: None)
    for where, who in ((one, "first"), (two, "second")):
        put(where, f"forecasts/{DAY}.json", {"by": who})
        put(where, f"scores/{DAY}.json", {"by": who})
        put(where, f"previews/{DAY}.json", {"by": who})
        monkeypatch.chdir(where)
        assert W.publish()
    assert [show(main, f"data/v70/{kind}/{DAY}.json")["by"] for kind in ("forecasts", "scores", "previews")] == ["first", "first", "second"]


def test_the_settings_of_the_first_pass_reach_main(clones, monkeypatch):
    main, (one, _) = clones
    monkeypatch.setattr(W.time, "sleep", lambda s: None)
    monkeypatch.chdir(one)
    did, _ = W.run(one/"data", at(C.opens(DAY) - 12*HOUR), {})
    assert "started" in did and W.publish() and show(main, "data/v70/settings.json")["first_day"] == DAY and show(main, "data/v70/protocol.json")["starts_with_day"] == DAY


# ------------------------------------------------------------------ the permanent archive

def test_the_archive_knows_the_records():
    from archive_tools.history import Collector
    from archive_tools.integrity import LOCKED
    words = (REPO/"archive_tools/history.py").read_text(encoding="utf-8")
    assert r"data/v70/(?:decisions|skips|results|forecasts|comparisons|scores)/.+\.json$" in words and hasattr(Collector, "v70")
    assert LOCKED.match(f"data/v70/decisions/{DAY}.json") and LOCKED.match(f"data/v70/skips/{DAY}.json") and LOCKED.match(f"data/v70/forecasts/{DAY}.json") and LOCKED.match(f"data/v70/comparisons/{DAY}.json") and not LOCKED.match(f"data/v70/previews/{DAY}.json") and not LOCKED.match("data/v70/scoreboard.json")
