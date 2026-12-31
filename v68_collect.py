"""The few provider requests V68 makes itself: fresh prices for the whole day right before its lock, and what its own pair needs.

The shared archive and V67's answers come first (``v68_view``). V68 asks API-Football only for what is too old at its own lock:
one sweep over the day's price pages, then prices, absences and line-ups of its two matches before each later moment. The pairs that
V65 and the owner named (``v68_pairs``) get the same looks, and fresh prices while V68's five for them waits for some. Every answer lies in ``data/v68``, so no other engine sees a price that V68 asked for.

Checked before each request: ``PER_DAY`` a UTC day, the account's reserve for the official pick, and the share of the account's
day that is already used. Order of the account's day: official locks, results, line-ups, V68, research. No key: nothing is asked.
"""
from types import SimpleNamespace

import v66_data as raw
import v67_market as market
import v67_select as S67
from v68_view import View
import v68_config as C
import v68_pairs as L
import v68_select as S

PER_DAY, PER_PASS, SWEEP = 240, 90, 80       # requests a UTC day, a pass, and for one look at the whole day
SHARE = {"pair": .85, "sweep": .6}           # of the account's daily allowance: above it the rest belongs to official work
PAGE = 10                                    # matches on a full page of price answers
BEFORE = C.timedelta(minutes=14)             # the sweep starts so long before a lock
OLD = C.timedelta(minutes=55)                # a receipt older than this at the lock is asked for again
FRESH = C.timedelta(minutes=20)              # one answer this young is new enough for a moment of the pair
ABSENCES_AGAIN = C.timedelta(hours=3)
PRICES_AGAIN = C.timedelta(minutes=40)       # a named pair whose bookmakers are too old is looked at again after this
LINEUPS_FROM, LINEUPS_AGAIN = C.timedelta(minutes=130), C.timedelta(minutes=9)


class Client:
    """Counted requests. ``request``: ``api_football._request`` or a test's own."""

    def __init__(self, root, now, env, request=None):
        self.root, self.now, self.key = root, C.utc(now), env.get("API_FOOTBALL_KEY") or ""
        if request is None:
            from api_football import _request as request
        self.request, self.sent, self.status, self.faults = request, 0, None, []
        self.path = C.folder(root)/"usage"/f"{self.now.date().isoformat()}.json"
        self.used = C.read(self.path) or {"day": self.now.date().isoformat(), "sent": 0, "by": {}}

    def account(self):
        if self.status is None:
            from v51_sources import account_status
            self.status = account_status(SimpleNamespace(key=self.key, request=self.request)) or {} if self.key else {}
        return self.status

    def why_not(self, purpose="pair"):
        """Why no request may be sent now, or None."""
        if not self.key:
            return "no provider key"
        if self.used["sent"] >= PER_DAY:
            return "V68's requests for today are used"
        if self.sent >= PER_PASS:
            return "V68's requests for this pass are used"
        from zz_agent_tools import priority_room
        status, room = self.account(), priority_room(self.account(), self.sent)
        if status.get("error") or not status.get("active") or room is None:
            return "the account's state is not known"
        if room <= 0:
            return "the rest of the account's day is kept for official work"
        if float(status["used_today"]) + self.sent >= SHARE[purpose]*float(status["limit_day"]):
            return f"{purpose} reached the {SHARE[purpose]:.0%} limit. The rest is kept for official work"
        return None

    def get(self, endpoint, params, what, purpose="pair"):
        """(rows, received) of a fresh answer, or (None, None). An old cached answer is never passed off as a new one."""
        if self.why_not(purpose):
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


# ------------------------------------------------------------------ prices

def newest(root, fid):
    """When the newest stored price answer of a match arrived, from every folder the common view reads."""
    from v68_view import MERGED, V47
    stamps = []
    for place in MERGED[f"{V47}/odds"]:
        for path in (C.Path(root)/place/str(fid)).glob("*Z_*.json"):
            try:
                stamps.append(C.datetime.strptime(path.name.split("_")[0], "%Y%m%dT%H%M%SZ").replace(tzinfo=C.UTC))
            except ValueError:
                continue
    return max(stamps, default=None)


def refresh_reasons(root, fixtures, now, target, age):
    """Which receipts need another look, using only evidence already available.

    A recent download may carry old updates, too few distinct books or a
    suspension. Apply the same market gate as the lock through its write window.
    """
    until = max(now, target) + C.PRICE_LEAD
    due, recent = {}, []
    for f in fixtures:
        fid = str(f["fixture_id"])
        stamp = newest(root, fid)
        if not stamp or stamp > now or stamp < max(now, target) - age:
            due[fid] = "missing or old receipt"
        else:
            recent.append(f)
    if recent:
        settings = C.read(C.Path(root)/"v67/market.json")
        with View(root) as view:
            for f in recent:
                _, why = market.answer(view.root, f, now, settings, until=until)
                if why:
                    due[str(f["fixture_id"])] = why
    return due


def keep_prices(root, fixture, data, at):
    from v47_pro_five import _save_quotes
    return _save_quotes(C.folder(root)/"bookmakers", fixture, data, at, at.isoformat(), "v68", {"fixture": int(fixture["fixture_id"])})


def sweep_path(root, day, route):
    return C.folder(root)/"usage"/f"{day}-{route}-sweep.json"


def sweep_due(root, day, now):
    """("early" or "midnight", the lock it is for) when the whole day's prices should be asked for now, else None."""
    if S.C.path_of(root, "decisions", day).exists():
        return None
    early, midnight = S.opens(root, day, now)
    for route, at in (("early", early), ("midnight", midnight)):
        if at - BEFORE <= now < at + C.timedelta(minutes=5) and not (C.read(sweep_path(root, day, route)) or {}).get("done"):
            return route, at
        if early == midnight:
            break
    return None


def sweep(client, day, route, lock):
    """Ask for every match of the day whose newest prices will be too old at the lock.

    One by one, the likeliest first, when the allowance reaches for all. Otherwise by whole pages of a date."""
    root, now, path = client.root, client.now, sweep_path(client.root, day, route)
    state = C.read(path) or {"day": str(day), "route": route, "requests": 0, "saved": 0, "pages": {}, "asked": [], "done": False}
    known = {str(f["id"]): S67.wide(f) for f in S67.open_matches(root, now, day)}
    state.pop("why_not", None)
    reasons = refresh_reasons(root, known.values(), now, lock, OLD)
    state.setdefault("reasons", {}).update(reasons)
    old = set(reasons) - set(state["asked"])
    state["wanted"] = max(state.get("wanted", 0), len(old))
    if len(old) <= SWEEP - state["requests"] and not state["pages"]:
        rank = {c["fixture_id"]: n for n, c in enumerate((C.read(C.path_of(root, "outlook", day)) or {}).get("candidates") or ())}
        for fid in sorted(old, key=lambda x: (rank.get(x, 999), int(x))):
            before = client.sent
            data, at = client.get("/odds", {"fixture": int(fid)}, "the day's prices", "sweep")
            state["requests"] += client.sent - before
            if data is None:
                state["why_not"] = client.why_not("sweep") or "no fresh answer"
                break
            state["asked"].append(fid)
            state["saved"] += bool(data) and bool(keep_prices(root, known[fid], data, at))
        state.update(at=now.isoformat(), done=not old - set(state["asked"]))
        C.write(path, state)
        return state
    dates = {}
    for fid in old:
        dates.setdefault(C.utc(known[fid]["kickoff_utc"]).date().isoformat(), []).append(fid)
    for date in sorted(dates, key=lambda d: (-len(dates[d]), d)):
        page = state["pages"].get(date, 1)
        while page and state["requests"] < SWEEP:
            before = client.sent
            data, at = client.get("/odds", {"date": date, "page": page}, "the day's prices", "sweep")
            state["requests"] += client.sent - before
            if data is None:
                state["why_not"] = client.why_not("sweep") or "no fresh answer"
                break
            for item in data:
                fid = str((item.get("fixture") or {}).get("id")) if isinstance(item, dict) else None
                if fid in known and keep_prices(root, known[fid], [item], at):
                    state["saved"] += 1
            page = page + 1 if len(data) >= PAGE else 0
            state["pages"][date] = page
    complete = all(state["pages"].get(d) == 0 for d in dates)
    if not complete and state["requests"] >= SWEEP:
        state["why_not"] = "the sweep request limit was reached"
    state.update(at=now.isoformat(), done=complete or state["requests"] >= SWEEP)
    C.write(path, state)
    return state


# ------------------------------------------------------------------ the pair

def _last_part(root, part, fid, now):
    stamps = [p.stem.split("_", 1)[1] for folder in (C.folder(root)/part, C.Path(root)/"v67"/part, C.Path(root)/"v47_pro_five/v51/evidence") for p in (folder/str(fid)).glob(f"{part}_*.json")]
    try:
        at = [C.datetime.strptime(t, "%Y%m%dT%H%M%SZ").replace(tzinfo=C.UTC) for t in stamps]
        return max((t for t in at if t <= now), default=None)
    except ValueError:
        return None


def keep_part(root, part, fixture, body, at):
    rec = {"fixture_id": str(fixture["fixture_id"]), "part": part, "seen_at_utc": at.isoformat(), "job": "live", **body}
    rec["record_sha256"] = raw.digest(rec)
    return C.write(C.folder(root)/part/str(fixture["fixture_id"])/f"{part}_{at.strftime('%Y%m%dT%H%M%SZ')}.json", rec, once=True)


def ask(client, fixture, what):
    fid = {"fixture": int(fixture["fixture_id"])}
    if what == "prices":
        data, at = client.get("/odds", fid, what)
        return bool(data) and bool(keep_prices(client.root, fixture, data, at))
    from v51_sources import parse_injuries, parse_lineups
    if what == "absences":
        data, at = client.get("/injuries", fid, what)
        return data is not None and keep_part(client.root, "injuries", fixture, {"teams": parse_injuries(data, fixture["home_team_id"], fixture["away_team_id"]), "rows": len(data)}, at)
    data, at = client.get("/fixtures/lineups", fid, what)
    return data is not None and keep_part(client.root, "lineups", fixture, {"teams": parse_lineups(data, fixture["home_team_id"], fixture["away_team_id"]), "source": "api_football"}, at)


def both_elevens(root, fixture, now):
    """Use the forecast reader's receipt, identity and distinct-player checks."""
    from v67_players import published
    with View(root) as view:
        return published(view.root, fixture, now)[0] is not None


def _for_moments(root, now, rec):
    """[(moment, fixture, what)] that the next later moment of a locked pair still needs."""
    out, first = [], C.utc(rec["first_kickoff"])
    near = next((at for at in (first - C.timedelta(minutes=m) for m in C.STAGES.values()) if at - C.timedelta(minutes=8) <= now < at + C.STAGE_WAIT), None)
    due = refresh_reasons(root, rec["fixtures"], now, near, FRESH) if near else {}
    for f in rec["fixtures"]:
        if str(f["fixture_id"]) in due:
            out.append((near, f, "prices"))
        last = _last_part(root, "injuries", f["fixture_id"], now)
        if near and (last is None or now - last > ABSENCES_AGAIN):
            out.append((near, f, "absences"))
        kickoff, last = C.utc(f["kickoff_utc"]), _last_part(root, "lineups", f["fixture_id"], now)
        if kickoff - LINEUPS_FROM <= now < kickoff and now < first and (last is None or now - last > LINEUPS_AGAIN) and not both_elevens(root, f, now):
            out.append((first, f, "line-ups"))
    return out


def for_named(root, now, day):
    """[(moment, fixture, what)] for the pairs that others named: fresh prices until V68's five is made, then the same as for V68's own pair."""
    out = []
    for row in L.chosen(root, day, now):
        if row["fixtures"] is None or now >= L.closes(row):
            continue
        rec = C.read(L.path(root, day, row["name"]))
        if L.made(rec):
            out += _for_moments(root, now, rec)
        elif rec is None and now >= L.opens(day, row) - BEFORE:
            at = max(now, L.opens(day, row))
            due = refresh_reasons(root, row["fixtures"], now, at, OLD)
            for f in row["fixtures"]:
                last = newest(root, f["fixture_id"])
                if str(f["fixture_id"]) in due and (last is None or now - last > PRICES_AGAIN):
                    out.append((at, f, "prices"))
    return out


def needs(root, now):
    """[(fixture, what)] of V68's own pairs and the named ones, the nearest moment first. Before the lock: absences of the provisional pair."""
    out, today = [], C.sydney_day(now)
    for n in (0, 1, 2):
        day = C.later(today, n)
        if day < C.FIRST_DAY:
            continue
        try:
            out += for_named(root, now, day)
        except (*C.BAD, OSError):                # a damaged named pair costs V68's own pair no request
            pass
        rec = S.decision(root, day)
        if rec is None:
            view = (C.read(C.path_of(root, "outlook", day)) or {}).get("forecast")
            lock = S.opens(root, day, now)[0]
            if view and lock - C.timedelta(hours=6) <= now < lock:
                out += [(lock, f, "absences") for f in view["fixtures"] if (_last_part(root, "injuries", f["fixture_id"], now) or C.datetime.min.replace(tzinfo=C.UTC)) < now - ABSENCES_AGAIN]
            continue
        out += _for_moments(root, now, rec)
    once = {}
    for at, f, w in sorted(out, key=lambda x: (x[0], x[2] != "prices", x[1]["fixture_id"])):       # a match can stand in several pairs
        once.setdefault((f["fixture_id"], w), (f, w))
    return list(once.values())


def next_sweep(root, now):
    """The next moment at which the collector has to be awake for a lock."""
    out = []
    for n in (0, 1, 2):
        day = C.later(C.sydney_day(now), n)
        if day >= C.FIRST_DAY and not C.path_of(root, "decisions", day).exists():
            out += [at - BEFORE for at in S.opens(root, day, now) if at - BEFORE > now]
    return min(out, default=None)


def collect(root, now, env, request=None):
    """One pass of requests. Returns what was asked, what came and why nothing was."""
    client = Client(root, now, env, request)
    wanted, today = needs(root, client.now), C.sydney_day(now)
    sweeps = [(d, *got) for d in (C.later(today, n) for n in (0, 1)) if d >= C.FIRST_DAY for got in [sweep_due(root, d, client.now)] if got]
    out = {"pair": {}, "sweeps": {}, "due": {"pair": len(wanted), "sweeps": len(sweeps)}}
    if wanted or sweeps:
        if not client.key:
            return {**out, "why_not": "no provider key", "sent": 0, "sent_today": client.used["sent"], "faults": []}
        for f, what in wanted:
            out["pair"].setdefault(S.named(f), []).append(what if ask(client, f, what) else f"no {what}")
        for day, route, lock in sweeps:
            got = sweep(client, day, route, lock)
            out["sweeps"][f"{day} {route}"] = {k: got.get(k) for k in ("wanted", "requests", "saved", "done", "why_not")}
        blocked = [r["why_not"] for r in out["sweeps"].values() if r.get("why_not")]
        out["why_not"] = blocked[0] if blocked else client.why_not() if wanted else None
    account = client.status or {}
    return {**out, "sent": client.sent, "sent_today": client.used["sent"], "allowance": PER_DAY, "faults": client.faults, "account": {k: account.get(k) for k in ("used_today", "limit_day")} if account else None}
