"""Players and line-ups of both teams: who is likely to start, what each did, and what absences did to goals before.

Reads team sheets, player statistics and absence lists that had been received by the cutoff. No price, no forecast.

* **States.** A line-up is ``confirmed`` only when the provider published two complete elevens with different players before
  the cutoff. Otherwise there are possible elevens, made only from sides the team really fielded, and they are called
  ``predicted``. An absence is ``confirmed``, ``doubtful``, ``reported``, or the feed is ``unknown`` or ``unsupported``.
  An empty absence list never means that everybody is fit.
* **Ratings.** Each player carries the goals his side scored and conceded above expectation in the matches he started,
  shrunk by twelve matches. An eleven's rating is the sum of its players.
* **Effect.** ``tilt`` moves the two goal rates by coefficients fitted on earlier matches. On later matches the gain was too
  small to be certain (``research/v67/REPORT.md``), so it is a separate research arm. The issued forecast does not use it.
"""
from collections import Counter, defaultdict, deque
from functools import lru_cache
import math
from pathlib import Path

import numpy as np

from v66_data import digest as archive_digest
import v67_config as C

VERSION = "v67-players-1"
SHRINK, KEPT, REGULAR, RECENT = 12., 8, .6, .6
ARM = ("eleven_for", "eleven_against", "regulars_absent")
EVENTS = {"top_scorer_absent": "top scorer missing", "playmaker_absent": "best provider missing", "goalkeeper_absent": "first goalkeeper missing", "defender_absent": "a regular defender missing",
          "midfielder_absent": "a regular midfielder missing", "forward_absent": "a regular forward missing", "same_position": "two or more missing in one position",
          "returned": "a regular is back", "rotated": "five or more changes", "weaker_in": "replacements scored less", "stronger_in": "replacements scored more"}
NOT_KNOWN = ("market value", "contract", "set-piece duties", "aerial duels", "key passes", "tackles and interceptions", "fitness data", "national-team duty", "expected goals of single players")


def _ids(side):
    ids = tuple(str(i).strip() for i in (side or {}).get("ids") or ())
    return ids if len(ids) == 11 == len(set(ids)) and not {"0", "None", ""} & set(ids) else None


def elevens(root, cutoff):
    """{(fixture, team): (ids, formation, names, received)} of every complete team sheet received by ``cutoff``."""
    base, cut, out = Path(root) / "v47_pro_five" / "v51", C.utc(cutoff), {}
    for path in base.glob("cache_*/lineup_*.json"):
        rec = C.read(path) or {}
        try:
            if C.utc(rec["fetched_at_utc"]) > cut:
                continue
            for team, side in (rec.get("teams") or {}).items():
                ids = _ids(side)
                if ids:
                    out[path.stem[7:], str(team)] = ids, str(side.get("formation") or ""), side.get("names"), rec["fetched_at_utc"]
        except C.BAD:
            continue
    return out


def appearances(root, cutoff):
    """{(fixture, team): [(player, name, position, minutes, goals, assists)]} received by ``cutoff``."""
    cut, out = C.utc(cutoff), {}
    for path in (Path(root) / "v47_pro_five" / "v51").glob("cache_*/stats_*.json"):
        rec = C.read(path) or {}
        try:
            if not rec.get("players") or C.utc(rec["fetched_at_utc"]) > cut:
                continue
            for team, rows in rec["players"].items():
                got = [(str(p[0]), p[1], p[2], p[3] or 0, p[4] or 0, p[5] or 0) for p in rows or () if len(p) >= 6 and str(p[0]) not in ("0", "None")]
                if got:
                    out[path.stem[6:], str(team)] = got
        except C.BAD:
            continue
    return out


class Squads:
    """Every team's recent elevens and every player's record, learned beside ``v67_football.Football``."""

    def __init__(self, root, cutoff):
        self.sheets, self.played = elevens(root, cutoff), appearances(root, cutoff)
        self.rating, self.used = defaultdict(lambda: [0., 0., 0]), defaultdict(lambda: deque(maxlen=KEPT))
        self.record, self.names = defaultdict(lambda: [0, 0, 0, None, 0]), {}             # minutes, goals, assists, position, matches

    def learn(self, row, expected):
        fid, sides = str(row[2]), ((row[3], row[5], row[6], *expected), (row[4], row[6], row[5], *expected[::-1]))
        for team, scored, conceded, e_for, e_against in sides:
            sheet = self.sheets.get((fid, str(team)))
            if sheet:
                for i in sheet[0]:
                    r = self.rating[i]
                    r[0], r[1], r[2] = r[0] + min(scored, 5) - e_for, r[1] + min(conceded, 5) - e_against, r[2] + 1
                self.used[int(team)].append((sheet[0], fid, sheet[1], row[1]))
                for i, name in zip(sheet[0], sheet[2] or ()):
                    self.names.setdefault(i, name)
            for i, name, position, minutes, goals, assists in self.played.get((fid, str(team)), ()):
                r = self.record[i]
                r[0], r[1], r[2], r[3], r[4] = r[0] + minutes, r[1] + goals, r[2] + assists, position or r[3], r[4] + 1
                self.names[i] = name or self.names.get(i)

    # -------------------------------------------------------------- one side

    def usual(self, team):
        """{player: share of the last known elevens he started}, or None with fewer than four."""
        used = self.used[int(team)]
        if len(used) < 4:
            return None
        count = Counter(i for ids, *_ in used for i in ids)
        return {i: n/len(used) for i, n in count.items()}

    def eleven_rating(self, ids):
        got = [self.rating[i] for i in ids if i in self.rating]
        return sum(r[0]/(r[2] + SHRINK) for r in got), sum(r[1]/(r[2] + SHRINK) for r in got)

    def per_90(self, i):
        """Goals and assists per 90 minutes, shrunk by five matches."""
        minutes, goals, assists, *_ = self.record[i] if i in self.record else (0, 0, 0, None, 0)
        return 90*(goals + .7*assists)/(minutes + 450)

    def position(self, i, ids=()):
        known = self.record[i][3] if i in self.record else None
        return known or ("Goalkeeper" if ids and ids[0] == i else None)

    def side(self, team, ids):
        """{value} of one eleven against what the team usually fields, or None when too few earlier elevens are known."""
        usual = self.usual(team)
        if not ids or usual is None:
            return None
        now, last = set(ids), self.used[int(team)][-1][0]
        regular = {i for i, s in usual.items() if s >= REGULAR}
        gone, comers = regular - now, [i for i in ids if i not in regular]
        squad = [i for i in usual if i in self.record]
        first_keeper = Counter(e[0][0] for e in self.used[int(team)]).most_common(1)[0][0]
        scorer = max(squad, key=lambda i: (self.record[i][1], i), default=None)
        provider = max(squad, key=lambda i: (self.record[i][2], i), default=None)
        where = Counter(self.position(i) for i in gone)
        gap = sum(map(self.per_90, comers)) - sum(map(self.per_90, gone))
        attack, defence = self.eleven_rating(ids)
        measured = bool(squad)
        return {"eleven_for": attack, "eleven_against": defence, "regulars_absent": float(len(gone)), "replacement_gap": gap if measured else 0.,
                "top_scorer_absent": bool(scorer and self.record[scorer][1] >= 3 and scorer not in now), "playmaker_absent": bool(provider and self.record[provider][2] >= 2 and provider not in now),
                "goalkeeper_absent": first_keeper not in now, "defender_absent": where["Defender"] > 0, "midfielder_absent": where["Midfielder"] > 0, "forward_absent": where["Attacker"] > 0,
                "same_position": any(n >= 2 for p, n in where.items() if p), "returned": bool((regular & now) - set(last)), "rotated": len(now - set(last)) >= 5,
                "weaker_in": measured and bool(gone) and gap < -.15, "stronger_in": measured and bool(gone) and gap > .15}

    def before(self, row):
        """For replays: both sides' values with the elevens that really started, or None."""
        sheets = [self.sheets.get((str(row[2]), str(t))) for t in row[3:5]]
        got = [self.side(t, s[0]) for t, s in zip(row[3:5], sheets)] if all(sheets) else [None]
        return got if all(got) else None

    def possible(self, team, absent=()):
        """[(chance, eleven)] of a side whose line-up is not out: its own last elevens without the listed absentees. The
        newest counts most. A gap is filled by who started most often. Only players who really started are named, so up to
        two places can stay open."""
        usual, gone, out = self.usual(team), {str(i) for i in absent}, defaultdict(float)
        if usual is None:
            return []
        spare = sorted((i for i in usual if i not in gone), key=lambda i: (-usual[i], i))
        for age, (ids, *_) in enumerate(reversed(self.used[int(team)])):
            eleven = [i for i in ids if i not in gone]
            eleven += [i for i in spare if i not in eleven][:11 - len(eleven)]
            if len(eleven) >= 9:
                out[tuple(eleven)] += RECENT**age
        total = sum(out.values())
        return sorted(((w/total, ids) for ids, w in out.items()), key=lambda r: (-r[0], r[1])) if total else []

    def expected(self, team, absent=()):
        """The mean of ``side`` over the possible elevens."""
        rows = [(p, self.side(team, ids)) for p, ids in self.possible(team, absent)]
        return {k: sum(p*float(v[k]) for p, v in rows) for k in rows[0][1]} if rows else None

    def squad(self, team, absent, eleven=None, most=22):
        """Every player who can be named, with his chance to start and his record. Missing numbers stay missing."""
        usual, listed = self.usual(team) or {}, {str(a["id"]): a for a in absent or ()}
        chance = {i: float(i in set(eleven)) for i in {*usual, *eleven}} if eleven else defaultdict(float)
        if not eleven:
            for p, ids in self.possible(team, [i for i, a in listed.items() if a["state"] == "confirmed"]):
                for i in ids:
                    chance[i] += p
        rows = []
        for i in {*usual, *chance, *listed}:
            r = self.record[i] if i in self.record else None
            rating = self.rating[i] if i in self.rating else None
            rows.append({"id": i, "name": (listed.get(i) or {}).get("name") or self.names.get(i), "position": self.position(i, eleven or ()), "start_chance": round(min(chance.get(i, 0.), 1.), 3), "started_of_last": round(usual.get(i, 0.), 3),
                         "matches": r and r[4], "minutes": r and r[0], "minutes_a_match": r and r[4] and round(r[0]/r[4], 1), "goals": r and r[1], "assists": r and r[2], "goals_assists_per_90": r and round(self.per_90(i), 3),
                         "rating": rating and [round(rating[0]/(rating[2] + SHRINK), 4), round(rating[1]/(rating[2] + SHRINK), 4)],
                         "absence": (listed.get(i) or {}).get("state"), "reason": (listed.get(i) or {}).get("reason")})
        rows.sort(key=lambda r: (-r["start_chance"], -r["started_of_last"], -(r["minutes"] or 0), r["id"]))
        return rows[:most]


# ------------------------------------------------------------------ what was published before the cutoff

def _part(root, fixture, part, cutoff):
    """The newest intact live answer about this match received by the cutoff and before kickoff."""
    fid, best = str(fixture["fixture_id"]), None
    limit = min(C.utc(cutoff), C.utc(fixture["kickoff_utc"]))
    folders = (Path(root) / "v47_pro_five" / "v51" / "evidence" / fid, C.folder(root) / part / fid)          # the shared archive, then V67's own answers
    for path in (p for folder in folders for p in folder.glob(f"{part}_*.json")):
        rec = C.read(path)
        try:
            at = C.utc(rec["seen_at_utc"])
            if (rec["fixture_id"] == fid and rec["job"] == "live" and rec["part"] == part and not rec.get("backfilled") and at <= limit and (best is None or at > best[0])
                    and archive_digest({k: v for k, v in rec.items() if k != "record_sha256"}) == rec["record_sha256"]):
                best = at, rec
        except C.BAD:
            continue
    return best


def published(root, fixture, cutoff):
    """({home, away: (ids, formation)}, received) of a confirmed line-up, else (None, None)."""
    best, at = None, None
    got = _part(root, fixture, "lineups", cutoff)
    if got:
        sides = {s: (got[1].get("teams") or {}).get(s) for s in ("home", "away")}
        ids = {s: _ids(x) for s, x in sides.items()}
        if all(ids.values()) and not set(ids["home"]) & set(ids["away"]):
            best, at = {s: (ids[s], str(sides[s].get("formation") or ""), sides[s].get("names")) for s in sides}, got[0].isoformat()
    return best, at


@lru_cache(maxsize=64)
def _leagues(path):
    rec = C.read(path) or {}
    return rec.get("received_at_utc"), {k: v.get("injuries") for k, v in (rec.get("leagues") or {}).items() if isinstance(v, dict)}


def coverage(root, league, cutoff):
    """Does the provider say that it lists absences in this league? True, False or None."""
    for path in sorted((Path(root) / "v47_pro_five" / "v51" / "league_coverage").glob("2*.json"), reverse=True):
        received, leagues = _leagues(str(path))
        if received and C.utc(received) <= C.utc(cutoff):
            return leagues.get(str(league))
    return None


def absences(root, fixture, cutoff):
    """{"state", "received", "home", "away"}: each listed player once, with what is known about him."""
    got = _part(root, fixture, "injuries", cutoff)
    if not got:
        return {"state": "unknown", "why": "no answer received", "received": None, "home": [], "away": []}
    out = {"received": got[0].isoformat(), "home": [], "away": []}
    for side in ("home", "away"):
        seen = {}
        for p in (got[1].get("teams") or {}).get(side) or ():
            i, kind, reason = str(p.get("id") or p.get("player_id") or ""), str(p.get("type") or "").casefold(), str(p.get("reason") or "")
            if i in ("", "0", "None"):
                continue
            state = "confirmed" if kind.startswith("missing") else "doubtful" if "questionable" in kind or "doubt" in kind else "reported"
            what = "suspension" if any(w in reason.casefold() for w in ("suspen", "red card", "yellow card")) else "illness" if "ill" in reason.casefold() else "injury or other"
            if i not in seen or seen[i]["state"] != "confirmed":          # the same player named twice is one absence
                seen[i] = {"id": i, "name": p.get("name"), "state": state, "kind": what, "reason": reason or None}
        out[side] = sorted(seen.values(), key=lambda r: r["id"])
    covered = coverage(root, fixture.get("league_id"), cutoff)
    if out["home"] or out["away"]:
        return {"state": "reported", "why": None, **out}
    return {**out, "state": "none listed" if covered is True else "unsupported by provider" if covered is False else "unknown", "why": "an empty list does not mean that everybody is fit"}


def report(root, squads, fixture, cutoff):
    """Both teams' players as of the cutoff, and the values the research arm reads."""
    sheet, at = published(root, fixture, cutoff)
    gone = absences(root, fixture, cutoff)
    sides, values = {}, []
    for side in ("home", "away"):
        team, eleven = int(fixture[side + "_team_id"]), sheet[side][0] if sheet else None
        out = [a["id"] for a in gone[side] if a["state"] == "confirmed"]
        value = squads.side(team, eleven) if eleven else squads.expected(team, out)
        shapes = Counter(x[2] for x in squads.used[team] if x[2])
        values.append(value)
        sides[side] = {"lineup": "confirmed" if eleven else "predicted" if value else "not known", "eleven": list(eleven) if eleven else [r["id"] for r in squads.squad(team, gone[side])[:11]] if value else None,
                       "formation": sheet[side][1] or None if sheet else None, "usual_formations": dict(shapes.most_common(3)), "elevens_known": len(squads.used[team]),
                       "players": squads.squad(team, gone[side], eleven), "absent": gone[side], "values": value and {k: round(float(v), 4) for k, v in value.items()}}
    return {"version": VERSION, "lineups_received": at, "absences": {k: gone[k] for k in ("state", "why", "received")}, **sides, "not_known": list(NOT_KNOWN)}, values if all(values) else None


def tilt(rates, values, effect):
    """The two goal rates with the fitted line-up effect, or None without values. ``effect``: {"own": {...}, "opponent": {...}}."""
    if not values:
        return None
    out = []
    for i, rate in enumerate(rates):
        z = sum(effect["own"][k]*values[i][k] + effect["opponent"][k]*values[1 - i][k] for k in ARM)
        out.append(float(np.clip(rate*math.exp(min(max(z, -.3), .3)), .05, 7)))
    return out
