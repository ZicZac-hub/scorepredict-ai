"""Named pairs: until 29 Dec 2026 the owner could name the official one, since then V65 does and the owner's is unofficial.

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

From 30 Dec 2026 only V65 chooses the official pair (owner, 28 Dec: "if i give any game it will be unofficial for
official choose by v65 auto"). It names it 30 to 54 hours ahead (``v65_early``), it locks the same way and needs the
ordinary 5%. **Matches the owner gives go into ``EXTRAS``**: the unofficial pair, locked and graded apart. An entry in
``PAIRS`` for such a day is read as unofficial too, and can never replace V65's choice.

Owner, 29 Dec 2026: "Unofficial pick also should give same time research and priority as official one". A day may hold
two unofficial pairs (``EXTRAS`` and ``EXTRAS_2``). Each has its own record, and each gets what the official pair gets:
prices and evidence in the same turns, the agents' reviews before the lock, the watch at the lock and comparison
prices after it. None of them can take the official pair's place or change its scores.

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
    # The app's own preview for the day as shown to the owner, approved at 11:54 Sydney on 27 Dec. Both start at midnight.
    "2026-12-28": {
        "asked": "2026-12-27T00:54:00+00:00",
        "games": (
            {"home_team_id": "988", "away_team_id": "1191", "home_team": "Club Africain", "away_team": "CS Hammam-Lif"},
            {"home_team_id": "983", "away_team_id": "984", "home_team": "CS Sfaxien", "away_team": "ES Metlaoui"},
        ),
    },
    # The app's own preview for the day as shown to the owner, approved at 16:31 Sydney on 28 Dec. Both start at 02:00 on
    # the 29th, so it locks from midnight. V65's first official pair.
    "2026-12-29": {
        "asked": "2026-12-28T05:31:00+00:00",
        "games": (
            {"home_team_id": "1574", "away_team_id": "13819", "home_team": "El Gouna FC", "away_team": "Ghazl El Mehalla"},
            {"home_team_id": "1575", "away_team_id": "15731", "home_team": "El Mokawloon", "away_team": "Abu Qair Semad"},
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
    # Named by the owner at 16:03 Sydney on 26 Dec. Both start at 02:00 on the 27th, so it locks from midnight.
    "2026-12-27": {
        "asked": "2026-12-26T05:03:00+00:00",
        "games": (
            {"home_team_id": "45", "away_team_id": "746", "home_team": "Everton", "away_team": "Sunderland"},
            {"home_team_id": "36", "away_team_id": "51", "home_team": "Fulham", "away_team": "Brighton"},
        ),
    },
    # Named by the owner at 20:11 Sydney on 27 Dec. Kickoffs at 01:00 and 06:00 on the 28th, so it locks from midnight.
    "2026-12-28": {
        "asked": "2026-12-27T09:11:00+00:00",
        "games": (
            {"home_team_id": "1346", "away_team_id": "49", "home_team": "Coventry", "away_team": "Chelsea"},
            {"home_team_id": "52", "away_team_id": "42", "home_team": "Crystal Palace", "away_team": "Arsenal"},
        ),
    },
    # Named by the owner at 15:51 Sydney on 28 Dec. Both start at 02:00 on the 29th, so it locks from midnight. V65's first day.
    "2026-12-29": {
        "asked": "2026-12-28T04:51:00+00:00",
        "games": (
            {"home_team_id": "1371", "away_team_id": "1366", "home_team": "Carlisle", "away_team": "Hartlepool"},
            {"home_team_id": "1835", "away_team_id": "1341", "home_team": "Sutton Utd", "away_team": "Southend"},
        ),
    },
    # Named by the owner at 16:13 Sydney on 29 Dec, to be researched like the official pair.
    # Kickoffs at 00:00 and 05:00 on the 30th, so it locks from 23:00. Masr v Smouha is in V65's official pair too.
    "2026-12-30": {
        "asked": "2026-12-29T05:13:00+00:00",
        "games": (
            {"home_team_id": "924", "away_team_id": "928", "home_team": "ASM Oran", "away_team": "WA Tlemcen"},
            {"home_team_id": "7520", "away_team_id": "1044", "home_team": "Masr", "away_team": "Smouha SC"},
        ),
    },
    # Named by the owner at 18:08 Sydney on 31 Dec, with the official pair's priority. Kickoffs at 02:10 and 04:00 on the
    # 1st, so it locks from midnight.
    "2027-01-01": {
        "asked": "2026-12-31T07:08:00+00:00",
        "games": (
            {"home_team_id": "10509", "away_team_id": "2945", "home_team": "Al Kholood", "away_team": "Al-Hazm"},
            {"home_team_id": "2938", "away_team_id": "2936", "home_team": "Al-Ittihad FC", "away_team": "Al Taawon"},
        ),
    },
    # Named by the owner at 23:19 Sydney on 1 Jan, with the official pair's priority. Kickoffs at 02:00 and 07:00 on the
    # 2nd, so it locks from midnight.
    "2027-01-02": {
        "asked": "2027-01-01T12:19:00+00:00",
        "games": (
            {"home_team_id": "54", "away_team_id": "1355", "home_team": "Birmingham", "away_team": "Portsmouth"},
            {"home_team_id": "63", "away_team_id": "45", "home_team": "Leeds", "away_team": "Everton"},
        ),
    },
}
# One more pair of his on a day that already has one. Same rules, separate record (``unofficial_pairs_2``).
EXTRAS_2 = {
    # Named by the owner at 16:22 Sydney on 29 Dec, beside the pair above. Both start at 06:30 on the 30th: it locks from midnight.
    "2026-12-30": {
        "asked": "2026-12-29T05:22:00+00:00",
        "games": (
            {"home_team_id": "64", "away_team_id": "63", "home_team": "Hull City", "away_team": "Leeds"},
            {"home_team_id": "47", "away_team_id": "51", "home_team": "Tottenham", "away_team": "Brighton"},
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
EVIDENCE = "owner_evidence_attempts"     # data/v47_pro_five/<this>/<fixture>.json: each part's last request
RETRY_FIRST, RETRY_MAX = timedelta(minutes=10), timedelta(hours=3)     # a part without an answer: 10, 20, 40 ... minutes
ROUND = timedelta(hours=3)               # team histories and the rest are looked at this often in any case


def _utc(value):
    d = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return d.astimezone(timezone.utc)


def sydney_day(value):
    from zoneinfo import ZoneInfo
    return _utc(value).astimezone(ZoneInfo("Australia/Sydney")).date().isoformat()


def days_ahead(now):
    """Every Sydney day from now to ``AHEAD``: up to three, and the middle one must not be lost."""
    return sorted({sydney_day(_utc(now) + timedelta(hours=h)) for h in range(0, int(AHEAD.total_seconds()//3600) + 1, 6)})


def v65_chooses(day):
    """True from the first day whose official pair only V65 chooses (owner, 28 Dec 2026)."""
    import v65_early
    return str(day) >= v65_early.FIRST


def pair(day):
    """The day's named official pair: V65's own (``v65_early``), and before 30 Dec 2026 the owner's."""
    if not v65_chooses(day):
        return PAIRS.get(str(day))
    import v65_early
    return v65_early.nomination(day)


def by(day):
    """"owner", "V65" or None: who named the day's two matches."""
    found = pair(day)
    return found and found.get("by", "owner")


def floor(day):
    """The least chance of five lines a named pair needs. The owner's choice needed none, V65's the ordinary 5%."""
    return .05 if by(day) == "V65" else 0.


def extra(day, track="unofficial"):
    """The unofficial pair: the matches the owner gave for this day. From 30 Dec 2026 that is every pair of his,
    wherever it was written down; of two for one day the later one counts. ``track``: "unofficial_2" is his second one."""
    day = str(day)
    if track == "unofficial_2":
        return EXTRAS_2.get(day)
    given = [EXTRAS.get(day)] + ([PAIRS.get(day)] if day in PAIRS and v65_chooses(day) else [])
    return max((g for g in given if g), key=lambda g: g.get("asked", ""), default=None)


def extras(day):
    """[(track, pair)] of every unofficial pair of this day."""
    from zz_agent_tools import OWN_TRACKS
    return [(track, found) for track in OWN_TRACKS if (found := extra(day, track))]


def locking(day):
    """[(track, pair)] of everything that locks at midnight: the official pair (its pair is None here), then the owner's."""
    return [*([("official", None)] if early(day) else []), *extras(day)]


def extra_days():
    """Every day with a first unofficial pair, in order. V64's own test follows only that one."""
    return sorted({*EXTRAS, *(d for d in PAIRS if v65_chooses(d))})


def own_days():
    """Every day with any unofficial pair, in order."""
    return sorted({*extra_days(), *EXTRAS_2})


def _other(found):
    """The extra argument that asks for an unofficial pair. Nothing for the official one."""
    return (found,) if found else ()


def record(day):
    """What a decision stores about the owner's choice, in plain JSON types."""
    found = pair(day)                        # the fixture number is in the sealed nomination that ``nomination`` names
    return found and {"version": VERSION, "asked": found["asked"], "games": [{k: v for k, v in g.items() if k != "fixture_id"} for g in found["games"]],
                      **{k: found[k] for k in ("by", "nomination") if k in found}}


def _is(game, fixture):
    """The same two teams in the same order, and the very fixture V65 named when it named one.

    The owner names teams, so his pairs hold no fixture number. V65 names a listed fixture: another number for the
    same teams is another entry of the provider (a second leg, a replay, a corrected entry), never a silent substitute."""
    return _numbered(game, fixture) and _teams(game, fixture)


def _numbered(game, fixture):
    return game.get("fixture_id") is None or str(fixture.get("fixture_id")) == str(game["fixture_id"])


def _teams(game, fixture):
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
            if any(_teams(other, f) and sydney_day(f["kickoff_utc"]) == str(day) for f in everything):
                why = ("swapped", f"{name} is listed with home and away the other way round")
            elif any(_teams(game, f) and not _numbered(game, f) and sydney_day(f["kickoff_utc"]) == str(day) for f in (*games, *everything)):
                why = ("renumbered", f"{name} is listed under another fixture number than the one V65 named")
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


def next_retry(root, now, day, fixture_id, found=None):
    """(time of the next price request, None) or (None, why there is none). Given in UTC; the live
    loop's own cycle and GitHub's delays come on top."""
    first = first_kickoff(root, day, *_other(found))
    if first is None:
        return None, "a named match is missing from the fixture list"
    if first - _utc(now) <= DEADLINE:
        return None, "too close to the deadline for new prices to count"
    last, failed = _last_request(root, fixture_id)
    if last is None:
        return _utc(now), None
    due = lock_opens(day, first, found) if found or early(day) else first
    return max(_utc(now), last + _price_wait(due, _utc(now), failed)), None


def readiness(root, now, day, found=None):
    """What still stands between a named pair and its lock, in plain words. Reads stored files only. ``found``: an unofficial pair.

    The prices are judged by ``v62_prices.evaluate``, the lock's own check, so this can never say
    ready where the lock would refuse. Until 23 Dec 2026 it counted every stored list, and then, until
    V62, only the provider's age: lists received 91 minutes ago still looked fine here."""
    import v62_prices as P
    now = _utc(now)
    rows = []
    for game, f, why in resolve(root, now, day, *_other(found)):
        name = f"{game['home_team']} v {game['away_team']}"
        row = {"match": name, "found": why is None or why[0] not in ("missing", "moved", "swapped"), "usable": 0,
               "price_minutes": None, "good_until": None}
        if f is None:
            rows.append({**row, "state": why[0], "text": why[1]})
            continue
        fid = str(f["fixture_id"])
        ev = P.for_fixture(root, f, now)
        seen = P.view(ev)
        last, (again, none) = attempt(root, fid) or {}, next_retry(root, now, day, fid, *_other(found))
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
    """True for a match of any named pair: the fixture lists keep it whatever its league."""
    try:
        own = extras(sydney_day(fixture["kickoff_utc"]))
    except (KeyError, TypeError, ValueError):
        return False
    return matches(fixture) or any(matches(fixture, found=found) for _, found in own)


def missing(fixtures, now, date):
    """True when a match named for a day that touches this UTC date is not in its fixture list.

    A named match may fall on the UTC date before its Sydney day, so a day's list is only short
    when neither date of the pair holds the match; ``fixtures`` are the rows of all known lists."""
    now = _utc(now)
    for day, found in (*PAIRS.items(), *EXTRAS.items(), *EXTRAS_2.items()):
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


def asked(root, fixture_id):
    """What the collector noted about this match's last evidence requests, or None."""
    from pathlib import Path
    from zz_agent_tools import read
    return read(Path(root) / "v47_pro_five" / EVIDENCE / f"{fixture_id}.json")


def evidence_due(root, f, now):
    """{part: when it was due} for everything this match needs now.

    A part that keeps coming back without an answer waits longer each time, at most ``RETRY_MAX``, so an
    endpoint the provider does not serve for a league cannot hold the turn of the other match."""
    import v51_sources as S
    now, fid, lead = _utc(now), str(f["fixture_id"]), _utc(f["kickoff_utc"]) - _utc(now)
    notes = (asked(root, fid) or {}).get("parts") or {}
    every = {"injuries": S.INJURY_REFRESH_LATE if lead <= timedelta(hours=3) else S.INJURY_REFRESH,
             "players": S.PLAYER_REFRESH, "prediction": S.PREDICTION_REFRESH}
    if timedelta(0) < lead <= S.LINEUP_FROM:
        every["lineups"] = S.LINEUP_RETRY
    out = {}
    for part, gap in every.items():
        have, note = S.latest_part(root, fid, part, now), notes.get(part) or {}
        if part == "lineups" and have and have.get("teams"):
            continue                      # both elevens are stored
        due = _utc(have["seen_at_utc"]) + gap if have else _utc(f["kickoff_utc"]) - AHEAD
        if note.get("failures"):
            due = max(due, _utc(note["at"]) + min(RETRY_FIRST * 2**(int(note["failures"]) - 1), RETRY_MAX))
        if due <= now:
            out[part] = due
    last = (notes.get("history") or {}).get("at")
    due = _utc(last) + ROUND if last else _utc(f["kickoff_utc"]) - AHEAD
    if due <= now:
        out["history"] = due
    return out


def next_evidence(root, games, now):
    """(match, its due parts) whose turn it is, or None: the longest without a turn, then the most overdue."""
    epoch = datetime(2000, 1, 1, tzinfo=timezone.utc)
    rows = []
    for f in games:
        due = evidence_due(root, f, now)
        if due:
            last = (asked(root, f["fixture_id"]) or {}).get("at")
            rows.append((_utc(last) if last else epoch, min(due.values()), _utc(f["kickoff_utc"]), str(f["fixture_id"]), f, due))
    return min(rows, key=lambda r: r[:4])[4:] if rows else None


def _collected(root, f, now, due, got, sent):
    """Note one turn. ``sent``: did a request really go out? Without one nothing counts as failed."""
    from pathlib import Path
    from zz_agent_tools import write
    old = asked(root, f["fixture_id"]) or {}
    parts, saved = dict(old.get("parts") or {}), set(got["new_parts"])
    for part in due:
        before = parts.get(part) or {}
        if part in saved or part == "history":
            parts[part] = {"at": _utc(now).isoformat(), "outcome": "answered", "failures": 0}
        elif sent:
            parts[part] = {"at": _utc(now).isoformat(), "outcome": "no_usable_answer", "failures": int(before.get("failures") or 0) + 1}
        else:
            parts[part] = {**before, "at": _utc(now).isoformat(), "outcome": "not_asked", "failures": max(1, int(before.get("failures") or 0))}
    write(Path(root) / "v47_pro_five" / EVIDENCE / f"{f['fixture_id']}.json",
          {"fixture_id": str(f["fixture_id"]), "at": _utc(now).isoformat(), "turns": int(old.get("turns") or 0) + 1, "parts": parts})


AFTER_ODDS = timedelta(minutes=30)       # after the lock: a comparison price at most this often
AFTER_FROM = timedelta(minutes=90)       # and only this close to kickoff
AFTER_CALLS = 3                          # requests a cycle, never from the reserve


def after_lock(root, now, api, games, log=None):
    """Line-ups and prices of a pair that is already locked, only to compare later (``v63_study``).

    They are stored with their own receipt time. No reader of the lock can see them: every one asks for
    what was received by its cutoff. Ordinary requests: they stop where the reserve begins."""
    import v47_pro_five as V
    import v50_big_games as v50
    import v51_sources as S
    from pathlib import Path
    out, start = {"lineups": 0, "prices": 0}, getattr(api, "calls", 0)
    for f in games:
        left = V.utc(f["kickoff_utc"]) - S.receipt_time(api, now)
        if not timedelta(0) < left <= AFTER_FROM:
            continue
        for what in ("lineups", "prices"):
            if not api.ready or getattr(api, "calls", 0) - start >= AFTER_CALLS:
                return out
            if what == "lineups":
                got = S.capture_lineups(root, f, now, api=api, log=log, with_goal=False, league_id=v50.league_id(f),
                                        captured_by="v63_after_lock")
                out[what] += got["checks"]
            else:
                last = V._last_capture(Path(root) / V.OUT_NAME, f["fixture_id"])
                if last is None or V.utc(now) - last >= AFTER_ODDS:
                    out[what] += bool(S.refresh_odds(root, api, f, now))
    return out


def prepare(root, now, api, log=None):
    """Prices and match evidence of every named pair, before the cycle's other requests.

    Same client, ledger and stored parts as every other match. Prices: hourly, then nearly every
    cycle from ``LATE`` before the lock. Evidence: one match of each pair per cycle, in turns, only what is due.
    The official pair and the owner's own pairs get the same requests: first the prices of all of them, the soonest
    lock first and the official pair first at the same time, then one evidence turn for each.

    Until 26 Dec 2026 the match with fewer stored parts always came first, and on a tie the first one.
    A match in a league without player statistics never catches up, so it could keep every turn.
    Until 29 Dec 2026 an unofficial pair waited for the official one's evidence and got no comparison after its lock."""
    import v47_pro_five as V
    import v50_big_games as v50
    import v51_sources as S
    from zz_agent_tools import DIR, TRACKS
    from pathlib import Path
    now = V.utc(now)
    record = getattr(api, "receipt_clock", None)
    report, before = {"named": 0, "prices": 0, "evidence": 0}, getattr(api, "priority", False)
    try:
        api.priority = True
        saved, locked, waiting = Path(root) / DIR, [], []
        for day in days_ahead(now):
            for place, (track, found) in enumerate([*([("official", None)] if pair(day) else []), *extras(day)]):
                if (saved / TRACKS[track] / "decisions" / (day + ".json")).exists():
                    locked.append((day, found))
                    continue
                soon = bool(found) or early(day)
                start = first_kickoff(root, day, *_other(found)) if soon else None
                if start and start - now <= DEADLINE:
                    continue                  # the pair is closed: nothing for its later match can count either
                games = [f for f in fixtures(root, now, day, *_other(found)) if V.utc(f["kickoff_utc"]) - now > DEADLINE]
                report["named"] += len(games)
                if games:
                    opens = lock_opens(day, min(V.utc(g["kickoff_utc"]) for g in games), found) if soon else min(V.utc(g["kickoff_utc"]) for g in games)
                    waiting.append((opens, day, place, found, soon, start, games))
        waiting.sort(key=lambda w: w[:3])
        for opens, day, _, found, soon, _, games in waiting:
            for f in games:
                last, failed = _last_request(root, f["fixture_id"])
                due = opens if soon else V.utc(f["kickoff_utc"])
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
        # One match of each pair per cycle, in turns. The reserve is for prices, locks and results: evidence may use
        # it only while nothing is stored for the match yet or its lock is near.
        for _, day, _, found, soon, start, games in waiting:
            turn = next_evidence(root, games, now)
            if turn:
                f, due = turn
                opens = lock_opens(day, start, found) if soon else V.utc(f["kickoff_utc"])
                api.priority = opens - now <= LATE or not asked(root, f["fixture_id"])
                if api.ready:
                    calls = getattr(api, "calls", None)
                    got = S.collect_leg(root, f, now, api=api, job="live", league_id=v50.league_id(f),
                                        **({"log": log} if log is not None else {}))
                    _collected(root, f, S.receipt_time(api, now), due, got, calls is None or api.calls > calls)
                    report["evidence"] += got["new_lists"] + len(got["new_parts"])
                api.priority = True
        # Pairs that are locked already, last of all: a comparison never touches the reserve.
        api.priority = before
        for day, found in locked:
            try:
                later = after_lock(root, now, api, fixtures(root, now, day, *_other(found)), log)
            except Exception as exc:  # noqa: BLE001  the next pair must still get its turn
                later = {"error": type(exc).__name__}
            if any(later.values()):
                old = report.get("after_lock", {})
                report["after_lock"] = {k: old[k] + v if isinstance(old.get(k), int) and isinstance(v, int) else v for k, v in {**old, **later}.items()} if old else later
    finally:
        api.priority = before
    return report
