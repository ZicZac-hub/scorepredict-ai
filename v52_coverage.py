"""Find additional senior league matches for prospective V52 game locks only.

Use the same API-Football account, ledger, clock, odds parser and results queue.
The board reads the fixture list and prices as of its own decision. No archived
final or reconstructed grid is ever submitted as a live forecast.
"""
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path

import v47_pro_five as V
import v47_worldwide as W
import v51_sources as S

REFRESH = timedelta(hours=6)
RETRY = timedelta(minutes=15)
SWEEP_CALLS = 8
EXTRA_LIVE_CALLS = 1600      # 800 until 19 Dec 2026: discovery's half (400) was used up by early evening Sydney time
LIST_CALLS = 24              # of discovery's share, kept for the fixture lists: without a list no match is found at all
LEADING = 6                  # per Sydney day, the most predictable matches of this list that get full match data
LEADING_PER_PASS = 2
LEADING_RETRY = timedelta(hours=3)
LOCK_CALLS = 120             # for the official pair's last refreshes and settled legs only, never background work


def live_allowance(ledger, account, share):
    """Increase the default local budget only with verified unused capacity."""
    provider = "api_football"
    base = ledger.limit[provider]
    used = ledger.used(provider)
    summary = dict(base=base, effective=base, can_expand=False)
    if not isinstance(account, dict) or account.get("active") is not True or base <= 0:
        return summary
    current, total = account.get("used_today"), account.get("limit_day")
    if not (type(current) is int and type(total) is int and 0 <= current < total):
        return summary
    room = max(0, int(total * share) - current)
    # Preserve custom limits. Do not spend into the rest of the shared account.
    limit = base + EXTRA_LIVE_CALLS if base == S.DEFAULT_LIMITS["live"][provider] else base
    effective = min(limit, used + room, S.MAX_LIMIT)
    ledger.limit[provider] = effective
    # Split only the optional increase. Protect half for each background task.
    discovery = max(0, effective - base) // 2
    return dict(base=base, effective=effective, shared_headroom=room,
                discovery_limit=discovery, discovery_used=ledger.discovery_calls,
                can_expand=discovery > ledger.discovery_calls and effective > used)


def protect_lock(api, allowance):
    """Room for the official lock even when the day's background work has used everything else.

    On 18 Dec 2026 the bucket stood at 1,561 of 1,600 requests more than five hours before the
    official lock. The extra calls are added to the limit and to the background reserve alike,
    so only priority work can reach them, and only where the shared account has verified room."""
    if api is None or not isinstance(allowance, dict) or type(allowance.get("shared_headroom")) is not int:
        return 0
    if "lock_calls" in allowance:        # once per cycle
        return allowance["lock_calls"]
    ledger, provider = api.ledger, api.PROVIDER
    planned = max(0, ledger.limit[provider] - ledger.used(provider))
    extra = max(0, min(LOCK_CALLS, allowance["shared_headroom"] - planned, S.MAX_LIMIT - ledger.limit[provider]))
    ledger.limit[provider] += extra
    api.reserve += extra
    allowance["lock_calls"] = extra
    return extra


def _remaining(api, allowance):
    if not allowance or not allowance.get("can_expand") or api is None:
        return 0
    free = api.ledger.limit[api.PROVIDER] - api.ledger.used(api.PROVIDER) - api.reserve
    return max(0, min(free, allowance["discovery_limit"] - api.ledger.discovery_calls))


@contextmanager
def reserve_discovery(api, allowance):
    """Protect discovery from regular background work. Urgent pairs bypass both reserves."""
    left = _remaining(api, allowance)
    if not left:
        yield
        return
    daily, cycle = api.reserve, api.cycle_reserve
    # Eight list/price pages and room for four team history calls per busy pass.
    slots = min(left, SWEEP_CALLS + 4)
    if api.max_calls is not None:
        slots = min(slots, max(0, api.max_calls - cycle) // 2)
    api.reserve += left
    api.cycle_reserve += slots
    try:
        yield
    finally:
        api.reserve, api.cycle_reserve = daily, cycle


def collect_reserved(root, api, now, lead, allowance):
    """Recheck after priority calls. Count actual requests even if a later page fails."""
    left = _remaining(api, allowance)
    allowance["can_expand"] = bool(left and not api.priority and api.ready)
    if not allowance["can_expand"]:
        return dict(requests=0, status="reserved_or_busy")
    daily, before = api.reserve, api.calls
    api.reserve = api.ledger.limit[api.PROVIDER] - api.ledger.used(api.PROVIDER) - left
    try:
        return collect(root, api, now, lead, keep=min(LIST_CALLS, allowance["discovery_limit"]))
    finally:
        api.reserve = daily
        api.ledger.discovery_calls += api.calls - before
        allowance["discovery_used"] = api.ledger.discovery_calls


def _base(root):
    return Path(root) / V.OUT_NAME / "v52" / "coverage"


def _dates(now):
    last = (now + V.EARLY_CAPTURE_HORIZON).date()
    return [(now.date()+timedelta(days=i)).isoformat() for i in range((last-now.date()).days+1)]


def _league_types(rows):
    """Index API-Football's competition directory. Conflicting IDs stay excluded."""
    types = {}
    for row in rows:
        try:
            league = row["league"]
            key, kind = str(league["id"]), league["type"]
            if key.isdecimal() and int(key) > 0 and kind in ("League", "Cup"):
                types[key] = kind if types.get(key, kind) == kind else "conflict"
        except V.BAD:
            continue
    return types


def _catalog(items, date, observed, excluded, types=None):
    pool, conflicts = {}, set()
    for item in items:
        try:
            league = item["league"]
            kind = (types or {}).get(str(league["id"]))
            if (league.get("type") or kind) != "League" or kind not in (None, "League"):
                continue
            f = W._compact(item)
            fid = f["fixture_id"]
            if (fid in excluded or f["status"] != "NS" or not f["league"]
                    or any(not str(f[k]).isdecimal() or int(f[k]) <= 0 for k in
                           ("fixture_id", "league_id", "home_team_id", "away_team_id"))
                    or f["home_team_id"] == f["away_team_id"]
                    or not all((item["teams"][s].get("name") or "").strip() for s in ("home","away"))
                    or V.utc(f["kickoff_utc"]).date().isoformat() != date
                    or V.utc(f["kickoff_utc"]) <= observed):
                continue
            f.update(provider="API-Football", competition=" · ".join(filter(None, (f["country"], f["league"]))),
                     captured_at_utc=observed.isoformat(), model_key="market_only",
                     forecast_id=None, input_digest=None)
            if not W.exact_score_pool(f):
                continue
            if fid in pool and pool[fid] != f:
                conflicts.add(fid)
            pool[fid] = f
        except V.BAD:
            continue
    return {fid:f for fid, f in pool.items() if fid not in conflicts}


def _as_of(root, date, at):
    """Use the most recent full list available at the lock, including removals."""
    for path in sorted((_base(root)/"lists"/date).glob("*.json"), reverse=True):
        rec = S._read(path)
        try:
            if V.utc(rec["received"]) > at:
                continue
            if at - V.utc(rec["received"]) > 2*REFRESH:
                return {}
            if not isinstance(rec["fixtures"], dict) or V.digest(rec["fixtures"]) != rec["digest"]:
                return {}
            return rec["fixtures"]
        except V.BAD:
            return {}
    return {}


def rows(root, at, seen, only=None):
    """Fresh market-only candidates outside the original board, once per ID (or just ``only``)."""
    at = V.utc(at)
    out = Path(root)/V.OUT_NAME
    known = set(seen)
    for date in _dates(at):
        for fid, f in _as_of(root, date, at).items():
            try:
                if (fid in known or (only is not None and fid not in only) or not fid.isdecimal() or fid != f["fixture_id"]
                        or not V.utc(f["captured_at_utc"]) <= at < V.utc(f["kickoff_utc"]) <= at + V.EARLY_CAPTURE_HORIZON
                        or not (out/"odds"/fid).is_dir()):
                    continue
                row = V.candidate(root, f, at)
                if row and row["market"] and row["exact_pool"]:
                    known.add(fid)
                    yield row
            except V.BAD:
                continue


def _fresh(api, endpoint, params, now):
    env = api.get(endpoint, params, max_age=0, with_metadata=True)
    observed = S.receipt_time(api, now)
    if not env:
        return None
    meta = env.get("metadata") or {}
    try:
        if (not isinstance(env.get("data"), list) or meta.get("stale") is not False
                or meta.get("provider") != "API-Football"
                or not observed - timedelta(minutes=5) <= V.utc(meta["fetched_at_utc"]) <= observed):
            return None
    except V.BAD:
        return None
    return env["data"], meta, observed


def _store(root, raw, pool, meta, observed, lead, query):
    """Only store quotes that arrived before this fixture's actual deadline."""
    from correct_score_market import parse_correct_score_quotes
    saved = 0
    for item in raw:
        try:
            f = pool.get(str(item["fixture"]["id"]))
            if (not f or observed >= V.utc(f["kickoff_utc"]) - lead
                    or str(item["league"]["id"]) != str(f["league_id"])
                    or V.utc(item["fixture"]["date"]) != V.utc(f["kickoff_utc"])):
                continue
            parsed = parse_correct_score_quotes([item], V._fixture_identity(f), observed_at=observed,
                         verified_provider_fetched_at=meta["fetched_at_utc"], max_age_hours=48)
            market = V.market_distribution(parsed["quotes"], cutoff=observed, kickoff=f["kickoff_utc"])
            if not market or len({b.strip().casefold() for b in market["bookmakers"]}) < W.MIN_BOOKS_WORLD:
                continue
            saved += bool(V._save_quotes(Path(root)/V.OUT_NAME, f, [item], observed,
                                         meta["fetched_at_utc"], "coverage", query))
        except V.BAD:
            continue
    return saved


def cover_leading(root, api, at, extra):
    """Injuries, meetings, squads and the outside prediction for this list's most predictable
    matches, which can now be the official pick. Until 19 Dec 2026 they only got team histories."""
    import v51_full_evidence as F
    days, done = {}, []
    attempts = V._Attempts(S.base(root) / "requests_live" / "leading", at)
    for row in extra:
        if F.score_neutral_leg(row):
            days.setdefault(V.sydney_day(row["forecast"]["kickoff_utc"]), []).append(row)
    for day in sorted(days):
        for row in sorted(days[day], key=lambda r: (-F._concentration(r), str(r["forecast"]["fixture_id"])))[:LEADING]:
            fid = str(row["forecast"]["fixture_id"])
            if len(done) >= LEADING_PER_PASS or not api.ready:
                return done
            if attempts.recent(fid, LEADING_RETRY) or all(
                    S.latest_part(root, fid, part, at) is not None for part in ("prediction", "injuries")):
                continue
            attempts.mark(fid)
            try:
                S.collect_leg(root, row["forecast"], at, api=api, job="live", league_id=F.v50.league_id(row["forecast"]))
            except Exception:  # noqa: BLE001  one bad match never stops the rest
                pass
            done.append(fid)
    return done


def collect(root, api, now, lead, keep=0):
    """Bounded daily odds pages after priority work. Resume from the last good page.

    ``keep``: requests only a fixture list may still use, so prices and team data stop first."""
    import v51_full_evidence as F
    base = _base(root)
    start = api.calls
    report = dict(lists=0, pages=0, prices_saved=0, failures=0, upcoming=0, four_sources=0,
                  listed=0, dates={})
    def available(keep=0):
        return (not api.priority and api.ready and api.calls-start < SWEEP_CALLS
                and api.ledger.used(api.PROVIDER) < api.ledger.limit[api.PROVIDER]-api.reserve-keep
                and S.receipt_time(api, now) - now < timedelta(seconds=90))

    if not available():
        return dict(report, requests=0, status="reserved_or_busy")
    excluded = set(W.world_fixture_index(root)) | set(V.latest_forecasts(root, now))
    dates = _dates(now)
    types = None
    for date in dates:
        if not available():
            break
        path = base/"cursor"/(date+".json")
        state = S._read(path) or {}
        if state.get("retry") and now < V.utc(state["retry"]):
            report["dates"][date] = state
            continue
        if (state.get("catalog_version") != 2 or not state.get("received")
                or now - V.utc(state["received"]) >= REFRESH):
            if types == {}:
                # The shared directory failed earlier in this pass. Defer only
                # new fixture lists. Existing odds pages can still progress.
                S._write(path, dict(state, retry=(now+RETRY).isoformat()))
                continue
            fetched = _fresh(api, "/fixtures", {"date":date}, now)
            if not fetched:
                report["failures"] += 1
                S._write(path, dict(state, retry=(now+RETRY).isoformat()))
                continue
            raw, _, observed = fetched
            # /fixtures provides league.id but frequently omits league.type.
            # Resolve it once for the pass. Never guess the type from the name.
            missing = sum(1 for item in raw if isinstance(item, dict)
                          and isinstance(item.get("league"), dict) and not item["league"].get("type"))
            if missing and types is None:
                if not available():
                    break
                directory = _fresh(api, "/leagues", {"current": "true"}, now)
                types = _league_types(directory[0]) if directory else {}
                if directory:        # the same answer says what each league's feed includes
                    S.store_league_coverage(root, directory[0], directory[2])
            if missing:
                if not types:
                    report["failures"] += 1
                    report["directory_unavailable"] = True
                    S._write(path, dict(state, retry=(now+RETRY).isoformat()))
                    continue
                # Use the later receipt so that league classification is never backdated.
                observed = max(observed, S.receipt_time(api, now))
            pool = _catalog(raw, date, observed, excluded, types)
            state = dict(catalog_version=2, received=observed.isoformat(), page=1, done=not pool,
                         raw_fixtures=len(raw), missing_type=missing, directory_ids=len(types or {}),
                         listed=len(pool), odds_rows=0, matching_rows=0, prices_saved=0)
            S._write(base/"lists"/date/(S._stamp(observed)+".json"),
                     dict(received=state["received"], fixtures=pool, digest=V.digest(pool)))
            S._write(path, state)
            report["lists"] += 1
        else:
            pool = _as_of(root, date, now)
        report["listed"] += len(pool)
        report["dates"][date] = state
        if state["done"] or not any(V.utc(f["kickoff_utc"]) > now+lead for f in pool.values()):
            continue
        # Divide the cycle between dates. Completed pages are never re-requested in this sweep.
        for _ in range(max(1, SWEEP_CALLS//len(dates))):
            if state["done"] or not available(keep):
                break
            query = {"date": date, "page": state["page"]}
            fetched = _fresh(api, "/odds", query, now)
            paging = (fetched[1].get("paging") or {}) if fetched else {}
            total = paging.get("total")
            if (not fetched or type(total) is not int or total < 0 or paging.get("current") != state["page"]
                    or state["page"] > max(total, 1) or (not fetched[0] and total > 0)):
                report["failures"] += 1
                S._write(path, dict(state, retry=(now+RETRY).isoformat()))
                break
            raw, meta, observed = fetched
            saved = _store(root, raw, pool, meta, observed, lead, query)
            state["odds_rows"] += len(raw)
            state["matching_rows"] += sum(1 for item in raw if isinstance(item, dict)
                                         and isinstance(item.get("fixture"), dict)
                                         and str(item["fixture"].get("id")) in pool)
            state["prices_saved"] += saved
            report["prices_saved"] += saved
            report["pages"] += 1
            state.update(done=state["page"] >= total, page=state["page"]+1, total=total)
            state.pop("retry", None)
            S._write(path, state)
    report["requests"] = api.calls-start
    at = S.receipt_time(api, now)
    extra = [r for r in rows(root, at, excluded) if V.utc(r["forecast"]["kickoff_utc"]) > at+lead]
    report.update(upcoming=len(extra), four_sources=sum(F.score_neutral_leg(r) for r in extra))
    api.reserve += keep
    try:
        if extra and api.ready:
            sub = dict(new_lists=0, odds_refreshed=0, errors=[])
            F._cover_upcoming(root, at, lead, extra, set(), api, sub)
            report["evidence"] = sub
            report["leading"] = cover_leading(root, api, at, extra)
    finally:
        api.reserve -= keep
    report["total_requests"] = api.calls-start
    return report
