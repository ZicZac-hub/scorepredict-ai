"""Research-only conditional score-shape calibration of frozen V52 grids.

Adjust the distribution *within* each W/D/L outcome, never its probability.
Fit only earlier, verified matches, using a fixed shrinkage and bounded ratios.
Do not interpret the folded 10+ row/column as exact scores. This challenger is
never a production routing decision and never rewrites an existing forecast.
"""
from collections import Counter
import numpy as np

NAME = "H_conditional_score_shape_v1"
MIN_GAMES = 200
MIN_DAYS = 5
MIN_VALIDATION = 50
PRIOR = 30.0
MIN_GAIN = 0.001
G = 11
H, A = np.indices((G, G))
EXACT = (H < G - 1) & (A < G - 1)
OUTCOMES = (H > A, H == A, H < A)
# Symmetric winner-relative groups, plus distinct draw shapes. The 2-0 family
# and 2-2 family can move separately, without forcing any particular score.
GROUPS = (
    EXACT & (H == A) & (H == 0),
    EXACT & (H == A) & (H == 1),
    EXACT & (H == A) & (H >= 2),
    EXACT & (np.abs(H - A) == 1),
    EXACT & (np.abs(H - A) >= 2) & (np.minimum(H, A) == 0),
    EXACT & (np.abs(H - A) >= 2) & (np.minimum(H, A) > 0),
)
GROUP_NAMES = ("draw_zero", "draw_one", "draw_two_plus", "win_by_one",
               "win_by_two_plus_clean", "win_by_two_plus_both_score")


def grid(q):
    q = np.asarray(q, dtype=float)
    if q.shape != (G, G) or not np.isfinite(q).all() or (q < 0).any():
        raise ValueError("invalid_grid")
    mass = float(q.sum())
    if not 0.999 <= mass <= 1.001:
        raise ValueError("invalid_mass")
    return q / mass


def fit(rows):
    """Rows: (Sydney day, frozen grid, actual (h,a)); caller authenticates times."""
    observed = np.zeros(len(GROUPS))
    expected = np.zeros(len(GROUPS))
    for _, raw, (h, a) in rows:
        q = grid(raw)
        if not 0 <= h < G - 1 or not 0 <= a < G - 1:
            continue
        mask = OUTCOMES[0 if h > a else 1 if h == a else 2] & EXACT
        mass = float(q[mask].sum())
        if mass <= 0:
            continue
        for i, group in enumerate(GROUPS):
            observed[i] += bool(group[h, a])
            expected[i] += float(q[mask & group].sum()) / mass
    ratios = (observed + PRIOR) / (expected + PRIOR)
    return np.clip(ratios, 0.75, 1.35)


def apply(raw, ratios):
    q = grid(raw)
    ratios = np.asarray(ratios, dtype=float)
    if ratios.shape != (len(GROUPS),) or not np.isfinite(ratios).all() or (ratios <= 0).any():
        raise ValueError("invalid_ratios")
    out = q.copy()
    for group, ratio in zip(GROUPS, ratios):
        out[group] *= ratio
    # Folded tail cells are untouched; preserve each outcome's exact-cell mass.
    for outcome in OUTCOMES:
        mask = outcome & EXACT
        old, new = float(q[mask].sum()), float(out[mask].sum())
        if new > 0:
            out[mask] *= old / new
    return out


def losses(rows, ratios=None):
    scores = []
    for _, q, (h, a) in rows:
        if not 0 <= h < G - 1 or not 0 <= a < G - 1:
            continue
        p = grid(q) if ratios is None else apply(q, ratios)
        scores.append(-np.log(max(float(p[h, a]), 1e-12)))
    return scores


def calibrate(rows):
    """Chronological internal gate; no candidate until enough earlier data.
    The gate is a development check, NOT proof of prospective improvement.
    """
    rows = [r for r in rows if all(0 <= x < G - 1 for x in r[2])]
    days = sorted({r[0] for r in rows})
    meta = {"training_games": len(rows), "training_days": len(days),
            "research_only": True, "status": "insufficient_history"}
    if len(rows) < MIN_GAMES or len(days) < MIN_DAYS:
        return None, meta
    split = days[max(1, int(len(days) * 0.7))]
    train = [r for r in rows if r[0] < split]
    valid = [r for r in rows if r[0] >= split]
    meta.update(fit_games=len(train), validation_games=len(valid), validation_from=split)
    if len(train) < 100 or len(valid) < MIN_VALIDATION:
        return None, meta
    before = losses(valid)
    after = losses(valid, fit(train))
    gain = float(np.mean(np.asarray(before) - np.asarray(after)))
    meta["validation_log_loss_gain"] = round(gain, 6)
    if gain < MIN_GAIN:
        meta["status"] = "chronological_gate_failed"
        return None, meta
    params = fit(rows)
    meta.update(status="shadow_eligible", ratios=dict(zip(GROUP_NAMES, map(float, params))))
    return params, meta


def five_lines(qa, qb):
    """Exactly five highest-probability distinct joint *exact* outcomes.
    No folded tail labels; use a deterministic tie break. A grid pair with fewer than
    five possible exact outcomes is refused, never padded with impossible ones.
    """
    def top(q):
        q = grid(q)
        cells = [(float(q[h, a]), (h, a)) for h in range(G - 1) for a in range(G - 1)]
        return sorted(cells, key=lambda x: (-x[0], x[1]))[:5]
    joint = [(pa * pb, a, b) for pa, a in top(qa) for pb, b in top(qb)]
    best = sorted(joint, key=lambda x: (-x[0], x[1], x[2]))[:5]
    if len(best) != 5 or not all(np.isfinite(p) and p > 0 for p, _, _ in best):
        raise ValueError("fewer_than_five_possible_scores")
    return [(a, b) for _, a, b in best]


def training_rows(graded, finals, day, cutoff, utc, *, reasons=None, with_source=False):
    """Use the existing hash/identity/settlement grader; additionally demand
    a receipt time, correction effective time, earlier Sydney day, no
    duplicate physical fixtures, and a real frozen V52 grid.

    With source metadata, keep the frozen record and the time at which the
    actual score became usable. Apply narrower cohort rules AFTER deduplication.
    """
    eligible = []
    counts = Counter()
    if reasons is None:
        reasons = Counter()
    for entry in graded:
        try:
            rec = entry["record"]
            leg = rec["fixture"]
            fid = str(leg["fixture_id"])
            result = finals.get(("API-Football", fid)) or {}
            d = rec["sydney_date"]
            state = entry["leg_state"]
            kickoff = utc(leg["kickoff_utc"])
            if state["state"] != "verified":
                reason = state.get("reason") or state["state"]
            elif rec.get("status") != "frozen" or rec.get("prospective") is not True:
                reason = "not_prospective"
            elif not utc(rec["predicted_at_utc"]) < kickoff < cutoff:
                reason = "invalid_lock_order"
            elif not result.get("verified_at_utc"):
                reason = "missing_receipt"
            elif not kickoff < utc(result["verified_at_utc"]) <= cutoff:
                reason = "receipt_outside_cutoff"
            elif result.get("corrected_at_utc") and utc(result["corrected_at_utc"]) > cutoff:
                reason = "later_correction"
            elif d >= day:
                reason = "same_or_future_day"
            else:
                h, a = map(int, entry["final"].split("-"))
                q = grid(rec["v52_grid"])
                counts[fid] += 1
                if not (0 <= h < 10 and 0 <= a < 10):
                    reasons["folded_actual"] += 1
                    continue
                row = (d, q, (h, a))
                if with_source:
                    received = utc(result["verified_at_utc"])
                    corrected = result.get("corrected_at_utc")
                    available = max(received, utc(corrected)) if corrected else received
                    row = (row, rec, available)
                eligible.append((fid, row))
                continue
            reasons[reason] += 1
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
            reasons["malformed_or_invalid_grid"] += 1
    for fid, *_ in eligible:
        if counts[fid] > 1:
            reasons["duplicate_fixture"] += 1
    return [row for fid, row in eligible if counts[fid] == 1]
