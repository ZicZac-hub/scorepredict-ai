"""V64's own mathematics. No file, clock, network or other engine is used here.

V64 predicts one thing: the exact five double of the two matches the owner names by hand as the
unofficial pair. V63 stays the official and primary engine, and nothing here is imported by it.

Four steps, each fitted and tested by ``v64_train``:

1. ``Strength``: Bayesian attack and defence of every team, learned match by match in time order (a Poisson
   Kalman filter on log goal rates). The opponent's strength, home advantage, each league's own goal level
   and the uncertainty of a team with few matches are part of the same calculation. Older matches fade.
   Measured expected goals replace part of the goals where the provider delivered them.
2. ``market_rates``: the two goal rates that the bookmakers' win/draw/win, goal-line and both-teams-to-score
   prices imply, found by V64's own fit.
3. ``combine``: a weighted geometric mean of the bookmakers' exact-score grid, the goal model at the market's
   rates and the goal model at V64's strengths. The weights come from earlier matches only.
4. ``five_lines``: all 10,000 pairs of exact scores are ranked and the five likeliest are taken. No line is
   forced in or out. ``dependence`` says what all five need.
"""
import math

import numpy as np

G = 11                                   # 0 to 9 goals exactly, and one last "10 or more" row and column
K = np.arange(G)
H, A = np.indices((G, G))
EXACT = (H < G - 1) & (A < G - 1)
SIDES = {"home": H > A, "draw": H == A, "away": H < A}
LOG_FACT = np.array([math.lgamma(k + 1) for k in K])
BAD = (ArithmeticError, AttributeError, IndexError, KeyError, TypeError, ValueError)
FRIENDLY = 667                           # API-Football's league id for club friendlies: neutral, no home advantage
NODES, NODE_WEIGHTS = np.polynomial.hermite_e.hermegauss(7)
NODE_WEIGHTS = NODE_WEIGHTS / NODE_WEIGHTS.sum()


def grid(q):
    """A checked 11 by 11 probability grid. Anything else is refused, never repaired."""
    q = np.asarray(q, dtype=float)
    if q.shape != (G, G) or not np.isfinite(q).all() or (q < 0).any() or not .999 <= float(q.sum()) <= 1.001:
        raise ValueError("invalid probability grid")
    return q / q.sum()


def _norm(q):
    q = np.maximum(np.asarray(q, dtype=float), 1e-15)
    return q / q.sum()


# ------------------------------------------------------------------ 1. team strength

START = {"mu": .27, "home": .22, "home_var": .02}


class Strength:
    """Attack and defence of every team as log-rate means and variances. Feed matches in time order.

    A match is a tuple (fixture id, day number, home id, away id, home goals, away goals, league id, extra)
    where ``extra`` is None or (home xG, away xG, home shots on target, away shots on target).
    Good attacks tend to go with good defences: ``link`` is that correlation, so a goal scored also says a
    little about the same team's defence."""

    def __init__(self, params):
        self.p, self.teams, self.leagues = params, {}, {}

    def _league(self, league):
        row = self.leagues.get(league)
        return row if row is not None else [START["mu"], self.p["league_var"], START["home"], START["home_var"], 0]

    def _team(self, team, t):
        """[attack, defence, their variances, their covariance, day, matches], aged to day ``t``.

        The variances grow with the time since the last match, up to where every team starts."""
        p = self.p
        top, link = p["team_var"], p["link"]
        row = self.teams.get(team)
        if row is None:
            return [0., 0., top, top, link*top, t, 0]
        grow = p["fade"]*max(t - row[5], 0.)
        return [row[0], row[1], min(row[2] + grow, top), min(row[3] + grow, top), min(row[4] + link*grow, link*top), t, row[6]]

    def _expect(self, home, away, league, t):
        lg, h, a = self._league(league), self._team(home, t), self._team(away, t)
        edge, edge_var = (0., 0.) if league == FRIENDLY else (lg[2], lg[3])
        return (lg, h, a, lg[0] + edge + h[0] - a[1], lg[1] + edge_var + h[2] + a[3], lg[0] + a[0] - h[1], lg[1] + a[2] + h[3])

    def rates(self, home, away, league, t):
        """(home log rate, its variance, away log rate, its variance, matches known of each team). Changes nothing."""
        lg, h, a, mh, vh, ma, va = self._expect(home, away, league, t)
        return mh, vh, ma, va, h[6], a[6]

    def learn(self, match):
        """Update both teams and the league from one finished match. Returns the goals expected before it."""
        _, t, home, away, hg, ag, league, extra = match
        lg, h, a, mh, vh, ma, va = self._expect(home, away, league, t)
        yh, ya = float(hg), float(ag)
        if extra:
            for w, xh, xa, scale in ((self.p["xg_share"], extra[0], extra[1], 1.),
                                     (self.p["shot_share"], extra[2], extra[3], self.p["goals_per_shot"])):
                if xh is not None and xa is not None:
                    yh, ya = (1 - w)*yh + w*scale*xh, (1 - w)*ya + w*scale*xa
                    break
        lh, la = math.exp(mh + vh/2), math.exp(ma + va/2)
        eh, ch = (min(yh, 6.) - lh)/(1 + lh*vh), lh/(1 + lh*vh)
        ea, ca = (min(ya, 6.) - la)/(1 + la*va), la/(1 + la*va)
        v = lg[1]
        lg[0], lg[1] = lg[0] + v*(eh + ea), max(v - v*v*(ch + ca), 1e-5)
        if league != FRIENDLY:
            v = lg[3]
            lg[2], lg[3] = lg[2] + v*eh, max(v - v*v*ch, 1e-5)
        lg[4] += 1
        self.leagues[league] = lg
        # Goals scored (e, c) speak about the attack, goals conceded (f, d) with the opposite sign about the defence.
        for key, row, e, c, f, d in ((home, h, eh, ch, ea, ca), (away, a, ea, ca, eh, ch)):
            att, dfn, pa, pd, pc = row[:5]
            self.teams[key] = [att + pa*e - pc*f, dfn + pc*e - pd*f, pa - pa*pa*c - pc*pc*d, pd - pc*pc*c - pd*pd*d,
                               pc - pa*pc*c - pc*pd*d, t, row[6] + 1]
        return lh, la


# ------------------------------------------------------------------ 2. goal distributions

def _tail(p):
    """Everything above nine goals belongs to the last cell."""
    p[..., -1] = np.maximum(1 - p[..., :-1].sum(-1), 0.)
    return p


def poisson(rate):
    rate = np.asarray(rate, dtype=float)[..., None]
    return _tail(np.exp(-rate + K*np.log(rate) - LOG_FACT))


def negative_binomial(rate, size):
    """More very low and very high counts than Poisson at the same mean. A large ``size`` is Poisson."""
    rate = np.asarray(rate, dtype=float)[..., None]
    gam = np.array([math.lgamma(k + size) - math.lgamma(size) for k in K])
    return _tail(np.exp(gam - LOG_FACT + size*np.log(size/(size + rate)) + K*np.log(rate/(size + rate))))


def uncertain_poisson(log_rate, variance):
    """Poisson goals when the log rate itself is only known with this variance (Bayesian prediction)."""
    log_rate, variance = np.asarray(log_rate, dtype=float), np.asarray(variance, dtype=float)
    return sum(w*poisson(np.exp(log_rate - variance/2 + np.sqrt(variance)*x)) for x, w in zip(NODES, NODE_WEIGHTS))


def dixon_coles(q, lh, la, rho):
    """Dixon and Coles' correction of 0-0, 1-0, 0-1 and 1-1. ``rho`` below zero: more 0-0 and 1-1."""
    q = np.array(q, dtype=float)
    lh, la = np.asarray(lh, dtype=float), np.asarray(la, dtype=float)
    for (h, a), factor in (((0, 0), 1 - lh*la*rho), ((0, 1), 1 + lh*rho), ((1, 0), 1 + la*rho), ((1, 1), 1 - rho)):
        q[..., h, a] *= np.maximum(factor, 1e-3)
    return q / q.sum((-2, -1), keepdims=True)


def bivariate_poisson(lh, la, shared):
    """Karlis and Ntzoufras' model: ``shared`` goals fall to both teams together."""
    lh, la = np.atleast_1d(np.asarray(lh, dtype=float)), np.atleast_1d(np.asarray(la, dtype=float))
    ph, pa = (np.exp(-m[:, None] + K*np.log(m)[:, None] - LOG_FACT) for m in
              (np.maximum(lh - shared, .02), np.maximum(la - shared, .02)))
    q = np.zeros((len(lh), G, G))
    for k in range(G if shared > 0 else 1):
        c = math.exp(-shared + k*math.log(shared) - LOG_FACT[k]) if shared > 0 else 1.
        q[:, k:, k:] += c*ph[:, :G-k, None]*pa[:, None, :G-k]
    return q / q.sum((1, 2), keepdims=True)


def goal_grid(lh, la, shape):
    """V64's score grid for two goal rates. ``shape``: the fitted ``size`` and ``rho``."""
    lh, la = (min(max(float(x), .05), 7.) for x in (lh, la))
    size = shape.get("size")
    ph, pa = (poisson(x) if not size else negative_binomial(x, size) for x in (lh, la))
    return _norm(dixon_coles(np.outer(ph, pa), lh, la, shape.get("rho", 0.)))


# ------------------------------------------------------------------ 3. bookmaker prices

def fair(prices, method="power"):
    """Probabilities without the bookmaker's margin, or None for an incomplete list (no margin)."""
    keys = list(prices)
    raw = np.array([1/float(prices[k]) for k in keys])
    if len(raw) < 2 or not np.isfinite(raw).all() or (raw <= 0).any() or (raw >= 1).any() or raw.sum() < 1:
        return None
    if method == "proportional":
        p = raw/raw.sum()
    elif method == "shin":
        if len(raw) == 2:                    # with two outcomes Shin's method takes half the margin from each
            p = raw - (raw.sum() - 1)/2
            if p.min() <= 0:
                return None
        else:
            lo, hi, square = 0., .999, raw*raw/raw.sum()
            for _ in range(40):
                z = (lo + hi)/2
                lo, hi = (z, hi) if (np.sqrt(z*z + 4*(1 - z)*square) - z).sum() > 2*(1 - z) else (lo, z)
            p = (np.sqrt(hi*hi + 4*(1 - hi)*square) - hi)/(2*(1 - hi))
    else:
        lo, hi = 1., 6.
        for _ in range(40):
            k = (lo + hi)/2
            lo, hi = (k, hi) if (raw**k).sum() > 1 else (lo, k)
        p = raw**hi
    return dict(zip(keys, (p/p.sum()).tolist()))


def score_grid(lists, method="power", shape=None, rates=None):
    """The bookmakers' exact-score grid: the middle value over the accepted lists, or None.

    ``lists``: one {(home goals, away goals): decimal price} per bookmaker. A score that a bookmaker does not
    offer is unknown there, not impossible. Its list is read as a statement about the scores it does offer;
    the rest is V64's own goal model at ``rates``, or at the rates the lists themselves imply."""
    fairs = []
    for x in lists:
        f = fair(x, method)
        if f:
            p, listed = np.zeros((G, G)), np.zeros((G, G), dtype=bool)
            for (h, a), v in f.items():
                cell = min(h, G-1), min(a, G-1)
                p[cell] += v
                listed[cell] = True
            fairs.append((p, listed & EXACT))
    if not fairs:
        return None
    shape = shape or {}
    if rates is None:
        rough = _norm(np.median([p for p, _ in fairs], axis=0))
        rates = market_rates(_marginals(rough), shape)
    backing = goal_grid(*rates, shape)
    full = []
    for p, listed in fairs:
        inside = float(p[listed].sum())
        full.append(np.where(listed, p/inside*float(backing[listed].sum()), backing) if inside > 0 else backing)
    return _norm(np.median(full, axis=0))


def _marginals(q):
    total = H + A
    out = {"home": q[SIDES["home"]].sum(), "draw": q[SIDES["draw"]].sum(), "away": q[SIDES["away"]].sum(),
           "btts": q[(H > 0) & (A > 0)].sum()}
    for line in range(8):
        out[f"over_{line}.5"] = q[total > line].sum()
    return {k: float(v) for k, v in out.items()}


MASKS = None


def _table(shape):
    """Every market probability on a lattice of goal rates, once per shape."""
    global MASKS
    key = (shape.get("size"), shape.get("rho", 0.))
    if MASKS is None or MASKS[0] != key:
        rates = np.exp(np.linspace(math.log(.12), math.log(5.5), 90))
        ph = np.stack([poisson(r) if not key[0] else negative_binomial(r, key[0]) for r in rates])
        table = {}
        names = ["home", "draw", "away", "btts", *(f"over_{n}.5" for n in range(8))]
        lh, la = np.meshgrid(rates, rates, indexing="ij")
        q = dixon_coles(ph[:, None, :, None]*ph[None, :, None, :], lh, la, key[1])
        for name in names:
            mask = SIDES.get(name, (H > 0) & (A > 0) if name == "btts" else H + A > int(name[5:6]) if name[:4] == "over" else None)
            table[name] = q[..., mask].sum(-1)
        MASKS = (key, rates, table)
    return MASKS[1], MASKS[2]


def market_rates(offers, shape):
    """The two goal rates that best explain the bookmakers' fair win/draw/win, goal lines and both-teams-to-score.

    ``offers``: {"home", "draw", "away", "over_2.5", ...: probability}. Needs win/draw/win and a goal line."""
    if not all(k in offers for k in ("home", "draw", "away")) or not any(k.startswith("over_") for k in offers):
        return None
    rates, table = _table(shape)
    error, step = 0., math.log(rates[1]/rates[0])
    for name, p in offers.items():
        if name in table:
            error = error + (table[name] - p)**2/max(p*(1 - p), .03)
    i, j = np.unravel_index(int(np.argmin(error)), error.shape)
    move = np.zeros(2)
    if 0 < i < len(rates) - 1 and 0 < j < len(rates) - 1:       # the lowest point of the bowl through the nine nearest points
        e = error[i-1:i+2, j-1:j+2]
        slope = np.array([e[2, 1] - e[0, 1], e[1, 2] - e[1, 0]])/2
        cross = (e[2, 2] - e[2, 0] - e[0, 2] + e[0, 0])/4
        bend = np.array([[e[2, 1] - 2*e[1, 1] + e[0, 1], cross], [cross, e[1, 2] - 2*e[1, 1] + e[1, 0]]])
        if np.linalg.det(bend) > 1e-15 and bend[0, 0] > 0:
            move = np.clip(-np.linalg.solve(bend, slope), -1, 1)
    return tuple(float(rates[at]*math.exp(step*x)) for at, x in zip((i, j), move))


# ------------------------------------------------------------------ 4. one grid per match

def tilt(q, home, away):
    """Make each goal of a side more or less likely by a factor exp(x), goals counted to six."""
    return _norm(q*np.exp(home*np.minimum(H, 6) + away*np.minimum(A, 6)))


def combine(parts, weights):
    """Weighted geometric mean of the grids that exist. A missing part's weight goes to the others."""
    have = {k: float(weights.get(k, 0.)) for k, q in parts.items() if q is not None and weights.get(k, 0.) > 0}
    total = sum(have.values())
    if not total > 0:
        raise ValueError("no probability source")
    power = sum(float(w) for w in weights.values())        # the fitted sharpness stays whatever is missing
    return _norm(np.exp(sum(w/total*power*np.log(_norm(parts[k])) for k, w in have.items())))


KNOWN_MATCHES = 8                        # a team needs this many earlier matches before its strength counts


def strength_rates(seen, line):
    """Goal rates from ``Strength.rates`` through the fitted straight line, or None for a team hardly seen."""
    if seen is None or min(seen[4], seen[5]) < KNOWN_MATCHES:
        return None
    return math.exp(line[0] + line[1]*seen[0]), math.exp(line[2] + line[3]*seen[2])


def sources(lists, offered, seen, settings):
    """V64's three separate grids of one match: {"scores", "market", "strength"}, None where evidence is missing.

    ``lists``: the accepted exact-score lists. ``offered``: fair goal-market probabilities. ``seen``: ``Strength.rates``."""
    shape = settings["shape"]
    rates = market_rates(offered, shape) if offered else None
    scores = score_grid(lists, settings["margin_method"], shape, rates) if lists else None
    if rates is None and scores is not None:
        rates = market_rates(_marginals(scores), shape)
    own = strength_rates(seen, settings["strength_line"])
    return ({"scores": scores, "market": goal_grid(*rates, shape) if rates else None,
             "strength": goal_grid(*own, shape) if own else None},
            {"market": rates, "strength": own})


# ------------------------------------------------------------------ 5. the five lines

def five_lines(a, b, k=5):
    """The ``k`` likeliest pairs of exact scores of all 10,000, or None when "10 or more" goals could outrank one.

    Taking the likeliest lines is what maximises the chance that one of them comes in, given the two grids."""
    a, b = grid(a), grid(b)
    pa, pb = (np.where(EXACT, q, 0.).ravel() for q in (a, b))
    joint = np.outer(pa, pb)
    flat = np.argsort(-joint.ravel(), kind="stable")[:4*k]
    best = sorted(((float(joint.flat[i]), divmod(int(i)//(G*G), G), divmod(int(i) % (G*G), G)) for i in flat),
                  key=lambda x: (-x[0], x[1], x[2]))[:k]
    tail = max(float(a[~EXACT].max()*b.max()), float(b[~EXACT].max()*a.max()))
    if len(best) != k or best[-1][0] <= 0 or best[-1][0] <= tail:
        return None
    return best


def joint_rank(a, b, real_a, real_b):
    """How many of the exact pairs were called more likely than the real one, plus one."""
    a, b = grid(a), grid(b)
    p = float(a[real_a]*b[real_b])
    return int((np.outer(a[EXACT], b[EXACT]) > p*(1 + 1e-12)).sum()) + 1, p


def text(score):
    return f"{score[0]}-{score[1]}"


HIGH = 4                                 # goals in a match, or by one team, that count as high scoring


def outlook(q):
    """What one grid says about goals, for the page and the warnings."""
    q = grid(q)
    return {"expected_goals": [round(float((q*x).sum()), 3) for x in (H, A)],
            "home": round(float(q[SIDES["home"]].sum()), 5), "draw": round(float(q[SIDES["draw"]].sum()), 5),
            "away": round(float(q[SIDES["away"]].sum()), 5), "home_no_goal": round(float(q[0].sum()), 5),
            "away_no_goal": round(float(q[:, 0].sum()), 5), "home_3_or_more": round(float(q[3:].sum()), 5),
            "away_3_or_more": round(float(q[:, 3:].sum()), 5), "home_4_or_more": round(float(q[HIGH:].sum()), 5),
            "away_4_or_more": round(float(q[:, HIGH:].sum()), 5), "total_4_or_more": round(float(q[H + A >= HIGH].sum()), 5),
            "margin_3_or_more": round(float(q[np.abs(H - A) >= 3].sum()), 5),
            "away_win_to_nil": round(float(q[0, 1:].sum()), 5)}


REALISTIC = .20                          # a result or goal count at least this likely is worth a warning when left out


def dependence(a, b, lines, names):
    """What all five lines need together. ``names``: ((home, away), (home, away)). A description, never a filter."""
    out = []
    for i, (q, teams) in enumerate(zip((grid(a), grid(b)), names)):
        scores = [line[i] for line in lines]
        match = f"{teams[0]} v {teams[1]}"
        for side, axis in ((0, 0), (1, 1)):
            goals = {s[axis] for s in scores}
            if len(goals) == 1:
                n = goals.pop()
                p = float(q.sum(axis=1 - axis)[n])
                words = "fail to score" if n == 0 else f"score exactly {n}"
                out.append({"kind": "same_goals", "match": match, "team": teams[side], "goals": n, "chance": round(p, 5),
                            "text": f"All five lines need {teams[side]} to {words} ({p:.0%})"})
        results = {("home" if h > x else "away" if x > h else "draw") for h, x in scores}
        if len(results) == 1:
            r = results.pop()
            p = float(q[SIDES[r]].sum())
            say = "a draw" if r == "draw" else f"{teams[0 if r == 'home' else 1]} to win"
            out.append({"kind": "one_result", "match": match, "result": r, "chance": round(p, 5), "text": f"All five lines need {say} ({p:.0%})"})
        elif "away" not in results and float(q[SIDES["away"]].sum()) >= REALISTIC:
            p = float(q[SIDES["away"]].sum())
            out.append({"kind": "no_away_win", "match": match, "chance": round(p, 5), "text": f"No line has {teams[1]} winning ({p:.0%})"})
        most = max(set(scores), key=lambda s: (scores.count(s), -scores.index(s)))
        if scores.count(most) >= 4:
            out.append({"kind": "repeated", "match": match, "score": text(most), "lines": scores.count(most),
                        "text": f"{text(most)} is on {scores.count(most)} of 5 lines for {match}"})
        p = float(q[H + A >= HIGH].sum())
        if all(sum(s) < HIGH for s in scores) and p >= REALISTIC:
            out.append({"kind": "no_high_score", "match": match, "chance": round(p, 5), "text": f"No line has 4 or more goals in {match} ({p:.0%})"})
    return out
