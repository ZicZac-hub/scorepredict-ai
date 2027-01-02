"""V70's model: exact scores from Bet365's match-result and over/under 2.5 prices, with one frozen correction of the score shape.

1. ``fair``: the bookmaker's margin is taken out. Every outcome's 1/odds is raised to one common power until they add up to one.
2. ``solve``: the two goal rates whose independent goals explain home win, draw, away win and over 2.5 best.
3. ``tables``: the score table of those rates. ``v70_shape.json`` then corrects the 36 scores from 0-0 to 5-5. It was fitted once on
   past Bet365 prices and real scores (``research/v70/study.py``) and is never refitted in live use.
4. ``pairs``: every pair of matches, the five likeliest lines of each, likeliest pair first.

Numpy only, no file but the frozen correction, no clock, no network. The ranking of scores and lines, V69's football forecast (the
fallback for a match without these prices) and the rule what can be bet on are V69's frozen kit (``v69_model``), used and not changed.
"""
import json
import math
from pathlib import Path

import numpy as np

import v69_model as N

VERSION = "v70-main-markets-1"
LEAST_MATCHES = 2                            # usable matches a day needs
RESULT, GOALS = ("Home", "Draw", "Away"), ("Over 2.5", "Under 2.5")     # the provider's own words
MOST_MARGIN = .25                            # above it, or without any margin, a list is not a real one
LEAD = 3600                                  # seconds from the look to the first kickoff
BAD = (ArithmeticError, AttributeError, IndexError, KeyError, TypeError, ValueError)
H, A = np.indices((N.CELLS, N.CELLS))
HOME, DRAW, AWAY, OVER = H > A, H == A, H < A, H + A > 2


# ------------------------------------------------------------------ prices to goal rates

def power(implied):
    """Rows of 1/odds to rows of fair chances."""
    p = np.asarray(implied, float)
    lo, hi = np.ones(len(p)), np.full(len(p), 4.)
    for _ in range(60):
        k = (lo + hi)/2
        big = (p**k[:, None]).sum(1) > 1
        lo, hi = np.where(big, k, lo), np.where(big, hi, k)
    q = p**((lo + hi)/2)[:, None]
    return q/q.sum(1, keepdims=True)


def fair(odds):
    """The fair chances of one complete market, or None when the prices cannot be right."""
    try:
        odds = [float(x) for x in odds if not isinstance(x, bool)] if all(not isinstance(x, bool) for x in odds) else []
    except (TypeError, ValueError):
        return None
    if len(odds) < 2 or not all(math.isfinite(x) and x > 1 for x in odds) or not 1 < sum(1/x for x in odds) <= 1 + MOST_MARGIN:
        return None
    return [float(x) for x in power([[1/x for x in odds]])[0]]


def solve(result, over):
    """(log home rate, log away rate) of every row. ``result``: fair home, draw and away chances. ``over``: the fair chance of three goals or more.

    The least weighted distance between the four chances and those of independent Poisson goals (Gauss-Newton)."""
    result, over = np.asarray(result, float), np.asarray(over, float)
    want = np.column_stack([result, over])
    weight = 1/np.sqrt(np.column_stack([result, over*(1 - over)]))
    total, lead = 2.6 + 3*(over - .5), 1.6*(result[:, 0] - result[:, 2])
    x = np.log(np.clip(np.column_stack([total + lead, total - lead])/2, .15, 5))
    for _ in range(60):
        rate = np.exp(x)
        p = N.poisson(rate)                                     # row, side, goals
        d = N.K*p - rate[:, :, None]*p                          # its change with the log rate. The last cell takes what the others lose
        d[:, :, -1] = -d[:, :, :-1].sum(2)
        cells = p[:, 0, :, None]*p[:, 1, None, :], d[:, 0, :, None]*p[:, 1, None, :], p[:, 0, :, None]*d[:, 1, None, :]
        have, by_home, by_away = (np.stack([q[:, m].sum(1) for m in (HOME, DRAW, AWAY, OVER)], 1) for q in cells)
        gap, slope = (have - want)*weight, np.stack([by_home*weight, by_away*weight], 2)
        turned = slope.transpose(0, 2, 1)
        step = -np.linalg.solve(turned @ slope + 1e-12*np.eye(2), (turned @ gap[:, :, None]))[:, :, 0]
        x = np.clip(x + np.clip(step, -.5, .5), -3., 2.)
        if np.abs(step).max() < 1e-13:
            break
    return x


def chances(prices):
    """[fair home, draw, away, over 2.5] of one match's two markets, or None."""
    try:
        result, goals = fair([prices["1x2"][k] for k in RESULT]), fair([prices["over_under"][k] for k in GOALS])
    except BAD:
        return None
    return [*result, goals[0]] if result and goals else None


def rates(prices):
    """(home goals, away goals) that the two markets expect, or None without both of them."""
    c = chances(prices)
    return None if c is None else tuple(float(v) for v in np.exp(solve([c[:3]], [c[3]])[0]))


# ------------------------------------------------------------------ goal rates to score tables

def shape(path=None):
    x = json.loads(Path(path or Path(__file__).with_name("v70_shape.json")).read_text(encoding="utf-8"))
    if x["version"] != VERSION or np.array(x.get("table")).shape != (6, N.COMMON**2 + 1):
        raise ValueError("this is not V70's frozen correction")
    return x


def plain_tables(logs):
    """Independent Poisson goals, before the correction."""
    p = N.poisson(np.exp(logs))
    q = p[:, 0, :, None]*p[:, 1, None, :]
    return q/q.sum((1, 2), keepdims=True)


def looks_at(logs):
    """What the correction depends on: the two log rates, their squares and their product."""
    u, v = np.asarray(logs, float).T
    return np.column_stack([u, v, u*u, v*v, u*v])


def from_logs(logs, frozen):
    return N.atlas(plain_tables(logs), looks_at(logs), frozen)


def tables(prices, frozen):
    """(the score table of every match, its two goal rates). Every match must have both markets. One match at a time, so that the
    same prices always give the same numbers."""
    logs = []
    for p in prices:
        c = chances(p)
        if c is None:
            raise ValueError("a match without both markets")
        logs.append(solve([c[:3]], [c[3]])[0])
    q = np.concatenate([from_logs(x[None], frozen) for x in logs]) if logs else np.zeros((0, N.CELLS, N.CELLS))
    return q, [tuple(float(v) for v in np.exp(x)) for x in logs]


# ------------------------------------------------------------------ pairs

def pairs(q, home, away, kickoffs, lists, books, at, most):
    """(the likeliest pairs that one of ``books`` prices in full, how many likelier pairs than the first one have no such bookmaker).

    Every pair of four different teams is looked at, without a shortlist. Both matches start at least an hour after ``at``."""
    out, passed = [], 0
    if len(q) < LEAST_MATCHES:
        return out, passed
    for x, y, chance in zip(*N.ranked_pairs(q, home, away)):
        i, j = sorted((int(x), int(y)), key=lambda k: (kickoffs[k], k))
        if min(kickoffs[i], kickoffs[j]) < at + LEAD:
            continue
        lines = N.five_lines(q[i], q[j])
        bet = N.offer(lines, lists[i], lists[j], books) if lists[i] and lists[j] else None
        if bet:
            out.append({"matches": (i, j), "chance": float(chance), "lines": lines, "offer": bet})
            if len(out) == most:
                break
        elif not out:
            passed += 1
    return out, passed


# ------------------------------------------------------------------ for the page alone: nothing here changes a pick

def _cell(score):
    h, a = (min(int(v), N.CELLS - 1) for v in score.split("-"))
    return h, a


def missed(lines, grids, scores):
    """Why a card of two finished matches did not win, or None for one that did.

    "kind": "one score" or "both scores" stood on no line, or "not together": both were there, on different lines."""
    if list(scores) in [list(x) for x in lines]:
        return None
    legs = []
    for side, (score, g) in enumerate(zip(scores, grids)):
        g = np.asarray(g, float)
        chance = float(g[_cell(score)])
        legs.append({"score": score, "on_a_line": score in {x[side] for x in lines}, "chance": chance, "rank": 1 + int((g[:10, :10] > chance).sum())})
    off = [sum(abs(int(a) - int(b)) for said, real in zip(line, scores) for a, b in zip(said.split("-"), real.split("-"))) for line in lines]
    gone = sum(not x["on_a_line"] for x in legs)
    return {"kind": ("not together", "one score", "both scores")[gone], "legs": legs, "nearest": {"line": off.index(min(off)) + 1, "goals": min(off)}}


def fixed_goals(lines):
    """The teams whose goal count is the same in all five lines: the card loses whenever one of them scores another number."""
    out = []
    for match in (0, 1):
        for n, side in enumerate(("home", "away")):
            seen = {int(x[match].split("-")[n]) for x in lines}
            if len(seen) == 1:
                out.append({"match": match, "side": side, "goals": seen.pop()})
    return out
