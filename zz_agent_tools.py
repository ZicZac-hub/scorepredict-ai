"""Names, limits and small tools shared by the ten agents (see ``zz_agents``)."""
from __future__ import annotations

import contextlib
import json
import math
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
import signal

VERSION = "zz-agents-v4"
DIR = "zz_agents"
HERE = Path(__file__).resolve().parent
AGENTS = {
    "zz-data": "Football data", "zz-scores": "Score research", "zz-pairs": "Exact five pick",
    "zz-audit": "Independent checks", "zz-design": "Website", "zz-update": "Maintenance",
    "zz-news": "News search", "zz-tactics": "Match scenarios", "zz-market": "Price history", "zz-critic": "Pick critic",
}
FIVE_TASKS = {"zz-data": ("five_inputs", 5), "zz-scores": ("five_fit", 60), "zz-pairs": ("five_select", 5),
         "zz-audit": ("five_results", 5), "zz-design": ("five_display", 15), "zz-update": ("five_health", 15)}
# agent, task, every N minutes, offset in minutes, time limit in seconds
SCHEDULE = (
    ("zz-update", "workflows", 15, 0, 45), ("zz-data", "freshness", 15, 0, 45),
    ("zz-audit", "settlement", 5, 0, 45), ("zz-pairs", "daily_pick", 15, 5, 45),
    ("zz-scores", "compare_models", 60, 10, 45), ("zz-audit", "accuracy", 60, 25, 45),
    ("zz-design", "website", 60, 20, 60), ("zz-update", "integrity", 60, 40, 45),
    ("zz-update", "deployment", 60, 50, 45),
    ("zz-scores", "fit", 60, 12, 75), ("zz-pairs", "study", 60, 18, 75),
    ("zz-audit", "trials", 60, 30, 45),
    ("zz-audit", "misses", 60, 35, 60), ("zz-scores", "ideas", 60, 45, 30),
    ("zz-scores", "matches", 10, 0, 75), ("zz-news", "search", 5, 0, 75),
    ("zz-data", "players", 15, 5, 75),
    ("zz-scores", "register", 10, 5, 80), ("zz-audit", "engines", 15, 10, 80), ("zz-update", "release", 15, 10, 45),
    ("zz-pairs", "early_pick", 10, 5, 80), ("zz-pairs", "week_plan", 30, 10, 80),
    ("zz-market", "history", 15, 0, 75), ("zz-tactics", "scenarios", 30, 0, 80), ("zz-critic", "review", 5, 0, 60),
) + tuple((agent, kind, every, 0, 80) for agent, (kind, every) in FIVE_TASKS.items())
# Independent tasks follow all official jobs. Secrets stay with the existing data collector.
SCHEDULE += tuple((agent, "v66", every, 0, 80) for agent, every in (
    ("zz-data", 15), ("zz-scores", 60), ("zz-pairs", 5), ("zz-audit", 15),
    ("zz-design", 30), ("zz-update", 15), ("zz-news", 15), ("zz-tactics", 60),
    ("zz-market", 5), ("zz-critic", 30)))
TIMEOUTS = {(a, k): s for a, k, _, _, s in SCHEDULE}
MAX_ATTEMPTS = 3
BACKOFF_MINUTES = (4, 15, 45)
KEEP_CLOSED, KEEP_MESSAGES, KEEP_LOG_DAYS = 120, 60, 14
REPEAT_AFTER = timedelta(hours=6)      # the same question to the same agent is not asked again sooner
PUBLISH_LAG = timedelta(minutes=15)    # scheduler and push delay
REPO = "ZicZac-hub/scorepredict-ai"
SITE = "https://ziczacscorepredict-ai.streamlit.app/"
SECRETS = ("API_FOOTBALL_KEY", "GOAL_API_KEY", "GH_TOKEN", "GITHUB_TOKEN", "SPORTMONKS_API_KEY",
           "OPENAI_API_KEY", "GEMINI_API_KEY", "DATABASE_URL", "FORECAST_DATABASE_URL", "FOOTBALL_DATA_API_KEY")


class Unavailable(RuntimeError):
    """The check needs something this machine does not have. Recorded as not run, never as passed."""


class Permanent(RuntimeError):
    """Trying again cannot help."""


class TaskTimeout(RuntimeError):
    """The task ran past its limit."""


# ------------------------------------------------------------------------------------ small tools

def utc(value):
    d = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if d.tzinfo is None:
        raise ValueError("timezone_required")
    return d.astimezone(timezone.utc)


# V57 big-league exact five (owner, 21 Dec 2026). Kept here, import-light, so the live loop can
# ask cheaply whether a big-league decision is due and wake the agents more often.
BIG_FIVE_DIR = "exact_five_big"
UNOFFICIAL_DIR = "unofficial_pairs"      # a second pair the owner follows, never the official pick
UNOFFICIAL_2_DIR = "unofficial_pairs_2"  # and one more of his on the same day, with its own records
OWN_TRACKS = {"unofficial": UNOFFICIAL_DIR, "unofficial_2": UNOFFICIAL_2_DIR}
TRACKS = {"official": BIG_FIVE_DIR, **OWN_TRACKS}
BIG_LEAGUE_IDS = frozenset({2, 3, 848, 39, 140, 135, 78, 61})   # = v50_big_games.BIG
BIG_FIVE_WAKE_MINUTES = (20, 50)        # kickoff this far ahead: a V57 decision may be due
NAMED_LOCK_WAKE = timedelta(minutes=45)  # after midnight: a named pair may still be waiting for a check
BIG_FIVE_WAKE_GAP = 5                   # minutes between agent runs while it is (otherwise 12)


def big_five_window_open(root, now):
    """True while a V57 pick may be due: a big-league (or owner-named) kickoff 20-50 minutes
    away whose Sydney day has no V57 decision yet.

    Reads the frozen match records of today and tomorrow. Until 22 Dec 2026 this read only the
    preview file, which drops a match at its own lock 60 minutes before kickoff, so the answer was
    never yes: on 21 Dec the agents ran 14 minutes apart through the whole decision window. The
    preview is still read, for a match whose own lock is late."""
    from zoneinfo import ZoneInfo
    import v59_owner_pair as owner
    import website_routing as routing
    try:
        now = utc(now)
        for day in sorted({owner.sydney_day(now), owner.sydney_day(now + timedelta(minutes=60))}):
            for track, found in owner.locking(day):
                if (Path(root) / DIR / TRACKS[track] / "decisions" / (day + ".json")).exists():
                    continue
                first = owner.first_kickoff(root, day, *owner._other(found))
                opens, closes = owner.lock_opens(day, first, found), first - owner.LAST_LOCK if first else None
                if opens <= now <= opens + NAMED_LOCK_WAKE and (closes is None or now <= closes):
                    return True                                  # the midnight lock of a named pair
                if closes and closes - timedelta(minutes=BIG_FIVE_WAKE_MINUTES[1] - BIG_FIVE_WAKE_MINUTES[0]) <= now <= closes:
                    return True                                  # its last chance, whatever the preview holds
        games = list((read(Path(root) / "v47_pro_five" / "v52" / "games_preview.json") or {}).get("games") or [])
        zone = ZoneInfo("Australia/Sydney")
        for day in sorted({(now + timedelta(minutes=m)).astimezone(zone).date().isoformat() for m in (0, 60)}):
            for path in (Path(root) / "v47_pro_five" / "v52_game_sets" / day).glob("*.json"):
                games.append((read(path) or {}).get("fixture") or {})
        for g in games:
            try:
                ko = utc(g["kickoff_utc"])
                day = ko.astimezone(zone).date().isoformat()
                if owner.early(day):
                    continue                     # settled above: only the pair's first kickoff counts
                if owner.pair(day):
                    if not owner.matches(g):
                        continue
                elif not routing.v58(day) and (g.get("big") is not True or int(g.get("league_id")) not in BIG_LEAGUE_IDS):
                    continue
            except (TypeError, ValueError, KeyError):
                continue
            low, high = BIG_FIVE_WAKE_MINUTES
            day = ko.astimezone(ZoneInfo("Australia/Sydney")).date().isoformat()
            if (timedelta(minutes=low) <= ko - now <= timedelta(minutes=high)
                    and not (Path(root) / DIR / BIG_FIVE_DIR / "decisions" / (day + ".json")).exists()):
                return True
    except (OSError, TypeError, ValueError, AttributeError):
        return False
    return False


PRIORITY_RESERVE = 200                  # V57's late prices/line-ups may use the account up to limit - this


def big_five_pending(root, fixture):
    """True for a big-league game whose Sydney day has no V57 decision yet: the official
    pick's candidates, which get the official pair's priority for prices and line-ups."""
    from zoneinfo import ZoneInfo
    try:
        import v50_big_games                 # league ids from ids, codes (PL, PD...) or UEFA names
        import v59_owner_pair
        import website_routing
        day = utc(fixture["kickoff_utc"]).astimezone(ZoneInfo("Australia/Sydney")).date().isoformat()
        if v59_owner_pair.pair(day):
            if not v59_owner_pair.matches(fixture):
                return False
        elif not website_routing.v58(day) and v50_big_games.league_id(fixture) not in BIG_LEAGUE_IDS:
            return False
        return not (Path(root) / DIR / BIG_FIVE_DIR / "decisions" / (day + ".json")).exists()
    except (TypeError, ValueError, KeyError, AttributeError):
        return False


def priority_room(account, spent=0):
    """Requests the official big-league pick may still use today (None if unknown)."""
    try:
        return int(account["limit_day"]) - PRIORITY_RESERVE - int(account["used_today"]) - int(spent)
    except (TypeError, KeyError, ValueError):
        return None


def read(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def write(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)


def wilson(wins, n, z=1.959964):
    if not n:
        return None
    p, d = wins / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, mid - half), 4), round(min(1.0, mid + half), 4)]


def plural_days(n):
    return f"{n} day{'' if n == 1 else 's'}"


def at_most(wins, chances):
    """Chance of ``wins`` or fewer when each pick wins with its own stated chance."""
    dist = [1.0]
    for p in chances:
        dist = [(dist[k] if k < len(dist) else 0) * (1 - p) + (dist[k - 1] * p if k else 0)
                for k in range(len(dist) + 1)]
    return min(1.0, sum(dist[:wins + 1]))


def redact(text, env):
    text = str(text)
    for name in SECRETS:
        value = env.get(name)
        if value and len(value) > 5:
            text = text.replace(value, "[hidden]")
    return " ".join(text.split())[:240]


@contextlib.contextmanager
def time_limit(seconds):
    def stop(*_):
        raise TaskTimeout(f"ran past {seconds} seconds")
    try:
        old = signal.signal(signal.SIGALRM, stop)
    except ValueError:          # not the main thread: the caller's own timeout applies
        yield
        return
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)
