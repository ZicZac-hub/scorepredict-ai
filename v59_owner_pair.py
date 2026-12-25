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

From ``LOCK_FROM`` (owner, 23 Dec 2026: "fix everything", after a pair named the evening before was
never locked) a named pair no longer waits for the last minutes before kickoff. Its five scores lock
at midnight Sydney, or on the first run after the pair is named if that is later, and the app keeps
trying until 20 minutes before the first kickoff. ``v61_owner_lock`` makes and checks that lock.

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
    "2026-12-24": {
        "asked": "2026-12-23T05:34:00+00:00",
        "games": (
            {"home_team_id": "4249", "away_team_id": "903", "home_team": "Arbroath", "away_team": "Inverness CT"},
            {"home_team_id": "1387", "away_team_id": "1383", "home_team": "Ayr Utd", "away_team": "Morton"},
        ),
    },
    # Changed by the owner at 16:07 Sydney on 24 Dec, before any lock: the first choice is now unofficial.
    "2026-12-25": {
        "asked": "2026-12-24T05:07:00+00:00",
        "games": (
            {"home_team_id": "10625", "away_team_id": "983", "home_team": "Olympique Béja", "away_team": "CS Sfaxien"},
            {"home_team_id": "1572", "away_team_id": "7520", "home_team": "Al Ittihad", "away_team": "Masr"},
        ),
    },
    # Changed by the owner at 17:19 Sydney on 25 Dec, before any lock: the first choice is now unofficial.
    "2026-12-26": {
        "asked": "2026-12-25T06:19:00+00:00",
        "games": (
            {"home_team_id": "2878", "away_team_id": "7506", "home_team": "Al Nasr", "away_team": "Fanja"},
            {"home_team_id": "971", "away_team_id": "977", "home_team": "Kawkab Marrakech", "away_team": "FUS Rabat"},
        ),
    },
    # The app's own preview for the day as shown to the owner, approved at 08:41 Sydney on 26 Dec. Both start at midnight.
    "2026-12-27": {
        "asked": "2026-12-25T21:41:00+00:00",
        "games": (
            {"home_team_id": "986", "away_team_id": "980", "home_team": "US Ben Guerdane", "away_team": "ES Tunis"},
            {"home_team_id": "10609", "away_team_id": "10368", "home_team": "ES Hammam-Sousse", "away_team": "AS Marsa"},
        ),
    },
}
# A second pair the owner wants followed beside the official one. ``unofficial_pair`` locks and grades it
# in its own folder. It is never the official pick and never counts in the official results.
EXTRAS = {
    "2026-12-25": {
        "asked": "2026-12-24T04:08:00+00:00",
        "games": (
            {"home_team_id": "994", "away_team_id": "6343", "home_team": "Göztepe", "away_team": "Çorum FK"},
            {"home_team_id": "549", "away_team_id": "3572", "home_team": "Beşiktaş", "away_team": "Eskişehirspor"},
        ),
    },
    # The app's own preview for the day, the official choice from 10:08 to 17:19 Sydney on 25 Dec. Both start at midnight.
    "2026-12-26": {
        "asked": "2026-12-24T23:08:00+00:00",
        "games": (
            {"home_team_id": "981", "away_team_id": "13358", "home_team": "CA Bizertin", "away_team": "Progrès Sakiet Eddaïer"},
            {"home_team_id": "991", "away_team_id": "18284", "home_team": "Stade Tunisien", "away_team": "Jeunesse Sportive Omrane"},
        ),
    },
}
AHEAD = timedelta(hours=30)              # the fixture list's own horizon
LIST_RETRY = timedelta(minutes=30)       # while a named match is missing from the list
PRICES_EARLY, PRICES_LATE = timedelta(minutes=60), timedelta(minutes=12)
LATE = timedelta(hours=8)                # before the lock: from here prices are asked for every ``PRICES_LATE``
DEADLINE = timedelta(minutes=21)         # before kickoff: nothing received later can enter the decision
LOCK_FROM = "2026-12-24"                 # first Sydney day whose named pair locks at midnight
LAST_LOCK = timedelta(minutes=20)        # before the first kickoff: no lock after this
EARLIEST = timedelta(minutes=60)         # a pair kicking off just after midnight locks this long before
ATTEMPTS = "owner_price_attempts"         # data/v47_pro_five/<this>/<fixture>.json: the last price request
QUIET = timedelta(minutes=30)            # an unchanged refusal is not written down again sooner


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


def extra(day):
    return EXTRAS.get(str(day))


def _other(found):
    """The extra argument that asks for an unofficial pair. Nothing for the official one."""
    return (found,) if found else ()


def record(day):
    """What a decision stores about the owner's choice, in plain JSON types."""
    found = pair(day)
    return found and {"version": VERSION, "asked": found["asked"], "games": [dict(g) for g in found["games"]]}


def _is(game, fixture):
    ids = [fixture.get(k) for k in ("home_team_id", "away_team_id")]
    if all(i is not None for i in ids):
        return [str(i) for i in ids] == [game["home_team_id"], game["away_team_id"]]
    return [fixture.get(k) for k in ("home_team", "away_team")] == [game["home_team"], game["away_team"]]


def early(day):
    """True when this day's named pair locks at midnight Sydney instead of just before kickoff."""
    return str(day) >= LOCK_FROM and pair(day) is not None


def midnight(day):
    """The start of a Sydney day, in UTC."""
    from zoneinfo import ZoneInfo
    return datetime.fromisoformat(str(day)).replace(tzinfo=ZoneInfo("Australia/Sydney")).astimezone(timezone.utc)


def lock_opens(day, first=None, found=None):
    """When the lock may first be made: midnight, or an hour before a kickoff just after midnight,
    and never before the pair was named."""
    start = midnight(day) if first is None else min(midnight(day), _utc(first) - EARLIEST)
    return max(start, _utc((found or pair(day))["asked"]))


def listed(root, day, found=None):
    """The named matches in the stored fixture lists, whatever their status (so also after kickoff).
    Each fixture as the list received last has it, not as the list of the latest date has it."""
    import v62_official
    return sorted((f for f, _ in v62_official.newest_rows(root).values() if matches(f, day, found)),
                  key=lambda f: _utc(f["kickoff_utc"]))


OFF = ("PST", "CANC", "ABD", "AWD", "WO")


def resolve(root, now, day, found=None):
    """[(named game, its one active fixture or None, why not)] from the newest stored lists.

    Exactly one fixture with these two teams, in this order, on this Sydney day, not yet started and
    not called off. Anything else is named and refused; no other match is ever taken instead."""
    import v47_worldwide as W
    now, games, everything = _utc(now), listed(root, day, *_other(found)), None
    out = []
    for game in (found or pair(day))["games"]:
        name = f"{game['home_team']} v {game['away_team']}"
        same = [f for f in games if _is(game, f) and f.get("provider") in (None, "API-Football")]
        void = [f for f in same if f.get("status") in OFF
                or W.is_void(root, str(f["fixture_id"]), kickoff=f["kickoff_utc"], as_of=now)]
        active = [f for f in same if f.get("status") in (None, "NS", "TBD") and f not in void]
        if len(active) == 1:
            out.append((game, active[0], None))
            continue
        if len(active) > 1:
            why = ("ambiguous", f"{name} is listed {len(active)} times for this day")
        elif void:
            why = ("off", f"{name} is postponed or called off")
        elif same:
            why = ("started", f"{name} has already started")
        else:
            if everything is None:
                import v62_official
                everything = [f for f, _ in v62_official.newest_rows(root).values()]
            other = {"home_team_id": game["away_team_id"], "away_team_id": game["home_team_id"],
                     "home_team": game["away_team"], "away_team": game["home_team"]}
            if any(_is(other, f) and sydney_day(f["kickoff_utc"]) == str(day) for f in everything):
                why = ("swapped", f"{name} is listed with home and away the other way round")
            elif any(_is(game, f) and f.get("status") in (None, "NS", "TBD", "PST") and _utc(f["kickoff_utc"]) > now
                     for f in everything):
                why = ("moved", f"{name} has moved to another day")
            else:
                why = ("missing", f"{name} is not in the fixture list yet")
        out.append((game, None, why))
    return out


def first_kickoff(root, day, found=None):
    """The earlier kickoff of the two, or None while a match is missing from the fixture lists.
    A called-off match, or a second fixture of the same teams, does not hide the pair's own times."""
    times = []
    for game in (found or pair(day))["games"]:
        same = [f for f in listed(root, day, *_other(found)) if _is(game, f)]
        same = [f for f in same if f.get("status") not in OFF] or same
        if not same:
            return None
        times.append(min(_utc(f["kickoff_utc"]) for f in same))
    return min(times)


def _hours(minutes):
    return f"{int(minutes) // 60} h {int(minutes) % 60:02d} min"


def _clock(value):
    from zoneinfo import ZoneInfo
    return _utc(value).astimezone(ZoneInfo("Australia/Sydney")).strftime("%H:%M")


def attempt(root, fixture_id):
    """The last price request made for a named match, and how it ended, or None."""
    from zz_agent_tools import read
    return read(_attempt_path(root, fixture_id))


def _attempt_path(root, fixture_id):
    from pathlib import Path
    return Path(root) / "v47_pro_five" / ATTEMPTS / f"{fixture_id}.json"


def _price_wait(due, now, failed=False):
    """How long after the last request the next one follows. A failed one is tried again sooner than an
    hour, but never on every cycle."""
    return PRICES_LATE if failed or due - now <= LATE else PRICES_EARLY


def _last_request(root, fixture_id):
    """(time, did it fail?) of the last request that really went out, stored prices included."""
    from pathlib import Path
    import v47_pro_five as V
    last, note = V._last_capture(Path(root) / V.OUT_NAME, fixture_id), attempt(root, fixture_id) or {}
    if note.get("at") and not str(note.get("outcome")).startswith("not_asked") and (last is None or _utc(note["at"]) > last):
        return _utc(note["at"]), note["outcome"] == "no_usable_answer"
    return last, False


def next_retry(root, now, day, fixture_id):
    """(time of the next price request, None) or (None, why there is none). Given in UTC; the live
    loop's own cycle and GitHub's delays come on top."""
    first = first_kickoff(root, day)
    if first is None:
        return None, "a named match is missing from the fixture list"
    if first - _utc(now) <= DEADLINE:
        return None, "too close to the deadline for new prices to count"
    last, failed = _last_request(root, fixture_id)
    if last is None:
        return _utc(now), None
    due = lock_opens(day, first) if early(day) else first
    return max(_utc(now), last + _price_wait(due, _utc(now), failed)), None


def readiness(root, now, day):
    """What still stands between a named pair and its lock, in plain words. Reads stored files only.

    The prices are judged by ``v62_prices.evaluate``, the lock's own check, so this can never say
    ready where the lock would refuse. Until 23 Dec 2026 it counted every stored list, and then, until
    V62, only the provider's age: lists received 91 minutes ago still looked fine here."""
    import v62_prices as P
    now = _utc(now)
    rows = []
    for game, f, why in resolve(root, now, day):
        name = f"{game['home_team']} v {game['away_team']}"
        row = {"match": name, "found": why is None or why[0] not in ("missing", "moved", "swapped"), "usable": 0,
               "price_minutes": None, "good_until": None}
        if f is None:
            rows.append({**row, "state": why[0], "text": why[1]})
            continue
        fid = str(f["fixture_id"])
        ev = P.for_fixture(root, f, now)
        seen = P.view(ev)
        last, (again, none) = attempt(root, fid) or {}, next_retry(root, now, day, fid)
        asked = _last_request(root, fid)[0]
        row.update(usable=ev["accepted"], stored=ev["stored"], good_until=seen["expires"], prices=seen,
                   last_attempt=last.get("at") or (asked.isoformat() if asked else None), last_outcome=last.get("outcome"),
                   next_retry=again.isoformat() if again else None, no_retry=none)
        ages = sorted(b["provider_minutes"] for b in seen["books"] if b["provider_minutes"] is not None)
        got = sorted(b["receipt_minutes"] for b in seen["books"] if b["receipt_minutes"] is not None)
        # The age that decides: of the third newest list (or of the newest ones, when there are fewer).
        third = P.MIN_BOOKS - 1
        if ages:
            row["price_minutes"], row["receipt_minutes"] = round(ages[min(third, len(ages)-1)]), round(got[min(third, len(got)-1)])
        counts = f"{ev['accepted']} of {ev['stored']} price lists accepted"
        if ev["state"] == P.READY:
            state, text = "ready", f"{name}: {counts}, good until {_clock(ev['expires'])} Sydney time"
        elif ev["state"] == P.AGEING:
            state, text = "ageing", (f"{name}: prices are {_hours(row['price_minutes'])} old, close to the 6-hour limit. "
                                     f"{counts}, good until {_clock(ev['expires'])} Sydney time")
        elif ev["state"] == P.RECEIPT_EXPIRED:
            state, text = "not_refreshed", (f"{name}: the prices were last downloaded {_hours(row['receipt_minutes'])} ago and the "
                                            f"limit is 90 minutes. {counts}. Waiting for the app's next download")
        elif ev["state"] == P.PROVIDER_EXPIRED:
            state, text = "too_old", (f"{name}: prices are {_hours(row['price_minutes'])} old and the limit is 6 hours. "
                                      f"{counts}. Waiting for the bookmakers' next update")
        else:
            state = "no_prices"
            words = {P.SUSPENDED: "suspended", P.WITHDRAWN: "withdrawn by the bookmaker", P.INVALID: "incomplete or faulty"}
            bad = sum(b["state"] == ev["state"] for b in seen["books"])
            text = (f"{name} has usable prices from {ev['accepted']} bookmakers; three are needed"
                    + (f" ({bad} {words[ev['state']]})" if ev["state"] in words else ""))
        rows.append({**row, "state": state, "price_state": ev["state"], "text": text})
    return rows


def matches(fixture, day=None, found=None):
    """True when this fixture is one of the matches named for its own Sydney day. ``found``: of this
    pair (an unofficial one) instead of the official pair."""
    try:
        own = sydney_day(fixture["kickoff_utc"])
    except (KeyError, TypeError, ValueError):
        return False
    found = (found or pair(own)) if day in (None, own) else None
    return bool(found) and any(_is(g, fixture) for g in found["games"])


def wanted(fixture):
    """True for a match of either pair: the fixture lists keep it whatever its league."""
    try:
        own = extra(sydney_day(fixture["kickoff_utc"]))
    except (KeyError, TypeError, ValueError):
        return False
    return matches(fixture) or bool(own) and matches(fixture, found=own)


def missing(fixtures, now, date):
    """True when a match named for a day that touches this UTC date is not in its fixture list.

    A named match may fall on the UTC date before its Sydney day, so a day's list is only short
    when neither date of the pair holds the match; ``fixtures`` are the rows of all known lists."""
    now = _utc(now)
    for day, found in (*PAIRS.items(), *EXTRAS.items()):
        first = datetime.fromisoformat(day).date() - timedelta(days=1)
        if date not in (first, first + timedelta(days=1)) or not first <= (now + AHEAD).date():
            continue
        if now.date() > first + timedelta(days=1):
            continue
        for game in found["games"]:
            if not any(_is(game, f) and matches(f, day, found) for f in fixtures):
                return True
    return False


def fixtures(root, now, day, found=None):
    """The named matches as the app knows them (its own forecast first, then the fixture list)."""
    import v47_pro_five as V
    import v47_worldwide as W
    pool = {str(k): v for k, v in W.world_fixture_index(root).items() if v.get("status") in (None, "NS", "TBD")}
    pool.update({str(k): v for k, v in V.latest_forecasts(root, now).items()})
    return sorted((f for f in pool.values() if matches(f, day, found)), key=lambda f: _utc(f["kickoff_utc"]))


def _blocked(api):
    ledger = getattr(api, "ledger", None)
    return ledger.why_blocked("api_football") if hasattr(ledger, "why_blocked") else None


def _newest_update(root, f, now):
    """The bookmakers' newest own update time, so an unchanged answer is not taken for a new price."""
    import v62_prices as P
    return max((r["provider_update"] for r in P.for_fixture(root, f, now)["lists"] if r["provider_update"]), default=None)


def _note(root, f, at, outcome, provider_update=None):
    """Keep the last price request of a named match, so a failed or repeated one can be seen."""
    from zz_agent_tools import write
    old = attempt(root, f["fixture_id"]) or {}
    if outcome.startswith("not_asked") and old.get("outcome") == outcome and _utc(at) - _utc(old["at"]) < QUIET:
        return
    write(_attempt_path(root, f["fixture_id"]), {
        "fixture_id": str(f["fixture_id"]), "at": _utc(at).isoformat(), "outcome": outcome,
        "provider_update": provider_update.isoformat() if provider_update else None})


def prepare(root, now, api, log=None):
    """Prices and match evidence of a named pair, before the cycle's other requests.

    Same client, ledger and stored parts as every other match. Prices: hourly, then nearly every
    cycle from ``LATE`` before kickoff. Evidence: one match per cycle, only what is missing or old."""
    import v47_pro_five as V
    import v50_big_games as v50
    import v51_sources as S
    from zz_agent_tools import BIG_FIVE_DIR, DIR, UNOFFICIAL_DIR
    from pathlib import Path
    now = V.utc(now)
    record = getattr(api, "receipt_clock", None)
    report, before = {"named": 0, "prices": 0, "evidence": 0}, getattr(api, "priority", False)
    try:
        api.priority = True
        saved = Path(root) / DIR
        for day, name in [(d, name) for d in days_ahead(now) for name in (BIG_FIVE_DIR, UNOFFICIAL_DIR)]:     # the official pair first
            found = extra(day) if name == UNOFFICIAL_DIR else None
            if not (found or name == BIG_FIVE_DIR and pair(day)) or (saved / name / "decisions" / (day + ".json")).exists():
                continue
            soon = bool(found) or early(day)
            start = first_kickoff(root, day, found) if soon else None
            if start and start - now <= DEADLINE:
                continue                  # the pair is closed: nothing for its later match can count either
            games = [f for f in fixtures(root, now, day, *_other(found)) if V.utc(f["kickoff_utc"]) - now > DEADLINE]
            report["named"] += len(games)
            for f in games:
                last, failed = _last_request(root, f["fixture_id"])
                due = V.utc(f["kickoff_utc"]) if not soon else lock_opens(day, min(V.utc(g["kickoff_utc"]) for g in games), found)
                wait = _price_wait(due, now, failed)
                if last is not None and now - last < wait:
                    continue
                if not api.ready:
                    _note(root, f, now, "not_asked: " + (_blocked(api) or "the data provider is paused"))
                    continue
                before_prices, calls = _newest_update(root, f, now), getattr(api, "calls", None)
                got = bool(S.refresh_odds(root, api, f, now))
                report["prices"] += got
                seen = S.receipt_time(api, now) if record else now
                after = _newest_update(root, f, seen)
                if got or calls != getattr(api, "calls", None):
                    _note(root, f, seen, "no_usable_answer" if not got else "new_prices" if after != before_prices
                          else "same_prices_again", provider_update=after)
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
