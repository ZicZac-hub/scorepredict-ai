"""The production joint selection never names a folded overflow cell.

``G - 1`` is "10 or more goals", not a literal 10, so it is a bucket of many
scorelines. The V52.5 and score-shape research arms already excluded it; the
live arm E path (``v52_model.lines_top``) did not. These tests pin the guard
and certify the top-k shortcut against exhaustive enumeration.
"""
import itertools

import numpy as np
import pytest

import v52_model as L

G = L.G
TAIL = G - 1


def _normalised(m):
    m = np.asarray(m, dtype=float)
    return m / m.sum()


def _exhaustive_top(qa, qb, n=5, exact_only=True):
    """Rank every joint cell, with no top-k shortcut at all."""
    cells = [(h, a) for h in range(G) for a in range(G)
             if not (exact_only and (h == TAIL or a == TAIL))]
    joint = [(float(qa[sa]) * float(qb[sb]), sa, sb)
             for sa, sb in itertools.product(cells, repeat=2)]
    joint.sort(key=lambda r: (-r[0], r[1], r[2]))
    return [(sa, sb) for _, sa, sb in joint[:n]]


def _tail_heavy():
    """A grid whose single most likely cell is the folded tail."""
    m = np.full((G, G), 1e-4)
    m[TAIL, 0] = 0.40
    m[TAIL, TAIL] = 0.20
    m[1, 1] = 0.12
    m[1, 0] = 0.10
    m[0, 1] = 0.08
    m[0, 0] = 0.06
    m[2, 1] = 0.02
    return _normalised(m)


def test_tail_never_selected_even_when_it_dominates():
    q = _tail_heavy()
    lines = L.lines_top(q, q)
    assert len(lines) == 5
    for sa, sb in lines:
        assert TAIL not in sa, f"folded tail named as an exact score: {sa}"
        assert TAIL not in sb, f"folded tail named as an exact score: {sb}"


def test_top_cells_default_still_reports_the_tail():
    """Audit and display callers must keep seeing the overflow mass."""
    q = _tail_heavy()
    assert (TAIL, 0) in [s for s, _ in L.top_cells(q, 3)]
    assert (TAIL, 0) not in [s for s, _ in L.top_cells(q, 3, exact_only=True)]


@pytest.mark.parametrize("seed", range(12))
def test_lines_top_matches_exhaustive_enumeration(seed):
    """The top-k shortcut is exact, not an approximation."""
    rng = np.random.default_rng(seed)
    qa = _normalised(rng.gamma(0.6, size=(G, G)))
    qb = _normalised(rng.gamma(0.6, size=(G, G)))
    assert L.lines_top(qa, qb) == _exhaustive_top(qa, qb)


def test_selection_has_no_duplicate_lines():
    rng = np.random.default_rng(99)
    for _ in range(25):
        qa = _normalised(rng.gamma(0.5, size=(G, G)))
        qb = _normalised(rng.gamma(0.5, size=(G, G)))
        lines = L.lines_top(qa, qb)
        assert len(set(lines)) == len(lines) == 5


def test_degenerate_grids_do_not_crash_or_leak_tail():
    """An all-mass-in-the-tail grid still yields five exact lines."""
    m = np.full((G, G), 1e-12)
    m[TAIL, TAIL] = 1.0
    q = _normalised(m)
    lines = L.lines_top(q, q)
    assert len(lines) == 5
    assert all(TAIL not in sa and TAIL not in sb for sa, sb in lines)
