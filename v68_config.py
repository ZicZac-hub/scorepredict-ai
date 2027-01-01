"""V68's switch, places, times and settings. No other engine reads this file.

V68 works out V65, V66 and V67 at one common moment, seals each answer by itself and only then combines them.
``data/v68/switch.json`` decides, so a change is a commit that can be reviewed and undone:

* ``{"mode": "off"}``: nothing is worked out, forecast or graded;
* ``{"mode": "shadow"}``: V68 forecasts as a test and writes only below ``data/v68``.

A missing or damaged file means off. The repository variable ``V68_ENGINE=off`` stops the next pass without a commit.
There is no mode that makes V68 official. That needs the owner's decision and a separate reviewed release.
"""
import json
import math
import os
from pathlib import Path
import tempfile

from v67_config import BAD, FEED_AGE, SYDNEY, UTC, date, datetime, digest, encode, intact, later, midnight, read, seal, stamp, sydney_day, timedelta, utc

VERSION = "v68-testing-1"
DIR = "v68"
MODES = ("off", "shadow")
FIRST_DAY = "2027-01-01"                    # the first Sydney match day V68 may decide

ENGINES = ("V65", "V66", "V67")              # the three that count. V63 and V64 are inside V65, so they have no vote of their own
BENCHMARKS = ("V63", "V64", "V66 + Bookmakers", "Bookmakers alone", "Football alone")
MAIN = "midnight"                            # the track that is V68's one forecast of the day: V65's own lock time
STAGES = {"T-120": 120, "T-90": 90, "T-60": 60, "T-45": 45, "T-25": 25}   # sealed tracks before the earlier kickoff, for research
STAGE_WAIT = timedelta(minutes=9)            # a stage made later than this after its moment is not made at all
FIRST_AFTER_MIDNIGHT = timedelta(minutes=60)  # a first kickoff sooner after midnight locks this long before it
LAST_LOCK = timedelta(minutes=20)            # no decision later than this before the earlier kickoff
LEAST = .05                                  # five lines together
LEAST_MATCHES = 2                            # matches that can be a pair at all
MIN_BOOKS = 3
AHEAD = 7                                    # days that are researched before their match day
OUTLOOK_EVERY = {0: timedelta(minutes=20), 1: timedelta(minutes=45), 2: timedelta(hours=2)}   # how often an open day is worked out again
OUTLOOK_FAR = timedelta(hours=6)             # days further ahead
PRICE_LEAD = timedelta(minutes=4)            # every price list must still count this long after its moment: the three engines need a minute or two


def folder(root):
    return Path(root) / DIR


def path_of(root, kind, day, name=None):
    base = folder(root) / kind
    return base / str(day) / f"{name}.json" if name else base / f"{day}.json"


def write(path, x, once=False):
    """Write a complete file or none. ``once``: False when the file exists already, and it stays as it is."""
    path = Path(path)
    if DIR not in path.parts:
        raise PermissionError("V68 writes below data/v68 only")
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


def mode(root, env=None):
    env = os.environ if env is None else env
    asked = str(env.get("V68_ENGINE") or "").strip().lower()
    if asked and asked != "shadow":
        return "off"
    found = (read(folder(root) / "switch.json") or {}).get("mode")
    return found if found in MODES else "off"


def checked_weights(weights, names=ENGINES):
    """The engines' shares: every one known, finite and not negative, together one. Refused, never repaired."""
    try:
        out = {k: float(weights[k]) for k in names}
    except (KeyError, TypeError, ValueError):
        raise ValueError("a weight is missing") from None
    if any(not math.isfinite(w) or w < 0 for w in out.values()) or abs(sum(out.values()) - 1) > 1e-9 or set(weights) != set(names):
        raise ValueError("unusable weights")
    return out


def settings(root):
    """The reviewed settings, sealed. A damaged file is refused."""
    rec = read(folder(root) / "weights.json")
    if not intact(rec):
        raise ValueError("data/v68/weights.json is missing or was changed")
    checked_weights(rec["weights"])
    return rec


def lock_opens(day, first):
    """Midnight Sydney, or an hour before a kickoff that comes sooner after midnight. V65's and V67's own rule."""
    return min(midnight(day), first - FIRST_AFTER_MIDNIGHT)


def code_mark():
    here = Path(__file__).parent
    return digest({p.name: p.read_text(encoding="utf-8") for p in (*sorted(here.glob("v68_*.py")), here/"balanced_five.py", here/"claude_costs.py", here/"claude_first.py", here/"rapidapi_client.py")})[:16]


__all__ = [k for k in dir() if not k.startswith("_")]
_ = (BAD, FEED_AGE, SYDNEY, UTC, date, datetime, json, later, stamp, sydney_day)
