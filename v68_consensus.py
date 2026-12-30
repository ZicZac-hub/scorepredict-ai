"""How far V65, V66 and V67 agree. Three separate questions, never one number:

* **Same pair**: how many engines chose the same two matches, each by its own rule from its own sealed grids;
* **Same lines**: how many of the five lines stand among each engine's own five for that pair;
* **High confidence**: which engines stand in the top tenth of their own earlier days.

An engine that is missing, too old or refused is never agreement. V65 and V67 read the same bookmakers, so three yeses are
not three independent opinions: ``related`` says how many they are worth. The levels are research candidates. Their real hit
rates are counted, and nothing assumes that more agreement means more hits.
"""
from collections import Counter
from itertools import combinations

import numpy as np

import v67_math as X
from v68_config import ENGINES

TOP = 90.                                    # percentile of an engine's own history that counts as high confidence
LEAST_HISTORY = 30                           # earlier days before a percentile is said at all
LEAST_MATCHES = 200                          # common matches before a correlation is said
LEVELS = {"exceptional": "Exceptional alignment", "high": "High alignment", "moderate": "Moderate alignment", "low": "Low alignment", "insufficient": "Insufficient evidence"}
ANSWERED = "answered"


def percentile(value, history):
    """Where ``value`` lies among an engine's earlier comparable days, 0 to 100, or None with too little history."""
    past = np.asarray([x for x in history if x is not None], dtype=float)
    if len(past) < LEAST_HISTORY or value is None:
        return None
    return round(float(100*((past < value).sum() + .5*(past == value).sum())/len(past)), 1)


def measure(engines, pair):
    """The three measurements for one pair. ``engines``: {name: {state, own_pair, lines, percentile, why}}."""
    there = [k for k in ENGINES if (engines.get(k) or {}).get("state") == ANSWERED]
    want = {str(x) for x in pair}
    same = [k for k in there if {str(x) for x in engines[k].get("own_pair") or ()} == want]
    fives = {k: {tuple(x) for x in engines[k]["lines"]} for k in there if engines[k].get("lines")}
    count = Counter(line for x in fives.values() for line in x)
    known = [k for k in there if engines[k].get("percentile") is not None]
    top = [k for k in known if engines[k]["percentile"] >= TOP]
    return {"answered": there, "not_answered": {k: (engines.get(k) or {}).get("why") or (engines.get(k) or {}).get("state") or "no answer" for k in ENGINES if k not in there},
            "same_pair": {"engines": same, "count": len(same), "of": len(ENGINES)},
            "shared_lines": {"all_three": sum(n == len(ENGINES) for n in count.values()), "two_of_three": sum(n == 2 for n in count.values()), "between": {f"{a} and {b}": len(fives[a] & fives[b]) for a, b in combinations(fives, 2)}},
            "high_confidence": {"engines": top, "count": len(top), "known": len(known), "limit": TOP}}


def classify(m, quality):
    """{level, why}. ``quality``: {complete, missing, conflicts} of the evidence about both matches."""
    say = lambda level, why: {"level": level, "name": LEVELS[level], "why": why}                                         # noqa: E731
    if len(m["answered"]) < len(ENGINES):
        return say("insufficient", "no valid forecast at the common cutoff: " + ", ".join(f"{k} ({why})" for k, why in m["not_answered"].items()))
    pair, shared = m["same_pair"]["count"], m["shared_lines"]["all_three"]
    if pair == 3 and shared >= 3:
        short = []
        if shared < 4:
            short.append(f"{shared} of 5 lines are shared, 4 are needed")
        if m["high_confidence"]["known"] < 3:
            short.append("too little history for a confidence percentile")
        elif m["high_confidence"]["count"] < 3:
            short.append("not every engine is in the top tenth of its own history")
        if not quality["complete"]:
            short.append("evidence is missing: " + ", ".join(quality["missing"]))
        if quality["conflicts"]:
            short.append("open conflict: " + ", ".join(quality["conflicts"]))
        return say("high", "; ".join(short)) if short else say("exceptional", "all three chose this pair, share at least four lines and stand in the top tenth of their own history")
    near = max((n for names, n in m["shared_lines"]["between"].items() if set(names.split(" and ")) <= set(m["same_pair"]["engines"])), default=0)
    if pair >= 2 and near >= 3:
        return say("moderate", f"{' and '.join(m['same_pair']['engines'][:3])} chose this pair and share {near} lines")
    return say("low", f"{pair} of 3 engines chose this pair, {shared} lines are shared by all three")


# ------------------------------------------------------------------ how independent the engines are

def related(losses):
    """Correlation of the engines' errors on the same matches, and how many separate opinions they are worth together."""
    names = [k for k in ENGINES if k in losses]
    table = np.array([losses[k] for k in names], dtype=float)
    if len(names) < 2 or table.shape[1] < LEAST_MATCHES:
        return {"matches": int(table.shape[1]) if table.ndim == 2 else 0, "correlation": {}, "effective_opinions": None}
    c = np.corrcoef(table)
    values = np.clip(np.linalg.eigvalsh(c), 0, None)
    return {"matches": int(table.shape[1]), "correlation": {f"{names[i]} and {names[j]}": round(float(c[i, j]), 4) for i, j in combinations(range(len(names)), 2)},
            "effective_opinions": round(float(values.sum()**2/(values**2).sum()), 3)}


def shared_bookmakers(books):
    """{two engines: the bookmakers both read}. The same price in two engines is one piece of evidence."""
    out = {}
    for a, b in combinations([k for k in ENGINES if k in books], 2):
        both = sorted(set(books[a]) & set(books[b]))
        if both:
            out[f"{a} and {b}"] = both
    return out


# ------------------------------------------------------------------ one match, quantity by quantity

def compare(grids):
    """Everything the engines say about one match side by side, and how far each two are apart."""
    out, there = {}, {k: X.grid(q) for k, q in grids.items() if q is not None}
    for k, q in there.items():
        v = X.view(q)
        out[k] = {"result": v["result"], "expected_goals": v["expected_goals"], "both_score": v["both_score"], "over": {f"{n}.5": round(float(q[X.H + X.A > n].sum()), 6) for n in range(5)}, "home_clean_sheet": v["home_clean_sheet"], "away_clean_sheet": v["away_clean_sheet"],
                  "home_scores": round(1 - v["home_goals"][0], 6), "away_scores": round(1 - v["away_goals"][0], 6), "home_goals": v["home_goals"], "away_goals": v["away_goals"], "top": v["top"], "likeliest": v["likeliest"], "favourite": v["favourite"],
                  "entropy": round(float(-(q*np.log(np.maximum(q, 1e-300))).sum()), 5), "five_likeliest": round(float(np.sort(np.where(X.EXACT, q, 0).ravel())[-5:].sum()), 6)}
    return {"engines": out, "without_an_answer": [k for k in grids if grids[k] is None], "distance": {f"{a} and {b}": round(X.X.moved(there[a], there[b]), 6) for a, b in combinations(there, 2)}}


__all__ = ["ANSWERED", "LEAST_HISTORY", "LEVELS", "TOP", "classify", "compare", "measure", "percentile", "related", "shared_bookmakers"]
