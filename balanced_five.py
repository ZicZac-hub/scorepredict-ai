"""Five lines that do not all lean on one team. One rule, shared by V68 (its issued five) and V65 (shown beside the official five).

The grids are taken as they are: no chance is tilted. The rule only chooses among the likeliest pairs of exact scores:

    a. in neither match may all five lines need the same result;
    b. in neither match may one team stand on zero goals in all five lines.

It takes the likeliest five that meet both, with at most two of the five likeliest replaced by pairs ranked 6 to 40. When that
costs more than the caller allows, it asks for a alone. When that is too dear as well it gives None, and the caller keeps the
rule it had. A line that "10 or more goals" could outrank is never used. No file, clock, network or engine is opened here.
"""
from itertools import combinations

import numpy as np

import v65_model as X

VERSION = "balanced-1"
KEEP = .925                                  # what the five must keep of the five likeliest lines' chance
SWAPS, DEEPEST = 2, 40
BOTH, RESULT, OTHERWISE = "both teams", "result only", "rule B"


def ranked(a, b, most):
    """The ``most`` likeliest of the 10,000 exact pairs: (chance, first score, second score), ties in the order of the scores."""
    a, b, n = X.grid(a), X.grid(b), X.G - 1
    chance = np.multiply.outer(a[:n, :n], b[:n, :n])
    least = np.partition(chance, -most, axis=None)[-most]
    rows = [(float(a[h, k]*b[i, j]), (int(h), int(k)), (int(i), int(j))) for h, k, i, j in np.argwhere(chance >= least)]
    return sorted((r for r in rows if r[0] > 0), key=lambda r: (-r[0], r[1], r[2]))[:most]


def tail(a, b):
    """The largest chance of a pair with a "10 or more" cell in it. No line may be less likely than that."""
    a, b = X.grid(a), X.grid(b)
    return max(float(a[~X.EXACT].max()*b.max()), float(b[~X.EXACT].max()*a.max()))


def result(score):
    return (score[0] > score[1]) - (score[0] < score[1])


def one_sided(rows, zero=True):
    """Do all lines need one result in a match, or (``zero``) keep one team without a goal? ``rows``: (chance, first score, second score)."""
    for i in (1, 2):
        if len({result(r[i]) for r in rows}) == 1 or zero and any(all(r[i][side] == 0 for r in rows) for side in (0, 1)):
            return True
    return False


def likeliest(a, b, zero):
    """The likeliest five that are not one-sided, best first, or None."""
    order, edge = ranked(a, b, DEEPEST), tail(a, b)
    base, later, best = order[:5], [r for r in order[5:] if r[0] > edge], None
    for n in range(SWAPS + 1):
        for gone in combinations(range(5), n):
            kept = [r for k, r in enumerate(base) if k not in gone]
            for come in combinations(later, n):
                total = sum(r[0] for r in (*kept, *come))
                if (best is None or total > best[0] + 1e-15) and not one_sided([*kept, *come], zero):
                    best = total, [*kept, *come]
                    if n == 1:
                        break                    # later pairs are less likely, so none after this one is better
    return best and sorted(best[1], key=lambda r: (-r[0], r[1], r[2]))


def five(a, b, keep=KEEP, floor=.05):
    """(five lines, BOTH or RESULT), or (None, OTHERWISE): the caller then keeps its present rule."""
    base = ranked(a, b, 5)
    if len(base) == 5 and base[4][0] > tail(a, b):
        least = max(keep*sum(r[0] for r in base), floor) - 1e-15
        for step, zero in ((BOTH, True), (RESULT, False)):
            rows = likeliest(a, b, zero)
            if rows and sum(r[0] for r in rows) >= least:
                return rows, step
    return None, OTHERWISE
