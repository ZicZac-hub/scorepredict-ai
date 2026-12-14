from datetime import datetime, timezone

import numpy as np
import pytest
from scipy.stats import poisson

from v52_4_history import folded_poisson, result_received_at, wdl_bounds
from v52_4_research import _corrected_cohort
from v52_3_intelligence import opponent_adjusted


def test_folded_poisson_preserves_survival_mass_and_dixon_coles_only_changes_low_scores():
    normal = folded_poisson(3.4, 2.5)
    corrected = folded_poisson(3.4, 2.5, rho=-0.1)
    assert normal[10].sum() == pytest.approx(poisson.sf(9, 3.4))
    assert normal[:, 10].sum() == pytest.approx(poisson.sf(9, 2.5))
    assert corrected[10, 10] == pytest.approx(normal[10, 10])
    assert corrected[1, 1] > normal[1, 1]
    assert corrected.sum() == pytest.approx(1.0)


def test_double_overflow_never_becomes_a_draw():
    grid = np.zeros((11, 11))
    grid[10, 0], grid[0, 0], grid[0, 10], grid[10, 10] = .3, .1, .4, .2
    bounds = wdl_bounds(grid)
    assert bounds["home"] == pytest.approx((.3, .5))
    assert bounds["draw"] == pytest.approx((.1, .3))
    assert bounds["away"] == pytest.approx((.4, .6))


def test_corrected_final_cannot_enter_training_until_correction_is_received():
    row = {"fid": "42"}
    key = ("API-Football", "42")
    result = {"verified_at_utc": "2026-12-11T12:00:00Z", "corrected_at_utc": "2026-12-13T12:00:00Z"}
    earlier = datetime(2026, 12, 12, tzinfo=timezone.utc)
    later = datetime(2026, 12, 14, tzinfo=timezone.utc)
    assert _corrected_cohort([row], {key: result}, earlier) == ([], {})
    rows, finals = _corrected_cohort([row], {key: result}, later)
    assert rows[0]["verified"] == result_received_at(result)
    assert finals[key]["verified_at_utc"] == "2026-12-13T12:00:00+00:00"


def test_locally_received_finished_history_requires_explicit_regulation_basis():
    cutoff = "2026-12-12T00:00:00Z"
    match = {"fixture_id": "42", "home": "1", "away": "2", "home_goals": 2, "away_goals": 1,
             "kickoff": "2026-12-11T15:00:00Z", "verified_at": "2026-12-11T19:00:00Z",
             "provider": "API-Football", "status": "FINISHED"}
    with pytest.raises(ValueError, match="no eligible history"):
        opponent_adjusted([match], cutoff)
    match["score_basis"] = "regulation"
    assert opponent_adjusted([match], cutoff)["games"] == 1


@pytest.mark.parametrize("bad_prior", [None, [], [[float("nan")]], "malformed",
                                      np.zeros((11, 11)).tolist()])
def test_invalid_market_prior_does_not_drop_results_only_fixture(tmp_path, monkeypatch, bad_prior):
    import v52_4_history as history

    fixture = {"fixture_id": "42", "home_team_id": "1", "away_team_id": "2",
               "league_id": "3", "kickoff_utc": "2025-02-02T12:00:00Z"}
    final = {**fixture, "verified_at_utc": "2025-02-02T15:00:00Z",
             "provider": "API-Football", "score_basis": "regulation",
             "status": "FT", "home_goals": 2, "away_goals": 1}
    record = {"fixture": fixture, "sydney_date": "2025-02-02",
              "cutoff_utc": "2025-02-01T12:00:00Z", "market_grid": bad_prior}
    model = {"attack": {"1": 0.1, "2": 0.2},
             "defence_weakness": {"1": 0.1, "2": 0.2}, "games": 1}
    games = [{"evidence_class": "test"}]

    class Challenger:
        def fit(self, league, cutoff):
            return model, games

    monkeypatch.setattr(history.v523, "rates", lambda *args: (1.5, 1.0))
    monkeypatch.setattr(history, "_baseline_rates", lambda *args: (1.4, 1.1))
    monkeypatch.setattr(history, "_profile", lambda *args: {})
    calls = []

    def market(*args):
        calls.append(args)
        return {"status": "legacy_archive_diagnostic"}

    monkeypatch.setattr(history, "archive_market", market)
    now = datetime(2025, 2, 3, tzinfo=timezone.utc)
    finals = {("API-Football", "42"): final}
    invalid = history.evaluate(tmp_path, now, [record], finals, challenger=Challenger())
    assert invalid["counts"]["invalid_frozen_market_prior"] == 1
    assert invalid["matched_games"] == 1
    assert invalid["market_examples"] == []
    assert not calls

    record["market_grid"] = np.full((11, 11), 1 / 121).tolist()
    original_cutoff = record["cutoff_utc"]
    for malformed in (None, "not-a-timestamp", "2025-02-01T12:00:00"):
        record["cutoff_utc"] = malformed
        bad_time = history.evaluate(tmp_path, now, [record], finals, challenger=Challenger())
        assert bad_time["counts"]["invalid_frozen_market_cutoff"] == 1
        assert bad_time["matched_games"] == 1
        assert not calls
    record["cutoff_utc"] = original_cutoff
    valid = history.evaluate(tmp_path, now, [record], finals, challenger=Challenger())
    assert len(calls) == 1
    assert valid["matched_games"] == invalid["matched_games"]
    assert valid["mean_folded_log_loss"] == invalid["mean_folded_log_loss"]
    assert valid["score_family_calibration_counts"] == invalid["score_family_calibration_counts"]
