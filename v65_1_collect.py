"""The few provider requests for V65.1's own pair: fresh prices, absences and line-ups just before each stage.

The live loop keeps only the official and the unofficial pair fresh. Without this the shadow pair would fail the ordinary
price limits at most stages, and the three stages could not be compared. The loop calls ``collect`` last, in ordinary mode
only, so official work, locks and results always come first and the account's reserve is never touched. The official collector has priority until its lock. After that, shared fixtures can be refreshed. At most ``PER_CYCLE`` requests a pass and ``PER_DAY`` a UTC day
(the account allows 7,500 and used about 5,500 a day in December 2026).

What arrives is stored like every other answer, with its own time. It never changes a limit, a pick or a forecast.
"""
from datetime import timedelta
from pathlib import Path

import v65_1_config as config

PER_CYCLE, PER_DAY = 6, 40
WINDOW = timedelta(minutes=25)                   # before a stage's cutoff: an older price answer is asked for again
LINE_UPS = timedelta(minutes=75)                 # before the earlier kickoff
SHARE = .85                                      # only while the account has used less than this part of its day
NOTE = "v65_1_requests.json"                     # data/v47_pro_five/<this>: how many were sent today


def due(root, now):
    """[(fixture, {what is needed now})] of V65.1's own open pairs, the nearest stage first."""
    import v47_pro_five as V
    import v65_1_worker as worker
    import v62_prices as prices
    from zz_agent_tools import DIR, BIG_FIVE_DIR
    out = []
    for day in worker.days(now):
        official = worker.official_pair(root, day) or []
        locked = (Path(root) / DIR / BIG_FIVE_DIR / "decisions" / f"{day}.json").is_file()
        followed = set() if locked else {str(f["fixture_id"]) for f in official}
        pairs = []
        if config.part(root, "selection"):
            pairs.append(worker.pair_of(root, day, "own"))
        if locked and config.part(root, "official_track"):
            pairs.append(official)
        if config.part(root, "unofficial_track"):
            pairs.append(worker.unofficial_pair(root, day))
        for fixtures in pairs:
            if not fixtures or now >= worker.first_kickoff(fixtures):
                continue
            stages, first = worker.cutoffs(day, fixtures), worker.first_kickoff(fixtures)
            near = min((at for stage, at in stages.items() if at - WINDOW <= now < at), default=None)
            last = stages["3"]
            for f in fixtures:
                if str(f["fixture_id"]) in followed:
                    continue
                what = set()
                if near:
                    have = V._last_capture(Path(root) / V.OUT_NAME, f["fixture_id"])
                    if have is None or have < near - WINDOW:
                        what.add("prices")
                    elif now - have >= timedelta(minutes=10):
                        ev = prices.for_fixture(root, f, now)
                        if not ev["ok"] or ev["expires"] <= near or ev["state"] == prices.AGEING:
                            what.add("prices")
                    what |= {"absences"} if near != last else set()
                if first - LINE_UPS <= now < last:
                    what.add("line-ups")
                if what:
                    out.append((near or last, str(f["fixture_id"]), f, what))
    merged = {}
    for _, fid, f, what in sorted(out, key=lambda r: r[:2]):
        merged.setdefault(fid, (f, set()))[1].update(what)
    return list(merged.values())


def _spent(root, now):
    from zz_agent_tools import read
    note = read(Path(root) / "v47_pro_five" / NOTE) or {}
    return int(note.get("sent") or 0) if note.get("day") == now.date().isoformat() else 0


def collect(root, now, api, account=None, log=None, goal=None):
    """Send what is due and allowed. Returns a short report, empty when there was nothing to do."""
    import v47_pro_five as V
    import v50_big_games as v50
    import v51_sources as S
    from zz_agent_tools import write
    now = V.utc(now)
    if (config.mode(root) == "off" or not config.part(root, "collect") or api is None or not api.ready or getattr(api, "urgent_only", False)
            or not S.headroom(account, SHARE)):
        return {}
    todo, spent = due(root, now), _spent(root, now)
    if not todo or spent >= PER_DAY:
        return {}
    start, before, out = getattr(api, "calls", 0), getattr(api, "max_calls", None), {"prices": 0, "absences": 0, "line_ups": 0}
    allowed = min(PER_CYCLE, PER_DAY - spent)
    try:
        # The client itself stops at the limit, also in the middle of one match's lists.
        cap = start + allowed + getattr(api, "cycle_reserve", 0)
        api.max_calls = cap if before is None else min(before, cap)
        for f, what in todo:
            if "prices" in what and api.ready:
                out["prices"] += bool(S.refresh_odds(root, api, f, now))
            if "line-ups" in what and api.ready:
                out["line_ups"] += S.capture_lineups(root, f, now, api=api, log=log, goal=goal, with_goal=goal is not None and S.goal_mode() == "fallback", goal_part=S.LATE_GOAL_PART, league_id=v50.league_id(f), captured_by="v65_1_shadow")["checks"]
            age = S._part_age(root, str(f["fixture_id"]), "injuries", now)
            if "absences" in what and api.ready and (age is None or age >= S.INJURY_REFRESH):
                out["absences"] += len(S.collect_leg(root, f, now, api=api, job="live", league_id=v50.league_id(f), **({"log": log} if log is not None else {}))["new_parts"])
    finally:
        api.max_calls = before
        # Count requests even if a later provider call raises.
        sent = getattr(api, "calls", 0) - start
        if sent:
            write(Path(root) / "v47_pro_five" / NOTE, {"day": now.date().isoformat(), "sent": spent + sent, "at": now.isoformat()})
    return {**out, "requests": sent}
