"""Research-only exact five doubles and conditional goal-margin probabilities."""

from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from itertools import combinations, product
from math import fsum
from zoneinfo import ZoneInfo

import numpy as np


VERSION = "v52.5-conditional-margin-shadow-v1"
SYDNEY = ZoneInfo("Australia/Sydney")
MIN_TRAINING_GAMES = 200
MIN_TRAINING_DAYS = 5
PSEUDO_MATCHES = 30
MASS_TOLERANCE = 1e-10


def _grid(grid):
    q = np.asarray(grid, dtype=float)
    if (q.ndim != 2 or not q.size or not np.isfinite(q).all()
            or (q < 0).any() or q.sum() > 1 + MASS_TOLERANCE):
        raise ValueError("invalid exact-score probability grid")
    return q


def explicit_grid(folded):
    """The final row and column are 'or more' buckets in V51/V52."""
    q = _grid(folded)
    if min(q.shape) < 2 or abs(q.sum() - 1) > MASS_TOLERANCE:
        raise ValueError("invalid folded probability grid")
    return q[:-1, :-1]


def _tail_bound(a, b):
    ta, tb = max(0.0, 1 - a.sum()), max(0.0, 1 - b.sum())
    return max(ta * b.max(), tb * a.max(), ta * tb)


def _top_scores(q):
    scores = ((float(q[score]), score) for score in np.ndindex(q.shape) if q[score] > 0)
    return sorted(scores, key=lambda row: (-row[0], row[1]))[:5]


def top_five(grid_a, grid_b):
    """Return five exact independent joint outcomes and their unconditional masses.

    A line below fifth place on either leg cannot reach the top five of the
    joint distribution. Any unrepresented score is bounded by all omitted mass
    on its leg. Refuse to certify a selection if that bound can reach fifth.
    """
    a, b = _grid(grid_a), _grid(grid_b)
    lines = [(sa, sb, pa * pb) for (pa, sa), (pb, sb) in product(_top_scores(a), _top_scores(b))]
    lines.sort(key=lambda row: (-row[2], row[0], row[1]))
    if len(lines) < 5 or lines[4][2] <= _tail_bound(a, b):
        raise ValueError("grid does not certify five exact outcomes")
    return tuple(lines[:5])


def coverage(lines):
    return fsum(line[2] for line in lines)


def concentration(lines):
    return [max(Counter(line[i] for line in lines).values()) for i in (0, 1)]


def _score_stats(q, score):
    if not all(0 <= g < dim for g, dim in zip(score, q.shape, strict=True)):
        return {"probability": None, "rank": None}
    p = float(q[score])
    omitted = max(0.0, 1 - q.sum())
    rank = 1 + int((q > p).sum())
    return {"probability": p, "rank": rank if p > omitted else None, "represented_rank": rank}


def actual_joint(grid_a, grid_b, actual_a, actual_b):
    """Competition rank among exact scores, with a bound if omitted mass matters."""
    a, b = _grid(grid_a), _grid(grid_b)
    first, second = _score_stats(a, tuple(actual_a)), _score_stats(b, tuple(actual_b))
    probability = rank = represented_rank = None
    if first["probability"] is not None and second["probability"] is not None:
        probability = first["probability"] * second["probability"]
        represented_rank = 1 + int((np.multiply.outer(a.ravel(), b.ravel()) > probability).sum())
        if probability > _tail_bound(a, b):
            rank = represented_rank
    return {"legs": [first, second], "probability": probability, "rank": rank,
            "represented_rank": represented_rank}


@dataclass(frozen=True)
class Fixture:
    fixture_id: str
    kickoff: datetime
    grid: np.ndarray
    evidence: dict
    team_keys: frozenset = frozenset()


def select_pair(fixtures, day, cutoff, lead):
    """Optimise the independent joint objective on the supplied eligible slate."""
    if cutoff.utcoffset() is None or lead.total_seconds() < 0:
        raise ValueError("invalid cutoff or lock lead")
    ordered = sorted(fixtures, key=lambda leg: (leg.kickoff, leg.fixture_id))
    if len({leg.fixture_id for leg in ordered}) != len(ordered):
        raise ValueError("duplicate eligible fixture")
    if any(leg.kickoff.utcoffset() is None or leg.kickoff.astimezone(SYDNEY).date().isoformat() != day
           or leg.kickoff <= cutoff or leg.kickoff - lead < cutoff for leg in ordered):
        raise ValueError("fixture outside the eligible cutoff or Sydney day")
    best = None
    pairs = []
    for first, second in combinations(ordered, 2):
        if first.team_keys & second.team_keys:
            continue
        try:
            lines = top_five(first.grid, second.grid)
        except ValueError:
            pairs.append({"fixture_ids": [first.fixture_id, second.fixture_id],
                          "status": "uncertified_score_tail"})
            continue
        chance = coverage(lines)
        pairs.append({"fixture_ids": [first.fixture_id, second.fixture_id], "coverage": chance,
                      "maximum_repeated_leg_scores": concentration(lines)})
        if best is None or chance > best[0]:
            best = (chance, first, second, lines)
    return best, pairs


def margin_probabilities(grid, favourite):
    """Unconditional favourite margin and clean-sheet probabilities."""
    q = _grid(grid)
    if favourite not in ("home", "away"):
        raise ValueError("unknown favourite orientation")
    favourite_grid = q if favourite == "home" else q.T
    fav, opp = np.indices(favourite_grid.shape)
    d = fav - opp
    return {
        "win_by_1": float(favourite_grid[d == 1].sum()),
        "win_by_2": float(favourite_grid[d == 2].sum()),
        "win_by_3": float(favourite_grid[d == 3].sum()),
        "win_by_4_plus": float(favourite_grid[d >= 4].sum()),
        "keep_clean_sheet": float(favourite_grid[opp == 0].sum()),
        "concede": float(favourite_grid[opp > 0].sum()),
        "fail_to_win": float(favourite_grid[d <= 0].sum()),
        "omitted_mass": max(0.0, 1 - float(q.sum())),
    }


def _strata(q):
    home, away = np.indices(q.shape)
    outcome = np.sign(home - away)
    favourite = "home" if q[outcome > 0].sum() >= q[outcome < 0].sum() else "away"
    win_p = float(q[outcome == (1 if favourite == "home" else -1)].sum())
    total = float(((home + away) * q).sum())
    difference = float(abs(((home - away) * q).sum()))
    # Coarse, predeclared splits share a pooled, outcome-specific prior.
    context = (favourite, int(win_p >= 0.60), int(total >= 2.75), int(difference >= 1.0))
    groups = np.where(home == away, np.minimum(home, 2),
                      3 + 2 * (np.minimum(abs(home - away), 4) - 1) + (np.minimum(home, away) > 0))
    return outcome, context, groups


def fit_margin(rows):
    """Estimate conditional observed/expected rates from earlier out-of-sample grids.

    Rows are (full folded grid, exact home/away result). Explicit score cells are
    learned conditional on the realised W/D/L. Folded cells stay unmodified.
    """
    counts = {}
    for folded, actual in rows:
        q = explicit_grid(folded)
        h, a = actual
        if not (0 <= h < q.shape[0] and 0 <= a < q.shape[1]):
            continue
        outcome, context, groups = _strata(q)
        wdl = int(outcome[h, a])
        same_outcome = outcome == wdl
        mass = q[same_outcome].sum()
        if mass <= 0:
            continue
        expected = np.bincount(groups[same_outcome], q[same_outcome] / mass, minlength=11)
        for key in ((wdl,), (wdl, *context)):
            observed_sum, expected_sum, n = counts.setdefault(key, [np.zeros(11), np.zeros(11), 0])
            observed_sum[groups[h, a]] += 1
            expected_sum += expected
            counts[key][2] = n + 1
    ratios = {}
    for key, (observed, expected, n) in sorted(counts.items(), key=lambda item: len(item[0])):
        prior = ratios.get(key[:1], np.ones(11))
        expected_prior = expected * PSEUDO_MATCHES / n
        denominator = expected + expected_prior
        ratio = prior.copy()
        np.divide(observed + expected_prior * prior, denominator, out=ratio, where=denominator > 0)
        ratios[key] = ratio
    return ratios


def apply_margin(folded, ratios):
    explicit = explicit_grid(folded)
    outcomes, context, groups = _strata(explicit)
    result = np.asarray(folded, dtype=float).copy()
    inner = result[:-1, :-1]
    for outcome in (-1, 0, 1):
        mask = outcomes == outcome
        ratio = ratios.get((outcome, *context), ratios.get((outcome,), np.ones(11)))
        weighted = explicit[mask] * ratio[groups[mask]]
        if weighted.sum() > 0:
            inner[mask] = weighted * (explicit[mask].sum() / weighted.sum())
    return result
