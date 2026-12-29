"""V67's own mathematics: one grid from two engines, five lines from two grids. No file, clock, network or model here.

A grid is 11 by 11: 0 to 9 goals exactly, and a last row and column for "10 or more". It is finite, never negative and
sums to one. The last row and column keep their chance and can never be picked as an exact score.

``combine`` is the owner's formula. With ``w`` the bookmakers' weight, ``F`` the football grid, ``M`` the bookmakers' grid
and ``Q`` the scores that are reliably quoted:

    every score quoted   P(s) = (1 - w) F(s) + w M(s)
    otherwise, s in Q    P(s) = (1 - w) F(s) + w q M(s)/M(Q),  q = F(Q)
               s not in Q  P(s) = F(s)

Two predicted scores are never averaged, and no expected goal count is rounded into a score.
"""
from collections import Counter
from itertools import combinations

import numpy as np

import v65_1_model as D
import v65_model as X

G, H, A, EXACT = X.G, X.H, X.A, X.EXACT
CELLS = [(h, a) for h in range(G - 1) for a in range(G - 1)]
SIDES = {"home": H > A, "draw": H == A, "away": H < A}
RATIO = .95                                  # what a new fifth line must keep of the old one's chance
STRATEGIES = {"A": "the five likeliest", "B": "fifth line moved when all five need one result", "C": "no score on more than three lines",
              "D": "an uncovered underdog win on line five", "E": "best over the scenarios", "F": "best over uncertain goal rates"}
UNSURE = .15                                 # how far a team's log goal rate is moved up and down for F
MAIN = "B"
grid, text, cell = X.grid, X.text, X.cell


# ------------------------------------------------------------------ one match

def combine(football, market, quoted, w):
    """(the combined grid, how it was made). ``quoted``: which of the 100 exact scores the bookmakers reliably quote."""
    if not 0 < w < 1:
        raise ValueError("both engines need a positive weight")
    f, m, quoted = grid(football), grid(market), np.asarray(quoted, dtype=bool)
    if quoted.shape != (G, G) or (quoted & ~EXACT).any():
        raise ValueError("a grouped score cannot be quoted")
    if quoted[EXACT].all():
        return grid((1 - w)*f + w*m), "complete"
    inside = float(m[quoted].sum())
    if not inside > 0:
        raise ValueError("no quoted score")
    out = f.copy()
    out[quoted] = (1 - w)*f[quoted] + w*float(f[quoted].sum())*m[quoted]/inside
    return grid(out), "quoted scores"


def view(q):
    """Everything one grid says about both teams, each from its own side."""
    q = grid(q)
    total, margin = H + A, H - A
    home, away = q.sum(1), q.sum(0)
    r = lambda x: round(float(x), 6)                                                                       # noqa: E731
    best = lambda mask: max(((float(q[c]), text(c)) for c in CELLS if mask[c]), key=lambda x: (x[0], x[1]))  # noqa: E731
    chances = {k: r(q[m].sum()) for k, m in SIDES.items()}
    order = sorted(chances, key=lambda k: -chances[k])
    favourite = "home" if chances["home"] >= chances["away"] else "away"
    strong, weak = (home, away) if favourite == "home" else (away, home)
    scores = {k: dict(zip(("chance", "score"), best(m & EXACT))) for k, m in SIDES.items()}
    top = np.argsort(-np.where(EXACT, q, 0).ravel(), kind="stable")[:10]
    return {
        "home_goals": [*(r(x) for x in home[:5]), r(home[5:].sum())], "away_goals": [*(r(x) for x in away[:5]), r(away[5:].sum())],
        "expected_goals": [r((q*H).sum()), r((q*A).sum())], "result": chances, "home_loss": chances["away"], "away_loss": chances["home"],
        "home_clean_sheet": r(away[0]), "away_clean_sheet": r(home[0]), "both_score": r(q[1:, 1:].sum()),
        "over": {f"{n}.5": r(q[total > n].sum()) for n in (1, 2, 3)}, "under": {f"{n}.5": r(q[total <= n].sum()) for n in (1, 2, 3)},
        "high_scoring": r(q[total >= 4].sum()), "favourite": favourite, "favourite_two_or_more": r(strong[2:].sum()), "underdog_two_or_more": r(weak[2:].sum()),
        "underdog_win": chances["away" if favourite == "home" else "home"], "margin": {str(n): r(q[margin == n].sum()) for n in range(-3, 4)},
        "margin_4_or_more": [r(q[margin >= 4].sum()), r(q[margin <= -4].sum())], "likeliest": {k: {"score": s["score"], "chance": r(s["chance"])} for k, s in scores.items()},
        "top": [[text(divmod(int(k), G)), r(q.ravel()[k])] for k in top], "strongest_alternative": order[1], "ten_or_more": r(1 - q[EXACT].sum())}


def disagreement(a, b):
    """How far two grids differ about win, draw and loss, from zero to one."""
    a, b = grid(a), grid(b)
    return .5*sum(abs(float(a[m].sum() - b[m].sum())) for m in SIDES.values())


# ------------------------------------------------------------------ two matches

ranked, tail, coverage_table = D.ranked, D.tail, D.table


def result(score):
    return "home" if score[0] > score[1] else "away" if score[1] > score[0] else "draw"


def dependency(lines):
    """For each match the one result that all five lines need, or None."""
    out = []
    for i in (1, 2):
        kinds = {result(r[i]) for r in lines}
        out.append(kinds.pop() if len(kinds) == 1 else None)
    return out


def _candidates(a, b, lines, floor):
    """Exact pairs that may replace line five: 95% of its chance, above every grouped cell, five lines still at the floor."""
    kept, fifth, first = {r[1:] for r in lines}, lines[4][0], sum(r[0] for r in lines[:4])
    edge, rows = tail(a, b), []
    pa, pb = (np.where(EXACT, grid(q), 0.).ravel() for q in (a, b))
    joint = np.outer(pa, pb).ravel()
    for i in np.flatnonzero(joint >= RATIO*fifth):
        row = (float(joint[i]), divmod(int(i)//(G*G), G), divmod(int(i) % (G*G), G))
        if row[1:] not in kept and row[0] > edge and first + row[0] >= floor:
            rows.append(row)
    return sorted(rows, key=lambda r: (-r[0], r[1], r[2]))


def protect(a, b, lines, floor):
    """Strategy B. Lines one to four stay. Line five moves only if all five need one result and a rule-abiding line breaks that."""
    needs = dependency(lines)
    if not any(needs):
        return lines
    for row in _candidates(a, b, lines, floor):
        if any(need and result(s) != need for need, s in zip(needs, row[1:])):
            return [*lines[:4], row]
    return lines


def underdog(a, b, lines, floor, football):
    """Strategy D. An underdog's win that no line covers, only where the football engine alone rates the line at least as high."""
    if football is None:
        return lines
    fa, fb = (grid(q) for q in football)
    dogs = []
    for q, i in ((grid(a), 1), (grid(b), 2)):
        home, away = float(q[SIDES["home"]].sum()), float(q[SIDES["away"]].sum())
        dog = None if abs(home - away) < 1e-12 else "home" if home < away else "away"
        dogs.append(None if dog is None or any(result(r[i]) == dog for r in lines) else dog)
    for row in _candidates(a, b, lines, floor):
        if any(d and result(s) == d for d, s in zip(dogs, row[1:])) and float(fa[row[1]]*fb[row[2]]) >= row[0]:
            return [*lines[:4], row]
    return lines


def over_scenarios(a, b, scenarios):
    """Strategy E. The five pairs with the highest mean chance over the given (first grid, second grid, weight) scenarios."""
    total = sum(w for *_, w in scenarios)
    mean = sum(w/total*np.outer(grid(x)[EXACT], grid(y)[EXACT]) for x, y, w in scenarios).ravel()
    n, qa, qb = len(CELLS), grid(a), grid(b)
    order = sorted(np.argsort(-mean, kind="stable")[:40], key=lambda i: (-mean[i], i))[:5]
    rows = [(CELLS[int(i)//n], CELLS[int(i) % n]) for i in order]
    return sorted(((float(qa[x]*qb[y]), x, y) for x, y in rows), key=lambda r: (-r[0], r[1], r[2]))


def unsure(a, b):
    """The two grids, and again with each of the four goal rates a little higher and a little lower. For strategy F."""
    out = [(grid(a), grid(b), 1.)]
    for side in (H, A):
        for way in (UNSURE, -UNSURE):
            tilt = np.exp(way*side)
            for first in (True, False):
                x, y = (grid(q*tilt/(q*tilt).sum()) if moved else grid(q) for q, moved in ((np.asarray(a, dtype=float), first), (np.asarray(b, dtype=float), not first)))
                out.append((x, y, .5))
    return out


def five(a, b, strategy=MAIN, *, floor=.05, football=None, scenarios=None):
    """Exactly five different lines as (chance, first score, second score), or None when "10 or more" could outrank one."""
    lines = D.five(a, b, 3 if strategy == "C" else None)
    if lines is None or strategy in ("A", "C"):
        return lines
    if strategy == "B":
        return protect(a, b, lines, floor)
    if strategy == "D":
        return underdog(a, b, lines, floor, football)
    if strategy == "E":
        return over_scenarios(a, b, scenarios) if scenarios else lines
    if strategy == "F":
        return over_scenarios(a, b, unsure(a, b))
    raise ValueError("unknown strategy")


def about(a, b, lines, best=None):
    """What five lines cover and what they give up."""
    first, second = ([r[i] for r in lines] for i in (1, 2))
    results = [Counter(result(s) for s in side) for side in (first, second)]
    coverage = float(sum(r[0] for r in lines))
    best = coverage if best is None else best
    return {"coverage": round(coverage, 9), "different_scores": [len(set(first)), len(set(second))], "lines_with": [{k: c[k] for k in SIDES} for c in results],
            "all_need": dependency(lines), "repeated_goal_counts": [{side: next(iter(n)) for side, n in (("home", {s[0] for s in x}), ("away", {s[1] for s in x})) if len(n) == 1} for x in (first, second)],
            "most_repeated": max(max(Counter(first).values()), max(Counter(second).values())), "given_up": round(max(best - coverage, 0.), 9)}


def strategies(a, b, *, floor=.05, football=None, scenarios=None):
    """{strategy: {lines, chances, about}}. Only ``MAIN`` is ever issued. The others are compared in private."""
    out, base = {}, five(a, b, "A")
    if base is None:
        return None
    best = sum(r[0] for r in base)
    for name in STRATEGIES:
        lines = five(a, b, name, floor=floor, football=football, scenarios=scenarios)
        if lines is not None:
            out[name] = {"lines": D.text(lines), "chances": [round(r[0], 9) for r in lines], **about(a, b, lines, best)}
    return out


def best_pairs(grids, teams, worth=None, floor=.05):
    """Every pair of four different teams, best first: [(value, coverage, i, j)], and how many pairs there were.

    ``worth``: a factor per match for the ranking, never a chance. No shortlist: all n(n-1)/2 pairs are looked at. The
    five likeliest pairs of two matches lie among the 25 products of their five likeliest scores, so nothing is left out."""
    n = len(grids)
    if n < 2:
        return [], 0
    table, worth = coverage_table(grids), np.ones(n) if worth is None else np.asarray(worth, dtype=float)
    rows = [(float(table[i, j]*worth[i]*worth[j]), float(table[i, j]), i, j) for i, j in combinations(range(n), 2)
            if table[i, j] >= floor and len({*teams[i], *teams[j]}) == 4]
    return sorted(rows, key=lambda r: (-r[0], -r[1], r[2], r[3])), n*(n - 1)//2


def joint_rank(a, b, real_a, real_b):
    return X.joint_rank(a, b, real_a, real_b)
