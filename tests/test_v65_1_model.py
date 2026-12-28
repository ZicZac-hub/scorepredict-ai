"""V65.1's mathematics: proper grids with their tails, exactly five lines, an exact cap, fits that find what is there."""
from itertools import combinations

import numpy as np
import pytest

import v64_model as M
import v65_1_model as D
import v65_model as X

SHAPE = {"size": 43.7, "rho": -.035}
A, B = M.goal_grid(1.5, 1.1, SHAPE), M.goal_grid(1.2, .9, SHAPE)


def test_every_arm_is_a_distribution_with_its_tail():
    for arm, q in D.arms(A, B, (.1, -.2)).items():
        assert q.shape == (11, 11) and abs(q.sum() - 1) < 1e-12 and (q >= 0).all() and np.isfinite(q).all(), arm
        assert q[10].sum() + q[:10, 10].sum() > 0, arm                                           # "10 or more" stays in the grid
    assert np.allclose(D.arms(A, B)["control"], .65*A + .35*B) and np.allclose(D.arms(A, B)["blend_40_60"], .4*A + .6*B)
    assert set(D.arms(A, None)) == {"control", "cap3", "blend_40_60", "v63"} and np.allclose(D.arms(A, None)["control"], A)      # V63 alone, like V65


@pytest.mark.parametrize("bad", [np.full((11, 11), np.nan), -A, A[:10], A*2])
def test_a_broken_grid_is_refused(bad):
    with pytest.raises(ValueError):
        D.arms(bad, B)
    with pytest.raises(ValueError):
        D.table([A, bad])
    with pytest.raises(ValueError):
        D.tilt(A, float("nan"), 0)


def test_the_order_is_the_whole_ten_thousand_and_never_changes():
    every = sorted(((float(A[x]*B[y]), x, y) for x in np.ndindex(10, 10) for y in np.ndindex(10, 10)), key=lambda r: (-r[0], r[1], r[2]))
    assert len(every) == 10000
    got = D.ranked(A, B, 60)
    assert [r[1:] for r in got] == [r[1:] for r in every[:60]] and got == D.ranked(A, B, 60)
    lines = D.five(A, B)
    assert [r[1:] for r in lines] == [r[1:] for r in every[:5]] == [r[1:] for r in X.lines(A, B)]
    about = D.describe(A, B, lines)
    assert about["sixth"] == pytest.approx(every[5][0]) and about["ranks_6_to_10"] == pytest.approx(sum(r[0] for r in every[5:10])) and about["given_up_for_variety"] == 0


def test_equal_chances_are_ordered_by_score():
    flat = np.full((11, 11), 1/121)
    assert [r[1:] for r in D.ranked(flat, flat, 5)] == [((0, 0), (0, n)) for n in range(5)]


def test_the_cap_takes_the_best_set_that_obeys_it():
    one = np.zeros((11, 11))                                                                      # one score towers over the rest
    one[1, 0], one[0, 0], one[1, 1], one[2, 0], one[0, 1] = .6, .12, .11, .09, .08
    free, capped = D.five(one, B), D.five(one, B, 3)
    assert sum(r[1] == (1, 0) for r in free) == 5 and max(sum(r[i] == s for r in capped) for i in (1, 2) for s in {r[i] for r in capped}) == 3
    pool = D.ranked(one, B, 40)
    ok = lambda s: all(sum(r[i] == x for r in s) <= 3 for i in (1, 2) for x in {r[i] for r in s})   # noqa: E731
    best = max(sum(r[0] for r in s) for s in combinations(pool[:22], 5) if ok(s))
    assert sum(r[0] for r in capped) == pytest.approx(best) and D.describe(one, B, capped)["given_up_for_variety"] > 0


def test_a_line_never_ranks_below_ten_or_more_goals():
    tail = np.zeros((11, 11))
    tail[10, 0], tail[0, 0] = .9, .1
    assert D.five(tail, B) is None and D.pair({"control": tail}, {"control": B})["control"]["lines"] is None


def test_all_pairs_at_once_equal_one_pair_at_a_time():
    grids = [M.goal_grid(h, a, SHAPE) for h, a in ((1.5, 1.1), (.8, .7), (2.4, .5), (1.1, 1.9))]
    mass = D.table(grids)
    for i, j in combinations(range(4), 2):
        assert mass[i, j] == pytest.approx(sum(r[0] for r in D.five(grids[i], grids[j]))) == pytest.approx(mass[j, i])


def test_sensitivity_counts_the_lines_that_stay():
    same = D.sensitivity([A, A], [B, B])
    assert same["lines_kept_at_least"] == 5 and same["variants"] == 1
    assert D.sensitivity([A, M.goal_grid(.5, 2.8, SHAPE)], [B, B])["lines_kept_at_least"] < 5


def _drawn(rng, grids):
    return np.array([divmod(int(rng.choice(121, p=q.ravel())), 11) for q in grids])


def test_the_fits_find_what_is_there_and_nothing_else():
    rng = np.random.default_rng(4)
    base = np.array([M.goal_grid(h, a, SHAPE) for h, a in rng.uniform(.7, 2.2, (4000, 2))])
    logs, x = np.log(np.maximum(base, 1e-15)), rng.normal(0, .4, (4000, 2))
    true = D.tilted(logs, .5*x[:, 0], .5*x[:, 1])
    w = D.slope(logs, x[:, :1], x[:, 1:], _drawn(rng, true), 5.)
    assert abs(w[0] - .5) < .1
    assert abs(D.slope(logs, x[:, :1], x[:, 1:], _drawn(rng, base), 5.)[0]) < .1                   # no effect, no weight
    sharp = D._mixed(logs[:, None], np.array([1.3]))
    assert abs(D.pool(logs[:, None], _drawn(rng, sharp), [1.], 5.)[0] - 1.3) < .1


def test_without_matches_a_fit_is_its_prior():
    none = np.zeros((0, 2, 11, 11)), np.zeros((0, 2), dtype=int)
    assert D.pool(*none, [1., 0.], 5.).tolist() == [1., 0.]
    assert D.slope(none[0][:, 0], np.zeros((0, 3)), np.zeros((0, 3)), none[1], 5.).tolist() == [0., 0., 0.]
