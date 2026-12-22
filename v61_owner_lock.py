"""Lock a pair the owner named at midnight Sydney, instead of minutes before kickoff.

Owner, 23 Dec 2026: "I have asked from yesterday why it was late to confirm approved and lock?" and
"fix everything". The pair of 23 Dec was named at 20:31 the evening before. Its scores could only be
decided 25 to 20 minutes before kickoff, when one match's prices were 6 h 48 min old, so the day got no
pick. At midnight both matches had accepted prices.

From ``v59_owner_pair.LOCK_FROM``:

* the lock is made on the first run from midnight Sydney of the match day (at once when the pair is
  named later), and tried again on every run until 20 minutes before the first kickoff;
* the match grids are worked out at that moment by the same live model as every other match
  (``v52_live.leg_model``) and saved inside the decision, so nothing outside the record can change it;
* the price rules are unchanged: three bookmakers, updated within 6 hours, received within 90 minutes;
* history, model-agreement and independence checks are unchanged. There is no fallback pair;
* the two kickoffs may be any distance apart, because nothing is decided near kickoff any more;
* line-ups are used only if they are already out, which at midnight they are not.

The record is written once, sealed, and re-checked from its own contents before it is shown or graded.
Only ``v57_big_five.select`` (zz-pairs) calls ``decide``. This does not raise the chance of a hit.
"""
import numpy as np

import v56_double as base
import v59_owner_pair as owner
import website_routing as routing
from v56_double import BAD, V, distinct, market, read, seal, shape, slate, strings

VERSION = "v58-owner-midnight-1"
RULES = {"version": VERSION, "pool": owner.POOL, "from_day": owner.LOCK_FROM, "research_only": False,
         "live_change": True, "locks": "midnight Australia/Sydney, or the first run after the pair is named",
         "closes_minutes_before_first": 20, "min_books": base.RULES["min_books"],
         "max_provider_minutes": base.RULES["max_provider_minutes"],
         "max_receipt_minutes": base.RULES["max_receipt_minutes"], "min_coverage": 0., "market_weights": [0.],
         "fallback": None}
FILE = "owner_midnight_registration.json"
WORDS = {"limited history": "not enough team history", "strong model disagreement": "the model and the prices disagree too much",
         "fewer than three recent price lists": "fewer than three price lists inside the 6-hour limit"}


def registration(folder, start=None):
    path = folder / FILE
    if start is not None:
        V._once(path, seal({**RULES, "started": start.isoformat()}))
    saved = read(path)
    if not saved or not slate.intact(saved) or any(saved.get(k) != v for k, v in RULES.items()):
        raise ValueError("The midnight lock's registration failed validation")
    return saved


def rows(root, now, day):
    """The named matches as priced candidates, exactly as the live board would see them now."""
    import v47_worldwide as W
    import v52_coverage as coverage
    known = dict(V.latest_forecasts(root, now, horizon=owner.AHEAD))
    known.update(W.world_forecasts(root, now, set(known), horizon=owner.AHEAD))
    out = {}
    for f in known.values():
        if owner.matches(f, day):
            row = V.candidate(root, f, now)
            if row and row.get("probs"):
                out[str(f["fixture_id"])] = row
    if len(out) < 2:
        for row in coverage.rows(root, now, set(out)):
            if owner.matches(row["forecast"], day):
                out[str(row["forecast"]["fixture_id"])] = row
    return sorted(out.values(), key=lambda r: V.utc(r["forecast"]["kickoff_utc"]))


def forecast(root, row, now):
    """One match grid from inputs received by ``now``, in the same form as every frozen match."""
    import v51_full_evidence as F
    import v52_live as live
    model = live.leg_model(root, row, now, F.load_weights(root, as_of=now))
    return live.E._locked({**live._game_body(model, None), "locked_for": owner.POOL}, now, now)


def scan(root, now, day):
    """(games, legs, why not) for the named pair at ``now``."""
    games, legs, blocked = [], [], {}
    for row in rows(root, now, day):
        name = f"{row['forecast']['home_team']} v {row['forecast']['away_team']}"
        try:
            game = forecast(root, row, now)
            leg, why = base.leg(root, game, now, 0.)
        except BAD:
            leg, why = None, "incomplete or invalid inputs"
        if leg:
            games.append(game)
            legs.append(leg)
        else:
            blocked[name] = WORDS.get(why, why)
    return games, legs, blocked


def decide(ctx, day, folder):
    """Make the day's lock if every rule is met. Returns the slate report for the website."""
    root, now = ctx.root, ctx.now
    first = owner.first_kickoff(root, day)
    opens = owner.lock_opens(day, first)
    status = {"day": day, "pool": owner.POOL, "checked": 0, "eligible": 0, "confirmed": 0, "excluded": {},
              "status": "waiting", "opens": opens.isoformat(),
              "closes": (first - owner.LAST_LOCK).isoformat() if first else None}
    if now < opens:
        return {**status, "reason": "The named pair is saved. It locks at midnight Sydney"}
    if first is None:
        return {**status, "reason": "A named match is not in the fixture list yet"}
    if now > first - owner.LAST_LOCK:
        return {**status, "reason": "The 20-minute deadline passed without a lock"}
    active = registration(folder, now)
    games, legs, blocked = scan(root, now, day)
    status.update(checked=len(legs) + len(blocked), eligible=len(legs), excluded=blocked,
                  confirmed=sum(int(x["lineup"]) for x in legs))
    if len(legs) != 2:
        why = "; ".join(f"{k}: {v}" for k, v in blocked.items()) or "a named match has no prices yet"
        return {**status, "reason": "Trying again on the next run. " + why}
    if not distinct(legs[0]["fixture"], legs[1]["fixture"]):
        return {**status, "reason": "The two named matches share a team"}
    joint = slate.five_of(*(slate._leg_top(x["grid"]) for x in legs))
    if not joint:
        return {**status, "reason": "The five most likely lines are not exact scores"}
    issued = base.now_at_write(ctx)
    if issued < now or issued > first - owner.LAST_LOCK:
        return {**status, "reason": "The 20-minute deadline passed without a lock"}
    mass, lines = joint
    lock = seal({"legs": legs, "games": games, "lines": [strings(u, v) for _, u, v, _, _ in lines], "coverage": mass,
                 "ranking_score": mass * legs[0]["reliability"] * legs[1]["reliability"],
                 "version": VERSION, "status": "frozen", "day": day, "research_only": False, "pool": owner.POOL,
                 "registration": active["record_sha256"], "owner_pair": owner.record(day), "cutoff": now.isoformat(),
                 "issued": issued.isoformat(), "weight": 0., "trained_at": None})
    if V._once(folder / "decisions" / (day + ".json"), lock):
        ctx.ask("zz-audit", "five_results", "Check official five for " + day)
    return {**status, "status": "saved", "reason": "Five lines recorded"}


def is_lock(rec):
    return isinstance(rec, dict) and rec.get("version") == VERSION


def validate(rec, day, folder, now):
    """Reproduce the five lines from the record's own match grids and check every dated input."""
    try:
        active = registration(folder)
        if not (slate.intact(rec) and is_lock(rec) and rec["status"] == "frozen" and rec["day"] == day
                and owner.early(day) and routing.v58(day) and rec["pool"] == owner.POOL
                and rec["owner_pair"] == owner.record(day) and rec["research_only"] is False
                and rec["weight"] == 0 and rec["registration"] == active["record_sha256"]
                and len(rec["legs"]) == len(rec["games"]) == 2):
            return False
        cutoff, issued = V.utc(rec["cutoff"]), V.utc(rec["issued"])
        fa, fb = (leg["fixture"] for leg in rec["legs"])
        first = min(V.utc(f["kickoff_utc"]) for f in (fa, fb))
        if not (V.utc(active["started"]) <= cutoff <= issued <= now and distinct(fa, fb)
                and owner.lock_opens(day, first) <= cutoff and issued <= first - owner.LAST_LOCK):
            return False
        for leg, game in zip(rec["legs"], rec["games"]):
            f = leg["fixture"]
            if not (slate.intact(game) and game["record_sha256"] == leg["source"] and game["sydney_date"] == day
                    and game["status"] == "frozen" and game["prospective"] is True and owner.matches(f, day)
                    and str(f["fixture_id"]).isdecimal() and game["evidence"]["core_evidence"] is True
                    and all(game["fixture"].get(k) == v for k, v in f.items())
                    and V.utc(game["cutoff_utc"]) == V.utc(game["predicted_at_utc"]) == cutoff
                    and (not leg["lineup"] or V.utc(leg["lineup_at"]) <= cutoff)):
                return False
            if not leg["player_adjustment"] and not np.allclose(shape.grid(leg["grid"]), base.base_grid(game)[0], atol=1e-6):
                return False
            if len({market.book_key(b["bookmaker"]) for b in leg["books"]}) < RULES["min_books"]:
                return False
            for book in leg["books"]:
                updated, seen = V.utc(book["provider_update_utc"]), V.utc(book["receipt_utc"])
                if not (cutoff - RULES["max_provider_minutes"]*base.MINUTE <= updated <= seen <= cutoff
                        and seen >= cutoff - RULES["max_receipt_minutes"]*base.MINUTE):
                    return False
        a, b = (leg["grid"] for leg in rec["legs"])
        qa, qb = shape.grid(a), shape.grid(b)
        lines = shape.five_lines(a, b)
        mass = [float(qa[u]*qb[v]) for u, v in lines]
        tail = max(float(qa[~shape.EXACT].max()*qb.max()), float(qb[~shape.EXACT].max()*qa.max()))
        return (rec["lines"] == [strings(u, v) for u, v in lines] and mass[-1] > tail
                and abs(sum(mass) - rec["coverage"]) < 1e-8)
    except BAD:
        return False
