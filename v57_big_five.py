"""Official daily five. V58 uses the worldwide last-call rules from the evening of 22 Dec 2026.
Keep the same writer and directory to prevent duplicate official picks.
The following historical description applies to V57 only.

Owner's decision, 21 Dec 2026 20:16 (Sydney): "If everything is in big league then start
predicting big league ... do deep research and start making big league predictions from now
and for tomorrow as well." From ``website_routing.V56_FROM_DAY`` (22 Dec 2026) the website's
daily exact five is this engine's decision for that Sydney day. A day without a qualifying
big-league pair has no official pick (no fallback, owner 21 Dec 2026).

What is the same as V56 (``v56_double``): one decision per Sydney day, five lines, two
different fixtures kicking off within 20 minutes of each other, decided 20-45 minutes before
the first kickoff from frozen V52 match grids, at least three bookmakers with recent prices,
the same per-match model (frozen V52 grid, half of the xG/totals adjustment, the trained
market weight, the player-absence tilt once an API-Football line-up is confirmed) and the
same 5% coverage floor. Write-once, sealed, independently re-validated before it is shown.

What V57 changes:

* Pool: both matches from the Champions League, Europa League, Conference League or the
  top five leagues (``v50_big_games.BIG``). These are the competitions where API-Football
  delivers injuries, player statistics, its own prediction and measured xG for every match
  (19-21 Dec 2026: every big-league game had them; 86% of the other games had no injury feed).
* Line-ups: it waits for both confirmed line-ups, takes one confirmed line-up from 30 minutes
  before kickoff (as V56), and from ``LAST_CALL`` minutes before kickoff decides with what it
  has, so a pick is not lost because the scheduler's next run would be after the 20-minute
  deadline. A leg without a confirmed line-up keeps V56's 0.80 reliability discount.
* Late line-ups for big-league candidates are requested by the live loop (``collect``), and
  ``window_open`` lets the live loop wake the agents every few minutes while a decision is due.

Only the zz-pairs worker writes decisions. Its own registration (``exact_five_big``) is
sealed at the first run; V56's registration and records are untouched.
"""
from datetime import date, timedelta
from pathlib import Path

import v50_big_games as v50
import v56_double as base
import v59_owner_pair as owner
import v61_owner_lock as midnight
import v62_official as official
import v62_prices as pricing
import v63_double as hybrid
import v63_inputs as inputs
import v65_adapters as adapters
import v65_double as v65
import website_routing as routing
from v56_double import (BAD, MINUTE, WEIGHTS, V, distinct, leg, market, read, reply, seal, settle,
                        shape, slate, sources, strings)
from zz_agent_tools import (BIG_FIVE_DIR, BIG_LEAGUE_IDS, DIR, FIVE_TASKS, big_five_window_open,
                            priority_room)

VERSION = "v57-big-five-1"
FOLDER = BIG_FIVE_DIR
LAST_CALL = 25            # minutes before the first kickoff: decide with the line-ups known by then
RULES = {**base.RULES, "version": VERSION, "pool": "big_leagues", "leagues": sorted(v50.BIG),
         "last_call_minutes": LAST_CALL}
PRIMARY = {**base.SHADOW_RULES, "version": "v58-primary-1", "pool": "every_league",
           "research_only": False, "live_change": True, "from_day": routing.V58_FROM_DAY,
           "named_pair_override": True}


def primary_registration(root, *, start=None):
    path = folder(root) / "v58_live_registration.json"
    if start is not None:
        if start < V.utc(routing.V58_START_UTC):
            raise ValueError("Before V58 deployment")
        V._once(path, seal({**PRIMARY, "started": start.isoformat()}))
    saved = read(path)
    if not saved or not slate.intact(saved) or any(saved.get(k) != v for k, v in PRIMARY.items()):
        raise ValueError("V58 registration failed validation")
    return saved


BIG_IDS = frozenset(v50.BIG)
if BIG_IDS != BIG_LEAGUE_IDS:          # the live loop's cheap check must use the same leagues
    raise ImportError("zz_agent_tools.BIG_LEAGUE_IDS differs from v50_big_games.BIG")


def folder(root):
    return Path(root) / DIR / FOLDER


def is_big(fixture):
    """Both the stored flag and the league id must say big (UEFA or a top-five league)."""
    try:
        return fixture.get("big") is True and v50.league_id(fixture) in BIG_IDS
    except BAD:
        return False


def pool_of(day):
    return owner.POOL if owner.pair(day) else ("every_league" if routing.v58(day) else "big_leagues")


def allowed(fixture, day):
    """Before V58 only big games. An explicitly named pair always takes priority."""
    return owner.matches(fixture, day) if owner.pair(day) else (routing.v58(day) or is_big(fixture))


def floor(day):
    """V57's 5% floor chooses between pairs. A pair the owner named is not chosen by it; one V65 named is."""
    return owner.floor(day) if owner.pair(day) else RULES["min_coverage"]


def candidates(root, now, day):
    """V56's frozen, prospective, untampered candidates, limited to the day's pool."""
    for ko, rec in base.candidates(root, now, day):
        if allowed(rec["fixture"], day):
            yield ko, rec


def ready(a, b, lead):
    """Line-up rule: both confirmed; or one from 30 minutes; or anything from ``LAST_CALL``."""
    both, one = a["lineup"] and b["lineup"], a["lineup"] or b["lineup"]
    return bool(both or (one and lead <= 30*MINUTE) or lead <= LAST_CALL*MINUTE)


def scan(root, now, day, weight, *, checklist=None):
    """Priced legs and the reasons for every other match. For V58's official days a match forecast must
    also have been made from accepted prices at its own cutoff, and the match must still stand as listed."""
    blocked, legs = {}, []
    strict = routing.v58(day) and now >= V.utc(routing.V58_START_UTC)
    clean = strict and inputs.wanted(day)       # the match forecast made from accepted prices only
    listed = official.newest_rows(root) if strict else None
    for ko, rec in candidates(root, now, day):
        try:
            reason = strict and (official.fixture_problem(root, rec["fixture"], now, listed) or official.engine_problem(rec)
                                 or pricing.frozen_grid_problem(root, rec))
            item, game = None, rec
            if not reason and clean:
                game, reason = inputs.repaired(rec)
                reason = reason or official.engine_problem(game) or inputs.problem(game, V.utc(rec["cutoff_utc"]))
            if not reason:
                item, reason = leg(root, game, now, weight, proof=bool(strict))
            if checklist is not None:
                import v65_evidence
                checklist[str(rec["fixture"]["fixture_id"])] = v65_evidence.late_row(game or rec, item, now)
            if item:
                item["fixture"]["big"] = rec["fixture"].get("big")
                legs.append((ko, item, slate._leg_top(item["grid"])))
            else:
                blocked[reason] = blocked.get(reason, 0) + 1
        except BAD:
            blocked["incomplete or invalid inputs"] = blocked.get("incomplete or invalid inputs", 0) + 1
    report = {"day": day, "checked": len(legs)+sum(blocked.values()), "eligible": len(legs),
              "confirmed": sum(int(x[1]["lineup"]) for x in legs), "excluded": blocked, "pool": pool_of(day)}
    return legs, report


def rank(legs, now, least=RULES["min_coverage"]):
    best, skipped = None, {}
    def skip(why):
        skipped[why] = skipped.get(why, 0) + 1
    for i, (ka, a, ta) in enumerate(sorted(legs, key=lambda row: row[0])):
        for kb, b, tb in sorted(legs, key=lambda row: row[0])[i+1:]:
            if not distinct(a["fixture"], b["fixture"]) or kb-ka > 20*MINUTE:
                skip("No two big-league matches close enough together")
                continue
            if not 20*MINUTE <= ka-now <= 45*MINUTE:
                skip("Waiting for the 45-minute decision window")
                continue
            if not ready(a, b, ka-now):
                skip("Waiting for confirmed lineups")
                continue
            joint = slate.five_of(ta, tb)
            if not joint or joint[0] < least:
                skip("Five-line coverage below the research threshold")
                continue
            mass, lines = joint
            score = mass*a["reliability"]*b["reliability"]
            if best is None or score > best["ranking_score"]:
                best = {"legs": [a, b], "lines": [strings(u, v) for _, u, v, _, _ in lines],
                        "coverage": mass, "ranking_score": score}
    why = max(skipped, key=skipped.get) if skipped else "Waiting for two eligible big-league matches"
    return best, why


def collect(root, now, api, log, account):
    """Late line-ups for big-league candidates (at most four requests a cycle; the shared
    capture step never asks twice inside its retry interval or once both elevens are stored).
    These are the official pick's requests: they run with the client's priority flag and may
    use the account up to ``zz_agent_tools.PRIORITY_RESERVE`` requests before its limit."""
    report = {"asked": 0, "saved": 0}
    if not account or not account.get("limit_day") or account.get("used_today") is None:
        return report
    room = priority_room(account)          # the official pick: up to the last 200 requests of the day
    cap = api.calls + room if room is not None else 0
    before_flag = getattr(api, "priority", False)
    try:
        api.priority = True
        return _collect(root, now, api, log, cap, report)
    finally:
        api.priority = before_flag


def _collect(root, now, api, log, cap, report):
    for day in base.days(now):
        if official.path_of(root, day).exists():
            continue
        if owner.early(day):
            first = owner.first_kickoff(root, day)
            if first is None or sources.receipt_time(api, now) > first - 20*MINUTE:
                continue                  # the named pair is closed; its later match needs no late line-up
        games = sorted(candidates(root, now, day), key=lambda r: r[0])
        for ko, r in games:
            if report["asked"] >= 4 or not api.ready or api.calls >= cap:
                return report
            f = r["fixture"]
            if ko - sources.receipt_time(api, now) < 21*MINUTE:
                continue
            if not any(abs(ko-t) <= 20*MINUTE and distinct(f, other["fixture"]) for t, other in games):
                continue
            before = api.calls
            receipt = sources.capture_lineups(root, f, now, api=api, log=log, with_goal=False,
                                              league_id=f.get("league_id"), captured_by="v57",
                                              cutoff=ko - 20*MINUTE)
            report["asked"] += api.calls-before
            report["saved"] += int("lineups" in receipt["new_parts"])
    return report


def window_open(root, now):
    """True while a big-league pick may be due (see ``zz_agent_tools.big_five_window_open``)."""
    return big_five_window_open(root, now)


def early_pair(root, now, day):
    """Reuse the website preview for diagnostics only. Never feed it to rank or validate."""
    from v56_official import outlook
    try:
        preview = outlook(root, now, day)
        if not preview:
            return None
        first = min(V.utc(g["kickoff_utc"]) for g in preview["fixtures"])
        if first - now <= 60*MINUTE:
            return None
        return {"preview_only": True, "pairs": preview["pairs"],
                "fixture_ids": [g["fixture_id"] for g in preview["fixtures"]],
                "coverage": preview["coverage"], "as_of": preview["as_of"],
                "checks_from": (first - 60*MINUTE).isoformat(),
                "decides_from": preview["decides_from"], "decides_by": preview["decides_by"]}
    except BAD + (OSError,):
        return None


def inspect_inputs(ctx):
    reports = []
    for day in base.days(ctx.now):
        if not (folder(ctx.root) / "decisions" / (day + ".json")).exists():
            report = scan(ctx.root, ctx.now, day, 0.)[1]
            if not report["checked"]:
                report["early_pair"] = early_pair(ctx.root, ctx.now, day)
            reports.append(report)
    n = sum(s["checked"] for s in reports)
    ready_now = sum(s["eligible"] for s in reports)
    previews = sum(s["early_pair"]["pairs"] for s in reports if s.get("early_pair"))
    return reply(f"Checked {n} candidate matches near kickoff, {ready_now} met the history and price rules"
                 + (f" · {previews} provisional pair(s) before final checks" if previews else ""),
                 slates=reports, pool=pool_of(V.sydney_day(ctx.now)))


def select(ctx):
    """The only decision writer. Never issues yesterday's pick or replaces an earlier one."""
    root, now = ctx.root, ctx.now
    path = folder(root) / "registration.json"
    V._once(path, seal({**RULES, "started": now.isoformat()}))
    registration = read(path)
    if not slate.intact(registration) or any(registration.get(k) != v for k, v in RULES.items()):
        raise ValueError("V57 registration does not match")
    started = V.utc(registration["started"])
    if started > now:
        raise ValueError("V57 starts after this cutoff")
    if now >= V.utc(routing.V58_START_UTC):
        primary_registration(root, start=now)
    d = date.fromisoformat(V.sydney_day(started))
    today = date.fromisoformat(V.sydney_day(now))
    while d < today:
        p = folder(root) / "decisions" / (d.isoformat() + ".json")
        if not p.exists():
            V._once(p, seal({"day": d.isoformat(), "status": "skipped",
                             "version": PRIMARY["version"] if routing.v58(d) else VERSION,
                             "closed": now.isoformat(),
                             "reason": ("The owner's pair did not pass the checks before the deadline"
                                        if owner.by(d.isoformat()) == "owner" else
                                        "No qualifying pair locked before the deadline")}))
        d += timedelta(days=1)
    slates = []
    for day in base.days(now):
        p = folder(root) / "decisions" / (day + ".json")
        if p.exists():
            found = official.state(root, day, now)
            if found["state"] == official.INVALID:
                ctx.issue("five_record", day, f"The saved official five for {day} failed its checks. It is kept, "
                          "not replaced, and is not a pick", "zz-pairs", "fail")
            slates.append({"day": day, "status": {official.INVALID: "invalid", official.SKIPPED: "skipped"}.get(found["state"], "saved"),
                           "phase": found["state"], "retry": False, "reason": found["reason"], "pool": pool_of(day)})
            continue
        if owner.early(day):          # a named pair locks at midnight Sydney (owner, 23 Dec 2026)
            slates.append(midnight.decide(ctx, day, folder(root)))
            continue
        primary = routing.v58(day) and now >= V.utc(routing.V58_START_UTC)
        active = primary_registration(root, start=now) if primary else registration
        input_reg = official.registration(folder(root), start=now) if primary else None
        weight, trained_at = (0., None) if primary else base.prior(ctx, day)
        protocol = hybrid.active(folder(root), day, now) if primary else None
        release = v65.active(root, folder(root), day, now, getattr(ctx, "env", None)) if protocol else None
        if release:
            import v65_evidence
            checklist = {}
            legs, status = scan(root, now, day, weight, checklist=checklist)
        else:
            legs, status = scan(root, now, day, weight)
        if release:
            second, chosen_weights = adapters.Second(root, now), v65.weights(root)
            best, answers, reason = v65_evidence.late_rank(root, day, legs, now, floor(day), second, chosen_weights, checklist)
        elif protocol:
            best, reason = hybrid.rank(legs, now, floor(day))
        elif primary:
            best, reason = base.rank(legs, now, shadow=True, least=floor(day))
        else:
            best, reason = rank(legs, now, floor(day))
        if not best:
            if not status["checked"]:
                early = early_pair(root, now, day)
                if early:
                    status["early_pair"] = early
                    reason = (f"Early eligibility · {early['pairs']} provisional pair(s), "
                              f"first preview {early['coverage']:.2%}. Final checks from {early['checks_from']}")
            if status["eligible"] < 2 and status["excluded"]:
                reason = (f"Waiting for {'both named' if owner.pair(day) else 'two eligible'} matches. Main exclusion — "
                          + max(status["excluded"], key=status["excluded"].get))
            if protocol:
                try:
                    hybrid.note_check(folder(root), status, reason, now)
                except (*BAD, OSError):
                    ctx.issue("v63_selector", day, "Could not save why no pair qualified", "zz-pairs")
            slates.append({**status, "status": "waiting", "reason": reason})
            continue
        trial = None
        if protocol:
            try:
                trial, _ = hybrid.shadow_rank(legs, now, floor(day))
            except BAD:
                ctx.issue("v63_selector", day, "Could not rank the research pairs", "zz-pairs")
        issued = now_at_write(ctx)
        first = min(V.utc(i["fixture"]["kickoff_utc"]) for i in best["legs"])
        if issued < now or issued > first-20*MINUTE:
            slates.append({**status, "status": "waiting", "reason": "The 20-minute deadline passed"})
            continue
        policy = inputs.stamp(folder(root), day, now) if primary else None
        lock = seal({**best, "version": active["version"], "status": "frozen", "day": day,
                     "research_only": not primary, "pool": pool_of(day), "registration": active["record_sha256"],
                     **({"owner_pair": owner.record(day)} if owner.pair(day) else {}),
                     **({"input_rules": input_reg["version"]} if input_reg else {}),
                     **({"input_policy": policy} if policy else {}),
                     "cutoff": now.isoformat(), "issued": issued.isoformat(), "weight": weight,
                     "trained_at": trained_at})
        lock = reference = hybrid.promote(lock, protocol)
        if release:
            lock = v65.promote(reference, release, chosen_weights, answers)
        slates.append({**status, **midnight.publishable(ctx, folder(root), day, lock, lambda rec, day=day: validate(
            root, rec, day, registration, issued, archive=True))})
        if trial and slates[-1]["status"] == "saved" and read(p) == lock:
            try:
                hybrid.save_trial(folder(root), reference, trial, {k: status[k] for k in ("checked", "eligible", "confirmed", "excluded")})
            except (ValueError, OSError):
                ctx.issue("v63_selector", day, "Could not save the research pair", "zz-pairs")
        if release and slates[-1]["status"] == "saved" and read(p) == lock:
            try:                                 # research after the lock: V65's own choice of a pair in this window
                other = v65.alternative(root, day, legs, now, floor(day), second, chosen_weights)
                if other:
                    V._once(Path(root) / DIR / "v65" / "pairs" / (day + ".json"), seal(dict(
                        version="v65-pair-study-1", research_only=True, day=day, cutoff=lock["cutoff"], issued=lock["issued"],
                        official_sha256=lock["record_sha256"], alternative=other)))
            except (*BAD, OSError):
                ctx.issue("v65_selector", day, "Could not save V65's own choice of a pair", "zz-pairs")
    return reply(" · ".join(s["reason"] for s in slates), slates=slates, started=registration["started"],
                 pool=pool_of(V.sydney_day(now)), version=PRIMARY["version"] if now >= V.utc(routing.V58_START_UTC) else VERSION)


def now_at_write(ctx):
    return base.now_at_write(ctx)


def input_rules(root, rec):
    """True when the record was made under the V62 input rules, False for an earlier one. A record that
    names other rules, or none although they were already in force, is refused."""
    known = official.registration(folder(root))
    if rec.get("input_rules") is None:
        if known and V.utc(rec["cutoff"]) >= V.utc(known["started"]):
            raise ValueError("made after the input rules without them")
        return False
    if not known or rec["input_rules"] != known["version"] or V.utc(rec["cutoff"]) < V.utc(known["started"]):
        raise ValueError("unknown input rules")
    return True


def validate(root, rec, day, registration, now, *, archive=False):
    """Independently reproduce the five lines and verify dated source references. ``archive``: also
    compare the prices with the stored price files (the writer and the audit do)."""
    if not isinstance(rec, dict):
        return False
    try:                                         # every V65 field first, then V63's lock inside it as before
        rec = v65.unwrap(rec, folder(root), day, least=floor(day))
    except BAD + (OSError,):
        return False
    if midnight.is_lock(rec):
        return midnight.validate(rec, day, folder(root), now, root=root if archive else None)
    try:
        rec = hybrid.unwrap(rec, folder(root), day, PRIMARY["version"], least=floor(day))
    except BAD:
        return False
    if owner.early(day) and rec.get("status") != "skipped":
        return False                  # a named day has one way to lock, and this is not it
    primary = routing.v58(day) and (day > routing.V58_FROM_DAY or V.utc(rec.get("cutoff") or rec["closed"]) >= V.utc(routing.V58_START_UTC))
    rules = PRIMARY if primary else RULES
    if primary:
        try:
            registration = primary_registration(root)
        except BAD:
            return False
    if (not slate.intact(rec) or rec["day"] != day or rec["version"] != rules["version"]
            or not slate.intact(registration) or any(registration.get(k) != v for k, v in rules.items())
            or day < V.sydney_day(registration["started"])):
        return False
    if rec["status"] == "skipped":
        return day < V.sydney_day(rec["closed"]) and V.utc(rec["closed"]) <= now
    cutoff, issued = V.utc(rec["cutoff"]), V.utc(rec["issued"])
    if (rec["status"] != "frozen" or rec["research_only"] is not (not primary) or len(rec["legs"]) != 2
            or rec.get("pool") != pool_of(day) or rec.get("owner_pair") != owner.record(day)
            or not V.utc(registration["started"]) <= cutoff <= issued <= now
            or rec["registration"] != registration["record_sha256"] or rec["weight"] not in rules["market_weights"]
            or (rec["weight"] and V.utc(rec["trained_at"]) > cutoff)):
        return False
    try:
        strict = primary and input_rules(root, rec)
        clean = strict and inputs.in_force(folder(root), rec)
    except BAD:
        return False
    a, b = rec["legs"]
    fa, fb = a["fixture"], b["fixture"]
    first, last = (V.utc(f["kickoff_utc"]) for f in (fa, fb))
    if (not distinct(fa, fb) or not 0 <= (last-first)/MINUTE <= 20 or last > cutoff+60*MINUTE
            or not first-rules["minutes_before_first"][1]*MINUTE <= cutoff <= issued <= first-20*MINUTE
            or not ready(a, b, first-cutoff)):
        return False
    for item in (a, b):
        f = item["fixture"]
        fid = str(f["fixture_id"])
        if not fid.isdecimal() or V.sydney_day(f["kickoff_utc"]) != day:
            return False
        r = read(Path(root) / V.OUT_NAME / "v52_game_sets" / day / (fid + ".json"))
        if (not slate.intact(r) or r["record_sha256"] != item["source"] or r["sydney_date"] != day
                or r["status"] != "frozen" or r["prospective"] is not True or not allowed(r["fixture"], day)
                or any(r["fixture"].get(k) != v for k, v in f.items())
                or not V.utc(r["cutoff_utc"]) <= V.utc(r["predicted_at_utc"]) <= cutoff
                or (item["lineup"] and V.utc(item["lineup_at"]) > cutoff)):
            return False
        if len({market.book_key(k["bookmaker"]) for k in item["books"]} - {None}) < RULES["min_books"]:
            return False
        if not 0 <= float(item["gap"]) <= official.MAX_GAP or item["player_adjustment"] and not item["lineup"]:
            return False
        if clean:
            at = V.utc(r["cutoff_utc"])
            r, why = inputs.repaired(r)
            if why or inputs.problem(r, at) or archive and inputs.archive_problem(root, r, at):
                return False
        if strict and (official.check_leg(item, r, cutoff, rec["weight"]) or pricing.frozen_grid_problem(root, r)
                       or archive and official.sources_problem(root, item, cutoff)):
            return False
        for book in item["books"]:
            updated, seen = V.utc(book["provider_update_utc"]), V.utc(book["receipt_utc"])
            if not (cutoff-360*MINUTE <= updated <= seen <= cutoff and seen >= cutoff-90*MINUTE):
                return False
    qa, qb = shape.grid(a["grid"]), shape.grid(b["grid"])
    try:
        lines = shape.five_lines(a["grid"], b["grid"])
    except BAD:
        return False
    mass = [float(qa[u]*qb[v]) for u, v in lines]
    tail = max(float(qa[~shape.EXACT].max()*qb.max()), float(qb[~shape.EXACT].max()*qa.max()))
    return (rec["lines"] == [strings(u, v) for u, v in lines] and mass[-1] > tail
            and sum(mass) >= floor(day) and abs(sum(mass)-rec["coverage"]) < 1e-8)


def audit(ctx):
    base_dir = folder(ctx.root)
    registration = read(base_dir / "registration.json")
    files = sorted((base_dir / "decisions").glob("*.json"))
    totals = dict(verified=0, wins=0, void=0, skipped=0, pending=0, invalid=0,
                  matched=0, study_wins=0, official_wins=0)
    recent, comparisons, skipped = [], [], []
    finals = V._results(ctx.root) if files else {}
    for path in files:
        day, rec = path.stem, read(path)
        try:
            if not validate(ctx.root, rec, day, registration, ctx.now, archive=True):
                raise ValueError("invalid decision")
            if rec["status"] == "skipped":
                totals["skipped"] += 1
                if hybrid.active(base_dir, day, V.utc(rec["closed"])):
                    skipped.append(hybrid.skipped_why(base_dir, day))
                continue
            fixtures = [item["fixture"] for item in rec["legs"]]
            states = [settle.leg_state(ctx.root, f, rec["issued"], finals, ctx.now) for f in fixtures]
            status = settle.pair_state(states)
            scores = [s["score"] for s in states] if status == "verified" else None
            won = scores in rec["lines"] if scores else None
            totals[status] += 1
            if scores:
                totals["wins"] += int(won)
                totals["official_wins"] += int(won)
                own = v65.v63_of(rec)            # V63 stays comparable with V58, whoever issued the pick
                if own["version"] in (hybrid.VERSION, hybrid.NAMED):
                    observation = hybrid.compare(own, scores)
                    if own["version"] == hybrid.VERSION:
                        observation["trial"] = hybrid.grade_trial(ctx.root, own, ctx.now, finals)
                    comparisons.append(observation)
            recent.append({"day": day, "issued": rec["issued"], "status": status, "scores": scores,
                           "won": won, "lines": rec["lines"], "teams": [
                               f["home_team"] + " v " + f["away_team"] for f in fixtures],
                           "confirmed": sum(int(i["lineup"]) for i in rec["legs"]),
                           "injuries": sum(int(i["injury_feed"]) for i in rec["legs"])})
        except BAD:
            totals["invalid"] += 1
            ctx.issue("five_record", day, f"Official five for {day} failed checks and is excluded",
                      "zz-pairs", "fail")
    return reply(f"Official five · {totals['wins']} wins from {totals['verified']} verified, "
                 f"{totals['pending']} pending, {totals['skipped']} skipped", **totals,
                 v63=hybrid.report(comparisons, skipped), recent=recent[-7:][::-1], pool=pool_of(V.sydney_day(ctx.now)))


def monitor(ctx):
    late = []
    path = folder(ctx.root) / "registration.json"
    registration = read(path)
    if path.exists() and not slate.intact(registration):
        ctx.issue("five_registration", "v57", "V57 registration failed its integrity check", "zz-pairs", "fail")
    elif registration:
        for agent, (kind, every) in FIVE_TASKS.items():
            if agent == "zz-update":
                continue
            last = ctx.result(agent, kind).get("at", registration["started"])
            if ctx.now - V.utc(last) > (every + 15)*MINUTE:
                late.append(agent)
                ctx.issue("five_stale", agent, f"The last official five check from {agent} is overdue", agent)
                ctx.ask(agent, kind, "Refresh delayed official five check")
    return reply(f"Official five schedule checked · {len(late)} overdue", overdue=late)


JOBS = {"five_inputs": inspect_inputs, "five_fit": base.train, "five_select": select,
        "five_results": audit, "five_display": base.display_check, "five_health": monitor}
