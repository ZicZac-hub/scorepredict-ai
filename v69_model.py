"""V69's model: the equal average of four football forecasts, five lines for every pair, and the best pair that can be bet on.

Results only. No bookmaker price, injury, line-up or AI opinion changes a forecast. Prices are read for one question alone:
can all five lines be bet at one bookmaker at the lock?

This file is self-contained on purpose (numpy only), so that no change to V64, V67 or V68 can change V69 without a review.
The maths is the maths that was replayed on 8,469 days. ``v69_atlas.json`` holds the frozen score corrections, fitted once on
calendar 2025. Nothing is refitted in live use.

A result row is (known, kickoff, fixture id, home id, away id, home goals, away goals, league id). Times are UTC seconds.
"""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import heapq
import json
import math
from pathlib import Path
import re
from zoneinfo import ZoneInfo

import numpy as np

VERSION = "v69-average-of-four-1"
SYDNEY, UTC = ZoneInfo("Australia/Sydney"), timezone.utc
CELLS = 11                                   # goals 0 to 9, and a last cell for ten or more
COMMON = 6                                   # the atlas corrects the 36 scores from 0-0 to 5-5
LEAGUE_MATCHES, TEAM_MATCHES = 80, 8         # earlier matches needed in this league, and of each team in this league
LEAST_MATCHES = 4                            # usable matches a day needs
CLASH = 48*3600                              # a team listed twice within this time has a doubtful date
STRENGTH = {"fade": .00015, "league_var": .1, "link": .85, "team_var": .08, "mean_fade": .0015}
START = {"mu": .27, "home": .22, "home_var": .02}
FRIENDLY = 667                               # the provider's club friendlies: no home edge
MODELS = ("Claude ratings + atlas", "V64 strength + atlas", "Fading strength + atlas", "Fading strength, no atlas")
LOG_FACT = np.array([math.lgamma(k + 1) for k in range(CELLS)])
K = np.arange(CELLS)

CUP = re.compile(r"\b(cup|pokal|pokalen|copa|coupe|coppa|kupa|kupası|kupasi|taça|taca|beker|trophy|shield|cupa|puchar|pohár|bikar|supercopa|supercup|friendl\w*)\b", re.I)
YOUTH = re.compile(r"\b(u1[5-9]|u2[0-3]|youth|reserves?|primavera|juniors?|juniores|sub-?1[5-9]|sub-?2[0-3]|next pro|revelação|revelacao|development|diski)\b", re.I)
WOMEN = re.compile(r"\b(women|womens|woman|feminine|feminin|femenil|femenina|frauen|damallsvenskan|wsl|nwsl|w)\b", re.I)
NOT_LEAGUES = {10, 666, 667}                 # the provider's friendlies


# ------------------------------------------------------------------ time and pool

def midnight(day):
    """12 am Sydney at the start of this match day, in UTC seconds. Right on both sides of daylight saving."""
    return datetime.fromisoformat(str(day)).replace(tzinfo=SYDNEY).timestamp()


def match_day(kickoff):
    return datetime.fromtimestamp(kickoff, SYDNEY).date().isoformat()


def senior(country, league, league_id):
    """A senior men's league. A league without a name is refused: nobody can say what it is."""
    words = f"{country or ''} {league or ''}"
    return bool(league) and int(league_id) not in NOT_LEAGUES and not any(x.search(words) for x in (CUP, YOUTH, WOMEN))


def doubtful(match, listed):
    """Is a team of this match listed for another match within 48 hours? ``listed``: (id, kickoff, home, away, status) of every match."""
    fid, kickoff, home, away = match
    return any(i != fid and abs(k - kickoff) < CLASH and s not in ("PST", "CANC", "ABD") and {home, away} & {h, a} for i, k, h, a, s in listed)


# ------------------------------------------------------------------ three sets of team ratings

class Ratings:
    """Claude's ratings. Log goal rate = league level + home edge + attack of one side - defence of the other."""
    STEP, LEAGUE_STEP = .045, .005

    def __init__(self):
        self.att, self.dfn, self.seen = defaultdict(float), defaultdict(float), defaultdict(int)
        self.level, self.edge, self.matches = defaultdict(lambda: .25), defaultdict(lambda: .12), defaultdict(int)
        self.in_league, self.total, self.draws = defaultdict(int), defaultdict(float), defaultdict(float)

    def rates(self, h, a, lg):
        base = self.level[lg]
        return [math.exp(min(max(base + self.edge[lg] + self.att[h] - self.dfn[a], -2.5), 1.8)),
                math.exp(min(max(base - self.edge[lg] + self.att[a] - self.dfn[h], -2.5), 1.8)),
                self.seen[h], self.seen[a], self.matches[lg], self.in_league[h, lg], self.in_league[a, lg], base, self.total[lg], self.draws[lg]]

    def learn(self, h, a, lg, hg, ag, x, y):
        """``x`` and ``y``: the goals that were expected before this match."""
        u, v = (min(hg, 6) - x)/(x + 1.2)**.5, (min(ag, 6) - y)/(y + 1.2)**.5
        s = self.STEP
        self.att[h] += s*u
        self.dfn[a] -= s*u
        self.att[a] += s*v
        self.dfn[h] -= s*v
        q = max(self.LEAGUE_STEP, .5/(self.matches[lg] + 8))
        self.level[lg] += q*(u + v)/2
        self.edge[lg] += q*.5*(u - v)/2
        self.seen[h] += 1
        self.seen[a] += 1
        self.matches[lg] += 1
        self.in_league[h, lg] += 1
        self.in_league[a, lg] += 1
        self.total[lg] = .995*self.total[lg] + .005*(hg + ag - x - y)
        self.draws[lg] = .995*self.draws[lg] + .005*((hg == ag) - .27)


class Strength:
    """V64's attack and defence, as means and variances. ``fading`` adds Gemini's two changes: a team that has not played drifts
    back to average, and a high score may move its league's goal level freely."""

    def __init__(self, fading):
        self.p, self.fading, self.teams, self.leagues = STRENGTH, fading, {}, {}

    def _league(self, lg):
        return list(self.leagues.get(lg) or (START["mu"], self.p["league_var"], START["home"], START["home_var"], 0))

    def _team(self, team, t):
        top, link, row = self.p["team_var"], self.p["link"], self.teams.get(team)
        if row is None:
            return [0., 0., top, top, link*top]
        idle = max(t - row[5], 0.)
        grow, keep = self.p["fade"]*idle, math.exp(-self.p["mean_fade"]*idle) if self.fading else 1.
        return [row[0]*keep, row[1]*keep, min(row[2] + grow, top), min(row[3] + grow, top), min(row[4] + link*grow, link*top)]

    def _expect(self, home, away, lg, t):
        g, h, a = self._league(lg), self._team(home, t), self._team(away, t)
        edge, edge_var = (0., 0.) if lg == FRIENDLY else (g[2], g[3])
        return g, h, a, g[0] + edge + h[0] - a[1], g[1] + edge_var + h[2] + a[3], g[0] + a[0] - h[1], g[1] + a[2] + h[3]

    def rates(self, home, away, lg, t):
        """(home log rate, its variance, away log rate, its variance). Changes nothing."""
        return self._expect(home, away, lg, t)[3:]

    def learn(self, home, away, lg, hg, ag, t):
        g, h, a, mh, vh, ma, va = self._expect(home, away, lg, t)
        lh, la = math.exp(mh + vh/2), math.exp(ma + va/2)
        eh, ch = (min(hg, 6.) - lh)/(1 + lh*vh), lh/(1 + lh*vh)
        ea, ca = (min(ag, 6.) - la)/(1 + la*va), la/(1 + la*va)
        th, ta = ((hg - lh)/(1 + lh*vh), (ag - la)/(1 + la*va)) if self.fading else (eh, ea)
        v = g[1]
        g[0], g[1] = g[0] + v*(th + ta), max(v - v*v*(ch + ca), 1e-5)
        if lg != FRIENDLY:
            v = g[3]
            g[2], g[3] = g[2] + v*th, max(v - v*v*ch, 1e-5)
        g[4] += 1
        self.leagues[lg] = g
        for key, (att, dfn, pa, pd, pc), e, c, f, d in ((home, h, eh, ch, ea, ca), (away, a, ea, ca, eh, ch)):
            self.teams[key] = [att + pa*e - pc*f, dfn + pc*e - pd*f, pa - pa*pa*c - pc*pc*d, pd - pc*pc*c - pd*pd*d, pc - pa*pc*c - pc*pd*d, t]



def walk(rows, upcoming=(), lock=None):
    """The ratings before every match, each from the results in hand at its own lock. Returns {fixture id: numbers}.

    ``rows``: finished matches. ``upcoming``: matches to forecast, as (kickoff, id, home, away, league). ``lock``: the moment of
    their forecast in UTC seconds, at the latest 12 am Sydney of their day. A finished match is always rated as of 12 am Sydney of
    its own day, never with a later result."""
    todo = [(r[1], r[2], r[3], r[4], r[7], r) for r in rows] + [(k, i, h, a, lg, None) for k, i, h, a, lg in upcoming]
    todo.sort(key=lambda m: m[:2])
    one, plain, fading, waiting, out, days = Ratings(), Strength(False), Strength(True), [], {}, {}
    for n, (kickoff, fid, h, a, lg, row) in enumerate(todo):
        hour = int(kickoff//1800)
        if hour not in days:
            days[hour] = midnight(match_day(kickoff))
        cut = days[hour] if row else min(days[hour], lock if lock is not None else days[hour])
        while waiting and waiting[0][0] <= cut:
            _, _, (k, i, hh, aa, ll, r) = heapq.heappop(waiting)
            x = out[i]
            one.learn(hh, aa, ll, r[5], r[6], x[0], x[1])
            plain.learn(hh, aa, ll, r[5], r[6], k/86400)
            fading.learn(hh, aa, ll, r[5], r[6], k/86400)
        out[fid] = (*one.rates(h, a, lg), *plain.rates(h, a, lg, kickoff/86400), *fading.rates(h, a, lg, kickoff/86400))
        if row:
            heapq.heappush(waiting, (max(row[0], kickoff + 6600), n, todo[n]))
    return out


def enough_history(x):
    return x[4] >= LEAGUE_MATCHES and x[5] >= TEAM_MATCHES and x[6] >= TEAM_MATCHES


# ------------------------------------------------------------------ score tables

def _tail(p):
    p[..., -1] = np.maximum(1 - p[..., :-1].sum(-1), 1e-12)
    return p


def poisson(rate):
    rate = np.asarray(rate, float)[..., None]
    return _tail(np.exp(-rate + K*np.log(rate) - LOG_FACT))


def negative_binomial(rate, size=40.):
    rate = np.asarray(rate, float)[..., None]
    gam = np.array([math.lgamma(k + size) - math.lgamma(size) for k in K])
    return _tail(np.exp(gam - LOG_FACT + size*np.log(size/(size + rate)) + K*np.log(rate/(size + rate))))


def low_scores(q, lh, la, rho):
    """Dixon and Coles: below zero, more 0-0 and 1-1."""
    q = q.copy()
    for (h, a), factor in (((0, 0), 1 - lh*la*rho), ((0, 1), 1 + lh*rho), ((1, 0), 1 + la*rho), ((1, 1), 1 - rho)):
        q[:, h, a] *= np.maximum(factor, .05)
    return q/q.sum((1, 2), keepdims=True)


def atlas(q, x, fitted):
    """The frozen correction of the 36 common scores. All other scores keep their shape and share what is left."""
    mean, sd, table = (np.array(fitted[k]) for k in ("mean", "sd", "table"))
    c = q[:, :COMMON, :COMMON].reshape(len(q), -1)
    logs = np.log(np.column_stack([c, np.clip(1 - c.sum(1), 1e-9, None)]) + 1e-12) + np.column_stack([np.ones(len(x)), (x - mean)/sd]) @ table
    p = np.exp(logs - logs.max(1, keepdims=True))
    p /= p.sum(1, keepdims=True)
    out = q*(p[:, -1]/np.clip(1 - c.sum(1), 1e-12, None))[:, None, None]
    out[:, :COMMON, :COMMON] = p[:, :-1].reshape(-1, COMMON, COMMON)
    return out/out.sum((1, 2), keepdims=True)


def raw_tables(x):
    """The three uncorrected score tables and what each correction looks at. ``x``: rows of ``walk``."""
    x = np.atleast_2d(np.asarray(x, float))
    lh, la, level, total, draws = x[:, 0], x[:, 1], x[:, 7], x[:, 8], x[:, 9]
    u, v, fewest = np.log(lh), np.log(la), np.minimum(x[:, 2], x[:, 3])
    first = low_scores(poisson(lh)[:, :, None]*poisson(la)[:, None, :], lh, la, -.05)
    out = {"ratings": (first, np.column_stack([u, v, u*u, v*v, u*v, level, 1/np.sqrt(fewest + 1), total, draws]))}
    for name, s in (("plain", x[:, 10:14]), ("fading", x[:, 14:18])):
        u, v = s[:, 0] + s[:, 1]/2, s[:, 2] + s[:, 3]/2
        lh, la = np.exp(np.clip(u, -2.5, 1.8)), np.exp(np.clip(v, -2.5, 1.8))
        q = low_scores(negative_binomial(lh)[:, :, None]*negative_binomial(la)[:, None, :], lh, la, -.03)
        out[name] = (q, np.column_stack([u, v, u*u, v*v, u*v, np.sqrt(s[:, 1]), np.sqrt(s[:, 3]), level, total, draws]))
    return out


def settings(path=None):
    x = json.loads(Path(path or Path(__file__).with_name("v69_atlas.json")).read_text(encoding="utf-8"))
    if x["version"] != VERSION or set(x["atlases"]) != {"ratings", "plain", "fading"}:
        raise ValueError("these are not V69's frozen corrections")
    return x


def score_tables(x, frozen):
    """(the average table of every match, the four single tables by name)."""
    t, a = raw_tables(x), frozen["atlases"]
    four = dict(zip(MODELS, (atlas(*t["ratings"], a["ratings"]), atlas(*t["plain"], a["plain"]), atlas(*t["fading"], a["fading"]), t["fading"][0])))
    return sum(four.values())/4, four


# ------------------------------------------------------------------ five lines and pairs

def top_scores(q, most=16):
    """The likeliest exact scores up to 9-9: their chances, and their numbers as 10 x home + away."""
    f = np.asarray(q)[:, :10, :10].reshape(len(q), -1)
    i = np.argsort(-f, axis=1, kind="stable")[:, :most]
    return np.take_along_axis(f, i, 1), i


def five_lines(a, b):
    """The five likeliest pairs of exact scores: [(score A, score B, chance)], best first. Always five different lines."""
    (pa, ca), (pb, cb) = ((p[0], c[0]) for p, c in (top_scores(a[None]), top_scores(b[None])))
    joint = np.outer(pa, pb)
    i, j = np.divmod(np.argsort(-joint.ravel(), kind="stable")[:5], len(pb))
    return [(divmod(int(ca[x]), 10), divmod(int(cb[y]), 10), float(joint[x, y])) for x, y in zip(i, j)]


LADDER = [(i, j) for i in range(5) for j in range(5) if (i + 1)*(j + 1) <= 5]     # only these ranks can be among the five largest products


def ranked_pairs(q, home, away):
    """Every pair of four different teams, best first: (first, second, chance of its five lines). No shortlist."""
    p, _ = top_scores(q)
    home, away = np.asarray(home), np.asarray(away)
    a, b = np.triu_indices(len(p), 1)
    ok = (home[a] != home[b]) & (home[a] != away[b]) & (away[a] != home[b]) & (away[a] != away[b])
    a, b = a[ok], b[ok]
    if not len(a):
        return a, b, np.array([])
    c = -np.partition(-np.stack([p[a, i]*p[b, j] for i, j in LADDER], 1), 4, axis=1)[:, :5].sum(1)
    o = np.argsort(-c, kind="stable")
    return a[o], b[o], c[o]


# ------------------------------------------------------------------ can it be bet on?

def _walk_quotes(x, out):
    if isinstance(x, dict):
        for q in x.get("correct_score_market_quotes") or ():
            if isinstance(q, dict):
                out.append(q)
        for k, v in x.items():
            if k != "correct_score_market_quotes" and isinstance(v, (dict, list)):
                _walk_quotes(v, out)
    elif isinstance(x, list):
        for v in x:
            _walk_quotes(v, out)


def newest_lists(quotes, at, oldest=None):
    """{bookmaker: (received, {score: odds})} from the newest exact-score list of each bookmaker received before ``at``.

    The newest list decides. A line that it no longer offers is never filled in from an older one."""
    lists = defaultdict(dict)
    for q in quotes:
        try:
            when = datetime.fromisoformat(str(q["observed_at_utc"]).replace("Z", "+00:00"))
            price = float(q["decimal_odds"])
            if when <= at and price > 1 and math.isfinite(price):
                lists[q["bookmaker"], when][tuple(int(v) for v in q["score"])] = price
        except (KeyError, TypeError, ValueError):
            continue
    out = {}
    for (book, when), prices in lists.items():
        if (oldest is None or at - when <= oldest) and (book not in out or when > out[book][0]):
            out[book] = (when, prices)
    return out


def offer(lines, first, second, books=None):
    """The best single bookmaker that prices all five lines, or None. ``first`` and ``second``: ``newest_lists`` of the two matches.

    ``odds`` of a line are the two exact-score odds multiplied. ``needs`` is the win rate at which the card breaks even."""
    best = None
    for book in sorted(set(first) & set(second)):
        if books and book not in books:
            continue
        odds = [first[book][1].get(s, 0.)*second[book][1].get(t, 0.) for s, t, _ in lines]
        if all(odds):
            needs = sum(1/o for o in odds)
            if best is None or needs < best["needs"]:
                best = {"bookmaker": book, "odds": [round(o, 4) for o in odds], "needs": needs, "received": [first[book][0].isoformat(), second[book][0].isoformat()],
                        "expected_back_per_100": 100*sum(c*o for (_, _, c), o in zip(lines, odds))/5}
    return best


def choose(q, home, away, kickoffs, lists=None, books=None, lock=None):
    """(the card, the best pair of every league). The card is the likeliest pair that one of ``books`` prices in full.

    ``lists``: ``newest_lists`` of each match, in the same order as ``q``. Each answer is a dict or None."""
    if len(q) < LEAST_MATCHES:
        return None, None
    a, b, c = ranked_pairs(q, home, away)
    card = top = None
    for x, y, chance in zip(a, b, c):
        i, j = sorted((int(x), int(y)), key=lambda k: (kickoffs[k], k))
        if lock is not None and min(kickoffs[i], kickoffs[j]) < lock + 3600:
            continue
        bet = offer(five_lines(q[i], q[j]), lists[i], lists[j], books) if lists is not None and lists[i] and lists[j] else None
        if top is None or bet:
            found = {"matches": (i, j), "chance": float(chance), "lines": five_lines(q[i], q[j]), "offer": bet}
            top = top or found
            if bet:
                card = found
                break
        if lists is None:
            break
    return card, top


def grade(lines, first, second):
    """Won only when both real 90-minute scores stand on one and the same line."""
    return any((tuple(first), tuple(second)) == (s, t) for s, t, _ in lines)


__all__ = [k for k in dir() if not k.startswith("_")]
_ = timedelta, UTC
