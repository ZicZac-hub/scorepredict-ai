"""The pairs the owner names beside the day's official exact five: one or two a day.

Owner, 24 Dec 2026: "Make this official pick and also make the other unofficial pick". The pairs are in
``v59_owner_pair.EXTRAS`` and ``EXTRAS_2``. Each follows the official pair's own rules: the same match grids, the same
half model and half prices, the same price limits and lock times. Everything else is separate:

* its record is ``data/zz_agents/unofficial_pairs/decisions/<day>.json`` (``unofficial_pairs_2`` for the second one),
  written once, sealed and marked ``official: False``. No official reader looks there;
* it is worked out after the official decision of the same run and can never delay or replace it. One pair of the
  owner's can never stop the other;
* its result is graded beside the official results and is never added to them.

From V65's first day (29 Dec 2026) the pairs get V65's grids like the official one, and V63's own answer for the
same moment stays sealed inside the record.

From 29 Dec 2026 (owner: "same time research and priority as official one") each open pair also has a preview, made
by every run while its prices are fresh: five provisional lines that the reviewing agents read long before the lock, as
they read the official preview. A preview is never a pick, is never graded and is not read by any lock.

From 1 Jan 2027 their locks wait for Claude's check of both matches like the official one, half an hour at most (``claude_first``).
"""
from pathlib import Path

import claude_first
import v47_pro_five as V
import v53_slate as slate
import v56_double as base
import v59_owner_pair as owner
import v61_owner_lock as midnight
import v62_official as official
import v62_prices as pricing
import v63_double as hybrid
import v63_inputs as inputs
import v65_adapters as adapters
import v65_double as v65
from v56_double import settle
from zz_agent_tools import BIG_FIVE_DIR, DIR, OWN_TRACKS, write

VERSION = "unofficial-pair-1"
FIRST = "unofficial"                      # the track of the day's first unofficial pair
PREVIEW = "preview.json"
BAD = base.BAD


def path_of(root, day, track=FIRST):
    return Path(root) / DIR / OWN_TRACKS[track] / "decisions" / (str(day) + ".json")


def _plain(found):
    return {"asked": found["asked"], "games": [dict(g) for g in found["games"]]}


def _named(day, track):
    """What a status row says first. The first pair's rows are as they always were."""
    return {"day": str(day), **({} if track == FIRST else {"track": track})}


def valid(rec, day, root=None, track=FIRST):
    """The record's own numbers, worked out again, and its times. From V65's start the V65 fields come first and
    V63's unofficial answer inside them is then checked as before. ``root``: the data folder of the record."""
    try:
        if v65.is_v65(rec):
            if rec["official"] is not False:
                return False
            rec = v65.unwrap(rec, Path(root or V.ROOT) / DIR / BIG_FIVE_DIR, day, version=v65.UNOFFICIAL)
        found = owner.extra(day, track)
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


def _legs(root, now, day, found):
    """(match records, the two blended legs, None) by the lock's own rules, or (.., .., why not)."""
    games, legs, blocked = midnight.scan(root, now, day, found)
    if len(legs) != 2 or not base.distinct(legs[0]["fixture"], legs[1]["fixture"]):
        return games, legs, "; ".join(f"{k}: {v}" for k, v in blocked.items()) or "Two different matches with prices are needed"
    return games, [hybrid.blend(x) for x in legs], None


def _lock_one(ctx, day, track, found, second):
    """One status row for one pair: locked, waiting with the reason, closed or invalid."""
    root, now = ctx.root, ctx.now
    row, path = _named(day, track), path_of(ctx.root, day, track)
    saved = base.read(path)
    if saved is not None or path.exists():
        return {**row, "state": "locked" if valid(saved, day, root, track) else "invalid"}
    first = owner.first_kickoff(root, day, found)
    if first is None:
        return {**row, "state": "waiting", "reason": "A match is not in the fixture list yet"}
    if now > first - owner.LAST_LOCK:
        return {**row, "state": "closed", "reason": "The deadline passed without a lock"}
    if now < owner.lock_opens(day, first, found):
        return {**row, "state": "waiting", "reason": "It locks when its window opens"}
    games, legs, why = _legs(root, now, day, found)
    if why:
        return {**row, "state": "waiting", "reason": why}
    if any(official.sources_problem(root, x, now) for x in legs):
        return {**row, "state": "waiting", "reason": "The stored prices do not match the ones used"}
    joint = slate.five_of(*(slate._leg_top(x["grid"]) for x in legs))
    if not joint:
        return {**row, "state": "waiting", "reason": "The five most likely lines are not exact scores"}
    checked = midnight.claude_look(ctx, day, legs, now, owner.lock_opens(day, first, found), first)
    if checked and checked["state"] == "waiting":
        return {**row, "state": "waiting", "reason": claude_first.why(checked)}
    mass, lines = joint
    release, answers = v65.active(root, Path(root) / DIR / BIG_FIVE_DIR, day, now, getattr(ctx, "env", None)), None
    if release:
        chosen_weights = v65.weights(root)
        answers = v65.answers_for(second(), legs, v65.league_ids(root, day, legs, games))
    policy = {"input_policy": inputs.VERSION, "games": games} if inputs.wanted(day) else {}
    rec = hybrid.seal({**policy, "version": VERSION, "official": False, "research_only": True, "day": day, "pair": _plain(found), "legs": legs,
                       "lines": [base.strings(u, v) for _, u, v, _, _ in lines],
                       "chances": [round(float(p), 6) for p, *_ in lines], "coverage": mass,
                       "ranking_score": mass * legs[0]["reliability"] * legs[1]["reliability"],
                       "cutoff": now.isoformat(), "issued": base.now_at_write(ctx).isoformat()})
    if release:
        rec = v65.promote(rec, release, chosen_weights, answers, version=v65.UNOFFICIAL)
    if rec is None or not valid(rec, day, root, track):
        return {**row, "state": "waiting", "reason": "The new record failed its own checks"}
    V._once(path, rec)
    if checked:
        try:
            claude_first.keep(root, day, checked, rec.get("record_sha256"), track)
        except (*BAD, OSError):                  # the five are saved: a note beside them may fail
            pass
    return {**row, "state": "locked"}


def _once(root, now):
    """V64's team strengths at this cutoff, learned when the first pair asks and shared by the others."""
    made = []

    def second():
        if not made:
            made.append(adapters.Second(root, now))
        return made[0]
    return second


def lock(ctx):
    """Lock each open unofficial pair that is due. One plain status row for every pair looked at. A pair that cannot be
    worked out says so and never keeps the next one from its lock."""
    out, second = [], _once(ctx.root, ctx.now)
    for day in base.days(ctx.now):
        for track, found in owner.extras(day):
            try:
                out.append(_lock_one(ctx, day, track, found, second))
            except Exception as exc:  # noqa: BLE001  reported by zz-pairs; the other pair still gets its lock
                out.append({**_named(day, track), "state": "error", "reason": type(exc).__name__})
    return out


# ------------------------------------------------------------------ preview: what the agents review before the lock

def _preview_path(root, track):
    return Path(root) / DIR / OWN_TRACKS[track] / PREVIEW


def open_preview(root, track, now):
    """The pair's provisional lines while they may still be shown, or None: intact, unexpired and not yet decided."""
    view = base.read(_preview_path(root, track))
    try:
        if (slate.intact(view) and view["preview_only"] is True and view["official"] is False and view["track"] == track
                and view["pair"] == _plain(owner.extra(view["day"], track)) and V.utc(view["as_of"]) <= V.utc(now) < V.utc(view["expires"])
                and not path_of(root, view["day"], track).exists()):
            return view
    except (*BAD, OSError):
        pass
    return None


def preview(ctx):
    """Five provisional lines for the nearest open day of each track. Written after all locking work of the run."""
    root, now, out, second = ctx.root, ctx.now, [], _once(ctx.root, ctx.now)
    folder = Path(root) / DIR / BIG_FIVE_DIR
    for track in OWN_TRACKS:
        for day in owner.days_ahead(now):
            found = owner.extra(day, track)
            if not found or path_of(root, day, track).exists():
                continue
            row = {"day": day, "track": track}
            try:
                first = owner.first_kickoff(root, day, found)
                if first is None or now > first - owner.LAST_LOCK:
                    continue
                young = open_preview(root, track, now)
                if young and young["day"] == day and (now - V.utc(young["as_of"])).total_seconds() < v65.PREVIEW_AGE:
                    out.append({**row, "state": "preview only", "coverage": young["coverage"], "lines": young["lines"]})
                    break
                games, legs, why = _legs(root, now, day, found)
                if why or not v65.active(root, folder, day, now, getattr(ctx, "env", None)):
                    out.append({**row, "state": "waiting", "reason": why or "V65 does not decide this day"})
                    break
                answers, w = v65.answers_for(second(), legs, v65.league_ids(root, day, legs, games)), v65.weights(root)
                made = [v65.combined(leg, a, y, w) for leg, (a, y) in zip(legs, answers)]
                lines = v65.published_five([m[0] for m in made], day)
                if not lines:
                    out.append({**row, "state": "waiting", "reason": "a folded score could outrank a line"})
                    break
                qa, qb = (v65.X.grid(m[0]["grid"]) for m in made)
                view = hybrid.seal({**row, "official": False, "preview_only": True, "eligible_for_grading": False, "prediction_engine": "V65", "pair": _plain(found),
                                    "as_of": now.isoformat(), "expires": min(pricing.for_fixture(root, x["fixture"], now)["expires"] for x in legs).isoformat(),
                                    "fixtures": [x["fixture"] for x in legs], "grids": [m[0]["grid"] for m in made], "states": [m[1]["state"] for m in made],
                                    "lines": lines[1], "chances": [round(float(qa[v65.X.cell(a)]*qb[v65.X.cell(b)]), 6) for a, b in lines[1]], "coverage": lines[0],
                                    "parts": [{k: [[round(float(x), 8) for x in r] for r in q] for k, q in p.items()} for p in v65._parts(legs, answers)]})
                write(_preview_path(root, track), view)
                out.append({**row, "state": "preview only", "coverage": view["coverage"], "lines": view["lines"]})
            except Exception as exc:  # noqa: BLE001  the other pair still gets its preview
                out.append({**row, "state": "error", "reason": type(exc).__name__})
            break
    return out


# ------------------------------------------------------------------ what the page and the audit show

def view(root, now, day, finals, track=FIRST):
    """What the page and the audit show for one unofficial pair of a day, or None."""
    found = owner.extra(day, track)
    if not found:
        return None
    now, path = V.utc(now), path_of(root, day, track)
    rec = base.read(path)
    first = owner.first_kickoff(root, day, found)
    out = {"day": str(day), "track": track, "teams": [f"{g['home_team']} v {g['away_team']}" for g in found["games"]], "state": "waiting",
           "opens": owner.lock_opens(day, first, found).isoformat() if first else None,
           "closes": (first - owner.LAST_LOCK).isoformat() if first else None}
    if path.exists():
        if not valid(rec, day, root, track):
            return {**out, "state": "invalid"}
        states = [settle.leg_state(root, x["fixture"], rec["issued"], finals, now) for x in rec["legs"]]
        status = settle.pair_state(states)
        scores = [s["score"] for s in states] if status == "verified" else None
        return {**out, "state": "locked" if status == "pending" else status, "issued": rec["issued"], "lines": rec["lines"], "chances": rec["chances"],
                "teams": [f"{x['fixture']['home_team']} v {x['fixture']['away_team']}" for x in rec["legs"]],
                "kickoffs": [x["fixture"]["kickoff_utc"] for x in rec["legs"]], "coverage": rec["coverage"],
                "scores": scores, "won": scores in rec["lines"] if scores else None}
    if first and now > first - owner.LAST_LOCK:
        return {**out, "state": "closed"}
    if first and first - now <= owner.AHEAD:
        # What the lock would refuse at this moment, in the words of the official pair's own check.
        out["problems"] = [r["text"] for r in owner.readiness(root, now, day, found) if r["state"] not in ("ready", "ageing")]
        if not out["problems"] and now >= V.utc(out["opens"]):
            out["problems"] = claude_first.waits(root, day, [f for _, f, _ in owner.resolve(root, now, day, found) if f], now, out["opens"], out["closes"])
    early = open_preview(root, track, now)
    if early and early["day"] == str(day):
        out.update(lines=early["lines"], chances=early["chances"], coverage=early["coverage"], as_of=early["as_of"], provisional=True,
                   teams=[f"{f['home_team']} v {f['away_team']}" for f in early["fixtures"]])
    return out


def grade(ctx):
    finals = V._results(ctx.root)
    return [view(ctx.root, ctx.now, day, finals, track) for day in owner.own_days()[-7:] for track, _ in owner.extras(day)]
