"""V54: goal-line prices, the term that learns their weight, and the live lock that uses them."""
from datetime import datetime, timedelta, timezone
import json
import math

import numpy as np
import pytest

import v47_pro_five as V
import v52_live as live
import v52_model as L
import v53_slate as Z
import v54_goals as Q

NOW = datetime(2026, 12, 20, 9, tzinfo=timezone.utc)
KICK = NOW + timedelta(hours=1)


def markets(home=1.5, away=1.0, rho=-0.05, books=("A", "B", "C"), margin=1.07, when=NOW, lines=Q.LINES, drop=(),
            same_feed=False):
    """Bookmaker lists priced exactly from one Dixon-Coles grid plus a proportional margin."""
    g = Q.dixon_coles(home, away, rho)
    out = {}
    for i, book in enumerate(books):
        own = margin if same_feed else margin + i / 1000      # each bookmaker has its own prices
        price = lambda market, outcome: round(1 / (own * float(g[Q.MASKS[market][outcome]].sum())), 4)  # noqa: E731, B023
        over = {}
        for n in lines:
            over[f"Over {n}.5"], over[f"Under {n}.5"] = price(f"over_{n}_5", "yes"), price(f"over_{n}_5", "no")
        kinds = {"1x2": {k.title(): price("1x2", k) for k in ("home", "draw", "away")}, "over_under": over,
                 "btts": {"Yes": price("btts", "yes"), "No": price("btts", "no")}}
        out[book] = {k: {"update_utc": when.isoformat(), "prices": p} for k, p in kinds.items() if k not in drop}
    return out


def capture(root, seen, other, kickoff=KICK, fid="7"):
    folder = root / V.OUT_NAME / "odds" / fid
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{seen:%Y%m%dT%H%M%SZ}_x.json").write_text(json.dumps({
        "fixture_id": fid, "observed_at_utc": seen.isoformat(), "other_markets": other,
        "correct_score_market_quotes": [{"kickoff_utc": kickoff.isoformat()}]}))


# --------------------------------------------------------------- prices

def test_shin_removes_the_margin_and_takes_more_of_it_from_long_shots():
    fair = Q.shin({"home": 1 / 1.5, "draw": 1 / 4.2, "away": 1 / 7.0})
    total = 1 / 1.5 + 1 / 4.2 + 1 / 7.0
    assert math.isclose(sum(fair.values()), 1, abs_tol=1e-9)
    assert fair["home"] > (1 / 1.5) / total and fair["away"] < (1 / 7.0) / total
    assert Q.shin({"yes": 0.5, "no": 0.5}) is None                     # no margin: not a real list
    assert Q.shin({"yes": 0.9, "no": 0.9}) is None                     # broken list


def test_a_market_counts_only_when_complete_and_published_in_time():
    entry = {"over_under": {"update_utc": NOW.isoformat(), "prices": {"Over 2.5": 1.9, "Under 2.5": 1.9, "Over 1.5": 1.3,
                                                                      "Under 3.5": True, "Over 2.25": 1.7, "Over 3.5": "x"}}}
    assert set(Q.book_markets(entry, NOW)) == {"over_2_5"}
    assert Q.book_markets(entry, NOW - timedelta(seconds=1)) == {}
    assert Q.book_markets({"1x2": {"prices": {"Home": 2, "Draw": 3, "Away": 4}}}, NOW) == {}    # no time stamp


def test_three_bookmakers_are_needed_on_both_main_markets():
    assert Q.consensus(markets()) is not None
    assert Q.consensus(markets(books=("A", "B"))) is None
    assert Q.consensus(markets(drop=("1x2",))) is None
    assert Q.consensus(markets(drop=("over_under",))) is None
    assert "btts" not in Q.consensus(markets(drop=("btts",)))["fair"]
    assert Q.consensus({}) is None and Q.consensus(None) is None


def test_bookmakers_sharing_one_feed_count_as_one_opinion(tmp_path):
    shared = markets(same_feed=True)
    assert Q.consensus(shared) is None and Q.consensus(shared, distinct=False) is not None
    assert Q.consensus({**shared, **markets(books=("D", "E", "F"))})["bookmakers"]["1x2"] == 6     # all still vote
    start = V.utc(Q.DISTINCT_FROM_UTC)
    for at, used in ((start - timedelta(seconds=1), True), (start, False)):      # earlier locks replay unchanged
        capture(tmp_path, at - timedelta(minutes=5), markets(same_feed=True, when=at - timedelta(minutes=5)), kickoff=at + timedelta(hours=1), fid=str(at.second + 5))
        got = Q.at_lock(tmp_path, str(at.second + 5), cutoff=at, kickoff=at + timedelta(hours=1))
        assert (got is not None) is used


def test_the_goals_model_recovers_the_match_behind_the_prices():
    for home, away, rho in ((1.5, 1.0, -0.05), (0.8, 0.9, -0.1), (2.6, 0.6, -0.02)):
        found = {"fair": {m: {k: float(Q.dixon_coles(home, away, rho)[mask].sum()) for k, mask in parts.items()}
                          for m, parts in Q.MASKS.items()}, "bookmakers": {m: 3 for m in Q.MASKS}}
        got = Q.solve(found)
        assert abs(got["home_goals"] - home) < 0.02 and abs(got["away_goals"] - away) < 0.02
        assert abs(got["dependence"] - rho) < 0.03 and got["misfit"] < 1e-4
        assert math.isclose(got["grid"].sum(), 1, abs_tol=1e-9) and np.allclose(Q.solve(found)["grid"], got["grid"])


# --------------------------------------------------------------- point in time

def test_only_the_newest_capture_received_by_the_cutoff_is_read(tmp_path):
    early, late = NOW - timedelta(hours=3), NOW - timedelta(minutes=5)
    capture(tmp_path, early, markets(1.2, 1.2, when=early))
    capture(tmp_path, late, markets(2.2, 0.7, when=late))
    capture(tmp_path, NOW + timedelta(minutes=1), markets(0.5, 3.0, when=NOW))           # after the cutoff
    got = Q.at_lock(tmp_path, "7", cutoff=NOW, kickoff=KICK)
    assert got["observed_at_utc"] == late.isoformat() and got["home_goals"] > 2
    before = Q.at_lock(tmp_path, "7", cutoff=late - timedelta(seconds=1), kickoff=KICK)
    assert before["observed_at_utc"] == early.isoformat() and abs(before["home_goals"] - 1.2) < 0.1


def test_old_moved_thin_and_damaged_captures_are_refused(tmp_path):
    good = NOW - timedelta(hours=2)
    capture(tmp_path, good, markets(when=good))
    capture(tmp_path, NOW - timedelta(minutes=9), markets(books=("A", "B"), when=good))     # too thin: the earlier full one
    (tmp_path / V.OUT_NAME / "odds" / "7" / "zz.json").write_text("{broken")
    assert Q.at_lock(tmp_path, "7", cutoff=NOW, kickoff=KICK)["observed_at_utc"] == good.isoformat()
    assert Q.at_lock(tmp_path, "7", cutoff=NOW, kickoff=KICK + timedelta(hours=2)) is None  # captured for another kickoff
    assert Q.at_lock(tmp_path, "7", cutoff=KICK, kickoff=KICK) is None
    stale = good + V.MAX_QUOTE_AGE + timedelta(minutes=1)
    assert Q.at_lock(tmp_path, "7", cutoff=stale, kickoff=stale + timedelta(hours=1)) is None
    assert Q.at_lock(tmp_path, "8", cutoff=NOW, kickoff=KICK) is None


# --------------------------------------------------------------- the learning layer

def training(informative, days=10, per_day=80, seed=5):
    """Games whose base grid is blurred; the goal-line grid is either the truth or noise."""
    rng = np.random.default_rng(seed)
    X, lb, y, dd = [], [], [], []
    for d in range(days):
        for _ in range(per_day):
            h, a = rng.uniform(0.6, 2.6), rng.uniform(0.5, 1.8)
            truth = Q.dixon_coles(h, a, -0.05)
            base = L._norm(Q.dixon_coles(1.5, 1.1, 0.0) if informative else truth)
            goals = truth if informative else Q.dixon_coles(rng.uniform(0.3, 3), rng.uniform(0.3, 3), 0)
            x, l = L.design(base, {"dc": base, "nb": base, "biv": base, "goals": goals})
            X.append(x), lb.append(l), y.append(int(rng.choice(L.CELLS, p=truth.ravel()))), dd.append(f"2026-12-{d + 1:02d}")
    return {"X": np.array(X), "lb": np.array(lb), "y": np.array(y), "days": dd}


def test_the_term_is_used_only_while_it_improves_held_out_days():
    good = L.production(training(True))
    assert good["goal_lines"]["used"] and good["goal_lines"]["gain_per_game_held_out"] > 0 and good["params"]["w_goals"] > 0.3
    assert "w_goals" not in good["params_without_goal_lines"] and good["groups"][-1] == L.GOAL_GROUP
    noise = L.production(training(False))
    assert not noise["goal_lines"]["used"] and "w_goals" not in noise["params"]
    few = L.production(training(True, days=4, per_day=110))
    assert few["goal_lines"]["reason"] == "too_few_games" and "w_goals" not in few["params"]


def test_a_game_without_goal_lines_gets_nothing_from_the_term():
    base = L._norm(Q.dixon_coles(1.5, 1.1, 0.0))
    comps = L.components(base)
    assert "goals" not in comps and np.allclose(L.apply(base, comps, {"w_goals": 0.5}), base)
    assert not L.design(base, comps)[0][L.FEATURES.index("w_goals")].any()


# --------------------------------------------------------------- live

def leg(monkeypatch, lines, params, plain):
    base = L._norm(Q.dixon_coles(1.5, 1.1, 0.0))
    monkeypatch.setattr(live.F51, "leg_model", lambda *a, **k: {"matrix": base})
    monkeypatch.setattr(live, "layer_at", lambda root, cutoff: {"params": params, "params_without_goal_lines": plain})
    monkeypatch.setattr(live, "_goal_lines", lambda *a: lines)
    return base, live.leg_model(".", {"forecast": {"fixture_id": "7", "kickoff_utc": KICK.isoformat()}}, NOW, {})


def test_the_live_leg_uses_goal_lines_and_keeps_the_grid_without_them(monkeypatch):
    lines = Q.solve(Q.consensus(markets(2.2, 0.7)))
    base, m = leg(monkeypatch, lines, {"w_goals": 0.5}, {})
    assert m["v52_layer"]["goal_lines"]["used"] and "grid" not in m["v52_layer"]["goal_lines"]
    assert m["v52_layer"]["goal_lines"]["markets"]["1x2"] == 3 and json.dumps(m["v52_layer"])
    assert m["matrix"][2, 0] > base[2, 0] and np.allclose(m["matrix_without_goal_lines"], base)
    assert Q.engine_name([m, m]) == "V54" and Q.engine_name([m], v525=True) == "V52.5"


def test_without_prices_the_leg_uses_the_layer_fitted_without_them(monkeypatch):
    base, m = leg(monkeypatch, None, {"w_goals": 0.5, "t": 0.2}, {"t": 0.3})
    assert m["v52_layer"]["params"] == {"t": 0.3} and m["v52_layer"]["goal_lines"]["used"] is False
    assert np.allclose(m["matrix"], m["matrix_without_goal_lines"]) and Q.engine_name([m]) == "V52"


def test_earlier_layers_never_read_goal_lines(monkeypatch):
    monkeypatch.setattr(Q, "at_lock", lambda *a, **k: pytest.fail("an older layer has no such term"))
    base = L._norm(Q.dixon_coles(1.5, 1.1, 0.0))
    monkeypatch.setattr(live.F51, "leg_model", lambda *a, **k: {"matrix": base})
    monkeypatch.setattr(live, "layer_at", lambda root, cutoff: {"params": {"t": 0.1}})
    m = live.leg_model(".", {"forecast": {"fixture_id": "7", "kickoff_utc": KICK.isoformat()}}, NOW, {})
    assert "goal_lines" not in m["v52_layer"] and m["v52_layer"]["status"] == "applied"


def test_a_fault_in_the_goal_lines_never_blocks_a_pick(monkeypatch):
    monkeypatch.setattr(Q, "at_lock", lambda *a, **k: 1 / 0)
    assert live._goal_lines(".", {"forecast": {"fixture_id": "7", "kickoff_utc": KICK.isoformat()}}, NOW) is None


def test_the_old_method_stays_as_a_frozen_comparison():
    assert "P_without_goal_lines" in Z.PAIR_ARMS
