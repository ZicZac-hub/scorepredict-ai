from datetime import datetime, timedelta, timezone

import pytest

import v45_market_weight_replay as replay


def test_market_weight_uses_only_finals_known_before_holdout(tmp_path, monkeypatch):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    clock = start + timedelta(days=5)
    captures = []
    finals = {}
    for i in range(4):
        decision = start + timedelta(days=i)
        base = [[0.] * 5 for _ in range(5)]
        market = [[0.] * 5 for _ in range(5)]
        base[0][:2], market[0][:2] = [.9, .1], [.1, .9]
        control = {"provider": "test", "fixture_id": str(i), "home_team_id": "1",
                   "away_team_id": "2", "kickoff_utc": (decision + timedelta(hours=1)).isoformat(),
                   "captured_at_utc": decision.isoformat(), "score_matrix": base}
        captures.append((control, dict(control, score_matrix=market)))
        finals[("test", str(i))] = dict(
            control, evidence_version=2, score_basis="regulation", status="FT",
            home_goals=0, away_goals=int(i == 0),
            verified_at_utc=(decision + timedelta(hours=4, days=int(i == 1) * 2)).isoformat(),
        )
    monkeypatch.setattr(replay, "TRAIN_CAPTURES", 2)
    monkeypatch.setattr(replay, "HOLDOUT_CAPTURES", 2)
    monkeypatch.setattr(replay, "MIN_TRAIN_FINALS", 1)
    monkeypatch.setattr(replay, "MIN_HOLDOUT_FINALS", 2)
    monkeypatch.setattr(replay, "match_archive", lambda *args: (captures, {}, {}))
    monkeypatch.setattr(replay, "index_verified_results", lambda *args: (finals, set(), {}))

    report = replay.evaluate(root=tmp_path, clock=clock)
    assert report["status"] == "retrospective_holdout"
    assert report["training_fixtures"] == 1
    assert report["holdout_fixtures"] == 2
    assert report["market_weight"] == 1.
    scores = report["comparison"]
    assert scores["learned_blend"] == pytest.approx(scores["v9_market"])
    assert scores["learned_blend"]["exact_log_loss"] > scores["v8_control"]["exact_log_loss"]
    assert report["automatic_promotion"] is False


def test_paired_diagnostics_weight_matchdays_not_fixture_counts():
    import numpy as np
    base = np.zeros((5, 5))
    priced = np.zeros((5, 5))
    base[0, :2] = [.9, .1]
    priced[0, :2] = [.1, .9]
    # Three favorable fixtures on one day, one unfavorable on another:
    # equal-day mean is zero even though fixture-weighted mean is negative.
    rows = [(base, priced, (0, 1), "2026-01-01")] * 3
    rows += [(base, priced, (0, 0), "2026-01-02")]
    result = replay.paired_day_diagnostics(rows, 1.)
    assert result["holdout_sydney_days"] == 2
    assert result["holdout_fixtures"] == 4
    assert result["equal_day_mean_log_loss_delta"] == pytest.approx(0.)
    assert result["days_lower_loss"] == 1
    assert result["days_higher_loss"] == 1
    assert result["descriptive_normal_95_interval"] is None
    assert result["day_clusters_not_proven_independent"] is True


def test_paired_diagnostics_zero_weight_and_interval_threshold():
    import numpy as np
    base = np.zeros((5, 5))
    priced = np.zeros((5, 5))
    base[0, :2] = [.9, .1]
    priced[0, :2] = [.1, .9]
    rows = [(base, priced, (0, 1), str(i)) for i in range(10)]
    result = replay.paired_day_diagnostics(rows, 0.)
    assert result["days_tied"] == 10
    assert result["descriptive_normal_95_interval"] == [0., 0.]
    assert replay.paired_day_diagnostics([], 1.)["equal_day_mean_log_loss_delta"] is None
