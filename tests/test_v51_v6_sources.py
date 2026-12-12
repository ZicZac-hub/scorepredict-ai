"""V51 v6 (owner's upgrade brief, 12 Dec 2026): common-opponent and similar-strength sources.

Both are new evidence sources that start at weight 0 and only reach the live pick
through the usual validation; these tests pin their maths, their cut-off at kickoff
and that a weights file without them leaves the live grid unchanged.
"""
from datetime import datetime, timedelta, timezone
import math

import numpy as np

import v51_model as M


KICK = datetime(2026, 12, 13, 14, 0, tzinfo=timezone.utc)


def _g(i, home, away, hg, ag, days_before):
    t = KICK - timedelta(days=days_before)
    return {"fixture_id": f"f{i}", "kickoff_utc": t.isoformat(), "home_id": home, "away_id": away,
            "hg": hg, "ag": ag}


def _league(strong_home=True):
    """H beats the shared opponents comfortably; A only draws with them."""
    games, i = [], 0
    opponents = ["C1", "C2", "C3", "C4", "C5"]
    for rnd in range(3):
        for c in opponents:
            i += 1
            games.append(_g(i, "H", c, 3, 0, 10 + rnd * 30 + i % 5))
            i += 1
            games.append(_g(i, c, "H", 0, 2, 12 + rnd * 30 + i % 5))
            i += 1
            games.append(_g(i, "A", c, 1, 1, 11 + rnd * 30 + i % 5))
            i += 1
            games.append(_g(i, c, "A", 1, 1, 13 + rnd * 30 + i % 5))
    for a, b in (("C1", "C2"), ("C3", "C4"), ("C5", "C1"), ("C2", "C3"), ("C4", "C5")):
        i += 1
        games.append(_g(i, a, b, 1, 1, 20 + i % 7))
    return games


def test_common_opponents_favour_the_side_that_did_better_against_them():
    games = _league()
    strength = M.fit_strength(games, KICK, half_life=180)
    out = M.common_rates(games, strength, "H", "A", KICK, 2.6)
    assert out["rates"] is not None and out["opponents"] == 5
    lh, la = out["rates"]
    assert lh > la
    assert math.isclose(lh + la, 2.6, rel_tol=1e-9)       # spread over the market's total
    assert out["ratio_common"] > out["ratio_history"]      # direct comparison is sharper than the shrunk model


def test_common_opponents_ignore_meetings_and_games_after_kickoff():
    games = _league()
    strength = M.fit_strength(games, KICK, half_life=180)
    before = M.common_rates(games, strength, "H", "A", KICK, 2.6)
    extra = games + [_g(900, "A", "H", 5, 0, 40),                     # a meeting: head-to-head's job
                     {"fixture_id": "late", "kickoff_utc": (KICK + timedelta(hours=2)).isoformat(),
                      "home_id": "A", "away_id": "C1", "hg": 9, "ag": 0}]   # after kickoff: never seen
    after = M.common_rates(extra, strength, "H", "A", KICK, 2.6)
    assert before["ratio_common"] == after["ratio_common"]
    assert before["rates"] == after["rates"]


def test_common_opponents_need_three_shared_opponents():
    games = [g for g in _league() if not ({g["home_id"], g["away_id"]} & {"C3", "C4", "C5"})]
    strength = M.fit_strength(games, KICK, half_life=180)
    out = M.common_rates(games, strength, "H", "A", KICK, 2.6)
    assert out["rates"] is None and out["opponents"] == 2


def test_elo_history_matches_elo_ratings_and_records_pre_game_ratings():
    games = _league()
    rating, played = M.elo_ratings(games, KICK)
    rating2, played2, rows = M.elo_history(games, KICK)
    assert rating == rating2 and played == played2
    assert rows[0][5] == 1500.0 and rows[0][6] == 1500.0       # first game: both sides unrated


def test_similar_strength_opponents_shrink_towards_history_and_cut_at_kickoff():
    games = _league()
    strength = M.fit_strength(games, KICK, half_life=180)
    out = M.similar_rates(games, strength, "H", "A", KICK, band=1000.0)   # every opponent counts as similar
    assert out["rates"] is not None
    lh, la = out["rates"]
    base = M.match_rates(strength, "H", "A")
    assert lh > la and base[0] > base[1]
    late = games + [{"fixture_id": "late", "kickoff_utc": (KICK + timedelta(hours=3)).isoformat(),
                     "home_id": "H", "away_id": "C1", "hg": 0, "ag": 9}]
    assert M.similar_rates(late, strength, "H", "A", KICK, band=1000.0)["rates"] == out["rates"]


def test_similar_strength_needs_enough_games():
    games = _league()
    strength = M.fit_strength(games, KICK, half_life=180)
    out = M.similar_rates(games, strength, "H", "A", KICK, band=0.001)
    assert out["rates"] is None


def test_new_sources_have_no_weight_until_validated():
    assert "common" in M.COMPONENTS and "similar" in M.COMPONENTS
    assert "w_common" in M.PARAMS and "w_similar" in M.PARAMS
    market = M.dc_matrix(1.4, 1.1)
    comps = {c: None for c in M.COMPONENTS}
    comps["common"] = M.dc_matrix(2.5, 0.4)
    comps["similar"] = M.dc_matrix(0.4, 2.5)
    old_weights = {"w_venue": 0.13, "c_rest": 0.09}                      # a v5 weights file: no new keys
    with_new = M.combine(market, comps, old_weights, None, old_weights)
    without = M.combine(market, {**comps, "common": None, "similar": None}, old_weights, None, old_weights)
    assert np.allclose(with_new, without)


def test_new_sources_are_fitted_only_with_enough_games():
    rows = []
    for i in range(40):
        rows.append({"market": M.dc_matrix(1.3, 1.1), "comps": {**{c: None for c in M.COMPONENTS},
                                                                 "common": M.dc_matrix(1.5, 1.0)},
                     "feats": {}, "actual": (1, 0), "day": "2026-12-01"})
    assert "w_common" not in M.active_params(rows)
