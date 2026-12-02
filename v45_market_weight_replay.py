"""Chronological test of a learned market weight on authenticated archived grids."""
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

from five_double_accuracy import _final, SYDNEY
from v10_prospective import utc
from v44_family_pool_research import _grid
from v44_fixture_evidence import _identity
from v44_market_ablation import match_archive
from v44_single_calibration import _metrics
from verified_result_index import index_verified_results

TRAIN_CAPTURES = 50
HOLDOUT_CAPTURES = 60
MIN_TRAIN_FINALS = 30
MIN_HOLDOUT_FINALS = 30
MARKET_WEIGHTS = (0., .25, .5, .75, 1.)
REGULARIZATION = .01
# Fixed exploratory family; no change to the production selector.
LOW_SCORE_TILTS = (-.20, 0., .20)
LOW_SCORE_PENALTY = .05


def _settled(captures, finals, clock):
    for control, market in captures:
        final = finals.get(_identity(control))
        score = _final(control, final, clock)
        if score is not None and _final(market, final, clock) == score:
            base = _grid(control["score_matrix"])
            priced = _grid(market["score_matrix"])
            shape = tuple(max(a, b) for a, b in zip(base.shape, priced.shape))
            base, priced = (np.pad(grid, [(0, size - axis) for size, axis in zip(shape, grid.shape)])
                            for grid in (base, priced))
            day = utc(control["kickoff_utc"]).astimezone(SYDNEY).date().isoformat()
            yield base, priced, score, day


def _score(rows, weight):
    return summarize([_metrics((1. - weight) * base + weight * market, score)
                      for base, market, score, _ in rows])


def paired_day_diagnostics(rows, weight):
    """Equal-day paired differences; no fixture-level independence assumption."""
    daily = defaultdict(list)
    for base, market, score, day in rows:
        original = _metrics(base, score)
        challenger = _metrics((1. - weight) * base + weight * market, score)
        daily[day].append(challenger["exact_log_loss"] - original["exact_log_loss"])
    means = [math.fsum(values) / len(values) for _, values in sorted(daily.items())]
    n = len(means)
    mean = math.fsum(means) / n if n else None
    # Matchday clustering reduces same-day dependence, but cannot establish
    # independence across days. This interval is descriptive research only.
    interval = None
    if n >= 10:
        se = math.sqrt(math.fsum((v - mean) ** 2 for v in means) / (n * (n - 1)))
        interval = [mean - 1.96 * se, mean + 1.96 * se]
    return {"holdout_sydney_days": n, "holdout_fixtures": len(rows),
            "equal_day_mean_log_loss_delta": mean,
            "days_lower_loss": sum(v < 0 for v in means),
            "days_higher_loss": sum(v > 0 for v in means),
            "days_tied": sum(v == 0 for v in means),
            "descriptive_normal_95_interval": interval,
            "minimum_days_for_interval": 10,
            "day_clusters_not_proven_independent": True}


def low_score_grid(grid, tilt):
    """Bounded log-weight adjustment for zero or one total goal."""
    if tilt not in LOW_SCORE_TILTS:
        raise ValueError("unregistered_low_score_tilt")
    h, a = np.indices(grid.shape)
    weights = grid * np.exp(tilt * (h + a <= 1))
    return weights / weights.sum()


def low_score_events(rows):
    """Compare forecast mass with outcomes, including the exact 0-0 cell."""
    events = {}
    for name, predicate in (
        ("goalless", lambda h, a: (h == 0) & (a == 0)),
        ("under_1_5", lambda h, a: h + a <= 1),
        ("under_2_5", lambda h, a: h + a <= 2),
        ("both_teams_no_score", lambda h, a: (h == 0) | (a == 0)),
    ):
        pairs = []
        for grid, score, day in rows:
            h, a = np.indices(grid.shape)
            p = float(grid[predicate(h, a)].sum())
            y = int(predicate(*score))
            pairs.append((p, y))
        n = len(pairs)
        events[name] = {
            "fixtures": n,
            "mean_probability": math.fsum(p for p, y in pairs) / n if n else None,
            "observed_rate": math.fsum(y for p, y in pairs) / n if n else None,
            "brier": math.fsum((p-y)**2 for p, y in pairs) / n if n else None,
        }
    return events


def low_score_exploration(training, testing, weight):
    """Fit only on earlier verified finals; reuse holdout for exploratory audit."""
    def transformed(rows, market_weight, tilt):
        return [(low_score_grid((1.-market_weight)*base+market_weight*market, tilt),
                 score, day) for base, market, score, day in rows]

    def loss(tilt):
        by_day = defaultdict(list)
        for grid, score, day in transformed(training, weight, tilt):
            by_day[day].append(_metrics(grid, score)["exact_log_loss"])
        means = [math.fsum(values)/len(values) for values in by_day.values()]
        return (math.fsum(means)/len(means)+LOW_SCORE_PENALTY*tilt**2, abs(tilt))

    tilt = min(LOW_SCORE_TILTS, key=loss)
    candidates = {
        "v8_control": transformed(testing, 0., 0.),
        "market_blend": transformed(testing, weight, 0.),
        "low_score_challenger": transformed(testing, weight, tilt),
    }
    comparisons = {
        name: {"exact_metrics": summarize([_metrics(grid, score) for grid, score, _ in rows]),
               "events": low_score_events(rows)}
        for name, rows in candidates.items()
    }
    deltas = defaultdict(list)
    for (base, score, day), (adjusted, _, _) in zip(candidates["market_blend"],
                                                   candidates["low_score_challenger"]):
        deltas[day].append(_metrics(adjusted, score)["exact_log_loss"]
                           - _metrics(base, score)["exact_log_loss"])
    daily = [math.fsum(values)/len(values) for values in deltas.values()]
    return {"status": "exploratory_reused_holdout",
            "training_fixtures": len(training), "holdout_fixtures": len(testing),
            "holdout_days": len(daily), "market_weight": weight,
            "selected_log_weight": tilt, "candidate_log_weights": list(LOW_SCORE_TILTS),
            "equal_day_log_loss_delta_vs_market": math.fsum(daily)/len(daily),
            "comparison": comparisons, "automatic_promotion": False,
            "requires_new_prospective_validation": True}


def summarize(metrics):
    return {key: math.fsum(row[key] for row in metrics) / len(metrics)
            for key in ("exact_log_loss", "score_brier", "outcome_brier", "top_score_hit")}


def evaluate(*, root: Path, clock):
    source_root = root / "v10_prospective"
    prematch_root = root / "prematch"
    captures, _, _ = match_archive(source_root, clock)
    report = {"status": "insufficient_captures", "available_captures": len(captures),
              "required_captures": TRAIN_CAPTURES + HOLDOUT_CAPTURES,
              "automatic_promotion": False}
    if len(captures) < report["required_captures"]:
        return report

    # Fix membership using capture order before consulting final scores.
    holdout = captures[TRAIN_CAPTURES:TRAIN_CAPTURES + HOLDOUT_CAPTURES]
    cutoff = utc(holdout[0][0]["captured_at_utc"])
    earlier = [pair for pair in captures[:TRAIN_CAPTURES]
               if utc(pair[0]["captured_at_utc"]) < cutoff]
    training_finals, _, _ = index_verified_results(source_root, prematch_root, cutoff)
    training = list(_settled(earlier, training_finals, cutoff))
    finals, _, _ = index_verified_results(source_root, prematch_root, clock)
    testing = list(_settled(holdout, finals, clock))
    report.update(training_cutoff_utc=cutoff.isoformat(), training_fixtures=len(training),
                  holdout_fixtures=len(testing),
                  training_captures_before_cutoff=len(earlier),
                  training_without_verified_final=len(earlier)-len(training),
                  holdout_without_verified_final=len(holdout)-len(testing))
    if len(training) < MIN_TRAIN_FINALS or len(testing) < MIN_HOLDOUT_FINALS:
        return {**report, "status": "insufficient_verified_finals"}

    def training_loss(weight):
        return (_score(training, weight)["exact_log_loss"]
                + REGULARIZATION * (weight - .5) ** 2, abs(weight - .5))

    weight = min(MARKET_WEIGHTS, key=training_loss)
    return {**report, "status": "retrospective_holdout", "market_weight": weight,
            "comparison": {name: _score(testing, w) for name, w in
                           (("v8_control", 0.), ("v9_market", 1.), ("learned_blend", weight))},
            "paired_day_diagnostics": paired_day_diagnostics(testing, weight),
            "low_score_exploration": low_score_exploration(training, testing, weight)}
