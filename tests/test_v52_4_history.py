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
