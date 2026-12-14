from datetime import datetime, timedelta, timezone

import numpy as np
import pytest

from v52_5_strength import (
    CONFIGS,
    LEAGUE_ONLY,
    DynamicStrength,
    StrengthFixture,
    StrengthForecast,
    StrengthResult,
    TeamStrength,
    replay,
)


ORIGIN = datetime(2025, 1, 1, tzinfo=timezone.utc)
LOCK_LEAD = timedelta(hours=1)


def fixture(fid, day, home="home", away="away", league="league"):
    return StrengthFixture(fid, ORIGIN + timedelta(days=day), home, away, league)


def settled(game, home, away, receipt=None):
    return StrengthResult(game, home, away, receipt or game.kickoff + timedelta(hours=3))


def forecast(model, game):
    return model.predict(game, game.kickoff - LOCK_LEAD)


def test_attack_and_defensive_weakness_track_opponent_adjusted_scores():
    model = DynamicStrength()
    for day in range(1, 20):
        other = f"other-{day}"
        if day % 2:
            model.observe(settled(fixture(f"s{day}", 2 * day, "strong", other), 4, 0))
            model.observe(settled(fixture(f"w{day}", 2 * day + 1, other, "weak"), 3, 0))
        else:
            model.observe(settled(fixture(f"s{day}", 2 * day, other, "strong"), 0, 4))
            model.observe(settled(fixture(f"w{day}", 2 * day + 1, "weak", other), 0, 3))

    at_home = forecast(model, fixture("future-home", 45, "strong", "weak"))
    away = forecast(model, fixture("future-away", 45, "weak", "strong"))
    assert at_home.home_strength.log_attack > 0
    assert at_home.home_strength.log_defensive_weakness < 0
    assert at_home.away_strength.log_attack < 0
    assert at_home.away_strength.log_defensive_weakness > 0
    assert at_home.home_rate > 2 * at_home.away_rate
    assert away.away_rate > 2 * away.home_rate
    assert at_home.probability((4, 0)) > at_home.probability((0, 4))
    assert away.probability((0, 4)) > away.probability((4, 0))


def test_identical_score_updates_attack_more_against_stronger_defence():
    model = DynamicStrength()
    for day in range(1, 20):
        for team, conceded in (("good-defence", 0), ("weak-defence", 4)):
            game = fixture(f"{team}-{day}", day, f"opposition-{day}", team)
            if team == "good-defence":
                strong = settled(game, conceded, 1)
            else:
                model.observe_batch([strong, settled(game, conceded, 1)])
    model.observe_batch([
        settled(fixture("hard", 21, "hard-scorer", "good-defence"), 4, 0),
        settled(fixture("easy", 21, "easy-scorer", "weak-defence"), 4, 0),
    ])
    hard = forecast(model, fixture("hard-future", 22, "hard-scorer", "other"))
    easy = forecast(model, fixture("easy-future", 22, "easy-scorer", "other"))
    assert hard.home_strength.log_attack > max(0, easy.home_strength.log_attack)


def test_lapsed_team_rating_decays_without_fabricated_results():
    model = DynamicStrength(CONFIGS["fast"])
    model.observe(settled(fixture("warm-up", 0), 4, 0))
    recent = forecast(model, fixture("recent", 2))
    old = forecast(model, fixture("old", 92))
    assert old.home_strength.log_attack == pytest.approx(recent.home_strength.log_attack * 0.5)
    assert old.home_strength.effective_games == pytest.approx(recent.home_strength.effective_games * 0.5)
    assert old.results_used == recent.results_used == 1


def test_home_away_poisson_baseline_tracks_league_without_team_identity():
    model = DynamicStrength(LEAGUE_ONLY)
    for day in range(1, 30):
        model.observe(settled(fixture(f"l{day}", day, "home", "away", league="low"), 0, 1))
    low = forecast(model, fixture("low", 31, "a", "b", "low"))
    high = forecast(model, fixture("other", 31, "a", "b", "unseen"))
    reverse = forecast(model, fixture("reverse", 31, "away", "home", "low"))
    assert low.home_rate < high.home_rate
    assert low.home_rate == reverse.home_rate
    assert low.away_rate == reverse.away_rate
    assert low.probability((0, 0)) > low.probability((4, 0))
    assert low.probability((1, 1)) > low.probability((4, 0))


def test_grid_carries_open_tail_and_actual_scores_keep_exact_probabilities():
    model = DynamicStrength()
    for day in range(1, 16):
        model.observe(settled(fixture(day, day), 30, 30))
    predicted = forecast(model, fixture("tail", 20))
    grid = predicted.grid()
    assert max(predicted.home_rate, predicted.away_rate) <= 15
    assert np.isfinite(grid).all()
    assert grid.sum() == pytest.approx(1.0)
    assert grid[10, 10] > predicted.probability((10, 10)) > 0
    assert predicted.probability((11, 10)) > 0
    assert grid[4, 2] == pytest.approx(predicted.probability((4, 2)))


@pytest.mark.parametrize(
    ("home_rate", "away_rate", "mode"),
    [
        (0.30, 0.25, (0, 0)),
        (1.30, 1.25, (1, 1)),
        (1.45, 0.25, (1, 0)),
        (2.25, 0.80, (2, 0)),
        (3.25, 0.80, (3, 0)),
        (4.25, 0.80, (4, 0)),
        (0.80, 3.25, (0, 3)),
        (2.25, 3.25, (2, 3)),
    ],
)
def test_score_modes_follow_goal_rates(home_rate, away_rate, mode):
    neutral = TeamStrength()
    predicted = StrengthForecast(home_rate, away_rate, neutral, neutral, home_rate, away_rate, ORIGIN, None, 0, 0)
    grid = predicted.grid()
    assert np.unravel_index(grid.argmax(), grid.shape) == mode
    assert grid[mode] == pytest.approx(predicted.probability(mode))


def test_replay_does_not_use_result_receipts_at_or_after_cutoff():
    game = fixture("previous", 1)
    receipt = game.kickoff + timedelta(hours=10)
    result = settled(game, 3, 0, receipt)
    early, late = fixture("early", 2), fixture("late", 3)
    predictions = replay([(late, receipt + timedelta(seconds=1)), (early, receipt)], [result])
    assert predictions["early"].results_used == 0
    assert predictions["late"].results_used == 1
    assert predictions["late"].latest_result_receipt == receipt


def test_backfill_requires_explicit_results_only_replay():
    game = fixture("previous", 1)
    result = StrengthResult(game, 3, 0)
    cutoff = game.kickoff + timedelta(hours=4)
    early, late = fixture("early", 2), fixture("late", 3)
    targets = [(early, cutoff), (late, cutoff + timedelta(seconds=1))]
    with pytest.raises(ValueError, match="receipt timestamp"):
        replay(targets, [result])
    predictions = replay(targets, [result], results_only=True)
    assert predictions["early"].results_used == 0
    assert predictions["late"].backfilled_results_used == 1


def test_replay_deduplicates_results_and_rejects_conflicting_scores():
    game = fixture("previous", 1)
    result = settled(game, 3, 0)
    target = fixture("next", 2)
    targets = [(target, target.kickoff - LOCK_LEAD)]
    assert replay(targets, [result, result])["next"].results_used == 1
    with pytest.raises(ValueError, match="Conflicting verified results"):
        replay(targets, [result, settled(game, 2, 0)])
    with pytest.raises(ValueError, match="Duplicate prediction target"):
        replay(targets * 2, [result])


def test_simultaneous_receipts_use_pre_batch_state():
    model, other = DynamicStrength(), DynamicStrength()
    first = settled(fixture("first", 1, "a", "b"), 5, 0)
    second = settled(fixture("second", 1, "a", "c"), 0, 5)
    model.observe_batch([first, second])
    other.observe_batch([second, first])
    next_game = fixture("next", 2, "a", "b")
    assert forecast(model, next_game) == forecast(other, next_game)
    with pytest.raises(ValueError, match="ties batched"):
        model.observe(settled(fixture("third", 1, "b", "c"), 0, 5))


def test_result_and_fixture_validation():
    game = fixture("previous", 1)
    with pytest.raises(ValueError, match="distinct"):
        fixture("bad", 1, "same", "same")
    with pytest.raises(ValueError, match="timezone-aware"):
        StrengthFixture("bad", "2026-01-01", "a", "b", "league")
    with pytest.raises(ValueError, match="nonnegative"):
        StrengthResult(game, -1, 3)
    with pytest.raises(ValueError, match="after kickoff"):
        StrengthResult(game, 3, 1, game.kickoff)
    with pytest.raises(ValueError, match="precede kickoff"):
        DynamicStrength().predict(game, game.kickoff)
