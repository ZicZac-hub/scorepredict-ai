"""V49 research: does the challenger (smoothed scores, skip 2-0 favourites) beat V48?

Research only; never touches frozen picks. Uses the same settled, priced
league games as ``v48_value_research.py`` (prices 20 minutes before kickoff).

Split: days up to ``TUNE_END`` were used to choose the method; later days are
reported separately. Rule 2 (skip 2-0 / 0-2 favourites) was spotted while
looking at all days, so the later days are not a clean test of it: the
prospective record in ``v49_dc_challenger.py`` is.

Run: ``python v49_research.py`` -> ``data/v47_pro_five/v49_research.json``
"""
from collections import defaultdict
from datetime import date
import json
import math
from pathlib import Path
import statistics

import numpy as np

import v49_dc_challenger as C

TUNE_END = "2026-12-01"
LAST_DAY = "2026-12-07"   # the last complete Sydney day when V49 was written
WIDTH = 10
# (name, probabilities, leg rule, pair ranked by its best N lines)
# leg rule: None = every league game; "skip" = no 2-0 / 0-2 favourites;
# "skip+books" = also at least C.MIN_BOOKS bookmakers (the V49 challenger).
VARIANTS = (("v48_now", "v48", None, 5), ("v48_pair_by_ten", "v48", None, 10),
            ("v48_skip_2_0", "v48", "skip", 5), ("v49_smoothing_only", "v49", None, 5),
            ("v49_smoothed_skip_2_0", "v49", "skip", 5), ("v49_v1_no_book_rule", "v49", "skip", 10),
            ("v49_challenger", "v49", "skip+books", 10))
REPS = 150                # random half-slates per day for the sturdier check
OUT = Path("data") / "v47_pro_five" / "v49_research.json"


def rows():
    import v48_value_research as R
    loaded, _ = R.load()
    out = []
    for r in loaded:
        if not r["exact_pool"] or r["day"] > LAST_DAY:
            continue
        out.append(dict(r, v48=r["probs"], v49=C.smooth(r["probs"]), keep=C.eligible(r["probs"]),
                        books_ok=len(r["books"]) >= C.MIN_BOOKS))
    return out


def _top(probs, k):
    return sorted(probs.items(), key=lambda kv: (-kv[1], kv[0]))[:k]


def match_level(data, key):
    parts = defaultdict(lambda: {"n": 0, "log_loss": 0.0, **{f"top{k}": [0, 0.0] for k in (1, 2, 3, 5)}})
    for r in data:
        part = parts["tune" if r["day"] <= TUNE_END else "later"]
        p, actual = r[key], tuple(r["actual"])
        part["n"] += 1
        part["log_loss"] -= math.log(max(p.get(actual, 0.0), 1e-6))
        for k in (1, 2, 3, 5):
            top = _top(p, k)
            part[f"top{k}"][0] += actual in [s for s, _ in top]
            part[f"top{k}"][1] += sum(v for _, v in top)
    return {name: {"games": d["n"], "log_loss": round(d["log_loss"] / d["n"], 4),
                   **{k: {"came_in": round(d[k][0] / d["n"], 4), "predicted": round(d[k][1] / d["n"], 4)}
                      for k in ("top1", "top2", "top3", "top5")}} for name, d in parts.items()}


def favourite_check(data):
    """Top three scores of 2-0 / 0-2 favourites against every other match."""
    out = {}
    for name, test in (("top_score_2_0", lambda r: not r["keep"]), ("all_other", lambda r: r["keep"])):
        group = [r for r in data if test(r)]
        came = sum(tuple(r["actual"]) in [s for s, _ in _top(r["v48"], 3)] for r in group)
        pred = sum(sum(v for _, v in _top(r["v48"], 3)) for r in group)
        n = len(group)
        se = math.sqrt(pred / n * (1 - pred / n) / n)
        out[name] = {"games": n, "came_in": round(came / n, 4), "predicted": round(pred / n, 4),
                     "z": round((came / n - pred / n) / se, 2)}
    return out


def _price(a, b, sa, sb):
    books = [k for k in a["books"] if k in b["books"] and sa in a["books"][k] and sb in b["books"][k]]
    prices = [a["books"][k][sa] * b["books"][k][sb] for k in books]
    return (max(prices), statistics.median(prices)) if prices else None


def _allowed(r, rule):
    return rule is None or (r["keep"] and (rule == "skip" or r["books_ok"]))


def best_pair(day_rows, key, rule, k, rank_k):
    rs = [r for r in day_rows if _allowed(r, rule)]
    if len(rs) < 2:
        return None
    tops = [_top(r[key], WIDTH) for r in rs]
    P = np.array([[v for _, v in t] + [0.0] * (WIDTH - len(t)) for t in tops])
    i, j = np.triu_indices(len(rs), 1)
    teams = [set(r["teams"]) for r in rs]
    keep = np.array([not (teams[a] & teams[b]) for a, b in zip(i.tolist(), j.tolist())], dtype=bool)
    i, j = i[keep], j[keep]
    joint = (P[i][:, :, None] * P[j][:, None, :]).reshape(len(i), WIDTH * WIDTH)
    best = np.sort(joint, axis=1)[:, ::-1][:, :rank_k].sum(1)   # pairs ranked by their rank_k best lines
    n = int(np.argsort(-best, kind="stable")[0])
    a, b = rs[int(i[n])], rs[int(j[n])]
    lines = sorted(((pa * pb, sa, sb) for sa, pa in tops[int(i[n])] for sb, pb in tops[int(j[n])]),
                   key=lambda x: -x[0])[:k]
    actual = (tuple(a["actual"]), tuple(b["actual"]))
    hit = any((sa, sb) == actual for _, sa, sb in lines)
    price = _price(a, b, *actual) if hit else None
    return {"hit": hit, "estimated": sum(p for p, _, _ in lines), "lines": k,
            "returned_best": price[0] if price else 0.0, "returned_typical": price[1] if price else 0.0,
            "fixtures": [a["fixture_id"], b["fixture_id"]],
            "scores": ["{}-{}".format(*a["actual"]), "{}-{}".format(*b["actual"])]}


def _run(record):
    longest = current = 0
    for r in record:
        current = 0 if r["hit"] else current + 1
        longest = max(longest, current)
    return longest


def resampled(data, reps=REPS, seed=1):
    """Five-line hit rate over random half-slates of each day (same draws for every variant)."""
    by_day = defaultdict(list)
    for r in data:
        by_day[r["day"]].append(r)
    rng = np.random.default_rng(seed)
    draws = {d: rng.random((reps, len(rs))) < 0.5 for d, rs in sorted(by_day.items())}
    out = {}
    for name, key, rule, rank_k in VARIANTS:
        per_day = {}
        for d, rs in sorted(by_day.items()):
            hits, est = [], []
            for mask in draws[d]:
                got = best_pair([r for r, m in zip(rs, mask) if m], key, rule, 5, rank_k)
                if got:
                    hits.append(got["hit"])
                    est.append(got["estimated"])
            per_day[d] = (float(np.mean(hits)) if hits else None, float(np.mean(est)) if est else None)
        days = [d for d, (h, _) in per_day.items() if h is not None]
        out[name] = {"five_lines_won": round(float(np.mean([per_day[d][0] for d in days])), 4),
                     "prices_said": round(float(np.mean([per_day[d][1] for d in days])), 4),
                     "tune": round(float(np.mean([per_day[d][0] for d in days if d <= TUNE_END])), 4),
                     "later": round(float(np.mean([per_day[d][0] for d in days if d > TUNE_END])), 4)}
    return out


def single_seven(data, k=7, reps=REPS, seed=1):
    """One match a day, its k most likely scores (V49 rules), as in v49_single_seven.py."""
    by_day = defaultdict(list)
    for r in data:
        if r["keep"] and r["books_ok"]:
            by_day[r["day"]].append(r)
    rng = np.random.default_rng(seed)
    picks, half, big = [], {}, {"n": 0, "hits": 0, "said": 0.0, "back_best": 0.0}

    def ranked(rs):
        out = [(sum(p for _, p in _top(r["v49"], k)), r) for r in rs]
        return sorted(out, key=lambda x: -x[0])

    def hit(r):
        return tuple(r["actual"]) in [s for s, _ in _top(r["v49"], k)]
    for d, rs in sorted(by_day.items()):
        order = ranked(rs)
        picks.append({"day": d, "hit": hit(order[0][1]), "said": order[0][0]})
        wins = []
        for mask in rng.random((reps, len(rs))) < 0.5:
            sub = [r for r, m in zip(rs, mask) if m]
            if sub:
                wins.append(hit(ranked(sub)[0][1]))
        half[d] = float(np.mean(wins))
        for c, r in order[:20]:
            big["n"] += 1
            big["said"] += c
            if hit(r):
                big["hits"] += 1
                prices = [b[tuple(r["actual"])] for b in r["books"].values() if tuple(r["actual"]) in b]
                big["back_best"] += max(prices) if prices else 0.0
    return {"scores": k, "days": len(picks), "days_won": sum(p["hit"] for p in picks),
            "prices_said": round(sum(p["said"] for p in picks), 2),
            "half_slates": round(float(np.mean(list(half.values()))), 4),
            "half_slates_tune": round(float(np.mean([v for d, v in half.items() if d <= TUNE_END])), 4),
            "half_slates_later": round(float(np.mean([v for d, v in half.items() if d > TUNE_END])), 4),
            "best_20_a_day": {"games": big["n"], "came_in": round(big["hits"] / big["n"], 4),
                              "prices_said": round(big["said"] / big["n"], 4),
                              "back_per_1_best_bookmaker": round(big["back_best"] / (big["n"] * k), 2)}}


def daily(data):
    by_day = defaultdict(list)
    for r in data:
        by_day[r["day"]].append(r)
    out = {}
    for name, key, rule, rank_k in VARIANTS:
        for k in (5, 10):
            record = [dict(best_pair(rows_, key, rule, k, rank_k), day=d) for d, rows_ in sorted(by_day.items())]
            block = {}
            for part, test in (("all", lambda d: True), ("tune", lambda d: d <= TUNE_END),
                               ("later", lambda d: d > TUNE_END)):
                rec = [r for r in record if test(r["day"])]
                staked = sum(r["lines"] for r in rec)
                block[part] = {"days": len(rec), "days_won": sum(r["hit"] for r in rec),
                               "prices_said": round(sum(r["estimated"] for r in rec), 2),
                               "longest_losing_run": _run(rec),
                               "back_per_1_best_bookmaker": round(sum(r["returned_best"] for r in rec) / staked, 2),
                               "back_per_1_typical_bookmaker": round(sum(r["returned_typical"] for r in rec) / staked, 2)}
            block["days"] = [{k2: r[k2] for k2 in ("day", "hit", "fixtures", "scores")} for r in record]
            out[f"{name}_{k}"] = block
    return out


def main():
    data = rows()
    report = {"games": len(data), "days": len({r["day"] for r in data}), "tune_end": TUNE_END,
              "last_day": LAST_DAY, "method": C.VERSION,
              "match_level": {"v48_now": match_level(data, "v48"), "v49_smoothed": match_level(data, "v49")},
              "favourite_check": favourite_check(data), "daily_pick": daily(data),
              "resampled_half_slates": resampled(data),
              "single_match_top_seven": single_seven(data),
              "note": ("Rule 2 was found while looking at all days; only the prospective "
                       "record in v49_sets/ is a clean test.")}
    OUT.write_text(json.dumps(report, indent=1))
    d = report["daily_pick"]
    for name, *_ in VARIANTS:
        for k in (5, 10):
            a = d[f"{name}_{k}"]["all"]
            print(f"{name:22s} {k:2d} lines: won {a['days_won']}/{a['days']} (prices said {a['prices_said']}), "
                  f"longest losing run {a['longest_losing_run']}, back per 1 best {a['back_per_1_best_bookmaker']}")
    print(json.dumps(report["resampled_half_slates"], indent=1))
    print(json.dumps(report["single_match_top_seven"], indent=1))
    print(json.dumps(report["favourite_check"], indent=1))


if __name__ == "__main__":
    main()
