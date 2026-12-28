"""Research beside a pair the owner named: would the app's own rule have chosen another pair, and did it matter?

A named pair skips the automatic choice, so those days gave the selector study nothing. For each named lock
this module works out, at the lock's own cutoff and before either pair kicks off:

* **the automatic alternative**: every match of that Sydney day that passes the lock's own checks at that
  instant (accepted prices, history, model agreement, still listed), then V58's ranking with V63's floor on
  both models. The one difference is time: the automatic rule normally decides 25 to 20 minutes before a
  kickoff, and a fair comparison needs the named pair's cutoff. So this is not the pick that rule would have
  issued later that day;
* **the original V63 on the same two matches**: the same models with the 48-hour price window of before the
  input repair (``v63_inputs``), to see whether the repair changed a line.

When no comparison is possible the record says why. A record is written once. No official reader looks at it,
nothing here can write, delay or replace a decision, and a better-looking alternative is never promoted.
One day is one observation, whatever the number of matches looked at.
"""
from collections import Counter
from datetime import timedelta
from itertools import combinations
import math
from pathlib import Path

import v47_pro_five as V
import v53_slate as slate
import v56_double as base
import v59_owner_pair as owner
import v61_owner_lock as midnight
import v62_official as official
import v62_prices as pricing
import v63_double as hybrid
import v63_inputs as inputs
import v65_double as v65
from v56_double import MINUTE, read, seal, settle, shape, strings
from zz_agent_tools import DIR

VERSION = "v63-named-study-1"
FROM_DAY = inputs.FROM_DAY
SHORTLIST = 12            # pairs, best by bookmaker prices alone, whose matches get the full model
AFTER_LOCK = 2*MINUTE    # the run that saves a lock does nothing else that takes time
SECONDS = 25              # the whole comparison; the pick itself is saved long before it starts
TOO_SLOW = "not every match could be looked at in time"      # never a choice from half a list: tried again next run


def path_of(root, day):
    return Path(root) / DIR / "v63_selector" / "named" / (str(day) + ".json")


def _known_matches(root, now, day):
    """Every listed match of the day that could still be decided at ``now``: the lists the app picks from."""
    import v47_worldwide as W
    import v52_coverage as coverage
    pool = dict(W.world_forecasts(root, now, set(), horizon=owner.AHEAD))
    for date in coverage._dates(now):
        for fid, row in coverage._as_of(root, date, now).items():
            pool.setdefault(str(fid), row)
    pool.update(V.latest_forecasts(root, now, horizon=owner.AHEAD))
    return {str(fid): f for fid, f in pool.items() if V.sydney_day(f["kickoff_utc"]) == str(day)
            and V.utc(f["kickoff_utc"]) - now >= 20*MINUTE and W.exact_score_pool(f)}


def _leg(root, f, now, exact, strict):
    """One checked and blended leg at ``now``, or the reason there is none."""
    support = {"support": inputs.gather(root, f, now)} if strict else {}
    row = V.candidate(root, f, now, market=pricing.consensus(exact), **support)
    if not row or not row.get("probs"):
        return None, "no model inputs"
    row.update(support)
    game = midnight.forecast(root, row, now)
    leg, why = base.leg(root, game, now, 0., proof=True)
    why = why or official.check_leg(leg, game, now) or strict and inputs.problem(game, now)
    return (None, why) if why else (leg, None)


def pool(root, now, day, *, strict=True, clock=None):
    """([(kickoff, leg)], report): the day's matches that pass the lock's checks, best priced pairs only."""
    import time
    clock = clock or time.monotonic
    start, refused, priced = clock(), Counter(), []
    listed = official.newest_rows(root)
    for fid, f in sorted(_known_matches(root, now, day).items()):
        if clock() - start > SECONDS:
            return [], {"refused": {TOO_SLOW: 1}, "complete": False}
        try:
            why = official.fixture_problem(root, f, now, listed)
            exact = None if why else pricing.for_fixture(root, f, now)
            if why or not exact["ok"]:
                refused[why or "fewer than three recent price lists"] += 1
                continue
            grid = shape.grid(base.model.to_matrix(pricing.consensus(exact)["probs"]))
            priced.append((V.utc(f["kickoff_utc"]), f, exact, slate._leg_top(grid)))
        except (*base.BAD, OSError):
            refused["incomplete or invalid inputs"] += 1
    found = []
    for (ka, a, _, ta), (kb, b, _, tb) in combinations(sorted(priced, key=lambda r: (r[0], str(r[1]["fixture_id"]))), 2):
        joint = slate.five_of(ta, tb) if kb - ka <= 20*MINUTE and base.distinct(a, b) else None
        if joint:
            found.append((joint[0], str(a["fixture_id"]), str(b["fixture_id"])))
    found.sort(key=lambda r: (-r[0], r[1:]))
    wanted = {fid for row in found[:SHORTLIST] for fid in row[1:]}
    legs = []
    for ko, f, exact, _ in priced:
        if str(f["fixture_id"]) not in wanted:
            continue
        if clock() - start > SECONDS:
            return [], {"refused": {TOO_SLOW: 1}, "complete": False}
        try:
            leg, why = _leg(root, f, now, exact, strict)
        except (*base.BAD, OSError):
            leg, why = None, "incomplete or invalid inputs"
        if leg:
            legs.append((ko, leg))
        else:
            refused[why] += 1
    return legs, {"matches": len(priced) + sum(refused.values()), "priced": len(priced), "pairs_close_enough": len(found),
                  "modelled": len(legs), "complete": True, "refused": dict(sorted(refused.items())), "shortlist": SHORTLIST}


def choose(legs):
    """V58's ranking among pairs over V63's floor on both models. The kickoff window rule is left out."""
    least, best = base.RULES["min_coverage"], None
    for (ka, a), (kb, b) in combinations(sorted(legs, key=lambda x: (x[0], str(x[1]["fixture"]["fixture_id"]))), 2):
        if kb - ka > 20*MINUTE or not base.distinct(a["fixture"], b["fixture"]):
            continue
        ref = slate.five_of(slate._leg_top(a["grid"]), slate._leg_top(b["grid"]))
        ours = slate.five_of(*(slate._leg_top(hybrid.blend(x)["grid"]) for x in (a, b)))
        if not ref or not ours or min(ref[0], ours[0]) < least:
            continue
        score = ref[0]*a["reliability"]*b["reliability"]
        if best is None or score > best[0]:
            best = (score, a, b, ours)
    return best


def _set(a, b, ours):
    return {"legs": [{"fixture": x["fixture"], "grid": x["grid"], "lineup": x["lineup"], "books": len(x["books"])} for x in (a, b)],
            "lines": [strings(u, v) for _, u, v, _, _ in ours[1]], "coverage": ours[0]}


def _original(root, lock, now):
    """V63's lines on the same two matches under the input rule from before the repair."""
    legs = []
    for leg, game in zip(lock["legs"], lock["games"]):
        f = {**game["fixture"], "captured_at_utc": game["fixture"].get("forecast_captured_at_utc") or now.isoformat()}
        exact = pricing.recorded(root, leg["fixture"], now, leg["books"])
        known = V.latest_forecasts(root, now, horizon=owner.AHEAD).get(str(f["fixture_id"]))
        if f.get("model_key") != "market_only" and not known:
            return {"state": "impossible", "reason": "the team model behind this forecast is no longer stored"}
        old, why = _leg(root, known if f.get("model_key") != "market_only" else f, now, exact, False)
        if not old:
            return {"state": "impossible", "reason": why}
        legs.append(hybrid.blend(old))
    ours = slate.five_of(*(slate._leg_top(x["grid"]) for x in legs))
    if not ours:
        return {"state": "impossible", "reason": "a folded score could outrank a line"}
    lines = [strings(u, v) for _, u, v, _, _ in ours[1]]
    return {"state": "recorded", "lines": lines, "coverage": ours[0], "same_lines": lines == lock["lines"],
            "largest_change": round(max(float(abs(shape.grid(a["grid"]) - shape.grid(b["grid"])).max())
                                        for a, b in zip(legs, lock["legs"])), 8)}


def build(root, lock, at, *, clock=None):
    """The comparison for one named lock. ``at``: when it is really worked out."""
    now, day, first = V.utc(lock["cutoff"]), lock["day"], min(V.utc(x["fixture"]["kickoff_utc"]) for x in lock["legs"])
    body = {"version": VERSION, "research_only": True, "official": False, "day": day, "cutoff": lock["cutoff"],
            "computed_at": V.utc(at).isoformat(), "official_sha": lock["record_sha256"],
            "official_fixture_ids": [str(x["fixture"]["fixture_id"]) for x in lock["legs"]],
            "official_coverage": lock["coverage"], "input_policy": lock.get("input_policy")}
    if V.utc(at) >= first:
        return seal({**body, "state": "impossible", "reason": "not worked out before the named pair kicked off"})
    strict = lock.get("input_policy") == inputs.VERSION
    try:
        body["original_v63"] = _original(root, lock, now)
    except (*base.BAD, OSError) as exc:
        body["original_v63"] = {"state": "impossible", "reason": type(exc).__name__}
    legs, report = pool(root, now, day, strict=strict, clock=clock)
    body["pool"] = {**report, "named_on_shortlist": sum(str(x["fixture"]["fixture_id"]) in body["official_fixture_ids"] for _, x in legs)}
    if not report["complete"]:
        return seal({**body, "state": "impossible", "reason": TOO_SLOW})
    best = choose(legs)
    if best is None:
        why = max(report["refused"], key=report["refused"].get) if report["refused"] and len(legs) < 2 else None
        return seal({**body, "state": "impossible",
                     "reason": f"no other pair passed the checks at this cutoff{' (mostly: ' + why + ')' if why else ''}"})
    _, a, b, ours = best
    if min(V.utc(x["fixture"]["kickoff_utc"]) for x in (a, b)) <= V.utc(at):
        return seal({**body, "state": "impossible", "reason": "the alternative pair had already kicked off"})
    chosen = _set(a, b, ours)
    same = sorted(str(x["fixture"]["fixture_id"]) for x in (a, b)) == sorted(body["official_fixture_ids"])
    return seal({**body, "state": "recorded", "same_pair": same, "alternative": chosen})


def record(ctx, day):
    """Write the day's comparison once, after its named lock. Returns what the agents report."""
    import v57_big_five as daily
    path = path_of(ctx.root, day)
    if str(day) < FROM_DAY or not owner.pair(day):
        return None
    if path.exists():
        return {"day": str(day), "state": (read(path) or {}).get("state")}
    lock = v65.v63_of(read(daily.folder(ctx.root) / "decisions" / (str(day) + ".json")))      # V63's own answer
    if not isinstance(lock, dict) or lock.get("status") != "frozen" or not midnight.is_lock(lock):
        return None
    at = base.now_at_write(ctx)
    if at - V.utc(lock["issued"]) < AFTER_LOCK:
        return {"day": str(day), "state": "waiting", "reason": "worked out in the next run, never beside a lock being saved"}
    made = build(ctx.root, lock, at)
    if made.get("reason") == TOO_SLOW:
        return {"day": str(day), "state": "waiting", "reason": TOO_SLOW}
    if made["state"] == "recorded" and base.now_at_write(ctx) >= min(
            V.utc(x["fixture"]["kickoff_utc"]) for x in (*lock["legs"], *made["alternative"]["legs"])):
        made = seal({**{k: v for k, v in made.items() if k not in ("alternative", "same_pair", "record_sha256")},
                     "state": "impossible", "reason": "a match kicked off while the comparison was worked out"})
    V._once(path, made)
    return {"day": str(day), "state": made["state"], "reason": made.get("reason")}


# ------------------------------------------------------------------ after the results

def _losses(legs, scores):
    """(joint log loss, joint Brier score) of one pair's full score distribution."""
    qs = [shape.grid(x["grid"]) for x in legs]
    at = [tuple(min(shape.G-1, int(n)) for n in s.split("-")) for s in scores]
    chance = [float(q[s]) for q, s in zip(qs, at)]
    square = float((qs[0]**2).sum())*float((qs[1]**2).sum())
    return -sum(math.log(max(p, 1e-15)) for p in chance), 1 + square - 2*chance[0]*chance[1]


def _graded(root, legs, lines, issued, finals, now):
    states = [settle.leg_state(root, x["fixture"], issued, finals, now) for x in legs]
    state = settle.pair_state(states)
    if state != "verified":
        return {"state": state}
    scores = [s["score"] for s in states]
    loss, brier = _losses(legs, scores)
    return {"state": state, "hit": scores in lines, "log_loss": round(loss, 6), "brier": round(brier, 6), "scores": scores}


def later(root, lock, minutes, finals, now):
    """The same pair priced again ``minutes`` before its first kickoff, from what had arrived by then.

    Shows what waiting would have added. Read again from the archive on demand and never stored as a pick."""
    first = min(V.utc(x["fixture"]["kickoff_utc"]) for x in lock["legs"])
    at = first - timedelta(minutes=minutes)
    if at <= V.utc(lock["cutoff"]) or at > V.utc(now):
        return {"state": "impossible", "reason": "the lock was not earlier than this" if at <= V.utc(lock["cutoff"]) else "not reached yet"}
    legs = []
    for leg, game in zip(lock["legs"], lock["games"]):
        f = game["fixture"]
        exact = pricing.for_fixture(root, f, at)
        if not exact["ok"]:
            return {"state": "impossible", "reason": f"{f['home_team']} v {f['away_team']}: {exact['state']}"}
        row = {**f, "captured_at_utc": f.get("forecast_captured_at_utc") or at.isoformat()}
        if f.get("model_key") != "market_only":
            row = V.latest_forecasts(root, at, horizon=owner.AHEAD).get(str(f["fixture_id"]))
        new, why = _leg(root, row, at, exact, True) if row else (None, "no team model")
        if not new:
            return {"state": "impossible", "reason": why}
        legs.append(hybrid.blend(new))
    ours = slate.five_of(*(slate._leg_top(x["grid"]) for x in legs))
    if not ours:
        return {"state": "impossible", "reason": "a folded score could outrank a line"}
    lines = [strings(u, v) for _, u, v, _, _ in ours[1]]
    return {"state": "recorded", "cutoff": at.isoformat(), "lines": lines, "coverage": ours[0], "same_lines": lines == lock["lines"],
            "lineups": sum(x["lineup"] for x in legs), "result": _graded(root, legs, lines, lock["issued"], finals, now)}


def grade(root, now, finals):
    """Every stored comparison, graded with the official settlement rules. Paired days only."""
    import v57_big_five as daily
    rows, reasons = [], Counter()
    for path in sorted((Path(root) / DIR / "v63_selector" / "named").glob("*.json")):
        saved, lock = read(path), v65.v63_of(read(daily.folder(root) / "decisions" / path.name))
        try:
            if not (slate.intact(saved) and saved["version"] == VERSION and saved["day"] == path.stem and saved["research_only"] is True
                    and slate.intact(lock) and saved["official_sha"] == lock["record_sha256"] and saved["cutoff"] == lock["cutoff"]):
                reasons["the stored comparison failed its checks"] += 1
                continue
            if saved["state"] != "recorded":
                reasons[saved["reason"]] += 1
                continue
            alt = saved["alternative"]
            ours, other = (_graded(root, x["legs"], x["lines"], lock["issued"], finals, now) for x in (lock, alt))
            if "verified" != ours["state"] or other["state"] != "verified":
                reasons["waiting for both results" if "pending" in (ours["state"], other["state"]) else "a match was void"] += 1
                continue
            old = saved["original_v63"]
            rows.append({"day": path.stem, "same_pair": saved["same_pair"], "named": ours, "automatic": other,
                         "named_coverage": lock["coverage"], "automatic_coverage": alt["coverage"],
                         "original_v63_hit": ours["scores"] in old["lines"] if old["state"] == "recorded" else None})
        except base.BAD:
            reasons["the stored comparison could not be read"] += 1
    return {"research_only": True, "live_change": False, **summary(rows), "not_compared": dict(sorted(reasons.items())), "recent": rows[-7:]}


def summary(rows):
    """Totals over days on which both pairs are settled. No verdict before V63's registered minimum."""
    from v62_shadow import interval
    n = len(rows)
    out = {"days": n, "same_pair": sum(r["same_pair"] for r in rows)}
    for who in ("named", "automatic"):
        out[who] = {"hits": sum(r[who]["hit"] for r in rows), "expected": round(sum(r[who + "_coverage"] for r in rows), 3),
                    "log_loss": round(sum(r[who]["log_loss"] for r in rows)/n, 5) if n else None,
                    "brier": round(sum(r[who]["brier"] for r in rows)/n, 5) if n else None}
    out["hit_difference"] = interval(rows, lambda r: int(r["named"]["hit"]) - int(r["automatic"]["hit"]))
    need = hybrid.RULES["minimum_settled_doubles"]
    out["evidence"] = "review" if n >= need else f"insufficient: {n} of {need} settled days"
    return out
