"""Engine F: every score's chance from football results alone. No price, no other engine's forecast, no shortlist.

It opens verified 90-minute results, half-time scores and measured match statistics that had been received by the cutoff.
It imports no module that knows a price (``tests/test_v67_isolation.py`` watches both the files and the modules).

1. ``Table of the past`` (``Past``): a Bayesian attack and defence for every team, learned match by match, with the
   opponent, the league's own goal level, home advantage and uncertainty in one calculation (``v64_model.Strength``).
   Measured expected goals or shots on target replace part of the goals where the provider delivered them.
2. Team and league rates with a 90-day and a 365-day half-life and without forgetting (``v66_model.Fit``).
3. Three groups of facts about both sides, each side's own and its opponent's: form against expectation over 5, 10 and 20
   matches, this season, this venue, stronger and weaker opponents (A); rest and congestion (E); what is at stake (F).
4. One fitted equation, the same for both sides, turns these into two goal rates. Only "plays at home" tells them apart.
5. Negative binomial goals with the Dixon-Coles correction give the 11 by 11 grid. Ten or more is summed exactly.

What was tried and did not help on later matches (shots and finishing, tactics, players) is worked out for the record in
``v67_players`` and ``v67_agents`` and has no weight here. The numbers are in ``research/v67/REPORT.md``.
"""
from collections import defaultdict, deque

import math
from pathlib import Path

import numpy as np

import v64_model as M
import v66_data as raw
import v66_model as R
import v67_config as C
import v67_math as X

VERSION = "v67-football-1"
HALVES = (("90", 90), ("365", 365), ("all", None))
FORM = ("att5", "att10", "att20", "def5", "def10", "def20", "att_season", "def_season", "att_venue", "def_venue", "att_strong", "def_strong", "att_weak", "def_weak", "clean", "blank", "new")
LOAD = ("short", "in7", "in14", "in28", "trips", "midweek")
STAKE = ("to_top", "to_drop", "dead", "cup", "leg2", "aggregate")
BLOCKS = {"A": FORM, "E": LOAD, "F": STAKE}
FEATURES = FORM + LOAD + STAKE
WORDS = {"att5": "attack, last 5", "att10": "attack, last 10", "att20": "attack, last 20", "def5": "goals conceded, last 5", "def10": "goals conceded, last 10", "def20": "goals conceded, last 20",
         "att_season": "attack this season", "def_season": "goals conceded this season", "att_venue": "attack at this venue", "def_venue": "goals conceded at this venue",
         "att_strong": "attack against stronger sides", "def_strong": "goals conceded against stronger sides", "att_weak": "attack against weaker sides", "def_weak": "goals conceded against weaker sides",
         "clean": "clean sheets", "blank": "matches without a goal", "new": "new in this competition", "short": "short rest", "in7": "matches in 7 days", "in14": "matches in 14 days", "in28": "matches in 28 days",
         "trips": "away trips in a row", "midweek": "another competition days before", "to_top": "distance to the top", "to_drop": "distance to the last places", "dead": "nothing left to play for",
         "cup": "cup match", "leg2": "second leg", "aggregate": "lead from the first leg"}
BASE = ("one", "at home", "rate", "rate variance", "rate 90 days", "rate 365 days", "365-day uncertainty", "rate all matches")
NAMES = BASE + tuple(f"{who} {k}" for k in FEATURES for who in ("own", "opponent"))
PULL, SEASON, CUP_LIKE = 4., 200., 12
(T, SIDE, FOR, E_FOR, AGAINST, E_AGAINST, OTHER, OWN, LEAGUE) = range(9)


# ------------------------------------------------------------------ what had been received

def statistics_log(root):
    """{fixture: [(received, (home xG, away xG, home shots on target, away shots on target))]}: every answer with the moment
    it arrived, oldest first. A revision never takes the place of the answer that was known before it."""
    def number(x):
        return float(x) if type(x) in (int, float) and math.isfinite(x) and 0 <= x <= 50 else None
    out = defaultdict(dict)
    for path in (Path(root) / "v47_pro_five" / "v51").glob("cache_*/stats_*.json"):
        rec = C.read(path)
        for answer in (rec, *(rec.get("versions") or ())) if isinstance(rec, dict) else ():
            try:
                seen, sides = C.utc(answer["fetched_at_utc"]), answer["teams"]
                row = tuple(number(sides[s].get(k)) for k in ("xg", "shots_on_target") for s in ("home", "away"))
            except C.BAD:
                continue
            if any(x is not None for x in row):
                out[path.stem[6:]].setdefault(seen.timestamp(), row)          # two answers of one moment: the newest record's own comes first
    return {k: sorted(v.items()) for k, v in out.items()}


def statistics(root, cutoff):
    """{fixture: the newest measured statistics received by ``cutoff``}."""
    cut = C.utc(cutoff).timestamp()
    return {k: some[-1][1] for k, v in statistics_log(root).items() for some in [[x for x in v if x[0] <= cut]] if some}


def results(root, cutoff):
    """Every verified 90-minute result received by ``cutoff``, in ``v66_data``'s form, oldest kickoff first."""
    cut = C.utc(cutoff)
    obs, counts = raw.history(root, cut)
    own = set()
    for path in (C.folder(root) / "fixtures").glob("*.json"):
        doc = C.read(path) or {}
        for row in doc.get("fixtures") or ():
            try:
                f = raw.fixture(row, doc["fetched_at_utc"])
                if f["status"] in raw.FINAL and f["seen"] <= cut.timestamp():
                    own.add(raw.observation(f))
            except raw.BAD:
                counts["bad_update"] = counts.get("bad_update", 0) + 1
    if own:
        obs = sorted({*obs, *own}, key=lambda x: (x[:8], x[8] or ()))
    return sorted((r for r in raw.known(obs, cut.timestamp()) if r[1] < cut.timestamp()), key=lambda r: (r[1], r[2])), counts


# ------------------------------------------------------------------ the past, match by match

def ratio(rows, real, expected, pull=PULL):
    """How far goals ran above what the opponents led one to expect, shrunk, as a log ratio."""
    return math.log((sum(r[real] for r in rows) + pull)/(sum(r[expected] for r in rows) + pull)) if rows else 0.


class League:
    """The table as it stood. A break of 45 days starts a new season."""

    def __init__(self):
        self.last, self.rows = None, {}

    def add(self, t, home, away, hg, ag):
        if self.last is not None and t - self.last > 45:
            self.rows = {}
        self.last = t if self.last is None else max(self.last, t)
        for team, f, a in ((home, hg, ag), (away, ag, hg)):
            row = self.rows.setdefault(team, [0, 0, 0])
            row[0], row[1], row[2] = row[0] + 3*(f > a) + (f == a), row[1] + f - a, row[2] + 1

    def place(self, team, t):
        """(distance to first, distance to the third-last place, nothing to play for) per point still to be won, or None."""
        n, row = len(self.rows), self.rows.get(team)
        if row is None or self.last is None or t - self.last > 45 or not 8 <= n <= 30 or row[2] < 8:
            return None
        left = max(2*(n - 1) - row[2], 0)
        if left > 2*(n - 1) - 8:
            return None
        order, room = sorted((r[0] for r in self.rows.values()), reverse=True), 3*max(left, 1)
        top, drop = (order[0] - row[0])/room, (row[0] - order[max(n - 3, 1)])/room
        return min(max(top, 0), 1.5), min(max(drop, -1.5), 1.5), float(top > 1 and drop > 1)

    def position(self, team):
        order = sorted(self.rows, key=lambda k: (-self.rows[k][0], -self.rows[k][1], k))
        return (order.index(team) + 1, len(order), self.rows[team][2]) if team in self.rows else None


class Past:
    """Everything known about every side, learned in the order in which the matches were played."""

    def __init__(self, strength):
        self.model = M.Strength(strength)
        self.rows, self.met = defaultdict(lambda: deque(maxlen=60)), {}
        self.tables, self.seen, self.sides = defaultdict(League), defaultdict(int), defaultdict(lambda: defaultdict(int))

    def learn(self, m):
        """``m``: (fixture, day, home, away, home goals, away goals, league, extra). Returns the goals expected before it."""
        _, t, home, away, hg, ag, league, _ = m
        power = {x: sum(self.model._team(x, t)[:2]) for x in (home, away)}
        lh, la = self.model.learn(m)
        for side, (team, other, gf, ga, ef, ea) in enumerate(((home, away, hg, ag, lh, la), (away, home, ag, hg, la, lh))):
            self.rows[team].append((t, side, gf, ef, ga, ea, power[other], power[team], league))
            self.seen[team, league] += 1
            self.sides[league][team] += 1
        self.tables[league].add(t, home, away, hg, ag)
        self.met[home, away, league] = (t, hg, ag)
        return lh, la

    def features(self, home, away, league, t):
        """{name: value} for each side. A value that is not known is left out and enters the equation as zero."""
        return [{**self._form(team, league, side, t), **self._load(team, side, league, t), **self._stake(team, other, league, side, t)}
                for side, (team, other) in enumerate(((home, away), (away, home)))]

    def _form(self, team, league, side, t):
        rows, out = list(self.rows[team]), {"new": float(self.seen[team, league] < 5)}
        if len(rows) < 5:
            return out
        for n in (5, 10, 20):
            out[f"att{n}"], out[f"def{n}"] = ratio(rows[-n:], FOR, E_FOR), ratio(rows[-n:], AGAINST, E_AGAINST)
        chosen = {"season": ([r for r in rows if r[LEAGUE] == league and t - r[T] < SEASON], 5), "venue": ([r for r in rows if r[SIDE] == side][-10:], 4),
                  "strong": ([r for r in rows if r[OTHER] > r[OWN] + .1][-10:], 3), "weak": ([r for r in rows if r[OTHER] < r[OWN] - .1][-10:], 3)}
        for name, (some, least) in chosen.items():
            if len(some) >= least:
                out["att_" + name], out["def_" + name] = ratio(some, FOR, E_FOR), ratio(some, AGAINST, E_AGAINST)
        last = rows[-20:]
        out["clean"] = math.log((sum(r[AGAINST] == 0 for r in last) + 2)/(sum(math.exp(-r[E_AGAINST]) for r in last) + 2))
        out["blank"] = math.log((sum(r[FOR] == 0 for r in last) + 2)/(sum(math.exp(-r[E_FOR]) for r in last) + 2))
        return out

    def _load(self, team, side, league, t):
        rows = list(self.rows[team])
        if not rows:
            return {}
        gaps, trips = [t - r[T] for r in rows], 0
        for r in reversed(rows):
            if r[SIDE] != 1:
                break
            trips += 1
        return {"short": float(gaps[-1] < 3.6), "in7": float(sum(g < 7 for g in gaps)), "in14": float(sum(g < 14 for g in gaps)), "in28": sum(g < 28 for g in gaps)/2,
                "trips": float(min(trips, 4))*(side == 1), "midweek": float(gaps[-1] < 5 and rows[-1][LEAGUE] != league and rows[-1][LEAGUE] != M.FRIENDLY)}

    def _stake(self, team, other, league, side, t):
        counts, out = sorted(self.sides[league].values()), {}
        cup = None if len(counts) < 8 else float(counts[len(counts)//2] < CUP_LIKE)
        if cup is not None:
            out["cup"] = cup
        place = None if cup else self.tables[league].place(team, t)
        if place:
            out["to_top"], out["to_drop"], out["dead"] = place
        if cup:
            first = self.met.get((other, team, league) if side == 0 else (team, other, league))
            second = bool(first and 2 < t - first[0] < 35)
            out["leg2"] = float(second)
            if second:
                lead = first[2] - first[1]
                out["aggregate"] = float(min(max(lead if side == 0 else -lead, -3), 3))
        return out


# ------------------------------------------------------------------ one equation for both sides

def fits(rows, cut):
    """The three rate tables of ``v66_model``. Its settings are module wide, so they are put back."""
    keep, out = dict(R.SETTINGS), {}
    try:
        for name, half in HALVES:
            R.SETTINGS.update(keep, half_life_days=half or keep["half_life_days"])
            out[name] = R.Fit(rows, cut, dynamic=bool(half))
    finally:
        R.SETTINGS.update(keep)
    return out


def design(strength, table, features):
    """The two rows of the equation, home side first. ``strength``: ``Strength.rates``. ``table``: {"90": (home rate, away rate,
    home shape, away shape), ...}. The same coefficients serve both sides."""
    out = []
    for side in (0, 1):
        base = [1., 1. - side, strength[2*side], strength[2*side + 1], math.log(table["90"][side]), math.log(table["365"][side]), 1/table["365"][2 + side], math.log(table["all"][side])]
        own, other = features[side], features[1 - side]
        out.append(base + [x for k in FEATURES for x in (own.get(k, 0.), other.get(k, 0.))])
    return np.array(out)


def day_number(seconds):
    return seconds/86400


def model_form(row, extra):
    """A ``v66_data`` result as ``Past.learn`` reads it."""
    return (str(row[2]), day_number(row[1]), row[3], row[4], row[5], row[6], row[7], extra.get(str(row[2])))


class Football:
    """Engine F as of one cutoff. Learned once, then asked about any number of matches."""

    def __init__(self, root, cutoff, settings, watch=None):
        self.cutoff, self.s = C.utc(cutoff), settings
        rows, self.audit = results(root, self.cutoff)
        if not rows:
            raise ValueError("no verified football history")
        extra = statistics(root, self.cutoff)
        self.n, self.measured, self.past = len(rows), len(extra), Past(settings["strength"])
        self.training = raw.digest([r[:8] for r in rows])
        for r in rows:
            expected = self.past.learn(model_form(r, extra))
            if watch is not None:
                watch.learn(r, expected)
        self.tables = fits(rows, self.cutoff.timestamp())
        self.coefficients = np.array([settings["coefficients"][k] for k in NAMES])

    def known(self, team):
        return len(self.tables["all"].hist.get(int(team), ()))

    def _rates(self, home, away, league, t):
        f = {"h": home, "a": away, "l": league}
        table = {}
        for name, fit in self.tables.items():
            a, b = fit.rates(f)
            table[name] = (a["mu"], b["mu"], a["shape"], b["shape"])
        seen, features = self.past.model.rates(home, away, league, t), self.past.features(home, away, league, t)
        return np.exp(design(seen, table, features) @ self.coefficients), seen, features

    def answer(self, f):
        """(the complete answer of one match, None) or (None, why there is none). ``f``: a ``v66_data.fixture``."""
        home, away, league, t = int(f["h"]), int(f["a"]), int(f["l"]), day_number(f["ko"])
        if f["ko"] <= self.cutoff.timestamp():
            return None, "the match has started"
        few = [n for n in (self.known(home), self.known(away)) if n < C.KNOWN_MATCHES]
        if few:
            return None, f"a team has only {min(few)} known matches"
        rates, seen, features = self._rates(home, away, league, t)
        neutral = bool(f.get("neutral")) or league == M.FRIENDLY
        if neutral:                              # neither side is at home: the mean of both orders, so swapped teams swap the grid
            back, *_ = self._rates(away, home, league, t)
            rates = np.sqrt(rates*back[::-1])
        rates = [min(max(float(x), .05), 7.) for x in rates]
        q = M.goal_grid(*rates, self.s["shape"])
        spread = [1.2816*math.sqrt(max(seen[1 + 2*i], 0)) for i in (0, 1)]
        return {"grid": X.grid(q), "rates": rates, "range_80": [[r*math.exp(-s), r*math.exp(s)] for r, s in zip(rates, spread)], "neutral": neutral,
                "matches_known": [self.known(home), self.known(away)], "features": features, "version": VERSION}, None

    def teams(self, f):
        """What the results say about both teams, side by side, for the record and the page. Nothing here is estimated twice."""
        fit, t, out = self.tables["365"], day_number(f["ko"]), []
        facts = fit.evidence({"h": int(f["h"]), "a": int(f["a"]), "ko": f["ko"]})
        for team, x, features in zip((int(f["h"]), int(f["a"])), facts["teams"], self.past.features(int(f["h"]), int(f["a"]), int(f["l"]), t)):
            row, rows = self.past.model._team(team, t), list(self.past.rows[team])
            place = self.past.tables[int(f["l"])].position(team)
            done = lambda some: {"matches": len(some), "won": sum(r[FOR] > r[AGAINST] for r in some), "drawn": sum(r[FOR] == r[AGAINST] for r in some), "lost": sum(r[FOR] < r[AGAINST] for r in some),       # noqa: E731
                                 "goals": sum(r[FOR] for r in some), "conceded": sum(r[AGAINST] for r in some), "clean_sheets": sum(r[AGAINST] == 0 for r in some), "without_goal": sum(r[FOR] == 0 for r in some)}
            out.append({"attack": round(math.exp(row[0]), 4), "defence": round(math.exp(-row[1]), 4), "uncertainty": [round(math.sqrt(row[2]), 4), round(math.sqrt(row[3]), 4)], "matches_known": row[6],
                        "last": {str(n): done(rows[-n:]) for n in (5, 10, 20, 50)}, "home": done([r for r in rows if r[SIDE] == 0]), "away": done([r for r in rows if r[SIDE] == 1]),
                        "against_stronger": done([r for r in rows if r[OTHER] > r[OWN] + .1]), "against_weaker": done([r for r in rows if r[OTHER] < r[OWN] - .1]),
                        "rest_days": x["rest_days"] and round(x["rest_days"], 2), "table": place and {"position": place[0], "teams": place[1], "played": place[2]},
                        "against_expectation": {WORDS[k]: round(v, 4) for k, v in features.items()}, "not_known": [WORDS[k] for k in FEATURES if k not in features and (features.get("cup") or k not in ("leg2", "aggregate"))]})
        return {"teams": out, "meetings": [[C.stamp(r[0]).date().isoformat(), *r[2:6]] for r in facts["h2h"]]}


def rebuilt(rates, shape):
    """The grid of a saved answer: its two rates and the fitted shape are all it needs."""
    return X.grid(M.goal_grid(*rates, shape))


__all__ = ["BASE", "BLOCKS", "FEATURES", "Football", "NAMES", "Past", "design", "fits", "rebuilt", "results", "statistics", "statistics_log"]
