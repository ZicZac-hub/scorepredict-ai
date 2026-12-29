"""V67's switch, places, times and fitted settings. No other engine reads this file.

``data/v67/switch.json`` decides, so a change is a commit that can be reviewed and undone:

* ``{"mode": "off"}``: nothing is collected, forecast or graded;
* ``{"mode": "shadow"}``: V67 forecasts as a test and writes only below ``data/v67``.

A missing or damaged file means off. The repository variable ``V67_ENGINE=off`` stops the next pass without a commit.
There is no mode that makes V67 official. That needs the owner's decision and a separate reviewed release.
"""
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
from zoneinfo import ZoneInfo

VERSION = "v67-testing-1"
DIR = "v67"
MODES = ("off", "shadow")
UTC, SYDNEY = timezone.utc, ZoneInfo("Australia/Sydney")
BAD = (ArithmeticError, AttributeError, IndexError, KeyError, StopIteration, TypeError, ValueError)

FIRST_DAY = "2026-12-30"                    # the first Sydney match day V67 may decide
AHEAD = 7                                   # days of fixtures looked at
OPENS = timedelta(hours=6)                  # the pair is named from 6 pm Sydney two days before the match day
TARGET = timedelta(hours=3)                 # and normally by 9 pm
FIRST_AFTER_MIDNIGHT = timedelta(minutes=60)  # a first kickoff sooner after midnight locks this long before it
LAST_LOCK = timedelta(minutes=20)           # no decision later than this before the earlier kickoff
FALLBACK_OPENS = timedelta(minutes=25)      # the automatic route decides 25 to 20 minutes before a kickoff
FALLBACK_GAP = timedelta(minutes=20)        # and its two kickoffs lie at most this far apart
STAGES = {"T-120": 120, "T-60": 60, "T-30": 30, "T-25": 25}   # research snapshots before the earlier kickoff
STAGE_WAIT = timedelta(minutes=9)           # a snapshot made later than this after its moment is not made at all
REGISTER_LEAD = timedelta(minutes=60)       # the day's register is sealed at midnight, or this long before a first kickoff that comes sooner
REGISTER_UNTIL = timedelta(hours=4)         # after midnight, when a run started late
REFRESH_WAIT = timedelta(minutes=25)        # how long the naming waits for expired prices that were asked for again
PRICE_RULE = "every price judged at the common cutoff"      # since 29 December 2026. Earlier namings judged each at its own receipt
PRICE_LEAD = timedelta(minutes=2)            # every single price list must still count this long after the moment it is taken for
LEAST = .05                                 # five lines together, at the naming and at the lock
LEAST_MATCHES = 4                           # matches that both engines worked out before a pair may be named
MIN_BOOKS = 3
KNOWN_MATCHES = 8                           # earlier matches of each team before the football engine answers
MAX_GAP = .25                               # win/draw/loss disagreement of the two engines that refuses a match
PRICE_AGE = timedelta(hours=16)             # a match priced this recently is worth asking about again. It says nothing about use
FEED_AGE = timedelta(hours=26)              # the newest fixture list that names a match


# ------------------------------------------------------------------ time

def utc(value):
    at = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if at.utcoffset() is None:
        raise ValueError("no time zone")
    return at.astimezone(UTC)


def stamp(seconds):
    return datetime.fromtimestamp(seconds, UTC)


def sydney_day(value):
    return utc(value).astimezone(SYDNEY).date().isoformat()


def midnight(day):
    """The start of a Sydney day in UTC. Right on both nights the clocks change."""
    return datetime.fromisoformat(str(day)).replace(tzinfo=SYDNEY).astimezone(UTC)


def later(day, n):
    return (date.fromisoformat(str(day)) + timedelta(days=n)).isoformat()


def opens(day):
    """6 pm Sydney by the clock, two days before the match day."""
    before = date.fromisoformat(str(day)) - timedelta(days=2)
    return datetime(before.year, before.month, before.day, 18, tzinfo=SYDNEY).astimezone(UTC)


# ------------------------------------------------------------------ files

def folder(root):
    return Path(root) / DIR


def read(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def encode(x):
    return json.dumps(x, sort_keys=True, allow_nan=False, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def digest(x):
    return hashlib.sha256(encode(x)).hexdigest()


def seal(body):
    body = {k: v for k, v in body.items() if k != "sha256"}
    return {**body, "sha256": digest(body)}


def intact(rec):
    return isinstance(rec, dict) and bool(rec.get("sha256")) and rec["sha256"] == digest({k: v for k, v in rec.items() if k != "sha256"})


def write(path, x, once=False):
    """Write a complete file or none. ``once``: False when the file exists already, and it stays as it is."""
    path = Path(path)
    if DIR not in path.parts:
        raise PermissionError("V67 writes below data/v67 only")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".tmp-", delete=False) as f:
        temporary = Path(f.name)
        try:
            f.write(x if isinstance(x, bytes) else encode(x) + b"\n")
            f.flush()
            os.fsync(f.fileno())
            temporary.chmod(0o644)
            if once:
                os.link(temporary, path)         # fails when the file exists: two writers can never both win
            else:
                os.replace(temporary, path)
            return True
        except FileExistsError:
            return False
        finally:
            temporary.unlink(missing_ok=True)


# ------------------------------------------------------------------ the switch and the settings

def mode(root, env=None):
    env = os.environ if env is None else env
    asked = str(env.get("V67_ENGINE") or "").strip().lower()
    if asked and asked != "shadow":
        return "off"
    found = (read(folder(root) / "switch.json") or {}).get("mode")
    return found if found in MODES else "off"


def settings(root):
    """The reviewed settings of the three calculations, each sealed. A damaged file is refused, never repaired."""
    out = {}
    for name in ("football", "market", "weights"):
        rec = read(folder(root) / f"{name}.json")
        if not intact(rec):
            raise ValueError(f"data/v67/{name}.json is missing or was changed")
        out[name] = rec
    w = out["weights"]["bookmaker"]
    if not (isinstance(w, (int, float)) and math.isfinite(w) and 0 < w < 1):
        raise ValueError("both engines need a positive weight")
    return out


def code_mark():
    here = Path(__file__).parent
    return digest({p.name: p.read_text(encoding="utf-8") for p in sorted(here.glob("v67_*.py"))})[:16]
