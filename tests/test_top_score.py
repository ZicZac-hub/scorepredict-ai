"""Top Score page: one most likely score for every upcoming priced game."""
from datetime import timedelta

import pytest

import v49_dc_challenger as v49
import v50_big_games as v50
import top_score_ui
from test_v47_pro_five import NOW
from test_v50 import slate


@pytest.fixture(autouse=True)
def _fresh():
    v50._SMOOTH.clear()


def test_one_row_per_priced_game_with_its_most_likely_score(tmp_path):
    ko1, ko2 = NOW + timedelta(hours=1), NOW + timedelta(hours=3)
    slate(tmp_path, {701: (1.6, 0.6, ko1, "PL"), 702: (0.7, 1.4, ko2, "PPL")})
    rows = top_score_ui.top_scores(tmp_path, NOW)
    assert [r["fixture_id"] for r in rows] == ["701", "702"]          # by kickoff, one row each
    for row in rows:
        assert row["score"].count("-") == 1 and 0 < row["chance"] < 1
        assert row["home_win"] + row["draw"] + row["away_win"] == pytest.approx(1.0)
    assert rows[0]["big_game"] is True and rows[0]["competition"] == "Premier League"
    assert rows[1]["big_game"] is False


def test_score_is_the_maximum_of_v49_probabilities(tmp_path):
    import v47_pro_five as v
    ko = NOW + timedelta(hours=2)
    slate(tmp_path, {711: (1.3, 1.1, ko, "CL")})
    row = top_scores = top_score_ui.top_scores(tmp_path, NOW)[0]
    cand = [r for r in v.candidate_rows(tmp_path, NOW) if str(r["forecast"]["fixture_id"]) == "711"][0]
    probs = v49.smooth(cand["probs"])
    best = max(probs.values())
    h, a = map(int, row["score"].split("-"))
    assert probs[(h, a)] == pytest.approx(best) and row["chance"] == pytest.approx(best)


def test_games_that_have_kicked_off_are_not_listed(tmp_path):
    ko = NOW + timedelta(minutes=30)
    slate(tmp_path, {721: (1.3, 1.1, ko, "CL")})
    assert top_score_ui.top_scores(tmp_path, ko + timedelta(minutes=1)) == []
