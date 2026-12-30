"""V68's grades, reviews and running record, from verified 90-minute scores alone."""
import copy
from datetime import timedelta

import numpy as np
import pytest

import v68_config as C
import v68_results as R
import v68_select as S
from v67_world import put
from v68_world import DAY, LOCK, MIDNIGHT, decided, finish, reseal, ticking

LATER = MIDNIGHT + timedelta(hours=14)


def play(root, rows, rec, scores, at=LATER, **change):
    """Give both matches their score and grade. ``scores``: two texts."""
    got = {f["fixture_id"]: tuple(map(int, s.split("-"))) for f, s in zip(rec["fixtures"], scores)}
    finish(root, [{**r, **change} if r["fixture_id"] == rec["fixtures"][0]["fixture_id"] else r for r in rows], got, at)
    return R.settle(root, at + timedelta(minutes=1), R.Scores(root, at + timedelta(minutes=1)))


def grade(root):
    return C.read(R.result_path(root, DAY, C.MAIN))


def test_a_win_needs_both_scores_on_the_same_line(tmp_path):
    rows, rec = decided(tmp_path)
    assert R.settle(tmp_path, LOCK + timedelta(minutes=5), R.Scores(tmp_path, LOCK + timedelta(minutes=5))) == [[DAY, "midnight", "pending"]]
    assert play(tmp_path, rows, rec, rec["lines"][2]) == [[DAY, "midnight", "won"]]
    g = grade(tmp_path)
    assert g["state"] == "won" and g["line"] == 3 and g["forecast"] == rec["sha256"]


def test_both_scores_on_different_lines_are_a_miss(tmp_path):
    rows, rec = decided(tmp_path)
    lines = [tuple(x) for x in rec["lines"]]
    cross = next(((a, b) for a, _ in lines for _, b in lines if (a, b) not in lines), None)
    if cross is None:
        pytest.skip("these five lines are a complete table")
    play(tmp_path, rows, rec, cross)
    assert grade(tmp_path)["state"] == "lost"
    assert R.reviews(tmp_path, LATER, R.Scores(tmp_path, LATER + timedelta(minutes=2))) == [DAY]
    x = C.read(C.path_of(tmp_path, "reviews", DAY))
    assert x["both_on_different_lines"] and x["kind"] == "both scores were right on different lines" and x["covered"] == {"A": True, "B": True} and x["rank"] > 5
    assert any("lose" in w for w in x["explanation"]) and set(x["each_model_would_have_won"]) == set(C.ENGINES)


@pytest.mark.parametrize("status, state", [("PST", "postponed"), ("CANC", "cancelled"), ("ABD", "abandoned"), ("AWD", "void")])
def test_a_match_that_was_not_played_is_no_loss(tmp_path, status, state):
    rows, rec = decided(tmp_path)
    play(tmp_path, [{**r, "status": status} if r["fixture_id"] == rec["fixtures"][0]["fixture_id"] else r for r in rows], {**rec, "fixtures": rec["fixtures"][1:]}, ["0-0"])
    assert grade(tmp_path)["state"] == state
    b = R.board(tmp_path, LATER, C.settings(tmp_path), R.Scores(tmp_path, LATER + timedelta(minutes=2)))
    assert b["main"]["settled"] == 0 and b["main"]["states"] == {state: 1} and R.reviews(tmp_path, LATER, R.Scores(tmp_path, LATER)) == []


def test_a_corrected_score_changes_the_grade_and_keeps_the_old_one(tmp_path):
    rows, rec = decided(tmp_path)
    before = (tmp_path/"v68/decisions"/f"{DAY}.json").read_bytes()
    play(tmp_path, rows, rec, ["9-9", "9-9"])
    assert grade(tmp_path)["state"] == "lost"
    play(tmp_path, rows, rec, rec["lines"][0], LATER + timedelta(hours=3))
    g = grade(tmp_path)
    assert g["state"] == "won" and [c["state"] for c in g["corrections"]] == ["lost"] and g["corrections"][0]["scores"] == ["9-9", "9-9"]
    assert (tmp_path/"v68/decisions"/f"{DAY}.json").read_bytes() == before


@pytest.mark.parametrize("other, state", [((7, 7), "disputed"), ((1, 0), "graded")])
def test_two_sources_that_disagree_are_a_dispute(tmp_path, other, state):
    rows, rec = decided(tmp_path)
    f = rec["fixtures"][0]
    put(tmp_path/"v47_pro_five/results"/f"{f['fixture_id']}.json", {**f, "provider": "API-Football", "score_basis": "regulation", "status": "FT", "verified_at_utc": LATER.isoformat(), "home_goals": other[0], "away_goals": other[1]})
    play(tmp_path, rows, rec, ["1-0", "1-0"])
    want = "won" if ["1-0", "1-0"] in rec["lines"] else "lost"
    assert grade(tmp_path)["state"] == ("disputed" if state == "disputed" else want)


def test_a_forecast_without_a_seal_is_invalid_and_not_a_loss(tmp_path):
    rows, rec = decided(tmp_path)
    broken = copy.deepcopy(rec)
    broken["lines"][0] = ["7-7", "7-7"]
    g = R.grade(broken, R.Scores(tmp_path, LATER))
    assert g["state"] == "invalid"
    assert R.grade(reseal(broken), R.Scores(tmp_path, LATER))["state"] == "invalid" and rows


def test_the_register_counts_every_common_match_once_with_every_engine(tmp_path):
    rows, rec = decided(tmp_path)
    scores = {r["fixture_id"]: (1, i % 3) for i, r in enumerate(rows)}
    finish(tmp_path, rows, scores, LATER)
    found = R.Scores(tmp_path, LATER + timedelta(minutes=1))
    got, waiting = R.register(tmp_path, found, C.settings(tmp_path))
    assert len(got) == len(rows) == len({x["fixture_id"] for x in got}) and waiting == 0
    for x in got:
        assert all(x["arms"][k] for k in ("V65", "V66", "V67", "V68", "Bookmakers alone", "Football alone", "equal weights"))
    one = got[0]
    i, answers = one["fixture_id"], {k: C.read(tmp_path/"v68/engines"/DAY/f"midnight-{k}.json")["answers"] for k in C.ENGINES}
    h, a = map(int, one["score"].split("-"))
    w = C.settings(tmp_path)["weights"]
    by_hand = sum(w[k]*np.array(answers[k][i]["grid"])[h, a]/np.sum(answers[k][i]["grid"]) for k in C.ENGINES)
    assert one["arms"]["V68"]["loss"] == pytest.approx(-np.log(by_hand), abs=1e-5)


def test_the_board_counts_later_moments_and_replays_apart(tmp_path):
    rows, rec = decided(tmp_path)
    S.missed(tmp_path, DAY, "T-90", LATER, None, C.settings(tmp_path))
    play(tmp_path, rows, rec, rec["lines"][1])
    b = R.board(tmp_path, LATER, C.settings(tmp_path), R.Scores(tmp_path, LATER + timedelta(minutes=2)))
    assert b["main"]["settled"] == 1 and b["main"]["won"] == 1 and b["tracks"]["T-90"]["states"] == {"missed": 1} and b["tracks"]["T-90"]["settled"] == 0
    assert b["days"] == {"decided": 1, "no_qualified_pick": 0, "finished": 1} and b["kind"].startswith("prospective")
    assert b["promotion"]["recommendation"] == "keep V65 official" and all(not x["met"] for x in b["promotion"]["checks"].values())
    assert b["promotion"]["checks"]["verified matches"]["needed"] == 1000


def test_reaching_the_numbers_is_still_only_a_case_for_the_owner():
    need = {"needed": {"first_review": {"days": 28, "matches": 400}, "promotion": {"days": 60, "doubles": 60, "matches": 1000, "p": .05}}}
    table = {"matches": 1200, "arms": {"V65": {"gain_of_V68": {"mean": .01}}}}
    good = {"daily_double": {"days": 80, "V68": 20, "V65": 6, "p": .01}}
    assert R.promotion(need, 80, table, good, LATER)["recommendation"] == "ready for the owner's review"
    for change in ({"days": 59}, {"p": .2}, {"V68": 6}, {"p": None}):
        assert R.promotion(need, 80, table, {"daily_double": {**good["daily_double"], **change}}, LATER)["recommendation"] == "keep V65 official", change
    assert R.promotion(need, 80, {**table, "matches": 999}, good, LATER)["recommendation"] == "keep V65 official"
    assert R.promotion({}, 80, table, good, LATER)["recommendation"] == "keep V65 official"


@pytest.mark.parametrize("gained, lost, p", [(0, 0, None), (5, 0, .0625), (6, 0, .03125), (3, 3, 1.), (8, 1, .03906)])
def test_the_exact_paired_test(gained, lost, p):
    assert R.exact_test(gained, lost) == (p if p is None else pytest.approx(p, abs=1e-4))


def test_new_shares_are_a_file_to_read_and_nothing_applies_it(tmp_path):
    rows, _ = decided(tmp_path)
    before = (tmp_path/"v68/weights.json").read_bytes()
    one = {"arms": {k: {"loss": 2.8 + .1*(k == "V66")} for k in C.ENGINES}, "day": DAY}
    assert R.candidate(tmp_path, [one]*10, C.settings(tmp_path), LATER) == {"state": "waiting", "matches": 10, "needed": 400} and rows
    got = R.candidate(tmp_path, [one]*400, C.settings(tmp_path), LATER)
    assert got["applied"] is False and sum(got["weights"].values()) == pytest.approx(1, abs=1e-4) and (tmp_path/"v68/weights.json").read_bytes() == before
    assert C.settings(tmp_path)["weights"] == C.checked_weights(C.settings(tmp_path)["weights"])


def test_the_official_double_is_only_read_for_the_comparison(tmp_path):
    rows, rec = decided(tmp_path)
    fixtures = [{**f} for f in rec["fixtures"]]
    put(tmp_path/"zz_agents/exact_five_big/decisions"/f"{DAY}.json", {"legs": [{"fixture": f} for f in fixtures], "lines": [["9-9", "9-9"]]*5, "coverage": .1, "cutoff": rec["cutoff"], "issued": rec["issued"], "prediction_engine": "V65"})
    path = tmp_path/"zz_agents/exact_five_big/decisions"/f"{DAY}.json"
    before = path.read_bytes()
    play(tmp_path, rows, rec, rec["lines"][0])
    found = R.Scores(tmp_path, LATER + timedelta(minutes=2))
    b = R.board(tmp_path, LATER, C.settings(tmp_path), found)["against_V65"]
    assert b["daily_double"] == {"days": 1, "V68": 1, "V65": 0, "gained": 1, "lost": 0, "same_pair": 1, "p": 1.} and path.read_bytes() == before
    assert b["same_pair_other_lines"]["pairs"] == 1
    assert ticking(LOCK)() == LOCK
