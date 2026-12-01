"""Chronological test of a learned market weight on authenticated archived grids."""
import math
from pathlib import Path

import numpy as np

from five_double_accuracy import _final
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
            yield base, priced, score


def _score(rows, weight):
    return summarize([_metrics((1. - weight) * base + weight * market, score)
                      for base, market, score in rows])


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
                  holdout_fixtures=len(testing))
    if len(training) < MIN_TRAIN_FINALS or len(testing) < MIN_HOLDOUT_FINALS:
        return {**report, "status": "insufficient_verified_finals"}

    def training_loss(weight):
        return (_score(training, weight)["exact_log_loss"]
                + REGULARIZATION * (weight - .5) ** 2, abs(weight - .5))

    weight = min(MARKET_WEIGHTS, key=training_loss)
    return {**report, "status": "retrospective_holdout", "market_weight": weight,
            "comparison": {name: _score(testing, w) for name, w in
                           (("v8_control", 0.), ("v9_market", 1.), ("learned_blend", weight))}}
