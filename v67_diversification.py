"""A private, paired trial of V67's fifth line. Inputs are the two frozen score grids only."""
import math

import numpy as np

import v67_config as C
import v67_math as X

VERSION = "adaptive-1"


def exposures(grids, lines):
    """Map every shared requirement to the model chance that it fails. Events can overlap."""
    risks = {}
    for i, q in enumerate(grids, 1):
        scores = [row[i] for row in lines]
        kinds = {X.result(s) for s in scores}
        if len(kinds) == 1:
            kind = kinds.pop()
            risks[f"{i}:{kind}"] = 1 - float(q[X.SIDES[kind]].sum())
        for side, mask in enumerate((X.H, X.A)):
            if all(s[side] == 0 for s in scores):
                risks[f"{i}:{('home', 'away')[side]} zero"] = float(q[mask > 0].sum())
    return risks


def trial(a, b):
    """Preserve the first four lines of B and forbid introducing a new shared requirement."""
    grids = a, b = X.grid(a), X.grid(b)
    base = X.five(a, b, "B", floor=C.LEAST)
    if not base:
        return None
    old = sum(r[0] for r in base)
    risks = exposures(grids, base)
    chosen, remaining, best = base, risks, None
    if risks:
        # Keep >=70% of line five and >=94% of total coverage. A near-certain
        # requirement allows very little loss. Never add overlapping risks.
        bound = max(C.LEAST, .94 * old)
        first = sum(r[0] for r in base[:4])
        edge = X.tail(a, b)
        joint = np.outer(a[X.EXACT], b[X.EXACT])
        for i, j in np.argwhere(joint >= .70 * base[-1][0]):
            p = float(joint[i, j])
            if p <= edge or first + p < bound:
                continue
            row = p, X.CELLS[i], X.CELLS[j]
            if any(t[1:] == row[1:] for t in base):
                continue
            option = base[:4] + [row]
            after = exposures(grids, option)
            if not after.keys() < risks.keys():
                continue
            removed = risks.keys() - after.keys()
            # Each removed requirement earns at most 70% of its failure probability
            # as a relative discount. Use the largest, never the sum.
            risk = max(risks[k] for k in removed)
            if p < (1 - .70 * risk) * base[-1][0]:
                continue
            key = len(removed), p, risk
            if best is None or key > best:
                chosen, remaining, best = option, after, key
    return {"version": VERSION, "baseline": X.D.text(base), "lines": X.D.text(chosen),
            "before": sorted(risks), "after": sorted(remaining), "changed": chosen != base,
            "coverage": round(sum(t[0] for t in chosen), 9), "original": round(old, 9)}


def summary(rows):
    """Pairs of (forecast, verified score strings), with paired wins and losses."""
    rows = list(rows)
    n = len(rows)
    current = sum(scores in t["baseline"] for t, scores in rows)
    adaptive = sum(scores in t["lines"] for t, scores in rows)
    gained = sum(scores in t["lines"] and scores not in t["baseline"] for t, scores in rows)
    lost = current + gained - adaptive
    return {"pairs": n, "current": current, "adaptive": adaptive, "gained": gained, "lost": lost,
            "changed": sum(t["changed"] for t, _ in rows),
            "current_rate": round(current/n, 6) if n else None, "adaptive_rate": round(adaptive/n, 6) if n else None,
            "all_exposed_before": sum(bool(t["before"]) for t, _ in rows),
            "all_exposed_after": sum(bool(t["after"]) for t, _ in rows),
            "mean_coverage_delta": round(math.fsum(t["coverage"]-t["original"] for t, _ in rows)/n, 8) if n else None}


def review(rows):
    """Two-sided exact paired test at fixed 60-day intervals. Only a flag for independent review."""
    look = len(rows) // 60
    if not look:
        return {"n": 0, "next": 60, "stronger": False}
    stats = summary(rows[:60*look])
    a, b = stats["gained"], stats["lost"]
    # Spend .05/6 across all looks for this sixth alternative to B.
    alpha = .05 / (6 * look * (look + 1))
    tail = sum(math.comb(a+b, i) for i in range(min(a, b)+1)) / (2 ** (a+b))
    p = min(1., 2 * tail)
    return {"n": look*60, "next": (look+1)*60, "p": p, "alpha": alpha,
            "stronger": a > b and p <= alpha}
