"""V65's mathematics: complete grids in, a proper grid out, five different likeliest lines, no engine silently ignored."""
from itertools import product

import numpy as np
import pytest

import v64_model as M
import v65_model as X

SHAPE = {"size": 43.7, "rho": -.035}
A, B = (M.goal_grid(*r, SHAPE) for r in ((1.4, 1.1), (1.9, .7)))
LINEAR = {"v63": .65, "v64": .35}
GOLDEN = ["1-0 1-0", "1-1 1-0", "1-0 2-0", "1-1 2-0", "1-0 1-1"]
GOLDEN_MASS = 0.07122994718989473


@pytest.mark.parametrize("form,w", [("linear", LINEAR), ("log_linear", {"v63": .77, "v64": .22}), ("linear", {"v63": 1., "v64": 0.})])
def test_the_combined_grid_is_a_distribution_with_its_tails(form, w):
    q = X.combine(A, B, form, w)
    assert q.shape == (11, 11) and q.sum() == pytest.approx(1, abs=1e-12) and (q >= 0).all()
    assert q[10].sum() > 0 and q[:, 10].sum() > 0                       # "10 or more" is kept, not cut off
    low, high = np.minimum(A, B), np.maximum(A, B)
    if form == "linear":
        assert (q >= low - 1e-12).all() and (q <= high + 1e-12).all()


def test_removing_either_engine_changes_the_combination():
    both = X.combine(A, B, "linear", LINEAR)
    assert X.moved(both, A) > .01 and X.moved(both, B) > .01
    assert X.moved(X.combine(A, B, "linear", {"v63": 1, "v64": 0}), A) < 1e-12
    pool = X.combine(A, B, "log_linear", {"v63": .77, "v64": .22})
    assert X.moved(pool, X.combine(A, A, "log_linear", {"v63": .77, "v64": .22})) > .01
    assert X.shares("linear", LINEAR) == {"v63": pytest.approx(.65), "v64": pytest.approx(.35)}


def test_home_and_away_are_never_swapped():
    q = X.combine(A, B, "linear", LINEAR)
    assert np.allclose(X.combine(A.T, B.T, "linear", LINEAR), q.T)
    assert q[X.H > X.A].sum() > q[X.H < X.A].sum()                      # both engines favour the home side
    assert q[2, 0] == pytest.approx(.65*A[2, 0] + .35*B[2, 0])


@pytest.mark.parametrize("bad", [np.full((11, 11), -1/121), np.full((11, 11), np.nan), np.ones((11, 11)), np.full((10, 10), .01), np.zeros((11, 11))])
def test_a_broken_grid_is_refused_and_never_repaired(bad):
    with pytest.raises(ValueError):
        X.combine(A, bad, "linear", LINEAR)


@pytest.mark.parametrize("form,w", [("linear", {"v63": .6, "v64": .6}), ("linear", {"v63": 1.2, "v64": -.2}), ("log_linear", {"v63": 0, "v64": 0}), ("mean", LINEAR),
                                    ("log_linear", {"v63": float("nan"), "v64": .2})])
def test_unusable_weights_are_refused(form, w):
    with pytest.raises(ValueError):
        X.combine(A, B, form, w)


def test_the_five_lines_are_the_likeliest_of_all_ten_thousand():
    a, b = X.combine(A, B, "linear", LINEAR), M.goal_grid(.8, .6, SHAPE)
    every = sorted(((float(a[h, i]*b[j, k]), (h, i), (j, k)) for h, i, j, k in product(range(10), repeat=4)), key=lambda x: (-x[0], x[1], x[2]))
    got = X.lines(a, b)
    assert [(x, y) for _, x, y in got] == [(x, y) for _, x, y in every[:5]] and len({(x, y) for _, x, y in got}) == 5
    assert X.joint_rank(a, b, *got[2][1:])[0] == 3


def test_a_folded_cell_that_could_outrank_a_line_gives_no_lines():
    q = np.full((11, 11), .4/120)
    q[10, 0] = .6
    assert X.lines(X.grid(q), A) is None


def test_low_and_high_scores_are_both_possible_lines():
    low, high = M.goal_grid(.4, .3, SHAPE), M.goal_grid(4.5, .3, SHAPE)
    got = X.lines(low, high)
    assert got[0][1] == (0, 0) and got[0][2][0] >= 4                     # nothing forces a high score in or out


def test_the_forecast_is_fixed_for_fixed_inputs():
    got = X.lines(X.combine(A, B, "linear", LINEAR), X.combine(B, A, "linear", LINEAR))
    assert [f"{X.text(x)} {X.text(y)}" for _, x, y in got] == GOLDEN and sum(p for p, _, _ in got) == pytest.approx(GOLDEN_MASS, abs=1e-12)
    again = X.lines(X.combine(A, B, "linear", LINEAR), X.combine(B, A, "linear", LINEAR))
    assert got == again


def _drawn(n, share, seed=5):
    rng, logs, scores = np.random.default_rng(seed), [], []
    for _ in range(n):
        a, b = (M.goal_grid(*rng.uniform(.6, 2.4, 2), SHAPE) for _ in range(2))
        z = share*np.log(a) + (1 - share)*np.log(b)
        q = np.exp(z)/np.exp(z).sum()
        at = divmod(int(rng.choice(121, p=q.ravel())), 11)
        logs.append([np.log(a), np.log(b)])
        scores.append(at)
    return np.array(logs), np.array(scores)


def test_the_fit_finds_the_weights_the_data_were_made_with():
    logs, scores = _drawn(1500, .7)
    got = X.fit(logs, scores)
    assert abs(got["v63"] - .7) < .12 and abs(got["v64"] - .3) < .12


def test_a_useless_second_engine_gets_no_forced_weight():
    logs, scores = _drawn(1500, 1.)
    assert X.fit(logs, scores)["v64"] < .1


def test_the_weights_in_the_repository_are_the_studied_ones():
    import json
    from pathlib import Path
    import v65_double as v65
    root = Path(__file__).resolve().parents[1]
    w = v65.weights(root / "data")
    study = json.loads((root / "research/v65/results.json").read_text())["combination"]
    assert w["weights"] == study["final_fit"]["weights"] and w["form"] == study["final_fit"]["form"] and w["mode"] == study["decision"]["mode"]
    assert w["training"]["sha256"] == json.loads((root / "research/v65/manifest.json").read_text())["about"]["sha256"]
    assert w["superiority_proven"] is False and v65.switch(root / "data") == "official"
    assert w["never_used"] == ["1557530", "1557531"]
