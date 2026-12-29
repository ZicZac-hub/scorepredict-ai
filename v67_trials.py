"""Private trials beside the running engine: another weight for each match, other ways to choose the pair, corrected grids.

Nothing here moves a forecast, a naming or a lock. Each trial is written down before kickoff and graded afterwards on the
same matches as the engine, so it can prove itself on days nobody had seen. The replay uses the same functions, so what was
tested there is what runs here. ``data/v67/trials.json`` holds the fitted numbers, sealed, with where they come from.

* **A weight for each match.** ``w = 1/(1 + exp(-(start + constant + signals x coefficients)))``: more trust in the
  bookmakers or in the football side as the evidence of that match says. The engine keeps its one weight.
* **Pairs.** Five ways to rank the day's pairs (``WAYS``). The engine uses B.
* **Corrected grids.** Each grid made flatter or sharper by an exponent fitted on finished matches.
"""
import math

import numpy as np

import v67_config as C
import v67_math as X

VERSION = "v67-trials-1"
SIGNALS = ("bookmakers", "age of the prices", "bookmakers disagree", "football history", "football uncertainty", "both sides disagree", "league")
WAYS = {"A": "coverage alone", "B": "coverage times both discounts (in use)", "C": "coverage times the chance that the prices last until the lock", "D": "coverage times the stability without any one bookmaker", "E": "coverage of corrected grids"}
LIVE = "B"
NOT_IN_THE_WEIGHT = ("confirmed line-ups", "a complete absence list")       # no old forecast had them, so nothing could be fitted


def settings(root):
    """The fitted numbers, or None. A missing or damaged file switches the trials off and nothing else."""
    rec = C.read(C.folder(root) / "trials.json")
    return rec if C.intact(rec) and rec.get("used") is False else None


# ------------------------------------------------------------------ a weight for each match

def signals(books, age, apart, known, spread, gap, league):
    """One match's evidence, each number roughly between -1 and 1. The same for one match or for arrays of matches."""
    return np.stack(np.broadcast_arrays(np.log(np.asarray(books)/6), np.asarray(age)/360 - .4, np.asarray(apart)*10 - .5, np.log(np.maximum(known, 5)/60)/2, np.asarray(spread)*4 - 1, np.asarray(gap)*10 - .5, np.clip(np.asarray(league)*5, -1, 1)), -1).astype(float)


def weight(z, start, constant, coefficients):
    return 1/(1 + np.exp(-np.clip(start + constant + np.asarray(z)@np.asarray(coefficients), -8, 8)))


def evidence(row, doubt, trials):
    """The signals of a saved or fresh row, by name, and the weight they lead to."""
    low, high = zip(*row["football"]["range_80"])
    spread = float(np.mean([math.log(b/a)/(2*1.2816) for a, b in zip(low, high)]))
    apart = list(doubt["distance_from_middle"].values())
    fit = trials["weight"]
    z = signals(len(row["market"]["bookmakers"]), row["market"]["age_minutes"], float(np.mean(apart)) if apart else 0., min(row["football"]["matches_known"]), spread, row["gap"], trials["leagues"].get(str(row["fixture"]["league_id"]), 0.))
    w = float(weight(z, fit["start"], fit["constant"], [fit["coefficients"][k] for k in SIGNALS]))
    return {"signals": {k: round(float(v), 4) for k, v in zip(SIGNALS, z)}, "weight": round(min(max(w, .02), .98), 4), "used": False}


# ------------------------------------------------------------------ corrected grids

def exponent(top, fit):
    return 1 + fit[0] + fit[1]*(np.asarray(top) - .13)*20


def corrected(q, fit):
    """The grid to the power that finished matches ask for, summing to one again."""
    q = X.grid(q)
    x = np.maximum(q, 1e-12)**float(exponent(q[X.EXACT].max(), fit))
    return X.grid(x/x.sum())


# ------------------------------------------------------------------ five ways to choose the pair

def lasting(books, p):
    """The chance that at least three of ``books`` lists still count at the lock when each does with chance ``p``."""
    return sum(math.comb(books, k)*p**k*(1 - p)**(books - k) for k in range(C.MIN_BOOKS, books + 1))


def worth(books, age, gap, alone, news, lineup, p):
    """{way: factor of one match}. Factors rank pairs. They are no chances, except C's."""
    return {"A": 1., "B": (1 - .12*min(age/360, 1))*(1 - gap)*(1 if news else .9)*(1 if lineup else .8), "C": lasting(books, p), "D": (1 - alone)**2*(1 - gap), "E": 1.}


def choices(rows, doubts, trials):
    """{way: the pair it would name}. ``rows``: the naming's own rows with their grids and discounts."""
    grids = [r["_grid"] for r in rows]
    teams = [(r["fixture"]["home_team_id"], r["fixture"]["away_team_id"]) for r in rows]
    factors = [worth(len(r["market"]["bookmakers"]), r["market"]["age_minutes"], r["gap"], d["largest_move_without_one"], r["reliability"]["absences_known"], r["reliability"]["lineup_out"], trials["list_lasts"]) for r, d in zip(rows, doubts)]
    warm, out = [corrected(q, trials["exponent"]) for q in grids], {}
    for way in WAYS:
        pairs, _ = X.best_pairs(warm if way == "E" else grids, teams, [f[way] for f in factors], C.LEAST)
        if pairs:
            value, coverage, i, j = pairs[0]
            out[way] = {"rule": WAYS[way], "fixtures": [rows[k]["fixture"]["fixture_id"] for k in (i, j)], "matches": [f"{rows[k]['fixture']['home_team']} v {rows[k]['fixture']['away_team']}" for k in (i, j)], "value": round(value, 6), "coverage": round(coverage, 6)}
    return out


__all__ = ["LIVE", "SIGNALS", "WAYS", "choices", "corrected", "evidence", "exponent", "lasting", "settings", "signals", "weight", "worth"]
