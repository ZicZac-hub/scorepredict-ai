"""Worldwide five-line study. V57 remains the website official from 22 Dec 2026.

Only zz-pairs writes decisions. Its inputs are time-stamped, already frozen matches
and receipts available at the common cutoff. The other workers can independently
read, train, grade and check the publication. All clocks are UTC except slate dates.
"""
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from itertools import combinations
from pathlib import Path
from statistics import median

import numpy as np

import v47_pro_five as V
import v51_full_evidence as F
import v51_model as model
import v51_settle as settle
import v51_sources as sources
import v52_score_shape as shape
import v52_xg_totals as xg
import v53_market as market
import v53_slate as slate
import v62_prices as pricing
from zz_agent_tools import DIR, FIVE_TASKS, read

VERSION = "v56-exact-five-1"
MINUTE = timedelta(minutes=1)
WEIGHTS = (0., .15, .30)
BAD = (ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError)
RULES = {"version": VERSION, "research_only": True, "live_change": False,
         "minutes_before_first": [20, 45], "max_gap_minutes": 20, "min_books": 3,
         "max_provider_minutes": 360, "max_receipt_minutes": 90, "min_coverage": .05,
         "market_weights": list(WEIGHTS)}


def folder(root):
    return Path(root) / DIR / "exact_five"


def seal(body):
    return {**body, "record_sha256": V.digest(body)}


def distinct(a, b):
    return V._distinct({"forecast": a}, {"forecast": b})


def days(now):
    return sorted({V.sydney_day(now), V.sydney_day(now + 60*MINUTE)})


def candidates(root, now, day):
    """Ignore malformed, reconstructed, duplicate-path and post-cutoff forecasts."""
    for path in sorted((Path(root) / V.OUT_NAME / "v52_game_sets" / day).glob("*.json")):
        try:
            rec = read(path)
            f = rec["fixture"]
            ko = V.utc(f["kickoff_utc"])
            if not 20*MINUTE <= ko-now <= 60*MINUTE:
                continue
            if (rec["status"] == "frozen" and rec["prospective"] is True and slate.intact(rec)
                    and f["provider"] == "API-Football" and str(f["fixture_id"]) == path.stem
                    and V.sydney_day(ko) == rec["sydney_date"] == day
                    and V.utc(rec["cutoff_utc"]) <= V.utc(rec["predicted_at_utc"]) <= now < ko):
                yield ko, rec
        except BAD:
            continue


def collect(root, now, api, log, account):
    """At most two additional late XI requests inside the existing live ledger."""
    report = {"asked": 0, "saved": 0}
    if not account or not account.get("limit_day") or account.get("used_today") is None:
        return report
    cap = int(account["limit_day"] * .85) - int(account["used_today"])
    for day in days(now):
        if (folder(root) / "decisions" / (day + ".json")).exists():
            continue
        official = read(Path(root) / V.OUT_NAME / "v52_sets" / (day + ".json")) or {}
        reserved = {str(f["fixture_id"]) for f in official.get("fixtures", [])}
        games = sorted(candidates(root, now, day), key=lambda r: r[0])
        for ko, r in games:
            if report["asked"] >= 2 or not api.ready or api.calls >= cap:
                return report
            f = r["fixture"]
            if str(f["fixture_id"]) in reserved or ko - sources.receipt_time(api, now) < 23*MINUTE:
                continue
            if not any(abs(ko-t) <= 20*MINUTE and distinct(f, other["fixture"]) for t, other in games):
                continue
            before = api.calls
            receipt = sources.capture_lineups(root, f, now, api=api, log=log, with_goal=False,
                                              league_id=f.get("league_id"), captured_by="v56",
                                              cutoff=ko - 20*MINUTE)
            report["asked"] += api.calls-before
            report["saved"] += int("lineups" in receipt["new_parts"])
    return report


def prices(root, f, now):
    """The accepted price lists' consensus, or None: the check every page and agent shares."""
    return pricing.consensus(pricing.for_fixture(root, f, now))


def base_grid(rec):
    """Apply half the frozen expected-goals/totals adjustment if it replays exactly."""
    q = shape.grid(rec["v52_grid"])
    frozen = rec.get("xg_totals")
    if not frozen:
        return q, False
    changed = xg.adjust(rec["v52_grid"], frozen["inputs"])
    if V.digest(changed.round(10).tolist()) != frozen["grid_sha256"]:
        raise ValueError("inconsistent xG replay")
    return shape.grid(.5*q + .5*changed), True


def tilt(q, impact):
    def share(side, part):
        value = float(impact[side][part + "_share_missing"])
        if not 0 <= value <= 1:
            raise ValueError("invalid player share")
        return value
    def coefficient(a, b):
        return .10 * (share(b, "defence") - share(a, "attack"))
    out = q*np.exp(coefficient("home", "away")*np.minimum(shape.H, 5)
                   + coefficient("away", "home")*np.minimum(shape.A, 5))
    return shape.grid(out/out.sum())


def reliability(age, gap, injury, lineup):
    """These discounts select among candidates. They are not fitted probabilities."""
    return (1-.12*min(age/360, 1)) * (1-gap) * (1 if injury else .90) * (1 if lineup else .80)


def leg(root, rec, now, weight, *, proof=False):
    """One priced leg or the reason there is none. ``proof`` also keeps what a later check needs to
    reproduce it: the accepted prices' grid and fingerprint, and the player inputs if they were used."""
    f = rec["fixture"]
    evidence = rec["evidence"]
    if not evidence.get("core_evidence"):
        return None, "limited history"
    checked = pricing.for_fixture(root, f, now)
    offered = pricing.consensus(checked)
    if not offered:
        return None, "fewer than three recent price lists"
    books = offered["quality"]["books"]
    age = median(b["provider_update_age_minutes"] for b in books)
    q, used_xg = base_grid(rec)
    m = shape.grid(model.to_matrix(offered["probs"]))
    # Total variation of the win/draw/loss distributions, on a zero-to-one scale.
    gap = .5*sum(abs(float(q[mask].sum()-m[mask].sum()))
                 for mask in (shape.H > shape.A, shape.H == shape.A, shape.H < shape.A))
    if gap > .25:
        return None, "strong model disagreement"
    ev = sources.evidence(root, f, now, league_id=f.get("league_id"))
    xi = ev["lineups"]
    confirmed = bool(xi["found"] and xi.get("seen_at_utc") and V.utc(xi["seen_at_utc"]) <= now)
    injury = F.injury_covered(ev["injuries"])
    impact = ev.get("players") or {}
    used = (confirmed and impact.get("found") and xi.get("source") == "api_football"
            and "player_impact" not in evidence.get("sources_with_weight", []))
    q = (1-weight)*q + weight*m
    if used:
        q = tilt(q, impact)
    keys = ("fixture_id", "home_team_id", "away_team_id", "home_team", "away_team", "kickoff_utc", "provider")
    return {"fixture": {k: f[k] for k in keys}, "source": rec["record_sha256"],
            "grid": shape.grid(q).round(12).tolist(), "books": books, "lineup": confirmed,
            "lineup_at": xi.get("seen_at_utc") if confirmed else None, "injury_feed": injury,
            "xg_totals": used_xg, "player_adjustment": bool(used),
            "gap": round(gap, 5), "reliability": round(reliability(age, gap, injury, confirmed), 6),
            **(_proof(checked, m) if proof else {}),
            **({"player_inputs": _player_inputs(impact, xi)} if proof and used else {})}, None


def _proof(checked, m):
    return {"market_grid": m.round(12).tolist(), "prices_sha256": pricing.digest(checked),
            "prices_expire": checked["expires"].isoformat()}


def _player_inputs(impact, xi):
    return {**{side: {part + "_share_missing": float(impact[side][part + "_share_missing"]) for part in ("attack", "defence")}
               for side in ("home", "away")}, "lineup_source": xi.get("source")}


def scan(root, now, day, weight):
    blocked, legs = Counter(), []
    for ko, rec in candidates(root, now, day):
        try:
            item, reason = leg(root, rec, now, weight)
            if item:
                legs.append((ko, item, slate._leg_top(item["grid"])))
            else:
                blocked[reason] += 1
        except BAD:
            blocked["incomplete or invalid inputs"] += 1
    report = {"day": day, "checked": len(legs)+sum(blocked.values()), "eligible": len(legs),
              "confirmed": sum(int(x[1]["lineup"]) for x in legs), "excluded": dict(blocked)}
    return legs, report


def strings(a, b):
    return [f"{a[0]}-{a[1]}", f"{b[0]}-{b[1]}"]


def rank(legs, now, *, shadow=False, least=RULES["min_coverage"]):
    best = None
    skipped = Counter()
    for (ka, a, ta), (kb, b, tb) in combinations(sorted(legs, key=lambda row: row[0]), 2):
        if not distinct(a["fixture"], b["fixture"]) or kb-ka > 20*MINUTE:
            skipped["No two independent fixtures close enough together"] += 1
            continue
        if not 20*MINUTE <= ka-now <= (25 if shadow else 45)*MINUTE:
            skipped["Waiting for the 25-minute decision window" if shadow else "Waiting for the 45-minute decision window"] += 1
            continue
        if not shadow and (not (a["lineup"] or b["lineup"]) or (ka-now > 30*MINUTE and not (a["lineup"] and b["lineup"]))):
            skipped["Waiting for confirmed lineups"] += 1
            continue
        joint = slate.five_of(ta, tb)
        if not joint or joint[0] < least:
            skipped["Five-line coverage below the research threshold"] += 1
            continue
        mass, lines = joint
        score = mass*a["reliability"]*b["reliability"]
        if best is None or score > best["ranking_score"]:
            best = {"legs": [a, b], "lines": [strings(u, v) for _, u, v, _, _ in lines],
                    "coverage": mass, "ranking_score": score}
    return best, skipped.most_common(1)[0][0] if skipped else "Waiting for two eligible matches"


def history(rows):
    """One use per game, no outcome-dependent matching. This tests the blend
    on earlier simultaneous fixtures, not the live selection or late XI policy.
    """
    groups = defaultdict(list)
    for (day, _, score), rec, received in rows:
        try:
            kickoff = V.utc(rec["fixture"]["kickoff_utc"])
            if V.sydney_day(kickoff) != day:
                continue
            q, _ = base_grid(rec)
            m = shape.grid(rec["market_grid"])
            tops = [slate._leg_top((1-w)*q+w*m) for w in WEIGHTS]
            groups[day, kickoff].append((rec["fixture"], V.utc(rec["cutoff_utc"]), received, tops, score))
        except BAD:
            continue
    pairs = []
    for (day, ko), group in sorted(groups.items()):
        ordered = sorted(group, key=lambda row: str(row[0]["fixture_id"]))
        for a, b in zip(ordered[::2], ordered[1::2]):
            if not distinct(a[0], b[0]) or max(a[1], b[1]) >= ko:
                continue
            bets = [slate.five_of(ta, tb) for ta, tb in zip(a[3], b[3])]
            if all(bets):
                hits = [int(any((a[4], b[4]) == (u, v) for _, u, v, _, _ in lines)) for _, lines in bets]
                pairs.append((day, min(a[1], b[1]), max(a[2], b[2]), hits))
    return pairs


def fit(rows):
    """Expanding days, with final/correction receipts before the next test cutoff."""
    def choose(sample):
        totals = [sum(r[3][i] for r in sample) for i in range(len(WEIGHTS))]
        return totals.index(max(totals))  # prefer the smaller change on ties
    dates = sorted({r[0] for r in rows})
    n = tested = wins = baseline = 0
    for day in dates:
        held = [r for r in rows if r[0] == day]
        cutoff = min(r[1] for r in held)
        past = [r for r in rows if r[0] < day and r[2] < cutoff]
        if len(past) < 100 or len({r[0] for r in past}) < 5:
            continue
        best = choose(past)
        n += len(held)
        tested += 1
        wins += sum(r[3][best] for r in held)
        baseline += sum(r[3][0] for r in held)
    weight = WEIGHTS[choose(rows)] if tested >= 3 and n >= 50 and wins > baseline else 0.
    return {"pairs": len(rows), "days": len(dates), "validation_pairs": n, "validation_days": tested,
            "wins": wins, "baseline": baseline, "weight": weight, "through": dates[-1] if dates else None,
            "last_receipt": max((r[2] for r in rows), default=None).isoformat() if rows else None}


def reply(summary, **metrics):
    return {"summary": summary, "metrics": {**metrics, "research_only": True, "live_change": False}}


def train(ctx):
    from zz_agent_research import sample
    rows = sample(ctx.root, ctx.now, V.sydney_day(ctx.now), with_records=True)
    stats = fit(history(rows))
    return reply(f"Five-line training used {stats['pairs']} historical pairs, "
                 f"{stats['validation_pairs']} tested on later days", **stats)


def prior(ctx, day):
    result = ctx.result("zz-scores", "five_fit")
    stats = result.get("metrics", {})
    try:
        if (stats["research_only"] and stats["live_change"] is False and stats["through"] < day
                and stats["weight"] in WEIGHTS and stats["wins"] > stats["baseline"]
                and stats["validation_pairs"] >= 50 and stats["validation_days"] >= 3
                and V.utc(stats["last_receipt"]) <= V.utc(result["at"]) <= ctx.now):
            return stats["weight"], result["at"]
    except BAD:
        pass
    return 0., None


def inspect_inputs(ctx):
    reports = []
    for day in days(ctx.now):
        if not (folder(ctx.root) / "decisions" / (day + ".json")).exists():
            reports.append(scan(ctx.root, ctx.now, day, 0.)[1])
    n = sum(s["checked"] for s in reports)
    ready = sum(s["eligible"] for s in reports)
    return reply(f"Checked {n} matches near kickoff, {ready} met the history and price rules", slates=reports)


def now_at_write(ctx):
    return ctx.now if ctx.o.fixed else datetime.now(timezone.utc)


SHADOW_RULES = {**RULES, "version": "v58-world-last-call-1", "minutes_before_first": [20, 25],
                "market_weights": [0.], "confirmed_lineups_required": 0}


# V59: the same trial, except that it waits. It locks the first window whose best pair reaches
# ``wait_for``, or a weaker one when the live preview shows no later pair over the floor. Waiting
# is a bet on what is known then: the later pair can still fail its price or line-up checks, and
# the day then ends without a pick, counted as skipped. The bar was set on 22 Dec 2026 from the
# estimated chances of 33 earlier days, before this trial had a single result.
SHADOWS = {"world_shadow": SHADOW_RULES,
           "wait_shadow": {**SHADOW_RULES, "version": "v59-world-wait-1", "wait_for": .10}}


def shadow_name(shadow):
    return "world_shadow" if shadow is True else shadow


def rules_of(shadow):
    return SHADOWS[shadow_name(shadow)] if shadow else RULES


def shadow_folder(root, shadow=True):
    return Path(root) / DIR / shadow_name(shadow)


def later_pair(root, now, day, after):
    """Best estimated five-line chance of a pair that kicks off after ``after`` on this day, from the
    live match preview as it stands now. None when no later pair reaches the floor."""
    games = []
    for g in (read(Path(root) / V.OUT_NAME / "v52" / "games_preview.json") or {}).get("games") or []:
        try:
            ko = V.utc(g["kickoff_utc"])
            top = [(float(p), tuple(map(int, s.split("-")))) for s, p in g["top"][:5]]
            if g["day"] == day and g.get("core") is True and ko > after and len(top) == 5:
                games.append((ko, {g["home_team"], g["away_team"]}, top))
        except BAD:
            continue
    best = None
    for (ka, ta, a), (kb, tb, b) in combinations(sorted(games, key=lambda g: g[0]), 2):
        if kb-ka <= 20*MINUTE and len(ta | tb) == 4:
            mass = sum(sorted((p*q for p, _ in a for q, _ in b), reverse=True)[:5])
            if mass >= RULES["min_coverage"] and (best is None or mass > best):
                best = mass
    return best


def select(ctx, *, shadow=False):
    """The only decision writer. Never issue yesterday's pick or replace an earlier one."""
    base, now = shadow_folder(ctx.root, shadow) if shadow else folder(ctx.root), ctx.now
    rules = rules_of(shadow)
    path = base / "registration.json"
    V._once(path, seal({**rules, "started": now.isoformat()}))
    registration = read(path)
    if not slate.intact(registration) or any(registration.get(k) != v for k, v in rules.items()):
        raise ValueError("Five-line study registration does not match")
    started = V.utc(registration["started"])
    if started > now:
        raise ValueError("Five-line study starts after this cutoff")
    d = date.fromisoformat(V.sydney_day(started))
    today = date.fromisoformat(V.sydney_day(now))
    while d < today:
        p = base / "decisions" / (d.isoformat() + ".json")
        if not p.exists():
            V._once(p, seal({"day": d.isoformat(), "status": "skipped", "version": rules["version"],
                             "closed": now.isoformat(), "reason": "No qualifying pair locked before the deadline"}))
        d += timedelta(days=1)
    slates = []
    for day in days(now):
        p = base / "decisions" / (day + ".json")
        if p.exists():
            slates.append({"day": day, "status": "saved", "reason": "Decision recorded"})
            continue
        weight, trained_at = (0., None) if shadow else prior(ctx, day)
        legs, status = scan(ctx.root, now, day, weight)
        best, reason = rank(legs, now, shadow=True) if shadow else rank(legs, now)
        if not best:
            if status["eligible"] < 2 and status["excluded"]:
                reason = "Waiting for two eligible matches. Main exclusion — " + max(status["excluded"], key=status["excluded"].get)
            slates.append({**status, "status": "waiting", "reason": reason})
            continue
        if best["coverage"] < rules.get("wait_for", 0):
            first = min(V.utc(i["fixture"]["kickoff_utc"]) for i in best["legs"])
            later = later_pair(ctx.root, now, day, first)
            if later:
                slates.append({**status, "status": "waiting", "reason": f"Best pair now {best['coverage']:.1%}, below "
                               f"{rules['wait_for']:.0%}. A later pair is estimated at {later:.1%}"})
                continue
        issued = now_at_write(ctx)
        first = min(V.utc(i["fixture"]["kickoff_utc"]) for i in best["legs"])
        if issued < now or issued > first-20*MINUTE:
            slates.append({**status, "status": "waiting", "reason": "The 20-minute deadline passed"})
            continue
        lock = seal({**best, "version": rules["version"], "status": "frozen", "day": day, "research_only": True,
                     "registration": registration["record_sha256"], "cutoff": now.isoformat(),
                     "issued": issued.isoformat(), "weight": weight, "trained_at": trained_at})
        if V._once(p, lock):
            ctx.ask("zz-audit", "five_results", "Check five lines for " + day)
        slates.append({**status, "status": "saved", "reason": "Five lines recorded"})
    return reply(" · ".join(s["reason"] for s in slates), slates=slates, started=registration["started"])


def validate(root, rec, day, registration, now, *, shadow=False):
    """Independently reproduce the five lines and verify dated source references."""
    rules = rules_of(shadow)
    if (not slate.intact(rec) or rec["day"] != day or rec["version"] != rules["version"]
            or not slate.intact(registration) or any(registration.get(k) != v for k, v in rules.items())
            or day < V.sydney_day(registration["started"])):
        return False
    if rec["status"] == "skipped":
        return day < V.sydney_day(rec["closed"]) and V.utc(rec["closed"]) <= now
    cutoff, issued = V.utc(rec["cutoff"]), V.utc(rec["issued"])
    if (rec["status"] != "frozen" or rec["research_only"] is not True or len(rec["legs"]) != 2
            or not V.utc(registration["started"]) <= cutoff <= issued <= now
            or rec["registration"] != registration["record_sha256"] or rec["weight"] not in rules["market_weights"]
            or (rec["weight"] and V.utc(rec["trained_at"]) > cutoff)):
        return False
    a, b = rec["legs"]
    fa, fb = a["fixture"], b["fixture"]
    first, last = (V.utc(f["kickoff_utc"]) for f in (fa, fb))
    if (not distinct(fa, fb) or not 0 <= (last-first)/MINUTE <= 20 or last > cutoff+60*MINUTE
            or not first-rules["minutes_before_first"][1]*MINUTE <= cutoff <= issued <= first-20*MINUTE
            or (not shadow and not a["lineup"] and not b["lineup"])
            or (first-cutoff > 30*MINUTE and not (a["lineup"] and b["lineup"]))):
        return False
    for item in (a, b):
        f = item["fixture"]
        fid = str(f["fixture_id"])
        if not fid.isdecimal() or V.sydney_day(f["kickoff_utc"]) != day:
            return False
        r = read(Path(root) / V.OUT_NAME / "v52_game_sets" / day / (fid + ".json"))
        if (not slate.intact(r) or r["record_sha256"] != item["source"] or r["sydney_date"] != day
                or r["status"] != "frozen" or r["prospective"] is not True
                or any(r["fixture"].get(k) != v for k, v in f.items())
                or not V.utc(r["cutoff_utc"]) <= V.utc(r["predicted_at_utc"]) <= cutoff
                or (item["lineup"] and V.utc(item["lineup_at"]) > cutoff)):
            return False
        if len({market.book_key(k["bookmaker"]) for k in item["books"]} - {None}) < RULES["min_books"]:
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
            and sum(mass) >= RULES["min_coverage"] and abs(sum(mass)-rec["coverage"]) < 1e-8)


def audit(ctx, *, shadow=False):
    base = shadow_folder(ctx.root, shadow) if shadow else folder(ctx.root)
    registration = read(base / "registration.json")
    files = sorted((base / "decisions").glob("*.json"))
    totals = dict(verified=0, wins=0, void=0, skipped=0, pending=0, invalid=0,
                  matched=0, study_wins=0, official_wins=0)
    recent = []
    finals = V._results(ctx.root) if files else {}
    official = {}
    if files and shadow:
        import v56_official
        official = {r["day"]: r["hit"] for r in v56_official.rows(ctx.root, ctx.now, finals)
                    if r["status"] == "verified"}
    elif files:
        for r in settle.grade_pair_dir(ctx.root, "v52_sets", ctx.now, finals)[0]:
            if r["status"] == "verified" and len(set(r["five"]["lines"])) == 5:
                official[r["day"]] = r["five"]["hit"]
    for path in files:
        day, rec = path.stem, read(path)
        try:
            if not validate(ctx.root, rec, day, registration, ctx.now, shadow=shadow):
                raise ValueError("invalid decision")
            if rec["status"] == "skipped":
                totals["skipped"] += 1
                continue
            fixtures = [leg["fixture"] for leg in rec["legs"]]
            states = [settle.leg_state(ctx.root, f, rec["issued"], finals, ctx.now) for f in fixtures]
            status = settle.pair_state(states)
            scores = [s["score"] for s in states] if status == "verified" else None
            won = scores in rec["lines"] if scores else None
            totals[status] += 1
            if scores:
                totals["wins"] += int(won)
                if day in official:
                    totals["matched"] += 1
                    totals["study_wins"] += int(won)
                    totals["official_wins"] += int(official[day])
            recent.append({"day": day, "issued": rec["issued"], "status": status, "scores": scores,
                           "won": won, "lines": rec["lines"], "teams": [
                               f["home_team"] + " v " + f["away_team"] for f in fixtures],
                           "confirmed": sum(int(i["lineup"]) for i in rec["legs"]),
                           "injuries": sum(int(i["injury_feed"]) for i in rec["legs"])})
        except BAD:
            totals["invalid"] += 1
            ctx.issue("five_record", day, f"Five-line record for {day} failed checks and is excluded", "zz-pairs", "fail")
    return reply(f"Five-line study · {totals['wins']} wins from {totals['verified']} verified, "
                 f"{totals['pending']} pending, {totals['skipped']} skipped", **totals, recent=recent[-7:][::-1])


def display_check(ctx):
    from zz_agents import control_centre
    report = control_centre(ctx.root, ctx.now).get("five_study") or {}
    rows = (report.get("results") or {}).get("recent", [])
    for row in rows:
        verified = row["status"] == "verified"
        if (len(row["lines"]) != 5 or len({tuple(x) for x in row["lines"]}) != 5
                or verified != (row["scores"] is not None) or verified != (row["won"] is not None)
                or (verified and row["won"] != (row["scores"] in row["lines"]))):
            ctx.issue("five_display", row["day"], "Check the displayed research lines and final scores", "zz-audit", "fail")
    return reply(f"Website study checked · {len(rows)} recent sets, {len(ctx.found)} display issues",
                 issues=len(ctx.found), sets=len(rows))


def monitor(ctx):
    late = []
    path = folder(ctx.root) / "registration.json"
    registration = read(path)
    if path.exists() and not slate.intact(registration):
        ctx.issue("five_registration", "study", "Study registration failed its integrity check", "zz-pairs", "fail")
    elif registration:
        for agent, (kind, every) in FIVE_TASKS.items():
            if agent == "zz-update":
                continue
            last = ctx.result(agent, kind).get("at", registration["started"])
            if ctx.now - V.utc(last) > (every + 15)*MINUTE:
                late.append(agent)
                ctx.issue("five_stale", agent, f"The last five-line check from {agent} is overdue", agent)
                ctx.ask(agent, kind, "Refresh delayed five-line check")
    return reply(f"Five-line schedule checked · {len(late)} overdue", overdue=late)


JOBS = {"five_inputs": inspect_inputs, "five_fit": train, "five_select": select,
        "five_results": audit, "five_display": display_check, "five_health": monitor}
