"""V59: every improvement idea tested on the same settled matches, day by day, forward only.

Offline and read-only. Nothing here can reach a pick: no live module imports it. The input is a
list of settled senior league matches of every league (``v59_dataset.build``), each with the
bookmaker prices usable 60 minutes before kickoff (the V52/V57 match grid's own cutoff), prices
of other times, team evidence known by then, and the verified 90-minute score.

Rules
* A day's setting is fitted only on matches of earlier Sydney days whose final whistle had gone
  (kickoff + 2 h 15) before that day's first possible lock. The first test day needs 400 of them.
* Every idea is compared with the unchanged baseline on the same matches. The gain is the mean
  difference in log probability of the real score. Its range comes from resampling whole days,
  because matches of one day share conditions. The range is widened for the number of ideas
  tried (Bonferroni), so one lucky idea out of many does not count as proof.
* Doubles are counted once per day. Because 25 to 30 days cannot separate a 9% from an 11%
  chance, the ten best disjoint pairs of each day are reported beside the single pick.
"""
from collections import defaultdict
from datetime import timedelta
import math

import numpy as np

G = 11
H, A = np.indices((G, G))
KNOWN_AFTER = timedelta(hours=2, minutes=15)
MIN_TRAIN = 400
GAP = 20                    # minutes between the two kickoffs, as V57
FLOOR = .05
SEED, DRAWS = 20261222, 4000


def norm(q):
    q = np.maximum(np.asarray(q, dtype=float), 1e-12)
    return q / q.sum()


def score_index(row):
    return min(int(row["actual"][0]), G - 1), min(int(row["actual"][1]), G - 1)


def logp(q, row):
    return math.log(max(float(q[score_index(row)]), 1e-12))


def earlier(rows, day, start):
    return [r for r in rows if r["day"] < day and r["ko"] + KNOWN_AFTER < start]


# ------------------------------------------------------------------ ideas
# Each idea: (which matches it applies to, candidate settings, how a setting changes the grid).
# The first setting must leave the grid unchanged. Settings are chosen on earlier matches only,
# with a small penalty that keeps the unchanged grid unless another setting is clearly better.

def pool(q, parts):
    left = 1 - sum(w for w, _ in parts)
    return norm(np.exp(left*np.log(norm(q)) + sum(w*np.log(norm(p)) for w, p in parts)))


def tilt(q, home, away):
    """Multiply the chance of h-a by exp(home*h + away*a), goals counted to five."""
    return norm(norm(q) * np.exp(home*np.minimum(H, 5) + away*np.minimum(A, 5)))


def strength(r, s):
    w = s / 3
    return pool(r["grid"], [(w, r["comps"][k]) for k in ("history", "form", "elo")]) if s else r["grid"]


def xg(r, s):
    return pool(r["grid"], [(s, r["comps"]["xg_provider"])]) if s else r["grid"]


def goals_level(r, s):
    return tilt(r["grid"], *s) if any(s) else r["grid"]


def keeper_striker(r, s):
    f, (attack, defence) = r["late"], s
    if not (attack or defence):
        return r["g25"]
    return tilt(r["g25"], -attack*f["patt_h"] + defence*f["pdef_a"], -attack*f["patt_a"] + defence*f["pdef_h"])


def keeper(r, s):
    return tilt(r["g25"], s*r["gk"][1], s*r["gk"][0]) if s else r["g25"]


def lineups(r, s):
    f, (own, other) = r["late"], s
    if not (own or other):
        return r["g25"]
    return tilt(r["g25"], -own*f["chg_h"]/11 + other*f["chg_a"]/11, -own*f["chg_a"]/11 + other*f["chg_h"]/11)


def movement(r, s):
    return norm(norm(r["grid"]) * (norm(r["g60"])/norm(r["g360"]))**s) if s else r["grid"]


LOW = [(0, 0), (1, 0), (0, 1), (1, 1)]


def low_scores(r, s):
    if not any(s):
        return r["grid"]
    q = norm(r["grid"]).copy()
    q[0, 0] *= math.exp(s[0])
    q[1, 0] *= math.exp(s[1])
    q[0, 1] *= math.exp(s[1])
    q[1, 1] *= math.exp(s[2])
    return norm(q)


def sharpen(r, s):
    return norm(norm(r["grid"])**s) if s != 1 else r["grid"]


STEP = (0, -.08, -.04, .04, .08)
IDEAS = {
    "Dynamic team strength": (lambda r: all(k in r["comps"] for k in ("history", "form", "elo")),
                              (0, .05, .1, .15, .2, .3), strength, "grid"),
    "Expected goals (provider xG)": (lambda r: "xg_provider" in r["comps"], (0, .05, .1, .15, .2, .3), xg, "grid"),
    "Goal-level calibration": (lambda r: True, [(a, b) for a in STEP for b in STEP], goals_level, "grid"),
    "Striker and defence absences": (lambda r: r.get("g25") is not None and r["late"]["has_players"] and r["late"]["has_lineups"],
                                     [(a, b) for a in (0, .15, .3, .6) for b in (0, .15, .3, .6)], keeper_striker, "g25"),
    "Goalkeeper change": (lambda r: r.get("g25") is not None and r.get("gk") is not None, (0, -.1, -.05, .05, .1, .2), keeper, "g25"),
    "Confirmed line-up changes": (lambda r: r.get("g25") is not None and r["late"]["has_lineups"],
                                  [(a, b) for a in (0, -.15, .15, .3) for b in (0, -.15, .15, .3)], lineups, "g25"),
    "Bookmaker price movement": (lambda r: r.get("g360") is not None, (0, -.5, -.25, .25, .5, 1), movement, "grid"),
    "Low-score correction": (lambda r: True, [(a, b, c) for a in (0, -.1, .1) for b in (0, -.05, .05) for c in (0, -.1, .1)],
                             low_scores, "grid"),
    "Joint exact-score sharpness": (lambda r: True, (1, .9, .95, 1.05, 1.1), sharpen, "grid"),
}


def day_range(by_day, level=.05, draws=DRAWS, seed=SEED):
    """Mean and range of per-match gains, resampling whole days."""
    groups = [(sum(v), len(v)) for v in by_day.values() if v]
    if not groups:
        return None
    s, n = (np.array(x, dtype=float) for x in zip(*groups))
    pick = np.random.default_rng(seed).integers(0, len(s), (draws, len(s)))
    means = np.sort(s[pick].sum(1) / n[pick].sum(1))
    return {"games": int(n.sum()), "days": len(s), "gain": float(s.sum()/n.sum()),
            "low": float(means[int(level/2*draws)]), "high": float(means[int((1-level/2)*draws)-1])}


def walk(rows, starts, name):
    """({fixture: adjusted grid}, {day: gains}, settings used). One fold per day, earlier matches only."""
    applies, settings, change, base = IDEAS[name]
    use = [r for r in rows if applies(r)]
    table = np.array([[logp(change(r, s), r) for s in settings] for r in use]) if use else np.zeros((0, len(settings)))
    index = {id(r): i for i, r in enumerate(use)}
    grids, gains, chosen = {}, {}, {}
    for day in sorted({r["day"] for r in use}):
        train = [index[id(r)] for r in earlier(use, day, starts[day])]
        held = [r for r in use if r["day"] == day]
        if len(train) < (MIN_TRAIN if len(use) > 1500 else 150):
            continue
        total = table[train].sum(0) - 2.0*(np.arange(len(settings)) > 0)      # about one AIC unit pair
        best = int(total.argmax())
        chosen[day] = settings[best]
        gains[day] = [table[index[id(r)], best] - table[index[id(r)], 0] for r in held]
        for r in held:
            grids[r["fixture_id"]] = change(r, settings[best])
    return grids, gains, chosen


# ------------------------------------------------------------------ doubles

def leg_top(q):
    cells = sorted(((float(q[h, a]), (h, a)) for h in range(G-1) for a in range(G-1)), key=lambda x: (-x[0], x[1]))[:5]
    return cells


def joint(ta, tb):
    best = sorted(((pa*pb, sa, sb) for pa, sa in ta for pb, sb in tb), key=lambda x: (-x[0], x[1], x[2]))[:5]
    return sum(x[0] for x in best), [(a, b) for _, a, b in best]


def pairs(rows, grids, *, gap=GAP):
    """Every pair of one day with four different teams and kickoffs within ``gap`` minutes."""
    tops = [(r, leg_top(norm(grids[r["fixture_id"]]))) for r in sorted(rows, key=lambda r: (r["ko"], r["fixture_id"]))]
    out = []
    for i, (a, ta) in enumerate(tops):
        for b, tb in tops[i+1:]:
            if gap is not None and (b["ko"]-a["ko"]).total_seconds() > gap*60:
                break
            if len({*a["teams"], *b["teams"]}) < 4:
                continue
            mass, lines = joint(ta, tb)
            out.append({"mass": mass, "legs": (a, b), "lines": lines, "at": a["ko"],
                        "hit": (tuple(a["actual"]), tuple(b["actual"])) in lines})
    return out


def disjoint(found, k):
    out, used = [], set()
    for p in sorted(found, key=lambda p: -p["mass"]):
        ids = {r["fixture_id"] for r in p["legs"]}
        if not ids & used:
            out.append(p)
            used |= ids
            if len(out) == k:
                break
    return out


def wilson(w, n, z=1.959964):
    if not n:
        return None
    p, d = w/n, 1 + z*z/n
    mid, half = (p + z*z/(2*n))/d, z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return [max(0., mid-half), min(1., mid+half)]


def tally(picks, days):
    n, w = len(picks), sum(p["hit"] for p in picks)
    return {"days": days, "picks": n, "hits": w, "rate": w/n if n else None, "range": wilson(w, n),
            "expected": sum(p["mass"] for p in picks)}


# How a day's pair is chosen. Each policy sees a kickoff window only when it opens, except
# "best of the day", which ranks the whole day on the prices of each match's own window and so
# is an upper mark for waiting, not a policy that can be followed exactly.

def windows(found):
    out = defaultdict(list)
    for p in found:
        out[p["at"]].append(p)
    return [max(v, key=lambda p: p["mass"]) for _, v in sorted(out.items())]


def first_over(found, bar):
    return next((p for p in windows(found) if p["mass"] >= bar), None)


def wait_for(found, bar):
    """First window at or over the bar. If none comes, the last window over V57's floor."""
    seen = [p for p in windows(found) if p["mass"] >= FLOOR]
    return next((p for p in seen if p["mass"] >= bar), seen[-1] if seen else None)


BARS = (.05, .06, .07, .08, .09, .10, .11, .12)


def waiting(by_day, starts):
    """The bar is learned from earlier days: the one with the highest mean estimated chance."""
    days, out, bars = sorted(by_day), {}, {}
    for i, day in enumerate(days):
        past = days[:max(0, i-1)]         # leaves a full day between, so every earlier final is in
        if len(past) < 5:
            continue
        def worth(bar):
            got = [wait_for(by_day[d], bar) for d in past]
            return sum(p["mass"] for p in got if p) / len(past)
        bars[day] = max(BARS, key=worth)
        out[day] = {"first": first_over(by_day[day], FLOOR), "wait": wait_for(by_day[day], bars[day]),
                    "best": max(by_day[day], key=lambda p: p["mass"], default=None)}
    return out, bars


# ------------------------------------------------------------------ calibration of the doubles

def calibration(picks, edges=(0, .05, .06, .07, .08, .09, .10, .12, 1)):
    rows = []
    for lo, hi in zip(edges, edges[1:]):
        got = [p for p in picks if lo <= p["mass"] < hi]
        if got:
            w = sum(p["hit"] for p in got)
            rows.append({"from": lo, "to": hi, "pairs": len(got), "expected": sum(p["mass"] for p in got)/len(got),
                         "observed": w/len(got), "range": wilson(w, len(got)), "hits": w})
    return rows


# ------------------------------------------------------------------ why a double lost

def why_missed(grids, lines, scores):
    """Rank and chance of both real scores in the frozen grids, and one plain reason."""
    legs = []
    for q, s in zip(grids, scores):
        q = norm(q)
        p = float(q[min(s[0], G-1), min(s[1], G-1)])
        legs.append({"score": f"{s[0]}-{s[1]}", "chance": p, "rank": int((q > p + 1e-15).sum()) + 1})
    qa, qb = (norm(q) for q in grids)
    both = np.multiply.outer(qa, qb)
    p = legs[0]["chance"]*legs[1]["chance"]
    rank = int((both > p + 1e-15).sum()) + 1
    used = [{line[i] for line in lines} for i in (0, 1)]
    absent = [legs[i]["score"] not in used[i] for i in (0, 1)]
    if [x["score"] for x in legs] in [list(x) for x in lines]:
        reason = None
    elif all(absent):
        reason = "both_scores_not_on_the_lines"
    elif any(absent):
        reason = ("first" if absent[0] else "second") + "_score_not_on_the_lines"
    else:
        reason = "both_scores_on_the_lines_but_not_together"
    return {"legs": legs, "joint_rank": rank, "joint_chance": p, "reason": reason,
            "unlikely": [x["score"] for x in legs if x["rank"] > 10]}
