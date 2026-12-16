"""Eligibility, as-of fitting, lock isolation and paired scoring."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone

import numpy as np
import pytest

import v52_double_calibration as D
import v52_5_strength_shape as B
import v52_7_monitor as M
import v52_live as live


NOW = datetime(2026, 12, 17, 11, tzinfo=timezone.utc)
Q = np.zeros((11, 11))
Q[:4, :4] = 1/16


def example(fid, day=13, score="3-0"):
    ko = NOW.replace(day=day, hour=3)
    at = ko - timedelta(hours=1)
    leg = dict(fixture_id=str(fid), provider="API-Football", competition="Premier League",
               home_team="East", away_team="West", kickoff_utc=ko.isoformat(),
               prices_observed_utc=at.isoformat(), bookmakers=["A","B","C","D"])
    rec = dict(fixture=leg, sydney_date=ko.date().isoformat(), mode="v52_every_game",
               cutoff_utc=at.isoformat(), predicted_at_utc=(at+timedelta(minutes=3)).isoformat(),
               evidence={"core_evidence": True}, status="frozen", prospective=True, v52_grid=Q)
    item = dict(record=rec, final=score, leg_state={"state": "verified"})
    return item, {("API-Football", str(fid)): {"verified_at_utc": (ko+timedelta(hours=2)).isoformat()}}


def batch(n=200):
    items, results = [], {}
    for i in range(n):
        entry, result = example(i, day=13+i%5)
        items.append(entry)
        results.update(result)
    return items, results


@pytest.mark.parametrize("field,value,reason", [
    ("competition", "League U23", "outside_exact_pool"),
    ("home_team", "Rovers II", "outside_exact_pool"),
    ("away_team", "Atletico U21", "outside_exact_pool"),
    ("competition", "Cup", "outside_exact_pool"),
    ("bookmakers", ["A", "B", "C", " c "], "insufficient_books"),
    ("bookmakers", "abcd", "insufficient_books"),
    ("prices_observed_utc", "2026-12-13T02:01:00Z", "prices_outside_lock"),
    ("prices_observed_utc", "2026-12-10T00:01:00Z", "prices_outside_lock"),
    ("provider", "other", "missing_double_identity"),
])
def test_leg_exclusions(field, value, reason):
    item, finals = example(1)
    item["record"]["fixture"][field] = value
    r = M.readiness([item], finals, D.FROM_DAY, NOW)
    assert r["training_games"] == 0 and r["rejected"] == {reason: 1}
    assert r["all_games_control"]["training_games"] == 1


def test_conflicting_duplicate_cannot_become_eligible_by_filtering():
    item, finals = example(1)
    other = deepcopy(item)
    other["record"]["evidence"]["core_evidence"] = False
    r = M.readiness([item, other], finals, D.FROM_DAY, NOW)
    assert r["rejected"] == {"duplicate_fixture": 2}
    assert r["training_games"] == 0
    r = M.readiness([other], finals, D.FROM_DAY, NOW)
    assert r["rejected"] == {"missing_core_evidence": 1}
    old = M.readiness([other], finals, "2026-12-17", NOW)
    assert old["training_games"] == 1 and "all_games_control" not in old


def test_malformed_clock_and_non_prospective_records_are_rejected():
    items, finals = batch(4)
    items[0]["record"]["cutoff_utc"] = "bad"
    items[1]["record"]["predicted_at_utc"] = "2026-12-14T02:40:00Z"
    items[2]["record"]["sydney_date"] = "2026-12-12"
    items[3]["record"]["prospective"] = False
    r = M.readiness(items, finals, D.FROM_DAY, NOW)
    assert r["training_games"] == 0
    assert r["rejected"] == {"invalid_double_evidence":1, "invalid_double_lock":2, "not_prospective":1}


def test_fit_excludes_late_receipts_and_corrections_from_both_checks():
    items, finals = batch()
    # The first possible Sydney 16 December lock is 12:00 UTC on the 15th.
    for i in (0,1):
        finals["API-Football", str(i)]["verified_at_utc"] = "2026-12-15T12:00:00Z"
    finals["API-Football", "2"]["corrected_at_utc"] = "2026-12-15T12:03:00Z"
    finals["API-Football", "5"]["verified_at_utc"] = "2026-12-15T11:59:59Z"
    r = M.readiness(items, finals, D.FROM_DAY, NOW)
    for report in (r, r["all_games_control"]):
        assert report["fit_games"] == 117 and report["late_fit_results"] == 3
        assert report["training_games"] == 200 and report["validation_games"] == 80
    assert r["planned_fit"] == 117 and r["planned_validation"] == 80
    for i in range(0,105,5):
        finals["API-Football", str(i)]["verified_at_utc"] = "2026-12-15T12:00:01Z"
    r = M.readiness(items, finals, D.FROM_DAY, NOW)
    assert r["fit_games"] < B.MIN_FIT and not r["qualified"]


def test_both_gates_must_pass_and_status_agrees_with_lock(monkeypatch):
    items, finals = batch()
    monkeypatch.setattr(live.V, "_results", lambda root: finals)
    monkeypatch.setattr(live.E, "grade_games", lambda *a, **kw: items)
    r = M.readiness(items, finals, D.FROM_DAY, NOW)
    locked = live._strength_shape_shadow(None, D.FROM_DAY, NOW, Q, Q)
    assert r["qualified"] and locked["status"] == "shadow_eligible"
    assert live.V.digest(locked["ratios"]) == r["ratios_sha256"]
    assert locked["training_games"] == r["training_games"]
    items[0]["record"]["evidence"]["core_evidence"] = False
    r = M.readiness(items, finals, D.FROM_DAY, NOW)
    locked = live._strength_shape_shadow(None, D.FROM_DAY, NOW, Q, Q)
    assert r["all_games_control"]["status"] == "shadow_eligible"
    assert not r["qualified"] and r["training_games"] == 199
    assert locked["status"] == r["status"] == "insufficient_history"
    assert B.primary_lines(Q, Q, locked, NOW) is None
    assert locked["paired_study"]["promotion_allowed"] is False


def test_passing_subgroup_cannot_bypass_failed_all_game_check():
    items, finals = batch()
    for i in range(201,601):
        entry, result = example(i, 17, "1-0")
        entry["record"]["evidence"]["core_evidence"] = False
        items.append(entry)
        finals.update(result)
    rows, ratios, meta = D.assess(items, finals, D.FROM_DAY, NOW)
    assert len(rows) == 200 and ratios is None
    assert meta["status"] == "all_games_control_failed" and "ratios" not in meta


def test_shadow_records_five_only_and_does_not_count_missing_as_losses():
    items, finals = batch(120)
    rows, ratios, meta = D.assess(items, finals, D.FROM_DAY, NOW)
    assert ratios is None
    assert D.study(rows[:99], Q, Q) is None
    original = Q.copy()
    arm = D.study(rows, Q, Q)
    assert np.array_equal(Q, original)
    assert len(set(map(tuple, arm["five"]))) == 5
    assert B.primary_lines(Q, Q, arm, NOW) is None
    assert B.exact_five(B.apply(Q, B.fit(rows)[0]), B.apply(Q, B.fit(rows)[0]))[1] == pytest.approx(arm["estimated_coverage"])
    tail = Q*.2
    tail[10,10] = .8
    assert D.study(rows, tail, Q) is None
    comparison = [(D.FROM_DAY,arm["five"][0],dict(hit=False,estimated_coverage=.1),arm),
                  ("2026-12-19",["1-2","2-1"],None,None)]
    report = B.paired_results(comparison, required_status="study_only")
    assert report["matched_days"] == report["challenger_only_hits"] == 1
    assert report["unavailable_days"] == 1 and report["promotion_allowed"] is False
    assert B.paired_results(comparison)["matched_days"] == 0


def test_study_at_freeze_keeps_official_five_and_is_paired_only_after_settlement(monkeypatch, tmp_path):
    import json

    items, finals = batch(120)
    monkeypatch.setattr(live.V, "_results", lambda root: finals)
    monkeypatch.setattr(live.E, "grade_games", lambda *a, **kw: items)
    monkeypatch.setattr(live, "_score_shape_shadow", lambda *a: {})
    cutoff = NOW + timedelta(hours=2)
    legs = [dict(provider="API-Football", fixture_id=str(i), home_team_id=str(i*2),
                 away_team_id=str(i*2+1), home_team=f"H{i}", away_team=f"A{i}",
                 kickoff_utc=(cutoff+timedelta(hours=1)).isoformat()) for i in (601,602)]
    models = [dict(matrix=Q, market=Q, row={"forecast": leg}) for leg in legs]
    lines = [dict(score1="0-0", score2=f"0-{i}", first_probability=.1,
                  second_probability=.1, joint_probability=.01) for i in range(5)]
    bet = {"lines":lines, "estimated_coverage":.05}
    base = dict(fixtures=legs, five=bet, ten=bet, v52={"selection_arms":{}}, official=True,
                official_frozen=True, sydney_date=D.FROM_DAY, decision_cutoff_utc=cutoff.isoformat())
    monkeypatch.setattr(live, "_body", lambda *a: deepcopy(base))
    body = live._freeze_pair_body(tmp_path,D.FROM_DAY,[(0,*models,[])],cutoff,{},60)
    assert body["five"] == bet and body["v525_primary"]["status"] == "fallback_v52"
    study = body["v52"]["selection_arms"][D.ARM]
    assert study["status"] == "study_only"
    rec = live.E._locked(body, cutoff, cutoff+timedelta(minutes=1))
    path = tmp_path / live.V.OUT_NAME / live.SET_DIR / f"{D.FROM_DAY}.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(rec))
    # Grade the test lock through the real settlement path.
    monkeypatch.setattr(live.E, "grade_games", lambda *a, **kw: [])
    later = cutoff + timedelta(hours=4)
    for i, (leg, score) in enumerate(zip(legs, study["five"][0])):
        h, a = map(int, score.split("-"))
        finals["API-Football",leg["fixture_id"]] = dict(
            **leg, status="FT", score_basis="regulation", home_goals=h, away_goals=a,
            verified_at_utc=later.isoformat())
        result = live.evaluate(tmp_path, now=later)
        assert result["double_eligible_paired"]["matched_days"] == i
    assert result["double_eligible_paired"]["challenger_hits"] == 1
    assert result["double_eligible_paired"]["promotion_allowed"] is False
    assert result["official_five"][0]["engine"] == "V52"
    assert json.loads(path.read_text()) == rec


def test_shadow_abstains_if_fewer_than_five_positive_lines():
    items, finals = batch(120)
    rows, _, _ = D.assess(items, finals, D.FROM_DAY, NOW)
    point = np.zeros_like(Q)
    point[0, 0] = 1.0
    assert D.study(rows, point, point) is None


def test_replay_does_not_create_results_or_read_the_sealed_period(tmp_path):
    from v52_double_replay import replay
    r = replay(tmp_path, NOW)
    assert not r["promotion_allowed"] and not r["same_pair_replay"]
    assert not list(tmp_path.iterdir())
    with pytest.raises(ValueError, match="outside_development_window"):
        replay(tmp_path, "2027-01-14T05:00:00Z")
