"""Prospective five-line comparisons, using the two grids fixed at one cutoff.

A change to which lines are kept is never a change to the underlying probabilities.
The reference, the two line experiments and V64 are always graded separately.
"""
from collections import Counter

import numpy as np

import v65_1_model as D
import v65_model as X

VERSION = "v65.1-choices-1"
RATIO = .95
LINE_RULES = ("fifth", "underdog")
EVENTS = ("home", "draw", "away")


def outcome(cell):
    h, a = cell
    return "home" if h > a else "away" if a > h else "draw"


def profile(grid, kept):
    """On which match outcomes do all five lines depend? A draw is never an underdog."""
    home, draw, away = (float(grid[mask].sum()) for mask in (X.H > X.A, X.H == X.A, X.H < X.A))
    dog = None if abs(home - away) < 1e-12 else "home" if home < away else "away"
    counts = Counter(outcome(c) for c in kept)
    return {"probability": dict(zip(EVENTS, [round(p, 8) for p in (home, draw, away)])),
            "lines": {k: counts[k] for k in EVENTS}, "underdog": dog,
            "all_require": next((k for k in EVENTS if counts[k] == 5), None)}


def _variant(grids, reference, pick, floor, source):
    replacement = reference[:4] + [pick] if pick else reference
    if sum(r[0] for r in replacement) < floor:
        replacement = reference
    return {"lines": D.text(replacement), "chances": [round(r[0], 9) for r in replacement],
            "coverage": round(sum(r[0] for r in replacement), 9), "changed": replacement != reference,
            "proposed_by": source, "cost": round(reference[-1][0] - replacement[-1][0], 9),
            "v65_rank": X.joint_rank(*grids, *replacement[-1][1:])[0]}


def compare(first, second, floor=.05):
    """Return a frozen diagnosis and the alternative sets. All decisions use pre-match inputs only."""
    grids = [X.grid(row["control"]) for row in (first, second)]
    ref = D.five(*grids)
    if not ref:
        return None
    other = D.five(first["v64"], second["v64"]) if "v64" in first and "v64" in second else None
    legs = [profile(q, [line[i] for line in ref]) for i, q in enumerate(grids, 1)]
    kept = {r[1:] for r in ref}
    extra = [r for r in other or () if r[1:] not in kept]
    # Search all exact cells meeting the bound, including ties far down the table.
    a, b = grids
    mass = np.outer(a[X.EXACT], b[X.EXACT])
    positions = np.argwhere((mass >= RATIO * ref[-1][0]) & (mass > D.tail(a, b)))
    near = sorted(((float(mass[i, j]), divmod(int(i), 10), divmod(int(j), 10)) for i, j in positions),
                  key=lambda row: (-row[0], row[1], row[2]))
    fifth = next((r for r in near if r[1:] not in kept and any(
        leg["all_require"] and outcome(c) != leg["all_require"] for leg, c in zip(legs, r[1:]))), None)
    supported = {r[1:] for r in extra}
    dog = next((r for r in near if r[1:] in supported and any(
        outcome(c) == leg["underdog"] and not leg["lines"][outcome(c)] for leg, c in zip(legs, r[1:]))), None)
    variants = {"fifth": _variant(grids, ref, fifth, floor, "different result")}
    if other:
        variants["underdog"] = _variant(grids, ref, dog, floor, "V64 and uncovered underdog")
    return {"version": VERSION, "legs": legs, "v64_available": bool(other),
            "v64_only": D.text(extra), "variants": variants}


def calibration(rows):
    """One track and one stage. Count both directions of a changed decision, and bin the unchanged forecast."""
    out = {}
    for key in ("control", "football_only", "football_25", "v64", "fifth", "underdog", "intel", "cap3", "blend_40_60", "v63"):
        pairs = [(r["arms"][key], r["arms"]["control"]) for r in rows
                 if r["state"] == "verified" and key in r["arms"] and "control" in r["arms"]]
        if not pairs:
            continue
        n = len(pairs)
        out[key] = {"doubles": n, "hits": sum(a["hit"] for a, _ in pairs),
                    "gained": sum(a["hit"] and not b["hit"] for a, b in pairs),
                    "lost": sum(b["hit"] and not a["hit"] for a, b in pairs),
                    "expected": round(sum(a["expected"] for a, _ in pairs), 6),
                    "brier": round(sum((a["expected"] - a["hit"])**2 for a, _ in pairs)/n, 8)}
    bins = []
    for low, high in ((0, .05), (.05, .10), (.10, .15), (.15, 1.01)):
        group = [r["arms"]["control"] for r in rows if r["state"] == "verified"
                 and "control" in r["arms"] and low <= r["arms"]["control"]["expected"] < high]
        if group:
            bins.append({"from": low, "to": min(high, 1.), "doubles": len(group),
                         "predicted": round(sum(x["expected"] for x in group)/len(group), 6),
                         "observed": round(sum(x["hit"] for x in group)/len(group), 6)})
    dogs = []
    for row in rows:
        if row["state"] != "verified":
            continue
        for leg, score in zip(row["record"]["choices"]["legs"], row["scores"]):
            side = leg["underdog"]
            if side:
                dogs.append((leg["probability"][side], outcome(X.cell(score)) == side, leg["lines"][side] == 0))
    return {"paired": out, "bands": bins, "underdogs": {"matches": len(dogs), "wins": sum(w for _, w, _ in dogs),
            "expected": round(sum(p for p, _, _ in dogs), 6), "uncovered_wins": sum(w and missed for _, w, missed in dogs)}}
