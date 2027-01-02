"""What V70 reads: Bet365's newest stored match-result and over/under 2.5 prices, and V69's forecast where there are none."""
from datetime import timedelta
import json

import numpy as np
import pytest

import v69_model as N
import v70_data as D
import v70_model as M
from v67_world import answer, price_lists, put, true_rates
from v70_world import DAY, LEAGUE, MINE, lists, odds, world
import v70_config as C

NIGHT = C.midnight(DAY)
MINUTE, HOUR = timedelta(minutes=1), timedelta(hours=1)


def save(root, row, received, folder="v47_pro_five/odds", change=None, rates=(1.4, 1.1), **kw):
    got = price_lists(rates, books=(MINE, "Bravo"), spread=0)
    if change:
        change(got[MINE][1])
    rec = answer(row, got, received, **kw)
    put(root/folder/row["fixture_id"]/f"{received.strftime('%Y%m%dT%H%M%SZ')}.json", rec)
    return got[MINE][1]


ROW = {"fixture_id": "500", "kickoff_utc": (NIGHT + 6*HOUR).isoformat(), "home_team_id": "1", "away_team_id": "2"}
KO = NIGHT + 6*HOUR


def read(root, at=NIGHT):
    return D.main_prices(root, 500, KO, at)


def test_the_newest_prices_received_by_then(tmp_path):
    save(tmp_path, ROW, NIGHT - 5*HOUR)
    new = save(tmp_path, ROW, NIGHT - HOUR, rates=(1.9, .8))
    save(tmp_path, ROW, NIGHT + MINUTE, rates=(.4, 3.))
    got = read(tmp_path)
    assert got["prices"] == {"1x2": new["1x2"], "over_under": {k: new["over_under"][k] for k in M.GOALS}} and got["bookmaker"] == "Bet365" and got["received"] == (NIGHT - HOUR).isoformat() and got["updated"] == (NIGHT - HOUR - 30*MINUTE).isoformat()


@pytest.mark.parametrize("folder", ["v67/bookmakers/odds", "v68/bookmakers/odds"])
def test_the_other_collectors_answers_count_too(tmp_path, folder):
    save(tmp_path, ROW, NIGHT - 5*HOUR)
    save(tmp_path, ROW, NIGHT - HOUR, folder=folder)
    assert read(tmp_path)["received"] == (NIGHT - HOUR).isoformat()


def test_prices_older_than_12_hours_do_not_count(tmp_path):
    save(tmp_path, ROW, NIGHT - 12*HOUR)
    assert read(tmp_path) and read(tmp_path, NIGHT + MINUTE) is None


@pytest.mark.parametrize("change", [lambda m: m.pop("1x2"), lambda m: m.pop("over_under"), lambda m: m["over_under"].pop("Under 2.5"), lambda m: m["1x2"].update(Home=1.0), lambda m: m["1x2"].update(Home=99.0, Away=99.0)])
def test_a_newest_answer_that_is_not_complete_is_never_filled_from_an_older_one(tmp_path, change):
    save(tmp_path, ROW, NIGHT - 5*HOUR)
    save(tmp_path, ROW, NIGHT - HOUR, change=change)
    assert read(tmp_path) is None


def test_another_bookmaker_is_never_used(tmp_path):
    put(tmp_path/"v47_pro_five/odds/500/a.json", answer(ROW, price_lists((1.4, 1.1), books=("Bravo",)), NIGHT - HOUR))
    assert read(tmp_path) is None


def test_an_answer_without_bet365_does_not_hide_the_one_before(tmp_path):
    save(tmp_path, ROW, NIGHT - 2*HOUR)
    put(tmp_path/"v47_pro_five/odds/500/b.json", answer(ROW, price_lists((1.4, 1.1), books=("Bravo",)), NIGHT - HOUR))
    assert read(tmp_path)["received"] == (NIGHT - 2*HOUR).isoformat()


def test_suspended_changed_and_foreign_answers_are_refused(tmp_path):
    save(tmp_path, ROW, NIGHT - HOUR)
    path = next((tmp_path/"v47_pro_five/odds/500").glob("*.json"))
    good = json.loads(path.read_text())
    bad = json.loads(path.read_text())
    bad["other_markets"]["Bet365"]["1x2"]["prices"]["Home"] = 1.5                 # changed after it was saved
    path.write_text(json.dumps(bad))
    assert read(tmp_path) is None
    from v66_data import digest
    for change in (lambda r: r.update(fixture_id="501"), lambda r: r["other_markets"]["Bet365"]["1x2"].update(suspended=True), lambda r: r["other_markets"]["Bet365"]["1x2"].update(update_utc=(NIGHT).isoformat())):
        rec = json.loads(json.dumps(good))
        change(rec)
        rec["record_sha256"] = digest({k: v for k, v in rec.items() if k != "record_sha256"})
        path.write_text(json.dumps(rec))
        assert read(tmp_path) is None


def test_a_broken_file_is_no_crash(tmp_path):
    put(tmp_path/"v47_pro_five/odds/500/x.json", ["not", "an", "answer"])
    (tmp_path/"v47_pro_five/odds/500/y.json").write_text("{")
    assert read(tmp_path) is None


# ------------------------------------------------------------------ a day

def test_every_priced_match_is_forecast_from_its_prices_and_the_rest_by_v69(tmp_path):
    rows = world(tmp_path, main=lambda rows: rows[:5])
    got = D.day(tmp_path, DAY, NIGHT)
    source = {str(m["f"]["id"]): m["source"] for m in got["matches"]}
    assert source == {r["fixture_id"]: "prices" if n < 5 else "football" for n, r in enumerate(rows)}
    for m, q in zip(got["matches"], got["tables"]):
        again = M.tables([m["main"]["prices"]], M.shape())[0][0] if m["source"] == "prices" else N.score_tables([m["x"]], N.settings())[0][0]
        assert np.allclose(q, again, atol=1e-12)
    assert got["counts"]["from_prices"] == 5 and got["counts"]["from_football"] == 3


def test_a_priced_match_of_unknown_teams_is_still_forecast(tmp_path):
    """Prices need no history. Without prices and without history there is no forecast."""
    rows = world(tmp_path, count=2)
    new = [{**r, "fixture_id": str(700 + n), "home_team_id": str(900 + 2*n), "away_team_id": str(901 + 2*n)} for n, r in enumerate(rows)]
    lists(tmp_path, DAY, [*rows, *new], NIGHT - 2*HOUR)
    odds(tmp_path, {**new[0], "home_team_id": "3", "away_team_id": "4"}, NIGHT - 2*HOUR)
    got = D.day(tmp_path, DAY, NIGHT)
    assert {m["f"]["id"] for m in got["matches"]} == {100, 101, 700} and next(m for m in got["matches"] if m["f"]["id"] == 700)["x"] is None


def test_a_match_without_a_fixed_kickoff_is_gone_before_anything_is_chosen(tmp_path):
    rows = world(tmp_path)
    lists(tmp_path, DAY, [{**r, "status": "TBD"} if n < 2 else r for n, r in enumerate(rows)], NIGHT - HOUR)
    got = D.day(tmp_path, DAY, NIGHT)
    assert {m["f"]["id"] for m in got["matches"]} == set(range(102, 108)) and got["counts"]["without_a_fixed_kickoff"] == 2


def test_results_that_came_more_than_48_hours_late_count_as_known_after_the_match(tmp_path):
    """The repository's old results arrived in bulk. Without this rule there would be no history at all."""
    world(tmp_path)
    rows = D.history(tmp_path, NIGHT)
    assert len(rows) > 400 and all(r[0] - r[1] <= 48*3600 for r in rows)


def test_rates_of_the_made_up_world_are_found(tmp_path):
    rows = world(tmp_path, count=4)
    got = D.day(tmp_path, DAY, NIGHT)
    for m, r in zip(got["matches"], rows):
        assert M.rates(m["main"]["prices"]) == pytest.approx(true_rates(int(r["home_team_id"]), int(r["away_team_id"])), rel=.2)
    assert LEAGUE["id"] == 1
