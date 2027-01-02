"""Other ways to choose are logged beside V70's card: same inputs, written once before the kickoffs, graded alone, and without any effect on the card."""
from datetime import timedelta
import json

import numpy as np
import pytest

import v70_compare as Q
import v70_config as C
import v70_model as M
import v70_validation as V
import v70_worker as W
from test_v70_risk import BISKRA, ROUISSET
from test_v70_site import page, text
from v70_world import DAY, finish, go, locked, low_limit, scores_of, world  # noqa: F401  low_limit works by being here

NIGHT = C.midnight(DAY)
HOUR, S20 = timedelta(hours=1), timedelta(seconds=20)


def read(root, name):
    return json.loads((root/"v70"/name).read_text())


def test_every_method_is_written_once_with_the_card(tmp_path):
    _, card = locked(tmp_path)
    rec = read(tmp_path, f"comparisons/{DAY}.json")
    assert Q.faults(rec, DAY) == [] and set(rec["cards"]) == set(Q.METHODS) and rec["cutoff"] == card["cutoff"] and rec["V70"] == {"fixtures": [f["fixture_id"] for f in card["fixtures"]], "lines": card["lines"], "coverage": card["coverage"]}
    assert len(rec["pool"]) == card["counts"]["usable_in_my_leagues"] and "never a pick" in rec["kind"] and W.check(tmp_path, NIGHT + HOUR) == []
    path = tmp_path/"v70/comparisons"/f"{DAY}.json"
    before = path.read_bytes()
    for h in (1, 2, 5):
        go(tmp_path, NIGHT + h*HOUR)
    assert path.read_bytes() == before


def test_a_fault_in_a_comparison_never_costs_or_changes_the_card(tmp_path, monkeypatch):
    _, with_them = locked(tmp_path/"a")
    monkeypatch.setattr(Q, "cards", lambda *a: 1/0)
    _, without = locked(tmp_path/"b")
    assert {k: v for k, v in with_them.items()} == {k: v for k, v in without.items()} and not (tmp_path/"b/v70/comparisons").exists() and "ZeroDivisionError" in read(tmp_path/"b", f"previews/{DAY}.json")["compare_stopped"]


def test_a_preview_writes_none_and_shows_none(tmp_path):
    world(tmp_path)
    go(tmp_path, C.opens(DAY) + S20)
    assert not (tmp_path/"v70/comparisons").exists() and not {"compare", "compare_pool"} & set(read(tmp_path, f"previews/{DAY}.json"))


def test_what_each_method_does_to_the_scores():
    shape = M.shape()
    q, rates = M.tables([BISKRA, ROUISSET], shape)
    use = [{"rates": r, "f": {"l": n}} for r, n in zip(rates, (186, 88))]
    got = Q.grids(use, q)
    assert all(np.isfinite(g).all() and (g >= 0).all() and np.allclose(g.sum((1, 2)), 1) for g in got.values())
    assert np.allclose(got["prices alone"], M.plain_tables(np.log(rates))) and got["no draw-only match"] is not None and np.array_equal(got["no draw-only match"], q)
    draws = {k: np.trace(g, axis1=1, axis2=2) for k, g in got.items()}
    assert draws["prices alone"][0] < draws["smaller correction"][0] < np.trace(q[0]) and np.allclose(got["smaller correction"][1], q[1])        # 24 similar matches, and 106
    assert draws["league draws"][0] == pytest.approx(np.trace(q[0])) and draws["league draws"][1] > np.trace(q[1])                                   # Algeria has no factor, the Eredivisie drew more
    football = Q.grids([{"rates": None, "f": {"l": 186}}]*2, q)
    assert all(np.allclose(g, q) for g in football.values())


def test_no_method_may_choose_a_draw_only_match_where_that_is_its_rule():
    assert Q.draw_only([[(0, 0), (1, 0)], [(1, 1), (0, 0)]]) and not Q.draw_only([[(0, 0), (1, 0)], [(1, 0), (0, 0)]])


def test_it_is_graded_alone_and_beside_v70(tmp_path):
    rows, card = locked(tmp_path)
    finish(tmp_path, DAY, rows, {**{r["fixture_id"]: (4, 4) for r in rows}, **scores_of(card, card["lines"][1])}, NIGHT + 12*HOUR)
    go(tmp_path, NIGHT + 13*HOUR)
    board = read(tmp_path, "scoreboard.json")
    assert board["won"] == 1 and set(board["comparisons"]) == set(Q.METHODS)
    for name, t in board["comparisons"].items():
        mine = read(tmp_path, f"comparisons/{DAY}.json")["cards"][name]
        assert t["days"] == 1 and t["cards"] == mine["card"] and t["won"] + t["only_V70_won"] == t["settled"] == t["both_settled"] and t["only_it_won"] == 0
    words = text(page(tmp_path, NIGHT + 13*HOUR))
    assert "Other ways to choose, logged only" in words and "They are experiments, not picks" in words and "<td>Smaller correction</td>" in words


def test_a_day_without_a_card_of_v70_still_counts_for_the_others(tmp_path, monkeypatch):
    world(tmp_path)
    chance = W.look(tmp_path, DAY, NIGHT, C.settings(tmp_path))["card"]["coverage"]
    monkeypatch.setattr(C, "LEAST_CHANCE", float(np.nextafter(chance, 1)))
    for moment in (NIGHT + S20, C.ends(DAY) + S20):
        go(tmp_path, moment)
    rec, board = read(tmp_path, f"comparisons/{DAY}.json"), read(tmp_path, "scoreboard.json")
    assert rec["V70"] is None and [x["days"] for x in board["comparisons"].values()] == [1]*4 and not rec["cards"]["no draw-only match"]["card"]
    assert all(board["comparisons"][n]["only_it_chose"] == c["card"] for n, c in rec["cards"].items())


def test_one_that_was_changed_or_made_at_another_moment_is_not_counted(tmp_path):
    _, card = locked(tmp_path)
    path = tmp_path/"v70/comparisons"/f"{DAY}.json"
    rec = json.loads(path.read_text())
    row = {"day": DAY, "state": "won", "cutoff": card["cutoff"]}
    won = lambda *a: "won"                                                  # noqa: E731
    assert Q.tally(tmp_path, [row], won)["prices alone"]["days"] == 1 and Q.tally(tmp_path, [{**row, "cutoff": (NIGHT + HOUR).isoformat()}], won)["prices alone"]["days"] == 0
    path.write_text(json.dumps({**rec, "cutoff": (NIGHT + S20).isoformat()}))
    assert Q.tally(tmp_path, [row], won)["prices alone"]["days"] == 0 and any("comparisons/" in x for x in W.check(tmp_path, NIGHT + HOUR))


def test_the_manifest_of_a_card_does_not_depend_on_the_experiments():
    assert not {"v70_compare.py", "v70_leagues.json"} & set(V.FILES) and set(Q.factors()) >= {39, 88, 135} and not {186, 200, 202, 233, 288} & set(Q.factors())
