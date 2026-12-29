"""The few provider requests V67 makes itself, and the backup when the shared collector stands still.

The shared archive comes first: raw fixture lists, results, prices, line-ups and absences that the project already pays for.
V67 asks API-Football only for what its own open pair needs around its lock and its research moments, and for whole-date
fixture lists or prices when the shared ones are old. So it goes on working when every older worker is off.

Limits, all of them checked before each request: ``PER_DAY`` requests a UTC day, the account's reserve for the official pick,
and the share of the account's day that is already used. No answer goes into the shared archive: the official engine must never
see a price that V67 asked for. No key: nothing is asked, and the report says so.
"""
from types import SimpleNamespace

import v66_data as raw
import v67_config as C
import v67_market as K
import v67_select as S

PER_DAY, PER_PASS, BULK = 90, 12, 40
PASS_USED = "V67's requests for this pass are used"      # the next pass goes on: nothing is given up for it
PAGE = 10                                    # matches on a full page of the provider's price answers
PAIR_SHARE, BACKGROUND_SHARE = .85, .6       # of the account's daily allowance
NEAR_FEED, FAR_FEED = C.timedelta(hours=4), C.timedelta(hours=16)      # the shared collector refreshes after 2 and 12 hours
BEFORE_LOCK = C.timedelta(minutes=24)     # one answer in this span is new enough for the moment it is for
FRESH, RETRY = C.timedelta(minutes=25), C.timedelta(minutes=8)
ABSENCES_AGAIN = C.timedelta(hours=3)
LINEUPS_FROM = C.timedelta(minutes=75)
FEW = 8                                      # matches with a price answer below which the shared collector counts as absent


class Client:
    """Counted requests. ``request``: ``api_football._request`` or a test's own."""

    def __init__(self, root, now, env, request=None):
        self.root, self.now, self.key = root, C.utc(now), env.get("API_FOOTBALL_KEY") or ""
        if request is None:
            from api_football import _request as request
        self.request, self.sent, self.status, self.faults = request, 0, None, []
        self.path = C.folder(root) / "usage" / f"{self.now.date().isoformat()}.json"
        self.used = C.read(self.path) or {"day": self.now.date().isoformat(), "sent": 0, "by": {}}

    def account(self):
        if self.status is None:
            from v51_sources import account_status
            self.status = account_status(SimpleNamespace(key=self.key, request=self.request)) or {} if self.key else {}
        return self.status

    def why_not(self, background=False):
        """Why no request may be sent now, or None."""
        if not self.key:
            return "no provider key"
        if self.used["sent"] >= PER_DAY:
            return "V67's requests for today are used"
        if background and self.used["sent"] >= PER_DAY - KEEP_FOR_PAIR:
            return "the rest of V67's requests for today is kept for its pair"
        if self.sent >= PER_PASS:
            return PASS_USED
        from zz_agent_tools import priority_room
        status, room = self.account(), priority_room(self.account(), self.sent)
        if status.get("error") or not status.get("active") or room is None:
            return "the account's state is not known"
        share = BACKGROUND_SHARE if background else PAIR_SHARE
        if room <= 0 or float(status["used_today"]) + self.sent >= share*float(status["limit_day"]):
            return "the rest of the account's day is kept for official work"
        return None

    def get(self, endpoint, params, what, background=False):
        """(rows, received) of a fresh answer, or (None, None). An old cached answer is never passed off as a new one."""
        if self.why_not(background):
            return None, None
        self.sent, self.used["sent"] = self.sent + 1, self.used["sent"] + 1
        self.used["by"][what] = self.used["by"].get(what, 0) + 1
        C.write(self.path, self.used)
        try:
            got = self.request(self.key, endpoint, params, with_metadata=True, max_cache_age_seconds=0)
            meta = got["metadata"]
            if meta.get("stale") or not isinstance(got["data"], list):
                self.faults.append(f"{what}: no fresh answer")
                return None, None
            return got["data"], C.utc(meta.get("retrieved_at_utc") or meta["fetched_at_utc"])
        except Exception as exc:  # noqa: BLE001  a provider fault is written down and never stops the pass
            self.faults.append(f"{what}: {type(exc).__name__}")
            return None, None


# ------------------------------------------------------------------ whole dates

def feed_due(root, now):
    """The UTC dates whose newest stored fixture list is too old, the most urgent first."""
    newest = {date: at for at, date, _ in S.feeds(root, now)}
    dates = [(now.date() + C.timedelta(days=n)).isoformat() for n in range(-1, C.AHEAD + 2)]
    age = lambda d: now - newest[d] if d in newest else C.timedelta(days=99)                               # noqa: E731
    return sorted((d for i, d in enumerate(dates) if age(d) > (NEAR_FEED if i < 3 else FAR_FEED)), key=lambda d: (-age(d), d))


def feed(client, dates):
    """Store the fixture list of each date in the shared collector's own form. An empty answer is not stored."""
    from v47_worldwide import _compact
    from v51_sources import compact_fixture
    done = []
    for date in dates[:4]:
        data, at = client.get("/fixtures", {"date": date}, "fixture lists", background=len(dates) < 8)
        rows = []
        for item in data or ():
            try:
                row = _compact(item)
                if str(C.utc(row["kickoff_utc"]).date()) != date:
                    continue
                if row["status"] in raw.FINAL:
                    g = compact_fixture(item)
                    if not g:
                        continue
                    row["regulation_score"] = {"home": g[4], "away": g[5]}
                raw.fixture(row, at)
                rows.append(row)
            except raw.BAD:
                continue
        if rows:
            C.write(C.folder(client.root) / "fixtures" / f"{date}-{at.strftime('%Y%m%dT%H%M%S%f')}.json", {"date": date, "fetched_at_utc": at.isoformat(), "provider": "API-Football", "fixtures": rows}, once=True)
            done.append(date)
    return done


# ------------------------------------------------------------------ prices

def keep_prices(root, fixture, data, at):
    from v47_pro_five import _save_quotes
    out = C.folder(root) / "bookmakers"
    return _save_quotes(out, fixture, data, at, at.isoformat(), "v67", {"fixture": int(fixture["fixture_id"])})


def pair_prices(client, fixture):
    data, at = client.get("/odds", {"fixture": int(fixture["fixture_id"])}, "prices")
    return bool(data) and bool(keep_prices(client.root, fixture, data, at))


# Expired prices of a whole day are asked for again before V67 compares its matches: once for the naming, once for the
# register of all matches, and for the few matches of an automatic slot. ``zz-pairs`` waits for the first of these.
PURPOSES = {"naming": BULK, "register": 24, "automatic": 16}         # requests a day and purpose
KEEP_FOR_PAIR = 26                           # of V67's own daily requests: never used for anything but the open pair
ONE_BY_ONE, SLOT = 8, 8                      # up to so many matches are asked for one by one, more by whole pages
ASK_AGAIN = C.timedelta(minutes=60)          # the same match for the same purpose
ATTEMPTS = 6                                 # outcomes kept for each match
BLOCKED = C.timedelta(minutes=10)            # how long "no request possible" is believed


def note_path(root, day, purpose):
    return C.folder(root) / "usage" / f"{day}-{purpose}-prices.json"


def note(root, day, purpose):
    return C.read(note_path(root, day, purpose)) or {"day": str(day), "purpose": purpose, "asked": {}, "pages": {}, "requests": 0, "saved": 0, "since": None, "blocked": None, "blocked_at": None}


def tried(state, fid, now, what):
    """Write down what came of asking for one match again, also when nothing came."""
    rows = state.setdefault("attempts", {}).setdefault(str(fid), [])
    rows.append({"at": C.utc(now).isoformat(), "result": what})
    del rows[:-ATTEMPTS]


def wanted(root, now, day, purpose, matches=None):
    """The matches whose prices should be asked for again: every one whose prices ran out, and when next to nothing is priced
    also those that never had any. None twice within an hour."""
    table, done = S.price_table(root, now, day), note(root, day, purpose)["asked"]
    some = table["expired"] + (table["none"] if len(table["fresh"]) + len(table["expired"]) < FEW else [])
    if matches is not None:
        some = [f for f in table["expired"] + table["none"] if f["id"] in matches]
    return [f for f in sorted(some, key=lambda f: (f["ko"], f["id"])) if str(f["id"]) not in done or now - C.utc(done[str(f["id"])]) >= ASK_AGAIN]


def waiting(root, now, day):
    """How many expired matches the naming should still wait for. Zero when they were all asked for, when no request is
    possible, or when it has waited long enough. The first call notes the time, so the wait always ends."""
    if now >= C.midnight(day) - C.timedelta(minutes=30):
        return 0
    state = note(root, day, "naming")
    if state["blocked_at"] and now - C.utc(state["blocked_at"]) < BLOCKED or state["requests"] >= PURPOSES["naming"]:
        return 0
    if state["since"] and now - C.utc(state["since"]) >= C.REFRESH_WAIT:
        return 0
    n = len(wanted(root, now, day, "naming"))
    if n and not state["since"]:
        C.write(note_path(root, day, "naming"), {**state, "since": now.isoformat()})
    return n


def refresh(client, day, purpose, matches=None):
    """Ask for the wanted matches of one day, one by one or by whole pages of a date. Never more than the limits allow."""
    now, state, asked, saved = client.now, note(client.root, day, purpose), 0, 0
    todo = wanted(client.root, now, day, purpose, matches)
    if not todo or state["requests"] >= PURPOSES[purpose]:
        return {"wanted": len(todo), "asked": 0, "saved": 0}

    def ask(params):
        nonlocal asked
        if state["requests"] >= PURPOSES[purpose]:
            return None, None
        why = client.why_not(background=True)
        if why != PASS_USED:
            state.update(blocked=why, blocked_at=why and now.isoformat())
        if why:
            return None, None
        data, at = client.get("/odds", params, purpose + " prices", background=True)
        asked, state["requests"] = asked + 1, state["requests"] + 1
        return data, at

    known = {str(f["id"]): S.wide(f) for f in S.open_matches(client.root, now, day)}
    if len(todo) <= ONE_BY_ONE:
        for f in todo:
            before = state["requests"]
            data, at = ask({"fixture": f["id"]})
            if state["requests"] == before:
                tried(state, f["id"], now, "not asked: " + str(client.why_not(background=True) or "V67's requests for this purpose are used"))
                break
            state["asked"][str(f["id"])] = (now if data is not None else now - ASK_AGAIN + BLOCKED).isoformat()      # a fault is tried again sooner
            kept = bool(data) and bool(keep_prices(client.root, known[str(f["id"])], data, at))
            saved += kept
            tried(state, f["id"], now, "new prices saved" if kept else "the provider gave no fresh answer" if data is None else "the provider lists no prices" if not data else "the answer held nothing newer or usable")
    else:
        count = {}
        for f in todo:
            count.setdefault(C.stamp(f["ko"]).date().isoformat(), []).append(str(f["id"]))
        got = set(state.get("page_saved") or ())
        for date in sorted(count, key=lambda d: (-len(count[d]), d)):
            page = state["pages"].get(date, 1)
            while page:
                before = state["requests"]
                data, at = ask({"date": date, "page": page})
                if state["requests"] == before or data is None:
                    break
                for item in data:
                    fid = str((item.get("fixture") or {}).get("id")) if isinstance(item, dict) else None
                    if fid in known and keep_prices(client.root, known[fid], [item], at):
                        saved += 1
                        got.add(fid)
                page = page + 1 if len(data) >= PAGE else 0
                state["pages"][date] = page
            state["page_saved"] = sorted(got)
            if page:
                for fid in count[date]:
                    if fid not in got:
                        tried(state, fid, now, f"page {page} of the date not answered yet: " + str(client.why_not(background=True) or "no fresh answer"))
                break                            # goes on with this page in the next pass
            state["pages"].pop(date, None)
            state["asked"].update({fid: now.isoformat() for fid in count[date]})
            for fid in count[date]:
                tried(state, fid, now, "new prices saved" if fid in got else "not in the provider's answer, or nothing newer")
            state["page_saved"] = []
    state["saved"] += saved
    C.write(note_path(client.root, day, purpose), state)
    return {"wanted": len(todo), "asked": asked, "saved": saved, **({"why_not": state["blocked"]} if state["blocked"] else {})}


def purposes(root, now):
    """[(day, purpose, matches or None)] whose prices are needed now."""
    out, today = [], C.sydney_day(now)
    for n in (0, 1, 2):
        day = C.later(today, n)
        if day < C.FIRST_DAY:
            continue
        named, start = S.nomination(root, day), C.opens(day)
        if start <= now < C.midnight(day) and not named and (S.prices_in(root, day, now) or now >= start + C.timedelta(minutes=90)):
            out.append((day, "naming", None))
        if n < 2 and not S.path_of(root, "combined", day).exists():
            at = S.register_opens(root, day, now)
            if at - C.timedelta(minutes=35) <= now < at:
                out.append((day, "register", None))
        if n < 2 and not S.decision(root, day) and (S.withdrawn(root, day) or not named and now >= C.midnight(day)):
            slot = S.slot_matches(root, now, day)
            if slot:
                out.append((day, "automatic", {f["id"] for f in slot[:SLOT]}))
    return out


# ------------------------------------------------------------------ line-ups and absences

def _age(root, part, fixture, now):
    import v67_players as P
    got = P._part(root, fixture, part, now)
    return None if got is None else now - got[0]


def keep_part(root, part, fixture, body, at):
    rec = {"fixture_id": str(fixture["fixture_id"]), "part": part, "seen_at_utc": at.isoformat(), "job": "live", **body}
    rec["record_sha256"] = raw.digest(rec)
    return C.write(C.folder(root) / part / str(fixture["fixture_id"]) / f"{part}_{at.strftime('%Y%m%dT%H%M%SZ')}.json", rec, once=True)


def absences(client, fixture):
    from v51_sources import parse_injuries
    data, at = client.get("/injuries", {"fixture": int(fixture["fixture_id"])}, "absences")
    if data is None:
        return False
    return keep_part(client.root, "injuries", fixture, {"teams": parse_injuries(data, fixture["home_team_id"], fixture["away_team_id"]), "rows": len(data)}, at)


def lineups(client, fixture):
    from v51_sources import parse_lineups
    data, at = client.get("/fixtures/lineups", {"fixture": int(fixture["fixture_id"])}, "line-ups")
    if data is None:
        return False
    return keep_part(client.root, "lineups", fixture, {"teams": parse_lineups(data, fixture["home_team_id"], fixture["away_team_id"]), "source": "api_football"}, at)


# ------------------------------------------------------------------ what the open pairs need now

def open_pairs(root, now):
    """[(day, the two fixtures, moments that need fresh data)] of today, tomorrow and the day after."""
    out, today = [], C.sydney_day(now)
    for n in (0, 1, 2):
        day = C.later(today, n)
        rec = S.decision(root, day)
        named = None if rec or S.withdrawn(root, day) else S.nomination(root, day)
        fixtures = rec["fixtures"] if rec else named["pair"] if named else None
        if not fixtures or now >= S.first_kickoff(fixtures):
            continue
        first = S.first_kickoff(fixtures)
        moments = [first - C.timedelta(minutes=m) for m in C.STAGES.values()]
        if named:                                      # not locked yet: from shortly before the lock opens until it is made
            opens = S.lock_opens(day, first)
            moments.append(opens if now < opens else min(now + C.timedelta(minutes=1), first - C.LAST_LOCK))
        out.append((day, fixtures, sorted(moments)))
    return out


def pair_needs(root, now):
    """[(fixture, what)] due now, the nearest moment first."""
    out = []
    for day, fixtures, moments in open_pairs(root, now):
        near = next((m for m in moments if m - BEFORE_LOCK <= now < m), None)
        asked = S.path_of(root, "comparisons", day, "recheck").exists()          # zz-critic's one question before the lock
        first = S.first_kickoff(fixtures)
        for f in fixtures:
            what = []
            if near:
                last = K.received(root, f["fixture_id"], now)
                if last is None or near - last > FRESH:
                    what.append("prices")
            age = _age(root, "injuries", f, now)
            if near and (age is None or age > ABSENCES_AGAIN) or asked and age is None:
                what.append("absences")
            if first - LINEUPS_FROM <= now < first - C.timedelta(minutes=25):
                import v67_players as P
                age = _age(root, "lineups", f, now)
                if P.published(root, f, now)[0] is None and (age is None or age > RETRY):
                    what.append("line-ups")
            out += [(near or first, f, w) for w in what]
    return [(f, w) for _, f, w in sorted(out, key=lambda x: (x[0], x[2] != "prices"))]


def collect(root, now, env, request=None):
    """One pass of requests. Returns what was asked, what came and why nothing was."""
    client = Client(root, now, env, request)
    needs, dates = pair_needs(root, client.now), feed_due(root, client.now)
    days = purposes(root, client.now)
    out = {"pair": {}, "fixture_lists": [], "day_prices": {}, "due": {"pair": len(needs), "fixture_lists": len(dates), "days": [f"{d} {p}" for d, p, _ in days]}}
    if needs or dates or days:
        if not client.key:
            for day, purpose, _ in days:            # the naming must not wait for an answer that cannot come
                C.write(note_path(root, day, purpose), {**note(root, day, purpose), "blocked": "no provider key", "blocked_at": client.now.isoformat()})
            return {**out, "why_not": "no provider key", "sent": 0, "sent_today": client.used["sent"], "faults": []}
        for f, what in needs:
            got = {"prices": pair_prices, "absences": absences, "line-ups": lineups}[what](client, f)
            out["pair"].setdefault(f"{f['home_team']} v {f['away_team']}", []).append(what if got else f"no {what}")
        out["fixture_lists"] = feed(client, dates)
        for day, purpose, matches in days:
            out["day_prices"][f"{day} {purpose}"] = refresh(client, day, purpose, matches)
        out["why_not"] = client.why_not()
    account = client.status or {}
    return {**out, "sent": client.sent, "sent_today": client.used["sent"], "faults": client.faults, "account": {k: account.get(k) for k in ("used_today", "limit_day")} if account else None}
