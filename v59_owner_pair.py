"""One pair the owner named as the official exact five of one Sydney day.

Owner, 22 Dec 2026 (Sydney): make Mansfield Town v Leyton Orient and Inter v Lazio the official
exact five of 23 Dec 2026, locked by the agent. League One and the Italian Super Cup are outside
V57's leagues, so without this file that day has no candidates at all.

What a named pair changes, for its day only:

* the two matches are the only candidates (no other pair, no fallback);
* V57's 5% floor is not applied: the owner chose the pair, so a low chance is shown, not blocked;
* the matches are kept in the fixture list and their prices and evidence are asked for first.

What it does not change: the five scores come from the same frozen match grids and V57's own
calculation, at least three bookmakers with recent prices are needed, the decision falls 20 to 45
minutes before the first kickoff, it is written once, sealed and re-checked. The scores are never
typed in here. A named pair can fail those checks, and then the day has no pick.

Entries must be committed before the day's decision and never edited or removed afterwards: the
validator reads them again for every later check. This module imports nothing heavy, because the
live loop and the fixture list use it too.
"""
from datetime import datetime, timedelta, timezone

VERSION = "v59-owner-pair-1"
POOL = "owner_pair"
# Sydney day: when it was asked (UTC) and the two matches, by API-Football team ids.
PAIRS = {
    "2026-12-23": {
        "asked": "2026-12-22T09:31:00+00:00",
        "games": (
            {"home_team_id": "1374", "away_team_id": "1373", "home_team": "Mansfield Town", "away_team": "Leyton Orient"},
            {"home_team_id": "505", "away_team_id": "487", "home_team": "Inter", "away_team": "Lazio"},
        ),
    },
}
AHEAD = timedelta(hours=30)              # the fixture list's own horizon
LIST_RETRY = timedelta(minutes=30)       # while a named match is missing from the list
PRICES_EARLY, PRICES_LATE = timedelta(minutes=60), timedelta(minutes=12)
LATE = timedelta(minutes=100)            # before kickoff: from here prices are asked for every cycle or two
DEADLINE = timedelta(minutes=21)         # before kickoff: nothing received later can enter the decision


def _utc(value):
    d = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return d.astimezone(timezone.utc)


def sydney_day(value):
    from zoneinfo import ZoneInfo
    return _utc(value).astimezone(ZoneInfo("Australia/Sydney")).date().isoformat()


def days_ahead(now):
    """Every Sydney day from now to ``AHEAD``: up to three, and the middle one must not be lost."""
    return sorted({sydney_day(_utc(now) + timedelta(hours=h)) for h in range(0, int(AHEAD.total_seconds()//3600) + 1, 6)})


def pair(day):
    return PAIRS.get(str(day))


def record(day):
    """What a decision stores about the owner's choice, in plain JSON types."""
    found = pair(day)
    return found and {"version": VERSION, "asked": found["asked"], "games": [dict(g) for g in found["games"]]}


def _is(game, fixture):
    ids = [fixture.get(k) for k in ("home_team_id", "away_team_id")]
    if all(i is not None for i in ids):
        return [str(i) for i in ids] == [game["home_team_id"], game["away_team_id"]]
    return [fixture.get(k) for k in ("home_team", "away_team")] == [game["home_team"], game["away_team"]]


def matches(fixture, day=None):
    """True when this fixture is one of the matches named for its own Sydney day."""
    try:
        own = sydney_day(fixture["kickoff_utc"])
    except (KeyError, TypeError, ValueError):
        return False
    found = pair(own) if day in (None, own) else None
    return bool(found) and any(_is(g, fixture) for g in found["games"])


def missing(fixtures, now, date):
    """True when a match named for a day that touches this UTC date is not in its fixture list.

    A named match may fall on the UTC date before its Sydney day, so a day's list is only short
    when neither date of the pair holds the match; ``fixtures`` are the rows of all known lists."""
    now = _utc(now)
    for day, found in PAIRS.items():
        first = datetime.fromisoformat(day).date() - timedelta(days=1)
        if date not in (first, first + timedelta(days=1)) or not first <= (now + AHEAD).date():
            continue
        if now.date() > first + timedelta(days=1):
            continue
        for game in found["games"]:
            if not any(_is(game, f) and matches(f, day) for f in fixtures):
                return True
    return False


def fixtures(root, now, day):
    """The named matches as the app knows them (its own forecast first, then the fixture list)."""
    import v47_pro_five as V
    import v47_worldwide as W
    pool = {str(k): v for k, v in W.world_fixture_index(root).items() if v.get("status") in (None, "NS", "TBD")}
    pool.update({str(k): v for k, v in V.latest_forecasts(root, now).items()})
    return sorted((f for f in pool.values() if matches(f, day)), key=lambda f: _utc(f["kickoff_utc"]))


def prepare(root, now, api, log=None):
    """Prices and match evidence of a named pair, before the cycle's other requests.

    Same client, ledger and stored parts as every other match. Prices: hourly, then nearly every
    cycle from ``LATE`` before kickoff. Evidence: one match per cycle, only what is missing or old."""
    import v47_pro_five as V
    import v50_big_games as v50
    import v51_sources as S
    from zz_agent_tools import BIG_FIVE_DIR, DIR
    from pathlib import Path
    now = V.utc(now)
    report, before = {"named": 0, "prices": 0, "evidence": 0}, getattr(api, "priority", False)
    try:
        api.priority = True
        for day in days_ahead(now):
            if not pair(day) or (Path(root) / DIR / BIG_FIVE_DIR / "decisions" / (day + ".json")).exists():
                continue
            games = [f for f in fixtures(root, now, day) if V.utc(f["kickoff_utc"]) - now > DEADLINE]
            report["named"] += len(games)
            for f in games:
                last = V._last_capture(Path(root) / V.OUT_NAME, f["fixture_id"])
                wait = PRICES_LATE if V.utc(f["kickoff_utc"]) - now <= LATE else PRICES_EARLY
                if api.ready and (last is None or now - last >= wait):
                    report["prices"] += bool(S.refresh_odds(root, api, f, now))
            # The match with the least stored evidence first, one per cycle.
            parts = ("injuries", "players", "prediction")
            order = sorted(games, key=lambda f: sum(S.latest_part(root, str(f["fixture_id"]), p, now) is not None
                                                    for p in parts))
            for f in order[:1] if api.ready else ():
                got = S.collect_leg(root, f, now, api=api, job="live", league_id=v50.league_id(f),
                                    **({"log": log} if log is not None else {}))
                report["evidence"] += got["new_lists"] + len(got["new_parts"])
    finally:
        api.priority = before
    return report
