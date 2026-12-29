"""Whole Sydney days again with the running engine itself, its clock set back: naming, waiting, lock, fallback and the three tracks.

    python research/v67/asof.py data work/v67            asof.json

Nothing is imitated. ``v67_worker.run`` works in a throwaway folder whose clock starts on 13 December 2026, when the archive
first held enough genuine receipts. Every pass sees only what had been received by its own moment: results, statistics, prices
and fixture lists, each by the receipt in its file. So the football side of a naming is that of the evening two days before, and
not that of the match day's midnight, which an earlier version of this study used by mistake.

What a replay cannot give back:

* **Prices nobody asked for.** The archive refreshed prices for other engines. The refresh that V67 makes before a naming and
  before a lock did not exist yet, so more days end without a pick here than would in reality.
* **The choice of the settings.** The coefficients are fitted again on results known before the first day (``fitted``). The 90%
  weight, the form of the scores and the rules were chosen by people who had seen some of these days. This is a test of the
  machinery on real days. It is not independent evidence of its accuracy.
"""
import argparse
from collections import Counter
import copy
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shutil

import numpy as np

import replay as Y
import v67_agents as A
import v67_config as C
import v67_football as F
import v67_results as R
import v67_select as S
import v67_tracks as T
import v67_worker as W

FIRST = datetime(2026, 12, 13, 7, tzinfo=timezone.utc)       # 6 pm Sydney two days before the first match day
AGE = timedelta(hours=6)                                     # the football memory is built again after so long: older, never newer
LINKED = ("v47_pro_five", "v24_market_catalog", "v21_sources")


def fitted(root, work, cut):
    """The equation as it could have been fitted before ``cut``: inputs from their receipts, results known by then."""
    foot = Y.Football(root, work)
    past = foot.ok & (foot.known < cut.timestamp())
    b = Y.solve(foot.D[past].reshape(-1, foot.D.shape[2]), np.minimum(foot.goals[past], 6).ravel(), Y.RIDGE)
    return dict(zip(F.NAMES, map(float, b))), int(past.sum())


def stage(root, place, coefficients):
    """A folder that looks like ``data`` to the engine: the archive by links, fixture lists in the form V67 reads, no V67 records."""
    root, place = Path(root).resolve(), Path(place)
    shutil.rmtree(place, ignore_errors=True)
    raw = place / "zz_agents" / "v66" / "raw"
    raw.mkdir(parents=True)
    for name in LINKED:
        if (root / name).exists():
            os.symlink(root / name, place / name)
    if (root / "zz_agents/v66/teams").exists():
        os.symlink(root / "zz_agents/v66/teams", raw.parent / "teams")
    for path in (root / "zz_agents/v66/raw").glob("*.json"):
        os.symlink(path, raw / path.name)
    for path in (root / "v47_pro_five/fixture_lists").glob("*/*.json"):              # the lists of the days before V66 kept its own
        doc = C.read(path) or {}
        try:
            at = C.utc(doc["fetched_at_utc"])
        except C.BAD:
            continue
        name = f"{doc['date']}-{at.strftime('%Y%m%dT%H%M%S%f')}.json"
        if not (raw / name).exists():
            (raw / name).write_text(json.dumps({**doc, "provider": "API-Football"}))
    own = place / C.DIR
    own.mkdir()
    for name in ("market", "weights", "state_model", "switch", "trials"):
        if (root / C.DIR / f"{name}.json").exists():
            shutil.copy(root / C.DIR / f"{name}.json", own / f"{name}.json")
    old = C.read(root / C.DIR / "football.json")
    (own / "football.json").write_text(json.dumps(C.seal({**old, "coefficients": coefficients, "note": "replay only"})))
    return place


class Memory(A.Work):
    """A pass that keeps the football memory of the last hours. The cutoff is always the moment of the pass."""
    kept = None

    def football(self, newest=None):
        now = C.utc(self.clock())
        if Memory.kept is None or not timedelta(0) <= now - Memory.kept[0] <= AGE:
            Memory.kept = now, F.Football(self.root, now, self.s["football"])
        foot = copy.copy(Memory.kept[1])
        foot.cutoff = now
        return foot, None


def played(place, first, until, say=print):
    """Pass after pass from ``first`` to ``until`` as the workflow makes them. Time jumps to the next step that is due."""
    keep = A.Work, C.FIRST_DAY, T.FROM_DAY, dict(C.STAGES)
    A.Work, C.FIRST_DAY, T.FROM_DAY = Memory, C.later(C.sydney_day(first), 2), C.later(C.sydney_day(first), 2)
    C.STAGES.clear()                                          # the research moments decide nothing
    Memory.kept, now, passes = None, first, 0
    try:
        while now < until:
            states, after = W.run(place, lambda: now, {}, only=("zz-pairs", "zz-scores"))
            passes += 1
            for name, x in states.items():
                if x["error"]:
                    raise RuntimeError(f"{now.isoformat()} {name}: {x['error']}")
            step = after - now if after and after > now else timedelta(minutes=4 if after else 30)
            now += min(max(step, timedelta(minutes=1)), timedelta(hours=2))
            if passes % 50 == 0:
                say(now.isoformat(timespec="minutes"), passes, "passes")
    finally:
        A.Work, C.FIRST_DAY, T.FROM_DAY = keep[:3]
        C.STAGES.update(keep[3])
    return passes


def summary(place, first, until):
    """Every scheduled day with how it went, and the three tracks, graded with the scores verified by now."""
    s, now = C.settings(place), datetime.now(timezone.utc)
    last = C.sydney_day(until - timedelta(hours=1))
    for kind in ("decisions", "tracks", "comparisons", "skips"):         # a day that had only begun says nothing: it could still have ended without a pick
        for path in (C.folder(place) / kind).glob("????-??-??*"):
            if path.name[:10] > last:
                shutil.rmtree(path) if path.is_dir() else path.unlink()
    found = R.Scores(place, now)
    R.settle(place, now, found)
    R.settle_tracks(place, now, found)
    days, day = [], C.later(C.sydney_day(first), 2)
    while day <= last:
        rec, named, gone, none = S.decision(place, day), S.nomination(place, day), S.withdrawn(place, day), C.read(S.path_of(place, "skips", day))
        grade = C.read(S.path_of(place, "results", day)) or {}
        row = {"day": day, "named_at": named and named["made"], "candidates": named and [named["listed"], named["worked_out"]], "withdrawn": gone and gone["why"], "route": rec and rec["route"], "issued": rec and rec["issued"], "coverage": rec and rec["coverage"],
               "state": grade.get("state") if rec else "no pick", "why": none and none["why"]}
        if named and rec and rec["route"] == "named":
            row["same_pair_as_named"] = S.identity(named["pair"]) == S.identity(rec["fixtures"])
        days.append(row)
        day = C.later(day, 1)
    done = [d for d in days if d["state"] in R.DONE]
    hits = sum(d["state"] == "won" for d in done)
    return {"kind": "the running engine on real days, information as of each moment. Not independent evidence of accuracy", "from": days[0]["day"], "to": days[-1]["day"], "scheduled_days": len(days), "named": sum(d["named_at"] is not None for d in days),
            "locked": sum(d["route"] is not None for d in days), "by_the_automatic_route": sum(d["route"] == "automatic" for d in days), "withdrawn": sum(d["withdrawn"] is not None for d in days), "no_pick": sum(d["state"] == "no pick" for d in days),
            "states": dict(Counter(d["state"] for d in days)), "settled": len(done), "hits": hits, "range": R.wilson(hits, len(done)) if done else None, "expected": round(sum(d["coverage"] for d in done), 3), "hits_per_scheduled_day": round(hits/len(days), 4),
            "same_locked_pair": R.comparisons(place, found, s)["table"], "tracks": R.track_table(place), "faults": W.check(place), "days": days}


def main(args):
    say = lambda *x: print(datetime.now().strftime("%H:%M:%S"), *x, flush=True)                          # noqa: E731
    until = args.until or datetime.now(timezone.utc) - timedelta(hours=30)
    coefficients, matches = fitted(args.root, args.work, FIRST)
    place = stage(args.root, args.work / "asof", coefficients)
    say("fitted on", matches, "matches known before", FIRST.isoformat())
    passes = played(place, FIRST, until, say)
    out = {"made": datetime.now(timezone.utc).isoformat(timespec="seconds"), "fitted_on": matches, "passes": passes, **summary(place, FIRST, until)}
    (Y.HERE / "asof.json").write_text(json.dumps(out, indent=1, default=str) + "\n", encoding="utf-8")
    say({k: out[k] for k in ("scheduled_days", "named", "locked", "settled", "hits", "expected")})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("root", type=Path)
    p.add_argument("work", type=Path)
    p.add_argument("--until", type=lambda x: C.utc(x))
    main(p.parse_args())
