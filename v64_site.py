"""What the website may show of V64. Reads ``data/v64`` only. None while V64 is off or in private testing.

The official V63 section, its numbers and its record do not use this. If anything here fails, the page is
the same as without V64.
"""
from datetime import timedelta

import v47_pro_five as V
import v59_owner_pair as owner
import v64_config as config
import v64_worker as worker
from zz_agent_tools import wilson

DAYS_SHOWN = 7
BEFORE_LOCK = ("60", "120", config.SAME_AS_V63)


def _percent(p, digits=2):
    return None if p is None else round(100*float(p), digits)


def _legs(rec):
    return [{"match": f"{x['fixture']['home_team']} v {x['fixture']['away_team']}", "kickoff": x["fixture"]["kickoff_utc"],
             "lineups": x["news"]["lineups_confirmed"], "evidence": x["evidence"]["label"], "missing": x["evidence"]["missing"],
             "goals": x["outlook"]["expected_goals"], "high": _percent(x["outlook"]["total_4_or_more"], 1),
             "home": _percent(x["outlook"]["home"], 1), "draw": _percent(x["outlook"]["draw"], 1), "away": _percent(x["outlook"]["away"], 1)}
            for x in rec["legs"]]


def _day(root, day, now, row):
    found = owner.extra(day)
    first = owner.first_kickoff(root, day, found)
    out = {"day": day, "teams": [f"{g['home_team']} v {g['away_team']}" for g in found["games"]], "legs": [], "lines": [], "warnings": [],
           "locks_at": first and (first - timedelta(minutes=config.WINDOWS[config.LOCK_WINDOW])).isoformat(),
           "closes": first and (first - config.LAST_LOCK).isoformat(), "state": "waiting"}
    rec, got = (row or {}).get("record"), (row or {}).get("lock") or {}
    if got.get("state") == "invalid":
        return {**out, "state": "invalid"}
    if rec is None:
        if first and now > first - config.LAST_LOCK:
            return {**out, "state": "closed"}
        saved = (worker.read(worker.pair_folder(root, day, found) / f"{name}.json") for name in BEFORE_LOCK)
        rec = max((x for x in saved if worker.valid(x, day, found)), key=lambda x: x["cutoff"], default=None)
        if rec is None:
            return out
        out["state"] = "preview"
    else:
        out.update(state="locked" if got["state"] == "pending" else got["state"], locked=rec["locked"], scores=got["scores"], won=got.get("hit"), rank=got.get("rank"))
    theirs = rec.get("v63") or {}
    out.update(legs=_legs(rec), cutoff=rec["cutoff"], warnings=[w["text"] for w in rec["warnings"]],
               lines=[[a, b, _percent(p), _percent(q), _percent(r)] for (a, b), p, q, r in zip(rec["lines"], rec["first"], rec["second"], rec["chances"])],
               any_line=_percent(rec["any_line"], 1), no_line=_percent(rec["no_line"], 1),
               v63={"lines": theirs.get("lines"), "any_line": _percent(theirs.get("any_line"), 1), "won": (got.get("v63") or {}).get("hit")})
    return out


def _record(rows):
    """V64's own hits and misses, and both rules on the pairs that have both. Never added to the official record."""
    done = [r for r in rows if r["lock"].get("hit") is not None]
    both = [r for r in done if r["lock"].get("v63")]
    hits = sum(r["lock"]["hit"] for r in done)
    chance = wilson(hits, len(done))
    return {"settled": len(done), "hits": hits, "misses": len(done) - hits, "rate": _percent(hits/len(done), 1) if done else None,
            "range": chance and [_percent(x, 0) for x in chance], "expected": round(sum(r["record"]["any_line"] for r in done), 2),
            "compared": len(both), "v64_hits": sum(r["lock"]["hit"] for r in both), "v63_hits": sum(r["lock"]["v63"]["hit"] for r in both),
            "v64_rank": sorted(r["lock"]["rank"] for r in both)[len(both)//2] if both else None,
            "v63_rank": sorted(r["lock"]["v63"]["rank"] for r in both)[len(both)//2] if both else None}


def view(root, now, finals, env=None):
    """The V64 Unofficial section, or None when this copy of the website may not show it."""
    mode = config.visible(root, env)
    if mode is None:
        return None
    now = V.utc(now)
    rows = {r["day"]: r for r in worker.results(root, now, finals)}
    since = min(rows, default=None)
    days = [d for d in sorted(owner.EXTRAS) if d in rows or d >= V.sydney_day(now) and (since is None or d >= since)][-DAYS_SHOWN:]
    return {"mode": mode, "days": [_day(root, d, now, rows.get(d)) for d in days], "record": _record(list(rows.values()))}
