"""V67's mathematics: the owner's formula, complete grids, five lines, every pair."""
from itertools import combinations, product
import math

import numpy as np
import pytest

import v64_model as M
import v65_1_choices as earlier
import v67_math as X


def grid(lh, la, rho=-.03):
    return X.grid(M.goal_grid(lh, la, {"size": 40., "rho": rho}))


def test_the_owners_example_is_reproduced():
    """Match A 1-2: 14% and 10% give 12%. Match B 2-1: 16% and 14% give 15%. Together 1.80%."""
    every = X.EXACT.copy()

    def made(cell, p):
        q = np.where(X.EXACT, (1 - p)/99, 0.)
        q[cell] = p
        return q
    a, how = X.combine(made((1, 2), .14), made((1, 2), .10), every, .5)
    b, _ = X.combine(made((2, 1), .16), made((2, 1), .14), every, .5)
    assert how == "complete" and a[1, 2] == pytest.approx(.12) and b[2, 1] == pytest.approx(.15)
    assert a[1, 2]*b[2, 1] == pytest.approx(.018)
    assert X.ranked(a, b, 1)[0][1:] == ((1, 2), (2, 1))


@pytest.mark.parametrize("w", [.1, .5, .9])
def test_unquoted_scores_keep_their_football_chance(w):
    f, m, quoted = grid(1.7, .9), grid(1.2, 1.4), np.zeros((11, 11), dtype=bool)
    quoted[:4, :4] = True
    p, how = X.combine(f, m, quoted, w)
    assert how == "quoted scores" and p.sum() == pytest.approx(1) and np.isfinite(p).all() and (p >= 0).all()
    assert np.allclose(p[~quoted], f[~quoted])                      # nothing is erased or handed on
    inside = f[quoted].sum()
    assert np.allclose(p[quoted], (1 - w)*f[quoted] + w*inside*m[quoted]/m[quoted].sum())
    assert p[5, 0] > 0 and p[10, 10] >= 0


@pytest.mark.parametrize("w", [0, 1, -1, 2])
def test_one_engine_alone_is_never_a_combination(w):
    with pytest.raises(ValueError):
        X.combine(grid(1, 1), grid(1, 1), X.EXACT, w)


def test_a_grouped_score_is_no_exact_score():
    bad = X.EXACT.copy()
    bad[10, 0] = True
    with pytest.raises(ValueError):
        X.combine(grid(1, 1), grid(1, 1), bad, .5)
    wild = np.zeros((11, 11))
    wild[10, 0], wild[1, 0] = .6, .4
    assert X.five(wild, wild, "A") is None                          # "10 or more" would outrank a line


def test_ten_or_more_goals_are_summed_not_cut():
    q = grid(6.5, 1.)
    exact = math.fsum(M.negative_binomial(6.5, 40.)[:10])
    assert q[10].sum() == pytest.approx(1 - exact, abs=2e-3) and X.view(q)["ten_or_more"] > .05


def test_every_line_choice_agrees_with_all_ten_thousand_pairs():
    rng = np.random.default_rng(3)
    for _ in range(25):
        a, b = (grid(*np.exp(rng.normal(.2, .4, 2))) for _ in (0, 1))
        every = sorted(((-a[s]*b[t], s, t) for s, t in product(X.CELLS, X.CELLS)))[:5]
        lines = X.five(a, b, "A")
        assert [r[1:] for r in lines] == [r[1:] for r in every] and len({r[1:] for r in lines}) == 5
        assert sum(r[0] for r in lines) == pytest.approx(X.coverage_table([a, b])[0, 1])


def test_ties_are_broken_the_same_way_every_time():
    flat = np.full((11, 11), 1/121)
    lines = X.five(flat, flat, "A")
    assert lines is None or [r[1:] for r in lines] == sorted(r[1:] for r in lines)
    even = grid(1.3, 1.3, rho=0)
    assert X.five(even, even, "A") == X.five(even.copy(), even.copy(), "A")


def test_the_fifth_line_moves_only_inside_its_limits():
    rng, moved = np.random.default_rng(8), 0
    for _ in range(300):
        a, b = (grid(*np.exp(rng.normal(.1, .55, 2))) for _ in (0, 1))
        base, now = X.five(a, b, "A"), X.five(a, b, "B", floor=.05)
        if base is None:
            continue
        old = earlier.compare({"control": a}, {"control": b}, .05)["variants"]["fifth"]
        assert X.D.text(now) == old["lines"]                        # the same rule as the project's published one, coded again
        assert now[:4] == base[:4] and len({r[1:] for r in now}) == 5
        if now != base:
            moved += 1
            needs = X.dependency(base)
            assert now[4][0] >= .95*base[4][0] and now[4][0] > X.tail(a, b) and sum(r[0] for r in now) >= .05
            assert any(n and X.result(s) != n for n, s in zip(needs, now[4][1:]))
    assert moved > 5


def test_other_rules_give_five_different_lines_and_say_what_they_cost():
    a, b = grid(2.4, .5), grid(1.9, .7)
    got = X.strategies(a, b, football=(grid(2.0, .9), grid(1.5, 1.1)), scenarios=[(a, b, 1.), (grid(2.0, .8), grid(1.6, 1.), 1.)])
    assert set(got) == set("ABCDEF")
    for x in got.values():
        assert len({tuple(r) for r in x["lines"]}) == 5 and x["given_up"] >= 0 and x["coverage"] <= got["A"]["coverage"] + 1e-12
    assert got["C"]["most_repeated"] <= 3


def test_every_pair_is_compared_not_a_shortlist():
    """A match outside the 24 most concentrated ones makes the best double, because the others share teams."""
    rng = np.random.default_rng(1)
    grids = [grid(.35 + .01*i, .3) for i in range(30)] + [grid(1.0, .8), grid(1.05, .8)]
    teams = [(1, 1000 + i) for i in range(30)] + [(2, 3), (4, 5)]    # thirty concentrated matches of one team, and two others
    own = [np.sort(q[:10, :10].ravel())[-5:].sum() for q in grids]
    order = sorted(range(32), key=lambda i: -own[i])
    assert not {30, 31} & set(order[:24])
    pairs, compared = X.best_pairs(grids, teams)
    assert compared == 32*31//2
    brute = max(((sum(r[0] for r in X.five(grids[i], grids[j], "A") or []), -i, -j) for i, j in combinations(range(32), 2) if len({*teams[i], *teams[j]}) == 4))
    assert (pairs[0][2], pairs[0][3]) == (-brute[1], -brute[2]) and pairs[0][1] == pytest.approx(brute[0])
    assert {pairs[0][2], pairs[0][3]} & {30, 31}
    assert rng is not None


def test_a_hundred_matches_give_4950_pairs():
    grids = [grid(1 + i/100, 1) for i in range(100)]
    assert X.best_pairs(grids, [(2*i, 2*i + 1) for i in range(100)])[1] == 4950


def test_the_view_covers_both_teams():
    q = grid(.8, 2.1)
    v = X.view(q)
    assert v["favourite"] == "away" and v["result"]["away"] > v["result"]["home"] and v["likeliest"]["away"]["score"] in ("0-2", "0-1", "1-2")
    for side in ("home_goals", "away_goals"):
        assert len(v[side]) == 6 and sum(v[side]) == pytest.approx(1, abs=1e-4)
    assert sum(v["result"].values()) == pytest.approx(1, abs=1e-5) and v["over"]["2.5"] + v["under"]["2.5"] == pytest.approx(1, abs=1e-5)
    assert v["home_clean_sheet"] == pytest.approx(q[:, 0].sum(), abs=1e-5) and v["underdog_win"] == v["result"]["home"]


def test_swapping_the_teams_turns_the_whole_grid():
    assert np.allclose(grid(1.7, .8), grid(.8, 1.7).T)
