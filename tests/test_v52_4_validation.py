from datetime import datetime, timedelta, timezone
import math

import numpy as np
import pytest

import v52_2_model as C
import v52_4_validation as V


def test_daily_pairing_counts_abstention_and_bounds_only_pending_on_common_days():
    baseline = [
        {"day": "2026-12-01", "status": "verified", "hit": True, "coverage": 0.10},
        {"day": "2026-12-02", "status": "verified", "hit": False, "coverage": 0.10},
        {"day": "2026-12-03", "status": "pending"},
        {"day": "2026-12-04", "status": "void"},
    ]
    challenger = [
        {"day": "2026-12-01", "status": "abstained"},
        {"day": "2026-12-02", "status": "verified", "hit": True, "coverage": 0.12},
        {"day": "2026-12-03", "status": "verified", "hit": True, "coverage": 0.08},
        {"day": "2026-12-04", "status": "pending"},
    ]
    metrics = V.daily_metrics(challenger)
    assert metrics["eligible_days"] == 4
    assert metrics["issuance_rate"] == 0.75
    assert metrics["hit_rate_among_verified_issued"] == 1
    assert metrics["eligible_settled_or_abstained_hit_rate"] == pytest.approx(2 / 3)
    paired = V.compare_daily(baseline, challenger)
    assert paired["primary_daily_hit_difference"]["days"] == 2
    assert paired["primary_daily_hit_difference"]["challenger_minus_baseline"] == 0
    assert paired["pending_outcome_bounds"]["difference_range"] == pytest.approx([0, 1 / 3])
    assert paired["mutually_verified_issued_brier_difference"]["days"] == 1
    with pytest.raises(ValueError, match="duplicate Sydney day"):
        V.daily_metrics(challenger + challenger[:1])


def test_overflow_is_folded_loss_and_not_an_exact_draw():
    q = np.zeros((C.G, C.G))
    q[0, 0], q[2, 2], q[-1, -1] = 0.1, 0.2, 0.7
    stats = V.single_match_metrics([{"fixture_id": "f", "actual": (10, 11), "grid": q}])
    assert stats["folded_score_log_loss"] == pytest.approx(-math.log(0.7))
    assert stats["rankable_actuals"] == 0
    assert stats["exact_top1_accuracy"] == 0
    assert stats["score_events"]["exact_draw_under_10_each"]["expected"] == pytest.approx(0.3)
    assert stats["score_events"]["exact_draw_under_10_each"]["observed"] == 0
    assert stats["score_events"]["folded_overflow"]["observed"] == 1
    with pytest.raises(ValueError, match="sum to one"):
        V.single_match_metrics([{"fixture_id": "f", "actual": (10, 11), "grid": q * 0.999}])


def test_nested_selection_uses_only_inner_folds_with_settled_receipts():
    start = datetime(2026, 12, 1, 8, tzinfo=timezone.utc)
    matrix = np.full((C.G, C.G), 1 / C.G ** 2)
    rows = []
    for i in range(6):
        cutoff = start + timedelta(days=i)
        verified = cutoff + timedelta(hours=5) if i != 2 else start + timedelta(days=10)
        rows.append({"fid": str(i), "day": cutoff.date().isoformat(), "cutoff": cutoff, "issued": cutoff,
                     "verified": verified, "actual": (1, 0), "v52": matrix, "core": False})
    rows.append(dict(rows[-1], day=V.HOLDOUT_START, fid="sealed"))
    result = V.nested_calibration(rows, minimum_training=1, inner_days=2)
    assert result["input_matches"] == 6
    assert result["outer_folds"][0]["day"] == "2026-12-05"
    assert result["outer_folds"][0]["training_matches"] == 3
    assert result["metrics"]["common_matches"] == 2


def test_power_multiple_comparison_and_calendar_block_assumptions():
    assert V.paired_power(gain=0.04, discordance=0.15, dependence_inflation=1.5) == 1101
    assert V.holm_adjust({"a": 0.02, "b": 0.03, "c": 0.01}) == pytest.approx(
        {"a": 0.04, "b": 0.04, "c": 0.03}
    )
    first = datetime(2026, 9, 1, tzinfo=timezone.utc).date()
    values = {(first + timedelta(days=day)).isoformat(): 0.125 for day in range(57) if day % 5}
    assert V.calendar_block_interval(values) == [0.125, 0.125]
    assert V.calendar_block_interval(dict(list(values.items())[:2])) is None


def test_replay_does_not_score_unverified_fixture_slates():
    decision = {"day": "2026-12-01", "status": "ideal_clock_choice", "coverage": 0.1}
    grade = {"status": "verified", "hit": True, "actual_joint_probability": 0.03}
    assert V.replay_metric_row(decision, grade)["status"] == "unavailable"
    row = V.replay_metric_row(dict(decision, completeness="verified_eligible_slate"), grade)
    assert V.daily_metrics([row])["mean_exact_joint_score_log_loss_available"] == pytest.approx(-math.log(0.03))
