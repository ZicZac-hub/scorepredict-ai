"""V70's maths: two goal rates from Bet365's match-result and over/under 2.5 prices, the frozen score-shape correction, five lines, pairs."""
import json
import math
from pathlib import Path

import numpy as np
import pytest

import v69_model as N
import v70_model as M

REPO = Path(__file__).resolve().parents[1]
EVEN = {"1x2": {"Home": 2.5, "Draw": 3.3, "Away": 2.9}, "over_under": {"Over 2.5": 1.95, "Under 2.5": 1.87}}
STRONG = {"1x2": {"Home": 1.25, "Draw": 6.0, "Away": 11.0}, "over_under": {"Over 2.5": 1.5, "Under 2.5": 2.6}}
TIGHT = {"1x2": {"Home": 2.1, "Draw": 2.75, "Away": 4.2}, "over_under": {"Over 2.5": 3.0, "Under 2.5": 1.4}}


def made_from(lh, la, margin=1.06):
    """The prices of a bookmaker who believes in these two goal rates, with the same margin on every outcome."""
    p = lambda m: np.array([math.exp(-m)*m**k/math.factorial(k) for k in range(40)])          # noqa: E731
    q = np.outer(p(lh), p(la))
    h, a = np.indices(q.shape)
    parts = {"Home": q[h > a].sum(), "Draw": q[h == a].sum(), "Away": q[h < a].sum()}, {"Over 2.5": q[h + a > 2].sum(), "Under 2.5": q[h + a < 3].sum()}
    power = []
    for x in parts:                                             # raise every chance to one power until they add up to the margin
        lo, hi = .5, 1.
        for _ in range(80):
            k = (lo + hi)/2
            lo, hi = (k, hi) if sum(v**k for v in x.values()) > margin else (lo, k)
        power.append({n: 1/v**k for n, v in x.items()})
    return dict(zip(("1x2", "over_under"), power))


def test_the_margin_is_taken_out():
    p = M.fair([2.5, 3.3, 2.9])
    assert sum(p) == pytest.approx(1) and p[0] > p[2] > p[1] and all(x < 1/o for x, o in zip(p, (2.5, 3.3, 2.9)))
    assert M.fair([1.9, 1.9]) == pytest.approx([.5, .5])


@pytest.mark.parametrize("odds", [[2.5, 3.3, 1.0], [2.5, 3.3, float("nan")], [2.5, 3.3, "x"], [2.5, None, 2.9], [3.2, 3.6, 3.4], [1.5, 2.0, 2.5], [True, 3.3, 2.9], []])
def test_prices_that_cannot_be_right_are_refused(odds):
    """At most even money, not a number, no margin at all, or a margin above 25%."""
    assert M.fair(odds) is None


@pytest.mark.parametrize("lh, la", [(1.4, 1.1), (.9, .7), (2.6, .6), (.5, 2.2)])
def test_the_two_goal_rates_behind_the_prices_are_found_again(lh, la):
    assert M.rates(made_from(lh, la)) == pytest.approx((lh, la), abs=2e-3)


def test_more_goals_in_the_prices_are_more_goals_in_the_forecast():
    low, high = M.rates(TIGHT), M.rates(STRONG)
    assert sum(low) < 2.1 < 2.9 < sum(high) and high[0] > 2.3 > high[1] and low[0] > low[1]


@pytest.mark.parametrize("bad", [{}, {"1x2": EVEN["1x2"]}, {"over_under": EVEN["over_under"]}, {**EVEN, "over_under": {"Over 2.5": 1.95}}, {**EVEN, "over_under": {"Over 1.5": 1.3, "Under 1.5": 3.4}}, {**EVEN, "1x2": {"Home": 2.5, "Away": 2.9}}, None])
def test_without_both_markets_there_is_no_price_forecast(bad):
    assert M.rates(bad) is None


def test_every_score_table_is_a_distribution_and_follows_the_prices():
    q, rates = M.tables([EVEN, STRONG, TIGHT], M.shape())
    assert q.shape == (3, 11, 11) and (q > 0).all() and np.allclose(q.sum((1, 2)), 1) and rates[1] == M.rates(STRONG)
    h, a = np.indices((11, 11))
    for t, p in zip(q, (EVEN, STRONG, TIGHT)):
        assert abs(t[h > a].sum() - M.fair(list(p["1x2"].values()))[0]) < .03 and abs(t[h + a > 2].sum() - M.fair(list(p["over_under"].values()))[0]) < .03


def test_one_table_does_not_depend_on_the_others():
    alone, _ = M.tables([TIGHT], M.shape())
    beside, _ = M.tables([EVEN, STRONG, TIGHT], M.shape())
    assert np.array_equal(alone[0], beside[2])


def test_the_correction_is_frozen_and_names_what_it_was_fitted_on():
    s = json.loads((REPO/"v70_shape.json").read_text(encoding="utf-8"))
    assert s["version"] == M.VERSION and np.array(s["table"]).shape == (6, 37) and len(s["mean"]) == len(s["sd"]) == 5 and min(s["sd"]) > 0
    assert s["matches"] > 150000 and s["last_match"] < "2026-11-19"          # it never saw the stored matches it was checked on
    with pytest.raises(ValueError):
        M.shape(REPO/"v69_atlas.json")


# ------------------------------------------------------------------ pairs

def lists(q, book="Bet365", without=()):
    when = "then"
    return {book: (when, {(h, a): round(.85/q[h, a], 2) for h in range(7) for a in range(7) if (h, a) not in without})}


def some(n=4):
    q, _ = M.tables([TIGHT, EVEN, STRONG, EVEN][:n], M.shape())
    return q, list(range(1, n + 1)), list(range(11, 11 + n)), [100000. + 3600*i for i in range(n)]


def when_lists(q, **kw):
    from datetime import datetime, timezone
    at = datetime(2027, 1, 9, tzinfo=timezone.utc)
    return [{b: (at, p) for b, (_, p) in lists(t, **kw).items()} for t in q]


def test_two_usable_matches_are_enough():
    q, h, a, ko = some(2)
    pairs, passed = M.pairs(q, h, a, ko, when_lists(q), ["Bet365"], 0., 5)
    assert len(pairs) == 1 and pairs[0]["matches"] == (0, 1) and len(pairs[0]["lines"]) == 5 and passed == 0
    assert M.pairs(q[:1], h[:1], a[:1], ko[:1], when_lists(q[:1]), ["Bet365"], 0., 5) == ([], 0)


def test_the_likeliest_pair_comes_first_and_every_pair_is_looked_at():
    q, h, a, ko = some()
    pairs, _ = M.pairs(q, h, a, ko, when_lists(q), ["Bet365"], 0., 99)
    chances = [sum(c for *_, c in p["lines"]) for p in pairs]
    assert len(pairs) == 6 and chances == sorted(chances, reverse=True) and all(p["chance"] == pytest.approx(c) for p, c in zip(pairs, chances))
    best = max(sum(c for *_, c in N.five_lines(q[i], q[j])) for i in range(4) for j in range(i + 1, 4))
    assert chances[0] == pytest.approx(best)


def test_a_pair_needs_all_five_lines_at_the_owners_bookmaker():
    q, h, a, ko = some()
    full = when_lists(q)
    first = M.pairs(q, h, a, ko, full, ["Bet365"], 0., 1)[0][0]
    i = first["matches"][0]
    full[i] = when_lists(q[i:i + 1], without=(first["lines"][0][0],))[0]
    second, passed = M.pairs(q, h, a, ko, full, ["Bet365"], 0., 1)
    assert passed > 0 and second[0]["chance"] < first["chance"]
    assert M.pairs(q, h, a, ko, full, ["Other"], 0., 1)[0] == [] and M.pairs(q, h, a, ko, [{}]*4, ["Bet365"], 0., 1)[0] == []


def test_four_different_teams_and_an_hour_to_go():
    q, h, a, ko = some(2)
    assert M.pairs(q, h, [h[1], 12], ko, when_lists(q), ["Bet365"], 0., 5)[0] == []
    assert M.pairs(q, h, a, ko, when_lists(q), ["Bet365"], ko[0] - 3599, 5)[0] == [] and len(M.pairs(q, h, a, ko, when_lists(q), ["Bet365"], ko[0] - 3600, 5)[0]) == 1


# ------------------------------------------------------------------ what the page explains

LINES = [["1-0", "0-0"], ["1-0", "1-0"], ["1-1", "0-0"], ["0-0", "1-0"], ["1-0", "0-1"]]


def grids():
    return M.tables([TIGHT, EVEN], M.shape())[0]


def test_a_won_card_has_nothing_to_explain():
    assert M.missed(LINES, grids(), ["1-0", "0-1"]) is None


def test_the_reason_of_a_miss():
    g = grids()
    both = M.missed(LINES, g, ["1-1", "1-0"])
    assert both["kind"] == "not together" and [x["on_a_line"] for x in both["legs"]] == [True, True]
    first = M.missed(LINES, g, ["3-2", "0-0"])
    assert first["kind"] == "one score" and [x["on_a_line"] for x in first["legs"]] == [False, True] and first["legs"][0]["chance"] == pytest.approx(g[0][3, 2])
    assert first["legs"][0]["rank"] == 1 + int((g[0][:10, :10] > g[0][3, 2]).sum())
    assert M.missed(LINES, g, ["3-2", "4-4"])["kind"] == "both scores"


def test_the_nearest_line_counts_the_goals_that_were_missing():
    near = M.missed(LINES, grids(), ["1-0", "0-2"])["nearest"]
    assert near == {"line": 5, "goals": 1}
    assert M.missed(LINES, grids(), ["3-1", "1-0"])["nearest"] == {"line": 2, "goals": 3}


def test_ten_goals_are_no_crash():
    assert M.missed(LINES, grids(), ["12-0", "0-0"])["legs"][0]["chance"] == pytest.approx(grids()[0][10, 0])


def test_goal_counts_that_are_the_same_in_all_five_lines():
    assert M.fixed_goals(LINES) == []
    assert M.fixed_goals([["1-0", "0-0"], ["2-0", "0-0"], ["1-0", "0-1"], ["3-0", "0-0"], ["2-0", "0-1"]]) == [{"match": 0, "side": "away", "goals": 0}, {"match": 1, "side": "home", "goals": 0}]
