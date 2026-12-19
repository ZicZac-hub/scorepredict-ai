"""One comparison of the production path against the alternatives, under the live lock's conditions.

Every settled league game is priced 60 minutes before kickoff, every fitted number comes from
games whose result was already public before the tested day's first possible lock, and one
Sydney day is one unit of evidence. Run ``python v53_research.py`` (add ``--markets`` for the
bookmaker-combination study). It writes ``data/v47_pro_five/v53/research.json``, ``REPORT.md``
and the reliability weights of the shadow arm M; it never changes a live pick.
"""
import argparse
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

import numpy as np

import v47_pro_five as V
import v51_model as M
import v51_sources as S
import v52_model as L
import v53_replay as P
import v53_slate as Z

MIN_TRAIN = 500
REPS = 4000
SEED = 53
RIDGE = 20.0
GAPS = ((0, 0.01, "same kickoff"), (0.01, 3, "up to 3 hours apart"), (3, 12, "3 to 12 hours apart"),
        (12, 48, "over 12 hours apart"))


def _cell(actual):
    return min(actual[0], M.G - 1), min(actual[1], M.G - 1)


def day_interval(values):
    """Mean of per-day values and its 95% day-bootstrap range."""
    arr = np.asarray(values, dtype=float)
    if not len(arr):
        return None
    rng = np.random.default_rng(SEED)
    means = np.sort(arr[rng.integers(0, len(arr), (REPS, len(arr)))].mean(axis=1))
    return {"mean": round(float(arr.mean()), 5), "low_95": round(float(means[int(0.025 * REPS)]), 5),
            "high_95": round(float(means[int(0.975 * REPS) - 1]), 5), "days": len(arr)}


# --------------------------------------------------------------- one grid per method and game

def poisson_grid(q):
    """Independent Poisson with the grid's own expected goals."""
    h, a = M.expected_goals(q)
    return M.dc_matrix(h, a, rho=0.0)


def walk_forward(root, rows=None):
    """Out-of-sample grids of every method for every game after the first ``MIN_TRAIN``."""
    import v51_research as R
    import v52_5_strength_shape as strength
    import v52_research as R52
    import v52_score_shape as shape
    rows = rows if rows is not None else R.settled(root)
    ds = R52.build_dataset(root, rows=rows)
    market = {str(r["fixture_id"]): r for r in rows}
    days = np.array(ds["days"])
    out, done = [], []
    for day in sorted(set(ds["days"])):
        mask = R52.train_mask(ds, day)
        if mask.sum() < MIN_TRAIN:
            continue
        layer = L.production(R52.subset(ds, mask))
        params = layer["params"]
        known = [g for g in done if g["known"] < P.day_start(day).timestamp() and max(g["actual"]) < M.G - 1]
        train = [(g["day"], g["grids"]["V52 (production)"], tuple(g["actual"])) for g in known]
        ratios = strength.fit(train)[0] if len(train) >= strength.MIN_FIT else None
        family = shape.fit(train) if len(train) >= strength.MIN_FIT else None
        for i in np.flatnonzero(days == day):
            meta, base, comps = ds["meta"][i], ds["bases"][i], ds["comps"][i]
            v52 = L.apply(base, comps, params)
            src = market[meta["fixture_id"]]
            grids = {"Market, smoothed": M.to_matrix(_smooth(src["probs"])), "V51 full evidence": L._norm(base),
                     "V52 (production)": v52,
                     "V52 without goal lines": L.apply(base, comps, layer["params_without_goal_lines"]),
                     "Independent Poisson": L._norm(poisson_grid(base)),
                     "Dixon-Coles": comps["dc"], "Bivariate Poisson": comps["biv"], "Negative binomial": comps["nb"]}
            grids["Model average"] = L._norm(sum(grids[k] for k in (
                "V52 (production)", "Dixon-Coles", "Bivariate Poisson", "Negative binomial")) / 4)
            if ratios is not None:
                grids["Score families (H)"] = shape.apply(v52, family)
                grids["Strength-conditioned families (V52.5)"] = strength.apply(v52, ratios)
            out.append({**meta, "day": day, "teams": src["teams"], "grids": grids,
                        "known": float(ds["known"][i])})
        done = out
    return out


def _smooth(probs):
    import v49_dc_challenger as C
    return C.smooth(probs)


# --------------------------------------------------------------- scoring

def score_methods(games, reference="V52 (production)"):
    """Per method: log loss, Brier, top-five hits, and the paired daily gain on the same games."""
    names = list(games[0]["grids"])
    if any("Score families (H)" in g["grids"] for g in games):
        names += [n for n in ("Score families (H)", "Strength-conditioned families (V52.5)") if n not in names]
    table = {}
    for name in names:
        use = [g for g in games if name in g["grids"]]
        loss = brier = top = expected = 0.0
        gain = defaultdict(list)
        for g in use:
            q, c = g["grids"][name], _cell(g["actual"])
            p, ref = max(float(q[c]), 1e-12), max(float(g["grids"][reference][c]), 1e-12)
            loss -= np.log(p)
            brier += 1 + float((q * q).sum()) - 2 * float(q[c])
            top += bool((q > q[c]).sum() < 5)
            expected += float(np.sort(q.ravel())[-5:].sum())
            gain[g["day"]].append(np.log(p) - np.log(ref))
        n = len(use)
        table[name] = {"games": n, "log_loss": round(float(loss) / n, 5), "brier": round(brier / n, 5),
                       "top_five_hits": int(top), "top_five_expected": round(expected, 1),
                       "gain_vs_production_per_day": day_interval([np.mean(v) for v in gain.values()])}
    return table


def eligible(g):
    return g["core"] and g["n_books"] >= 4


def pair_study(games, method="V52 (production)"):
    """Daily best pair of each pool, calibration of the highly ranked pairs, and kickoff gaps."""
    by_day = defaultdict(list)
    for g in games:
        by_day[g["day"]].append(g)
    pools = {"Major leagues only (official rule)": lambda g: eligible(g) and g["big"], "Every league": eligible}
    best = {name: {} for name in pools}
    ranks, gaps = defaultdict(lambda: [0, 0.0, 0]), defaultdict(lambda: [0, 0.0, 0])
    for day, items in by_day.items():
        for name, keep in pools.items():
            legs = {g["fixture_id"]: {"fixture_id": g["fixture_id"], "kickoff_utc": g["kickoff_utc"],
                                      "home_team_id": g["teams"][0], "away_team_id": g["teams"][1],
                                      "home_team": g["teams"][0], "away_team": g["teams"][1]}
                    for g in items if keep(g)}
            real = {g["fixture_id"]: tuple(g["actual"]) for g in items}
            ranked = Z.ranked_pairs(legs, {g["fixture_id"]: g["grids"][method] for g in items if keep(g)})
            rows = [(c, (real[a], real[b]) in {(x, y) for _, x, y, _, _ in joint}, a, b) for c, a, b, joint in ranked]
            if rows:
                best[name][day] = rows[0][:2]
            if name != "Every league":
                continue
            for limit in (1, 10, 100):
                if len(rows) >= limit:
                    ranks[limit][0] += 1
                    ranks[limit][1] += float(np.mean([r[0] for r in rows[:limit]]))
                    ranks[limit][2] += float(np.mean([r[1] for r in rows[:limit]]))
            for c, hit, a, b in rows:
                hours = abs((V.utc(legs[a]["kickoff_utc"]) - V.utc(legs[b]["kickoff_utc"])).total_seconds()) / 3600
                for lo, hi, label in GAPS:
                    if lo <= hours < hi:
                        gaps[label][0] += 1
                        gaps[label][1] += c
                        gaps[label][2] += hit
    common = sorted(set.intersection(*[set(v) for v in best.values()])) if best else []
    return {"days_with_both": len(common),
            "daily_best_pair": {name: {"days": len(common), "mean_estimated_chance": round(
                float(np.mean([v[d][0] for d in common])), 4) if common else None,
                "hits": int(sum(v[d][1] for d in common))} for name, v in best.items()},
            "top_ranked_pairs": {str(k): {"days": n, "predicted": round(p / n, 4), "observed": round(h / n, 4)}
                                 for k, (n, p, h) in sorted(ranks.items())},
            "kickoff_gap": {label: {"pairs": gaps[label][0], "predicted": round(gaps[label][1] / gaps[label][0], 4),
                                    "observed": round(gaps[label][2] / gaps[label][0], 4)}
                            for *_, label in GAPS if gaps[label][0]}}


SCORES = ("0-0", "1-0", "0-1", "1-1", "2-0", "0-2", "2-1", "1-2", "2-2", "3-0", "0-3", "3-1", "1-3", "3-2", "2-3",
          "4-0", "0-4", "4-1", "1-4", "5-0", "5-1")


def score_calibration(games, method="V52 (production)"):
    """Expected against observed frequency of each listed score, with Holm's correction."""
    import math
    out = {}
    for s in SCORES + ("any other score",):
        if s == "any other score":
            p = np.array([1 - sum(float(g["grids"][method][tuple(map(int, x.split("-")))]) for x in SCORES) for g in games])
            seen = sum(f"{g['actual'][0]}-{g['actual'][1]}" not in SCORES for g in games)
        else:
            h, a = map(int, s.split("-"))
            p = np.array([float(g["grids"][method][h, a]) for g in games])
            seen = sum(tuple(g["actual"]) == (h, a) for g in games)
        z = (seen - p.sum()) / math.sqrt(float((p * (1 - p)).sum()) or 1.0)
        out[s] = {"expected": round(float(p.sum()), 1), "observed": int(seen), "z": round(float(z), 2),
                  "p": math.erfc(abs(z) / math.sqrt(2))}
    stop = False
    for i, s in enumerate(sorted(out, key=lambda k: out[k]["p"])):
        stop = stop or out[s]["p"] >= 0.05 / (len(out) - i)
        out[s]["off_after_correction"] = not stop
        out[s]["p"] = round(out[s]["p"], 4)
    return out


def concentration_calibration(games, method="V52 (production)", bins=5):
    """Are the most concentrated matches, the ones a pair ranking favours, overconfident?"""
    rows = sorted((float(np.sort(g["grids"][method].ravel())[-5:].sum()),
                   bool((g["grids"][method] > g["grids"][method][_cell(g["actual"])]).sum() < 5))
                  for g in games if eligible(g))
    return [{"games": len(c), "predicted_top_five": round(float(np.mean([x[0] for x in c])), 4),
             "observed_top_five": round(float(np.mean([x[1] for x in c])), 4)}
            for c in np.array_split(np.array(rows, dtype=float), bins) if len(c)]


# --------------------------------------------------------------- reliability weights (shadow arm M)

def fit_reliability(games, method="V52 (production)", ridge=RIDGE, steps=50):
    """Newton fit of the tempering power 1 + w.features on out-of-sample grids."""
    logs = np.array([np.log(np.maximum(g["grids"][method], 1e-12)).ravel() for g in games])
    X = np.array([Z.reliability_features(g["grids"][method], g["grids"]["Market, smoothed"]) for g in games])
    y = np.array([_cell(g["actual"])[0] * M.G + _cell(g["actual"])[1] for g in games])
    w, idx = np.zeros(X.shape[1]), np.arange(len(games))
    for _ in range(steps):
        s = logs * (1 + X @ w)[:, None]
        s -= s.max(axis=1, keepdims=True)
        p = np.exp(s)
        p /= p.sum(axis=1, keepdims=True)
        mean = (p * logs).sum(axis=1)
        var = (p * logs ** 2).sum(axis=1) - mean ** 2
        grad = X.T @ (logs[idx, y] - mean) - ridge * w
        step = np.linalg.solve((X * var[:, None]).T @ X + ridge * np.eye(len(w)), grad)
        w += step
        if np.abs(step).max() < 1e-9:
            break
    return dict(zip(Z.FEATURES, (float(x) for x in w)))


def test_reliability(games, min_train=MIN_TRAIN):
    """Walk-forward gain of the reliability model, and what it does to the daily pair."""
    gain, base_hits, new_hits, n = [], 0, 0, 0
    for day in sorted({g["day"] for g in games}):
        train = [g for g in games if g["day"] < day and g["known"] < P.day_start(day).timestamp()]
        today = [g for g in games if g["day"] == day]
        if len(train) < min_train:
            continue
        w = fit_reliability(train)
        tuned = [dict(g, grids={**g["grids"], "tuned": Z.retemper(g["grids"]["V52 (production)"],
                                                                  g["grids"]["Market, smoothed"], w)}) for g in today]
        gain.append(float(np.mean([np.log(max(g["grids"]["tuned"][_cell(g["actual"])], 1e-12))
                                   - np.log(max(g["grids"]["V52 (production)"][_cell(g["actual"])], 1e-12)) for g in tuned])))
        a = pair_study(tuned)["top_ranked_pairs"].get("1")
        b = pair_study(tuned, "tuned")["top_ranked_pairs"].get("1")
        if a and b:
            n, base_hits, new_hits = n + 1, base_hits + a["observed"], new_hits + b["observed"]
    return {"log_score_gain_per_day": day_interval(gain), "daily_best_pair_days": n,
            "hits_production": int(base_hits), "hits_reliability": int(new_hits)}


# --------------------------------------------------------------- bookmaker combinations

def market_study(root, rows):
    """Alternative ways to combine the price lists, on the same games and the same cutoff."""
    import v47_archive as A
    import v49_dc_challenger as C
    import v53_market as K
    archived = {}
    for path in sorted((A._dir(root) / "odds").glob("*.json")):
        archived.update((A._read(path, {}) or {}).get("fixtures") or {})
    gain, loss, count = defaultdict(lambda: defaultdict(list)), defaultdict(float), 0
    for r in rows:
        kickoff, live = V.utc(r["kickoff_utc"]), r["source"] == "live"
        if not live and r["fixture_id"] not in archived:
            continue
        quotes = V.load_quotes(root, r["fixture_id"]) if live else A._archive_quotes(r["fixture_id"], archived[r["fixture_id"]])
        got = {}
        for name, combine in K.COMBINATIONS.items():
            m = K.distribution(quotes, cutoff=kickoff - P.LEAD, kickoff=kickoff, publication_only=not live, combine=combine)
            if m:
                q = M.to_matrix(C.smooth(V.exact_calibrated(None, m["probs"], root)))
                got[name] = -float(np.log(max(q[_cell(r["actual"])], 1e-12)))
        if len(got) != len(K.COMBINATIONS):
            continue
        count += 1
        for name, value in got.items():
            loss[name] += value
            gain[name][r["day"]].append(got["median_zero_fill"] - value)
    return {"games": count, "methods": {name: {"log_loss": round(loss[name] / count, 5), "gain_vs_production_per_day":
                                               day_interval([np.mean(v) for v in gain[name].values()])} for name in loss}}


# --------------------------------------------------------------- report

def _ci(x):
    return "–" if not x else f"{x['mean']:+.5f} ({x['low_95']:+.5f} to {x['high_95']:+.5f})"


def report_md(rep):
    m, pairs = rep["methods"], rep["pairs"]
    lines = ["# V53: production against the alternatives, at the live lock", "",
             f"Generated {rep['generated_at_utc']}. {rep['games']} settled league games over {rep['days']} Sydney days "
             f"({rep['first_day']} to {rep['last_day']}), each scored by numbers fitted on earlier, already public results. "
             "Historical replay: research only, not a record of issued picks.", "",
             "## Score models", "", "Gain is the daily mean log score against production on the same games; a method is "
             "better only if its whole range is above zero.", "",
             "| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |",
             "| --- | --- | --- | --- | --- | --- |"]
    for name, r in m.items():
        lines.append(f"| {name} | {r['games']} | {r['log_loss']} | {r['brier']} | {r['top_five_hits']} "
                     f"({r['top_five_expected']}) | {_ci(r['gain_vs_production_per_day'])} |")
    lines += ["", "## Which two matches", "", f"Best pair of the day on the {pairs['days_with_both']} days both pools had one.", "",
              "| Pool | Mean estimated chance | Hits |", "| --- | --- | --- |"]
    for name, r in pairs["daily_best_pair"].items():
        lines.append(f"| {name} | {r['mean_estimated_chance']} | {r['hits']} of {r['days']} |")
    lines += ["", "| Pairs per day, by rank | Days | Predicted | Observed |", "| --- | --- | --- | --- |"]
    lines += [f"| Top {k} | {r['days']} | {r['predicted']} | {r['observed']} |" for k, r in pairs["top_ranked_pairs"].items()]
    lines += ["", "| Kickoff gap | Pairs | Predicted | Observed |", "| --- | --- | --- | --- |"]
    lines += [f"| {k} | {r['pairs']} | {r['predicted']} | {r['observed']} |" for k, r in pairs["kickoff_gap"].items()]
    lines += ["", "Pairs of one day share matches, so these rows are far from independent.", "",
              "## Are concentrated matches overconfident?", "", "| Games | Predicted top five | Observed |", "| --- | --- | --- |"]
    lines += [f"| {r['games']} | {r['predicted_top_five']} | {r['observed_top_five']} |" for r in rep["concentration"]]
    lines += ["", "## Single scores", "", "| Score | Expected | Observed | z | Off after correction |", "| --- | --- | --- | --- | --- |"]
    lines += [f"| {k} | {r['expected']} | {r['observed']} | {r['z']} | {'yes' if r['off_after_correction'] else 'no'} |"
              for k, r in rep["scores"].items()]
    rel = rep["reliability"]["test"]
    lines += ["", "## Reliability model (shadow arm M)", "",
              f"Weights {json.dumps({k: round(v, 4) for k, v in rep['reliability']['weights'].items()})}. Walk-forward gain per day "
              f"{_ci(rel['log_score_gain_per_day'])}; best daily pair hit {rel['hits_reliability']} of "
              f"{rel['daily_best_pair_days']} days against {rel['hits_production']} for production. Shadow only.", ""]
    if rep.get("markets"):
        lines += ["## Combining the bookmakers", "", f"{rep['markets']['games']} games.", "",
                  "| Method | Log loss | Gain per day (95%) |", "| --- | --- | --- |"]
        lines += [f"| {k.replace('_', ' ')} | {r['log_loss']} | {_ci(r['gain_vs_production_per_day'])} |"
                  for k, r in rep["markets"]["methods"].items()]
        lines.append("")
    return "\n".join(lines)


def run(root=V.ROOT, *, now=None, markets=False, write=True, rows=None):
    import v51_research as R
    root, now = Path(root), V.utc(now or datetime.now(timezone.utc))
    rows = rows if rows is not None else R.settled(root)
    games = walk_forward(root, rows)
    if not games:
        return {"status": "not_enough_history", "games": 0}
    days = sorted({g["day"] for g in games})
    weights = fit_reliability(games)
    rep = {"version": "v53-research-v1", "generated_at_utc": now.isoformat(), "research_only": True, "games": len(games),
           "days": len(days), "first_day": days[0], "last_day": days[-1], "priced_games": len(rows),
           "lead_minutes": int(P.LEAD / timedelta(minutes=1)), "methods": score_methods(games), "pairs": pair_study(games),
           "concentration": concentration_calibration(games), "scores": score_calibration(games),
           "reliability": {"weights": weights, "test": test_reliability(games)}}
    if markets:
        rep["markets"] = market_study(root, rows)
    if write:
        base = Z.base(root)
        if not markets:      # the slower study keeps its last result until it is run again
            rep["markets"] = (S._read(base / "research.json") or {}).get("markets")
        stamp = now.strftime("%Y%m%dT%H%M%SZ")
        Z._once(base / "reliability" / f"{stamp}.json", {
            "version": Z.VERSION, "fitted_at_utc": now.isoformat(), "fitted_through_day": days[-1], "games": len(games),
            "weights": weights, "research_only": True})
        S._write(base / "research.json", rep)
        (base / "REPORT.md").write_text(report_md(rep))
    return rep


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--markets", action="store_true", help="also compare bookmaker combinations (slower)")
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args()
    rep = run(markets=args.markets, write=not args.no_write)
    print(json.dumps({k: rep.get(k) for k in ("games", "days", "pairs", "reliability")}, indent=1, default=str))


if __name__ == "__main__":
    main()
