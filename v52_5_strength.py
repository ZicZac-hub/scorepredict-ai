"""Results-only score-driven attack and defence challenger for V52.5.

Each observed score updates the scorer's attack and the opponent's defensive
weakness against their previous goal-rate estimate. The competition and venue
baselines are learned from earlier available results. Decaying each team's
state between observations gives sparse and promoted teams a conservative
starting point without treating missing results as scoreless matches.

An authenticated replay requires the receipt time of every result it uses.
A separate results-only mode accepts backfilled scores with a conservative
kickoff-plus-four-hours proxy. That proxy is unsuitable for reconstructing
what a production collector had actually received.
"""
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from itertools import groupby
import math

import numpy as np

_BACKFILLED_RESULT_LAG = timedelta(hours=4)
_HISTORY_SPAN = timedelta(days=5 * 366)
_MIN_RATE = 0.05
_MAX_RATE = 15.0


def _utc(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("Expected a timezone-aware kickoff, cutoff or receipt timestamp")
    return value.astimezone(timezone.utc)


def _identity(value):
    if value is None or isinstance(value, bool) or not str(value).strip():
        raise ValueError("Fixture and team identifiers must be present")
    return str(value).strip()


@dataclass(frozen=True)
class StrengthFixture:
    fixture_id: str
    kickoff: datetime
    home_id: str
    away_id: str
    league_id: str | None

    def __post_init__(self):
        for field in ("fixture_id", "home_id", "away_id"):
            object.__setattr__(self, field, _identity(getattr(self, field)))
        object.__setattr__(self, "kickoff", _utc(self.kickoff))
        if self.league_id is not None:
            object.__setattr__(self, "league_id", _identity(self.league_id))
        if self.home_id == self.away_id:
            raise ValueError("A fixture must have two distinct teams")


@dataclass(frozen=True)
class StrengthResult:
    """A verified regulation-time score, with receipt time when authenticated."""

    fixture: StrengthFixture
    home_goals: int
    away_goals: int
    available_at: datetime | None = None

    def __post_init__(self):
        if any(type(value) is not int or value < 0 for value in (self.home_goals, self.away_goals)):
            raise ValueError("A regulation-time score requires two nonnegative integers")
        if self.available_at is not None:
            receipt = _utc(self.available_at)
            if receipt <= self.fixture.kickoff:
                raise ValueError("A settled result must be received after kickoff")
            object.__setattr__(self, "available_at", receipt)

    def effective_receipt(self, results_only):
        if self.available_at is not None:
            return self.available_at
        if not results_only:
            raise ValueError("An authenticated replay requires a result receipt timestamp")
        return self.fixture.kickoff + _BACKFILLED_RESULT_LAG


@dataclass(frozen=True)
class StrengthConfig:
    half_life_days: float = 240.0
    learning_rate: float = 0.12
    venue_learning_rate: float = 0.0
    regularization_games: float = 25.0

    def __post_init__(self):
        if not math.isfinite(self.half_life_days) or self.half_life_days <= 0:
            raise ValueError("The half-life must be finite and positive")
        if not math.isfinite(self.regularization_games) or self.regularization_games <= 0:
            raise ValueError("The regularization must be finite and positive")
        if not all(0.0 <= rate <= 0.5 for rate in (self.learning_rate, self.venue_learning_rate)):
            raise ValueError("Learning rates must be in [0, 0.5]")


# Hypotheses for chronological validation. The default config is not a fitted model.
LEAGUE_ONLY = StrengthConfig(learning_rate=0.0)
CONFIGS = {
    "slow": StrengthConfig(540.0, 0.09, regularization_games=40.0),
    "medium": StrengthConfig(240.0, 0.12),
    "fast": StrengthConfig(90.0, 0.16, regularization_games=15.0),
    "venue": StrengthConfig(240.0, 0.12, 0.04),
}


@dataclass(frozen=True)
class TeamStrength:
    log_attack: float = 0.0
    log_defensive_weakness: float = 0.0
    effective_games: float = 0.0


@dataclass(frozen=True)
class StrengthForecast:
    home_rate: float
    away_rate: float
    home_strength: TeamStrength
    away_strength: TeamStrength
    league_home_rate: float
    league_away_rate: float
    cutoff: datetime
    latest_result_receipt: datetime | None
    results_used: int
    backfilled_results_used: int

    def probability(self, score):
        """Analytic probability of an exact score, including scores beyond the grid."""
        home, away = score
        if any(type(value) is not int or value < 0 for value in (home, away)):
            raise ValueError("An exact score requires two nonnegative integers")
        log_probability = (
            home * math.log(self.home_rate) - self.home_rate - math.lgamma(home + 1)
            + away * math.log(self.away_rate) - self.away_rate - math.lgamma(away + 1)
        )
        return math.exp(log_probability)

    def grid(self, size=11):
        """Compatibility grid with the last row and column representing open tails."""
        if type(size) is not int or size < 2:
            raise ValueError("The grid needs at least one exact cell and a tail")
        home = _poisson_with_tail(self.home_rate, size)
        away = _poisson_with_tail(self.away_rate, size)
        return np.outer(home, away)


def _poisson_with_tail(rate, size):
    values = [math.exp(-rate)]
    for goals in range(1, size - 1):
        values.append(values[-1] * rate / goals)
    values.append(max(0.0, 1.0 - math.fsum(values)))
    return values


@dataclass(frozen=True)
class _ScoringTotals:
    home_goals: int = 0
    away_goals: int = 0
    games: int = 0

    def add(self, result):
        return _ScoringTotals(
            self.home_goals + result.home_goals, self.away_goals + result.away_goals, self.games + 1,
        )

    def rates(self, prior, prior_games):
        denominator = self.games + prior_games
        return (
            (self.home_goals + prior[0] * prior_games) / denominator,
            (self.away_goals + prior[1] * prior_games) / denominator,
        )


@dataclass(frozen=True)
class _TeamState:
    strength: TeamStrength
    updated_at: datetime

    def at(self, when, half_life):
        days = (when - self.updated_at).total_seconds() / 86400
        discount = math.exp2(-days / half_life)
        return TeamStrength(
            self.strength.log_attack * discount,
            self.strength.log_defensive_weakness * discount,
            self.strength.effective_games * discount,
        )


class DynamicStrength:
    """Streaming generalized autoregressive score model with two states per team."""

    def __init__(self, config=StrengthConfig()):
        self.config = config
        self._teams = {}
        self._venue = {}
        self._leagues = {}
        self._global = _ScoringTotals()
        self._observed = {}
        self.latest_result_receipt = None
        self.backfilled_results = 0

    def _team(self, team, when):
        state = self._teams.get(team)
        return state.at(when, self.config.half_life_days) if state is not None else TeamStrength()

    def _at_venue(self, team, home, when):
        state = self._venue.get((team, home))
        return state.at(when, self.config.half_life_days) if state is not None else TeamStrength()

    def _league_rates(self, fixture):
        global_rates = self._global.rates((1.45, 1.15), 50.0)
        totals = self._leagues.get(fixture.league_id)
        return totals.rates(global_rates, 35.0) if totals is not None else global_rates

    def _forecast(self, fixture, cutoff):
        home = self._team(fixture.home_id, cutoff)
        away = self._team(fixture.away_id, cutoff)
        home_venue = self._at_venue(fixture.home_id, True, cutoff)
        away_venue = self._at_venue(fixture.away_id, False, cutoff)
        baseline_home, baseline_away = self._league_rates(fixture)
        home_rate = baseline_home * math.exp(
            home.log_attack + away.log_defensive_weakness
            + home_venue.log_attack + away_venue.log_defensive_weakness
        )
        away_rate = baseline_away * math.exp(
            away.log_attack + home.log_defensive_weakness
            + away_venue.log_attack + home_venue.log_defensive_weakness
        )
        return StrengthForecast(
            min(_MAX_RATE, max(_MIN_RATE, home_rate)), min(_MAX_RATE, max(_MIN_RATE, away_rate)),
            home, away, baseline_home, baseline_away, cutoff, self.latest_result_receipt,
            len(self._observed), self.backfilled_results,
        )

    def predict(self, fixture, cutoff):
        cutoff = _utc(cutoff)
        if cutoff >= fixture.kickoff:
            raise ValueError("A prediction cutoff must precede kickoff")
        if self.latest_result_receipt is not None and self.latest_result_receipt >= cutoff:
            raise ValueError("The model already contains a result received at or after the cutoff")
        if fixture.fixture_id in self._observed:
            raise ValueError("The model already contains this fixture's result")
        return self._forecast(fixture, cutoff)

    def _update(self, states, key, prior, when, residuals, rate):
        n = len(residuals)
        attacks, defences = zip(*residuals)
        step = rate / math.sqrt(n * (1.0 + prior.effective_games / self.config.regularization_games))
        # Finite numerical bounds on log states keep outlying observations stable.
        attack = min(2.0, max(-2.0, prior.log_attack + step * math.fsum(attacks)))
        defence = min(2.0, max(-2.0, prior.log_defensive_weakness + step * math.fsum(defences)))
        states[key] = _TeamState(TeamStrength(attack, defence, prior.effective_games + n), when)

    def observe(self, result, *, results_only=False):
        """Update after receipt, with each fixture applied at most once."""
        self.observe_batch([result], results_only=results_only)

    def observe_batch(self, results, *, results_only=False):
        """Update simultaneous receipts from the same pre-batch model state."""
        pending = {}
        receipts = set()
        for result in results:
            when = result.effective_receipt(results_only)
            fixture = result.fixture
            identity = (fixture, result.home_goals, result.away_goals)
            earlier = self._observed.get(fixture.fixture_id)
            if fixture.fixture_id in pending:
                earlier = pending[fixture.fixture_id][1]
            if earlier is not None:
                if earlier != identity:
                    raise ValueError(f"Conflicting verified results for fixture {fixture.fixture_id}")
                continue
            pending[fixture.fixture_id] = result, identity
            receipts.add(when)
        if not pending:
            return
        if len(receipts) != 1:
            raise ValueError("A batch must contain results with a common receipt time")
        when = receipts.pop()
        if self.latest_result_receipt is not None and when <= self.latest_result_receipt:
            raise ValueError("Results must be observed in receipt order, with ties batched together")

        team_residuals = defaultdict(list)
        venue_residuals = defaultdict(list)
        for result, _ in pending.values():
            fixture = result.fixture
            before = self._forecast(fixture, when)
            home_residual = (result.home_goals - before.home_rate) / math.sqrt(max(1.0, before.home_rate))
            away_residual = (result.away_goals - before.away_rate) / math.sqrt(max(1.0, before.away_rate))
            team_residuals[fixture.home_id].append((home_residual, away_residual))
            team_residuals[fixture.away_id].append((away_residual, home_residual))
            if self.config.venue_learning_rate:
                venue_residuals[(fixture.home_id, True)].append((home_residual, away_residual))
                venue_residuals[(fixture.away_id, False)].append((away_residual, home_residual))
        for team, residuals in team_residuals.items():
            self._update(self._teams, team, self._team(team, when), when, residuals, self.config.learning_rate)
        for (team, home), residuals in venue_residuals.items():
            self._update(self._venue, (team, home), self._at_venue(team, home, when), when,
                         residuals, self.config.venue_learning_rate)
        for fixture_id, (result, identity) in pending.items():
            league = result.fixture.league_id
            self._global = self._global.add(result)
            if league is not None:
                prior = self._leagues.get(league, _ScoringTotals())
                self._leagues[league] = prior.add(result)
            self._observed[fixture_id] = identity
            self.backfilled_results += int(result.available_at is None)
        self.latest_result_receipt = when


def replay(
    fixtures: Iterable[tuple[StrengthFixture, datetime]], results: Iterable[StrengthResult],
    config=StrengthConfig(), *, results_only=False,
):
    """Forecast in cutoff order using only results received strictly before each cutoff."""
    targets = sorted(
        ((_utc(cutoff), fixture) for fixture, cutoff in fixtures),
        key=lambda row: (row[0], row[1].fixture_id),
    )
    if not targets:
        return {}
    earliest = targets[0][0] - _HISTORY_SPAN
    last_cutoff = targets[-1][0]
    events = []
    for result in results:
        if not earliest <= result.fixture.kickoff < last_cutoff:
            continue
        when = result.effective_receipt(results_only)
        if when < last_cutoff:
            events.append((when, result))
    events.sort(key=lambda event: (event[0], event[1].fixture.kickoff, event[1].fixture.fixture_id))

    batches = iter(groupby(events, key=lambda event: event[0]))
    batch = next(batches, None)
    strength = DynamicStrength(config)
    forecasts = {}
    for cutoff, fixture in targets:
        if fixture.fixture_id in forecasts:
            raise ValueError(f"Duplicate prediction target {fixture.fixture_id}")
        while batch is not None and batch[0] < cutoff:
            strength.observe_batch((result for _, result in batch[1]), results_only=results_only)
            batch = next(batches, None)
        forecasts[fixture.fixture_id] = strength.predict(fixture, cutoff)
    return forecasts
