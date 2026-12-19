"""Point-in-time rules shared by historical training, replays and the live lock.

Three mismatches between research and production, found 18 Dec 2026 and repaired here:

1. **Decision time.** Training priced every game 20 minutes before its kickoff; the live
   double locks 60 minutes before the earlier one. 438 of 3,455 training games (12.7%) had
   no usable price at 60 minutes, and 47 more had different prices. ``v51_research.settled``
   now prices at the live lead (``LEAD``).
2. **Base grid.** The V52 layer was fitted on the market base but applied to V51's
   full-evidence grid. ``live_base`` rebuilds that grid for settled games, each with evidence
   weights fitted only on games whose result was public before that day's first possible lock.
3. **Results after the cutoff.** "Earlier day" is not "already known": a game of the previous
   Sydney day can end after the next day's lock window opens. ``known_at`` / ``day_start``
   are the test used everywhere.

Evidence for games before V51's live collection is a reconstruction (lists fetched later, a
result counted as public ``RESULT_PUBLIC_AFTER`` after kickoff); ``official_replay`` uses only
genuinely received inputs and must reproduce a frozen pick exactly.
"""
from datetime import timedelta
from pathlib import Path

import numpy as np

import v47_pro_five as V
import v51_full_evidence as F
import v51_model as M
import v51_sources as S

LEAD = timedelta(minutes=F.DEFAULT_LOCK_MINUTES)
TRAIN_SHARE = 0.6
HALF_LIFE = 365


def known_at(kickoff):
    """When a result counts as public in a reconstruction."""
    return V.utc(kickoff) + S.RESULT_PUBLIC_AFTER


def day_start(day):
    """First instant at which any game of this Sydney day can lock."""
    return F.day_window(day, F.DEFAULT_LOCK_MINUTES)[0]


def earlier(rows, day):
    """Rows usable for a decision on ``day``: an earlier Sydney day and already known."""
    start = day_start(day)
    return [r for r in rows if r["day"] < day and known_at(r["kickoff_utc"]) < start]


def evidence_weights(built, days):
    """{day: V51 evidence weights} with the live procedure on earlier, known games only."""
    out = {}
    for day in days:
        train = earlier(built, day)
        if len(train) < 2 * M.MIN_ROWS:
            out[day] = {}
            continue
        dates = sorted({r["day"] for r in train})
        split = dates[max(1, int(len(dates) * TRAIN_SHARE))] if len(dates) > 1 else dates[0]
        groups, _ = M.validated_groups([r for r in train if r["day"] < split], [r for r in train if r["day"] >= split])
        names = [n for g in groups for n in M.GROUPS[g]]
        out[day] = M.fit(train, active=names)["params"] if names else {}
    return out


def live_base(root, rows, *, half_life=None):
    """{fixture id: {"grid", "core"}}: V51's full-evidence grid as the live lock would hold it."""
    import v51_research as R
    half_life = half_life or F.load_weights(root).get("half_life") or HALF_LIFE
    built = R.build(root, rows, half_life)
    if not built:
        return {}
    weights = evidence_weights(built, sorted({r["day"] for r in built}))
    zero = {p: 0.0 for p in M.PARAMS}
    out = {}
    for r in built:
        params = {**zero, **weights[r["day"]]}
        grid = M.combine(r["market"], r["comps"], params, r["feats"], params) if weights[r["day"]] else r["market"]
        out[str(r["fixture_id"])] = {"grid": np.asarray(grid, dtype=float), "core": bool(r["core"])}
    return out


def official_replay(root, day, *, worldwide=True):
    """Replay one frozen official V52 decision from received inputs only.

    Walks every lock instant of the day up to the frozen cutoff with the live code and
    compares the pair, the five lines and their estimated chance with the record."""
    import v52_live as live
    root = Path(root)
    rec = S._read(root / V.OUT_NAME / live.SET_DIR / f"{day}.json")
    if not rec:
        return {"day": day, "status": "no_record"}
    at = V.utc(rec["decision_cutoff_utc"])
    slates = live.Slates(root, worldwide, rec.get("lock_minutes_before_kickoff") or F.DEFAULT_LOCK_MINUTES)
    view = live._OfficialPairSlates(slates, day) if day >= live.FALLBACK_FROM_DAY else slates
    walk = live.E.walk_day(view, "big", day, at, F.DEFAULT_LOCK_MINUTES, {})
    out = {"day": day, "cutoff_utc": at.isoformat(), "status": walk["state"], "reproduced": False}
    if walk["state"] != "decided":
        return out
    chance, first, second, lines = walk["result"]["ranked"][0]
    ids = [str(m["row"]["forecast"]["fixture_id"]) for m in (first, second)]
    same = {"cutoff": walk["at"] == at, "pair": ids == [str(f["fixture_id"]) for f in rec["fixtures"]],
            "lines": [(x["score1"], x["score2"]) for x in lines[:5]]
            == [(x["score1"], x["score2"]) for x in rec["five"]["lines"]],
            "chance": abs(chance - rec["five"]["estimated_coverage"]) < 1e-9}
    out.update(same=same, reproduced=all(same.values()), eligible_pairs=len(walk["result"]["ranked"]))
    return out
