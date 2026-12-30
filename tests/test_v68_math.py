"""V68's arithmetic: the pool of three engines, all 10,000 pairs, five lines, their weak points and the ways to write them."""
from itertools import product
import math

import numpy as np
import pytest

import v68_math as M
import v67_math as X
from v64_model import goal_grid


def grid(home, away, *, size=40.):
    """A proper goal grid from two rates."""
    import v64_model
    return X.grid(v64_model.goal_grid(home, away, {"size": size, "rho": -.03}))


A, B = grid(1.2, .8), grid(1.1, .9)


# ------------------------------------------------------------------ the pool

def test_the_pool_is_the_weighted_mean_and_stays_a_distribution():
    q = M.pool({"V65": A, "V66": B, "V67": grid(2., .5)}, {"V65": .3, "V66": .1, "V67": .6})
    assert np.allclose(q, .3*A + .1*B + .6*grid(2., .5)) and q.sum() == pytest.approx(1) and (q >= 0).all()


def test_an_engine_without_an_answer_has_no_share_and_no_vote():
    q = M.pool({"V65": None, "V66": B, "V67": A}, {"V65": .3, "V66": .1, "V67": .6})
    assert np.allclose(q, (.1*B + .6*A)/.7)
    with pytest.raises(ValueError):
        M.pool({"V65": None, "V66": None, "V67": None}, {"V65": .3, "V66": .1, "V67": .6})


@pytest.mark.parametrize("bad", [{"V65": -.1, "V66": .5, "V67": .6}, {"V65": .5, "V66": .5, "V67": .5}, {"V65": float("nan"), "V66": .5, "V67": .5}])
def test_faulty_weights_are_refused_and_never_repaired(bad):
    with pytest.raises(ValueError):
        M.pool({"V65": A, "V66": B, "V67": A}, bad)


@pytest.mark.parametrize("spoil", [lambda q: q.__setitem__((0, 0), -1e-3), lambda q: q.__setitem__((0, 0), np.nan), lambda q: q.__setitem__((0, 0), .9)])
def test_a_faulty_grid_is_refused(spoil):
    q = A.copy()
    spoil(q)
    with pytest.raises(ValueError):
        M.pool({"V65": q, "V66": B, "V67": A}, {"V65": .3, "V66": .1, "V67": .6})


# ------------------------------------------------------------------ all pairs of scores

def _slow(a, b):
    cells = list(product(range(10), range(10)))
    return sorted(((-a[x]*b[y], x, y) for x in cells for y in cells))


def test_all_ten_thousand_pairs_are_ranked_and_the_grouped_scores_kept_apart():
    got, slow = M.every(A, B), _slow(A, B)
    assert got["combinations"] == 10000 and [tuple(r[1:]) for r in M.ranked(A, B, 60)] == [r[1:] for r in slow[:60]]
    assert got["exact_mass"] + got["ten_or_more_mass"] == pytest.approx(1, abs=1e-9) and got["ten_or_more_mass"] > 0
    assert got["exact_mass"] == pytest.approx(float(A[:10, :10].sum()*B[:10, :10].sum()))


def test_the_five_likeliest_have_the_highest_chance_of_all_fives():
    five = M.write(A, B, "A")
    assert sum(r[0] for r in five) == pytest.approx(-sum(r[0] for r in _slow(A, B)[:5]))
    for name in M.STRATEGIES:
        other = M.write(A, B, name, views=[(A, B), (B, A)])
        assert len({r[1:] for r in other}) == 5 and sum(r[0] for r in other) <= sum(r[0] for r in five) + 1e-12


def test_a_grouped_score_that_could_outrank_a_line_gives_no_five():
    wild = np.full((11, 11), 1e-4)
    wild[10, 0] = 1 - wild.sum() + 1e-4
    assert M.write(X.grid(wild/wild.sum()), B, "A") is None


# ------------------------------------------------------------------ the ways to write five lines

HOME = grid(2.0, .35)                         # every likely line needs the home side to win


@pytest.mark.parametrize("keep", M.RETENTION)
def test_the_protected_line_keeps_what_it_promises(keep):
    base, new = M.write(HOME, B, "A"), M.write(HOME, B, "B", keep=keep)
    assert new[:4] == base[:4] and new[4][0] >= keep*base[4][0] - 1e-15
    if new != base:
        assert len({X.result(r[1]) for r in new}) > 1 or len({X.result(r[2]) for r in new}) > 1


def test_a_lower_threshold_can_only_find_more():
    moved = [M.write(HOME, B, "B", keep=k) != M.write(HOME, B, "A") for k in M.RETENTION]
    assert moved == sorted(moved)                                               # 99% first, 90% last


def test_the_support_of_the_prices_decides_strategy_c():
    base = M.write(HOME, B, "A")
    against = M.write(HOME, B, "C", keep=.5, prices=(HOME, B))
    draws = HOME.copy()
    draws[1, 1] = draws[1, 0]*1.5
    for_it = M.write(HOME, B, "C", keep=.5, prices=(X.grid(draws/draws.sum()), B))
    assert against == base and for_it[:4] == base[:4]


def test_no_protection_moves_the_weakness_into_the_other_match():
    base = M.write(HOME, B, "A")
    before = set(M.requirements((HOME, B), base))
    for name in ("B", "C", "D", "G", "I"):
        after = set(M.requirements((HOME, B), M.write(HOME, B, name, keep=.5, prices=(HOME, B), views=[(HOME, B), (A, B)])))
        assert after <= before, name


def test_the_dynamic_threshold_follows_the_disagreement():
    assert M.dynamic_keep([(A, B), (A, B)]) == max(M.RETENTION) and M.dynamic_keep([(A, B), (grid(3., .3), grid(.3, 3.))]) == min(M.RETENTION)


# ------------------------------------------------------------------ weak points

def test_every_shared_weakness_of_both_matches_is_named_with_its_chance():
    lines = [["1-0", "1-0"], ["2-0", "1-0"], ["1-0", "2-0"], ["2-0", "2-0"], ["1-0", "3-0"]]
    found = M.weaknesses((HOME, B), lines, ("Home v Away", "East v West"))
    for i, q in enumerate((HOME, B)):
        mine = {w["kind"]: w for w in found if w["match"] == "AB"[i]}
        assert {"needs home win", "needs clean sheet", "away must stay at zero", "home must score"} <= mine.keys()
        assert mine["needs home win"]["ends_all"] == pytest.approx(1 - float(q[X.H > X.A].sum()), abs=1e-6)
        assert mine["away must stay at zero"]["ends_all"] == pytest.approx(float(q[:, 1:].sum()), abs=1e-6)
    assert "one score on four or more lines" not in {w["kind"] for w in found if w["match"] == "B"}
    assert all(w["text"] and 0 <= w["ends_all"] <= 1 for w in found)


def test_varied_lines_have_no_shared_requirement():
    lines = [["1-0", "0-1"], ["0-1", "1-0"], ["1-1", "2-2"], ["0-0", "1-1"], ["2-2", "0-0"]]
    assert not [w for w in M.weaknesses((A, B), lines) if w["kind"].startswith(("needs", "home must", "away must"))]


def test_every_score_left_out_keeps_its_rank_chance_and_reason():
    five = M.write(A, B, "A")
    out = M.left_out(A, B, five)
    assert [r["rank"] for r in out["pairs"]] == list(range(6, 6 + len(out["pairs"]))) and len(out["pairs"]) == M.KEPT_PAIRS
    assert all(r["why"] and r["chance"] <= five[4][0] for r in out["pairs"])
    for i, q in enumerate((A, B)):
        single = out["scores"][i]
        assert len(single) == 100 and {"0-0", "1-0", "0-1", "1-1", "2-0", "0-2", "2-1", "1-2", "2-2", "3-0", "0-3", "3-1", "1-3"} <= {r["score"] for r in single}
        assert math.fsum(r["chance"] for r in single) == pytest.approx(float(q[:10, :10].sum()), abs=1e-6)
        assert [r["rank"] for r in single] == list(range(1, 101))


def test_a_replacement_says_what_it_costs_and_what_it_removes():
    base, new = M.write(HOME, B, "A"), M.write(HOME, B, "B", keep=.3)
    note = M.replacement((HOME, B), base, new, {"V65": (HOME, B), "V66": (A, B), "V67": None})
    assert note["original"]["line"] != note["replacement"]["line"] and note["coverage_after"] < note["coverage_before"]
    assert note["risk_removed"] and note["risk_added"] == [] and set(note["models_that_prefer_it"]) <= {"V65", "V66"} and note["models_without_an_answer"] == ["V67"]
    assert M.replacement((HOME, B), base, base, {}) is None


# ------------------------------------------------------------------ how alike two engines are

def test_the_day_scan_compares_every_pair_of_four_different_teams():
    grids, teams = [A, B, grid(1.5, 1.), grid(1., 1.4)], [(1, 2), (3, 4), (5, 6), (1, 7)]
    pairs, compared = M.best_pairs(grids, teams)
    assert compared == 6 and len(pairs) == 5 and pairs[0][1] == max(p[1] for p in pairs)
    for value, coverage, i, j in pairs:
        assert coverage == pytest.approx(sum(r[0] for r in M.write(grids[i], grids[j], "A")), abs=1e-9)


def test_a_shared_risk_is_said_in_plain_english():
    away, home = goal_grid(.4, 2.4, {"size": 40., "rho": -.03}), goal_grid(1.6, 1., {"size": 40., "rho": -.03})
    lines = [["0-1", "1-0"], ["0-2", "1-0"], ["0-1", "2-0"], ["0-1", "1-1"], ["0-3", "1-0"]]
    text = " ".join(w["text"] for w in M.weaknesses((away, home), lines, ("X v Y", "Z v W")))
    assert "X v Y: every line needs an away win" in text and "Z v W: no line has an away win" in text and " a away" not in text
