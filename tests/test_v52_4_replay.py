from datetime import timedelta
import json

import numpy as np
import pytest

import v47_pro_five as V
import v52_2_model as C
import v52_4_replay as R
from v52_3_intelligence import day_window, utc


def _point(h, a):
    grid = np.zeros((C.G, C.G))
    grid[h, a] = 1
    return grid


def _row(fid, kickoff, grid, *, captured=None):
    kickoff = utc(kickoff)
    return {"forecast": {"fixture_id": fid, "home_team_id": fid + "1", "away_team_id": fid + "2",
                         "home_team": fid + " home", "away_team": fid + " away", "competition": "PL",
                         "kickoff_utc": kickoff.isoformat(),
                         "captured_at_utc": utc(captured or kickoff - timedelta(hours=2)).isoformat()},
            "grid": grid}


class _Slates:
    def __init__(self, day, rows):
        self.day, self.rows = day, rows

    def rows_at(self, at):
        return {"big": {self.day: self.rows}}

    def model(self, row, at):
        return {"core_evidence": True, "matrix": row["grid"]}


def _decision(tmp_path):
    day = "2026-12-11"
    rows = [
        _row("a", "2026-12-10T15:00:00Z", _point(1, 0)),
        _row("b", "2026-12-10T16:00:00Z", _point(0, 1)),
    ]
    now = utc("2026-12-13T06:00:00Z")
    expected = {utc("2026-12-10T14:00:00Z"): ["a", "b"], utc("2026-12-10T15:00:00Z"): ["b"]}
    return R.replay_day(tmp_path, day, now, source=_Slates(day, rows), expected_at=expected), now


def test_exact_five_preserves_tail_and_matches_exhaustive():
    rng = np.random.default_rng(524)
    for a, b in [(_point(1, 1), _point(0, 1)), (np.ones((C.G, C.G)), np.ones((C.G, C.G))),
                 (rng.random((C.G, C.G)), rng.random((C.G, C.G)))]:
        j = C.joint(a, b)
        lines = R.select_five(j)
        assert lines == C.top_five(j)
        assert len({(a, b) for a, b, _ in lines}) == 5
        assert all(max(*C.parse(a), *C.parse(b)) < C.G - 1 for a, b, _ in lines)
        assert np.isclose(j.sum(), 1)
    assert R.select_five(C.joint(np.ones((C.G, C.G)), np.ones((C.G, C.G))))[-1][:2] == ("0-0", "0-4")
    assert sum(p for _, _, p in R.select_five(j)) < j.sum()


@pytest.mark.parametrize(("day", "hours"), [("2026-10-04", 23), ("2026-04-05", 25)])
def test_civil_day_near_midnight(tmp_path, day, hours):
    start, end = day_window(day)
    first, last = R.lock_window(day)
    assert (last - first) == timedelta(hours=hours)
    assert R.window_parity(day)["production_end_delta_minutes"] == 0
    assert R.window_parity(day)["same_window"]
    # Last two fixtures before midnight are eligible on this day only.
    rows = [_row("a", end - timedelta(minutes=2), _point(0, 0)),
            _row("b", end - timedelta(minutes=1), _point(1, 1)),
            _row("c", end, _point(2, 0))]
    expected = {last - timedelta(minutes=2): ["a", "b"], last - timedelta(minutes=1): ["b"]}
    decision = R.replay_day(tmp_path, day, end, source=_Slates(day, rows), expected_at=expected)
    assert decision["fixture_ids"] == ["a", "b"]
    assert decision["completeness"] == "verified_eligible_slate"
    assert utc(decision["cutoff"]) == last - timedelta(minutes=2)
    assert start - R.LEAD == first


def test_daily_clock_waits_for_highest_coverage_at_its_due_cutoff(tmp_path):
    day = "2026-12-11"
    kickoff = utc("2026-12-10T16:00:00Z")
    rows = [
        _row("a", kickoff, np.ones((C.G, C.G))),
        _row("b", kickoff + timedelta(hours=1), _point(1, 0)),
        _row("c", kickoff + timedelta(hours=2), _point(0, 1), captured=kickoff - timedelta(hours=2)),
    ]
    result = R.replay_day(tmp_path, day, kickoff + timedelta(days=1), source=_Slates(day, rows))
    assert result["fixture_ids"] == ["b", "c"]
    assert result["eligible_pairs"] == 1
    assert result["completeness"] == "archive_coverage_unverified"
    assert [len(a["eligible_fixtures"]) for a in result["instants"]] == [3, 2]
    expected = {kickoff - R.LEAD: ["a", "b"], kickoff: ["b", "c"]}
    result = R.replay_day(tmp_path, day, kickoff + timedelta(days=1),
                          source=_Slates(day, rows), expected_at=expected)
    assert result["completeness"] == "eligible_slate_mismatch"


def test_uncertain_folded_tail_abstains_without_reporting_combinations(tmp_path):
    day = "2026-12-11"
    kickoff = utc("2026-12-10T16:00:00Z")
    unresolvable = 0.2 * _point(0, 0) + 0.8 * _point(10, 0)
    rows = [_row("a", kickoff, unresolvable), _row("b", kickoff, _point(1, 0))]
    result = R.replay_day(tmp_path, day, kickoff + timedelta(days=1), source=_Slates(day, rows))
    assert result["status"] == "indeterminate_folded_tail"
    assert "five" not in result
    assert R.freeze_day(tmp_path, result).is_file()


def test_point_in_time_and_holdout_gates(tmp_path):
    day = "2026-12-11"
    kickoff = utc("2026-12-10T16:00:00Z")
    rows = [_row("a", kickoff, _point(0, 0), captured=kickoff - timedelta(minutes=59))]
    with pytest.raises(ValueError, match="forecast captured after"):
        R.replay_day(tmp_path, day, kickoff + timedelta(days=1), source=_Slates(day, rows))
    with pytest.raises(ValueError, match="sealed"):
        R.replay_day(tmp_path, "2027-04-04", kickoff)
    invalid_joint = C.joint(_point(3, 3), _point(2, 2))
    rows = [_row("a", kickoff, _point(0, 0)), _row("b", kickoff, _point(1, 0))]
    with pytest.raises(ValueError, match="preserve"):
        R.replay_day(tmp_path, day, kickoff + timedelta(days=1), source=_Slates(day, rows),
                     joint_for=lambda a, b: invalid_joint)


@pytest.mark.parametrize("status", ["FT", "AET", "PEN"])
def test_regulation_settlement_and_separate_corrections(tmp_path, status):
    decision, now = _decision(tmp_path)
    finals = {}
    for leg, (h, a) in zip(decision["fixtures"], [(1, 0), (0, 1)]):
        finals["API-Football", leg["fixture_id"]] = {
            **leg, "provider": "API-Football", "status": status, "score_basis": "regulation",
            "home_goals": h, "away_goals": a, "verified_at_utc": "2026-12-10T19:00:00Z",
        }
    assert R.grade_day(tmp_path, decision, now, finals)["hit"]
    leg = finals["API-Football", "a"]
    leg["home_goals"] = 5
    leg["corrected_at_utc"] = "2026-12-12T00:00:00Z"
    assert R.grade_day(tmp_path, decision, utc("2026-12-11T00:00:00Z"), finals)["status"] == "pending"
    grade = R.grade_day(tmp_path, decision, now, finals)
    assert grade["status"] == "verified"
    assert grade["actual"] == ["5-0", "0-1"]
    assert grade["hit"] is False
    assert grade["joint_rank"] is not None
    leg["score_basis"] = "including_extra_time"
    assert R.grade_day(tmp_path, decision, now, finals)["status"] == "pending"


@pytest.mark.parametrize("status", ["PST", "CANC", "ABD"])
def test_provider_void(tmp_path, status):
    decision, now = _decision(tmp_path)
    path = tmp_path / V.OUT_NAME / "void" / "a.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"provider": "API-Football", "fixture_id": "a", "status": status,
                                "recorded_at_utc": "2026-12-10T15:00:00Z",
                                "original_kickoff_utc": "2026-12-10T15:00:00Z"}))
    assert R.grade_day(tmp_path, decision, now, {})["status"] == "void"


def test_reschedule_void_and_freeze_write_once(tmp_path):
    decision, now = _decision(tmp_path)
    leg = decision["fixtures"][0]
    finals = {("API-Football", "a"): {
        **leg, "provider": "API-Football", "status": "FT", "score_basis": "regulation",
        "home_goals": 1, "away_goals": 0, "kickoff_utc": "2026-12-10T15:31:00Z",
        "verified_at_utc": "2026-12-10T19:00:00Z",
    }}
    assert R.grade_day(tmp_path, decision, now, finals)["states"][0]["reason"] == "rescheduled"
    path = R.freeze_day(tmp_path, decision)
    before = path.read_bytes()
    assert R.grade_day(tmp_path, json.loads(before), now, {})["status"] == "pending"
    assert R.freeze_day(tmp_path, decision) == path
    with pytest.raises(FileExistsError):
        R.freeze_day(tmp_path, dict(decision, status="no_eligible_pair"))
    assert path.read_bytes() == before


@pytest.mark.parametrize(("field", "value"), [
    ("coverage", 0.2),
    ("coverage", float("nan")),
    ("unselected_mass", 0.5),
    ("folded_outcome_upper_bound", 0.5),
    ("exact_top_five_certified", False),
])
def test_freeze_rejects_inconsistent_probability_metadata(tmp_path, field, value):
    decision, _ = _decision(tmp_path)
    modified = dict(decision, **{field: value})
    with pytest.raises(ValueError, match="research decision"):
        R.freeze_day(tmp_path, modified)
    assert not (tmp_path / "v52_4_research_runs").exists()
    assert R.freeze_day(tmp_path, decision).is_file()
