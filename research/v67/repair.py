"""The corrected comparisons after the repair of 29 December 2026, and every experiment that was tried with them.

    python research/v67/repair.py data work/v67            repair.json, from the corrected replay

Everything here is a replay of finished matches: reconstructed, not prospective. A result without a genuine receipt counts as
known three hours after kickoff. Prices carry their genuine receipts. No table here changes a setting: a candidate that looks
better goes into the private comparison of the running engine and has to prove itself on matches sealed before kickoff.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import json
import math
from multiprocessing import Pool
import os
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

import replay as Y
import study as T
import v62_prices
import v67_config as C
import v67_football as F
import v67_market as K
import v67_math as X
import v67_trials as V

W = .9                                                      # the bookmakers' weight in use
SMALL = 1e-12
FIXED = (0., .4, .5, .6, .7, .8, .9, .95, 1.)
IDEAS = Counter()                                           # how many ideas each question tried, for the correction below


def gain(old, new, days, ideas=1):
    """How much better ``new`` is, with a 95% range that is widened for the number of ideas tried on the same question."""
    out = Y.spread(old - new, days, .05/max(ideas, 1), 8000 if ideas > 1 else 4000)
    return {**out, "ideas": ideas} if ideas > 1 else out


# ------------------------------------------------------------------ 1. what the leak was worth

def before_after(args, foot, rates, found):
    fault = Y.Football(args.root, args.work, name="features_fault", fault=True)
    old = Y.kept(args.work / "forecast_fault.pkl", fault.forecast)
    assert [r[2] for r in fault.rows] == [r[2] for r in foot.rows]
    use = np.isfinite(rates[:, 0]) & foot.ok & (foot.t >= Y.MONTHS[0])
    day, goals = foot.day[use], foot.goals[use]
    a, b = Y.loss(Y.grids(old[use]), goals), Y.loss(Y.grids(rates[use]), goals)
    moved = np.abs(np.log(old[use]/rates[use])).max(1)
    # The live engine never had the leak. Its coefficients were fitted on inputs that had it: does that matter?
    D, kept = foot.D, fault.D
    crossed = np.full_like(rates, np.nan)
    coefficients = None
    for low, high in zip(Y.MONTHS, [*Y.MONTHS[1:], 1e12]):
        past, held = foot.ok & (foot.known < low), (foot.t >= low) & (foot.t < high)
        if held.any():
            coefficients = Y.solve(kept[past].reshape(-1, D.shape[2]), np.minimum(foot.goals[past], 6).ravel(), Y.RIDGE, coefficients)
            crossed[held] = np.exp(D[held]@coefficients).clip(.05, 7)
    c = Y.loss(Y.grids(crossed[use]), goals)
    bare = Y.Football(args.root, args.work, name="features_goals_only", extra={})
    d = Y.loss(Y.grids(Y.kept(args.work / "forecast_goals_only.pkl", bare.forecast)[use]), goals)
    live = np.array([C.settings(args.root)["football"]["coefficients"][k] for k in F.NAMES])
    refit = foot.final()
    apart = np.abs(np.log(np.exp(foot.D[use]@live)/np.exp(foot.D[use]@refit))).max(1)
    out = {"matches": int(use.sum()), "days": len(set(day)), "log_loss": {"with the leak": round(float(a.mean()), 5), "repaired": round(float(b.mean()), 5)}, "the_leak_flattered_by": Y.spread(b - a, day),
           "forecasts_moved": {"any": round(float((moved > 1e-9).mean()), 4), "by_more_than_1_percent": round(float((moved > .01).mean()), 4), "largest": round(float(np.expm1(moved.max())), 4)},
           "coefficients": {"question": "the live engine reads clean inputs with coefficients fitted on leaky ones", "gain_of_a_refit": Y.spread(c - b, day), "live_against_refit_goal_rates": {"mean": round(float(apart.mean()), 5), "largest": round(float(apart.max()), 5)}},
           "measured_statistics": {"question": "measured shots and expected goals count as known with the result. What if none were known?", "loss_without_them": Y.spread(d - b, day)}}
    genuine = np.array([not Y.assumed(r) for r in foot.all])
    out["arrival_times"] = {"results": len(foot.all), "genuine_receipt": int(genuine.sum()), "assumed_three_hours": int((~genuine).sum())}
    out["with_prices"] = {}
    for name, r in (("with the leak", old), ("repaired", rates)):
        both = Y.Both(foot, r, found, "last")
        q = both.mixed(W)
        out["with_prices"][name] = {**Y.measure(q, both.goals), "football": Y.measure(both.F, both.goals)["log_loss"], "daily_pair": Y.tally(Y.daily(q, both, np.arange(len(both.t))), "B"), "separate_doubles": Y.tally(Y.disjoint(both, {"q": q})["q"], "B")}
    return out, old


# ------------------------------------------------------------------ 2. all engines on the same matches

HIGH = 4


def card(q, goals, day, ref=None):
    high = goals.sum(1) >= HIGH
    top = np.where(X.EXACT, q, 0).reshape(len(q), -1).max(1)
    out = {**Y.measure(q, goals), "four_goals_or_more": {"matches": int(high.sum()), "said": round(float(q[:, X.H + X.A >= HIGH].sum(1).mean()), 4), "seen": round(float(high.mean()), 4), "log_loss": Y.measure(q[high], goals[high])["log_loss"], "exact": Y.measure(q[high], goals[high])["exact"],
                                                         "in_five": Y.measure(q[high], goals[high])["in_five"]},
           "likeliest_score": {"said": round(float(top.mean()), 4)}}
    out["likeliest_score"]["seen"] = out["exact"]
    if ref is not None:
        out["gain_on_v65"] = Y.spread(ref - Y.loss(q, goals), day)
    return out


def engines(args, foot, rates, old, last="2026-12-28"):
    """The benchmark of 29 December again: the same 482 separate doubles, now with the engines that were missing."""
    def make():
        import v65_train
        m, _, _ = v65_train.components(args.root, log=print)
        return [(int(r["id"]), r["kickoff"], tuple(map(int, r["score"])), a, b, c) for r, a, b, c in zip(m.rows, m.grids["v63"], m.grids["v64"], m.grids["market"])]
    rows = Y.kept(args.work / "engines.pkl", make, ("v65_train.py", "v64_train.py", "v64_model.py", "v64_data.py", "v65_model.py", "v62_prices.py"))
    settings = {"shape": Y.SHAPE, "scores_share": Y.RULES["scores_share"], "margin_method": Y.RULES["margin_method"]}

    def ours():
        out = {}
        for fid, kickoff, *_ in rows:
            at, fixture = kickoff - timedelta(hours=1), {"fixture_id": str(fid), "kickoff_utc": kickoff.isoformat()}
            got, _ = K.answer(args.root, fixture, at, settings)
            if got:
                out[fid] = got["grid"], got["quoted"], v62_prices.consensus(v62_prices.evaluate(K.quotes(args.root, str(fid)), cutoff=at, kickoff=kickoff, fixture_id=str(fid)))["probs"]
        return out
    priced = Y.kept(args.work / "engines_prices.pkl", ours, Y.MARKET)
    keep = [r for r in rows if r[0] in priced and r[0] in foot.at and np.isfinite(rates[foot.at[r[0]], 0])]
    out = {"asked": len(rows), "worked_out_by_all": len(keep), "missing": {"prices": sum(r[0] not in priced for r in rows), "football": sum(r[0] in priced and not (r[0] in foot.at and np.isfinite(rates[foot.at[r[0]], 0])) for r in rows)}}
    for name, some in ((f"the benchmark, to {last}", [r for r in keep if C.sydney_day(r[1]) <= last]), ("every day so far", keep)):
        out[name] = _engines(foot, rates, old, priced, some)
    return out


def _engines(foot, rates, old, priced, keep):
    at = np.array([foot.at[r[0]] for r in keep])
    goals, day = np.array([r[2] for r in keep], dtype=float), np.array([C.sydney_day(r[1]) for r in keep])
    f, leaky = Y.grids(rates[at]), Y.grids(old[at])
    m, quoted = (np.array([priced[r[0]][k] for r in keep]) for k in (0, 1))
    v63, v64 = (np.array([X.grid(r[k]) for r in keep]) for k in (3, 4))
    v66 = Y.grids(foot.old[at][:, :2], poisson=True)
    books = []
    for g, r in zip(v66, keep):
        fair = {s: p for s, p in priced[r[0]][2].items() if max(s) < 10}
        q = g.copy()
        mass, total = sum(g[s] for s in fair), sum(fair.values())
        for s, p in fair.items():
            q[s] = .1*g[s] + .9*mass*p/total                 # V66 + Bookmakers' own rule with the weight of its study
        books.append(X.grid(q))
    names = {"V63": v63, "V64": v64, "V65": .65*v63 + .35*v64, "V65.1": .65*v63 + .35*v64, "V66": v66, "V66 + Bookmakers": np.array(books), "Existing V67": Y.combined(leaky, m, quoted, W), "Repaired V67": Y.combined(f, m, quoted, W),
             "V67 football alone": f, "V67 bookmakers alone": m, **{f"V67 with {round(100*w)}% bookmakers": Y.combined(f, m, quoted, w) for w in FIXED if w not in (0., W, 1.)}}
    ref = Y.loss(names["V65"], goals)

    class Rows:
        pass
    b = Rows()
    b.day, b.goals, b.rows = day, goals, [foot.rows[i] for i in at]
    doubles = Y.disjoint(b, names)
    out = {"matches": len(keep), "days": len(set(day)), "from": min(day), "to": max(day), "separate_doubles": len(doubles["V65"]), "engines": {}}
    base = [r["strategies"]["B"][1] for r in doubles["V65"]]
    for k, q in names.items():
        rule = {s: Y.tally(doubles[k], s) for s in ("A", "B")}
        hits = [r["strategies"]["B"][1] for r in doubles[k]]
        out["engines"][k] = {**card(q, goals, day, ref), "doubles": rule, "days_with_a_hit": len({r["day"] for r, h in zip(doubles[k], hits) if h}), "against_v65": {"gained": sum(x and not y for x, y in zip(hits, base)), "lost": sum(y and not x for x, y in zip(hits, base))}}
    out["note"] = "V65.1 forecasts with V65's grid, so only its choice of matches differs, which this fixed list does not show. V63 to V65 were fitted on many of these matches, which favours them."
    return out


# ------------------------------------------------------------------ 3. a weight that listens to the evidence

_ROOT = _SET = None


def _start(root, settings):
    global _ROOT, _SET
    _ROOT, _SET = root, settings


def _quality(job):
    """What the prices of one match say about themselves at the same moment as the forecast, and the grid without each bookmaker."""
    fid, kickoff, hours = job
    at = C.stamp(kickoff) - timedelta(hours=hours) + timedelta(seconds=30)
    got, _ = K.answer(_ROOT, {"fixture_id": str(fid), "kickoff_utc": C.stamp(kickoff).isoformat()}, at, _SET)
    if got is None:
        return fid, None
    doubt, without = K.doubts(got, _SET)
    apart = sorted(doubt["distance_from_middle"].values())
    return fid, {"books": len(got["lists"]), "age": got["age_minutes"], "apart": float(np.mean(apart)) if apart else 0., "alone": doubt["largest_move_without_one"], "power": doubt["power_method_moves"], "outliers": len(doubt["outliers"]),
                 "without": np.array(list(without.values()), dtype=np.float32), "names": sorted(without)}


def quality(args, both):
    settings = {"shape": Y.SHAPE, "scores_share": Y.RULES["scores_share"], "margin_method": Y.RULES["margin_method"]}

    def make():
        with Pool(max(os.cpu_count() or 1, 1), _start, (args.root, settings)) as pool:
            return dict(pool.imap_unordered(_quality, list(zip(both.ids, both.t.tolist(), both.hours.tolist())), 20))
    return Y.kept(args.work / "quality.pkl", make, Y.MARKET)


def signals(foot, both, found, f, m):
    """``v67_trials.signals`` of every match, known before its kickoff. The last one is the league's own record until the day
    before: how much better the bookmakers' side had been there than the football side, shrunk by fifty matches."""
    at = np.array([foot.at[i] for i in both.ids])
    q = [found[i] for i in both.ids]
    gap = np.array([X.disagreement(a, b) for a, b in zip(both.F, both.M)])
    spread = np.sqrt(np.maximum(foot.D[at][:, :, F.NAMES.index("rate variance")], 0)).mean(1)
    edge, leagues = np.log(np.maximum(m, SMALL)) - np.log(np.maximum(f, SMALL)), np.array([r[7] for r in both.rows])
    league = np.zeros(len(f))
    for d in sorted(set(both.day)):
        past = both.known < C.midnight(d).timestamp()
        for i in np.flatnonzero(both.day == d):
            some = past & (leagues == leagues[i])
            league[i] = edge[some].sum()/(some.sum() + 50)
    table = {str(k): round(float(edge[leagues == k].sum()/((leagues == k).sum() + 50)), 5) for k in sorted(set(leagues.tolist())) if (leagues == k).sum() >= 10}
    return V.signals(both.books, [x["age"] for x in q], [x["apart"] for x in q], foot.seen[at], spread, gap, league), table


def chances(both):
    """Every match's real score under the football side and under the bookmakers' side of the mixture (``v67_math.combine``)."""
    i, j = np.minimum(both.goals, 10).astype(int).T
    n = np.arange(len(both.t))
    return both.mixed(0.)[n, i, j], both.mixed(1.)[n, i, j]


def adaptive(foot, both, found, least=400, ridge=8.):
    """A weight for each match: a logistic function of its signals, fitted each day on earlier days only."""
    f, m = chances(both)
    (Z, leagues), start = signals(foot, both, found, f, m), math.log(W/(1 - W))

    def fit(past, some, begin):
        D = np.column_stack([np.ones(past.sum()), Z[past][:, some]])

        def cost(b):
            w = 1/(1 + np.exp(-np.clip(start + D@b, -8, 8)))
            p = (1 - w)*f[past] + w*m[past]
            g = (m[past] - f[past])*w*(1 - w)/np.maximum(p, SMALL)
            return -np.log(np.maximum(p, SMALL)).sum() + ridge*(b**2).sum()/2, -(D.T@g) + ridge*b
        return minimize(cost, begin, jac=True, method="L-BFGS-B").x
    sets = {"all signals": tuple(range(Z.shape[1])), "one weight for all": (), **{f"only {n}": (i,) for i, n in enumerate(V.SIGNALS)}}
    base = np.log(np.maximum((1 - W)*f + W*m, SMALL))
    out = {}
    for name, some in sets.items():
        weight, tested, last = np.full(len(f), W), np.zeros(len(f), dtype=bool), np.zeros(len(some) + 1)
        for d in sorted(set(both.day)):
            held, past = both.day == d, both.known < C.midnight(d).timestamp()
            if past.sum() < least:
                continue
            last = fit(past, some, last)
            weight[held] = 1/(1 + np.exp(-np.clip(start + np.column_stack([np.ones(held.sum()), Z[held][:, some]])@last, -8, 8)))
            tested |= held
        new = np.log(np.maximum((1 - weight)*f + weight*m, SMALL))
        out[name] = {"matches": int(tested.sum()), "gain_on_the_weight_in_use": Y.spread((new - base)[tested], both.day[tested], .05/len(sets), 8000), "ideas": len(sets), "weights": {k: round(float(v), 3) for k, v in zip(("least", "middle", "most"), np.quantile(weight[tested], (0, .5, 1)))}}
        if name == "all signals":
            final = fit(np.ones(len(f), dtype=bool), some, last)
            out[name]["fitted_on_all"] = {"start": start, "constant": float(final[0]), "coefficients": {n: float(b) for n, b in zip(V.SIGNALS, final[1:])}}
    return {"ways": out, "leagues": leagues}


def weight_ladder(both):
    """Fixed weights. The bookmakers alone are their own complete grid: the mixture at 100% would still take the unquoted
    scores from the football side."""
    ref, out = Y.loss(both.mixed(W), both.goals), {}
    for w in FIXED:
        q = both.M if w == 1 else both.mixed(w)
        out["football alone" if w == 0 else "bookmakers alone" if w == 1 else f"{round(100*w)}% bookmakers"] = {**Y.measure(q, both.goals), "gain_on_the_weight_in_use": Y.spread(ref - Y.loss(q, both.goals), both.day)}
    return out


# ------------------------------------------------------------------ 4. which two matches

def pair_methods(args, both, found, q):
    """The day's best pair, and its five best pairs without a common match, under five ways of ranking."""
    seen = [found[i] for i in both.ids]
    gap = np.array([X.disagreement(a, b) for a, b in zip(both.F, both.M)])
    fine = gap <= C.MAX_GAP
    age, alone, books = np.array([x["age"] for x in seen]), np.array([x["alone"] for x in seen]), np.array([x["books"] for x in seen])
    lasting = survival(args)
    warm, tested, exponent = calibrated(both, q)
    factors = [V.worth(int(n), a, g, x, False, False, lasting["a_list_still_counts"]) for n, a, g, x in zip(books, age, gap, alone)]
    out, days = {"survival": lasting, "exponent": exponent}, sorted(set(both.day))
    for name in V.WAYS:
        g, worth = warm if name == "E" else q, np.array([x[name] for x in factors])
        one, five = [], []
        for d in days:
            here = np.flatnonzero((both.day == d) & fine)
            if len(here) < C.LEAST_MATCHES:
                continue
            pairs, _ = X.best_pairs([g[i] for i in here], [both.rows[i][3:5] for i in here], worth[here], C.LEAST)
            taken, n = set(), 0
            for _, coverage, i, j in pairs:
                teams = {*both.rows[here[i]][3:5], *both.rows[here[j]][3:5]}
                if teams & taken:
                    continue
                taken |= teams
                a, b = here[i], here[j]
                row = {"day": d, "pair": frozenset((int(a), int(b))), "matches": len(here), **Y.graded(q[a], q[b], both.goals[a], both.goals[b])}
                five.append(row)
                if n == 0:
                    one.append(row)
                n += 1
                if n == 5:
                    break
        out[name] = {"rule": V.WAYS[name], "the_day's_pair": Y.tally(one, "B"), "five_pairs_a_day": Y.tally(five, "B"), "_pairs": [r["pair"] for r in one]}
    first = out[V.LIVE]["_pairs"]
    for name in V.WAYS:
        out[name]["same_pair_as_in_use"] = sum(x == y for x, y in zip(out[name]["_pairs"], first))
    for name in V.WAYS:
        del out[name]["_pairs"]
    out["days"] = len(first)
    return out


def survival(args):
    """How often a list that counted at one capture still counts 24 minutes before a later lock when the match is asked for again.

    From the archive: two answers of one match 30 minutes to 30 hours apart. A list survives when the later answer holds it
    again and its own update is at most six hours old then."""
    def make():
        kept = Counter()
        for folder in sorted((Path(args.root) / "v47_pro_five" / "odds").iterdir()):
            files = sorted(folder.glob("*.json"))
            if len(files) < 2:
                continue
            got = []
            for path in files:
                rec = C.read(path) or {}
                try:
                    at, kickoff = C.utc(rec["observed_at_utc"]), C.utc(rec["correct_score_market_quotes"][0]["kickoff_utc"])
                except C.BAD:
                    continue
                ev = v62_prices.evaluate(rec["correct_score_market_quotes"], cutoff=at + timedelta(seconds=1), kickoff=kickoff)
                got.append((at, set(ev["books"])))
            for (a, x), (b, y) in zip(got, got[1:]):
                if timedelta(minutes=30) <= b - a <= timedelta(hours=30):
                    kept["lists"] += len(x)
                    kept["again"] += len(x & y)
                    kept["pairs"] += len(x) >= 3
                    kept["still three"] += len(x) >= 3 and len(y) >= 3
        return dict(kept)
    k = Y.kept(args.work / "survival.pkl", make, Y.MARKET)
    return {"answers_compared": k["pairs"], "still_three_lists": round(k["still three"]/k["pairs"], 4), "a_list_still_counts": round(k["again"]/k["lists"], 4)}


def calibrated(both, q, least=400):
    """Grids made flatter or sharper by one exponent, which may depend on how sure the grid is. Fitted on earlier days."""
    top = np.where(X.EXACT, q, 0).reshape(len(q), -1).max(1)
    logs = np.log(np.maximum(q, SMALL)).reshape(len(q), -1)
    real = np.minimum(both.goals, 10).astype(int)@np.array([X.G, 1])
    out, tested, b = q.copy(), np.zeros(len(q), dtype=bool), np.zeros(2)

    def powered(part, b):
        t = V.exponent(top[part], b)
        x = logs[part]*t[:, None]
        x = x - x.max(1, keepdims=True)
        p = np.exp(x)
        return p/p.sum(1, keepdims=True)

    def fit(past, b):
        return minimize(lambda b: -np.log(np.maximum(powered(past, b)[np.arange(past.sum()), real[past]], SMALL)).sum() + 200*(b**2).sum(), b, method="Nelder-Mead", options={"maxiter": 120, "xatol": 1e-3, "fatol": 1e-2}).x
    for d in sorted(set(both.day)):
        held, past = both.day == d, both.known < C.midnight(d).timestamp()
        if past.sum() < least:
            continue
        b = fit(past, b)
        out[held] = powered(held, b).reshape(-1, X.G, X.G)
        tested |= held
    gain_ = Y.spread((Y.loss(q, both.goals) - Y.loss(out, both.goals))[tested], both.day[tested])
    return out, tested, {"fitted_on_all": [float(x) for x in fit(np.ones(len(q), dtype=bool), b)], "gain": gain_}


# ------------------------------------------------------------------ 5. which five lines

def lines_study(both, found, q):
    rows = []
    for d in sorted(set(both.day)):
        here = np.flatnonzero(both.day == d)
        rows += [(d, i, j) for i, j in zip(here[::2], here[1::2]) if len({*both.rows[i][3:5], *both.rows[j][3:5]}) == 4]
    others = {w: both.mixed(w) for w in (.6, .7, .8)}
    hit, cover, about = defaultdict(list), defaultdict(list), Counter()
    ranks, repeats = [], []
    for d, i, j in rows:
        a, b = q[i], q[j]
        more = [(others[w][i], others[w][j], 1/11) for w in others]
        for k, (one, two) in enumerate(((i, j), (j, i))):
            for g in found[both.ids[one]]["without"][:4]:
                own = Y.combined(both.F[one][None], g[None].astype(float), both.quoted[one][None], W)[0]
                more.append((own, b, 1/11) if k == 0 else (a, own, 1/11))
        got = X.strategies(a, b, football=(both.F[i], both.F[j]), scenarios=[(a, b, 1.), *more])
        if got is None:
            continue
        real = [X.text(tuple(int(min(x, 10)) for x in both.goals[k])) for k in (i, j)]
        for name, x in got.items():
            hit[name].append(real in x["lines"])
            cover[name].append(x["coverage"])
        lines = got["B"]["lines"]
        rank = X.joint_rank(a, b, *(tuple(int(min(x, 10)) for x in both.goals[k]) for k in (i, j)))[0]
        ranks.append(rank)
        repeats.append(max(Counter(x[0] for x in lines).most_common(1)[0][1], Counter(x[1] for x in lines).most_common(1)[0][1]))
        won, on = real in lines, [real[k] in {x[k] for x in lines} for k in (0, 1)]
        about["both scores right on different lines"] += not won and all(on)
        about["one score right"] += not won and sum(on) == 1
        about["no score right"] += not any(on)
        if not won:
            truth = [int(x) for s in real for x in s.split("-")]
            about["one team's goals away from a win"] += any(sum(x != y for x, y in zip(truth, [int(v) for s in line for v in s.split("-")])) == 1 for line in lines)
    base, n = np.array(hit["A"]), len(hit["A"])
    from v66_scoreboard import wilson
    table = {name: {"rule": X.STRATEGIES[name], "hits": int(sum(h)), "rate": round(float(np.mean(h)), 4), "range": wilson(int(sum(h)), n), "said": round(float(np.mean(cover[name])), 4), "gained": int((np.array(h) & ~base).sum()), "lost": int((~np.array(h) & base).sum()),
                    "coverage_given_up": round(float(np.mean(np.array(cover["A"]) - np.array(cover[name]))), 5)} for name, h in sorted(hit.items())}
    ranks = np.array(ranks)
    said = {"1 to 5": (1, 5), "6 to 10": (6, 10), "11 to 20": (11, 20), "21 to 50": (21, 50)}
    return {"separate_doubles": n, "rules": table, "real_pair_ranked": {**{k: int(((ranks >= a) & (ranks <= b)).sum()) for k, (a, b) in said.items()}, "later": int((ranks > 50).sum())}, "misses": dict(about),
            "one_score_on_so_many_lines": {str(k): {"doubles": int((np.array(repeats) == k).sum()), "hits": int(np.array(hit["B"])[np.array(repeats) == k].sum())} for k in sorted(set(repeats))}}


# ------------------------------------------------------------------ 6. what is said too often

SHOWN = ("0-0", "1-0", "0-1", "1-1", "home win", "draw", "away win", "home clean sheet", "away clean sheet", "four or more goals", "away two or more", "home three or more", "away three or more")


def said_seen(q, goals, where, least=150):
    if where.sum() < least:
        return None
    b = Y.bias(q, goals, where)
    n, total = b["matches"], goals[where].sum(1)
    three = float(q[where][:, X.H + X.A >= 3].sum(1).mean()), float((total >= 3).mean())
    return {"matches": n, **{k: [b["table"][k]["said"], b["table"][k]["seen"], b["table"][k]["z"]] for k in SHOWN},
            "three or more goals": [round(three[0], 4), round(three[1], 4), round((three[1] - three[0])*math.sqrt(n/max(three[0]*(1 - three[0]), 1e-9)), 1)]}


def bias_tables(foot, rates, both, q, found):
    use = np.isfinite(rates[:, 0]) & foot.ok & (foot.t >= Y.MONTHS[0])
    f, goals, (lh, la) = Y.grids(rates[use]), foot.goals[use], rates[use].T
    out = {"football": _groups(f, goals, lh, la, {"known under 20 matches": foot.seen[use] < 20, "known 20 to 60 matches": (foot.seen[use] >= 20) & (foot.seen[use] < 60), "known over 60 matches": foot.seen[use] >= 60})}
    home, away = (q*X.H).sum((1, 2)), (q*X.A).sum((1, 2))
    seen = [found[i] for i in both.ids]
    out["combined"] = _groups(q, both.goals, home, away, {"fewer than 5 bookmakers": both.books < 5, "5 to 7 bookmakers": (both.books >= 5) & (both.books < 8), "8 bookmakers or more": both.books >= 8, "prices older than 3 hours": np.array([x["age"] for x in seen]) > 180,
                                                          "forecast within 2 hours of kickoff": both.hours <= 2, "forecast 2 to 8 hours before": (both.hours > 2) & (both.hours <= 8), "forecast over 8 hours before": both.hours > 8})
    leagues = Counter(r[7] for r in both.rows)
    out["combined_leagues"] = {str(k): said_seen(q, both.goals, np.array([r[7] == k for r in both.rows]), 60) for k, n in leagues.most_common(12) if n >= 60}
    big = [(g, k, v) for g, t in out.items() if g != "combined_leagues" for k, x in t.items() if x for v in SHOWN + ("three or more goals",) if abs(x[v][2]) >= 4]
    out["beyond_four_standard_errors"] = [{"side": g, "group": k, "what": v, "said": out[g][k][v][0], "seen": out[g][k][v][1], "z": out[g][k][v][2]} for g, k, v in big]
    return out


def _groups(q, goals, home, away, more):
    ratio, total = np.maximum(home, away)/np.minimum(home, away), home + away
    groups = {"all": np.ones(len(q), dtype=bool), "strong home favourite": (home > away) & (ratio > 2), "home favourite": (home > away) & (ratio > 1.25) & (ratio <= 2), "even": ratio <= 1.25, "away favourite": (away > home) & (ratio > 1.25) & (ratio <= 1.7),
              "strong away favourite": (away > home) & (ratio > 1.7), "few goals expected": total < 2.3, "middle": (total >= 2.3) & (total < 3), "many goals expected": total >= 3, **more}
    return {k: said_seen(q, goals, w) for k, w in groups.items()}


EVENTS = {"favourite": lambda q: np.where((q*X.H).sum((1, 2)) >= (q*X.A).sum((1, 2)), 1, -1)[:, None, None]*np.sign(X.H - X.A), "draw": lambda q: np.broadcast_to((X.H == X.A)*1., q.shape), "home": lambda q: np.broadcast_to(np.sign(X.H - X.A)*1., q.shape),
          "four or more goals": lambda q: np.broadcast_to((X.H + X.A >= 4)*1., q.shape), "one goal in all": lambda q: np.broadcast_to((X.H + X.A == 1)*1., q.shape), "clean sheet": lambda q: np.broadcast_to(((X.H == 0) | (X.A == 0))*1., q.shape)}


def corrections(q, goals, day, t, known, folds, ridge=50., least=2000):
    """A small tilt of each kind of score, fitted on earlier matches and tested on the next fold. One at a time and all together."""
    logs = np.log(np.maximum(q, SMALL))
    real = np.minimum(goals, 10).astype(int)
    n = np.arange(len(q))
    base = -logs[n, real[:, 0], real[:, 1]]
    sets = {**{k: (k,) for k in EVENTS}, "all of them": tuple(EVENTS)}
    out = {}
    for name, some in sets.items():
        E = np.stack([EVENTS[k](q) for k in some], 3).astype(np.float32)
        new, tested, b = base.copy(), np.zeros(len(q), dtype=bool), np.zeros(len(some))
        for low, high in folds:
            past, held = known < low, (t >= low) & (t < high)
            if past.sum() < least or not held.any():
                continue
            seen, was = E[past].reshape(past.sum(), -1, len(some)), logs[past].reshape(past.sum(), -1)
            came = seen[np.arange(len(seen)), real[past]@np.array([X.G, 1])].sum(0, dtype=float)
            for _ in range(12):
                x = np.exp(was + seen@b)
                p = x/x.sum(1, keepdims=True)
                mean = np.einsum("nc,nck->nk", p, seen)
                g = came - mean.sum(0) - ridge*b
                h = sum(np.einsum("nc,nck,ncl->kl", p[i:i + 20000], seen[i:i + 20000], seen[i:i + 20000]) for i in range(0, len(seen), 20000)) - mean.T@mean + ridge*np.eye(len(some))
                step = np.linalg.solve(h, g)
                b = b + step
                if np.abs(step).max() < 1e-6:
                    break
            x = logs[held] + E[held]@b
            x = np.exp(x - x.max((1, 2), keepdims=True))
            new[held] = -np.log(np.maximum((x/x.sum((1, 2), keepdims=True))[np.arange(held.sum()), real[held][:, 0], real[held][:, 1]], SMALL))
            tested |= held
        out[name] = {**gain(base[tested], new[tested], day[tested], len(sets)), "last_fit": dict(zip(some, (round(float(v), 4) for v in b)))}
    return out


# ------------------------------------------------------------------ 7. new football facts

class Course:
    """How each side's matches went after half-time when it led, trailed or was level, against what its opponents led one to expect."""

    def __init__(self):
        self.rows = defaultdict(list)

    def learn(self, row, half, expected):
        for team, (gf, ga), (hf, ha), e in ((row[3], (row[5], row[6]), half, expected), (row[4], (row[6], row[5]), half[::-1], expected[::-1])):
            some = self.rows[team]
            some.append((hf - ha, gf - hf, ga - ha, .55*e[0], .55*e[1]))
            del some[:-60]

    def of(self, team):
        rows, out = self.rows.get(team, ()), {}
        for name, test in (("behind", lambda x: x < 0), ("level", lambda x: x == 0), ("ahead", lambda x: x > 0)):
            some = [r for r in rows if test(r[0])]
            out[f"scores when {name}"] = F.ratio(some, 1, 3) if len(some) >= 4 else 0.
            out[f"concedes when {name}"] = F.ratio(some, 2, 4) if len(some) >= 4 else 0.
        return out


NEW = {"last 50 matches": ("att50", "def50"), "goals after half-time by the state of play": ("scores when behind", "concedes when behind", "scores when level", "concedes when level", "scores when ahead", "concedes when ahead"),
       "strength of the league": ("league level", "stranger"), "finishing and goalkeeping": ("finishing", "saves")}


def new_facts(args, foot, rates, pool):
    """Feature groups that the engine does not have, each added to its equation and walked forward month by month. ``pool``:
    the matches with prices, the only ones a pair can come from."""
    def make():
        halves = {r[2]: r[8] for r in F.results(args.root, datetime.now(timezone.utc))[0] if r[8]}
        extra, past, course, out = F.statistics(args.root, datetime.now(timezone.utc)), F.Past(Y.STRENGTH), Course(), {}
        shots, home_league, level = defaultdict(list), {}, defaultdict(lambda: [0., 0])
        for step, r in Y.in_time(foot.all, foot.t[0]):
            if step == "ask":
                row = []
                for team, other in ((r[3], r[4]), (r[4], r[3])):
                    rows = list(past.rows[team])[-50:]
                    s = shots[team][-20:]
                    mine, theirs = home_league.get(team), home_league.get(other)
                    lv = lambda lg: level[lg][0]/(level[lg][1] + 30) if lg is not None else 0.                 # noqa: E731
                    row.append({"att50": F.ratio(rows, F.FOR, F.E_FOR) if len(rows) >= 25 else 0., "def50": F.ratio(rows, F.AGAINST, F.E_AGAINST) if len(rows) >= 25 else 0., **course.of(team), "league level": lv(mine) - lv(theirs), "stranger": float(mine is not None and mine != r[7]),
                                "finishing": math.log((sum(x[0] for x in s) + 6)/(sum(x[1] for x in s) + 6)) if len(s) >= 5 else 0., "saves": math.log((sum(x[2] for x in s) + 6)/(sum(x[3] for x in s) + 6)) if len(s) >= 5 else 0.})
                out[r[2]] = row
                continue
            before = {t: home_league.get(t) for t in r[3:5]}
            expected = past.learn(F.model_form(r, extra))
            if r[2] in halves:
                course.learn(r, halves[r[2]], expected)
            x = extra.get(str(r[2]))
            if x and x[0] is not None and x[1] is not None:
                shots[r[3]].append((r[5], x[0], r[6], x[1]))
                shots[r[4]].append((r[6], x[1], r[5], x[0]))
            if None not in before.values() and before[r[3]] != before[r[4]]:
                for t, d in ((r[3], (r[5] - expected[0]) - (r[6] - expected[1])), (r[4], (r[6] - expected[1]) - (r[5] - expected[0]))):
                    level[before[t]][0] += d
                    level[before[t]][1] += 1
            for t in r[3:5]:
                if past.tables[r[7]].rows and len(past.sides[r[7]]) >= 8 and sorted(past.sides[r[7]].values())[len(past.sides[r[7]])//2] >= F.CUP_LIKE:
                    home_league[t] = r[7]
        return out
    facts = Y.kept(args.work / "new_facts.pkl", make, (*Y.FOOTBALL, "research/v67/repair.py"))
    use = np.isfinite(rates[:, 0]) & foot.ok & (foot.t >= Y.MONTHS[0])
    goals, day = foot.goals[use], foot.day[use]
    base, D, out = Y.loss(Y.grids(rates[use]), goals), foot.D, {}
    own = np.isin([r[2] for r in foot.rows], list(pool))[use]
    for name, keys in {**NEW, "all four": tuple(k for v in NEW.values() for k in v)}.items():
        add = np.array([[[row[s][k] for k in keys] + [row[1 - s][k] for k in keys] for s in (0, 1)] for row in (facts[r[2]] for r in foot.rows)])
        foot.D = np.concatenate([D, add], 2)
        try:
            new = Y.loss(Y.grids(foot.forecast()[use]), goals)
        finally:
            foot.D = D
        out[name] = {"known_for": round(float((np.abs(add[use]).sum((1, 2)) > 0).mean()), 4), "gain": gain(base, new, day, len(NEW) + 1), "gain_where_a_pair_can_come_from": gain(base[own], new[own], day[own], len(NEW) + 1), "known_there": round(float((np.abs(add[use][own]).sum((1, 2)) > 0).mean()), 4)}
    return out


# ------------------------------------------------------------------ 8. whole days at moments that were possible

def _at(job):
    """One match at the naming and at midnight: do its prices count, and what do they say?"""
    fid, kickoff = job
    ko, fixture = C.stamp(kickoff), {"fixture_id": str(fid), "kickoff_utc": C.stamp(kickoff).isoformat()}
    day, out = C.sydney_day(ko), {}
    midnight, first = C.midnight(day), C.opens(day) + C.TARGET
    for name, at in (("midnight", midnight), ("naming", first)):
        if at >= ko:
            continue
        got, _ = K.answer(_ROOT, fixture, at, _SET)
        out[name] = None if got is None else (got["grid"], got["quoted"], got["age_minutes"])
        last = K.received(_ROOT, fid, at)
        if got is None and last and at - last <= C.PRICE_AGE:
            old, _ = K.answer(_ROOT, fixture, min(at, last + timedelta(minutes=1)), _SET)
            out[name + ", old rule"] = None if old is None else (old["grid"], old["quoted"], old["age_minutes"])
        else:
            out[name + ", old rule"] = out[name]
    return fid, out


def whole_days(args, foot, first="2026-12-06"):
    """Each Sydney day once: one pair chosen at midnight from what the archive held at that moment, by the old and the repaired rule.

    The archive refreshed prices for other engines, not for V67, so the number of days with a pick is a lower bound."""
    walk = Y.Football(args.root, args.work, name="features_midnight", cutoff=lambda r: C.midnight(C.sydney_day(C.stamp(r[1]))).timestamp())
    rates = Y.kept(args.work / "forecast_midnight.pkl", walk.forecast)
    settings = {"shape": Y.SHAPE, "scores_share": Y.RULES["scores_share"], "margin_method": Y.RULES["margin_method"]}
    names = {p.name for p in (Path(args.root) / "v47_pro_five" / "odds").iterdir()}
    todo = [(r[2], r[1]) for r in walk.rows if str(r[2]) in names and C.sydney_day(C.stamp(r[1])) >= first]

    def make():
        with Pool(max(os.cpu_count() or 1, 1), _start, (args.root, settings)) as pool:
            return dict(pool.imap_unordered(_at, todo, 10))
    found = Y.kept(args.work / "whole_days.pkl", make, Y.MARKET)
    out = {"from": first, "football_cutoff": "midnight Sydney of the match day", "moments": {}}
    for moment in ("midnight", "naming"):
        rules = {}
        for rule, key in (("repaired: every price at the cutoff", moment), ("before: each price at its own receipt", moment + ", old rule")):
            days, picked, locked, hits, said, pool_ = [], 0, 0, 0, 0., []
            for d in sorted({walk.day[walk.at[f]] for f, _ in todo}):
                rows = [(f, found[f][key], walk.at[f]) for f, _ in todo if walk.day[walk.at[f]] == d and found[f].get(key) and np.isfinite(rates[walk.at[f], 0]) and walk.seen[walk.at[f]] >= C.KNOWN_MATCHES]
                days.append(d)
                grids_, gaps, use = [], [], []
                for f, (g, quoted, age), i in rows:
                    own = Y.grids(rates[i][None])[0]
                    gap = X.disagreement(own, g)
                    if gap <= C.MAX_GAP:
                        grids_.append(X.combine(own, g, quoted, W)[0])
                        gaps.append((1 - .12*min(age/360, 1))*(1 - gap))
                        use.append((f, i))
                pool_.append(len(use))
                if len(use) < C.LEAST_MATCHES:
                    continue
                pairs, _ = X.best_pairs(grids_, [walk.rows[i][3:5] for _, i in use], gaps, C.LEAST)
                if not pairs:
                    continue
                picked += 1
                _, _, i, j = pairs[0]
                # The lock is at midnight either way and takes only prices that count then.
                then = [found[use[k][0]].get("midnight") for k in (i, j)]
                if not all(then):
                    continue
                q = [X.combine(Y.grids(rates[use[k][1]][None])[0], g, quoted, W)[0] for k, (g, quoted, _) in zip((i, j), then)]
                lines = X.five(*q, "B")
                if lines is None or sum(r[0] for r in lines) < C.LEAST:
                    continue
                locked += 1
                said += sum(r[0] for r in lines)
                real = [X.text(tuple(int(min(x, 10)) for x in walk.goals[use[k][1]])) for k in (i, j)]
                hits += real in X.D.text(lines)
            rules[rule] = {"days": len(days), "days_with_a_pair": picked, "pairs_that_could_lock": locked, "lock_rate_of_pairs": round(locked/picked, 4) if picked else None, "hits": hits, "said": round(said/locked, 4) if locked else None,
                           "hits_per_day": round(hits/len(days), 4), "hits_per_lock": round(hits/locked, 4) if locked else None, "matches_to_choose_from": {"middle": float(np.median(pool_)), "most": int(max(pool_))}}
        out["moments"][moment] = rules
    return out


# ------------------------------------------------------------------ everything

def main(args):
    say = lambda *x: print(datetime.now().strftime("%H:%M:%S"), *x, flush=True)                          # noqa: E731
    foot, rates, found = T.prepared(args)
    out = {"made": datetime.now(timezone.utc).isoformat(timespec="seconds"), "kind": "reconstructed replay of finished matches, not prospective evidence", "last_kickoff": C.stamp(foot.all[-1][1]).isoformat()}

    def step(name, make):
        out[name] = make()
        say(name)
        (Y.HERE / "repair.json").write_text(json.dumps(out, indent=1, default=str) + "\n", encoding="utf-8")
    keep = {}

    def first():
        got, keep["old"] = before_after(args, foot, rates, found)
        return got
    step("before_and_after", first)
    step("engines", lambda: engines(args, foot, rates, keep["old"]))
    both = Y.Both(foot, rates, found, "last")
    q, more = both.mixed(W), quality(args, both)
    fine = np.array([more.get(i) is not None for i in both.ids])
    say("prices again", int(fine.sum()), "of", len(fine))
    if not fine.all():
        both = Y.Both(foot, rates, {i: found[i] for i, ok in zip(both.ids, fine) if ok}, "last")
        q = both.mixed(W)
    out["matches_with_prices"] = {"matches": len(both.ids), "days": len(set(both.day))}
    step("weights", lambda: weight_ladder(both))
    step("adaptive_weight", lambda: adaptive(foot, both, more))
    step("pairs", lambda: pair_methods(args, both, more, q))
    step("lines", lambda: lines_study(both, more, q))
    step("bias", lambda: bias_tables(foot, rates, both, q, more))
    use = np.isfinite(rates[:, 0]) & foot.ok & (foot.t >= Y.MONTHS[0])
    step("corrections_football", lambda: corrections(Y.grids(rates[use]), foot.goals[use], foot.day[use], foot.t[use], foot.known[use], list(zip(Y.MONTHS, [*Y.MONTHS[1:], 1e12]))))
    weeks = [(a, a + 7*86400) for a in np.arange(both.t[0], both.t[-1] + 1, 7*86400)]
    step("corrections_combined", lambda: corrections(q, both.goals, both.day, both.t, both.known, weeks, least=600))
    step("new_facts", lambda: new_facts(args, foot, rates, set(both.ids)))
    step("whole_days", lambda: whole_days(args, foot))


    fit = out["adaptive_weight"]["ways"]["all signals"]["fitted_on_all"]
    body = {"version": V.VERSION, "made": out["made"], "used": False, "note": "Private trials only. The engine reads none of this for a forecast, a naming or a lock.", "from": "research/v67/repair.py", "last_kickoff": out["last_kickoff"], "matches": len(both.ids),
            "weight": fit, "leagues": out["adaptive_weight"]["leagues"], "exponent": out["pairs"]["exponent"]["fitted_on_all"], "list_lasts": out["pairs"]["survival"]["a_list_still_counts"]}
    (args.work / "trials.json").write_text(json.dumps(C.seal(body), indent=1, sort_keys=True) + "\n", encoding="utf-8")
    say("candidate", args.work / "trials.json")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("root", type=Path)
    p.add_argument("work", type=Path)
    main(p.parse_args())
