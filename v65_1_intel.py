"""V65.1's football intelligence: what the stored evidence says about both sides of a match, in six separate blocks.

Each block can be computed, tested and switched off by itself. A value describes one side and is worked out only from
matches and line-ups that were known at the asked moment. Values are ratios against what the strength of both sides
led one to expect (``v64_model.Strength``), so a good run against weak teams is not counted twice.

    A team strength    last 5, 10 and 20 matches, this season, this venue, stronger and weaker opponents, clean sheets,
                       failing to score, new in the competition
    B expected goals   finishing and goalkeeping against measured expected goals, shots on target, saves
    C players          absent regulars, goals, defence, goalkeeper and top scorer, changes, the replacement's own record
    D tactics          formation, possession, late goals, goals when behind and conceded when ahead at half-time
    E fatigue          rest, matches in 7, 14 and 28 days, away trips in a row, a different competition days before
    F importance       distance to the top and to the last places, dead rubbers, cup matches, second legs

Nothing here moves a forecast by a hand-set amount. ``v65_1_model.tilt`` uses coefficients that ``v65_1_research`` fitted
on earlier matches, and only a separate shadow arm uses them at all. What nobody delivers is listed in ``NOT_COLLECTED``
with the reason. A missing value is reported as missing and enters a fit as zero, which means "no adjustment".
"""
from collections import defaultdict, deque
from datetime import timedelta
import json
import math
from pathlib import Path

import numpy as np

import v47_pro_five as V
import v51_sources as S
import v64_data as data
import v64_model as M

VERSION = "v65.1-intel-1"
BLOCKS = {
    "A": {"attack, last 5": "att5", "attack, last 10": "att10", "attack, last 20": "att20", "defence, last 5": "def5", "defence, last 10": "def10", "defence, last 20": "def20",
          "attack this season": "att_season", "defence this season": "def_season", "attack at this venue": "att_venue", "defence at this venue": "def_venue",
          "attack against stronger sides": "att_strong", "defence against stronger sides": "def_strong", "attack against weaker sides": "att_weak", "defence against weaker sides": "def_weak",
          "clean sheets above expectation": "clean", "failing to score above expectation": "blank", "new in this competition": "new"},
    "B": {"goals against measured xG": "finish", "goals conceded against measured xG": "keeper", "shots on target": "aimed", "shots on target conceded": "faced", "goals prevented": "prevented"},
    "C": {"absent regular starters": "gone", "absent share of goals and assists": "gone_goals", "absent share of defence": "gone_defence", "other goalkeeper": "keeper_new", "changes to the last eleven": "changes",
          "goal record of the replacements": "replace", "top scorer absent": "scorer_gone"},
    "D": {"other formation than usual": "shape_new", "back five": "five_back", "possession": "ball", "goals scored late": "late_for", "goals conceded late": "late_against",
          "goals when behind at half-time": "chasing", "goals conceded when ahead at half-time": "leading"},
    "E": {"short rest": "short", "matches in 7 days": "in7", "matches in 14 days": "in14", "matches in 28 days": "in28", "away trips in a row": "trips", "another competition in the last 5 days": "midweek"},
    "F": {"distance to the top": "to_top", "distance to the last places": "to_drop", "nothing left to play for": "dead", "cup match": "cup", "second leg": "leg2", "lead from the first leg": "aggregate"},
}
NAMES = tuple(v for block in BLOCKS.values() for v in block.values())
AT = {k: i for i, k in enumerate(NAMES)}
COLUMNS = {b: tuple(AT[v] for v in block.values()) for b, block in BLOCKS.items()}
WIDTH = len(NAMES)
PULL = 4.                                  # goals' worth of shrinkage towards what was expected
RECENT = .6                                # each older eleven counts this much less. Fitted: research/v65_1/results.json, possible_elevens
USUAL = .6                                 # a regular started at least this share of the known earlier line-ups
SEASON = 200.                              # days that count as "this season" within one competition
CUP_LIKE = 12                              # a competition whose sides met fewer opponents than this in a year is read as a cup
NOT_COLLECTED = {
    "big chances, set-piece goals and counterattacks": "not in the provider's statistics",
    "non-penalty expected goals": "the provider gives one expected-goals total per side, penalties included",
    "defensive errors leading to shots": "not in the provider's statistics",
    "pressing, defensive depth, width, passing tempo and aerial duels": "not in the provider's statistics",
    "penalty and set-piece takers": "not named by the provider before a match",
    "coach changes and bench strength": "kept from 28 December 2026 on (v51_sources._match_context). Too few matches to test yet",
    "travel distance, time zones, altitude and pitch": "the ground's name and city are kept from 28 December 2026 on. No coordinates are stored",
    "neutral venues and derbies": "not marked by the provider. Club friendlies are treated as neutral",
    "weather": "no archive of forecasts made before kickoff exists here, and a later weather report would be hindsight",
    "red-card effects": "minutes of red cards exist for a few hundred matches only (research/v65/REPORT.md)",
    "international duty": "national-team call-ups are not collected",
    "expected playing minutes": "no source publishes them. Regular starters stand in",
}


def _read(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


# ------------------------------------------------------------------ stored evidence

class Evidence:
    """Statistics, line-ups and half-time scores of finished matches, each with the time it was received.

    ``cutoff``: nothing received later is read (live). Without one, for replays, everything is loaded and ``Past`` is fed
    in the order in which the matches were played: a match only ever informs later ones."""

    def __init__(self, root, cutoff=None):
        self.stats, self.players, self.elevens, self.halftime = {}, {}, {}, {}
        cut = None if cutoff is None else V.utc(cutoff)

        def early(rec):
            try:
                return cut is None or V.utc(rec["fetched_at_utc"]) <= cut
            except V.BAD:
                return False
        for folder in S._cache_dirs(root):
            for path in folder.glob("stats_*.json"):
                rec, fid = _read(path), path.stem[6:]
                if not isinstance(rec, dict) or not early(rec):
                    continue
                sides = rec.get("teams") or {}
                if sides.get("home") and sides.get("away"):
                    self.stats[fid] = tuple(tuple(data._number(sides[s].get(k)) for k in ("xg", "shots_on_target", "possession")) + (_signed(sides[s].get("goals_prevented")),) for s in ("home", "away"))
                for team, rows in (rec.get("players") or {}).items():
                    got = [(str(p[0]), p[2], p[3] or 0, (p[4] or 0) + .7*(p[5] or 0), p[4] or 0) for p in rows or () if len(p) >= 6 and str(p[0]) not in ("0", "None")]
                    if got:
                        self.players[fid, str(team)] = got
            for path in folder.glob("lineup_*.json"):
                rec = _read(path)
                if isinstance(rec, dict) and early(rec):
                    for team, x in (rec.get("teams") or {}).items():
                        if x and len(set(x.get("ids") or ())) == 11:
                            self.elevens[path.stem[7:], str(team)] = tuple(map(str, x["ids"])), str(x.get("formation") or "")
            for kind in ("team", "league", "h2h"):
                for path in folder.glob(f"{kind}_*.json"):
                    rec = _read(path)
                    if isinstance(rec, dict) and early(rec):
                        for k, v in (rec.get("halftime") or {}).items():
                            if isinstance(v, (list, tuple)) and len(v) == 2 and all(type(n) is int and n >= 0 for n in v):
                                self.halftime[str(k)] = tuple(v)

    def eleven(self, fixture_id, team):
        return self.elevens.get((str(fixture_id), str(team)))


def _signed(value):
    try:
        value = float(value)
        return value if math.isfinite(value) and abs(value) < 10 and not isinstance(value, bool) else None
    except (TypeError, ValueError):
        return None


def ratio(rows, real, expected, pull=PULL):
    """How far goals ran above expectation, shrunk, as a log ratio. No rows: zero."""
    return math.log((sum(r[real] for r in rows) + pull)/(sum(r[expected] for r in rows) + pull)) if rows else 0.


def _clip(x, low, high):
    return min(max(x, low), high)


# one earlier match of one side
(T, SIDE, FOR, E_FOR, AGAINST, E_AGAINST, OTHER, OWN, XG, XGA, AIMED, FACED, BALL, SAVED, HT_FOR, HT_AGAINST, LEAGUE) = range(17)


class Table:
    """The league table as it stood, from the stored results of one competition. A break of 45 days starts a new season."""

    def __init__(self):
        self.last, self.rows = None, {}

    def add(self, t, home, away, hg, ag):
        if self.last is not None and t - self.last > 45:
            self.rows = {}
        self.last = t if self.last is None else max(self.last, t)
        for team, f, a in ((home, hg, ag), (away, ag, hg)):
            row = self.rows.setdefault(team, [0, 0, 0])
            row[0] += 3*(f > a) + (f == a)
            row[1] += f - a
            row[2] += 1

    def place(self, team, t):
        """(distance to first, distance to the third-last place, nothing left to play for), or None while it means nothing.

        Distances are points per point still to be won: above 1 it can no longer be reached. The number of rounds is
        taken as home and away against everyone, which the stored fixtures of most leagues confirm. It is an estimate."""
        n, row = len(self.rows), self.rows.get(team)
        if row is None or self.last is None or t - self.last > 45 or not 8 <= n <= 30 or row[2] < 8:
            return None
        left = max(2*(n - 1) - row[2], 0)
        if left > 2*(n - 1) - 8:
            return None
        order = sorted((r[0] for r in self.rows.values()), reverse=True)
        room = 3*max(left, 1)
        top, drop = (order[0] - row[0])/room, (row[0] - order[max(n - 3, 1)])/room
        return _clip(top, 0, 1.5), _clip(drop, -1.5, 1.5), float(top > 1 and drop > 1)


class Past:
    """Everything known about every side, learned match by match in time order."""

    def __init__(self, strength, evidence):
        self.model, self.ev = M.Strength(strength), evidence
        self.rows, self.met, self.used = defaultdict(lambda: deque(maxlen=60)), {}, defaultdict(lambda: deque(maxlen=8))
        self.tables, self.seen, self.sides, self.shapes = defaultdict(Table), defaultdict(int), defaultdict(lambda: defaultdict(int)), defaultdict(lambda: deque(maxlen=8))

    def learn(self, m):
        fid, t, home, away, hg, ag, league, _ = m
        power = {x: sum(self.model._team(x, t)[:2]) for x in (home, away)}
        lh, la = self.model.learn(m)
        st = self.ev.stats.get(fid) or ((None,)*4, (None,)*4)
        ht = self.ev.halftime.get(fid)
        ht = ht if ht and ht[0] <= hg and ht[1] <= ag else (None, None)
        for side, (team, other, gf, ga, ef, ea) in enumerate(((home, away, hg, ag, lh, la), (away, home, ag, hg, la, lh))):
            own, opp = st[side], st[1 - side]
            self.rows[team].append((t, side, gf, ef, ga, ea, power[other], power[team], own[0], opp[0], own[1], opp[1], own[2], own[3], ht[side], ht[1 - side], league))
            self.seen[team, league] += 1
            self.sides[league][team] += 1
            eleven = self.ev.eleven(fid, team)
            if eleven:
                self.used[team].append((eleven[0], fid))
                if eleven[1]:
                    self.shapes[team].append(eleven[1])
        self.tables[league].add(t, home, away, hg, ag)
        self.met[home, away, league] = (t, hg, ag)

    # -------------------------------------------------------------- one match

    def cup(self, league, t):
        """A competition in which most sides have played few matches is read as a cup. None: too little is known."""
        counts = sorted(self.sides[league].values())
        return None if len(counts) < 8 else float(counts[len(counts)//2] < CUP_LIKE)

    def match(self, home, away, league, t, elevens=(None, None)):
        """(values, known): both ``(WIDTH, 2)``, home side first. ``elevens``: (player ids, formation) per side, or None."""
        x, known = np.zeros((WIDTH, 2)), np.zeros((WIDTH, 2), dtype=bool)
        for side, (team, other) in enumerate(((home, away), (away, home))):
            got = {**self._strength(team, other, league, side, t), **self._chances(team), **self._players(team, elevens[side]), **self._tactics(team, elevens[side]),
                   **self._fatigue(team, side, league, t), **self._importance(team, other, league, side, t)}
            for name, value in got.items():
                if value is not None and math.isfinite(value):
                    x[AT[name], side], known[AT[name], side] = value, True
        return x, known

    def _strength(self, team, other, league, side, t):
        rows = list(self.rows[team])
        if len(rows) < 5:
            return {"new": float(self.seen[team, league] < 5)}
        out = {"new": float(self.seen[team, league] < 5)}
        for n in (5, 10, 20):
            out[f"att{n}"], out[f"def{n}"] = ratio(rows[-n:], FOR, E_FOR), ratio(rows[-n:], AGAINST, E_AGAINST)
        season = [r for r in rows if r[LEAGUE] == league and t - r[T] < SEASON]
        venue = [r for r in rows if r[SIDE] == side][-10:]
        strong, weak = [r for r in rows if r[OTHER] > r[OWN] + .1][-10:], [r for r in rows if r[OTHER] < r[OWN] - .1][-10:]
        for name, chosen, least in (("season", season, 5), ("venue", venue, 4), ("strong", strong, 3), ("weak", weak, 3)):
            if len(chosen) >= least:
                out["att_" + name], out["def_" + name] = ratio(chosen, FOR, E_FOR), ratio(chosen, AGAINST, E_AGAINST)
        last = rows[-20:]
        out["clean"] = math.log((sum(r[AGAINST] == 0 for r in last) + 2)/(sum(math.exp(-r[E_AGAINST]) for r in last) + 2))
        out["blank"] = math.log((sum(r[FOR] == 0 for r in last) + 2)/(sum(math.exp(-r[E_FOR]) for r in last) + 2))
        return out

    def _chances(self, team):
        rows, out = list(self.rows[team]), {}
        measured = [r for r in rows if r[XG] is not None and r[XGA] is not None][-10:]
        if len(measured) >= 5:
            out["finish"], out["keeper"] = ratio(measured, FOR, XG), ratio(measured, AGAINST, XGA)
        shots = [r for r in rows if r[AIMED] is not None and r[FACED] is not None][-10:]
        if len(shots) >= 5:
            for name, i, expected in (("aimed", AIMED, E_FOR), ("faced", FACED, E_AGAINST)):
                out[name] = math.log((.31*sum(r[i] for r in shots) + PULL)/(sum(r[expected] for r in shots) + PULL))
        saved = [r[SAVED] for r in rows if r[SAVED] is not None][-10:]
        if len(saved) >= 4:
            out["prevented"] = sum(saved)/(len(saved) + 4)
        return out

    def _records(self, team):
        """{player: [minutes, goals and assists, goals, position]} over the known line-ups' matches."""
        out = {}
        for _, fid in self.used[team]:
            for player, position, minutes, points, goals in self.ev.players.get((fid, team), ()):
                row = out.setdefault(player, [0, 0., 0, position])
                row[0], row[1], row[2] = row[0] + minutes, row[1] + points, row[2] + goals
        return out

    def usual(self, team):
        """{player: share of the known earlier line-ups he started}, at least four line-ups needed."""
        earlier = self.used[team]
        if len(earlier) < 4:
            return None
        count = defaultdict(int)
        for ids, _ in earlier:
            for i in ids:
                count[i] += 1
        return {i: c/len(earlier) for i, c in count.items()}

    def _players(self, team, eleven):
        usual = self.usual(team)
        if not eleven or usual is None:
            return {}
        now, records = set(eleven[0]), self._records(team)
        absent = {i: s for i, s in usual.items() if s >= USUAL and i not in now}
        out = {"gone": sum(absent.values()), "keeper_new": float(self.used[team][-1][0][0] != eleven[0][0]), "changes": len(set(self.used[team][-1][0]) - now)/11}
        if records:
            total = sum(r[1] for r in records.values())
            out["gone_goals"] = sum(records[i][1] for i in absent if i in records)/(total + 3)
            behind = lambda r: r[3] in ("Goalkeeper", "Defender")                                          # noqa: E731
            minutes = sum(r[0] for r in records.values() if behind(r))
            out["gone_defence"] = sum(records[i][0] for i in absent if i in records and behind(records[i]))/(minutes + 900)
            # The absent regular against the man who really starts for him: goals and assists per match, both shrunk.
            rate = lambda i: 90*records[i][1]/(records[i][0] + 450) if i in records else 0.                # noqa: E731
            comers = [i for i in now if usual.get(i, 0) < USUAL]
            out["replace"] = sum(rate(i) for i in comers) - sum(rate(i) for i in absent)
            best = max(records, key=lambda i: (records[i][2], records[i][1], i))
            if records[best][2] >= 2:
                out["scorer_gone"] = float(best not in now)
        return out

    def _tactics(self, team, eleven):
        rows, out, shapes = list(self.rows[team]), {}, self.shapes[team]
        if eleven and eleven[1] and len(shapes) >= 4:
            out["shape_new"] = float(eleven[1] != max(set(shapes), key=lambda s: (shapes.count(s), s)))
            out["five_back"] = float(eleven[1].startswith("5"))
        ball = [r[BALL] for r in rows if r[BALL] is not None][-10:]
        if len(ball) >= 5:
            out["ball"] = sum(ball)/len(ball) - (.5 if max(ball) <= 1 else 50)
            out["ball"] = out["ball"] if abs(out["ball"]) <= 1 else out["ball"]/100
        half = [r for r in rows if r[HT_FOR] is not None and r[HT_AGAINST] is not None][-25:]
        if len(half) >= 10:
            out["late_for"] = math.log((sum(r[FOR] - r[HT_FOR] for r in half) + PULL)/(.556*sum(r[FOR] for r in half) + PULL))
            out["late_against"] = math.log((sum(r[AGAINST] - r[HT_AGAINST] for r in half) + PULL)/(.556*sum(r[AGAINST] for r in half) + PULL))
            behind, ahead = [r for r in half if r[HT_FOR] < r[HT_AGAINST]], [r for r in half if r[HT_FOR] > r[HT_AGAINST]]
            if len(behind) >= 3:
                out["chasing"] = math.log((sum(r[FOR] - r[HT_FOR] for r in behind) + 2)/(.556*sum(r[E_FOR] for r in behind) + 2))
            if len(ahead) >= 3:
                out["leading"] = math.log((sum(r[AGAINST] - r[HT_AGAINST] for r in ahead) + 2)/(.556*sum(r[E_AGAINST] for r in ahead) + 2))
        return out

    def _fatigue(self, team, side, league, t):
        rows = list(self.rows[team])
        if not rows:
            return {}
        gaps = [t - r[T] for r in rows]
        trips = 0
        for r in reversed(rows):
            if r[SIDE] != 1:
                break
            trips += 1
        return {"short": float(gaps[-1] < 3.6), "in7": float(sum(g < 7 for g in gaps)), "in14": float(sum(g < 14 for g in gaps)), "in28": sum(g < 28 for g in gaps)/2,
                "trips": float(min(trips, 4))*(side == 1), "midweek": float(gaps[-1] < 5 and rows[-1][LEAGUE] != league and rows[-1][LEAGUE] != M.FRIENDLY)}

    def _importance(self, team, other, league, side, t):
        out, cup = {}, self.cup(league, t)
        if cup is not None:
            out["cup"] = cup
        place = None if cup else self.tables[league].place(team, t)
        if place:
            out["to_top"], out["to_drop"], out["dead"] = place
        first = self.met.get((other, team, league) if side == 0 else (team, other, league))
        # A second leg: the return match of a cup pairing within five weeks. The home side of today was away then.
        if cup:
            second = bool(first and 2 < t - first[0] < 35)
            out["leg2"] = float(second)
            if second:
                lead = first[2] - first[1]                       # goals of today's home side minus the other's
                out["aggregate"] = _clip(lead if side == 0 else -lead, -3, 3)
        return out


# ------------------------------------------------------------------ probability-weighted line-ups

def scenarios(past, team, listed_absent=(), most=8):
    """[(chance, eleven)] of a side whose line-up is not out: its own earlier elevens without the listed absentees.

    Each stored earlier eleven is one scenario, newer ones weighted more. A listed absentee is replaced by the player who
    started most often without being in that eleven. No player or statistic is made up: only names that really started."""
    used, usual = list(past.used[team]), past.usual(team)
    if usual is None:
        return []
    gone, out = {str(i) for i in listed_absent}, {}
    spare = sorted((i for i in usual if i not in gone), key=lambda i: (-usual[i], i))
    for age, (ids, _) in enumerate(reversed(used[-most:])):
        eleven = [i for i in ids if i not in gone]
        eleven += [i for i in spare if i not in eleven][:11 - len(eleven)]
        if len(eleven) == 11:
            key = tuple(eleven)
            out[key] = out.get(key, 0.) + RECENT**age
    total = sum(out.values())
    return sorted(((w/total, ids) for ids, w in out.items()), key=lambda r: (-r[0], r[1])) if total else []


def expected(past, home, away, league, t, elevens, absent=((), ())):
    """``Past.match`` with the published elevens, or the mean over the possible ones of a side that has none yet."""
    choices = []
    for team, eleven, gone in zip((home, away), elevens, absent):
        choices.append([(1., eleven)] if eleven else [(p, (ids, "")) for p, ids in scenarios(past, team, gone)] or [(1., None)])
    x, known, base = np.zeros((WIDTH, 2)), np.ones((WIDTH, 2), dtype=bool), None
    for side in (0, 1):                                        # the block of one side depends on its own eleven only
        for p, eleven in choices[side]:
            pair = (eleven, None) if side == 0 else (None, eleven)
            got, seen = past.match(home, away, league, t, pair)
            x[:, side] += p*got[:, side]
            known[:, side] &= seen[:, side]
        base = known if base is None else base
    return x, known, tuple(len(c) if c[0][1] else 0 for c in choices)


def describe(x, known, names=("home", "away")):
    """The values in words, block by block, for a record or a page. Missing ones are named, not filled."""
    out = {}
    for block, entries in BLOCKS.items():
        out[block] = {names[side]: {"values": {label: round(float(x[AT[v], side]), 4) for label, v in entries.items() if known[AT[v], side]},
                                    "missing": [label for label, v in entries.items() if not known[AT[v], side]]} for side in (0, 1)}
    return out


def own_and_other(x, columns):
    """The same coefficients for both sides: a side's own values, then its opponent's. ``x``: (matches, WIDTH, 2)."""
    c = list(columns)
    return np.concatenate([x[:, c, 0], x[:, c, 1]], 1), np.concatenate([x[:, c, 1], x[:, c, 0]], 1)


# ------------------------------------------------------------------ one match at one moment (live)

def _part(root, fixture, kind, cutoff):
    """Only an intact live answer about this fixture, received by the forecast cutoff."""
    fid = str(fixture["fixture_id"])
    rec = S.latest_part(root, fid, kind, cutoff) or {}
    if (str(rec.get("fixture_id")) != fid or rec.get("job") != "live" or rec.get("part") != kind
            or rec.get("backfilled") or (rec.get("_reference") or {}).get("reconstructed")
            or not rec.get("seen_at_utc") or V.utc(rec["seen_at_utc"]) > V.utc(cutoff)
            or V.digest({k: v for k, v in rec.items() if k not in ("_reference", "record_sha256")}) != rec.get("record_sha256")):
        return {}
    return rec


def lineups_at(root, fixture, cutoff):
    """Require two complete elevens with distinct player IDs before labelling a lineup published."""
    rec = _part(root, fixture, "lineups", cutoff)
    out = []
    for side in ("home", "away"):
        x = (rec.get("teams") or {}).get(side) or {}
        ids = tuple(str(i).strip() for i in x.get("ids") or ())
        if len(ids) != 11 or len(set(ids)) != 11 or any(i in ("0", "None", "") for i in ids):
            return (None, None), None
        out.append((ids, str(x.get("formation") or "")))
    if set(out[0][0]) & set(out[1][0]):
        return (None, None), None
    return tuple(out), rec["seen_at_utc"]


def absent_at(root, fixture, cutoff):
    """Unknown coverage is distinct from an empty list in a covered league."""
    rec = _part(root, fixture, "injuries", cutoff)
    if not rec or S.injury_status(rec, S.league_coverage(root, fixture.get("league_id"), cutoff)) not in ("reported", "none_reported"):
        return (None, None), None
    sides = rec.get("teams") or {}
    absent = []
    for side in ("home", "away"):
        ids = {str(r.get("id") or r.get("player_id") or "").strip() for r in sides.get(side) or ()
               if str(r.get("type") or "").lower().startswith("missing")}
        absent.append(sorted(ids - {"0", "None", ""}))
    return tuple(absent), rec["seen_at_utc"]


def at(root, past, fixture, cutoff):
    """(values, known, what stood behind them) of a fixture at ``cutoff``. ``past`` was learned from what was known then."""
    elevens, seen = lineups_at(root, fixture, cutoff)
    absent, listed = absent_at(root, fixture, cutoff)
    x, known, options = expected(past, str(fixture["home_team_id"]), str(fixture["away_team_id"]), int(fixture.get("league_id") or 0), data.day_number(fixture["kickoff_utc"]),
                                 elevens, tuple(a or () for a in absent))
    about = {"version": VERSION, "lineups": "published" if all(elevens) else "possible elevens, weighted" if any(options) else "unknown", "lineups_received": seen,
             "possible_elevens": list(options), "absences_received": listed, "absent": [None if a is None else len(a) for a in absent],
             "known_share": {b: round(float(known[list(c)].mean()), 3) for b, c in COLUMNS.items()}, "not_collected": sorted(NOT_COLLECTED)}
    return x, known, about


def football_grid(model, fixture):
    from datetime import datetime
    t = datetime.fromisoformat(fixture["kickoff_utc"].replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError("missing timezone")
    h, vh, a, va, nh, na = model.rates(str(fixture["home_team_id"]), str(fixture["away_team_id"]),
                                      int(fixture["league_id"]), t.timestamp()/86400)
    if min(nh, na) < 5:
        return None
    # Integrate uncertainty in each log scoring rate, retaining the 10+ bins.
    return M.grid(np.outer(M.uncertain_poisson(h + vh/2, vh),
                           M.uncertain_poisson(a + va/2, va))).tolist()


def learned(root, cutoff, strength):
    """A ``Past`` that knows what had been received by ``cutoff`` and nothing else."""
    past = Past(strength, Evidence(root, cutoff))
    for m in data.history(root, cutoff):
        past.learn(m)
    return past


__all__ = ["BLOCKS", "COLUMNS", "Evidence", "NAMES", "NOT_COLLECTED", "Past", "WIDTH", "at", "describe", "expected", "learned", "own_and_other", "scenarios", "timedelta"]
