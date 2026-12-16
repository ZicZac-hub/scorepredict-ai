"""Point-in-time V52.5 calibration for the official exact-five population.

The existing all-game check stays mandatory. Starting on the first prospective
Sydney day, also train and validate on games meeting the double's leg rules.
A pre-qualification research arm records five scores on the official pair only.
Its output cannot activate a model or replace any published line.
"""
from collections import Counter
from datetime import timedelta

import numpy as np

import v47_pro_five as V
import v47_worldwide as worldwide
import v51_full_evidence as F
import v52_5_strength_shape as strength
import v52_score_shape as shape

FROM_DAY = "2026-12-18"
ARM = "J_double_eligible_strength_v1"


def exclusion(record):
    """Apply the score-neutral leg policy to the frozen evidence, never fresh odds."""
    leg = record["fixture"]
    if (leg.get("provider") != "API-Football" or record.get("mode") != "v52_every_game"
            or not all(leg.get(k) for k in ("competition", "home_team", "away_team"))):
        return "missing_double_identity"
    kick = V.utc(leg["kickoff_utc"])
    at = V.utc(record["cutoff_utc"])
    if (V.sydney_day(kick) != record["sydney_date"]
            or kick - at != timedelta(minutes=F.lock_minutes())
            or not at <= V.utc(record["predicted_at_utc"]) <= at + timedelta(minutes=F.grace_minutes())):
        return "invalid_double_lock"
    if not worldwide.exact_score_pool(leg):
        return "outside_exact_pool"
    books = leg.get("bookmakers")
    if not isinstance(books, list):
        return "insufficient_books"
    distinct = {b.strip().casefold() for b in books if isinstance(b, str) and b.strip()}
    if not F.score_neutral_leg({"market": {"bookmakers": distinct}, "exact_pool": True}):
        return "insufficient_books"
    if (record.get("evidence") or {}).get("core_evidence") is not True:
        return "missing_core_evidence"
    observed = V.utc(leg["prices_observed_utc"])
    if not at - V.MAX_QUOTE_AGE <= observed <= at:
        return "prices_outside_lock"
    return None


def assess(graded, finals, day, cutoff, *, reasons=None):
    """The lock and readiness monitor consume the same data and gate result."""
    reasons = Counter() if reasons is None else reasons
    samples = shape.training_rows(graded, finals, day, cutoff, V.utc,
                                  reasons=reasons, with_source=True)
    rows = [row for row, _, _ in samples]
    if day < FROM_DAY:
        ratios, meta = strength.calibrate(rows)
        return rows, ratios, meta

    # Retain the broad comparison, with the same receipt barrier as the
    # double-only fit. A narrower cohort cannot waive the existing test.
    _, broad = strength.calibrate(rows, available=[t for _, _, t in samples])
    broad.pop("ratios", None)
    selected, received = [], []
    excluded = Counter()
    for row, record, receipt in samples:
        try:
            reason = exclusion(record)
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
            reason = "invalid_double_evidence"
        if reason:
            excluded[reason] += 1
        else:
            selected.append(row)
            received.append(receipt)
    reasons.update(excluded)
    ratios, meta = strength.calibrate(selected, available=received)
    meta.update(cohort="double_eligible_v1", excluded_from_doubles=dict(excluded),
                all_games_control=broad)
    if ratios is not None and broad["status"] != "shadow_eligible":
        meta.pop("ratios", None)
        ratios = None
        meta["status"] = "all_games_control_failed"
    return selected, ratios, meta


def study(rows, qa, qb):
    """Collect paired evidence even while production qualification is pending."""
    if len(rows) < strength.MIN_FIT:
        return None
    ratios, _ = strength.fit(rows)
    a, b = strength.apply(qa, ratios), strength.apply(qb, ratios)
    choice = strength.exact_five(a, b)
    if choice is None:
        return None
    lines, coverage = choice
    if not np.isfinite(coverage) or any(a[x] * b[y] <= 0 for x, y in lines):
        return None
    return {"research_only": True, "promotion_allowed": False, "status": "study_only",
            "training_games": len(rows), "training_days": len({r[0] for r in rows}),
            "ratios_sha256": V.digest(ratios.tolist()), "estimated_coverage": float(coverage),
            "challenger_coverage": float(coverage),
            "five": [[f"{h}-{i}", f"{j}-{k}"] for (h,i),(j,k) in lines]}
