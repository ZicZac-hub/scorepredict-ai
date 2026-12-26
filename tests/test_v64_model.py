"""V64's own mathematics (27 Dec 2026)."""
import math

import numpy as np
import pytest

import v64_model as M

SHAPE = {"size": 43.7, "rho": -.035}
SETTINGS = {"team_var": .05, "league_var": .1, "fade": 8e-5, "link": .85, "xg_share": .85, "shot_share": .7, "goals_per_shot": .31}


def games(rows, start=0.):
    return [(str(i), start + 7.*i, h, a, hg, ag, 39, None) for i, (h, a, hg, ag) in enumerate(rows)]


def test_every_goal_model_is_a_probability_grid_with_the_right_means():
    for q in (M.goal_grid(1.4, 1.1, SHAPE), M.goal_grid(3.2, .3, {}), M.bivariate_poisson(1.4, 1.1, .1)[0],
              np.outer(M.uncertain_poisson(math.log(1.4), .1), M.uncertain_poisson(math.log(1.1), .1))):
        assert q.shape == (11, 11) and abs(q.sum() - 1) < 1e-9 and (q >= 0).all()
    assert abs((M.goal_grid(1.4, 1.1, {})*M.H).sum() - 1.4) < .01
    assert abs(M.uncertain_poisson(math.log(1.4), .1)@M.K - 1.4) < 1e-3


def test_the_shapes_do_what_they_are_for():
    plain, shaped = M.goal_grid(1.4, 1.1, {}), M.goal_grid(1.4, 1.1, {"rho": -.05})
    assert shaped[0, 0] > plain[0, 0] and shaped[1, 1] > plain[1, 1] and shaped[1, 0] < plain[1, 0]
    assert M.negative_binomial(1.7, 10)[4:].sum() > M.poisson(1.7)[4:].sum()          # more matches with many goals
    assert M.negative_binomial(1.7, 1e7)[4:].sum() == pytest.approx(M.poisson(1.7)[4:].sum(), rel=1e-4)


@pytest.mark.parametrize("bad", [np.full((11, 11), np.nan), np.zeros((11, 11)), np.full((11, 11), 1.), np.full((10, 10), .01),
                                 np.where(M.H + M.A == 0, 1.1, np.where(M.H + M.A == 1, -.05, 0))])
def test_an_impossible_grid_is_refused_not_repaired(bad):
    with pytest.raises(ValueError):
        M.grid(bad)


def test_strengths_learn_from_results_and_from_the_opponent():
    s = M.Strength(SETTINGS)
    for m in games([("a", "b", 3, 0), ("b", "c", 2, 0), ("c", "a", 0, 3)]*6):
        s.learn(m)
    strong, weak = s.rates("a", "c", 39, 130.), s.rates("c", "a", 39, 130.)
    assert strong[0] > weak[0] and strong[2] < weak[2] and strong[4:] == (12, 12)
    assert s.teams["a"][1] > 0 > s.teams["c"][1]                                     # a good defence is a high number


def test_looking_changes_nothing_and_time_makes_strengths_less_certain():
    s = M.Strength(SETTINGS)
    for m in games([("a", "b", 2, 1)]*10):
        s.learn(m)
    before = {k: list(v) for k, v in s.teams.items()}
    near, far = s.rates("a", "b", 39, 70.), s.rates("a", "b", 39, 400.)
    s.rates("new", "newer", 1, 70.)
    assert far[1] > near[1] and near[0] == far[0] and s.teams == before and list(s.leagues) == [39]


def test_measured_expected_goals_count_more_than_a_lucky_score():
    lucky, real = M.Strength(SETTINGS), M.Strength(SETTINGS)
    lucky.learn(("1", 0., "a", "b", 5, 0, 39, (.4, 1.9, None, None)))
    real.learn(("1", 0., "a", "b", 5, 0, 39, None))
    assert lucky.rates("a", "b", 39, 1.)[0] < real.rates("a", "b", 39, 1.)[0]


def test_market_rates_find_the_rates_behind_the_prices():
    for lh, la in ((1.4, 1.1), (2.6, .6), (.8, 2.3)):
        q = M.goal_grid(lh, la, SHAPE)
        got = M.market_rates(M._marginals(q), SHAPE)
        assert got == pytest.approx((lh, la), rel=.01)
    assert M.market_rates({"home": .5, "draw": .3, "away": .2}, SHAPE) is None       # no goal line: no answer


def test_the_margin_is_removed_and_a_list_without_one_is_refused():
    prices = {"home": 1.9, "draw": 3.4, "away": 4.2}
    for method in ("shin", "power", "proportional"):
        assert sum(M.fair(prices, method).values()) == pytest.approx(1)
    assert M.fair({"home": 3., "draw": 4., "away": 5.}) is None and M.fair({"home": 1.9}) is None and M.fair({"home": 1., "away": 2.}) is None


def test_a_score_no_bookmaker_offers_is_unknown_not_impossible():
    q = M.goal_grid(1.5, 1.2, SHAPE)
    offered = {(h, a): 1/(1.2*q[h, a]) for h in range(4) for a in range(4)}
    got = M.score_grid([offered]*3, "proportional", SHAPE, (1.5, 1.2))
    assert got[5, 0] > 0 and got == pytest.approx(q, abs=2e-3)
    assert M.score_grid([], "shin", SHAPE) is None


def test_a_missing_source_leaves_its_weight_to_the_others():
    a, b = M.goal_grid(1.4, 1.1, SHAPE), M.goal_grid(1.8, .9, SHAPE)
    w = {"scores": .4, "market": .6, "strength": .1}
    assert M.combine({"scores": a, "market": a, "strength": None}, {**w, "scores": .5, "market": .5, "strength": 0.}) == pytest.approx(a)
    mixed = M.combine({"scores": a, "market": b, "strength": None}, w)
    assert min(a[1, 0], b[1, 0]) < mixed[1, 0] < max(a[1, 0], b[1, 0])*1.2
    with pytest.raises(ValueError):
        M.combine({"scores": None, "market": None, "strength": None}, w)


def test_the_five_lines_are_the_likeliest_of_all_ten_thousand():
    a, b = M.goal_grid(1.46, .92, SHAPE), M.goal_grid(1.05, 1.7, SHAPE)
    five = M.five_lines(a, b)
    every = sorted((a[h, i]*b[j, k] for h in range(10) for i in range(10) for j in range(10) for k in range(10)), reverse=True)
    assert [p for p, _, _ in five] == pytest.approx(every[:5]) and len({(x, y) for _, x, y in five}) == 5
    assert M.joint_rank(a, b, five[0][1], five[0][2])[0] == 1 and M.joint_rank(a, b, (0, 2), (0, 4))[0] > 100


def test_high_scores_and_away_wins_are_neither_barred_nor_forced():
    home, away = M.goal_grid(3.6, .5, SHAPE), M.goal_grid(.4, 2.8, SHAPE)
    lines = M.five_lines(home, away)
    assert any(x[0] >= 3 for _, x, _ in lines) and all(y[1] > y[0] for _, _, y in lines)


def test_ten_or_more_goals_can_never_hide_behind_a_line():
    q = np.zeros((11, 11))
    q[10, 0], q[1, 0] = .6, .4
    assert M.five_lines(q, M.goal_grid(1., 1., SHAPE)) is None


def test_the_27_december_dependence_is_named():
    lines = [tuple(tuple(map(int, s.split("-"))) for s in x) for x in (("1-0", "1-1"), ("1-1", "1-1"), ("1-0", "0-1"), ("1-1", "0-1"), ("1-0", "1-2"))]
    found = M.dependence(M.goal_grid(1.46, .92, SHAPE), M.goal_grid(1.05, 1.7, SHAPE), lines, (("Everton", "Sunderland"), ("Fulham", "Brighton")))
    text = " / ".join(w["text"] for w in found)
    assert "All five lines need Everton to score exactly 1" in text and "No line has Sunderland winning" in text
    assert "No line has 4 or more goals in Fulham v Brighton" in text
