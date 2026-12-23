"""One price check for every match shortly before its own lock (19 Dec 2026).

Until then only the official pair was re-priced at the end. Every other match kept its last
scheduled capture, asked for again after eight hours: on 19 Dec 2026, 25 of 102 matches locked on
prices more than six hours old, the oldest twenty. No loss of accuracy was measurable from that
(research of 19 Dec), but a lock should rest on what bookmakers say at the time.

Own daily allowance and ledger, inside the shared account's limit, and after the official pair's
refreshes: it can neither delay nor starve them. Prices are stored like every other capture, so
each lock still reads only what was received by its cutoff.
"""
from datetime import timedelta
import os
from pathlib import Path

import v47_pro_five as V
import v47_worldwide as W
import v51_sources as S

JOB = "prices"
WINDOW = timedelta(minutes=60)        # a match is checked from this long before its lock
FRESH = timedelta(minutes=45)         # a capture newer than this needs no check
RETRY = timedelta(minutes=20)         # an empty answer is asked again after this
CALLS_PER_CYCLE = 16
DAILY_REQUESTS = 600
ACCOUNT_SHARE = 0.85                  # of the shared account's day, as for all live collection


def locking_soon(root, now, lead, *, worldwide=True):
    """[(lock, fixture, age of the newest capture)] of priced matches locking within ``WINDOW``."""
    import v52_coverage as coverage
    now, out = V.utc(now), Path(root) / V.OUT_NAME
    pool = dict(V.latest_forecasts(root, now))
    if worldwide:
        for fid, f in W.world_fixture_index(root).items():
            pool.setdefault(str(fid), f)
        for date in coverage._dates(now):
            for fid, f in coverage._as_of(root, date, now).items():
                pool.setdefault(str(fid), f)
    found = []
    for fid, f in pool.items():
        try:
            lock = V.utc(f["kickoff_utc"]) - lead
            if not now < lock <= now + WINDOW or not str(fid).isdecimal() or not W.exact_score_pool(f):
                continue
            last = V._last_capture(out, fid)
            if last is not None:
                found.append((lock, f, now - last))
        except (KeyError, TypeError, *V.BAD):
            continue
    return sorted(found, key=lambda x: (x[0], -x[2], str(x[1]["fixture_id"])))


def _client(root, now, env, account, spent=0, *, priority=False):
    """``priority``: the official V57 big-league candidates, which may go past the 85% share
    up to ``zz_agent_tools.PRIORITY_RESERVE`` requests before the account's limit."""
    from zz_agent_tools import priority_room
    if not env.get("API_FOOTBALL_KEY"):
        return None, None
    if priority:
        room = priority_room(account, spent)
        if room is not None and room <= 0:
            return None, None
    elif not S.headroom(account, ACCOUNT_SHARE):
        return None, None
    if S.Ledger(root, now, "live", S.limits("live", env)).blocked(S.ApiFootball.PROVIDER):
        return None, None                                                  # the provider asked for a pause
    ledger = S.Ledger(root, now, JOB, {S.ApiFootball.PROVIDER: DAILY_REQUESTS})
    ledger.autosave = True
    try:                                                                   # never beyond the account's own room
        room = (priority_room(account, spent) if priority else
                int(account["limit_day"] * ACCOUNT_SHARE) - int(account["used_today"]) - int(spent))
        ledger.limit[S.ApiFootball.PROVIDER] = min(DAILY_REQUESTS, ledger.used(S.ApiFootball.PROVIDER) + max(0, room))
    except (KeyError, TypeError, ValueError):
        pass
    return S.ApiFootball(env["API_FOOTBALL_KEY"], ledger, max_calls=CALLS_PER_CYCLE, min_interval=0.25), ledger


def _late_prices(root, now):
    """After the individual lock, ask again for lists that are unusable or would expire before the
    official deadline. Until 23 Dec 2026 this waited until fewer than three were left."""
    import v57_big_five as five
    for day in five.base.days(now):
        if (five.folder(root) / "decisions" / (day + ".json")).exists():
            continue
        pool = [(ko, r["fixture"]) for ko, r in five.candidates(root, now, day)
                if (r.get("evidence") or {}).get("core_evidence")]
        for ko, f in sorted(pool, key=lambda row: row[0]):
            try:
                deadlines = [min(ko, other) - 20*five.MINUTE for other, g in pool
                             if abs(ko-other) <= 20*five.MINUTE and five.distinct(f, g)]
                if not deadlines or max(deadlines) <= now + five.MINUTE:
                    continue
                if _refresh_needed(root, f, now, max(deadlines)):
                    yield max(deadlines), f
            except five.BAD + (OSError,):
                continue


def _refresh_needed(root, f, now, lock):
    """A recent download can carry old provider data. Test the third accepted expiry."""
    import v62_prices as pricing
    try:
        ev = pricing.for_fixture(root, f, now)
        return not ev["ok"] or ev["expires"] < lock
    except V.BAD + (OSError,):
        return True


def _preview_prices(root, now, lead):
    """At most two non-priority refreshes per hour, only for the current provisional pair."""
    import v57_big_five as daily
    import v63_double as hybrid
    directory = daily.folder(root)
    view = daily.read(directory / "v63_preview.json") or {}
    if not (view.get("preview_only") and hybrid.slate.intact(view) and len(view["fixtures"]) == 2
            and now - timedelta(minutes=30) <= V.utc(view["as_of"]) <= now
            and hybrid.active(directory, view["day"], now)
            and not (directory / "decisions" / (view["day"]+".json")).exists()):
        return []
    due = []
    for f in view["fixtures"]:
        lock = V.utc(f["kickoff_utc"]) - lead
        if (lock > now + WINDOW and str(f["fixture_id"]).isdecimal()
                and f.get("home_team_id") and f.get("away_team_id")
                and not daily.owner.pair(view["day"])
                and _refresh_needed(root, f, now, now + timedelta(minutes=10))):
            due.append((lock, f))
    return due


def next_refresh(root, fixture_id, now, expires, lock):
    """When the background check of the provisional pair may next ask for prices (the live loop's own
    cycle and the request limits come on top). For the website only."""
    now, due = V.utc(now), V.utc(expires) - timedelta(minutes=10) if expires else V.utc(now)
    if V.utc(lock) > now + WINDOW:
        row = V._Attempts(S.base(root) / f"requests_{JOB}" / "preview", now).rows.get(str(fixture_id))
        if row:
            due = max(due, V.utc(row[0]) + timedelta(hours=1))
    return max(now, due)


def run(root, now, lead, *, account=None, spent=0, environ=None, worldwide=True, api=None, ledger=None):
    """Check what is due, nearest lock first. Returns counts for the status page.

    ``spent``: requests this cycle made since ``account`` was read."""
    env = os.environ if environ is None else environ
    now = V.utc(now)
    if str(env.get("V54_PRICE_CHECKS", "")).lower() == "false":
        return {"status": "disabled"}
    soon = locking_soon(root, now, lead, worldwide=worldwide)
    report = {"status": "ok", "locking_soon": len(soon), "priced_within_the_hour": 0, "asked": 0, "saved": 0}
    due = [(lock, f) for lock, f, age in soon if age > FRESH or
           (V.sydney_day(lock + lead) >= "2026-12-24" and _refresh_needed(root, f, now, lock))]
    # Keep the existing limits, provider pauses and receipt clock. A failed optional
    # retry must never suppress the usual checks or change a frozen match grid.
    try:
        late = list(_late_prices(root, now))
    except Exception as exc:
        report["late_price_error"] = type(exc).__name__
        late = []
    regular_ids = {str(f["fixture_id"]) for _, f in due}
    late = [(lock, f) for lock, f in late if str(f["fixture_id"]) not in regular_ids]
    late_ids = {str(f["fixture_id"]) for _, f in late}
    if late:
        due = due + late
        report.update(late_candidates=len(late), late_asked=0, late_saved=0)
    due.sort(key=lambda item: item[0])
    preview_ids = set()
    try:
        extra = [(lock, f) for lock, f in _preview_prices(root, now, lead)
                 if str(f["fixture_id"]) not in regular_ids | late_ids]
        preview_ids = {str(f["fixture_id"]) for _, f in extra}
        due.extend(extra)
    except (KeyError, TypeError, AttributeError, ValueError, OSError):
        report["preview_error"] = "invalid preview"
    if due and api is None:
        api, ledger = _client(root, now, env, account, spent)
        if api is None:
            # Past the 85% share only the official V57 big-league candidates are re-priced.
            from zz_agent_tools import big_five_pending
            due = [(lock, f) for lock, f in due if str(f["fixture_id"]) not in preview_ids and big_five_pending(root, f)]
            if due:
                api, ledger = _client(root, now, env, account, spent, priority=True)
                report["priority_only"] = True
        if api is None:
            report["status"] = "no_client_or_allowance"
    attempts = V._Attempts(S.base(root) / f"requests_{JOB}" / "asked", now)
    background = V._Attempts(S.base(root) / f"requests_{JOB}" / "preview", now)
    for lock, f in due if api is not None else ():
        fid = str(f["fixture_id"])
        if not api.ready or S.receipt_time(api, now) >= lock:
            continue
        late_check = fid in late_ids
        if late_check and report["late_asked"] >= 2:
            continue
        tracker = background if fid in preview_ids else attempts
        wait = timedelta(hours=1) if fid in preview_ids else timedelta(minutes=10) if late_check else RETRY
        if tracker.recent(fid, wait):
            continue
        before = api.calls
        try:
            saved = bool(S.refresh_odds(root, api, f, now))
            report["saved"] += saved
            if late_check:
                report["late_saved"] += saved
        except Exception as exc:  # noqa: BLE001  one bad answer never stops the rest
            report.setdefault("errors", []).append({"fixture_id": fid, "type": type(exc).__name__})
        if api.calls > before:
            report["asked"] += 1
            if late_check:
                report["late_asked"] += 1
            tracker.mark(fid)
    if ledger is not None:
        ledger.save()
        report["used_today"] = ledger.used(S.ApiFootball.PROVIDER)
    out = Path(root) / V.OUT_NAME
    import v53_market
    if soon:
        report.update(provider_fresh=0, provider_unknown=0)
    for _, f, _ in soon:
        last = V._last_capture(out, f["fixture_id"])
        report["priced_within_the_hour"] += bool(last and now - timedelta(hours=1) <= last <= now)
        books = v53_market.snapshots(V.load_quotes(root, f["fixture_id"]), cutoff=now,
                                     kickoff=f["kickoff_utc"])["books"]
        report["provider_unknown"] += int(not books)
        report["provider_fresh"] += int(any(now - b["provider_update"] <= timedelta(hours=1)
                                             for b in books.values()))
    return report
