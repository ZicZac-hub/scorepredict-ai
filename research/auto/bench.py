"""Daily auto-research bench: new exact-score methods against V49 on settled days.

Research only. It never touches a locked pick, the V48 official pick or the V49
rules; it only reads settled games and writes a report.

Data: ``v48_value_research.load()`` (settled, priced senior league games with
each bookmaker's prices 20 minutes before kickoff), ``exact_pool`` rows only.
V49 probabilities come from ``v49_dc_challenger.smooth``.

The bench, for every Sydney day:
* the full slate, plus ``REPS`` random half-slates (each game kept with chance
  1/2). The half-slate draws are seeded by the day, so every method sees the
  very same sub-slates;
* each method picks ONE pair (two games, no shared team) and its 5 and 10 most
  likely joint scorelines (Five and Ten);
* we record whether the Five / Ten won, and what the prices themselves said the
  chance was (the bookmaker-led probabilities of the chosen lines).

Days on or before ``BUILD_END`` were used to make V49 (BUILD). Only later,
complete Sydney days are evidence (UNSEEN). Today's still-running day is shown
as PARTIAL and never counted.

Every method is also compared with V49 on exactly the same days and the same
half-slates (``vs_v49``). This matters for methods that cannot pick every day,
such as big games only: they must beat V49 on the days they can pick, not V49
on other days. The promotion check uses this matched comparison.

Run: ``python research/auto/bench.py [--cache PATH] [--out PATH] [--v51 build|PATH]``

``--v51`` adds the V51 team-history methods (walk-forward weights, earlier days
only). Building V51's evidence rows reads the local caches and takes about a
minute.
"""
from collections import defaultdict
from datetime import datetime, timezone
import argparse
import json
import math
import pickle
import statistics
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import v47_pro_five as V  # noqa: E402
import v49_dc_challenger as C  # noqa: E402
import v50_big_games as B  # noqa: E402

BUILD_END = "2026-12-07"   # last Sydney day looked at when V49 was made
REPS = 150                 # random half-slates per day
SEED = 1
WIDTH = 10                 # top scores kept per game (enough for the top-10 joint lines)
# For a top-k sum of an outer product of two descending vectors, only cells with
# (a+1)(b+1) <= k can be in the top k.
CELLS = [(a, b) for a in range(WIDTH) for b in range(WIDTH) if (a + 1) * (b + 1) <= WIDTH]
CA = np.array([a for a, _ in CELLS])
CB = np.array([b for _, b in CELLS])


# ------------------------------------------------------------------ data

def _blend(probs, fitted, weight):
    """Same formula as ``C.smooth`` with a chosen weight (fit computed once)."""
    keys = set(probs) | set(fitted)
    out = {k: weight * probs.get(k, 0.0) + (1 - weight) * fitted.get(k, 0.0) for k in keys}
    total = sum(out.values())
    return {k: v / total for k, v in out.items() if v > 0}


def _top3_dispersion(row):
    """Spread between bookmakers on the consensus top three scores (stdev / mean)."""
    top3 = [s for s, _ in sorted(row["probs"].items(), key=lambda kv: (-kv[1], kv[0]))[:3]]
    masses = []
    for prices in row["books"].values():
        fair = V.devig_power({k: 1 / p for k, p in prices.items() if p > 1})
        if fair:
            masses.append(sum(fair.get(s, 0.0) for s in top3))
    if len(masses) < 2 or statistics.mean(masses) <= 0:
        return None
    return statistics.pstdev(masses) / statistics.mean(masses)


def _league_id(r):
    """API-Football league number: the stored catalogue first, then the archive's own."""
    import v50_research
    lid = v50_research._catalog_league(r["fixture_id"]) or r.get("league")
    try:
        return int(lid)
    except (TypeError, ValueError):
        return None


def _prepare(r):
    fitted = C.dc_grid(*C.fit_dc(r["probs"]))
    return {"fixture_id": r["fixture_id"], "day": r["day"], "actual": tuple(r["actual"]),
            "teams": tuple(str(t) for t in r["teams"]), "league": r.get("league"), "league_id": _league_id(r),
            "n_books": len(r["books"]), "raw": r["probs"], "fitted": fitted,
            "v49": C.smooth(r["probs"]), "keep": C.eligible(r["probs"]),
            "dispersion": _top3_dispersion(r)}


def load(cache=None):
    if cache and Path(cache).exists():
        with open(cache, "rb") as fh:
            return pickle.load(fh)
    import v48_value_research as R
    loaded, _ = R.load()
    pool = [r for r in loaded if r["exact_pool"]]
    try:
        from multiprocessing import Pool
        with Pool() as p:
            data = p.map(_prepare, pool, chunksize=32)
    except (OSError, ImportError):
        data = [_prepare(r) for r in pool]
    if cache:
        with open(cache, "wb") as fh:
            pickle.dump(data, fh)
    return data


# ------------------------------------------------------------------ methods
# A method: probabilities for each game, which games may be legs, and how many
# of a pair's best joint lines rank the pairs.

def v49_legs(r, min_books=C.MIN_BOOKS):
    return r["keep"] and r["n_books"] >= min_books


def tempered(probs, t):
    """Sharpen (t < 1) or flatten (t > 1) a score distribution."""
    out = {k: p ** (1 / t) for k, p in probs.items() if p > 0}
    total = sum(out.values())
    return {k: v / total for k, v in out.items()}


def log_loss(rows, probs_of):
    return -sum(math.log(max(probs_of(r).get(r["actual"], 0.0), 1e-6)) for r in rows) / len(rows) if rows else None


def fit_temperature(data, grid=tuple(round(0.80 + 0.02 * i, 2) for i in range(26))):
    """Temperature with the best log loss on BUILD games only."""
    build = [r for r in data if r["day"] <= BUILD_END]
    if not build:
        return 1.0
    return min(grid, key=lambda t: log_loss(build, lambda r: tempered(r["v49"], t)))


def league_temperatures(data, min_games=15, prior_games=50,
                        grid=tuple(round(0.70 + 0.02 * i, 2) for i in range(41))):
    """Idea 2026-12-11 #1, competition calibration: one temperature per league.

    Fitted on BUILD games only. No league has more than about 30 BUILD games,
    so each league's best temperature is shrunk towards 1.0 (V49 unchanged)
    with weight n / (n + ``prior_games``); leagues with fewer than
    ``min_games`` BUILD games keep 1.0. Unlike one global temperature, a
    per-league one changes how games from different leagues rank against
    each other, so it can change the pair.
    """
    by_league = defaultdict(list)
    for r in data:
        if r["day"] <= BUILD_END and r["league_id"] is not None:
            by_league[r["league_id"]].append(r)
    out = {}
    for lid, rows in by_league.items():
        if len(rows) < min_games:
            continue
        best = min(grid, key=lambda t: log_loss(rows, lambda r: tempered(r["v49"], t)))
        w = len(rows) / (len(rows) + prior_games)
        out[lid] = round(1.0 + w * (best - 1.0), 3)
    return out


V51_VARIANTS = {
    # Idea 2026-12-11 #2: team-history model (V51's evidence: team history, home/away
    # form, recent form, Elo, head-to-head, injuries/line-ups, rest), every source
    # with enough games, weights fitted walk-forward (earlier days only).
    "v51_all": None,
    # Idea 2026-12-11 #3: home/away split form only (V51's venue source).
    "v51_venue": ("w_venue",),
}


def attach_v51(data, v51_rows):
    """Walk-forward V51 probabilities for bench games, on top of the bench's own V49 probabilities.

    For every Sydney day, V51's weights are fitted only on V51 rows from
    earlier days (at least ``M.MIN_ROWS`` games, otherwise no change), then
    applied to that day's games through ``M.combine`` with the bench's V49
    grid as the market. Games with no V51 evidence keep V49's probabilities.
    Never touches V51's live weights or any locked record.
    """
    import v51_model as M
    by_fid = {str(r["fixture_id"]): r for r in v51_rows}
    fits = {}
    for day in sorted({r["day"] for r in data}):
        train = [r for r in v51_rows if r["day"] < day]
        fits[day] = {}
        for name, names in V51_VARIANTS.items():
            if len(train) < M.MIN_ROWS:
                fits[day][name] = None
                continue
            act = [p for p in M.active_params(train) if names is None or p in names]
            fits[day][name] = M.fit(train, active=act)["params"] if act else None
    covered = 0
    for r in data:
        ev = by_fid.get(str(r["fixture_id"]))
        covered += ev is not None
        for name in V51_VARIANTS:
            params = fits[r["day"]][name]
            if ev is None or params is None:
                r[name] = r["v49"]
                continue
            grid = M.combine(M.to_matrix(r["v49"]), ev["comps"], params, ev["feats"], params)
            r[name] = M.to_probs(grid)
    return {"games_with_v51_evidence": covered,
            "weights_by_day": {d: {n: ({k: v for k, v in p.items() if v} if p else None) for n, p in f.items()}
                               for d, f in fits.items()}}


def method_table(data):
    build = [r["dispersion"] for r in data if r["day"] <= BUILD_END and v49_legs(r)
             and r["dispersion"] is not None]
    disp_cut = float(np.quantile(build, 0.8)) if build else math.inf   # chosen on BUILD days only
    temp = fit_temperature(data)
    league_t = league_temperatures(data)
    extra = {
        # Idea 2026-12-11 #1: competition calibration (one temperature per league, BUILD only)
        "league_temp": {"probs": lambda r: tempered(r["v49"], league_t.get(r["league_id"], 1.0)),
                        "legs": v49_legs, "rank_k": 10, "idea": "competition_calibration",
                        "league_temperatures": league_t,
                        "note": f"V49 with one temperature per league fitted on BUILD games and shrunk "
                                f"towards 1.0 ({len(league_t)} leagues with 15+ BUILD games; others unchanged)"},
    }
    if data and "v51_all" in data[0]:
        extra["v51_all"] = {"probs": lambda r: r["v51_all"], "legs": v49_legs, "rank_k": 10,
                            "idea": "team_history_model",
                            "note": "V49 plus V51's team-history evidence (all sources), weights fitted "
                                    "walk-forward on earlier days only"}
        extra["v51_venue"] = {"probs": lambda r: r["v51_venue"], "legs": v49_legs, "rank_k": 10,
                              "idea": "home_away_split_form",
                              "note": "V49 plus V51's home/away split form only, weight fitted "
                                      "walk-forward on earlier days only"}
    return {
        "v48_like": {"probs": lambda r: r["raw"], "legs": lambda r: True, "rank_k": 5,
                     "note": "bookmaker-led probabilities, every game, pair by its 5 lines"},
        "v49": {"probs": lambda r: r["v49"], "legs": v49_legs, "rank_k": 10,
                "note": "V49 challenger rules (baseline)"},
        # Idea 2026-12-09 #1: smoothing weight
        "smooth_w0.3": {"probs": lambda r: _blend(r["raw"], r["fitted"], 0.3), "legs": v49_legs,
                        "rank_k": 10, "idea": "smoothing_weight",
                        "note": "V49 with 30% bookmaker / 70% fitted model"},
        "smooth_w0.7": {"probs": lambda r: _blend(r["raw"], r["fitted"], 0.7), "legs": v49_legs,
                        "rank_k": 10, "idea": "smoothing_weight",
                        "note": "V49 with 70% bookmaker / 30% fitted model"},
        # Idea 2026-12-09 #2: at least five bookmakers
        "min_books_5": {"probs": lambda r: r["v49"], "legs": lambda r: v49_legs(r, 5), "rank_k": 10,
                        "idea": "min_books_5", "note": "V49 with at least 5 bookmakers per leg"},
        # Idea 2026-12-09 #3: drop legs where bookmakers disagree most
        "low_dispersion": {"probs": lambda r: r["v49"],
                           "legs": lambda r: v49_legs(r) and r["dispersion"] is not None
                           and r["dispersion"] <= disp_cut,
                           "rank_k": 10, "idea": "bookmaker_dispersion",
                           "note": f"V49, legs dropped when bookmakers' top-3 spread > {disp_cut:.3f} "
                                   "(80th percentile of BUILD legs)"},
        # Idea 2026-12-10 #1: the official rule from 11 Dec (without the researched nudges)
        "big_games": {"probs": lambda r: r["v49"],
                      "legs": lambda r: v49_legs(r) and r["league_id"] in B.BIG,
                      "rank_k": 10, "idea": "big_games_only",
                      "note": "V49 rules, both legs from the UEFA club cups or the top five leagues"},
        # Idea 2026-12-10 #2: how many lines rank the pairs (V49 uses ten)
        "rank_5": {"probs": lambda r: r["v49"], "legs": v49_legs, "rank_k": 5, "idea": "pair_rank_lines",
                   "note": "V49 with the pair chosen by its five best lines"},
        "rank_7": {"probs": lambda r: r["v49"], "legs": v49_legs, "rank_k": 7, "idea": "pair_rank_lines",
                   "note": "V49 with the pair chosen by its seven best lines"},
        # Idea 2026-12-10 #3: temperature. Inside one pair a single temperature never
        # changes which lines are chosen; it can only change which pair is picked.
        "temperature": {"probs": lambda r: tempered(r["v49"], temp), "legs": v49_legs, "rank_k": 10,
                        "idea": "temperature", "temperature": temp,
                        "note": f"V49 with its probabilities re-scaled by temperature {temp} "
                                "(best log loss on BUILD games)"},
        **extra,
    }


# ------------------------------------------------------------------ bench

def _top(probs, k=WIDTH):
    return sorted(probs.items(), key=lambda kv: (-kv[1], kv[0][0], kv[0][1]))[:k]


def _lines(ta, tb, k):
    joint = sorted(((pa * pb, sa, sb) for sa, pa in ta for sb, pb in tb),
                   key=lambda x: (-x[0], x[1], x[2]))
    return joint[:k]


def _day_method(rows, masks, spec):
    """Full-day and half-slate results of one method on one day."""
    idx = [n for n, r in enumerate(rows) if spec["legs"](r)]
    empty = {"full": None, "masks": {},
             "half": {"five": None, "ten": None, "said5": None, "said10": None, "n": 0}}
    if len(idx) < 2:
        return empty
    tops = [_top(spec["probs"](rows[n])) for n in idx]
    P = np.array([[p for _, p in t] + [0.0] * (WIDTH - len(t)) for t in tops])
    i, j = np.triu_indices(len(idx), 1)
    teams = [set(rows[n]["teams"]) for n in idx]
    ok = np.array([not (teams[a] & teams[b]) for a, b in zip(i.tolist(), j.tolist())], dtype=bool)
    i, j = i[ok], j[ok]
    if not len(i):
        return empty
    cells = P[i][:, CA] * P[j][:, CB]
    score = -np.sort(-cells, axis=1)[:, :spec["rank_k"]].sum(1)
    gi, gj = np.array(idx)[i], np.array(idx)[j]
    cache = {}

    def grade(n):
        if n not in cache:
            a, b = tops[i[n]], tops[j[n]]
            ra, rb = rows[gi[n]], rows[gj[n]]
            actual = (ra["actual"], rb["actual"])
            out = {}
            for name, k in (("five", 5), ("ten", 10)):
                lines = _lines(a, b, k)
                out[name] = any((sa, sb) == actual for _, sa, sb in lines)
                out["said" + str(k)] = sum(ra["raw"].get(sa, 0.0) * rb["raw"].get(sb, 0.0)
                                           for _, sa, sb in lines)
            out["pair"] = [ra["fixture_id"], rb["fixture_id"]]
            out["scores"] = ["{}-{}".format(*ra["actual"]), "{}-{}".format(*rb["actual"])]
            cache[n] = out
        return cache[n]

    full = grade(int(np.argmax(score)))
    res, kept = defaultdict(list), {}
    for m, mask in enumerate(masks):
        valid = mask[gi] & mask[gj]
        if not valid.any():
            continue
        g = grade(int(np.argmax(np.where(valid, score, -np.inf))))
        kept[m] = (float(g["five"]), float(g["ten"]))
        for key in ("five", "ten", "said5", "said10"):
            res[key].append(float(g[key]))
    half = {key: (float(np.mean(v)) if v else None) for key, v in res.items()}
    half["n"] = len(res["five"])
    return {"full": full, "half": half, "masks": kept}


def matched(per_day, days, name, base="v49", reps=4000):
    """``name`` against ``base`` on the same days and the same half-slates only."""
    full = [(per_day[d][name]["full"], per_day[d][base]["full"]) for d in days
            if per_day[d][name]["full"] and per_day[d][base]["full"]]
    gaps = {"five": [], "ten": []}
    mine, theirs = [], []
    for d in days:
        a, b = per_day[d][name]["masks"], per_day[d][base]["masks"]
        both = sorted(set(a) & set(b))
        if not both:
            continue
        x, y = np.array([a[m] for m in both]), np.array([b[m] for m in both])
        mine.append(x.mean(0))
        theirs.append(y.mean(0))
        for n, key in enumerate(("five", "ten")):
            gaps[key].append(float((x[:, n] - y[:, n]).mean()))
    out = {"full_days": len(full), "half_slate_days": len(mine),
           "five_wins": sum(a["five"] for a, _ in full), "v49_five_wins": sum(b["five"] for _, b in full),
           "ten_wins": sum(a["ten"] for a, _ in full), "v49_ten_wins": sum(b["ten"] for _, b in full)}
    rng = np.random.default_rng(SEED)
    for n, key in enumerate(("five", "ten")):
        g = np.array(gaps[key])
        if not len(g):
            out[f"half_{key}"] = out[f"v49_half_{key}"] = out[f"gap_{key}"] = out[f"gap_{key}_ci95"] = None
            continue
        out[f"half_{key}"] = round(float(np.mean([m[n] for m in mine])), 4)
        out[f"v49_half_{key}"] = round(float(np.mean([m[n] for m in theirs])), 4)
        out[f"gap_{key}"] = round(float(g.mean()), 4)
        boot = g[rng.integers(0, len(g), (reps, len(g)))].mean(1)     # resample whole days
        out[f"gap_{key}_ci95"] = [round(float(q), 4) for q in np.quantile(boot, (0.025, 0.975))]
    return out


def part_of(day, today):
    if day <= BUILD_END:
        return "BUILD"
    return "UNSEEN" if day < today else "PARTIAL"


def run(data, methods=None, reps=REPS, today=None):
    today = today or V.sydney_day(datetime.now(timezone.utc))
    methods = methods or method_table(data)
    by_day = defaultdict(list)
    for r in data:
        by_day[r["day"]].append(r)
    per_day = {}
    for day, rows in sorted(by_day.items()):
        rows.sort(key=lambda r: str(r["fixture_id"]))
        rng = np.random.default_rng([SEED, int(day.replace("-", ""))])
        masks = rng.random((reps, len(rows))) < 0.5
        per_day[day] = {name: _day_method(rows, masks, spec) for name, spec in methods.items()}
    report = {"run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "sydney_today": today, "build_end": BUILD_END, "reps": reps, "games": len(data),
              "methods": {n: {"note": s["note"], "idea": s.get("idea"), "rank_k": s["rank_k"],
                              **({"temperature": s["temperature"]} if "temperature" in s else {}),
                              **({"league_temperatures": {str(k): v for k, v in sorted(s["league_temperatures"].items())}}
                                 if "league_temperatures" in s else {})}
                          for n, s in methods.items()},
              "parts": {}, "days": {}}
    for part in ("BUILD", "UNSEEN", "PARTIAL"):
        days = [d for d in per_day if part_of(d, today) == part]
        block = {"days": len(days), "first": min(days) if days else None, "last": max(days) if days else None,
                 "games": sum(len(by_day[d]) for d in days)}
        for name in methods:
            full = [per_day[d][name]["full"] for d in days if per_day[d][name]["full"]]
            half = [per_day[d][name]["half"] for d in days if per_day[d][name]["half"]["n"]]
            block[name] = {
                "full_day": {"days": len(full), "five_wins": sum(f["five"] for f in full),
                             "ten_wins": sum(f["ten"] for f in full),
                             "prices_said_five": round(sum(f["said5"] for f in full), 2),
                             "prices_said_ten": round(sum(f["said10"] for f in full), 2)},
                "half_slates": {"days": len(half),
                                "five": round(float(np.mean([h["five"] for h in half])), 4) if half else None,
                                "ten": round(float(np.mean([h["ten"] for h in half])), 4) if half else None,
                                "prices_said_five": round(float(np.mean([h["said5"] for h in half])), 4) if half else None,
                                "prices_said_ten": round(float(np.mean([h["said10"] for h in half])), 4) if half else None}}
            block[name]["vs_v49"] = matched(per_day, days, name) if "v49" in methods and name != "v49" else None
            loss = log_loss([r for d in days for r in by_day[d]], methods[name]["probs"])
            block[name]["log_loss_per_game"] = None if loss is None else round(loss, 4)
        report["parts"][part] = block
    for d, res in per_day.items():
        report["days"][d] = {"part": part_of(d, today), "games": len(by_day[d]),
                             **{n: ({"five": r["full"]["five"], "ten": r["full"]["ten"],
                                     "pair": r["full"]["pair"], "scores": r["full"]["scores"],
                                     "half_five": r["half"]["five"] and round(r["half"]["five"], 4),
                                     "half_ten": r["half"]["ten"] and round(r["half"]["ten"], 4)}
                                    if r["full"] else None) for n, r in res.items()}}
    report["promotion"] = {n: promotion(report, n) for n in methods if n not in ("v49", "v48_like")}
    return report


def promotion(report, name):
    """The owner's rule for a new TRACKED challenger (UNSEEN days only).

    Judged on the same days and half-slates as V49, so a method that cannot
    pick every day is compared fairly and only its own days count.
    """
    u = report["parts"]["UNSEEN"]
    m = u[name]["vs_v49"]
    gap = m["gap_five"]
    checks = {"unseen_days_at_least_10": m["full_days"] >= 10,
              "half_slate_five_beats_v49_by_3_points": gap is not None and gap >= 0.03,
              "full_day_five_wins_not_worse": m["five_wins"] >= m["v49_five_wins"]}
    return {"unseen_days": m["full_days"], "half_slate_five_gap": gap, "checks": checks,
            "promote": all(checks.values())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache")
    ap.add_argument("--out")
    ap.add_argument("--reps", type=int, default=REPS)
    ap.add_argument("--v51", help="pickle of V51 rows (v51_research.build), or 'build' to build them now")
    args = ap.parse_args()
    data = load(args.cache)
    v51_info = None
    if args.v51:
        if args.v51 == "build":
            import v51_research as R51
            v51_rows = R51.build(V.ROOT, R51.settled(V.ROOT), 365)
        else:
            with open(args.v51, "rb") as fh:
                v51_rows = pickle.load(fh)
        v51_info = attach_v51(data, v51_rows)
    report = run(data, reps=args.reps)
    if v51_info:
        report["v51"] = v51_info
    text = json.dumps(report, indent=1, default=str)
    if args.out:
        Path(args.out).write_text(text)
    for part in ("BUILD", "UNSEEN", "PARTIAL"):
        blk = report["parts"][part]
        print(f"\n{part}: {blk['days']} days ({blk['first']} - {blk['last']}), {blk['games']} games")
        for name in report["methods"]:
            f, h = blk[name]["full_day"], blk[name]["half_slates"]
            print(f"  {name:15s} full-day Five {f['five_wins']}/{f['days']} Ten {f['ten_wins']}/{f['days']} "
                  f"(prices said {f['prices_said_five']}/{f['prices_said_ten']}) | half-slates Five {h['five']} "
                  f"Ten {h['ten']} (prices said {h['prices_said_five']}/{h['prices_said_ten']})")
        for name in report["methods"]:
            c = blk[name]["vs_v49"]
            if c:
                print(f"    vs v49, same days: {name:15s} {c['full_days']} days | Five {c['five_wins']} v {c['v49_five_wins']}"
                      f" Ten {c['ten_wins']} v {c['v49_ten_wins']} | half Five {c['half_five']} v {c['v49_half_five']}"
                      f" {c['gap_five_ci95']} Ten {c['half_ten']} v {c['v49_half_ten']} {c['gap_ten_ci95']}"
                      f" | log loss {blk[name]['log_loss_per_game']}")
    print("\npromotion:", json.dumps(report["promotion"], indent=1))


if __name__ == "__main__":
    main()
