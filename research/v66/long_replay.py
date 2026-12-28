"""A long walk-forward replay of V66's score models and of its daily pair. Offline only: nothing live imports it.

    python research/v66/long_replay.py data work/long_replay.json 2025-07-01

Each Sydney week is forecast from matches that kicked off before it began. The archive does not say when every old
result first became known, so a result counts as known three hours after kickoff. That is a reconstruction. These are
retrospective numbers, never prospective ones, and the archive leans towards matches that bookmakers covered.
"""
from collections import defaultdict
from datetime import datetime, timedelta
import json
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import v66_model as M                                       # noqa: E402
from v66_data import SYD, UTC, day, history, known          # noqa: E402
from v66_scoreboard import interval, measure, ranges, wilson  # noqa: E402

DEPTH = 24                                                  # matches a day that can reach the best pair


def fits(rows, cut, arms):
    """{arm: (model, method)}. ``pool`` is how many average matches a team starts with, ``half`` the half-life in days."""
    out, keep = {}, dict(M.SETTINGS)
    for name, (pool, half, method) in arms.items():
        M.SETTINGS.update(keep, pool=pool, half_life_days=half or keep["half_life_days"])
        out[name] = (M.Fit(rows, cut, dynamic=bool(half)), method)
    M.SETTINGS.update(keep)
    return out


ARMS = {
    "A today": (12, None, "A"), "B Dixon-Coles": (12, None, "B"), "C posterior": (12, None, "C"), "D dispersion": (12, None, "D"),
    "half-life 90": (12, 90, "A"), "half-life 180": (12, 180, "A"), "half-life 365": (12, 365, "A"), "half-life 730": (12, 730, "A"),
    "365, pool 6": (6, 365, "A"), "365, pool 24": (24, 365, "A"), "365, posterior": (12, 365, "C"),
}


def grid_of(model, method, f):
    keep = M.SETTINGS["pool"]
    try:
        return M.fold(model.matrix(f, method))
    finally:
        M.SETTINGS["pool"] = keep


def best_pair(games):
    """The day's most concentrated pair. Only the matches with the heaviest five scores can be in it."""
    top = sorted(games, key=lambda g: -np.sort(g["grid"][:10, :10].ravel())[-5:].sum())[:DEPTH]
    return M.rank([dict(g) for g in top], keep=False)[0]


def replay(root, start, least=1):
    now = datetime.now(UTC)
    obs, _ = history(root, now)
    rows = sorted(((r[1] + 10800, *r[1:8], r[8], r[1] + 10800 if r[8] else None) for r in known(obs, now.timestamp())), key=lambda r: r[1])
    kicks = np.array([r[1] for r in rows])
    week = datetime.fromisoformat(start).replace(tzinfo=SYD)
    scores, picks = defaultdict(list), defaultdict(list)
    while week.timestamp() < now.timestamp() - 7 * 86400:
        cut, end = week.timestamp(), (week + timedelta(days=7)).timestamp()
        train = [r for r in rows[: np.searchsorted(kicks, cut)] if r[0] <= cut]
        games = rows[np.searchsorted(kicks, cut): np.searchsorted(kicks, end)]
        week += timedelta(days=7)
        if len(train) < 5000 or not games:
            continue
        models = fits(train, cut, ARMS)
        hist = models["A today"][0].hist
        games = [r for r in games if min(len(hist.get(r[3], ())), len(hist.get(r[4], ()))) >= least]
        for arm, (model, method) in models.items():
            by = defaultdict(list)
            for r in games:
                f = dict(id=r[2], ko=r[1], h=r[3], a=r[4], l=r[7], day=day(datetime.fromtimestamp(r[1], UTC)))
                f["grid"], f["score"] = grid_of(model, method, f), (r[5], r[6])
                f["n"] = min(len(hist[r[3]]), len(hist[r[4]]))
                scores[arm].append(dict(measure(f["grid"], f["score"]), day=f["day"], n=f["n"]))
                by[f["day"]].append(f)
            for d, fs in by.items():
                for rule, pool in (("any", fs), ("20+", [f for f in fs if f["n"] >= 20]), ("50+", [f for f in fs if f["n"] >= 50])):
                    pair = best_pair(pool) if len(pool) > 1 else None
                    if pair:
                        a, b = ("%d-%d" % next(f["score"] for f in pool if f["id"] == i) for i in pair["ids"])
                        picks[arm, rule].append(dict(day=d, coverage=pair["coverage"], hit=any(line[:2] == [a, b] for line in pair["lines"])))
        print(week.date(), len(train), len(games), flush=True)
    return scores, picks


def report(scores, picks):
    base = scores["A today"]
    out = dict(matches={}, doubles={})
    for arm, rows in scores.items():
        n, days = len(rows), [r["day"] for r in rows]
        bands = ranges([(r["top"], r["exact"]) for r in rows], (0, .08, .10, .12, .15, .20, .30, 1))
        out["matches"][arm] = dict(n=n, days=len(set(days)), log_loss=round(float(np.mean([r["loss"] for r in rows])), 5), brier=round(float(np.mean([r["brier"] for r in rows])), 5),
                                   exact=round(sum(r["exact"] for r in rows) / n, 5), five=round(sum(r["five"] for r in rows) / n, 5), result=round(sum(r["result"] for r in rows) / n, 5),
                                   result_loss=round(float(np.mean([r["result_loss"] for r in rows])), 5), gain_on_A=interval([a["loss"] - r["loss"] for a, r in zip(base, rows)], days), calibration=bands)
    for (arm, rule), rows in picks.items():
        n, hits, said = len(rows), sum(r["hit"] for r in rows), [r["coverage"] for r in rows]
        out["doubles"][f"{arm} | {rule}"] = dict(days=n, hits=hits, rate=round(hits / n, 4), range=wilson(hits, n), stated=round(float(np.mean(said)), 4),
                                                 log_loss=round(float(-np.mean([math.log(p if r["hit"] else 1 - p) for p, r in zip(said, rows)])), 5))
    return out


if __name__ == "__main__":
    result = report(*replay(Path(sys.argv[1]), sys.argv[3] if len(sys.argv) > 3 else "2025-07-01"))
    Path(sys.argv[2]).write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    for k, r in result["matches"].items():
        print(k, {x: r[x] for x in ("n", "log_loss", "brier", "exact", "five", "result", "result_loss", "gain_on_A")})
    for k, r in result["doubles"].items():
        print(k, r)
