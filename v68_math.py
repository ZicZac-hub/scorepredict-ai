"""V68's own mathematics: one grid from three engines, all 10,000 pairs, five lines and what they rest on.

No file, clock, network or engine is opened here. A grid is 11 by 11: 0 to 9 goals exactly, and a last row and column for
"10 or more" that keeps its chance and can never be a line. The two matches are treated as independent.

**Why ten ways to write five lines.** If the grid were right, the five likeliest pairs (A) could not be beaten. Every other
way gives up a little stated chance in case the grid is wrong in a certain manner. Which one is issued is a setting that has to
be earned on finished matches (``research/v68``). The others are saved beside each decision and never shown as picks.
"""
from collections import Counter

import numpy as np

import balanced_five
import v65_1_model as D
import v67_diversification as V
import v67_math as X
from v68_config import ENGINES, LEAST, checked_weights

G, H, A, EXACT, CELLS, SIDES = X.G, X.H, X.A, X.EXACT, X.CELLS, X.SIDES
grid, text, cell, result, ranked, tail = X.grid, X.text, X.cell, X.result, X.ranked, X.tail
RETENTION = (.99, .975, .95, .925, .9)       # what a new fifth line must keep of the old one's chance
KEPT_PAIRS = 45                              # the pairs ranked 6 to 50 stay in the record with their reason
WIN = {"draw": "a draw", "home": "a home win", "away": "an away win"}
STRATEGIES = {"A": "the five likeliest", "B": "line five moved when all five need one result (V65's rule)", "C": "line five moved only where the exact-score prices favour it",
              "D": "line five moved to remove a shared requirement of either match", "E": "best over the three engines", "F": "an uncovered underdog win on line five",
              "G": "line five from the pairs that two engines rank in their own ten", "H": "all five chosen together without one shared result", "I": "as B, with a threshold that follows the engines' disagreement",
              "J": "both teams covered: in no match one result, and no team on zero goals, in all five"}
OLD_KEEP = .95                               # what V65's rule B and the other older ways keep
BALANCED_KEEP, one_sided = balanced_five.KEEP, balanced_five.one_sided       # what J must keep of the five likeliest lines' chance


# ------------------------------------------------------------------ one grid

def pool(grids, weights):
    """The weighted mean of the engines that answered. An engine without an answer has no share: the others keep theirs in proportion."""
    w = checked_weights(weights, tuple(weights))
    there = {k: grid(q) for k, q in grids.items() if q is not None}
    total = sum(w[k] for k in there)
    if not total > 0:
        raise ValueError("no engine with a weight has an answer")
    return grid(sum(w[k]/total*q for k, q in there.items()))


def shares(grids, weights):
    """What each engine really supplied to one match."""
    there = {k: weights[k] for k in weights if grids.get(k) is not None}
    total = sum(there.values())
    return {k: round(there.get(k, 0.)/total, 6) for k in weights}


# ------------------------------------------------------------------ all pairs

def joint(a, b):
    """The chance of each of the 100 by 100 exact pairs, in the order of ``CELLS``."""
    p = np.outer(grid(a)[EXACT], grid(b)[EXACT])
    if not np.isfinite(p).all() or (p < 0).any():
        raise ValueError("invalid joint probability")
    return p


def every(a, b):
    p = joint(a, b)
    return {"combinations": int(p.size), "exact_mass": float(p.sum()), "ten_or_more_mass": float(1 - p.sum())}


def coverage(a, b, lines):
    a, b = grid(a), grid(b)
    return float(sum(a[cell(x)]*b[cell(y)] for x, y in lines))


def rank_of(a, b, line):
    return X.joint_rank(a, b, cell(line[0]), cell(line[1]))[0]


def best_pairs(grids, teams, worth=None, floor=LEAST):
    """Every pair of four different teams, best first, and how many were compared. No shortlist (``v67_math.best_pairs``)."""
    return X.best_pairs(grids, teams, worth, floor)


# ------------------------------------------------------------------ requirements and weak points

def requirements(grids, rows):
    """{requirement that all five lines share: the chance that it fails}, for both matches."""
    return V.exposures([grid(q) for q in grids], rows)


def rows_of(a, b, lines):
    a, b = grid(a), grid(b)
    return [(float(a[cell(x)]*b[cell(y)]), cell(x), cell(y)) for x, y in lines]


def weaknesses(grids, lines, names=("Match A", "Match B")):
    """Everything all or most lines depend on, for each match in the same way. ``ends_all``: the chance that it goes wrong.

    ``lines``: [[first score, second score], ...] as text. A finding is a warning and never changes a line by itself."""
    out = []
    for i, (q, name) in enumerate(zip(grids, names)):
        q, scores = grid(q), [cell(x[i]) for x in lines]
        total, letter = H + A, "AB"[i]

        def add(kind, words, ends, q=q, letter=letter, name=name):
            out.append({"match": letter, "kind": kind, "text": f"{name}: {words}", "ends_all": round(float(ends), 6)})
        kinds = {result(s) for s in scores}
        said = {k: float(q[m].sum()) for k, m in SIDES.items()}
        if len(kinds) == 1:
            kind = kinds.pop()
            add(f"needs {'draw' if kind == 'draw' else kind + ' win'}", f"every line needs {WIN[kind]}", 1 - said[kind])
        else:
            for kind in SIDES:
                if kind not in kinds and said[kind] >= .2:
                    add(f"{kind} not covered", f"no line has {WIN[kind]}", said[kind])
        if all(min(s) == 0 for s in scores):
            add("needs clean sheet", "every line needs a clean sheet", q[1:, 1:].sum())
        for side, axis, mask in (("home", 0, H), ("away", 1, A)):
            goals = {s[axis] for s in scores}
            if goals == {0}:
                add(f"{side} must stay at zero", f"every line needs the {side} team to stay without a goal", q[mask > 0].sum())
            elif 0 not in goals:
                add(f"{side} must score", f"every line needs a goal of the {side} team", q[mask == 0].sum())
            if len(goals) == 1 and goals != {0}:
                n = next(iter(goals))
                add(f"{side} on one number", f"every line has the {side} team on exactly {n}", q[mask != n].sum())
        if all(sum(s) <= 2 for s in scores):
            add("needs under 2.5", "every line needs at most two goals", q[total > 2].sum())
        if all(sum(s) >= 3 for s in scores):
            add("needs over 2.5", "every line needs three goals or more", q[total < 3].sum())
        score, n = Counter(scores).most_common(1)[0]
        if n >= 4:
            add("one score on four or more lines", f"{text(score)} stands on {n} of 5 lines", 1 - q[score])
    return sorted(out, key=lambda w: (w["match"], -w["ends_all"], w["kind"]))


# ------------------------------------------------------------------ five lines

def _options(a, b, base, keep, floor):
    """Exact pairs that may take the place of line five: enough of its chance, above every grouped cell, the floor still reached."""
    p, kept, first, edge = joint(a, b), {r[1:] for r in base}, sum(r[0] for r in base[:4]), tail(a, b)
    rows = ((float(p[i, j]), CELLS[i], CELLS[j]) for i, j in np.argwhere(p >= keep*base[4][0]))
    return sorted((r for r in rows if r[1:] not in kept and r[0] > edge and first + r[0] >= floor), key=lambda r: (-r[0], r[1], r[2]))


def _better(grids, base, row):
    """Does this fifth line take away a shared requirement and bring in none? In either match."""
    before, after = requirements(grids, base), requirements(grids, [*base[:4], row])
    return after.keys() < before.keys()


def _ten(a, b):
    return {r[1:] for r in ranked(a, b, 10)}


def dynamic_keep(views):
    """More room for line five where the engines disagree. ``views``: [(first grid, second grid), ...]. Between 99% and 90%."""
    views = [(grid(a), grid(b)) for a, b in views]
    far = max((X.X.moved(x[i], y[i]) for n, x in enumerate(views) for y in views[n + 1:] for i in (0, 1)), default=0.)
    return float(np.clip(max(RETENTION) - far/2, min(RETENTION), max(RETENTION)))


def _together(a, b, grids, keep, floor):
    """H: the likeliest five in which neither match has one result on all lines, when that keeps ``keep`` of the best coverage."""
    rows = ranked(a, b, 60)
    base = rows[:5]
    needs = X.dependency(base)
    if not any(needs):
        return base
    best = None
    want = [i for i, n in enumerate(needs) if n]
    others = [[r for r in rows if result(r[i + 1]) != needs[i]] for i in want]
    singles = [r for r in rows if all(result(r[i + 1]) != needs[i] for i in want)][:3]
    sets = [[r] for r in singles] + ([[x, y] for x in others[0][:6] for y in others[1][:6] if x[1:] != y[1:]] if len(others) == 2 else [[r] for r in others[0][:3]])
    for some in sets:
        taken = {r[1:] for r in some}
        five = sorted([*some, *[r for r in rows if r[1:] not in taken][:5 - len(some)]], key=lambda r: (-r[0], r[1], r[2]))
        total = sum(r[0] for r in five)
        if (best is None or total > best[0]) and len(five) == 5:
            best = total, five
    if best is None or best[0] < max(keep*sum(r[0] for r in base), floor) or best[1][-1][0] <= tail(a, b):
        return base
    return best[1]


def balanced(a, b, keep=BALANCED_KEEP, floor=0.):
    """(J's five lines, which of its three steps gave them), or None without five proper lines. The rule itself: ``balanced_five``.

    "both teams": in no match do all five need one result, and no team stands on zero goals in all five. When that costs more than
    ``keep`` and ``floor`` allow, "result only" asks for the first half alone. When that is too dear as well, "rule B" is V65's own."""
    a, b = grid(a), grid(b)
    if D.five(a, b) is None:
        return None
    rows, step = balanced_five.five(a, b, keep, floor)
    return rows or write(a, b, "B", keep=OLD_KEEP, floor=floor), step


def write(a, b, strategy="A", *, keep=OLD_KEEP, floor=0., prices=None, views=(), football=None):
    """Exactly five different lines as (chance, first score, second score), or None when "10 or more" could outrank one.

    ``prices``: the two grids of the exact-score prices. ``views``: the engines' own pairs of grids. ``football``: grids that
    know no price. A strategy without the inputs it needs gives the five likeliest."""
    a, b = grid(a), grid(b)
    base = D.five(a, b)
    if base is None or strategy == "A":
        return base
    if strategy not in STRATEGIES:
        raise ValueError("unknown strategy")
    if strategy == "E":
        return X.over_scenarios(a, b, [(x, y, 1.) for x, y in views]) if views else base
    if strategy == "J":
        return balanced(a, b, keep, floor)[0]
    if strategy == "H":
        return _together(a, b, (a, b), keep, floor)
    if strategy == "I":
        keep = dynamic_keep(views) if len(views) > 1 else keep
    if strategy in ("B", "I"):
        needs = X.dependency(base)
        good = lambda r: any(n and result(s) != n for n, s in zip(needs, r[1:])) and _better((a, b), base, r)              # noqa: E731
        return next(([*base[:4], r] for r in _options(a, b, base, keep, floor) if good(r)), base) if any(needs) else base
    if strategy == "C":
        if prices is None:
            return base
        pa, pb = (grid(q) for q in prices)
        old = float(pa[base[4][1]]*pb[base[4][2]])
        good = lambda r: float(pa[r[1]]*pb[r[2]]) > old and _better((a, b), base, r)                                     # noqa: E731
    elif strategy == "D":
        good = lambda r: _better((a, b), base, r)                                                                        # noqa: E731
    elif strategy == "G":
        tens = [_ten(x, y) for x, y in views]
        good = lambda r: sum(r[1:] in t for t in tens) >= 2 and _better((a, b), base, r)                                 # noqa: E731
    elif strategy == "F":
        return X.underdog(a, b, base, floor, football)
    return next(([*base[:4], r] for r in _options(a, b, base, keep, floor) if good(r)), base)


def strategies(a, b, *, keep=OLD_KEEP, floor=LEAST, balance=BALANCED_KEEP, **inputs):
    """{strategy: lines, chances, coverage, requirements}. Only the setting's strategy is ever issued. ``balance``: what J must keep."""
    out, base = {}, write(a, b, "A")
    if base is None:
        return None
    for name in STRATEGIES:
        rows = write(a, b, name, keep=balance if name == "J" else keep, floor=floor, **inputs)
        out[name] = {"lines": D.text(rows), "chances": [round(r[0], 9) for r in rows], "coverage": round(sum(r[0] for r in rows), 9), "same_as_the_five_likeliest": D.text(rows) == D.text(base), "requirements": sorted(requirements((a, b), rows))}
    for k in RETENTION:
        rows = write(a, b, "B", keep=k, floor=floor)
        out[f"B at {100*k:g}%"] = {"lines": D.text(rows), "coverage": round(sum(r[0] for r in rows), 9), "same_as_the_five_likeliest": rows == base}
    return out


# ------------------------------------------------------------------ what was left out, and why

def left_out(a, b, five, most=KEPT_PAIRS):
    """The next pairs with rank, chance and the reason why each is no line, and every single score of both matches."""
    a, b = grid(a), grid(b)
    taken, last, out = {r[1:] for r in five}, five[4][0], []
    for n, r in enumerate(ranked(a, b, most + 15), 1):
        if r[1:] in taken:
            continue
        if len(out) == most:
            break
        why = "likelier than line five, but with it all five would lean on one result or leave one team without a goal" if r[0] > last*(1 + 1e-12) else f"{r[0]/last:.0%} of line five's chance"
        out.append({"rank": n, "line": [text(r[1]), text(r[2])], "chance": round(r[0], 8), "why": why})
    scores = []
    for i, q in enumerate((a, b), 1):
        used = {r[i] for r in five}
        order = sorted(((float(q[c]), c) for c in CELLS), key=lambda r: (-r[0], r[1]))
        scores.append([{"rank": n, "score": text(c), "chance": round(p, 7), "on_a_line": c in used} for n, (p, c) in enumerate(order, 1)])
    return {"pairs": out, "scores": scores}


def replacement(grids, base, new, engines):
    """What changing lines costs, removes and adds, and which engines rate the new one higher. None without a change.

    ``engines``: {name: (first grid, second grid) or None}. ``swaps``: every line that went and came, the likeliest first."""
    old_set, new_set = {r[1:] for r in base}, {r[1:] for r in new}
    if old_set == new_set:
        return None
    gone, come = [r for r in base if r[1:] not in new_set], [r for r in new if r[1:] not in old_set]
    before, after = requirements(grids, base), requirements(grids, new)
    line = lambda r: {"line": [text(r[1]), text(r[2])], "chance": round(r[0], 9)}                                        # noqa: E731
    prefer = [k for k, q in engines.items() if q is not None and float(grid(q[0])[come[0][1]]*grid(q[1])[come[0][2]]) > float(grid(q[0])[gone[-1][1]]*grid(q[1])[gone[-1][2]])]
    return {"original": line(gone[-1]), "replacement": line(come[0]), "swaps": [{"out": line(x), "in": {**line(y), "rank": X.joint_rank(*grids, *y[1:])[0]}} for x, y in zip(gone, come)], "coverage_before": round(sum(r[0] for r in base), 9), "coverage_after": round(sum(r[0] for r in new), 9),
            "risk_removed": {k: round(v, 6) for k, v in before.items() if k not in after}, "risk_added": sorted(after.keys() - before.keys()), "models_that_prefer_it": prefer,
            "models_without_an_answer": [k for k, q in engines.items() if q is None], "rank": X.joint_rank(*grids, *come[0][1:])[0]}


__all__ = ["A", "BALANCED_KEEP", "CELLS", "ENGINES", "EXACT", "G", "H", "KEPT_PAIRS", "OLD_KEEP", "RETENTION", "STRATEGIES", "balanced", "best_pairs", "cell", "coverage", "dynamic_keep", "every", "grid", "joint", "left_out", "one_sided", "pool", "rank_of", "ranked", "replacement",
           "requirements", "result", "rows_of", "shares", "strategies", "tail", "text", "weaknesses", "write"]
