"""V49 challenger: a new exact-score method, tested side by side with the V48 daily pair.

Owner's request (8 Dec 2026): stop losing back to back, try a new prediction
method, test it, and keep improving.

The method (research: ``python v49_research.py``, report: V49_NEW_METHOD_TEST.md)
=================================================================================

1. **Smoothed scores.** For every match, fit a Dixon-Coles goal model (home and
   away scoring rates plus the low-score correction) to the app's own
   bookmaker-led score probabilities, then use a 50/50 blend of the two.
   The bookmakers' lists are noisy at the edges (each lists 25-120 scores
   with a 60% average margin); the fitted model smooths them.
2. **Skip one kind of leg.** A match whose most likely score is 2-0 or 0-2
   (a clear favourite) is not used as a leg. On 2,346 settled league games
   the top three scores of these 245 matches came in 29.4% of the time
   against 33.1% predicted; the other 2,101 came in 33.8% against 33.0%.
3. **At least four bookmakers.** A match priced by only three bookmakers
   (about one in nine) is not used: its prices are the thinnest.
4. **Pair chosen by its ten best lines.** Of all same-day senior league games,
   the pair whose ten most likely joint scorelines have the highest chance
   (V48 ranks by the five). Same two bets on it: Bet 1 = top five doubles,
   Bet 2 = top ten (Bet 1's five + the next five).

Measured on 2,346 settled league games, 19 Sydney days (19 Nov - 7 Dec 2026):

| One pick a day | Five: days won | Ten: days won |
| --- | --- | --- |
| V48 (official) | 2 of 19 (prices said 2.2) | 3 of 19 (prices said 4.0) |
| V49 challenger | 5 of 19 (prices said 2.1) | 8 of 19 (prices said 3.8) |

Over 150 random half-slates of each day (a sturdier measure than one pick a
day), the Five won 17.5% of the time against 11.5% for V48 (prices said about
10-11% for both). Rule 3 was chosen on the first 13 days only and was then
not worse on any of the last 6 days. Rules 2 and 4 were found looking at all
19 days, so part of the gap is likely luck.

Status: **challenger on prospective test.** The V48 daily pair stays the
official pick; this set never changes it. Both are locked before the first
picked kickoff (this one at the same moment as the official pair), graded on
90-minute finals and recorded side by side, so the owner can see on real,
unseen days whether it really wins more often.

Why only a challenger: rules 2 and 4 were found while looking at the same
19 days they were scored on, so the gain may be partly luck. Only new days
can show whether it is real.
"""
from collections import defaultdict
from datetime import datetime, timezone
from itertools import combinations
import json
import math
from pathlib import Path

import v48_daily_pair as v48

VERSION = "v49-dc-smoothed-skip-2-0-v2"
SET_DIR = "v49_sets"
MODE = "v49_challenger_five_plus_ten"
REGISTERED_FROM_DAY = "2026-12-09"   # first Sydney day whose games were all unplayed when this was written
DC_WEIGHT = 0.5                      # share of the bookmaker-led probabilities (rest = fitted model)
SKIP_TOP = {(2, 0), (0, 2)}
MIN_BOOKS = 4                        # rule 3: at least four bookmakers price the match
GOALS = 11                           # scores 0..10, as in the V47 grid
FIVE, TEN = v48.FIVE, v48.TEN
BETS = v48.BETS


def _v():
    import v47_pro_five
    return v47_pro_five


# ------------------------------------------------------------------ fitted model

def _poisson(lam):
    out, p = [], math.exp(-lam)
    for k in range(GOALS):
        out.append(p)
        p *= lam / (k + 1)
    return out


def dc_grid(lh, la, rho):
    ph, pa = _poisson(lh), _poisson(la)
    grid = {}
    for h in range(GOALS):
        for a in range(GOALS):
            tau = 1.0
            if h == 0 and a == 0:
                tau = 1 - lh * la * rho
            elif h == 0 and a == 1:
                tau = 1 + lh * rho
            elif h == 1 and a == 0:
                tau = 1 + la * rho
            elif h == 1 and a == 1:
                tau = 1 - rho
            grid[(h, a)] = max(ph[h] * pa[a] * tau, 1e-12)
    total = sum(grid.values())
    return {k: v / total for k, v in grid.items()}


def _nelder_mead(f, x0, step=0.1, iters=400, tol=1e-9):
    """Small dependency-free Nelder-Mead (the live job installs no scipy)."""
    n = len(x0)
    simplex = [list(x0)]
    for i in range(n):
        x = list(x0)
        x[i] += step
        simplex.append(x)
    values = [f(x) for x in simplex]
    for _ in range(iters):
        order = sorted(range(n + 1), key=values.__getitem__)
        simplex = [simplex[i] for i in order]
        values = [values[i] for i in order]
        if abs(values[-1] - values[0]) < tol:
            break
        centroid = [sum(x[j] for x in simplex[:-1]) / n for j in range(n)]
        worst = simplex[-1]
        refl = [c + (c - w) for c, w in zip(centroid, worst)]
        fr = f(refl)
        if fr < values[0]:
            exp = [c + 2 * (c - w) for c, w in zip(centroid, worst)]
            fe = f(exp)
            simplex[-1], values[-1] = (exp, fe) if fe < fr else (refl, fr)
        elif fr < values[-2]:
            simplex[-1], values[-1] = refl, fr
        else:
            con = [c + 0.5 * (w - c) for c, w in zip(centroid, worst)]
            fc = f(con)
            if fc < values[-1]:
                simplex[-1], values[-1] = con, fc
            else:
                best = simplex[0]
                simplex = [best] + [[b + 0.5 * (x - b) for b, x in zip(best, s)] for s in simplex[1:]]
                values = [values[0]] + [f(s) for s in simplex[1:]]
    i = min(range(n + 1), key=values.__getitem__)
    return simplex[i]


def fit_dc(probs):
    """Dixon-Coles rates closest to a score distribution (max sum P log Q)."""
    inside = {k: p for k, p in probs.items() if k[0] < GOALS and k[1] < GOALS and p > 0}
    total = sum(inside.values())
    inside = {k: p / total for k, p in inside.items()}
    mh = sum(h * p for (h, _), p in inside.items())
    ma = sum(a * p for (_, a), p in inside.items())

    def loss(x):
        lh, la, rho = math.exp(x[0]), math.exp(x[1]), x[2]
        # Keep every low-score correction positive.
        if 1 - lh * la * rho <= 0 or 1 + lh * rho <= 0 or 1 + la * rho <= 0 or 1 - rho <= 0:
            return 1e9
        q = dc_grid(lh, la, rho)
        return -sum(p * math.log(q[k]) for k, p in inside.items())
    x = _nelder_mead(loss, [math.log(max(mh, 0.05)), math.log(max(ma, 0.05)), -0.05])
    return math.exp(x[0]), math.exp(x[1]), x[2]


def smooth(probs, weight=DC_WEIGHT):
    """V49 probabilities: blend of the app's probabilities and their fitted model."""
    fitted = dc_grid(*fit_dc(probs))
    keys = set(probs) | set(fitted)
    out = {k: weight * probs.get(k, 0.0) + (1 - weight) * fitted.get(k, 0.0) for k in keys}
    total = sum(out.values())
    return {k: v / total for k, v in out.items() if v > 0}


def top_score(probs):
    return max(probs.items(), key=lambda kv: (kv[1], -kv[0][0], -kv[0][1]))[0]


def eligible(probs):
    """Rule 2: a clear favourite whose most likely score is 2-0 / 0-2 is not a leg."""
    return top_score(probs) not in SKIP_TOP


# ------------------------------------------------------------------ live set

def rank_pairs(rows):
    """Pairs ranked by their ten best lines on V49 probabilities, no 2-0 / 0-2 favourites.

    Returns (ten-line chance, first leg, second leg, ten most likely lines).
    """
    v = _v()
    ready = []
    for row in rows:
        if not (row["market"] and row.get("exact_pool", True)) or not eligible(row["probs"]):
            continue
        if len(row["market"].get("bookmakers") or []) < MIN_BOOKS:
            continue
        ready.append(dict(row, probs=smooth(row["probs"]), v48_probs=row["probs"]))
    ranked = []
    for a, b in combinations(ready, 2):
        if not v._distinct(a, b):
            continue
        if v.sydney_day(a["forecast"]["kickoff_utc"]) != v.sydney_day(b["forecast"]["kickoff_utc"]):
            continue
        first, second = sorted((a, b), key=lambda r: (v.utc(r["forecast"]["kickoff_utc"]),
                                                      str(r["forecast"]["fixture_id"])))
        ten, coverage = v.optimal_five(first["probs"], second["probs"], k=TEN)
        ranked.append((coverage, first, second, ten))
    ranked.sort(key=lambda r: (-r[0], str(r[1]["forecast"]["fixture_id"]),
                               str(r[2]["forecast"]["fixture_id"])))
    return ranked


def _body(root, day, ranked, cutoff):
    v = _v()
    _, first, second, lines = ranked[0]
    legs = []
    for row in (first, second):
        leg = v._leg(row)
        leg.pop("calibrated_grid", None)
        lh, la, rho = fit_dc(row["v48_probs"])
        leg["fitted_model"] = {"home_rate": round(lh, 3), "away_rate": round(la, 3), "rho": round(rho, 4)}
        leg["v48_top_score"] = "{}-{}".format(*top_score(row["v48_probs"]))
        legs.append(leg)
    bets = {name: v48._bet(root, legs, group, cutoff) for name, group in v48.split(lines).items()}
    return {"version": VERSION, "mode": MODE, "sydney_date": day, "fixtures": legs,
            "five": bets["five"], "ten": bets["ten"], "eligible_pairs": len(ranked),
            "official": False, "compared_with": v48.SET_DIR}


def freeze(*, root=None, now=None, publish=True, worldwide=None):
    """Lock the challenger with the official pair (or before its own first kickoff)."""
    v = _v()
    root = Path(root or v.ROOT)
    base = root / v.OUT_NAME
    out = base / SET_DIR
    cutoff, observed = v.capture_clock(now)
    rows = v.candidate_rows(root, cutoff, worldwide=worldwide)
    by_day = defaultdict(list)
    for row in rows:
        by_day[v.sydney_day(row["forecast"]["kickoff_utc"])].append(row)
    days = {}
    for day, day_rows in sorted(by_day.items()):
        summary = {"fixtures": len(day_rows)}
        days[day] = summary
        path = out / f"{day}.json"
        if path.exists():
            summary["status"] = "already_frozen"
            continue
        if day < REGISTERED_FROM_DAY:
            summary["status"] = "before_registration"
            continue
        live = [r for r in day_rows if v.utc(r["forecast"]["kickoff_utc"]) - cutoff > v.MIN_LEAD]
        ranked = rank_pairs(live)
        summary["eligible_pairs"] = len(ranked)
        if not ranked:
            summary["status"] = "no_valid_pair"
            continue
        first = ranked[0][1]
        decision = v.lock_at(day, first["forecast"]["kickoff_utc"])
        official = (base / v48.SET_DIR / f"{day}.json").exists() or (
            base / v48.CUSTOM_DIR / f"{day}.json").exists()
        if (cutoff < decision and not official) or not publish:
            summary["status"] = "preview"
            summary["preview"] = {**_body(root, day, ranked, cutoff), "status": "provisional_preview",
                                  "official_frozen": False, "observed_at_utc": cutoff.isoformat(),
                                  "freezes_at_utc": decision.isoformat()}
            continue
        predicted = observed()
        if any(v.utc(r["forecast"]["kickoff_utc"]) - predicted <= v.MIN_LEAD for r in ranked[0][1:3]):
            summary["status"] = "decision_expired_retry"
            continue
        body = _body(root, day, ranked, cutoff)
        record = {**body, "status": "frozen", "official_frozen": True, "prospective": True,
                  "cutoff_utc": cutoff.isoformat(), "predicted_at_utc": predicted.isoformat(),
                  "locked_by": ("with_official_pair" if official and cutoff < decision
                                else v.lock_reason(cutoff, first["forecast"]["kickoff_utc"]))}
        record = json.loads(json.dumps(record, allow_nan=False))
        record["record_sha256"] = v.digest(record)
        summary["status"] = "frozen" if v._once(path, record) else "already_frozen"
        summary["frozen"] = record
    return {"checked_at_utc": cutoff.isoformat(), "days": days, "version": VERSION}


def _grade_dir(root, folder, cutoff, finals):
    v = _v()
    rows, invalid = [], 0
    for path in sorted((root / v.OUT_NAME / folder).glob("*.json")):
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
            body = {k: val for k, val in rec.items() if k != "record_sha256"}
            if v.digest(body) != rec["record_sha256"] or rec["sydney_date"] != path.stem:
                raise ValueError("record_integrity")
            if not v.utc(rec["predicted_at_utc"]) < min(v.utc(f["kickoff_utc"]) for f in rec["fixtures"]):
                raise ValueError("not_pre_kickoff")
            scores = []
            for leg in rec["fixtures"]:
                goals = v._final(leg, finals.get(("API-Football", leg["fixture_id"])), cutoff)
                scores.append(f"{goals[0]}-{goals[1]}" if goals else None)
            void = any(v._world().is_void(root, leg["fixture_id"]) for leg in rec["fixtures"])
            row = {"day": path.stem, "actual_scores": scores,
                   "fixtures": [{k: f.get(k) for k in ("fixture_id", "home_team", "away_team",
                                                       "kickoff_utc", "competition")} for f in rec["fixtures"]]}
            for name in BETS:
                bet = rec[name]
                hit = None if void else v48.grade(bet["lines"], scores)
                row[name] = {"hit": hit, "estimated_coverage": bet["estimated_coverage"],
                             "lines": [f"{p['score1']} & {p['score2']}" for p in bet["lines"]],
                             "money": v48.bet_money(bet, scores, hit)}
            # Early elimination is useful, but the second leg could still be called off.
            row["status"] = "void" if void else ("pending" if None in scores else "verified")
            rows.append(row)
        except v.BAD:
            invalid += 1
    return rows, invalid


def evaluate(*, root=None, now=None):
    """Challenger record, and the official pair's record on the very same days."""
    v = _v()
    root = Path(root or v.ROOT)
    cutoff = v.utc(now or datetime.now(timezone.utc))
    finals = v._results(root)
    rows, invalid = _grade_dir(root, SET_DIR, cutoff, finals)
    official, _ = _grade_dir(root, v48.SET_DIR, cutoff, finals)
    same = {r["day"]: r for r in official}
    both = [r for r in rows if r["day"] in same and r["status"] == same[r["day"]]["status"] == "verified"]
    head = {name: {"days": len(both),
                   "v49_wins": sum(bool(r[name]["hit"]) for r in both),
                   "v48_wins": sum(bool(same[r["day"]][name]["hit"]) for r in both)} for name in BETS}
    return {"mode": MODE, "version": VERSION, "registered_from_day": REGISTERED_FROM_DAY,
            "official": False, "rows": rows,
            "five": v48._summary(rows, "five"), "ten": v48._summary(rows, "ten"),
            "head_to_head": head, "pending_sets": sum(r["status"] == "pending" for r in rows),
            "void_sets": sum(r["status"] == "void" for r in rows), "invalid_records": invalid}
