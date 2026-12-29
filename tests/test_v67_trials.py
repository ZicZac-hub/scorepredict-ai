"""The private trials, the richer review and the workers' own lists of what is missing. None of it may move a forecast."""
from datetime import timedelta
from itertools import product
import json
import math

import numpy as np
import pytest

import v67_agents as A
import v67_config as C
import v67_market as K
import v67_math as X
import v67_results as R
import v67_select as S
import v67_trials as V
import v67_worker as W
from v66_data import digest
from test_v67_worker import LOCK, fresh, locked, named, scores_for
from v67_world import DAY, MIDNIGHT, NAMING, REPO, feed, finish, put, world

FIT = C.seal({"version": V.VERSION, "used": False, "weight": {"start": math.log(9), "constant": .1, "coefficients": {k: .3*(-1)**i for i, k in enumerate(V.SIGNALS)}}, "leagues": {"1": .02}, "exponent": [.05, .02], "list_lasts": .93})


def grid(h, a):
    return X.X.goal_grid(h, a) if hasattr(X.X, "goal_grid") else K.M.goal_grid(h, a, {"size": 40., "rho": -.03})


# ------------------------------------------------------------------ they change nothing

@pytest.mark.parametrize("kind", ["fitted", "damaged", "in use"])
def test_a_trial_moves_no_naming_and_no_lock(tmp_path, kind):
    file = {"fitted": FIT, "damaged": {**FIT, "list_lasts": .1}, "in use": C.seal({**FIT, "used": True})}[kind]
    got = []
    for name in ("without", "with"):
        root = tmp_path / name
        rows = world(root)
        if name == "with":
            put(root / "v67/trials.json", file)
        W.run(root, lambda: NAMING, {}, only=["zz-pairs"])
        feed(root, rows, MIDNIGHT - timedelta(minutes=30))
        fresh(root, rows, MIDNIGHT - timedelta(minutes=12))
        W.run(root, lambda: LOCK, {}, only=["zz-pairs", "zz-scores"])
        rec, nom = S.decision(root, DAY), S.nomination(root, DAY)
        got.append((nom["pair"], nom["ranking"], rec["lines"], rec["chances"], [m["grid"] for m in rec["matches"]]))
        register, saved = C.read(S.path_of(root, "combined", DAY)), C.read(S.path_of(root, "selections", DAY))
        on = name == "with" and kind == "fitted"
        assert all((m["trial"] is not None) == on for m in [*rec["matches"], *register["matches"]]) and (saved["choices"] is not None) == on
        if on:
            assert set(saved["choices"]) == set(V.WAYS) and saved["choices"][V.LIVE]["fixtures"] == [f["fixture_id"] for f in nom["pair"]] or set(saved["choices"][V.LIVE]["fixtures"]) == {f["fixture_id"] for f in nom["pair"]}
            assert all(m["trial"]["used"] is False and .02 <= m["trial"]["weight"] <= .98 for m in register["matches"])
        assert A.reproduce(rec, C.settings(root)) == [] and W.check(root) == []
    assert got[0] == got[1]


def test_the_files_in_the_repository_are_no_part_of_the_engine():
    now = V.settings(REPO / "data")
    assert now and now["used"] is False and set(now["weight"]["coefficients"]) == set(V.SIGNALS) and 0 < now["list_lasts"] < 1
    assert "trials" not in C.settings(REPO / "data")
    source = (REPO / "v67_math.py").read_text() + (REPO / "v67_football.py").read_text() + (REPO / "v67_market.py").read_text()
    assert "v67_trials" not in source


# ------------------------------------------------------------------ their arithmetic

def test_the_weight_answers_to_its_signals():
    z = V.signals(8, 60, .03, 80, .2, .05, .01)
    assert z.shape == (len(V.SIGNALS),) and np.isfinite(z).all()
    many = V.signals([3, 8], [300, 60], [.09, .03], [10, 80], [.4, .2], [.2, .05], [0, .01])
    assert many.shape == (2, len(V.SIGNALS)) and np.allclose(many[1], z)
    assert V.weight(z, math.log(9), 0, [0]*7) == pytest.approx(.9)
    up = [1., 0, 0, 0, 0, 0, 0]
    assert V.weight(many[1], 0, 0, up) > V.weight(many[0], 0, 0, up)


def test_a_corrected_grid_is_a_distribution():
    q = grid(1.6, 1.1)
    assert np.allclose(V.corrected(q, [0, 0]), q, atol=1e-9)
    sharp, flat = V.corrected(q, [.2, 0]), V.corrected(q, [-.2, 0])
    assert sharp.sum() == pytest.approx(1) and sharp.max() > q.max() > flat.max() and (sharp >= 0).all()


@pytest.mark.parametrize("n, p", [(3, .9), (5, .8), (8, .6)])
def test_the_chance_that_prices_last_is_counted_right(n, p):
    brute = sum(math.prod(p if x else 1 - p for x in way) for way in product((0, 1), repeat=n) if sum(way) >= 3)
    assert V.lasting(n, p) == pytest.approx(brute)


def test_the_uncertain_lines_are_five_and_cost_what_they_say():
    a, b = grid(2.1, .7), grid(1.3, 1.2)
    got = X.strategies(a, b)["F"]
    assert len({tuple(x) for x in got["lines"]}) == 5 and got["given_up"] >= 0
    parts = X.unsure(a, b)
    assert len(parts) == 9 and all(x.sum() == pytest.approx(1) and y.sum() == pytest.approx(1) for x, y, _ in parts)


# ------------------------------------------------------------------ bookmakers

def handicap(row, root, received, updated, books=("Alpha", "Bravo", "Charlie"), home=1.9, away=1.95):
    path = next((root / "v47_pro_five/odds" / row["fixture_id"]).glob("*.json"))
    rec = {k: v for k, v in json.loads(path.read_text()).items() if k != "record_sha256"}
    rec["handicap_markets"] = {b: {"update_utc": updated.isoformat(), "prices": {"Home -0.5": home, "Away -0.5": away, "Home -0.75": 2.1, "Away -0.75": 1.7}} for b in books}
    put(path, {**rec, "record_sha256": digest(rec)})


def test_handicaps_are_compared_and_never_used(tmp_path):
    rows = world(tmp_path)
    s, at = C.settings(tmp_path)["market"], NAMING - timedelta(minutes=10)
    w = S.wide(next(f for f in S.slate(tmp_path, NAMING)[0].values() if f["id"] == 100))
    before = K.answer(tmp_path, w, NAMING, s)[0]
    handicap(rows[0], tmp_path, at, at - timedelta(minutes=30))
    after = K.answer(tmp_path, w, NAMING, s)[0]
    assert np.array_equal(before["grid"], after["grid"]) and before["prices_sha256"] == after["prices_sha256"]
    got = K.handicaps(K.answers(tmp_path, "100"), w, NAMING, after["grid"])
    assert list(got) == ["home -0.5"] and got["home -0.5"]["bookmakers"] == 3                  # a quarter line is no plain yes or no
    assert got["home -0.5"]["grid"] == pytest.approx(float(after["grid"][X.H > X.A].sum()), abs=1e-4) and got["home -0.5"]["prices"] == pytest.approx((1/1.9 - (1/1.9 + 1/1.95 - 1)/2), abs=1e-4)
    handicap(rows[0], tmp_path, at, NAMING - timedelta(hours=7))
    assert K.handicaps(K.answers(tmp_path, "100"), w, NAMING, after["grid"]) == {}
    handicap(rows[0], tmp_path, at, at, books=("Alpha", "Bravo"))
    assert K.handicaps(K.answers(tmp_path, "100"), w, NAMING, after["grid"]) == {}


def test_two_lists_that_are_almost_one_feed_are_named():
    base = {(h, a): 5. + h + 2*a for h in range(4) for a in range(4)}
    lists = {"a": base, "b": {k: v*1.001 for k, v in base.items()}, "c": {k: v*(1.1 if sum(k) % 2 else .95) for k, v in base.items()}}
    assert [x[:2] for x in K.alike(lists)] == [["a", "b"]]


# ------------------------------------------------------------------ what a finished double teaches

def test_the_review_says_which_goal_broke_the_pick(tmp_path):
    rows, rec = locked(tmp_path)
    after = C.utc(rec["fixtures"][1]["kickoff_utc"]) + timedelta(hours=4)
    h, a = map(int, rec["lines"][0][0].split("-"))
    real = [f"{h + 7}-{a}", rec["lines"][0][1]]
    finish(tmp_path, rows, scores_for(rec, *real), after - timedelta(minutes=5))
    W.run(tmp_path, lambda: after, {}, only=["zz-audit"])
    got = C.read(S.path_of(tmp_path, "reviews", DAY))
    assert got["state"] == "lost" and got["one_goal_count_away"][0] == [1, "match A, home", h, h + 7]
    leg = got["matches"][0]
    assert set(leg["real_score_ranked"]) == set(leg["real_score_chance"]) == {"football", "bookmakers", "combined"} and set(leg["weights"]) == {str(w) for w in R.WEIGHTS} and leg["completeness"]["of"] == 6
    assert leg["weights"]["0.9"] == pytest.approx(leg["log_loss"]["combined"], abs=2e-4)
    board = C.read(tmp_path / "v67/scoreboard/board.json")
    assert board["misses"]["doubles"] == 1 and board["misses"]["one_goal_count_away"] == 1 and set(board["misses"]["kinds"]) == {got["kind"]}
    assert board["ideas"] == [] and board["weights"]["table"] is None


def test_one_team_can_break_all_five():
    lines = [["1-0", "2-0"], ["1-0", "1-0"], ["1-0", "2-1"], ["1-0", "3-0"], ["1-0", "0-0"]]
    near = R._near(lines, ["2-0", "2-0"])
    assert near == [[1, "match A, home", 1, 2]]
    assert len(R._near([["1-0", "2-0"]]*5, ["1-0", "2-3"])) == 5


def test_the_other_ways_to_choose_are_graded_from_the_sealed_register(tmp_path):
    rows = world(tmp_path)
    put(tmp_path / "v67/trials.json", FIT)
    W.run(tmp_path, lambda: NAMING, {}, only=["zz-pairs"])
    feed(tmp_path, rows, MIDNIGHT - timedelta(minutes=30))
    fresh(tmp_path, rows, MIDNIGHT - timedelta(minutes=12))
    W.run(tmp_path, lambda: LOCK, {}, only=["zz-pairs", "zz-scores"])
    rec = S.decision(tmp_path, DAY)
    after = MIDNIGHT + timedelta(hours=14)
    finish(tmp_path, rows, {**{r["fixture_id"]: (1, 1) for r in rows}, **scores_for(rec, *rec["lines"][0])}, after)
    W.run(tmp_path, lambda: after + timedelta(minutes=1), {}, only=["zz-audit"])
    board = C.read(tmp_path / "v67/scoreboard/board.json")
    way = board["choices"][V.LIVE]
    assert way["days"] == way["settled"] == way["hits"] == way["same_as_in_use"] == 1 and way["expected"] == pytest.approx(rec["coverage"], abs=2e-3)
    assert sum(x["settled"] + x["could_not_lock"] for x in board["choices"].values()) == len(V.WAYS)
    trial = board["weights"]["for_each_match"]
    assert trial["matches"] == len(rows) and "0.95" in board["weights"]["table"] and board["weights"]["in_use"] == .9
    assert board["groups"]["5 to 7 bookmakers"]["matches"] == len(rows) and board["ideas"] == []


def test_an_idea_needs_enough_matches_and_is_never_applied():
    table = {"0.95": {"gain_on_the_weight_in_use": {"mean": .01, "low": .005, "high": .02}}}
    bias = {"findings": ["draw"], "table": {"draw": {"said": .2, "seen": .3, "standard_errors": 5}}, "matches": 500}
    few, many = ([{"weights": {}}]*n for n in (399, 400))
    assert R.ideas(few, table, None, bias, {}, {}) == []
    got = R.ideas(many, table, None, bias, {"table": {"rule C": {"pairs": 80, "hits": 9, "gained": 6, "lost": 1}}}, {})
    assert len(got) == 3 and all(x["applied"] is False and x["needs"] for x in got) and "rarely" in got[1]["idea"]


# ------------------------------------------------------------------ workers

def test_every_worker_says_what_is_missing(tmp_path):
    world(tmp_path)
    W.run(tmp_path, lambda: NAMING, {})
    for agent in A.AGENTS:
        rec = C.read(A.report_path(tmp_path, agent))
        assert isinstance(rec["missing"], list) and {"status", "last_success", "error", "retry_at", "problems", "evidence"} <= set(rec), agent
    news = C.read(A.report_path(tmp_path, "zz-news"))["missing"]
    assert sum("line-ups not published" in x for x in news) == 2 and sum("absence list" in x for x in news) == 2
    assert any("no accepted prices" in x for x in C.read(A.report_path(tmp_path, "zz-market"))["missing"])


@pytest.mark.parametrize("row, said", [
    ({"state": "working", "last_answer": "2026-12-29T06:14:22+00:00"}, "working"), ({"state": "working", "last_answer": "2026-12-27T06:14:22+00:00"}, "configured, not verified"), ({"state": "working", "last_answer": None}, "configured, not verified"),
    ({"state": "failing", "why": "billing_or_credit_required"}, "billing problem"), ({"state": "failing", "why": "invalid_or_expired_key"}, "invalid credentials"), ({"state": "failing", "why": "rate_limited"}, "rate-limited"),
    ({"state": "not configured", "why": "missing API_KEY, MODEL"}, "not configured"), ({"state": "failing", "why": "http_500"}, "unavailable"), ({}, "unavailable")])
def test_a_service_works_only_with_evidence(row, said):
    assert A.service_state(row, NAMING) == said


def test_completeness_counts_only_what_was_there(tmp_path):
    named(tmp_path)
    row = {"football": {"matches_known": [30, 12]}, "market": {"bookmakers": list("abcde"), "age_minutes": 100}, "players": {"home": {"lineup": "confirmed"}, "away": {"lineup": "predicted"}, "absences": {"state": "unsupported by provider"}}}
    got = S.completeness(row)
    assert got["known"] == 3 and got["missing"] == ["both teams' last 20 matches", "absences", "away line-up"]
