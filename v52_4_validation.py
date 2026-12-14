"""Read-only V52.4 research metrics with Sydney day as the daily analysis unit."""

from collections import Counter, defaultdict
from datetime import date, timedelta
import math
from pathlib import Path
from statistics import NormalDist

import numpy as np

import v52_2_model as C

HOLDOUT_START = "2027-01-15"
EPS = 1e-12
CONFIDENCE_BINS = (0.0, 0.025, 0.05, 0.075, 0.1, 0.15, 0.25, 0.5, 1.0)
SCORE_EVENTS = {
    **{C.exact_label(s): (C.H == s[0]) & (C.A == s[1])
       for s in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 2), (2, 0), (3, 0), (3, 1), (4, 0), (4, 1))},
    "exact_draw_under_10_each": (C.H == C.A) & ~C.TAIL,
    "six_plus_total": (C.H + C.A) >= 6,
    "folded_overflow": C.TAIL,
}
DAILY_STATES = {"verified", "abstained", "pending", "void", "ineligible", "unavailable"}
CLOSED_DAILY_STATES = {"verified", "abstained"}


def probability(value):
    p = float(value)
    if not math.isfinite(p) or not 0 <= p <= 1:
        raise ValueError("probability must be finite and in [0, 1]")
    return p


def log_loss(p):
    return -math.log(max(probability(p), EPS))


def checked_grid(value, *, rounding_tolerance=1e-9):
    q = np.asarray(value, dtype=float)
    if q.shape != (C.G, C.G) or not np.isfinite(q).all() or (q < 0).any():
        raise ValueError("invalid folded score grid")
    if not np.isclose(q.sum(), 1.0, atol=rounding_tolerance, rtol=0):
        raise ValueError("score grid must sum to one")
    return q / q.sum()


def reliability(entries):
    """Fixed bins and proper binary scores on exactly the supplied observations."""
    bins = [{"lower": lo, "upper": hi, "count": 0, "expected": 0.0, "observed": 0}
            for lo, hi in zip(CONFIDENCE_BINS[:-1], CONFIDENCE_BINS[1:])]
    expected, observed, brier, losses = [], [], [], []
    for p, hit in entries:
        p = probability(p)
        if not isinstance(hit, (bool, np.bool_)):
            raise ValueError("binary event requires a boolean outcome")
        idx = np.searchsorted(CONFIDENCE_BINS[1:-1], p, side="right")
        bins[idx]["count"] += 1
        bins[idx]["expected"] += p
        bins[idx]["observed"] += int(hit)
        expected.append(p)
        observed.append(int(hit))
        brier.append((p - hit) ** 2)
        losses.append(log_loss(p if hit else 1 - p))
    n = len(expected)
    return {
        "count": n, "expected": math.fsum(expected), "observed": sum(observed),
        "mean_brier": math.fsum(brier) / n if n else None,
        "mean_binary_log_loss": math.fsum(losses) / n if n else None,
        "reliability": bins,
    }


def score_rank(grid, actual):
    if max(actual) >= C.G - 1:
        return None
    exact = [(int(h), int(a)) for h, a in zip(*np.where(~C.TAIL))]
    return sorted(exact, key=lambda score: (-float(grid[score]), score)).index(actual) + 1


def _single_summary(rows):
    events = defaultdict(list)
    rank, losses, top_choice = [], [], []
    zero_count = 0
    for row, q in rows:
        actual = tuple(row["actual"])
        cell = C.cell(actual)
        p = float(q[cell])
        losses.append(log_loss(p))
        zero_count += p == 0
        r = score_rank(q, actual)
        if r is not None:
            rank.append(r)
        predicted = tuple(np.unravel_index(np.argmax(np.where(C.TAIL, -1, q)), q.shape))
        top_choice.append((float(q[predicted]), predicted == actual))
        for name, mask in SCORE_EVENTS.items():
            events[name].append((float(np.clip(q[mask].sum(), 0, 1)), bool(mask[cell])))
    n = len(rows)
    return {
        "matches": n,
        "folded_score_log_loss": math.fsum(losses) / n if n else None,
        "zero_probability_actuals": zero_count,
        "exact_top1_accuracy": sum(hit for _, hit in top_choice) / n if n else None,
        "rankable_actuals": len(rank),
        "exact_mean_reciprocal_rank": math.fsum(1 / r for r in rank) / len(rank) if rank else None,
        "score_events": {name: reliability(events[name]) for name in SCORE_EVENTS},
        "exact_top1_probability_calibration": reliability(top_choice),
    }


def single_match_metrics(rows):
    """Score-family reliability and strata defined from cutoff-time metadata."""
    prepared, seen = [], set()
    groups = defaultdict(lambda: defaultdict(list))
    for row in rows:
        key = row["fixture_id"]
        if key in seen:
            raise ValueError("a fixture may only enter this cohort once")
        seen.add(key)
        q = checked_grid(row["grid"])
        prepared.append((row, q))
        for field in ("league", "data_completeness", "home_strength_band", "away_strength_band"):
            groups[field][str(row.get(field) or "unknown")].append((row, q))
    return {
        **_single_summary(prepared),
        "strata": {field: {label: _single_summary(group) for label, group in sorted(labels.items())}
                   for field, labels in sorted(groups.items())},
        "log_loss_unit": "folded score category",
        "log_loss_probability_floor": EPS,
    }


def _by_day(rows):
    indexed = {}
    for row in rows:
        day = row["day"]
        if date.fromisoformat(day).isoformat() != day or day in indexed:
            raise ValueError("invalid or duplicate Sydney day")
        if row.get("status") not in DAILY_STATES:
            raise ValueError("unregistered daily status")
        if row["status"] == "verified" and not isinstance(row.get("hit"), bool):
            raise ValueError("verified daily row requires a boolean hit")
        indexed[day] = row
    return indexed


def calendar_block_interval(values, *, block_length=7, draws=4000, seed=524):
    """Fixed-length moving calendar blocks preserve adjacent dates and gaps."""
    if block_length < 1 or draws < 1:
        raise ValueError("positive block length and number of draws required")
    if not values:
        return None
    days = {date.fromisoformat(day): float(value) for day, value in values.items()}
    if not all(math.isfinite(value) for value in days.values()):
        raise ValueError("invalid daily loss or hit difference")
    weeks = {day - timedelta(days=day.weekday()) for day in days}
    if len(weeks) < 8:
        return None
    start, end = min(days), max(days)
    n = (end - start).days + 1
    daily = np.full(n, np.nan)
    for day, value in days.items():
        daily[(day - start).days] = value
    if n < block_length:
        return None
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, n - block_length + 1, size=(draws, math.ceil(n / block_length)))
    indices = (starts[:, :, None] + np.arange(block_length)).reshape(draws, -1)[:, :n]
    sampled = daily[indices]
    counts = np.sum(np.isfinite(sampled), axis=1)
    means = np.nansum(sampled, axis=1)[counts > 0] / counts[counts > 0]
    return [float(p) for p in np.quantile(means, (0.025, 0.975))] if len(means) else None


def daily_metrics(rows):
    indexed = _by_day(rows)
    counts = Counter(row["status"] for row in indexed.values())
    issued = counts["verified"] + counts["pending"] + counts["void"]
    eligible = issued + counts["abstained"]
    verified = {day: row for day, row in indexed.items() if row["status"] == "verified"}
    settled_or_abstained = {
        day: int(row["status"] == "verified" and row["hit"])
        for day, row in indexed.items() if row["status"] in CLOSED_DAILY_STATES
    }
    hits = sum(row["hit"] for row in verified.values())
    coverage_rows = [(row["coverage"], row["hit"]) for row in verified.values()
                     if row.get("coverage") is not None]
    probabilities = [row["actual_joint_probability"] for row in verified.values()
                     if row.get("actual_joint_probability") is not None]
    return {
        "days": len(indexed), "eligible_days": eligible, "issued": issued,
        "issuance_rate": issued / eligible if eligible else None,
        "verified": len(verified), "hits": hits,
        "pending": counts["pending"], "voids": counts["void"],
        "abstentions": counts["abstained"], "ineligible": counts["ineligible"],
        "unavailable": counts["unavailable"],
        "hit_rate_among_verified_issued": hits / len(verified) if verified else None,
        "verified_issued_hit_rate_ci95": calendar_block_interval(
            {day: int(row["hit"]) for day, row in verified.items()}
        ),
        "eligible_settled_or_abstained_hit_rate": hits / len(settled_or_abstained) if settled_or_abstained else None,
        "eligible_settled_or_abstained_hit_rate_ci95": calendar_block_interval(settled_or_abstained),
        "joint_event_coverage": reliability(coverage_rows),
        "joint_score_loss_days": len(probabilities),
        "mean_exact_joint_score_log_loss_available": (
            math.fsum(log_loss(p) for p in probabilities) / len(probabilities) if probabilities else None
        ),
        "exact_joint_loss_excludes_folded_actuals": True,
    }


def compare_daily(baseline, challenger):
    """Pair by complete registered days. Abstentions count as zero primary hits."""
    left, right = _by_day(baseline), _by_day(challenger)
    if set(left) != set(right):
        raise ValueError("paired methods must report the same registered days")
    delta, issued_delta, event_delta = {}, {}, {}
    conditions = Counter()
    bounds = []
    for day in sorted(left):
        a, b = left[day], right[day]
        state = a["status"], b["status"]
        conditions["/".join(state)] += 1
        if (state[0] == "ineligible") != (state[1] == "ineligible"):
            raise ValueError("paired methods must share common slate eligibility")
        if all(s in CLOSED_DAILY_STATES for s in state):
            delta[day] = int(state[1] == "verified" and b["hit"]) - int(state[0] == "verified" and a["hit"])
            bounds.append((delta[day], delta[day]))
        elif "pending" in state and set(state) <= (CLOSED_DAILY_STATES | {"pending"}):
            a_hit = int(state[0] == "verified" and a["hit"])
            b_hit = int(state[1] == "verified" and b["hit"])
            bounds.append((b_hit - a_hit - int(state[0] == "pending"),
                           b_hit - a_hit + int(state[1] == "pending")))
        if state == ("verified", "verified"):
            issued_delta[day] = int(b["hit"]) - int(a["hit"])
            if a.get("coverage") is not None and b.get("coverage") is not None:
                event_delta[day] = ((probability(b["coverage"]) - b["hit"]) ** 2
                                    - (probability(a["coverage"]) - a["hit"]) ** 2)

    def report(values):
        return {
            "days": len(values),
            "challenger_minus_baseline": math.fsum(values.values()) / len(values) if values else None,
            "ci95": calendar_block_interval(values),
            "ci95_14_day_block_sensitivity": calendar_block_interval(values, block_length=14),
        }

    return {
        "status_pairs": dict(sorted(conditions.items())),
        "primary_daily_hit_difference": report(delta),
        "mutually_verified_issued_hit_difference": report(issued_delta),
        "mutually_verified_issued_brier_difference": report(event_delta),
        "primary_discordant_days": sum(value != 0 for value in delta.values()),
        "pending_outcome_bounds": {
            "days": len(bounds), "pending_days": len(bounds) - len(delta),
            "difference_range": [float(np.mean(endpoint)) for endpoint in zip(*bounds)] if bounds else None,
        },
    }


def replay_metric_row(decision, grade):
    """Keep archive gaps and ideal-clock abstentions distinct."""
    day = decision["day"]
    if decision.get("completeness") != "verified_eligible_slate":
        return {"day": day, "status": "unavailable"}
    status = decision["status"]
    if status in {"no_eligible_pair", "abstained", "indeterminate_folded_tail"}:
        return {"day": day, "status": "ineligible" if status == "no_eligible_pair" else "abstained"}
    if status != "ideal_clock_choice":
        return {"day": day, "status": "unavailable"}
    graded = grade["status"]
    row = {"day": day, "status": graded}
    if graded == "verified":
        row.update(
            hit=grade["hit"],
            coverage=decision["coverage"],
            actual_joint_probability=grade.get("actual_joint_probability"),
        )
    return row


def paired_power(*, gain, discordance, power=0.8, alpha=0.025, dependence_inflation=1.0):
    """Normal approximation for a paired improvement; planning sensitivity only."""
    if not 0 < gain <= discordance <= 1 or not 0.5 < power < 1 or not 0 < alpha < 0.5:
        raise ValueError("invalid planning assumptions")
    if not math.isfinite(dependence_inflation) or dependence_inflation < 1:
        raise ValueError("dependence inflation must be at least one")
    z = NormalDist()
    independent = ((z.inv_cdf(1 - alpha) * math.sqrt(discordance)
                    + z.inv_cdf(power) * math.sqrt(discordance - gain ** 2)) / gain) ** 2
    return math.ceil(independent * dependence_inflation)


def holm_adjust(p_values):
    """Adjusted p-values for a prespecified family of valid raw p-values."""
    ordered = sorted(((name, probability(p)) for name, p in p_values.items()), key=lambda row: row[1])
    adjusted, previous = {}, 0.0
    for i, (name, p) in enumerate(ordered):
        previous = min(1.0, max(previous, p * (len(ordered) - i)))
        adjusted[name] = previous
    return adjusted


def _legacy_v51_observation(root, path, now, finals):
    """Recognize the native V51 v3 lock fields for a descriptive audit."""
    import v47_pro_five as V
    import v52_2_replay as R

    rec = R.read(path)
    if not R.intact(rec) or rec.get("sydney_date") != path.stem:
        return {"status": "invalid_record"}
    if rec.get("version") != "v51-full-evidence-v3" or rec.get("locked_by") != "v51_before_first_kickoff":
        return {"status": "unreconstructable_record"}
    try:
        legs = rec["fixtures"]
        fixture_ids = [str(leg["fixture_id"]) for leg in legs]
        kickoffs = [V.utc(leg["kickoff_utc"]) for leg in legs]
        lock, cutoff, published = (V.utc(rec[k]) for k in ("locks_at_utc", "cutoff_utc", "predicted_at_utc"))
        lead = timedelta(minutes=int(rec["lock_minutes_before_first_kickoff"]))
        if (len(set(fixture_ids)) != 2 or len(legs) != 2
                or any(V.sydney_day(ko) != path.stem for ko in kickoffs)
                or min(kickoffs) - lead != lock
                or not lock <= cutoff <= published < min(kickoffs) - V.MIN_LEAD):
            return {"status": "invalid_legacy_lock"}
        lines = [(row["score1"], row["score2"], probability(row["joint_probability"]))
                 for row in rec["five"]["lines"]]
        if len(lines) != 5 or len({(C.parse(a), C.parse(b)) for a, b, _ in lines}) != 5:
            return {"status": "invalid_lines"}
    except (KeyError, TypeError, ValueError, OverflowError):
        return {"status": "unreconstructable_record"}
    return {"status": "legacy_issued", "fixture_ids": fixture_ids, "five": lines,
            "grade": R.grade(root, legs, lines, published, now, finals)}


def exact_historical_failures(root, now, finals):
    """Inspect pre-seal failed daily records verified by the inherited grader."""
    import v47_pro_five as V
    import v52_2_replay as R
    from v52_3_intelligence import day_window, failure_ranks

    reports = []
    counts = Counter()
    if V.utc(now) >= day_window(HOLDOUT_START)[0]:
        return {"scope": "pre-seal daily envelope audit", "status": "blocked_sealed_period",
                "archive_statuses": {}, "verified_misses": []}
    dated_finals = {key: row for key, row in finals.items()
                    if isinstance(row, dict) and row.get("verified_at_utc")}
    for method in ("v51", "v52"):
        for path in sorted((Path(root) / V.OUT_NAME / (method + "_sets")).glob("*.json")):
            if path.stem >= HOLDOUT_START:
                continue
            obs = R.observed(root, path.stem, method, now, dated_finals)
            if method == "v51" and obs["status"] == "unreconstructable_record":
                obs = _legacy_v51_observation(root, path, now, dated_finals)
            grade = obs.get("grade") or {}
            counts["/".join([method, obs["status"], grade.get("status", "ungraded")])] += 1
            if grade.get("status") != "verified" or grade["hit"]:
                continue
            rec = R.read(path)
            actual = tuple(C.parse(score) for score in grade["actual"])
            lines = [(C.parse(a), C.parse(b)) for a, b, _ in obs["five"]]
            covered = [actual[i] in {line[i] for line in lines} for i in (0, 1)]
            fixtures = rec["fixtures"]
            grids = []
            for leg in fixtures:
                try:
                    # The frozen writers round each of 121 cells to six
                    # decimal places. Bound normalization by that precision.
                    grids.append(checked_grid(leg.get(method + "_grid"),
                                              rounding_tolerance=C.G ** 2 * 0.5e-6 + 1e-12))
                except (TypeError, ValueError):
                    grids.append(None)
            ranks = {
                "first_rank": score_rank(grids[0], actual[0]) if grids[0] is not None else None,
                "second_rank": score_rank(grids[1], actual[1]) if grids[1] is not None else None,
                "joint_rank": None, "actual_joint_probability": None,
            }
            if all(q is not None for q in grids):
                audit = failure_ranks(*grids, *actual, lines)
                ranks.update({key: audit[key] for key in ranks})
            quality = [(leg.get("v51_evidence") or {}).get("evidence_quality") for leg in fixtures]
            reports.append({
                "day": path.stem, "method": method, "fixtures": obs["fixture_ids"],
                "archive_protocol": "legacy_v51_lock" if obs["status"] == "legacy_issued" else "shared_cutoff",
                "actual_regulation_scores": grade["actual"], **ranks,
                "joint_probability_scope": "independent retained six-decimal model grids",
                "individual_score_coverage": covered, "both_scores_present": all(covered),
                "failure_pattern": "combination_not_selected" if all(covered) else "one_or_both_leg_scores_absent",
                "evidence_quality": quality,
                "missing_evidence": [entry.get("missing") if entry else None for entry in quality],
                "missing_fields": [
                    [field for field, value in ((method + "_grid", q), ("v51_evidence", leg.get("v51_evidence")))
                     if value is None] for leg, q in zip(fixtures, grids)
                ],
                "xg_error": None, "calibration_error": None, "pair_selection_error": None,
                "data_collection_error": None, "unusual_events": None,
                "cause": "unattributed",
            })
    return {"scope": "verified frozen V51/V52 daily records before V52.2 seal", "status": "measured",
            "archive_statuses": dict(sorted(counts.items())), "verified_misses": reports}


def match_grid_comparison(methods, baseline):
    """Compare supplied authenticated grids on the common fixture and cutoff cohort."""
    arms, keys = {}, None
    for name, rows in methods.items():
        index = {}
        for row in rows:
            key = (str(row["fixture_id"]), row["cutoff"])
            if key in index:
                raise ValueError("duplicate fixture and cutoff")
            index[key] = row
        arms[name] = index
        keys = set(index) if keys is None else keys & index.keys()
    if baseline not in arms:
        raise ValueError("baseline must be supplied")
    blocks = defaultdict(lambda: defaultdict(list))
    for key in sorted(keys):
        reference = arms[baseline][key]
        cell = C.cell(tuple(reference["actual"]))
        base = log_loss(float(checked_grid(reference["grid"])[cell]))
        for name, rows in arms.items():
            row = rows[key]
            if tuple(row["actual"]) != tuple(reference["actual"]) or row["day"] != reference["day"]:
                raise ValueError("arms disagree on outcome or Sydney day")
            loss = log_loss(float(checked_grid(row["grid"])[cell]))
            blocks[name][row["day"]].append(loss - base)
    report = {}
    for name, rows in arms.items():
        by_day = {day: float(np.mean(values)) for day, values in blocks[name].items()}
        report[name] = {
            "available_matches": len(rows),
            "matched": single_match_metrics(rows[key] for key in sorted(keys)),
            "day_mean_log_loss_difference": float(np.mean(list(by_day.values()))) if by_day else None,
            "paired_day_block_ci95": calendar_block_interval(by_day),
        }
    return {"status": "measured" if keys else "blocked_no_common_cohort", "baseline": baseline,
            "common_matches": len(keys), "methods": report}


CALIBRATION_ARMS = {
    "baseline": (),
    "temperature": (0,),
    "draw_and_zero_zero": (0, 1, 2),
    "conditional": tuple(range(len(C.FEATURES))),
}


def _calibrated_rows(rows, source, params):
    return [{
        "fixture_id": r["fid"], "cutoff": r["cutoff"], "day": r["day"], "actual": r["actual"],
        "grid": C.apply(r[source], r["core"], params), "league": r.get("league"),
        "data_completeness": "core_evidence" if r["core"] else "limited_evidence",
        "home_strength_band": r.get("home_strength_band"),
        "away_strength_band": r.get("away_strength_band"),
    } for r in rows]


def frozen_reference_calibration(rows):
    """Descriptive archived comparisons, with V52 cohort coverage explicit."""
    rows = [r for r in rows if r["day"] < HOLDOUT_START]
    methods = {source: _calibrated_rows(
        (r for r in rows if r.get(source) is not None), source, np.zeros(len(C.FEATURES))
    ) for source in ("v51", "market", "v52")}
    return {
        "scope": "frozen forecast diagnostics before the V52.2 seal",
        "v51_market": match_grid_comparison({name: methods[name] for name in ("v51", "market")}, "v51"),
        "official_v52_comparison": match_grid_comparison(methods, "v52"),
    }


def nested_calibration(rows, *, source="v52", minimum_training=200, inner_days=3):
    """Prespecified score-loss ablations on official frozen development grids.

    Each inner day uses only verified earlier receipts. Its losses become
    available for outer selection only when all inner outcomes were verified
    before the outer cutoff. Candidate-level diagnostics have no daily claim.
    """
    if minimum_training < 1 or inner_days < 1:
        raise ValueError("positive training and inner validation requirements")
    by_day = defaultdict(list)
    for r in rows:
        if r["day"] < HOLDOUT_START and r.get(source) is not None:
            by_day[r["day"]].append(r)

    predictions, history, evaluated, skipped = defaultdict(list), [], [], Counter()
    train_rows = [r for batch in by_day.values() for r in batch]
    for day, test in sorted(by_day.items()):
        cutoff = min(r["cutoff"] for r in test)
        train = [r for r in train_rows if r["day"] < day and r["verified"] < cutoff and r["issued"] < cutoff]
        if len(train) < minimum_training:
            skipped["training"] += 1
            continue

        inner = [fold for fold in history if fold["verified_by"] < cutoff][-inner_days:]
        candidates = {}
        losses = {}
        for name, terms in CALIBRATION_ARMS.items():
            params = C.fit(train, source, active=terms, min_games=minimum_training) if terms else np.zeros(len(C.FEATURES))
            scored = _calibrated_rows(test, source, params)
            candidates[name] = scored
            losses[name] = float(np.mean([log_loss(float(r["grid"][C.cell(tuple(r["actual"]))])) for r in scored]))
        history.append({"verified_by": max(r["verified"] for r in test), "losses": losses})

        if len(inner) < inner_days:
            skipped["inner_validation"] += 1
            continue
        # Dict order puts the baseline first on exact ties.
        selected = min(CALIBRATION_ARMS, key=lambda name: math.fsum(f["losses"][name] for f in inner))
        for name, scored in candidates.items():
            predictions[name].extend(scored)
        predictions["nested_selection"].extend(candidates[selected])
        evaluated.append({"day": day, "training_matches": len(train), "test_matches": len(test),
                          "inner_validation_days": len(inner), "selected": selected})

    return {
        "status": "development_measured" if evaluated else "blocked_insufficient_chronological_data",
        "source": source, "input_matches": len(train_rows), "input_days": len(by_day),
        "minimum_training_matches": minimum_training, "required_inner_days": inner_days,
        "skipped_days": dict(skipped), "outer_folds": evaluated,
        "metrics": match_grid_comparison(predictions, "baseline") if evaluated else None,
    }
