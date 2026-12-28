"""V65's study code: no look at later matches, small samples shrunk, missing inputs named, and tests that find what is there."""
from types import SimpleNamespace

import numpy as np
import pytest

pytest.importorskip("scipy")                     # the agents' own environment has no scipy and never runs a study

import v64_model as M                            # noqa: E402
import v65_model as X                            # noqa: E402
import v65_research as R                         # noqa: E402
import v65_train as T                            # noqa: E402

SETTINGS = {"strength": __import__("json").loads((T.HERE / "research/v64/results.json").read_text(encoding="utf-8"))["settings"]["strength"]}


def played(n=60, seed=1):
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        home, away = rng.choice(6, 2, replace=False)
        out.append((str(i), 100. + 3*i, f"t{home}", f"t{away}", int(rng.poisson(1.5)), int(rng.poisson(1.1)), "39", None))
    return out


def test_features_come_from_earlier_matches_only():
    games = played()
    halftime, corners = {str(i): (0, 0) for i in range(60)}, {str(i): (5, 4) for i in range(60)}
    x, full = R.features(games, SETTINGS, halftime, corners)
    changed = [g if i < 40 else (*g[:4], 9, 9, *g[6:]) for i, g in enumerate(games)]
    y, _ = R.features(changed, SETTINGS, {**halftime, "40": (4, 4)}, {**corners, "40": (30, 30)})
    assert (x[:41] == y[:41]).all() and (x[41:] != y[41:]).any()                     # match 40's own score is not in its own row
    assert np.isfinite(x).all() and x.shape == (60, R.WIDTH, 2) and max(max(c) for c in R.COLUMNS.values()) < R.WIDTH
    assert full[59, 1].all() and not full[:, 0].any()                                # corners are there, measured xG is not: flagged, never filled in


def test_a_small_sample_is_shrunk():
    row = lambda goals: (0, 0, goals, 1.)                                            # noqa: E731
    one, ten = R.ratio([row(4)], 2, 3), R.ratio([row(4)]*10, 2, 3)
    assert 0 < one < ten < np.log(4) and R.ratio([], 2, 3) == 0


def test_what_nobody_delivers_is_listed_with_its_reason():
    assert {"counterattacks", "big chances", "replacement quality"} <= set(R.NOT_AVAILABLE) and all(len(v) > 10 for v in R.NOT_AVAILABLE.values())


def _pairs(tie, n=900, seed=5):
    """Pairs of matches of one kickoff whose total goals are linked with the given strength."""
    rng, q = np.random.default_rng(seed), X.grid(M.goal_grid(1.5, 1.2, {"size": 43.7, "rho": -.035}))
    p, total = q.ravel(), (X.H + X.A).ravel().astype(float)
    z = (total - p@total)/np.sqrt(p@total**2 - (p@total)**2)
    joint = np.outer(p, p)*np.exp(tie*np.outer(z, z))
    cells = rng.choice(121*121, n, p=(joint/joint.sum()).ravel())
    score = np.array([divmod(int(c), 11) for pair in cells for c in divmod(int(pair), 121)])
    rows = [{"id": str(i), "day": f"2026-12-{10 + i//2*9//n:02d}", "kickoff": i//2, "teams": (f"a{i}", f"b{i}")} for i in range(2*n)]
    m = SimpleNamespace(rows=rows, score=score, day=np.array([r["day"] for r in rows]))
    return m, np.repeat(q[None], 2*n, 0)


@pytest.mark.parametrize("tie", [0., .15])
def test_dependence_is_found_where_it_exists_and_only_there(tie, monkeypatch):
    m, grids = _pairs(tie)
    monkeypatch.setattr(T.T, "doubles", lambda rows, _: [(i, i + 1) for i in range(0, len(rows), 2)])
    got = T.dependence(m, np.ones(len(m.rows), dtype=bool), grids)
    assert got["pairs"] == 900 and got["judged_pairs"] == 800 and got["live_weight"] == 0
    assert abs(got["tie_on_all_days"] - tie) <= .06 and (got["gain"] > .004 and got["low"] > 0 if tie else got["low"] <= 0)


def test_the_forms_are_tried_in_the_written_order():
    good, bad = {"gain": .001, "low": -.001, "high": .002}, {"gain": -.002, "low": -.004, "high": .001}
    assert T.decide({"log_linear": {"v63": good}, "linear": {"v63": good}})["form"] == "log_linear"
    got = T.decide({"log_linear": {"v63": bad}, "linear": {"v63": good}})
    assert got["form"] == "linear" and [t["passes"] for t in got["tried"]] == [False, True] and got["superiority_proven"] is False
    assert T.decide({"log_linear": {"v63": bad}, "linear": {"v63": bad}})["mode"] == "baseline"
