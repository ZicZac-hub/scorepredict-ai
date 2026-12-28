"""V65.1's own mathematics: arms, tilts, five lines and what they rest on. No file, clock or network is used here.

One match has one checked 11 by 11 grid per arm, with the "10 or more" row and column. One pair of matches has exactly five
different lines per arm. An arm is one change against V65 and nothing else, so each change has its own record:

    control      V65's grid (0.65 V63 + 0.35 V64) and the five likeliest pairs
    cap3         V65's grid, and no score of one match on more than three lines
    blend_40_60  0.40 V63 + 0.60 V64, registered on 28 December 2026
    intel        V65's grid tilted by the football blocks, with coefficients fitted on earlier matches
    v63, v64     the two engines alone, for comparison

``MAIN`` names the arm that counts as V65.1's forecast. It is set by the rule in ``research/v65_1/protocol.json``.
"""
import math

import numpy as np

import v65_model as X

VERSION = "v65.1-model-1"
CHALLENGER = {"v63": .4, "v64": .6}
CAP = 3
CELLS = np.argwhere(X.EXACT)


def tilt(q, home, away, most=6):
    """Each goal of a side made likelier by exp(x), counted to ``most``. The mass stays one, the tails stay in the grid."""
    if not all(math.isfinite(float(x)) for x in (home, away)):
        raise ValueError("a tilt must be a finite number")
    return X.tilt(q, float(home), float(away), most)


def ranked(a, b, most=400):
    """The ``most`` likeliest of the 10,000 exact pairs: [(chance, first score, second score)], ties by score."""
    a, b = X.grid(a), X.grid(b)
    pa, pb = (np.where(X.EXACT, q, 0.).ravel() for q in (a, b))
    joint = np.outer(pa, pb).ravel()
    most = min(most, joint.size)
    near = np.argpartition(-joint, most - 1)[:most]
    near = np.flatnonzero(joint >= joint[near].min()) if most < joint.size else near          # ties at the edge are all kept, so the order is fixed
    rows = [(float(joint[i]), divmod(int(i)//(X.G*X.G), X.G), divmod(int(i) % (X.G*X.G), X.G)) for i in near]
    return sorted((r for r in rows if r[0] > 0), key=lambda r: (-r[0], r[1], r[2]))[:most]


def tail(a, b):
    """The largest chance of a pair with a folded "10 or more" cell. No line may be less likely than that."""
    a, b = X.grid(a), X.grid(b)
    return max(float(a[~X.EXACT].max()*b.max()), float(b[~X.EXACT].max()*a.max()))


def five(a, b, cap=None):
    """Exactly five different lines, or None. ``cap``: most lines on which one score of one match may stand.

    With a cap the best set is found exactly: the greedy choice can be beaten when two scores compete for one place."""
    rows = ranked(a, b, 400 if cap else 5)
    if cap:
        rows = _capped(rows, cap)
    if not rows or len(rows) != 5 or len({r[1:] for r in rows}) != 5 or rows[-1][0] <= tail(a, b):
        return None
    return rows


def _capped(rows, cap):
    """The five rows with the largest sum in which no first and no second score appears more than ``cap`` times."""
    best, high = None, -1.
    chances = [r[0] for r in rows]

    def search(start, chosen, total):
        nonlocal best, high
        need = 5 - len(chosen)
        if need == 0:
            if total > high + 1e-15:
                best, high = list(chosen), total
            return
        for i in range(start, len(rows) - need + 1):
            if total + sum(chances[i:i + need]) <= high + 1e-15:
                return                                         # sorted: nothing later can catch up
            row = rows[i]
            if sum(c[1] == row[1] for c in chosen) < cap and sum(c[2] == row[2] for c in chosen) < cap:
                search(i + 1, [*chosen, row], total + row[0])
    search(0, [], 0.)
    return best


def describe(a, b, lines):
    """What the five lines rest on: their chance, the gap to the sixth pair, how varied they are."""
    order = ranked(a, b, 11)
    taken = {r[1:] for r in lines}
    first, second = ([r[i] for r in lines] for i in (1, 2))
    top = sum(r[0] for r in order[:5])
    return {"coverage": sum(r[0] for r in lines), "fifth": lines[-1][0], "sixth": next((r[0] for r in order if r[1:] not in taken), None),
            "ranks_6_to_10": sum(r[0] for r in order[5:10]), "different_scores": [len(set(first)), len(set(second))],
            "most_repeated": max(max(first.count(s) for s in first), max(second.count(s) for s in second)), "given_up_for_variety": max(top - sum(r[0] for r in lines), 0.)}


def text(lines):
    return [[X.text(r[1]), X.text(r[2])] for r in lines]


def arms(v63, v64, moves=None):
    """{arm: grid} of one match. ``moves``: (home, away) tilt of the football blocks, or None.

    Without V64's answer the arms that need it fall back to V63's grid, like V65. ``degraded`` in the record says so."""
    v63 = X.grid(v63)
    control = v63 if v64 is None else X.combine(v63, v64, "linear", {"v63": .65, "v64": .35})
    out = {"control": control, "cap3": control, "blend_40_60": v63 if v64 is None else X.combine(v63, v64, "linear", CHALLENGER), "v63": v63}
    if v64 is not None:
        out["v64"] = X.grid(v64)
    if moves is not None:
        out["intel"] = tilt(control, *moves)
    return out


CAPPED = {"cap3": CAP}


def pair(first, second):
    """{arm: {lines, chances, about}} for two matches' arms. An arm without five proper lines says why."""
    out = {}
    for arm in first:
        if arm not in second:
            continue
        lines = five(first[arm], second[arm], CAPPED.get(arm))
        out[arm] = {"lines": None, "why": "ten or more goals could outrank a line"} if lines is None else {
            "lines": text(lines), "chances": [round(r[0], 9) for r in lines], **{k: round(v, 9) if isinstance(v, float) else v for k, v in describe(first[arm], second[arm], lines).items()}}
    return out


def sensitivity(grids_a, grids_b):
    """How the five lines change when the grids do: every pair of alternative grids against the first of each list."""
    base = five(grids_a[0], grids_b[0])
    if base is None:
        return None
    want, shared, mass = {r[1:] for r in base}, [], []
    for a, b in zip(grids_a[1:], grids_b[1:]):
        other = five(a, b)
        if other:
            shared.append(len(want & {r[1:] for r in other}))
            qa, qb = X.grid(a), X.grid(b)
            mass.append(sum(float(qa[r[1]]*qb[r[2]]) for r in base))
    return {"variants": len(shared), "lines_kept_at_least": min(shared, default=None), "lines_kept_mean": round(sum(shared)/len(shared), 3) if shared else None,
            "coverage_lowest": round(min(mass), 6) if mass else None, "coverage_highest": round(max(mass), 6) if mass else None}


def table(grids):
    """Coverage of every pair of these matches at once: ``(matches, matches)``, zero where no five proper lines exist.

    The five likeliest pairs of two matches always lie among the 25 products of their five likeliest scores, so each
    grid is read once and all pairs are worked out together."""
    grids = np.array([X.grid(q) for q in grids]).reshape(-1, X.G, X.G)
    inside = np.where(X.EXACT, grids, 0.).reshape(len(grids), -1)
    top = -np.sort(-inside, 1)[:, :5]
    edge, high = np.where(X.EXACT, 0., grids).max((1, 2)), grids.max((1, 2))
    best = -np.sort(-(top[:, None, :, None]*top[None, :, None, :]).reshape(len(grids), len(grids), 25), 2)[:, :, :5]
    bound = np.maximum(edge[:, None]*high[None], edge[None]*high[:, None])
    return np.where(best[:, :, 4] > np.maximum(bound, 0), best.sum(2), 0.)


# ------------------------------------------------------------------ fitting (numpy only)

def _mixed(logs, w):
    z = np.einsum("nk,nkij->nij", w, logs) if w.ndim == 2 else np.einsum("k,nkij->nij", w, logs)
    q = np.exp(z - z.max((1, 2), keepdims=True))
    return q/q.sum((1, 2), keepdims=True)


def pool(logs, score, prior, ridge, steps=60):
    """Exponents of a log-linear pool, pulled towards ``prior`` with ``ridge`` matches' worth. ``logs``: (matches, parts, 11, 11).

    Concave, so Newton steps find the one optimum. No matches: the prior itself."""
    prior = np.asarray(prior, dtype=float)
    w, n = prior.copy(), len(score)
    if n == 0:
        return w
    real = logs[np.arange(n), :, score[:, 0], score[:, 1]].sum(0)
    for _ in range(steps):
        q = _mixed(logs, w)
        mean = np.einsum("nij,nkij->nk", q, logs)
        bend = np.einsum("nij,nkij,nlij->kl", q, logs, logs) - mean.T@mean + 2*ridge*np.eye(len(w))
        move = np.linalg.solve(bend, real - mean.sum(0) - 2*ridge*(w - prior))
        w = w + np.clip(move, -.5, .5)
        if np.abs(move).max() < 1e-9:
            break
    return w


def slope(logs, home, away, score, ridge, steps=40):
    """Coefficients of a goal tilt: ``home@w`` for the home side, ``away@w`` for the away side. ``logs``: (matches, 11, 11)."""
    w, n = np.zeros(home.shape[1]), np.arange(len(score))
    if len(score) == 0:
        return w
    th, ta = np.minimum(X.H, 6).astype(float), np.minimum(X.A, 6).astype(float)
    for _ in range(steps):
        q = tilted(logs, home@w, away@w)
        eh, ea = (q*th).sum((1, 2)), (q*ta).sum((1, 2))
        vh, va, c = (q*th*th).sum((1, 2)) - eh*eh, (q*ta*ta).sum((1, 2)) - ea*ea, (q*th*ta).sum((1, 2)) - eh*ea
        up = home.T@(th[score[n, 0], score[n, 1]] - eh) + away.T@(ta[score[n, 0], score[n, 1]] - ea) - 2*ridge*w
        cross = (home*c[:, None]).T@away
        bend = (home*vh[:, None]).T@home + (away*va[:, None]).T@away + cross + cross.T + 2*ridge*np.eye(len(w))
        move = np.linalg.solve(bend, up)
        w = w + np.clip(move, -.5, .5)
        if np.abs(move).max() < 1e-9:
            break
    return w


def tilted(logs, home, away):
    z = logs + home[:, None, None]*np.minimum(X.H, 6) + away[:, None, None]*np.minimum(X.A, 6)
    q = np.exp(z - z.max((1, 2), keepdims=True))
    return q/q.sum((1, 2), keepdims=True)
