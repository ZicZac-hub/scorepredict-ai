"""V65's own mathematics. No file, clock, network or engine is imported here.

V65 combines two complete score grids of one match, V63's and V64's, before any line is chosen. Two forms
were written into ``research/v65/protocol.json`` before either was scored:

    log_linear   q(h, a)  proportional to  v63(h, a)**a * v64(h, a)**b
    linear       q(h, a)  =  a*v63(h, a) + b*v64(h, a),  a + b = 1

Both engines read the same bookmakers, so their agreement is not two independent opinions. Multiplying them
as such (``a = b = 1`` in the first form) would count that evidence twice. The weights are fitted on earlier
out-of-sample forecasts (``v65_train``), may be zero, and are frozen in ``data/v65/weights.json`` before use.

The five lines are the likeliest of the 10,000 exact pairs of two such grids. The two matches are treated
as independent: the joint chance of a line is the product of its two chances.
"""
import math

import numpy as np

G = 11                                   # 0 to 9 goals exactly, and one last "10 or more" row and column
H, A = np.indices((G, G))
EXACT = (H < G - 1) & (A < G - 1)
FLOOR = 1e-15
PARTS = ("v63", "v64")
BAD = (ArithmeticError, AttributeError, IndexError, KeyError, TypeError, ValueError)


def grid(q):
    """A checked 11 by 11 probability grid, mass one including the "10 or more" cells. Never repaired."""
    q = np.asarray(q, dtype=float)
    if q.shape != (G, G) or not np.isfinite(q).all() or (q < 0).any() or not .999 <= float(q.sum()) <= 1.001:
        raise ValueError("invalid probability grid")
    return q / q.sum()


FORMS = ("linear", "log_linear")


def checked(form, weights):
    """The two weights, checked. Negative, missing or infinite ones are refused, never repaired."""
    out = {k: float(weights[k]) for k in PARTS}
    if form not in FORMS or any(not math.isfinite(w) or w < 0 or w > 3 for w in out.values()) or not sum(out.values()) > .2:
        raise ValueError("unusable combination weights")
    if form == "linear" and abs(sum(out.values()) - 1) > 1e-9:
        raise ValueError("a linear combination must sum to one")
    return out


def combine(v63, v64, form, weights):
    """The combined grid of one match."""
    w, a, b = checked(form, weights), grid(v63), grid(v64)
    if form == "linear":
        return grid(w["v63"]*a + w["v64"]*b)
    z = w["v63"]*np.log(np.maximum(a, FLOOR)) + w["v64"]*np.log(np.maximum(b, FLOOR))
    q = np.exp(z - z.max())
    return grid(q / q.sum())


def shares(form, weights):
    """What part of the combination each engine supplies. Not a claim that the two are independent."""
    w = checked(form, weights)
    total = sum(w.values())
    return {k: w[k]/total for k in PARTS}


def moved(before, after):
    """Total variation between two grids: the chance mass that lies on different scores."""
    return float(.5*np.abs(grid(before) - grid(after)).sum())


def lines(a, b, k=5):
    """The ``k`` likeliest of all 10,000 exact pairs, or None when a "10 or more" cell could outrank one."""
    a, b = grid(a), grid(b)
    pa, pb = (np.where(EXACT, q, 0.).ravel() for q in (a, b))
    joint = np.outer(pa, pb).ravel()
    at = np.argsort(-joint, kind="stable")[:8*k]
    best = sorted(((float(joint[i]), divmod(int(i)//(G*G), G), divmod(int(i) % (G*G), G)) for i in at),
                  key=lambda x: (-x[0], x[1], x[2]))[:k]
    tail = max(float(a[~EXACT].max()*b.max()), float(b[~EXACT].max()*a.max()))
    if len(best) != k or best[-1][0] <= 0 or best[-1][0] <= tail:
        return None
    return best


def joint_rank(a, b, real_a, real_b):
    """How many exact pairs were called likelier than the real one, plus one, and the real one's chance."""
    a, b = grid(a), grid(b)
    p = float(a[real_a]*b[real_b])
    return int((np.outer(a[EXACT], b[EXACT]) > p*(1 + 1e-12)).sum()) + 1, p


def text(score):
    return f"{score[0]}-{score[1]}"


def cell(score):
    """A stored final as a grid cell; ten or more goals fall into the last one."""
    return tuple(min(G - 1, int(n)) for n in str(score).split("-"))


def tilt(q, home=0., away=0., most=6):
    """Each goal of a side made more or less likely by a factor exp(x), counted to ``most``."""
    z = np.log(np.maximum(grid(q), FLOOR)) + home*np.minimum(H, most) + away*np.minimum(A, most)
    out = np.exp(z - z.max())
    return grid(out/out.sum())


# ------------------------------------------------------------------ fitting (numpy only)

def pooled(logs, w):
    """``logs``: (matches, 2, 11, 11). The pooled grids of all matches at once."""
    z = np.einsum("k,nkij->nij", np.asarray(w, dtype=float), logs)
    q = np.exp(z - z.max((1, 2), keepdims=True))
    return q/q.sum((1, 2), keepdims=True)


def fit(logs, scores, *, to_one=20., to_incumbent=5., steps=60):
    """Exponents that maximise the penalised log likelihood, by projected Newton steps.

    The problem is convex: the pool's log likelihood is concave in the exponents. ``to_one`` pulls towards
    a + b = 1, ``to_incumbent`` towards V63 alone. Both are measured in matches. Two starts must agree."""
    logs, scores = np.asarray(logs, dtype=float), np.asarray(scores, dtype=int)
    n = len(scores)
    if n == 0 or logs.shape != (n, 2, G, G) or not np.isfinite(logs).all():
        raise ValueError("no usable training matches")
    real = logs[np.arange(n), :, scores[:, 0], scores[:, 1]].sum(0)
    ones, home = np.ones(2), np.array([1., 0.])

    def cost(w):
        z = np.einsum("k,nkij->nij", w, logs)
        top = z.max((1, 2))
        total = (np.log(np.exp(z - top[:, None, None]).sum((1, 2))) + top).sum() - real@w
        return total + to_one*(w.sum() - 1)**2 + to_incumbent*((w - home)**2).sum()

    found = []
    for start in (np.array([1., 0.]), np.array([.2, .8])):
        w = start.copy()
        for _ in range(steps):
            q = pooled(logs, w)
            mean = np.einsum("nij,nkij->nk", q, logs)
            second = np.einsum("nij,nkij,nlij->kl", q, logs, logs) - mean.T@mean
            slope = mean.sum(0) - real + 2*to_one*(w.sum() - 1)*ones + 2*to_incumbent*(w - home)
            bend = second + 2*to_one*np.outer(ones, ones) + 2*to_incumbent*np.eye(2)
            held = (w <= 0) & (slope > 0)                  # an exponent at zero that wants to go below it
            free = ~held
            move = np.zeros(2)
            if free.any():
                move[free] = np.linalg.solve(bend[np.ix_(free, free)], slope[free])
            size, now = 1., cost(w)
            while size > 1e-6 and cost(np.maximum(w - size*move, 0)) > now + 1e-12:
                size /= 2
            new = np.maximum(w - size*move, 0)
            if np.abs(new - w).max() < 1e-9:
                w = new
                break
            w = new
        found.append((float(cost(w)), w))
    if np.abs(found[0][1] - found[1][1]).max() > 1e-4:
        raise RuntimeError("the combination did not settle on one answer")
    best = min(found, key=lambda x: x[0])[1]
    return {k: round(float(x), 5) for k, x in zip(PARTS, best)}
