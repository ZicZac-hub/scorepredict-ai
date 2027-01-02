"""V69's switch, places, times and sealed settings. No other engine reads this file.

V69 is a testing engine beside the official one. ``data/v69/switch.json`` decides, so a change is a commit that can be undone:

* ``{"mode": "off"}``: nothing is looked at, sealed or graded;
* ``{"mode": "shadow"}``: V69 makes its test card and writes only below ``data/v69``.

A missing or damaged file means off. The repository variable ``V69_ENGINE=off`` stops it without a commit. There is no mode that
makes V69 official. That needs the owner's decision and a separate reviewed release.
"""
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile
from zoneinfo import ZoneInfo

VERSION = "v69-testing-3"                    # 2: only leagues of the owner's list can be on a card (owner, 1 January 2027, before the first card)
                                             # 3: and only a card with a stated chance of 10% or more (owner, 2 January 2027, before the second card)
DIR = "v69"
MODES = ("off", "shadow")
UTC, SYDNEY = timezone.utc, ZoneInfo("Australia/Sydney")
BAD = (ArithmeticError, AttributeError, IndexError, KeyError, TypeError, ValueError)

START, EARLY, END = 18, 23, 4                # 6 pm and 11 pm of the evening before, 4 am of the match day, by the clock in Sydney
EARLY_BEFORE = 1                             # a card with a match before 1 am is sealed at 11 pm
RETRY = timedelta(minutes=10)                # how often a look that failed or found no card is made again
LEAD = timedelta(hours=1)                    # both matches start at least this long after the moment of the look
LAST_SEAL = timedelta(minutes=45)            # and nothing is sealed later than this before the first kickoff, however long the look took
LIST_AGE = timedelta(hours=16)               # the day's fixture lists
RESULT_AGE = timedelta(hours=24)             # the newest stored result
ODDS_AGE = timedelta(hours=12)               # the same limit as ``v69_data.ODDS_AGE``
LEAST_MATCHES, LINES, NEXT_PAIRS = 4, 5, 5
LEAST_CHANCE = .10                           # the five lines together. Below it there is no card that day
RECHECK = timedelta(days=10)                 # how long a finished card is looked at again for a corrected score
FIRST_REVIEW = 100                           # settled V69 cards

KIT = {"v69_model.py": "ae54bfac8023c1f023b3dd9452b2574b49be422b1b4554b1b4cb2165c3eca2ef",
       "v69_data.py": "3c2de9f1c8d83964e0983cef333ac6cd84d2a11e6d1b8a1b6915ff38646f98fe",
       "v69_atlas.json": "815af5c7bbca625bc8b668857bf734a9ae1c047383f61748a1b44015ad294c26"}
# Leagues that a Bet365 account in Australia should show. There is no official list, so this is a careful start: well-known competitions only.
# The provider's own numbers. The list that counts is the one in data/v69/settings.json.
LEAGUES = [{"id": i, "country": c, "league": n} for i, c, n in (
    (39, "England", "Premier League"), (40, "England", "Championship"), (41, "England", "League One"), (42, "England", "League Two"),
    (179, "Scotland", "Premiership"), (180, "Scotland", "Championship"), (135, "Italy", "Serie A"), (136, "Italy", "Serie B"),
    (140, "Spain", "La Liga"), (141, "Spain", "Segunda División"), (78, "Germany", "Bundesliga"), (79, "Germany", "2. Bundesliga"),
    (61, "France", "Ligue 1"), (62, "France", "Ligue 2"), (88, "Netherlands", "Eredivisie"), (94, "Portugal", "Primeira Liga"),
    (144, "Belgium", "Jupiler Pro League"), (203, "Turkey", "Süper Lig"), (197, "Greece", "Super League 1"), (218, "Austria", "Bundesliga"),
    (207, "Switzerland", "Super League"), (119, "Denmark", "Superliga"), (103, "Norway", "Eliteserien"), (113, "Sweden", "Allsvenskan"),
    (106, "Poland", "Ekstraklasa"), (188, "Australia", "A-League"), (98, "Japan", "J1 League"), (99, "Japan", "J2 League"),
    (292, "South-Korea", "K League 1"), (169, "China", "Super League"), (307, "Saudi-Arabia", "Pro League"), (253, "USA", "Major League Soccer"),
    (262, "Mexico", "Liga MX"), (71, "Brazil", "Serie A"), (72, "Brazil", "Serie B"), (128, "Argentina", "Liga Profesional Argentina"),
    (2, "World", "UEFA Champions League"), (3, "World", "UEFA Europa League"), (848, "World", "UEFA Europa Conference League"), (17, "World", "AFC Champions League Elite"))]
RULES = {"model": "the equal average of four football forecasts. Results only: prices, injuries, line-ups, head-to-head records and AI opinions have no weight",
         "card": "at most one a Sydney day: two matches, four different teams, the five likeliest lines",
         "priced": "the likeliest pair for which one bookmaker of the list prices all five lines",
         "leagues": "only matches of the leagues in the owner's list can be on the card. The best pair of every league is still saved for research",
         "least_chance": LEAST_CHANCE, "least_usable_matches": LEAST_MATCHES, "lines": LINES, "preview_from": "18:00", "lock": "midnight Sydney", "early_lock": "23:00 when the chosen card has a match before 01:00",
         "retry_minutes": 10, "retry_until": "04:00", "least_minutes_to_kickoff": 60, "fixture_list_hours": 16, "newest_result_hours": 24, "odds_hours": 12,
         "no_forced_pick": "a day without a valid card says no card and why. It is never filled in later"}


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


def later(day, n):
    return (date.fromisoformat(str(day)) + timedelta(days=n)).isoformat()


def wall(day, hour):
    """This hour on the clock in Sydney, in UTC. Right on both nights the clocks change: no hour used here falls into the change."""
    d = date.fromisoformat(str(day))
    return datetime(d.year, d.month, d.day, hour, tzinfo=SYDNEY).astimezone(UTC)


def midnight(day):
    return wall(day, 0)


def opens(day):
    """6 pm of the evening before."""
    return wall(later(day, -1), START)


def early(day):
    """11 pm of the evening before."""
    return wall(later(day, -1), EARLY)


def one_am(day):
    return wall(day, EARLY_BEFORE)


def ends(day):
    """4 am of the match day. Three hours after midnight on the October night, five on the April night."""
    return wall(day, END)


def open_day(now):
    """The match day that is being worked on at ``now``, or None between 4 am and 6 pm."""
    today = sydney_day(now)
    return next((d for d in (today, later(today, 1)) if opens(d) <= utc(now) < ends(d)), None)


# ------------------------------------------------------------------ files

def folder(root):
    return Path(root)/DIR


def path_of(root, kind, day):
    return folder(root)/kind/f"{date.fromisoformat(str(day)).isoformat()}.json"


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
    """Is the checksum right? A record with something in it that JSON does not know is not."""
    try:
        return isinstance(rec, dict) and bool(rec.get("sha256")) and rec["sha256"] == digest({k: v for k, v in rec.items() if k != "sha256"})
    except BAD:
        return False


def write(root, path, x, once=False):
    """Write a complete file or none, and only below ``data/v69``. ``once``: False when the file exists already, and it stays as it is."""
    home, path = folder(root).resolve(), Path(path)
    if home not in path.resolve().parents:
        raise PermissionError("V69 writes below data/v69 only")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".tmp-", delete=False) as f:
        temporary = Path(f.name)
        try:
            f.write(encode(x) + b"\n")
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
    asked = str(env.get("V69_ENGINE") or "").strip().lower()
    if asked and asked != "shadow":
        return "off"
    found = read(folder(root)/"switch.json")
    found = found.get("mode") if isinstance(found, dict) else None
    return found if found in MODES else "off"


def kit_problems(here=None):
    """The kit's files that are not the sealed ones. The model is frozen: another file is another model."""
    here, out = Path(here or Path(__file__).parent), []
    for name, want in KIT.items():
        try:
            if hashlib.sha256((here/name).read_bytes()).hexdigest() != want:
                out.append(f"{name} is not the sealed file of the kit")
        except OSError:
            out.append(f"{name} is missing")
    return out


def clean_books(names):
    """The owner's bookmakers: at least one, every name once, in his order."""
    out = list(dict.fromkeys(str(n).strip() for n in names if str(n).strip()))
    if not out:
        raise ValueError("the list of bookmakers is empty")
    return out


def clean_leagues(rows):
    """The leagues a card may come from: known numbers, every one once, sorted."""
    out = {}
    for r in rows:
        if type(r["id"]) is not int or r["id"] < 1 or not str(r["country"]).strip() or not str(r["league"]).strip() or r["id"] in out:
            raise ValueError("the list of leagues cannot be used")
        out[r["id"]] = {"id": r["id"], "country": str(r["country"]).strip(), "league": str(r["league"]).strip()}
    if not out:
        raise ValueError("the list of leagues is empty")
    return [out[i] for i in sorted(out)]


def settings(root):
    """The sealed settings. Damaged ones, other rules or another kit are refused, never repaired."""
    rec = read(folder(root)/"settings.json")
    if not intact(rec):
        raise ValueError("data/v69/settings.json is missing or was changed by hand. V69_TESTING.md says how to change the bookmakers")
    if rec.get("version") != VERSION or rec.get("rules") != RULES or rec.get("kit") != KIT:
        raise ValueError("data/v69/settings.json belongs to other rules or another kit")
    if clean_books(rec["bookmakers"]) != rec["bookmakers"]:
        raise ValueError("the list of bookmakers in data/v69/settings.json cannot be used")
    if clean_leagues(rec["leagues"]) != rec["leagues"]:
        raise ValueError("the list of leagues in data/v69/settings.json cannot be used")
    date.fromisoformat(rec["first_day"])
    return rec


def make_settings(books, first_day, now, changes=(), leagues=None):
    return seal({"version": VERSION, "bookmakers": clean_books(books), "leagues": clean_leagues(LEAGUES if leagues is None else leagues), "first_day": date.fromisoformat(str(first_day)).isoformat(), "rules": RULES, "kit": KIT,
                 "written": utc(now).isoformat(), "changes": list(changes)})


def make_protocol(first_day, now, settings_sha256):
    """How V69 is compared, written down before its first card. Nothing in it is decided by a program."""
    return seal({"version": "v69-protocol-1", "engine": VERSION, "written": utc(now).isoformat(), "written_before": "V69's first card", "starts_with_day": str(first_day), "settings_sha256": settings_sha256, "official_until_then": "V65",
                 "a_win": "both real 90-minute scores stand on the same one of the five lines. A postponed, cancelled or abandoned match makes the card void",
                 "scores": "the repository's verified 90-minute scores (v67_results.Scores), read only",
                 "counted": ["wins per settled card", "wins per 100 scheduled days, with every day without a card and every void day included. A card that is not settled yet waits outside",
                             "on paper: the same stake on each of the five lines at the sealed odds, the return per $100, the longest losing run"],
                 "compared": {"who": ["V69 with V65", "V69 with V68"], "days": "the same Sydney days, where both cards are won or lost", "measure": "days only V69 won against days only the other won", "test": "two-sided exact test of the paired days",
                              "interval": "95% interval of the difference of the two win rates: Agresti and Min, half a day added to each of the four cells of the paired table",
                              "order": "V65's and V68's record of a day is opened only after V69's own card of that day is sealed"},
                 "first_review": {"settled_V69_cards": FIRST_REVIEW}, "V65_may_be_replaced_only_if": ["the 95% interval of V69's gain on V65 lies entirely above zero", "and the owner approves it"],
                 "how_long_it_takes": "if V65 wins 10% and V69 wins 14%, it takes about 1,000 days to show that",
                 "kept_apart": ["the best pair of every league: research only, not a card", "the replays, which are never live results"],
                 "never": ["a card that is made or changed after its lock", "a day without a card that is filled in later", "a promotion by a program"]})


def protocol(root):
    rec = read(folder(root)/"protocol.json")
    if not intact(rec):
        raise ValueError("data/v69/protocol.json is missing or was changed")
    return rec


def code_mark():
    here = Path(__file__).parent
    return digest({p.name: p.read_text(encoding="utf-8") for p in (*sorted(here.glob("v69_*.py")), here/"v69_atlas.json")})[:16]

