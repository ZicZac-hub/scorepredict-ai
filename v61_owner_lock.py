"""Lock a named pair at midnight Sydney, instead of minutes before kickoff.

Written for pairs the owner names. From 30 Dec 2026 the pair V65 names a day ahead (``v65_early``) locks here too.

Owner, 23 Dec 2026: "I have asked from yesterday why it was late to confirm approved and lock?" and
"fix everything". The pair of 23 Dec was named at 20:31 the evening before. Its scores could only be
decided 25 to 20 minutes before kickoff, when one match's prices were 6 h 48 min old, so the day got no
pick. At midnight both matches had accepted prices.

From ``v59_owner_pair.LOCK_FROM``:

* the lock is made on the first run from midnight Sydney of the match day (at once when the pair is
  named later), and tried again on every run until 20 minutes before the first kickoff. After that the
  day is closed: no lock and no further try;
* each named match must be exactly one active fixture in the newest list, with these teams in this
  order (``v59_owner_pair.resolve``). A called-off, moved, swapped or doubled match is refused even if
  an older forecast of it still exists;
* the match grids are worked out at that moment by the same live model as every other match
  (``v52_live.leg_model``) and saved inside the decision, so nothing outside the record can change it;
* the price rules are unchanged: three bookmakers, updated within 6 hours, received within 90 minutes.
  The grid is made from exactly the lists that pass (``v62_prices``): a refused list has no effect;
* history, model-agreement and independence checks are unchanged. There is no fallback pair;
* the two kickoffs may be any distance apart, because nothing is decided near kickoff any more;
* line-ups are used only if they are already out, which at midnight they are not;
* from 1 Jan 2027 the official lock is made only after Claude has checked both matches, or half an hour later without that check
  (``claude_first``). The check has no weight: it moves the minute of the lock and nothing else.

The record is written once, sealed, and re-checked from its own contents before it is shown or graded.
Only ``v57_big_five.select`` (zz-pairs) calls ``decide``. This does not raise the chance of a hit.

Version 2 (23 Dec 2026) added the fixture check, the accepted-lists rule and the stored proof. Version 1
never made a lock; its reader stays for a record made before version 2 was registered.
"""
import claude_first
import v56_double as base
import v59_owner_pair as owner
import v62_official as official
import v62_prices as pricing
import v63_double as hybrid
import v63_inputs as inputs
import v65_adapters as adapters
import v65_double as v65
import website_routing as routing
from v56_double import BAD, V, distinct, read, seal, shape, slate, strings

VERSION = "v58-owner-midnight-2"
RULES = {"version": VERSION, "pool": owner.POOL, "from_day": owner.LOCK_FROM, "research_only": False,
         "live_change": True, "locks": "midnight Australia/Sydney, or the first run after the pair is named",
         "closes_minutes_before_first": 20, "min_books": base.RULES["min_books"],
         "max_provider_minutes": base.RULES["max_provider_minutes"],
         "max_receipt_minutes": base.RULES["max_receipt_minutes"], "min_coverage": 0., "market_weights": [0.],
         "fallback": None}
FILE = "owner_midnight_registration_2.json"
FIRST = {"version": "v58-owner-midnight-1", "file": "owner_midnight_registration.json"}
WORDS = {"limited history": "not enough team history", "strong model disagreement": "the model and the prices disagree too much",
         "fewer than three recent price lists": "fewer than three price lists inside the time limits",
         pricing.PROVIDER_EXPIRED: "fewer than three price lists inside the 6-hour limit",
         pricing.RECEIPT_EXPIRED: "the prices were downloaded more than 90 minutes ago",
         pricing.MISSING: "no prices yet"}


def registration(folder, start=None, version=VERSION):
    first = version == FIRST["version"]
    path, rules = folder / (FIRST["file"] if first else FILE), {**RULES, "version": version}
    if start is not None:
        V._once(path, seal({**rules, "started": start.isoformat()}))
    saved = read(path)
    if not saved or not slate.intact(saved) or any(saved.get(k) != v for k, v in rules.items()):
        raise ValueError("The midnight lock's registration failed validation")
    return saved


def rows(root, now, day, found=None):
    """The named matches as priced candidates: the listed fixture, the newest forecast of that same
    fixture at its current kickoff, and only the price lists the lock accepts. From ``v63_inputs.FROM_DAY``
    that also holds for the win/draw/win, totals and both-teams-to-score prices behind the match model."""
    import v47_worldwide as W
    listed = {str(f["fixture_id"]): f for _, f, why in owner.resolve(root, now, day, *owner._other(found)) if f is not None}
    known, plain = V.latest_forecasts(root, now, horizon=owner.AHEAD), None
    out = []
    for fid, f in listed.items():
        forecast = known.get(fid)
        # A forecast made for an earlier kickoff or other teams is superseded, not reused.
        if (forecast is None or V.utc(forecast["kickoff_utc"]) != V.utc(f["kickoff_utc"])
                or any(str(forecast.get(k)) != str(f.get(k)) for k in ("home_team_id", "away_team_id"))):
            if plain is None:
                plain = W.world_forecasts(root, now, set(), horizon=owner.AHEAD)
            forecast = plain.get(fid)
        if forecast is None:
            continue
        market = pricing.consensus(pricing.for_fixture(root, forecast, now))
        support = {"support": inputs.gather(root, forecast, now)} if market and inputs.wanted(day) else {}
        row = V.candidate(root, forecast, now, market=market, **support) if market else None
        if row and support:
            row.update(support)
        out.append(row if row and row.get("probs") else {"forecast": forecast, "probs": None})
    return sorted(out, key=lambda r: (V.utc(r["forecast"]["kickoff_utc"]), str(r["forecast"]["fixture_id"])))


def forecast(root, row, now):
    """One match grid from inputs received by ``now``, in the same form as every frozen match."""
    import v51_full_evidence as F
    import v52_live as live
    support, weights = row.get("support"), F.load_weights(root, as_of=now)
    if support:
        model = live.leg_model(root, row, now, inputs.weights(weights), support=support)
        model["support"] = inputs.proof(support, model)
    else:
        model = live.leg_model(root, row, now, weights)
    return live.E._locked({**live._game_body(model, None), "locked_for": owner.POOL}, now, now)


def scan(root, now, day, found=None):
    """(games, legs, why not) for the named pair at ``now``, or for the unofficial pair ``found``."""
    games, legs, blocked = [], [], {}
    fixtures = {}
    for game, f, why in owner.resolve(root, now, day, *owner._other(found)):
        name = f"{game['home_team']} v {game['away_team']}"
        if f is None:
            blocked[name] = why[1]
        else:
            fixtures[str(f["fixture_id"])] = name
    for row in rows(root, now, day, *owner._other(found)) if not blocked else ():
        name = fixtures.pop(str(row["forecast"]["fixture_id"]), None)
        if name is None:
            continue                              # not one of the two listed fixtures
        try:
            checked = pricing.for_fixture(root, row["forecast"], now)
            if not checked["ok"] or not row.get("probs"):
                blocked[name] = WORDS.get(checked["state"], WORDS["fewer than three recent price lists"])
                continue
            game = forecast(root, row, now)
            leg, why = base.leg(root, game, now, 0., proof=True)
            if leg:
                why = official.check_leg(leg, game, now) or inputs.wanted(day) and inputs.problem(game, now)
                leg = None if why else leg
        except BAD:
            leg, why = None, "incomplete or invalid inputs"
        if leg:
            games.append(game)
            legs.append(leg)
        else:
            blocked[name] = WORDS.get(why, why)
    for name in fixtures.values() if not blocked else ():
        blocked[name] = "no forecast for its current kick-off yet"
    return games, legs, blocked


def _when(value):
    """"Fri 25 Dec 23:00" in Sydney. A kick-off just after midnight opens the lock the evening before."""
    from zoneinfo import ZoneInfo
    at = V.utc(value).astimezone(ZoneInfo("Australia/Sydney"))
    return f"{at:%a} {at.day} {at:%b %H:%M}"


def claude_look(ctx, day, legs, now, opens, first):
    """What Claude has found for the two matches (``claude_first``), or None when this day's lock does not wait for him.

    Nothing here may cost a lock: any fault means that the lock goes on."""
    try:
        if not claude_first.on(ctx.root, day, getattr(ctx, "env", None)):
            return None
        fixtures = [leg["fixture"] for leg in legs]
        expires = [pricing.for_fixture(ctx.root, f, now)["expires"] for f in fixtures]
        last = claude_first.until(opens, (first - owner.LAST_LOCK, claude_first.LEAVE), *((at, claude_first.PRICES) for at in expires))
        return claude_first.look(ctx.root, day, fixtures, now, last)
    except BAD + (OSError, AttributeError):
        return None


def decide(ctx, day, folder):
    """Make the day's lock if every rule is met. Returns the slate report for the website."""
    root, now = ctx.root, ctx.now
    first = owner.first_kickoff(root, day)
    opens = owner.lock_opens(day, first)
    status = {"day": day, "pool": owner.POOL, "checked": 0, "eligible": 0, "confirmed": 0, "excluded": {},
              "status": "waiting", "phase": official.WAITING_FOR_DATA, "retry": True, "opens": opens.isoformat(),
              "closes": (first - owner.LAST_LOCK).isoformat() if first else None}
    closed = {**status, "status": "closed", "phase": official.EXPIRED, "retry": False,
              "reason": "The 20-minute deadline passed without a lock"}
    if first is not None and now > first - owner.LAST_LOCK:
        return closed
    if now < opens:
        return {**status, "phase": official.REQUESTED, "reason": f"The named pair is saved. It locks from {_when(opens)}"
                + (f" to {_when(first - owner.LAST_LOCK)}" if first else "") + " Sydney time"}
    if first is None:
        missing = [why[1] for _, f, why in owner.resolve(root, now, day) if f is None]
        return {**status, "reason": "Trying again on the next run. " + "; ".join(missing)}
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
    checked = claude_look(ctx, day, legs, now, opens, first)
    if checked and checked["state"] == "waiting":
        return {**status, "reason": claude_first.why(checked)}
    protocol = hybrid.active(folder, day, now)
    release = v65.active(root, folder, day, now, getattr(ctx, "env", None)) if protocol else None
    if release:                                  # asked before the moment of issue, so that moment stays the last step
        blended, chosen_weights = [hybrid.blend(x) for x in legs], v65.weights(root)
        answers = v65.answers_for(adapters.Second(root, now), blended, v65.league_ids(root, day, blended, games))
    issued = base.now_at_write(ctx)
    if issued < now or issued > first - owner.LAST_LOCK:
        return closed
    mass, lines = joint
    policy = inputs.stamp(folder, day, now)
    lock = seal({"legs": legs, "games": games, "lines": [strings(u, v) for _, u, v, _, _ in lines], "coverage": mass,
                 "ranking_score": mass * legs[0]["reliability"] * legs[1]["reliability"],
                 "version": VERSION, "status": "frozen", "day": day, "research_only": False, "pool": owner.POOL,
                 "input_rules": official.VERSION, **({"input_policy": policy} if policy else {}),
                 "registration": active["record_sha256"], "owner_pair": owner.record(day), "cutoff": now.isoformat(),
                 "issued": issued.isoformat(), "weight": 0., "trained_at": None})
    lock = hybrid.promote(lock, protocol, named=True)
    least, reached = owner.floor(day), lock is None or lock["coverage"]
    if lock is not None and release:
        lock = v65.promote(lock, release, chosen_weights, answers, version=v65.NAMED)
    if lock is None:
        return {**status, "reason": "A folded score could outrank a line"}
    if min(reached, lock["coverage"]) < least:   # only a pair V65 named itself has a floor
        return {**status, "reason": f"Trying again on the next run. The five lines are worth {min(reached, lock['coverage']):.2%}, the least is {least:.0%}"}
    result = publishable(ctx, folder, day, lock, lambda rec: validate(rec, day, folder, issued, root=root))
    if checked and result["status"] == "saved":
        try:
            claude_first.keep(root, day, checked, lock.get("record_sha256"))
            result = {**result, "reason": f"{result['reason']}. {claude_first.said(checked)}"}
        except BAD + (OSError,):                 # the five are saved: a note beside them may fail
            pass
    return {**status, **result}


def publishable(ctx, folder, day, lock, valid):
    """Write one decision and say what really happened to it. Used for every official pool."""
    if not valid(lock):
        ctx.issue("five_record", day, f"The new five for {day} failed its own checks and was not saved", "zz-pairs", "fail")
        return {"status": "waiting", "phase": official.INVALID, "reason": "The new decision failed its own checks and was not saved"}
    got = official.record_once(folder / "decisions" / (day + ".json"), lock, valid)
    if got in ("conflict", "invalid"):
        text = ("another decision for this day is already saved. It stays, and the new one was dropped" if got == "conflict"
                else "the file already saved for this day failed its checks. It is kept for investigation")
        ctx.issue("decision_" + got, day, f"Official five for {day}: {text}", "zz-pairs", "fail")
        return {"status": got, "phase": official.CONFLICT if got == "conflict" else official.INVALID, "retry": False,
                "reason": text[0].upper() + text[1:]}
    if got == "written":
        ctx.ask("zz-audit", "five_results", "Check official five for " + day)
    return {"status": "saved", "phase": official.LOCALLY_SAVED, "retry": False, "reason": "Five lines recorded"}


def is_lock(rec):
    return isinstance(rec, dict) and rec.get("version") in (VERSION, FIRST["version"], hybrid.NAMED, v65.NAMED)


def _made_before_second(folder, rec):
    """A version 1 record counts only if it was issued before version 2 took over."""
    later = read(folder / FILE)
    return later is None or V.utc(rec["issued"]) < V.utc(later["started"])


def validate(rec, day, folder, now, root=None):
    """Reproduce the five lines from the record's own match grids and check every dated input.

    ``root``: also compare the accepted prices with the stored price archive (writer and audit)."""
    try:
        least = owner.floor(day)                 # both engines' five lines, as the automatic rule asks
        rec = hybrid.unwrap(v65.unwrap(rec, folder, day, least=least), folder, day, VERSION, named=True, least=least)
        first_version = rec.get("version") == FIRST["version"]
        active = registration(folder, version=rec.get("version")) if is_lock(rec) else {}
        if not (slate.intact(rec) and is_lock(rec) and rec["status"] == "frozen" and rec["day"] == day
                and owner.early(day) and routing.v58(day) and rec["pool"] == owner.POOL
                and rec["owner_pair"] == owner.record(day) and rec["research_only"] is False
                and rec["weight"] == 0 and rec["registration"] == active["record_sha256"]
                and len(rec["legs"]) == len(rec["games"]) == 2
                and (_made_before_second(folder, rec) if first_version else rec["input_rules"] == official.VERSION)):
            return False
        cutoff, issued = V.utc(rec["cutoff"]), V.utc(rec["issued"])
        fa, fb = (leg["fixture"] for leg in rec["legs"])
        first = min(V.utc(f["kickoff_utc"]) for f in (fa, fb))
        if not (V.utc(active["started"]) <= cutoff <= issued <= now and distinct(fa, fb)
                and V.utc(fa["kickoff_utc"]) <= V.utc(fb["kickoff_utc"])
                and owner.lock_opens(day, first) <= cutoff and issued <= first - owner.LAST_LOCK):
            return False
        strict = not first_version and inputs.in_force(folder, rec)
        for leg, game in zip(rec["legs"], rec["games"]):
            f = leg["fixture"]
            if strict and (inputs.problem(game, cutoff) or root is not None and inputs.archive_problem(root, game, cutoff)):
                return False
            if not (slate.intact(game) and game["record_sha256"] == leg["source"] and game["sydney_date"] == day
                    and game["status"] == "frozen" and game["prospective"] is True and owner.matches(f, day)
                    and f["provider"] == "API-Football"
                    and str(f["fixture_id"]).isdecimal() and game["evidence"]["core_evidence"] is True
                    and all(game["fixture"].get(k) == v for k, v in f.items())
                    and V.utc(game["cutoff_utc"]) == V.utc(game["predicted_at_utc"]) == cutoff):
                return False
            if official.book_problem(leg["books"], cutoff) or not 0 <= float(leg["gap"]) <= official.MAX_GAP:
                return False
            if first_version:
                if leg["player_adjustment"] and not leg["lineup"] or leg["lineup"] and V.utc(leg["lineup_at"]) > cutoff:
                    return False
                if not leg["player_adjustment"] and not base.np.allclose(shape.grid(leg["grid"]), base.base_grid(game)[0], atol=1e-6):
                    return False
            elif official.check_leg(leg, game, cutoff) or root is not None and official.sources_problem(root, leg, cutoff):
                return False
        return same_lines(rec)
    except BAD + (OSError,):
        return False


def same_lines(rec, least=0.):
    """The five lines, their order, their mass and the ranking figure, worked out again from the grids."""
    a, b = (leg["grid"] for leg in rec["legs"])
    qa, qb = shape.grid(a), shape.grid(b)
    lines = shape.five_lines(a, b)
    mass = [float(qa[u]*qb[v]) for u, v in lines]
    tail = max(float(qa[~shape.EXACT].max()*qb.max()), float(qb[~shape.EXACT].max()*qa.max()))
    return (rec["lines"] == [strings(u, v) for u, v in lines] and len({tuple(x) for x in rec["lines"]}) == 5
            and mass[-1] > tail and sum(mass) >= least and abs(sum(mass) - rec["coverage"]) < 1e-8
            and abs(sum(mass)*rec["legs"][0]["reliability"]*rec["legs"][1]["reliability"] - rec["ranking_score"]) < 1e-6)
