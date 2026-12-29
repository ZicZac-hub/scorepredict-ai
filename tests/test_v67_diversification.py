"""The adaptive trial uses the two grids at the lock and cannot publish or rewrite a pick."""
from datetime import timedelta

import numpy as np
import pytest

import v64_model as M
import v67_agents as A
import v67_config as C
import v67_diversification as D
import v67_math as X
import v67_results as R
import v67_select as S
import v67_site
import v67_worker as W
from test_v67_worker import LOCK, locked, scores_for
from v67_world import DAY, REPO, finish


def original():
    rec = S.decision(REPO / "data", "2026-12-30")
    assert S.valid(rec)
    return rec, [np.array(m["grid"]) for m in rec["matches"]]


def test_real_lock_is_a_simulation_only():
    rec, grids = original()
    t = D.trial(*grids)
    assert t["baseline"] == rec["lines"] and t["lines"][:4] == rec["lines"][:4]
    assert t["lines"][4] == A.independent_fifth(rec) == ["1-1", "1-0"]
    assert t["before"] == ["1:away zero", "1:home"] and t["after"] == []
    assert t["coverage"] == pytest.approx(.120190201)
    assert R.adaptive_record(rec, R.lock_file(REPO / "data", rec)) is None


def test_both_legs_and_both_teams_are_treated_alike():
    _, (a, b) = original()
    assert D.trial(b, a)["lines"] == [row[::-1] for row in D.trial(a, b)["lines"]]
    assert D.trial(a.T, b)["before"] == ["1:away", "1:home zero"]
    assert D.trial(a.T, b)["after"] == []
    assert D.trial(a.T, b)["lines"] == [[s[::-1], t] for s, t in D.trial(a, b)["lines"]]


def test_safety_and_independent_enumeration():
    rng = np.random.default_rng(610)
    changes = 0
    for _ in range(160):
        a, b = (M.goal_grid(*rates, {"size": 40., "rho": -.03}) for rates in rng.uniform(.2, 2.6, (2, 2)))
        t = D.trial(a, b)
        rec = {"matches": [{"grid": a}, {"grid": b}], "lines": t["baseline"]}
        assert t["lines"][4] == A.independent_fifth(rec)
        assert t["lines"][:4] == t["baseline"][:4] and len(set(map(tuple, t["lines"]))) == 5
        if t["changed"]:
            changes += 1
            assert set(t["after"]) < set(t["before"])
            assert t["coverage"] >= max(.05, .94*t["original"]) - 1e-9
        else:
            assert t["lines"] == t["baseline"]
    assert 0 < changes < 160
    q = np.zeros((11, 11))
    q[10, 1] = 1
    assert D.trial(a, q) is None
    with pytest.raises(ValueError):
        D.trial(a, -b)


def test_ten_workers_and_one_real_time_grade(tmp_path):
    fixtures, rec = locked(tmp_path)
    at = LOCK + timedelta(minutes=2)
    states, _ = W.run(tmp_path, lambda: at, {}, only=A.AGENTS)
    assert len(states) == 10 and all(r["status"] == "successful" for r in states.values())
    for name in A.AGENTS:
        row = C.read(A.report_path(tmp_path, name))
        assert row["adaptive"][DAY]["at_lock"] and row["adaptive"][DAY]["decision"] == rec["sha256"]
    assert R.adaptive_table(tmp_path)["pending"] == 1
    assert [r["scores"] for r in v67_site.card(tmp_path, DAY, at)["lines"]] == rec["lines"]
    private = R.lock_file(tmp_path, rec)
    after = C.utc(rec["fixtures"][1]["kickoff_utc"]) + timedelta(hours=4)
    finish(tmp_path, fixtures, scores_for(rec, *rec["lines"][0]), after - timedelta(minutes=5))
    W.run(tmp_path, lambda: after, {}, only=["zz-audit"])
    t = R.adaptive_table(tmp_path)
    assert t["pairs"] == t["current"] == t["adaptive"] == 1 and not t["review"]["stronger"]
    assert S.decision(tmp_path, DAY) == rec and R.lock_file(tmp_path, rec) == private
    from test_v67_site import page, text
    app = page(tmp_path, after, "accuracy")
    assert not app.exception and "Adaptive fifth line" in text(app)
    found = R.Scores(tmp_path, after)
    found.results.conflicts.add(int(rec["fixtures"][0]["fixture_id"]))
    assert R.adaptive_table(tmp_path, found)["pairs"] == 0
    path = S.path_of(tmp_path, "results", DAY)
    good = C.read(path)
    for bad in ({"state": "disputed"}, {"decision": "someone else"}, {"matches": good["matches"][::-1]}):
        C.write(path, {**good, **bad})
        assert R.adaptive_table(tmp_path)["pairs"] == 0
    for bad in ({"last_look": {"at": after.isoformat()}}, {"identity": private["identity"][::-1]},
                {"adaptive": {**private["adaptive"], "coverage": .99}}):
        assert R.adaptive_record(rec, C.seal({**private, **bad})) is None


def test_research_failure_does_not_stop_the_main_decision(tmp_path, monkeypatch):
    def broken(*args):
        raise ValueError("trial error")
    monkeypatch.setattr(D, "trial", broken)
    _, rec = locked(tmp_path)
    assert S.valid(rec) and R.adaptive_table(tmp_path)["excluded"] == 1


def test_wins_must_be_on_one_line_and_review_uses_fresh_pairs():
    rec, grids = original()
    t = D.trial(*grids)
    gain, loss, tied = (t, t["lines"][4]), (t, rec["lines"][4]), (t, ["1-1", "0-0"])
    score = D.summary([gain, loss, tied])
    assert score["gained"] == score["lost"] == score["current"] == score["adaptive"] == 1
    assert not D.review([gain]*59)["stronger"]
    assert not D.review([gain]*4 + [loss]*3 + [tied]*53)["stronger"]
    assert not D.review([loss]*60)["stronger"]
    assert D.review([gain]*18 + [tied]*42)["stronger"]
