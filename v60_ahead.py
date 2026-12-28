"""Look several days ahead for big-league matches (owner, 22 Dec 2026: research tomorrow and onwards).

The app only knew matches of the next 30 hours. This keeps the fixture list of the five days after
that for the Champions League, Europa League, Conference League and the top five leagues, and
collects their team histories, meetings, absences and first prices, a little per cycle, after
everything the next lock needs. It feeds the agents' match research only: ``fixtures/`` and every
candidate list are untouched, so nothing here can be picked early.
"""
from datetime import date, timedelta
from pathlib import Path

FOLDER = "ahead"
FIRST, LAST = 2, 6                       # days after today's UTC date; nearer days are the normal lists'
LIST_AGE = timedelta(hours=12)
MATCH_AGE = timedelta(hours=12)
PER_CYCLE = 1                            # matches collected in one cycle
DAILY = 150                              # requests a UTC day for this work
SHARE = .60                              # only while the account has used less than this


def _base(root):
    import v47_pro_five as V
    return Path(root) / V.OUT_NAME / FOLDER


def fixtures(root, now, *, days=LAST + 1):
    """Listed big matches that have not started, soonest first."""
    import v47_pro_five as V
    import v47_worldwide as W
    now, out = V.utc(now), {}
    for path in sorted(_base(root).glob("????-??-??.json")):
        for f in (W._read(path) or {}).get("fixtures") or []:
            try:
                if f["status"] in ("NS", "TBD") and now < V.utc(f["kickoff_utc"]) <= now + timedelta(days=days):
                    out[f["fixture_id"]] = f
            except (KeyError, *V.BAD):
                continue
    return sorted(out.values(), key=lambda f: (V.utc(f["kickoff_utc"]), f["fixture_id"]))


def first(root, now):
    """V65's favourites of the coming week. Their histories, absences and meetings are collected before the others'."""
    try:
        import v65_week
        return v65_week.favourites(root, now)
    except Exception:  # noqa: BLE001  the big matches are collected in any case
        return []


def collect(root, now, api, account, log=None):
    """One list or one match per cycle. Never with priority, never past ``SHARE`` or ``DAILY``."""
    import v47_pro_five as V
    import v47_worldwide as W
    import v50_big_games as big
    import v51_sources as S
    now, report = V.utc(now), {"lists": 0, "matches": 0, "requests": 0}
    if api is None or not api.ready or getattr(api, "urgent_only", False) or not S.headroom(account, SHARE):
        return {**report, "status": "no room"}
    base = _base(root)
    ledger = W._read(base / "requests.json", {}) or {}
    used = ledger.get(now.date().isoformat(), 0)
    if used >= DAILY:
        return {**report, "status": "daily limit"}
    start = api.calls
    try:
        due = None
        for n in range(FIRST, LAST + 1):
            day = now.date() + timedelta(days=n)
            old = W._read(base / f"{day.isoformat()}.json") or {}
            if not old or now - V.utc(old["fetched_at_utc"]) >= LIST_AGE:
                due = day
                break
        if due is not None:
            data = api.get("/fixtures", {"date": due.isoformat()}, max_age=3600)
            if data is not None:
                rows = []
                for item in data:
                    try:
                        f = W._compact(item)
                        if int(f["league_id"]) in big.BIG and f["home_team_id"] != f["away_team_id"]:
                            rows.append(f)
                    except (KeyError, TypeError, ValueError):
                        continue
                W._write(base / f"{due.isoformat()}.json", {"date": due.isoformat(), "fetched_at_utc": now.isoformat(),
                                                           "fixtures": sorted(rows, key=lambda f: (f["kickoff_utc"], f["fixture_id"]))})
                report["lists"] = 1
        else:
            attempts = V._Attempts(base, now)
            for f in first(root, now) + fixtures(root, now):
                if report["matches"] >= PER_CYCLE or not api.ready:
                    break
                if attempts.recent(f["fixture_id"], MATCH_AGE):
                    continue
                attempts.mark(f["fixture_id"])
                S.collect_leg(root, f, now, api=api, job="live", league_id=f["league_id"],
                              **({"log": log} if log is not None else {}))
                S.refresh_odds(root, api, f, now)
                report["matches"] += 1
        for path in base.glob("????-??-??.json"):
            if date.fromisoformat(path.stem) < now.date() - timedelta(days=2):
                path.unlink()
    finally:
        report["requests"] = api.calls - start
        if report["requests"]:
            W._write(base / "requests.json", {now.date().isoformat(): used + report["requests"]})
    return {**report, "status": "ok"}
