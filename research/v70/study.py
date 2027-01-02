"""V70's past test and the fit of its frozen score-shape correction. Research only: it changes nothing but ``v70_shape.json``, and that
only with ``--fit``. It needs scipy, which the engine itself does not.

    git clone --depth 1 https://github.com/xgabora/club-football-match-data-2000-2025
    python research/v70/study.py --matches .../data/Matches.csv --replay      the daily card from 2009 on, V69's method beside V70's
    python research/v70/study.py --matches .../data/Matches.csv --fit         the correction from every priced match
    python research/v70/study.py --stored                                     this repository's own stored matches, from 7 December 2026 on

``--replay``: every fitted part of a year comes from earlier years only, for V69's method too. One card a day, five lines, no look at
exact-score odds, which the data set does not have. A replay is never a live result.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
import v69_model as N                                                          # noqa: E402
import v69_results as R                                                        # noqa: E402
import v70_model as M                                                          # noqa: E402

RESULT, GOALS = ["OddHome", "OddDraw", "OddAway"], ["Over25", "Under25"]
RIDGE, FIRST = 300., 2009
SHARED = N.COMMON**2


# ------------------------------------------------------------------ the public data set

def load(path):
    import pandas as pd
    d = pd.read_csv(path, low_memory=False).dropna(subset=["FTHome", "FTAway"]).reset_index(drop=True)
    good = (d[RESULT + GOALS] > 1).all(axis=1)
    for cols in (RESULT, GOALS):
        s = (1/d[cols]).sum(axis=1)
        good &= (s > 1) & (s <= 1 + M.MOST_MARGIN)
    return d, good.to_numpy()


def log_rates(d):
    return M.solve(M.power(1/d[RESULT].to_numpy(float)), M.power(1/d[GOALS].to_numpy(float))[:, 0])


def fit(q, x, hg, ag, ridge=RIDGE):
    """The correction in ``v69_model.atlas``'s form: 37 classes (36 common scores, all others) on top of the table's own logs, by maximum
    likelihood with a ridge on every slope."""
    from scipy.optimize import minimize
    mean, sd = x.mean(0), x.std(0)
    z = np.column_stack([np.ones(len(x)), (x - mean)/sd])
    c = q[:, :N.COMMON, :N.COMMON].reshape(len(q), -1)
    logs = np.log(np.column_stack([c, np.clip(1 - c.sum(1), 1e-9, None)]) + 1e-12)
    y = np.where((hg < N.COMMON) & (ag < N.COMMON), N.COMMON*hg + ag, SHARED)
    row, real = np.arange(len(y)), np.zeros_like(logs)
    real[row, y] = 1
    hold = np.array([1., *[ridge]*(z.shape[1] - 1)])[:, None]

    def loss(w):
        w = w.reshape(z.shape[1], SHARED + 1)
        s = logs + z @ w
        top = s.max(1, keepdims=True)
        e = np.exp(s - top)
        total = e.sum(1, keepdims=True)
        return -(s[row, y] - top[:, 0] - np.log(total[:, 0])).sum() + .5*(hold*w*w).sum(), (z.T @ (e/total - real) + hold*w).ravel()
    got = minimize(loss, np.zeros(z.shape[1]*(SHARED + 1)), jac=True, method="L-BFGS-B", options={"maxiter": 500, "ftol": 1e-12, "gtol": 1e-3})
    return {"mean": mean.tolist(), "sd": sd.tolist(), "table": got.x.reshape(-1, SHARED + 1).tolist()}


def log_loss(q, hg, ag):
    top = N.CELLS - 1
    return -np.log(np.maximum(q[np.arange(len(q)), np.minimum(hg, top), np.minimum(ag, top)], 1e-12))


def past(d):
    """V69's numbers before every match, by its own walk. The data set has no kickoff time for most matches: 10:00 UTC, known two hours later."""
    teams = {t: n for n, t in enumerate(sorted({*d.HomeTeam.astype(str), *d.AwayTeam.astype(str)}))}
    leagues = {t: 1000 + n for n, t in enumerate(sorted(set(d.Division)))}
    ko = [datetime.fromisoformat(x).replace(hour=10, tzinfo=timezone.utc).timestamp() for x in d.MatchDate]
    rows = [(k + 6600, k, n, teams[h], teams[a], int(x), int(y), leagues[v]) for n, (k, h, a, x, y, v) in enumerate(zip(ko, d.HomeTeam.astype(str), d.AwayTeam.astype(str), d.FTHome, d.FTAway, d.Division))]
    walked = N.walk(rows)
    return np.array([walked[n] for n in range(len(rows))]), np.array([r[3] for r in rows]), np.array([r[4] for r in rows])


def replay(path, least=4):
    d, good = load(path)
    x, home, away = (v[good] for v in past(d))
    known = np.array([N.enough_history(v) for v in x])
    d = d[good]
    hg, ag, year, day = d.FTHome.to_numpy(int), d.FTAway.to_numpy(int), d.MatchDate.str[:4].to_numpy(int), d.MatchDate.to_numpy()
    logs = log_rates(d)
    plain, looks, raw = M.plain_tables(logs), M.looks_at(logs), N.raw_tables(x)
    grids = {"V69's method": np.zeros_like(plain), "Main markets only": plain, "V70": np.zeros_like(plain)}
    for y in range(FIRST, year.max() + 1):
        now, before = year == y, year < y
        grids["V70"][now] = N.atlas(plain[now], looks[now], fit(plain[before], looks[before], hg[before], ag[before]))
        before &= known
        own = {"atlases": {k: fit(q[before], v[before], hg[before], ag[before]) for k, (q, v) in raw.items()}}
        grids["V69's method"][now] = N.score_tables(x[now], own)[0]
    use, days, won, stated = known & (year >= FIRST), {}, {k: {} for k in grids}, {k: {} for k in grids}
    for i in np.flatnonzero(use):
        days.setdefault(day[i], []).append(i)
    for dd, some in sorted(days.items()):
        some = np.array(some)
        if len(some) < least:
            continue
        for k, q in grids.items():
            a, b, c = N.ranked_pairs(q[some], home[some], away[some])
            i, j = some[a[0]], some[b[0]]
            won[k][dd] = bool(N.grade(N.five_lines(q[i], q[j]), (hg[i], ag[i]), (hg[j], ag[j])))
            stated[k][dd] = float(c[0])
    base, out = won["V69's method"], {}
    for k, w in won.items():
        gained, lost = sum(w[v] and not base[v] for v in w), sum(base[v] and not w[v] for v in w)
        early, late = ([w[v] for v in w if (v < "2018") == e] for e in (True, False))
        high = [w[v] for v in w if stated[k][v] >= .1]
        out[k] = {"won": sum(w.values()), "won_per_100": round(100*sum(w.values())/len(w), 1), "stated_per_100": round(100*sum(stated[k].values())/len(w), 1), "gain_per_100": round(100*(gained - lost)/len(w), 1),
                  "gain_95_per_100": [round(100*v, 1) for v in R.gain_interval(gained, lost, len(w))], "to_2017_and_from_2018": [round(100*sum(v)/len(v), 1) for v in (early, late)],
                  "stated_10_or_more": [sum(high), len(high)], "longest_losing_run": R.longest_loss(w.values()), "log_loss": round(float(log_loss(grids[k][use], hg[use], ag[use]).mean()), 4)}
    return {"replay": True, "days": len(base), "matches": int(use.sum()), "priced_matches": int(good.sum()), "at_least": least, **out}


def write_shape(path):
    d, good = load(path)
    d = d[good]
    logs = log_rates(d)
    got = fit(M.plain_tables(logs), M.looks_at(logs), d.FTHome.to_numpy(int), d.FTAway.to_numpy(int))
    body = {"version": M.VERSION, "fitted_on": "Club Football Match Data 2000-2025 (xgabora, MIT licence): every match with Bet365 match-result and over/under 2.5 odds, ridge 300", "matches": len(d),
            "first_match": d.MatchDate.min(), "last_match": d.MatchDate.max(), "inputs": ["log home rate", "log away rate", "their squares", "their product"], "columns": "the 36 scores 0-0, 0-1 ... 5-5 row by row, then all others", **got}
    (REPO/"v70_shape.json").write_text(json.dumps(body) + "\n", encoding="utf-8")
    return {k: v for k, v in body.items() if k not in ("table", "mean", "sd")}


# ------------------------------------------------------------------ this repository's own matches

def stored(root, first="2026-12-07"):
    """Every senior match since ``first`` whose Bet365 prices were stored before 12 am Sydney of its day, V70 beside V69 on the same matches."""
    import v69_data as old
    import v70_config as C
    import v70_data as D
    import v70_results as Q
    now = datetime.now(timezone.utc)
    rows, names = old.history(root, now), {}
    for p in sorted((*(Path(root)/"v47_pro_five/fixture_lists").glob("*/*.json"), *(Path(root)/"zz_agents/v66/raw").glob("*.json"))):       # a league keeps its number
        for r in json.loads(p.read_text(encoding="utf-8")).get("fixtures") or ():
            if r.get("league_id") and r.get("league"):
                names[int(r["league_id"])] = r.get("country"), r["league"]
    walked, frozen69, frozen70, out, unnamed = N.walk(rows), N.settings(), M.shape(), {}, 0
    for r in rows:
        day = N.match_day(r[1])
        if day < first or not N.enough_history(walked[r[2]]):
            continue
        got = D.main_prices(root, r[2], C.stamp(r[1]), C.utc(C.midnight(day)))
        if got and r[7] not in names:
            unnamed += 1
        if not got or not N.senior(*names.get(r[7], (None, None)), r[7]):
            continue
        out.setdefault(day, []).append((r, got["prices"]))
    sums = []
    for day, some in sorted(out.items()):
        hg, ag = (np.array([r[k] for r, _ in some]) for k in (5, 6))
        a = log_loss(M.tables([p for _, p in some], frozen70)[0], hg, ag)
        b = log_loss(N.score_tables([walked[r[2]] for r, _ in some], frozen69)[0], hg, ag)
        sums.append((len(some), float(a.sum()), float(b.sum())))
    return {"days": len(sums), "without_a_league_name": unnamed, **Q.forecast_gain(sums)}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--matches", type=Path)
    p.add_argument("--root", type=Path, default=REPO/"data")
    p.add_argument("--least", type=int, default=4, help="usable matches a replayed day needs")
    p.add_argument("--replay", action="store_true")
    p.add_argument("--fit", action="store_true")
    p.add_argument("--stored", action="store_true")
    a = p.parse_args()
    if a.fit:
        print(json.dumps(write_shape(a.matches), indent=1))
    if a.replay:
        print(json.dumps(replay(a.matches, a.least), indent=1))
    if a.stored:
        print(json.dumps(stored(a.root), indent=1))
