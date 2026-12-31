"""Each midnight: V65's best pair of all matches beside the pair V65 had named. And the pairs ranked 6 to 10 as a five of their own."""
from datetime import timedelta
import json

import pytest

import v68_agents as A
import v68_config as C
import v68_engines as E
import v68_math as M
import v68_named as P
import v68_results as R
import v68_select as S
import v68_worker as W
from test_v68_results import LATER, grade, play
from v68_world import DAY, LOCK, decided, finish, first_day, ticking, world68            # noqa: F401


def official(root, ids, lines, coverage=.07, issued=LOCK):
    """V65's own saved official record in the parts that are read from it."""
    path = root/"zz_agents/exact_five_big/decisions"/f"{DAY}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = {str(f["id"]): S.fixture(f) for f in S.S67.open_matches(root, LOCK, DAY)}
    path.write_text(json.dumps({"legs": [{"fixture": rows[i]} for i in ids], "lines": lines, "coverage": coverage, "cutoff": LOCK.isoformat(), "issued": issued.isoformat(), "prediction_engine": "V65"}))


def passed(root, at=LOCK + timedelta(minutes=3)):
    return A.run_agent(A.Work(root, ticking(at, .01), {}), "pair-selection")[0]


# ------------------------------------------------------------------ the pair of all matches

def test_the_pair_is_v65s_own_ranking_over_every_match_it_answered(tmp_path):
    _, rec = decided(tmp_path)
    assert passed(tmp_path)["status"] == "successful"
    x = C.read(P.path(tmp_path, DAY))
    answers = C.read(tmp_path/"v68/engines"/DAY/"midnight-V65.json")
    own = E.own_choice("V65", answers, S.S67.open_matches(tmp_path, LOCK, DAY))
    assert C.intact(x) and sorted(f["fixture_id"] for f in x["fixtures"]) == sorted(own["pair"]) and x["matches_compared"] == len(answers["answers"]) and x["source"] == answers["sha256"]
    grids = [answers["answers"][f["fixture_id"]]["grid"] for f in x["fixtures"]]
    assert x["lines"] == M.D.text(M.write(*grids, "B", keep=.95, floor=C.LEAST)) and x["coverage"] == pytest.approx(M.coverage(*grids, x["lines"]), abs=1e-8)
    assert x["official"] is False and C.utc(x["cutoff"]) <= C.utc(x["made"]) < min(C.utc(f["kickoff_utc"]) for f in x["fixtures"])


def test_it_is_written_once_and_never_after_its_first_kickoff(tmp_path):
    decided(tmp_path)
    passed(tmp_path)
    data = P.path(tmp_path, DAY).read_bytes()
    passed(tmp_path, LOCK + timedelta(minutes=40))
    assert P.path(tmp_path, DAY).read_bytes() == data
    P.path(tmp_path, DAY).unlink()
    passed(tmp_path, LOCK + timedelta(hours=20))
    assert not P.path(tmp_path, DAY).exists()


def test_a_day_without_a_v68_pick_has_the_record_too(tmp_path, monkeypatch):
    world68(tmp_path)
    monkeypatch.setattr(S, "pairs_of", lambda rows: ([], 0))
    assert S.decide(tmp_path, DAY, "midnight", ticking(LOCK), C.settings(tmp_path))[0] == "not yet"
    P.record(tmp_path, DAY, ticking(LOCK + timedelta(minutes=2)))
    assert C.intact(C.read(P.path(tmp_path, DAY)))


def test_both_pairs_are_counted_on_the_same_finished_days(tmp_path):
    rows, _ = decided(tmp_path)
    passed(tmp_path)
    x = C.read(P.path(tmp_path, DAY))
    ids = [f["fixture_id"] for f in x["fixtures"]]
    others = [r["fixture_id"] for r in rows if r["fixture_id"] not in ids][:2]
    official(tmp_path, others, [["9-9", "9-9"]]*5)
    scores = {**dict.fromkeys((r["fixture_id"] for r in rows), (0, 0)), **{i: tuple(map(int, s.split("-"))) for i, s in zip(ids, x["lines"][1])}}
    found = R.Scores(tmp_path, LATER)
    assert P.table(tmp_path, found) == {"days": 0, "waiting": 1, "same_pair": 0, "named": {"hits": 0, "expected": 0.}, "all_matches": {"hits": 0, "expected": 0., "gained": 0, "lost": 0}}
    finish(tmp_path, rows, scores, LATER)
    t = P.table(tmp_path, R.Scores(tmp_path, LATER + timedelta(minutes=1)))
    assert t["days"] == 1 and t["all_matches"] == {"hits": 1, "expected": pytest.approx(x["coverage"]), "gained": 1, "lost": 0} and t["named"] == {"hits": 0, "expected": .07} and t["same_pair"] == 0


def test_a_day_on_which_v65_had_no_pick_or_a_changed_record_is_not_counted(tmp_path):
    rows, _ = decided(tmp_path)
    passed(tmp_path)
    finish(tmp_path, rows, dict.fromkeys((r["fixture_id"] for r in rows), (1, 0)), LATER)
    found = R.Scores(tmp_path, LATER + timedelta(minutes=1))
    assert P.table(tmp_path, found)["days"] == 0
    x = C.read(P.path(tmp_path, DAY))
    P.path(tmp_path, DAY).write_text(json.dumps({**x, "lines": x["lines"][::-1]}))
    assert P.table(tmp_path, found)["days"] == 0 and any("named" in f for f in W.check(tmp_path))


# ------------------------------------------------------------------ the second five

def test_the_pairs_ranked_six_to_ten_are_a_five_of_their_own(tmp_path):
    rows, rec = decided(tmp_path)
    grids = [m["grid"] for m in rec["matches"]]
    second = rec["beside"]["6 to 10"]
    assert second["lines"] == M.D.text(M.ranked(*grids, 10)[5:]) and second["is_the_pick"] is False
    play(tmp_path, rows, rec, second["lines"][4])
    assert grade(tmp_path)["beside_won"]["6 to 10"] is True
    b = R.board(tmp_path, LATER, C.settings(tmp_path), R.Scores(tmp_path, LATER))["beside"]["6 to 10"]
    assert b["pairs"] == 1 and b["hits"] == 1 and b["expected"] == pytest.approx(second["coverage"], abs=1e-6)
