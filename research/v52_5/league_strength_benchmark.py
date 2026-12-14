"""Independent development-only results-cache diagnostic for five football leagues.

Run from the repository root as
``python -m research.v52_5.league_strength_benchmark``.
"""
import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone
from itertools import combinations
from pathlib import Path
import json
import math

import numpy as np

from v52_5_research import SYDNEY, explicit_grid, strength_history
from v52_5_shadow import coverage, top_five
from v52_5_strength import CONFIGS, LEAGUE_ONLY, replay

# Fixed before reading metrics. Season labels differ across leagues.
LEAGUES = {"39", "61", "78", "135", "140"}
INNER = (date(2025, 8, 15), date(2026, 6, 1))
OUTER = (date(2026, 8, 15), date(2026, 11, 15))
ARCHIVE_AS_OF = datetime(2026, 12, 14, 0, tzinfo=timezone.utc)
LEAD = timedelta(hours=1)


def local_day(result):
    return result.fixture.kickoff.astimezone(SYDNEY).date()


def window(result, period):
    return period[0] <= local_day(result) < period[1]


def prepare(selected):
    daily = defaultdict(list)
    for result in selected:
        daily[local_day(result)].append(result)
    queries = [(r.fixture, r.fixture.kickoff - LEAD) for r in selected]
    pairs = {}
    for day, slate in sorted(daily.items()):
        for a, b in combinations(sorted(slate, key=lambda r: (r.fixture.kickoff, int(r.fixture.fixture_id))), 2):
            if {a.fixture.home_id, a.fixture.away_id}.isdisjoint({b.fixture.home_id, b.fixture.away_id}):
                pairs[day] = (a, b)
                queries.append((b.fixture, min(a.fixture.kickoff, b.fixture.kickoff) - LEAD))
                break
    # A single forecast per fixture. Evaluate both paired legs at the same cutoff.
    earliest = {}
    for fixture, cutoff in queries:
        old = earliest.get(fixture.fixture_id, (fixture, cutoff))
        earliest[fixture.fixture_id] = (fixture, min(old[1], cutoff))
    return list(earliest.values()), pairs


def calculate(items, pairs, forecasts):
    exact = 0
    losses = []
    for result in items:
        forecast = forecasts[result.fixture.fixture_id]
        actual = (result.home_goals, result.away_goals)
        grid = explicit_grid(forecast)
        exact += np.unravel_index(grid.argmax(), grid.shape) == actual
        losses.append(-math.log(forecast.probability(actual)))
    day_hits, coverages = [], []
    for a, b in pairs.values():
        ga, gb = (explicit_grid(forecasts[x.fixture.fixture_id]) for x in (a, b))
        lines = top_five(ga, gb)
        actual = ((a.home_goals, a.away_goals), (b.home_goals, b.away_goals))
        day_hits.append(int(any((home, away) == actual for home, away, _ in lines)))
        coverages.append(coverage(lines))
    return {
        "games": len(items), "exact_score_hits": int(exact),
        "exact_log_loss": math.fsum(losses) / len(losses),
        "paired_days": len(day_hits), "five_double_hits": sum(day_hits),
        "five_double_rate": math.fsum(day_hits) / len(day_hits),
        "mean_predicted_top_five_coverage": math.fsum(coverages) / len(day_hits),
    }, day_hits


def _paired_summary(diff, pair_days, resampling, tail_probability):
    days = (OUTER[1] - OUTER[0]).days
    series = np.full(days, np.nan)
    for day, difference in zip(pair_days, diff, strict=True):
        series[(day - OUTER[0]).days] = difference
    ci = np.nanquantile(
        np.nanmean(series[resampling], axis=1), (tail_probability, 1 - tail_probability),
    )
    return {
        "candidate_only_hits": int((diff > 0).sum()),
        "baseline_only_hits": int((diff < 0).sum()),
        "rate_difference": float(diff.mean()),
        "block_bootstrap_interval": ci.tolist(),
    }


def benchmark(data_root):
    history, audit = strength_history(data_root, {}, ARCHIVE_AS_OF)
    eligible = [r for r in history if r.fixture.league_id in LEAGUES]
    inner = [r for r in eligible if window(r, INNER)]
    outer = [r for r in eligible if window(r, OUTER)]
    inner_q, inner_pairs = prepare(inner)
    outer_q, outer_pairs = prepare(outer)
    configs = {"league_only": LEAGUE_ONLY, **CONFIGS}
    trials = {}
    for name, config in configs.items():
        forecast = replay(inner_q, history, config, results_only=True)
        trials[name], _ = calculate(inner, inner_pairs, forecast)
    selected = min(configs, key=lambda name: (-trials[name]["five_double_hits"], trials[name]["exact_log_loss"], name))
    outer_metrics, outer_hits = {}, {}
    for name, config in configs.items():
        forecast = replay(outer_q, history, config, results_only=True)
        outer_metrics[name], outer_hits[name] = calculate(outer, outer_pairs, forecast)
    base_hits = np.asarray(outer_hits["league_only"])
    # Circular resampling of calendar-contiguous seven-day blocks includes days
    # without an eligible benchmark pair without treating them as losses.
    days = (OUTER[1] - OUTER[0]).days
    starts = np.random.default_rng(525).integers(0, days, size=(4000, math.ceil(days / 7)))
    idx = (starts[..., None] + np.arange(7)).reshape(4000, -1)[:, :days] % days
    selected_diff = np.asarray(outer_hits[selected]) - base_hits
    return {
        "evidence": "API-Football compact regulation finals; results-only proxy, fixed cohort, no historical odds, no official slate",
        "league_ids": sorted(LEAGUES), "cache_as_of_utc": ARCHIVE_AS_OF.isoformat(), "cache_audit": dict(audit),
        "unique_source_history_rows": len(history),
        "inner_period_inclusive_start_exclusive_end": list(map(str, INNER)),
        "outer_period_inclusive_start_exclusive_end": list(map(str, OUTER)),
        "pair_choice": "first disjoint fixtures in ascending kickoff and numeric API-Football ID order, fixed across models",
        "selection": "validation five-double hits descending, exact score log loss ascending, then name",
        "configs": {name: asdict(config) for name, config in configs.items()},
        "inner": trials,
        "selected_config": selected,
        "outer_games_by_league": dict(Counter(r.fixture.league_id for r in outer)),
        "outer": outer_metrics,
        "outer_selected_policy_difference": _paired_summary(selected_diff, outer_pairs, idx, 0.025),
        "exploratory_outer_differences_vs_league_only": {
            name: _paired_summary(np.asarray(outer_hits[name]) - base_hits, outer_pairs, idx, 0.025 / len(CONFIGS))
            for name in CONFIGS
        },
        "intervals": {"block_days": 7, "replicates": 4000, "seed": 525,
                      "selected_policy_level": 0.95, "exploratory_familywise_level": 0.95},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=Path("data"))
    args = parser.parse_args()
    print(json.dumps(benchmark(args.data_root), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
