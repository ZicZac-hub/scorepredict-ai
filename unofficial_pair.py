"""A second pair the owner names beside the day's official exact five.

Owner, 24 Dec 2026: "Make this official pick and also make the other unofficial pick". The pair is in
``v59_owner_pair.EXTRAS``. It follows the official pair's own rules: the same match grids, the same half
model and half prices, the same price limits and lock times. Everything else is separate:

* its record is ``data/zz_agents/unofficial_pairs/decisions/<day>.json``, written once, sealed and marked
  ``official: False``. No official reader looks there;
* it is worked out after the official decision of the same run and can never delay or replace it;
* its result is graded beside the official results and is never added to them.

From V65's first day (29 Dec 2026) the pair gets V65's grids like the official one, and V63's own answer for the
same moment stays sealed inside the record.
"""
from pathlib import Path

import v47_pro_five as V
import v53_slate as slate
import v56_double as base
import v59_owner_pair as owner
import v61_owner_lock as midnight
import v62_official as official
import v63_double as hybrid
import v63_inputs as inputs
import v65_adapters as adapters
import v65_double as v65
from v56_double import settle
from zz_agent_tools import BIG_FIVE_DIR, DIR, UNOFFICIAL_DIR

VERSION = "unofficial-pair-1"
BAD = base.BAD


def path_of(root, day):
    return Path(root) / DIR / UNOFFICIAL_DIR / "decisions" / (str(day) + ".json")


def _plain(found):
    return {"asked": found["asked"], "games": [dict(g) for g in found["games"]]}


def valid(rec, day, root=None):
    """The record's own numbers, worked out again, and its times. From V65's start the V65 fields come first and
    V63's unofficial answer inside them is then checked as before. ``root``: the data folder of the record."""
    try:
        if v65.is_v65(rec):
            if rec["official"] is not False:
                return False
            rec = v65.unwrap(rec, Path(root or V.ROOT) / DIR / BIG_FIVE_DIR, day, version=v65.UNOFFICIAL)
        found = owner.extra(day)
        first = min(V.utc(x["fixture"]["kickoff_utc"]) for x in rec["legs"])
        return bool(slate.intact(rec) and rec["version"] == VERSION and rec["official"] is False and rec["day"] == str(day)
                    and rec["pair"] == _plain(found) and len(rec["legs"]) == 2
                    and all(owner.matches(x["fixture"], str(day), found) for x in rec["legs"])
                    and (rec.get("input_policy") is None or len(rec["games"]) == 2 and all(
                        x["source"] == g["record_sha256"] and not inputs.problem(g, V.utc(rec["cutoff"]))
                        for x, g in zip(rec["legs"], rec["games"])))
                    and owner.lock_opens(day, first, found) <= V.utc(rec["cutoff"]) <= V.utc(rec["issued"]) <= first - owner.LAST_LOCK
                    and midnight.same_lines(rec))
    except (*BAD, StopIteration, OSError):
        return False


def lock(ctx):
    """Lock each open unofficial pair that is due. One plain status row for every day looked at."""
    root, now, out = ctx.root, ctx.now, []
    for day in base.days(now):
        found = owner.extra(day)
        if not found:
            continue
        saved = base.read(path_of(root, day))
        if saved is not None or path_of(root, day).exists():
            out.append({"day": day, "state": "locked" if valid(saved, day, root) else "invalid"})
            continue
        first = owner.first_kickoff(root, day, found)
        if first is None:
            out.append({"day": day, "state": "waiting", "reason": "A match is not in the fixture list yet"})
            continue
        if now > first - owner.LAST_LOCK:
            out.append({"day": day, "state": "closed", "reason": "The deadline passed without a lock"})
            continue
        if now < owner.lock_opens(day, first, found):
            out.append({"day": day, "state": "waiting", "reason": "It locks when its window opens"})
            continue
        games, legs, blocked = midnight.scan(root, now, day, found)
        if len(legs) != 2 or not base.distinct(legs[0]["fixture"], legs[1]["fixture"]):
            out.append({"day": day, "state": "waiting", "reason": "; ".join(f"{k}: {v}" for k, v in blocked.items())
                        or "Two different matches with prices are needed"})
            continue
        legs = [hybrid.blend(x) for x in legs]
        moved = [w for w in (official.sources_problem(root, x, now) for x in legs) if w]
        if moved:
            out.append({"day": day, "state": "waiting", "reason": "The stored prices do not match the ones used"})
            continue
        joint = slate.five_of(*(slate._leg_top(x["grid"]) for x in legs))
        if not joint:
            out.append({"day": day, "state": "waiting", "reason": "The five most likely lines are not exact scores"})
            continue
        mass, lines = joint
        release, answers = v65.active(root, Path(root) / DIR / BIG_FIVE_DIR, day, now, getattr(ctx, "env", None)), None
        if release:
            chosen_weights = v65.weights(root)
            answers = v65.answers_for(adapters.Second(root, now), legs, v65.league_ids(root, day, legs, games))
        policy = {"input_policy": inputs.VERSION, "games": games} if inputs.wanted(day) else {}
        rec = hybrid.seal({**policy, "version": VERSION, "official": False, "research_only": True, "day": day, "pair": _plain(found), "legs": legs,
                           "lines": [base.strings(u, v) for _, u, v, _, _ in lines],
                           "chances": [round(float(p), 6) for p, *_ in lines], "coverage": mass,
                           "ranking_score": mass * legs[0]["reliability"] * legs[1]["reliability"],
                           "cutoff": now.isoformat(), "issued": base.now_at_write(ctx).isoformat()})
        if release:
            rec = v65.promote(rec, release, chosen_weights, answers, version=v65.UNOFFICIAL)
        if rec is None or not valid(rec, day, root):
            out.append({"day": day, "state": "waiting", "reason": "The new record failed its own checks"})
            continue
        V._once(path_of(root, day), rec)
        out.append({"day": day, "state": "locked"})
    return out


def view(root, now, day, finals):
    """What the page and the audit show for one day's unofficial pair, or None."""
    found = owner.extra(day)
    if not found:
        return None
    now, rec = V.utc(now), base.read(path_of(root, day))
    first = owner.first_kickoff(root, day, found)
    out = {"day": str(day), "teams": [f"{g['home_team']} v {g['away_team']}" for g in found["games"]], "state": "waiting",
           "opens": owner.lock_opens(day, first, found).isoformat() if first else None,
           "closes": (first - owner.LAST_LOCK).isoformat() if first else None}
    if path_of(root, day).exists():
        if not valid(rec, day, root):
            return {**out, "state": "invalid"}
        states = [settle.leg_state(root, x["fixture"], rec["issued"], finals, now) for x in rec["legs"]]
        status = settle.pair_state(states)
        scores = [s["score"] for s in states] if status == "verified" else None
        return {**out, "state": "locked" if status == "pending" else status, "issued": rec["issued"], "lines": rec["lines"], "chances": rec["chances"],
                "teams": [f"{x['fixture']['home_team']} v {x['fixture']['away_team']}" for x in rec["legs"]],
                "kickoffs": [x["fixture"]["kickoff_utc"] for x in rec["legs"]], "coverage": rec["coverage"],
                "scores": scores, "won": scores in rec["lines"] if scores else None}
    if first and now > first - owner.LAST_LOCK:
        out["state"] = "closed"
    return out


def grade(ctx):
    finals = V._results(ctx.root)
    return [view(ctx.root, ctx.now, day, finals) for day in sorted(owner.EXTRAS)[-7:]]
