"""Claude checks both matches first, then the five scores lock. For V65's official pick, the owner's own pairs and V68's test pick.

Owner, 31 December 2026: "If anything is missing like data confirm and cross check with claude as well for data and only
locked the games", and "Yes do it" to these rules:

* **Both matches are checked before the lock.** V68's worker asks Claude (``v68_helper``) from three hours before the lock who is
  injured or suspended, who keeps goal and when the match starts, also when API-Football has an answer. The sealed answers lie in
  ``data/v68/helper/asks``. This module only reads them.
* **The lock waits for that check, at most ``WAIT``,** and never so long that the pick is at risk: not into the last minutes before
  its deadline and not until a price list expires. Then it locks without the check, and the record says "not checked".
* **What Claude did not find is "not confirmed"**, and the pick locks. A list without a name never means that nobody is out.
* **No hand on the pick.** The check changes no pair, line, chance or price. It moves only the minute of the lock.
* A fault in here never stops a lock: ``look`` then says "not checked".

The owner's own unofficial pairs have the official pair's priority here too (owner, 31 December 2026). Order: V65's official pair, his
pairs, V68's pair.

Off: repository variable ``CLAUDE_FIRST=off``, or ``data/claude_first.json`` with ``{"mode": "off"}``.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path

VERSION = "claude-first-1"
FROM_DAY = "2027-01-01"                      # the first Sydney match day whose locks wait
WAIT = timedelta(minutes=30)                 # longer than this no lock waits for Claude
LEAVE = timedelta(minutes=10)                # that much of the time before a lock's own deadline stays free
PRICES = timedelta(minutes=8)                # and that much of the life of the price list that expires first
FRESH = timedelta(hours=6)                   # an older answer is no check of this lock
KICKOFF = timedelta(minutes=5)               # a page's kickoff time this close is the same
ASKS = ("v68", "helper", "asks")             # below ``data``: V68's worker is the only one that holds Claude's key
NOTES = ("zz_agents", "claude_first")        # what stood there when a five was locked, one file a day and track
ITEMS = ("injuries", "suspensions", "goalkeepers", "kickoff time")
BAD = (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError)


def utc(value):
    at = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if at.tzinfo is None:
        raise ValueError("a time without a zone")
    return at.astimezone(timezone.utc)


def read(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def digest(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, allow_nan=False, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def seal(body):
    body = {k: v for k, v in body.items() if k != "sha256"}
    return {**body, "sha256": digest(body)}


def intact(rec):
    return isinstance(rec, dict) and bool(rec.get("sha256")) and rec["sha256"] == digest({k: v for k, v in rec.items() if k != "sha256"})


def on(root, day, env=None):
    """Does this day's lock wait for Claude?"""
    env = os.environ if env is None else env
    if str(day) < FROM_DAY or str(env.get("CLAUDE_FIRST") or "").strip().casefold() in ("off", "false", "0", "no"):
        return False
    return (read(Path(root)/"claude_first.json") or {}).get("mode") != "off"


# ------------------------------------------------------------------ what Claude has answered

def same_match(a, b):
    """The same fixture with the same teams at the same kickoff. An answer about a match that was moved is none."""
    return all(str(a[k]) == str(b[k]) for k in ("fixture_id", "home_team_id", "away_team_id")) and utc(a["kickoff_utc"]) == utc(b["kickoff_utc"])


def answer(root, day, fixture, now):
    """Claude's newest intact answer about who misses this match, received by ``now``, or None."""
    found = []
    for path in Path(root).joinpath(*ASKS, str(day)).glob(f"{fixture['fixture_id']}-news-*.json"):
        a = read(path)
        try:
            if intact(a) and a["kind"] == "news" and same_match(a["fixture"], fixture) and now - FRESH <= utc(a["received"]) <= now:
                found.append((utc(a["received"]), a["sha256"], a))
        except BAD:
            continue
    return max(found, key=lambda r: r[:2])[2] if found else None


def one(fixture, a):
    """One match in plain words: what stands on pages Claude opened, and what is not confirmed."""
    base = {"fixture_id": str(fixture["fixture_id"]), "match": f"{fixture['home_team']} v {fixture['away_team']}"}
    if a is None:
        return {**base, "checked": None, "out": [], "goalkeepers": [], "not_confirmed": list(ITEMS), "other_kickoff": [], "answer": None}
    x, team = a["found"], {"home": fixture["home_team"], "away": fixture["away_team"]}
    out = [{"name": str(n["name"]), "team": team[n["side"]], "why": str(n["why"]), "sure": n["sure"] is True, "sites": list(n["sites"])} for n in x["absent"]]
    keepers = [{"name": str(k["name"]), "team": team[k["side"]], "sites": list(k["sites"])} for k in x.get("goalkeepers") or ()]
    start, times = utc(fixture["kickoff_utc"]), []
    for k in x.get("kickoff") or ():
        hour, minute = map(int, k["utc"].split(":"))
        apart = abs(60*hour + minute - 60*start.hour - start.minute)
        times.append((min(apart, 1440 - apart) <= KICKOFF.total_seconds()/60, f"{k['utc']} UTC on {k['site']}"))
    there = {"injuries": any(n["why"] != "suspension" for n in out), "suspensions": any(n["why"] == "suspension" for n in out),
             "goalkeepers": len({k["team"] for k in keepers}) == 2, "kickoff time": any(ok for ok, _ in times)}
    return {**base, "checked": a["received"], "out": out, "goalkeepers": keepers, "not_confirmed": [k for k in ITEMS if not there[k]],
            "other_kickoff": [words for ok, words in times if not ok], "answer": a["sha256"]}


# ------------------------------------------------------------------ may the lock be made

def until(since, *ends):
    """How long a lock may wait that could first be made at ``since``. ``ends``: (moment, what must stay free before it), None when there is none."""
    return min([utc(since) + WAIT, *(utc(at) - free for at, free in ends if at)])


def look(root, day, fixtures, now, last):
    """{state, matches, ...}. ``state``: "checked", "waiting" (the lock is tried again) or "not checked" (it is made without the check).

    ``last``: the moment of ``until``."""
    now, last = utc(now), utc(last)
    try:
        rows = [one(f, answer(root, day, f, now)) for f in fixtures]
    except BAD as exc:
        rows = [{"fixture_id": str(f.get("fixture_id")), "match": f"{f.get('home_team')} v {f.get('away_team')}", "checked": None, "out": [], "goalkeepers": [], "not_confirmed": list(ITEMS), "other_kickoff": [], "answer": None} for f in fixtures]
        return {"version": VERSION, "day": str(day), "at": now.isoformat(), "state": "not checked", "until": last.isoformat(), "matches": rows, "fault": type(exc).__name__, "weight_in_the_pick": 0}
    done = all(r["checked"] for r in rows)
    return {"version": VERSION, "day": str(day), "at": now.isoformat(), "state": "checked" if done else "waiting" if now < last else "not checked", "until": last.isoformat(), "matches": rows, "fault": None, "weight_in_the_pick": 0}


def sydney(at):
    from zoneinfo import ZoneInfo
    return f"{utc(at).astimezone(ZoneInfo('Australia/Sydney')):%H:%M}"


def why(got):
    """Why the lock waits, for the page."""
    open_ = [r["match"] for r in got["matches"] if not r["checked"]]
    return f"Waiting for Claude's check of {' and '.join(open_)}. Without it the scores lock from {sydney(got['until'])} Sydney time"


def waits(root, day, fixtures, now, opens, closes):
    """[why] for the page while a pair whose lock is open waits for Claude, else []."""
    if len(fixtures) != 2 or utc(now) < utc(opens) or not on(root, day):
        return []
    got = look(root, day, fixtures, now, until(opens, (closes, LEAVE)))
    return [why(got)] if got["state"] == "waiting" else []


def said(got):
    """One sentence about a lock that was made."""
    if got["state"] != "checked":
        return "Locked without Claude's check: it was not there in time"
    gaps = [f"{r['match']}: {', '.join(r['not_confirmed'])}" for r in got["matches"] if r["not_confirmed"]]
    return "Claude checked both matches before the lock" + (f". Not confirmed: {'; '.join(gaps)}" if gaps else "")


# ------------------------------------------------------------------ the note beside a locked five

def note_path(root, day, track="official"):
    return Path(root).joinpath(*NOTES, f"{day}.json" if track == "official" else f"{day}-{track}.json")


def keep(root, day, got, decision, track="official"):
    """Written once beside a new lock. The decision itself stays as every engine reads it."""
    path = note_path(root, day, track)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(seal({**got, "track": track, "said": said(got), "decision_sha256": decision}), sort_keys=True, ensure_ascii=False, indent=1) + "\n"
    try:
        with open(path, "x", encoding="utf-8") as f:
            f.write(text)
        return True
    except FileExistsError:
        return False


def kept(root, day, track="official"):
    """The intact note of a day's lock, or None."""
    rec = read(note_path(root, day, track))
    return rec if intact(rec) and rec.get("day") == str(day) and rec.get("track") == track else None


__all__ = ["FROM_DAY", "ITEMS", "WAIT", "answer", "intact", "keep", "kept", "look", "on", "said", "seal", "until", "waits", "why"]
