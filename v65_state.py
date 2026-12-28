"""How goals depend on time and score: V65's game-state model and its simulation. Numbers only, no network.

The provider's match lists hold the half-time score of about 190,000 matches, so what a team does after a
break it enters leading, level or behind can be measured. A lead at the break also says that the team was
better than expected. That is separated first: each side's rate is updated with its own first half (a gamma
prior), and only what is left is called an effect of the score. Goal minutes exist for a few hundred matches
only. They give the shape inside a half, shrunk towards a straight line.

``chain`` works out the exact distribution of the final score minute by minute. ``simulate`` draws matches with
a fixed seed and stops when the draws agree with themselves; the two must agree with each other. Nothing here
moves V65's grid: the weight is the one the study earned (``data/v65/state_model.json``), today zero.
"""
import math

import numpy as np

G = 11
STATES = ("behind by 2 or more", "behind by 1", "level", "ahead by 1", "ahead by 2 or more")
HALF, FULL = 45, 90
SEED = 20261228
MAX_DRAWS, BATCH, CLOSE = 60000, 10000, .004        # stop when no result chance moved by more between batches


def state(own, other):
    """Index in ``STATES`` from one side's view."""
    return np.clip(np.asarray(own) - np.asarray(other), -2, 2).astype(int) + 2


def updated(rate, share_first, goals_first, shape):
    """The side's full-match rate after its own first half: a gamma prior with this shape."""
    return rate*(shape + goals_first)/(shape + share_first*rate)


def fit(rates, first, second, *, shape_ladder=(4., 6., 8., 12., 18., 30.), pull=50.):
    """Shares of the halves, the prior's shape and one multiplier per state, from earlier matches only.

    ``rates``: (n, 2) goals expected before kickoff. ``first`` / ``second``: (n, 2) goals of each half.
    ``pull``: expected goals' worth of shrinkage of every multiplier towards one."""
    rates, first, second = (np.asarray(x, dtype=float) for x in (rates, first, second))
    share = float(first.sum()/(first.sum() + second.sum()))
    level = float((first.sum() + second.sum())/rates.sum())
    rates = rates*level
    at = np.stack([state(first[:, 0], first[:, 1]), state(first[:, 1], first[:, 0])], 1)

    def multipliers(shape):
        expected = (1 - share)*updated(rates, share, first, shape)
        base = float(second.sum()/expected.sum())
        got = [(float(second[at == s].sum()) + pull)/(base*float(expected[at == s].sum()) + pull) for s in range(5)]
        rate = expected*base*np.array(got)[at]
        return got, base, float((second*np.log(rate) - rate).mean())
    found = {k: multipliers(k) for k in shape_ladder}
    shape = max(found, key=lambda k: found[k][2])
    got, base, _ = found[shape]
    raw = [(float(second[at == s].sum()))/max(float(((1 - share)*rates)[at == s].sum()), 1e-9) for s in range(5)]
    counts = [int((at == s).sum()) for s in range(5)]
    goals = [int(second[at == s].sum()) for s in range(5)]
    return {"matches": len(rates), "level": round(level, 5), "first_half_share": round(share, 5), "prior_shape": shape, "second_half_level": round(base, 5),
            "multiplier": {n: round(x, 4) for n, x in zip(STATES, got)},
            "standard_error": {n: round(x/math.sqrt(max(g, 1)), 4) for n, x, g in zip(STATES, got, goals)},
            "without_separating_strength": {n: round(x, 4) for n, x in zip(STATES, raw)},
            "sides": dict(zip(STATES, counts)), "goals": dict(zip(STATES, goals))}


def _poisson(rate, top):
    k = np.arange(top)
    rate = np.asarray(rate, dtype=float)[..., None]
    p = np.exp(-rate + k*np.log(np.maximum(rate, 1e-12)) - np.array([math.lgamma(x + 1) for x in k]))
    p[..., -1] += np.maximum(1 - p.sum(-1), 0)
    return p


def final_grids(rates, model, neutral=False):
    """Full-time grids of many matches from the half-time model. ``neutral``: the same without state effects."""
    rates = np.asarray(rates, dtype=float)*model["level"]
    s, shape, base = model["first_half_share"], model["prior_shape"], model["second_half_level"]
    mult = np.ones(5) if neutral else np.array([model["multiplier"][n] for n in STATES])
    top = 7                                              # goals of one side in one half; more fall in the last cell
    n, out = len(rates), np.zeros((len(rates), G, G))

    def nb(rate, size):
        k = np.arange(top)
        gam = np.array([math.lgamma(x + size) - math.lgamma(size) - math.lgamma(x + 1) for x in k])
        rate = rate[:, None]
        p = np.exp(gam + size*np.log(size/(size + rate)) + k*np.log(rate/(size + rate)))
        p[:, -1] += np.maximum(1 - p.sum(1), 0)
        return p
    ph, pa = nb(s*rates[:, 0], shape), nb(s*rates[:, 1], shape)
    for h in range(top):
        for a in range(top):
            own = [(1 - s)*base*updated(rates[:, i], s, g, shape)*mult[int(state(g, o))] for i, g, o in ((0, h, a), (1, a, h))]
            # What is left of the prior after the first half is still uncertain: a negative binomial again.
            qh, qa = nb(own[0], shape + h), nb(own[1], shape + a)
            weight = ph[:, h]*pa[:, a]
            for x in range(top):
                for y in range(top):
                    out[:, min(h + x, G - 1), min(a + y, G - 1)] += weight*qh[:, x]*qa[:, y]
    return out/out.sum((1, 2), keepdims=True)


# ------------------------------------------------------------------ minutes

def minute_shape(minutes, pull=400.):
    """Chance weight of a goal in each of the 90 minutes, mean one in each half, from recorded goal minutes.

    Added time is stored as minute 45 or 90, so those minutes are left out of the fit. ``pull``: goals' worth
    of a flat shape. With a few hundred goals the slope stays close to flat, and says so."""
    minutes = np.array([m for m in minutes if 1 <= m <= 90 and m not in (45, 90)], dtype=float)
    out, slopes = np.ones(FULL), []
    for lo in (0, HALF):
        x = (minutes[(minutes > lo) & (minutes <= lo + HALF)] - lo - 22.5)/22.5
        slope = 3*float(x.sum())/(len(x) + pull) if len(x) else 0.        # moment estimate of a linear density
        slopes.append(round(min(max(slope, -.6), .6), 4))
        out[lo:lo + HALF] = 1 + slopes[-1]*((np.arange(HALF) + .5) - 22.5)/22.5
    return out, {"goals": len(minutes), "slope_first_half": slopes[0], "slope_second_half": slopes[1]}


def intensities(rates, model, shape):
    """Per-minute goal rates of both sides before any state effect, and the state multipliers."""
    s = model["first_half_share"]
    part = np.where(np.arange(FULL) < HALF, s/HALF, (1 - s)/HALF)*np.asarray(shape)
    return np.outer(part, np.asarray(rates, dtype=float)), np.array([model["multiplier"][n] for n in STATES])


def chain(rates, model, shape, start=(0, 0), minute=0):
    """Exact distribution of the final score when goals come minute by minute and depend on the score.

    ``start`` and ``minute`` are for "what if" questions before a match: a first goal at 20', a lead at 75'."""
    per, mult = intensities(rates, model, shape)
    p = np.zeros((G, G))
    p[start] = 1.
    h, a = np.indices((G, G))
    mh, ma = mult[state(h, a)], mult[state(a, h)]
    for t in range(minute, FULL):
        second = t >= HALF
        lh, la = per[t, 0]*(mh if second else 1), per[t, 1]*(ma if second else 1)
        go_h, go_a = p*lh, p*la
        new = p - go_h - go_a
        new[1:] += go_h[:-1]
        new[-1] += go_h[-1]
        new[:, 1:] += go_a[:, :-1]
        new[:, -1] += go_a[:, -1]
        p = new
    return np.maximum(p, 0)/np.maximum(p, 0).sum()


def simulate(rates, model, shape, seed=SEED):
    """The same process drawn at random with a fixed seed: (grid, what the draws say about their own accuracy)."""
    per, mult = intensities(rates, model, shape)
    rng, total, before, moves = np.random.default_rng(seed), np.zeros((G, G)), None, []
    n = first_goal = first_goal_won = 0
    sides = (lambda q: np.array([np.tril(q, -1).sum(), np.trace(q), np.triu(q, 1).sum()]))
    while n < MAX_DRAWS:
        h, a, first = np.zeros(BATCH, dtype=int), np.zeros(BATCH, dtype=int), np.zeros(BATCH, dtype=int)
        for t in range(FULL):
            # One draw per minute decides between a home goal, an away goal and none, as in ``chain``.
            u = rng.random(BATCH)
            mh, ma = (mult[state(h, a)], mult[state(a, h)]) if t >= HALF else (1., 1.)
            gh = u < per[t, 0]*mh
            ga = ~gh & (u < per[t, 0]*mh + per[t, 1]*ma)
            first = np.where((h + a == 0) & gh, 1, np.where((h + a == 0) & ga, 2, first))
            h, a = h + gh, a + ga
        np.add.at(total, (np.minimum(h, G - 1), np.minimum(a, G - 1)), 1)
        n += BATCH
        first_goal += int((first > 0).sum())
        first_goal_won += int((((first == 1) & (h > a)) | ((first == 2) & (a > h))).sum())
        now = sides(total/n)
        if before is not None:
            moves.append(float(np.abs(now - before).max()))
            if len(moves) >= 2 and max(moves[-2:]) < CLOSE:
                break
        before = now
    q = total/n
    return q, {"seed": seed, "draws": n, "largest_last_move": round(moves[-1], 5) if moves else None, "converged": bool(moves and moves[-1] < CLOSE),
               "largest_standard_error": round(float(np.sqrt(q*(1 - q)/n).max()), 5),
               "scorer_of_first_goal_wins": round(first_goal_won/max(first_goal, 1), 4)}


def scenarios(rates, model, shape):
    """Plain "what if" answers from the exact chain. None of them is a prediction that it will happen."""
    out = {}
    for name, start, minute in (("home scores first at 20'", (1, 0), 20), ("away scores first at 20'", (0, 1), 20), ("0-0 after 60'", (0, 0), 60),
                                ("home leads 1-0 after 75'", (1, 0), 75), ("away leads 0-1 after 75'", (0, 1), 75)):
        q = chain(rates, model, shape, start, minute)
        out[name] = {"home": round(float(np.tril(q, -1).sum()), 4), "draw": round(float(np.trace(q)), 4), "away": round(float(np.triu(q, 1).sum()), 4),
                     "another_goal": round(1 - float(q[start]), 4)}
    return out
