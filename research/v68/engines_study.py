"""What the three engines are worth together on finished matches. Offline: stored files only, no provider, no engine changed.

    python research/v68/engines_study.py data WORK_DIRECTORY         results.json, and weights.json as a candidate in the work folder

The rules are in ``protocol.json`` and were written first. The replay itself (which fact was known when) is V67's corrected one:
``research/v67/replay.py``. Every forecast is frozen one hour before its own kickoff.
"""
import argparse
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from itertools import combinations
import json
import math
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent / "v67")]
import replay as Y                                                                 # noqa: E402
import study as T                                                                  # noqa: E402
import v62_prices                                                                  # noqa: E402
import v67_config as C67                                                           # noqa: E402
import v67_market as K                                                             # noqa: E402
import v67_math as X                                                               # noqa: E402
import v68_config as C                                                             # noqa: E402
import v68_consensus as N                                                          # noqa: E402
import v68_math as M                                                               # noqa: E402
from v66_scoreboard import wilson                                                  # noqa: E402

RULES = json.loads((HERE / "protocol.json").read_text(encoding="utf-8"))
PRIOR = np.array([RULES["weights"]["prior"][k] for k in C.ENGINES])
STRENGTH, LEAST = RULES["weights"]["prior_strength_in_matches"], RULES["weights"]["least_training_matches"]
STRENGTHS = RULES["amendment"]["prior_strengths_compared"]


# ------------------------------------------------------------------ the matches

class Matches:
    """The same matches for every engine: goals, day, teams, when each result was known, and one grid of each engine."""


def gathered(args):
    foot, rates, found = T.prepared(args)

    def engines():
        import v65_train
        m, _, _ = v65_train.components(args.root, log=print)
        return [(int(r["id"]), r["kickoff"], tuple(map(int, r["score"])), a, b, c) for r, a, b, c in zip(m.rows, m.grids["v63"], m.grids["v64"], m.grids["market"])]
    marks = [Y.data_mark(args.root), Y.data_mark(args.root, "prices")]
    rows = Y.kept(args.work / "engines.pkl", engines, ("v65_train.py", "v64_train.py", "v64_model.py", "v64_data.py", "v65_model.py", "v62_prices.py"), data=marks)
    settings = {"shape": Y.SHAPE, "scores_share": Y.RULES["scores_share"], "margin_method": Y.RULES["margin_method"]}

    def priced():
        out = {}
        for fid, kickoff, *_ in rows:
            at, fixture = kickoff - timedelta(hours=1), {"fixture_id": str(fid), "kickoff_utc": kickoff.isoformat()}
            got, _ = K.answer(args.root, fixture, at, settings)
            if got:
                ev = v62_prices.evaluate(K.quotes(args.root, str(fid)), cutoff=at, kickoff=kickoff, fixture_id=str(fid))
                out[fid] = got["grid"], got["quoted"], v62_prices.consensus(ev)["probs"], len(got["lists"])
        return out
    own = Y.kept(args.work / "engines_prices_68.pkl", priced, Y.MARKET, data=marks)
    keep = [r for r in rows if r[0] in own and r[0] in foot.at and np.isfinite(rates[foot.at[r[0]], 0])]
    at = np.array([foot.at[r[0]] for r in keep])
    m = Matches()
    m.ids, m.goals = [r[0] for r in keep], np.array([r[2] for r in keep], dtype=float)
    m.day, m.known, m.t = np.array([C.sydney_day(r[1]) for r in keep]), foot.known[at], foot.t[at]
    m.teams, m.league, m.books, m.seen = [foot.rows[i][3:5] for i in at], [foot.rows[i][7] for i in at], np.array([own[r[0]][3] for r in keep]), foot.seen[at]
    order = np.lexsort((m.ids, m.t))
    v63, v64, prices = (np.array([X.grid(r[k]) for r in keep]) for k in (3, 4, 5))
    market, quoted = (np.array([own[r[0]][k] for r in keep]) for k in (0, 1))
    football, v66 = Y.grids(rates[at]), Y.grids(foot.old[at][:, :2], poisson=True)
    books = []
    for g, r in zip(v66, keep):
        fair, q = {s: p for s, p in own[r[0]][2].items() if max(s) < 10}, g.copy()
        mass, total = sum(g[s] for s in fair), sum(fair.values())
        for s, p in fair.items():
            q[s] = .1*g[s] + .9*mass*p/total
        books.append(X.grid(q))
    m.q = {"V65": .65*v63 + .35*v64, "V66": v66, "V67": Y.combined(football, market, quoted, .9), "V63": v63, "V64": v64, "V66 + Bookmakers": np.array(books), "Bookmakers alone": market, "Football alone": football,
           "0.4 V63 + 0.6 V64": .4*v63 + .6*v64, "exact-score prices": prices}
    for name in ("goals", "day", "known", "t", "books", "seen"):
        setattr(m, name, getattr(m, name)[order])
    m.ids, m.teams, m.league = ([some[i] for i in order] for some in (m.ids, m.teams, m.league))
    m.q = {k: q[order] for k, q in m.q.items()}
    m.at = np.minimum(m.goals, 10).astype(int)
    m.p = {k: q[np.arange(len(q)), m.at[:, 0], m.at[:, 1]] for k, q in m.q.items()}
    longer = Y.Both(foot, rates, found, "last")
    return m, longer, foot


# ------------------------------------------------------------------ the weights

def fit(p, prior=PRIOR, strength=STRENGTH, steps=4000):
    """Shares that maximise the likelihood of a linear pool with a Dirichlet prior. ``p``: (matches, engines), each real score's chance."""
    w, n = np.asarray(prior, dtype=float).copy(), len(p)
    if n == 0:
        return w
    for _ in range(steps):
        r = p*w
        new = ((r/r.sum(1, keepdims=True)).sum(0) + strength*prior)/(n + strength)
        if np.abs(new - w).max() < 1e-10:
            return new
        w = new
    return w


def walked(m, make):
    """[weights of every match], fitted for each day on what was known before its midnight. A day without enough training keeps the prior."""
    out, tested = np.tile(PRIOR, (len(m.day), 1)), np.zeros(len(m.day), dtype=bool)
    for d in sorted(set(m.day)):
        past, held = m.known < C.midnight(d).timestamp(), m.day == d
        if past.sum() >= LEAST:
            out[held], tested = make(past, held), tested | held
    return out, tested


def nested(m, p):
    """(weights of every match, strength of the prior on each day, strength for all days). A day's strength did best on earlier tested days."""
    every = {s: walked(m, lambda past, held, s=s: fit(p[past], strength=s, steps=20000)) for s in STRENGTHS}
    tested = every[STRENGTH][1]
    loss = {s: -np.log((p*w).sum(1)) for s, (w, _) in every.items()}
    out, used, days = every[STRENGTH][0].copy(), {}, sorted(set(m.day[tested]))
    for n, d in enumerate(days):
        past, held = tested & (m.known < C.midnight(d).timestamp()), m.day == d
        used[d] = min(STRENGTHS, key=lambda s: loss[s][past].mean()) if n >= 2 else STRENGTH
        out[held] = every[used[d]][0][held]
    return out, used, min(STRENGTHS, key=lambda s: loss[s][tested].mean()), {str(s): round(float(x[tested].mean()), 5) for s, x in loss.items()}


def chances(m):
    return np.column_stack([m.p[k] for k in C.ENGINES])


def pooled(m, w):
    return sum(w[:, i, None, None]*m.q[k] for i, k in enumerate(C.ENGINES))


def groups(m):
    gap = np.array([X.disagreement(a, b) for a, b in zip(m.q["V65"], m.q["V67"])])
    return np.column_stack([m.books < 5, gap > .03, m.seen < 30]).astype(int)@np.array([1, 2, 4])


def gain(new, old, days, ideas=1):
    return Y.spread(np.log(np.maximum(new, 1e-12)) - np.log(np.maximum(old, 1e-12)), days, .05/ideas, 8000)


# ------------------------------------------------------------------ doubles

def separate(m, ids):
    """All matches of a day paired one after the other by kickoff: no match counts twice."""
    out = []
    for d in sorted(set(m.day[ids])):
        here = [i for i in ids if m.day[i] == d]
        out += [(i, j) for i, j in zip(here[::2], here[1::2]) if len({*m.teams[i], *m.teams[j]}) == 4]
    return out


def best(m, q, ids, most, worth=None):
    """The ``most`` best pairs of every day without a common match, by coverage (times ``worth``)."""
    out = []
    for d in sorted(set(m.day[ids])):
        here = [i for i in ids if m.day[i] == d]
        if len(here) < 4:
            continue
        pairs, _ = M.best_pairs([q[i] for i in here], [m.teams[i] for i in here], None if worth is None else [worth[i] for i in here])
        taken, n = set(), 0
        for _, _, i, j in pairs:
            teams = {*m.teams[here[i]], *m.teams[here[j]]}
            if n < most and not teams & taken:
                taken, n = taken | teams, n + 1
                out.append(tuple(sorted((here[i], here[j]), key=lambda x: (m.t[x], m.ids[x]))))
    return out


def tally(hits, stated):
    n, h = len(hits), int(sum(hits))
    return {"doubles": n, "hits": h, "rate": round(h/n, 4) if n else None, "range": wilson(h, n) if n else None, "expected": round(float(sum(stated)), 2)}


def paired(new, old):
    """Hits gained and lost on the same doubles and the exact two-sided test of the difference."""
    a, b = sum(x and not y for x, y in zip(new, old)), sum(y and not x for x, y in zip(new, old))
    p = min(1., 2*sum(math.comb(a + b, i) for i in range(min(a, b) + 1))/2**(a + b)) if a + b else 1.
    return {"gained": a, "lost": b, "p": round(p, 4)}


def real(m, i):
    return tuple(int(x) for x in m.at[i])


def lines_of(m, q, i, j, name="A", keep=.95, extra=None):
    views = [(m.q[k][i], m.q[k][j]) for k in C.ENGINES]
    return M.write(q[i], q[j], name, keep=keep, prices=(m.q["exact-score prices"][i], m.q["exact-score prices"][j]), views=views, football=(m.q["Football alone"][i], m.q["Football alone"][j]))


def played(m, q, pairs, name="A", keep=.95):
    """(hit or not, stated coverage) of every double under one way of writing the lines."""
    out = []
    for i, j in pairs:
        rows = lines_of(m, q, i, j, name, keep)
        out.append(((real(m, i), real(m, j)) in {r[1:] for r in rows}, sum(r[0] for r in rows)) if rows else (False, 0.))
    return [h for h, _ in out], [c for _, c in out]


def ways(m, q, pairs):
    base, stated = played(m, q, pairs)
    out = {"A": {**tally(base, stated), "what": M.STRATEGIES["A"]}}
    tried = [(n, .95) for n in M.STRATEGIES if n != "A"] + [("B", k) for k in M.RETENTION if k != .95]
    for name, keep in tried:
        hits, cover = played(m, q, pairs, name, keep)
        test = paired(hits, base)
        out[name if keep == .95 else f"B at {100*keep:g}%"] = {**tally(hits, cover), **test, "corrected_p": round(min(1., test["p"]*len(tried)), 4), "coverage_given_up": round((sum(stated) - sum(cover))/max(len(pairs), 1), 6),
                                                                "changed": sum(abs(a - b) > 1e-12 for a, b in zip(cover, stated)), "what": M.STRATEGIES[name]}
    return out


def agreement(m, q, pairs):
    """Hits by the number of lines that all three engines have in their own five for the same two matches."""
    table, near = defaultdict(list), defaultdict(list)
    for i, j in pairs:
        own = [{r[1:] for r in (M.write(m.q[k][i], m.q[k][j]) or [])} for k in C.ENGINES]
        rows = M.write(q[i], q[j])
        if not rows:
            continue
        hit, cover = (real(m, i), real(m, j)) in {r[1:] for r in rows}, sum(r[0] for r in rows)
        table[len(own[0] & own[1] & own[2])].append((hit, cover))
        near[len(own[0] & own[2])].append((hit, cover))
    show = lambda t: {str(k): tally([h for h, _ in v], [c for _, c in v]) for k, v in sorted(t.items())}                      # noqa: E731
    return {"lines_shared_by_all_three": show(table), "lines_shared_by_V65_and_V67": show(near)}


def ranks(m, q, pairs):
    bands = {"1 to 5": 0, "6 to 10": 0, "11 to 20": 0, "21 to 50": 0, "later": 0}
    one, none, both = 0, 0, 0
    for i, j in pairs:
        n = X.joint_rank(q[i], q[j], real(m, i), real(m, j))[0]
        bands["1 to 5" if n <= 5 else "6 to 10" if n <= 10 else "11 to 20" if n <= 20 else "21 to 50" if n <= 50 else "later"] += 1
        rows = M.write(q[i], q[j])
        if n > 5 and rows:
            on = (real(m, i) in {r[1] for r in rows}) + (real(m, j) in {r[2] for r in rows})
            both, one, none = both + (on == 2), one + (on == 1), none + (on == 0)
    return {"rank_of_the_real_pair": bands, "misses": {"both scores on different lines": both, "one score on a line": one, "neither score on a line": none}}


# ------------------------------------------------------------------ the study

def main(args):
    say = lambda *x: print(datetime.now().strftime("%H:%M:%S"), *x, flush=True)                                              # noqa: E731
    m, longer, foot = gathered(args)
    n, p = len(m.ids), chances(m)
    out = {"made": datetime.now(timezone.utc).isoformat(timespec="seconds"), "kind": RULES["kind"], "matches": n, "days": len(set(m.day)), "from": min(m.day), "to": max(m.day)}
    say(n, "matches,", out["days"], "days")
    # 1. weights
    w, tested = walked(m, lambda past, held: fit(p[past]))
    second, strengths, strength, by_strength = nested(m, p)
    codes = groups(m)

    def by_group(past, held):
        base = fit(p[past])
        return np.array([fit(p[past & (codes == c)], base, 300) for c in codes[held]])
    each, _ = walked(m, by_group)
    prior = np.tile(PRIOR, (n, 1))
    q = {"V68": pooled(m, second), "V68 with the first prior": pooled(m, w), "V68 by condition": pooled(m, each), "the prior": pooled(m, prior), "equal weights": pooled(m, np.full((n, 3), 1/3)), **m.q}
    real_p = {k: g[np.arange(n), m.at[:, 0], m.at[:, 1]] for k, g in q.items()}
    use, days = np.flatnonzero(tested), m.day[tested]
    table = {}
    for k in q:
        got = Y.measure(q[k][use], m.goals[use])
        table[k] = {**got, "gain_on_v65": gain(real_p[k][use], real_p["V65"][use], days), "gain_on_v67": gain(real_p[k][use], real_p["V67"][use], days)}
    out["tested"] = {"matches": len(use), "days": len(set(days)), "from": min(days), "to": max(days)}
    out["engines"] = table
    out["weights"] = {"walk_forward": {d: [round(float(x), 4) for x in second[np.flatnonzero(m.day == d)[0]]] for d in sorted(set(days))}, "gain_on_the_prior": gain(real_p["V68"][use], real_p["the prior"][use], days), "first_prior_gain_on_the_prior": gain(real_p["V68 with the first prior"][use], real_p["the prior"][use], days),
                      "by_condition_gain_on_fitted": gain(real_p["V68 by condition"][use], real_p["V68 with the first prior"][use], days), "strength_of_each_day": strengths, "log_loss_by_strength": by_strength, "strength": strength,
                      "all_matches": dict(zip(C.ENGINES, (round(float(x), 6) for x in fit(p, strength=strength, steps=40000)))), "all_matches_with_the_first_prior": dict(zip(C.ENGINES, (round(float(x), 6) for x in fit(p))))}
    draws, rng, some = [], np.random.default_rng(68), sorted(set(m.day))
    for _ in range(200):
        pick = np.concatenate([np.flatnonzero(m.day == d) for d in rng.choice(some, len(some))])
        draws.append(fit(p[pick], strength=strength, steps=3000))
    out["weights"]["range_when_days_are_drawn_again"] = {k: [round(float(x), 3) for x in np.quantile(np.array(draws)[:, i], (.025, .975))] for i, k in enumerate(C.ENGINES)}
    loss = {k: -np.log(m.p[k]) for k in C.ENGINES}
    out["related"] = {"score_errors": N.related(loss), "after_taking_out_the_common_difficulty": N.related({k: loss[k] + np.log(m.p["Bookmakers alone"]) for k in C.ENGINES})}
    say("weights", out["weights"]["all_matches"], out["weights"]["gain_on_the_prior"])
    fitted_wins = out["weights"]["gain_on_the_prior"]["mean"] >= 0
    chosen = "V68" if fitted_wins else "the prior"
    out["weights"]["chosen"] = chosen
    # 2. doubles
    apart, everywhere = separate(m, use), separate(m, np.arange(n))
    out["separate_doubles"] = {k: {**tally(*played(m, g, apart)), "protected": tally(*played(m, g, apart, "B"))} for k, g in q.items()}
    base = played(m, q["V65"], apart, "B")[0]
    for k, g in q.items():
        out["separate_doubles"][k]["protected_against_v65"] = paired(played(m, g, apart, "B")[0], base)
    out["best_pairs"] = {}
    for k, g in q.items():
        one, five = best(m, g, use, 1), best(m, g, use, 5)
        out["best_pairs"][k] = {"the_days_pair": tally(*played(m, g, one, "B")), "five_pairs_a_day": tally(*played(m, g, five, "B"))}
    say("doubles")
    g = q[chosen]
    out["lines"] = {"separate_doubles": ways(m, g, apart), "five_best_pairs_a_day": ways(m, g, best(m, g, use, 5))}
    out["agreement"] = {"separate_doubles": agreement(m, g, apart), "five_best_pairs_a_day": agreement(m, g, best(m, g, use, 5))}
    out["ranks"] = ranks(m, g, apart)
    say("lines and agreement")
    # 3. the longer history, where V65 cannot be rebuilt
    b = longer
    B = Matches()
    B.ids, B.goals, B.day, B.known, B.t, B.teams = b.ids, b.goals, b.day, b.known, b.t, [r[3:5] for r in b.rows]
    B.at = np.minimum(B.goals, 10).astype(int)
    v67 = b.mixed(.9)
    B.q = {"V65": v67, "V66": b.F, "V67": v67, "exact-score prices": b.parts["shin", "scores"], "Football alone": b.F}
    ids = np.arange(len(B.ids))
    long_ = separate(B, ids)
    out["longer"] = {"note": "V67's grid, because V65 cannot be rebuilt before 13 December. E, G and I need three engines and are left out", "matches": len(ids), "days": len(set(B.day)),
                     "lines": {k: v for k, v in ways(B, v67, long_).items() if k not in ("E", "G", "I")}, "the_days_pair": tally(*played(B, v67, best(B, v67, ids, 1), "B")), "five_pairs_a_day": tally(*played(B, v67, best(B, v67, ids, 5), "B")), "ranks": ranks(B, v67, long_)}
    out["pool_size"] = pool_size(B, v67)
    out["evidence_discounts"] = discounts(args, foot, longer, v67)
    out["share_of_V66"] = share_of_v66(B, foot, v67)
    out["time_of_the_lock"] = lead(args, foot, v67, longer)
    (HERE / "results.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    weights = {k: v for k, v in (out["weights"]["all_matches"] if fitted_wins else RULES["weights"]["prior"]).items()}
    short = 1 - sum(weights.values())
    weights["V67"] = round(weights["V67"] + short, 6)
    body = {"version": "v68-weights-1", "weights": weights, "prior": RULES["weights"]["prior"], "prior_strength": strength, "chosen": chosen, "matches": n, "through_day": max(m.day), "from_day": min(m.day), "training_cutoff": C.stamp(float(m.known.max())).isoformat(),
            "kind": "replay of finished matches, not prospective", "gain_on_the_prior": out["weights"]["gain_on_the_prior"], "conditions": {"used": False, "gain": out["weights"]["by_condition_gain_on_fitted"]}, "from": "research/v68/engines_study.py"}
    (args.work / "weights.json").write_text(json.dumps(C.seal(body), indent=1, sort_keys=True) + "\n", encoding="utf-8")
    say("done", body["weights"])


def discounts(args, foot, both, q):
    """Do forecasts with less evidence come in less often than they say? That is what a ranking discount assumes.

    V65 and V67 take 10% off a match without an injury list, up to 12% for older prices and the whole disagreement of the engines.
    For each group: how often the real score stood among the five likeliest, against the chance the grid had given that."""
    import v51_sources as S51
    n, at = len(q), np.minimum(both.goals, 10).astype(int)
    p = q[np.arange(n), at[:, 0], at[:, 1]]
    top = -np.sort(-np.where(X.EXACT, q, 0).reshape(n, -1), 1)[:, :5]
    said, seen = top.sum(1), p >= top[:, 4] - 1e-15
    surprise = -np.log(np.maximum(p, 1e-12)) + (q*np.log(np.maximum(q, 1e-300))).sum((1, 2))
    age, gap = np.array([both_found(foot, args)[i]["last"]["age"] for i in both.ids]), np.array([X.disagreement(a, b) for a, b in zip(both.F, both.M)])

    def absences(i, row):
        cut = C.stamp(row[1]) - timedelta(hours=1)
        rec = S51.latest_part(args.root, str(i), "injuries", cut)
        return S51.injury_status(rec, S51.league_coverage(args.root, row[7], cut) if rec else None) in ("reported", "none_reported")
    known = np.array([absences(i, r) for i, r in zip(both.ids, both.rows)])
    late = both.day >= "2026-12-10"                       # absence answers are kept since then
    groups = {"injury list known": known & late, "no injury list": ~known & late, "prices under 1 hour old": age < 60, "prices 1 to 3 hours old": (age >= 60) & (age < 180), "prices 3 to 6 hours old": age >= 180,
              "3 or 4 bookmakers": both.books < 5, "5 to 7 bookmakers": (both.books >= 5) & (both.books < 8), "8 bookmakers or more": both.books >= 8,
              "football and prices within 3 points": gap < .03, "3 to 10 points apart": (gap >= .03) & (gap < .1), "10 to 25 points apart": gap >= .1}
    out = {}
    for name, some in groups.items():
        e = float(said[some].sum())
        out[name] = {"matches": int(some.sum()), "said": round(e/some.sum(), 4), "seen": round(float(seen[some].mean()), 4), "seen_against_said": round(float(seen[some].sum())/e, 3), "margin": round(1.96*math.sqrt(float((said[some]*(1 - said[some])).sum()))/e, 3),
                     "extra_surprise": round(float(surprise[some].mean()), 4)}
    return out


def both_found(foot, args, _kept={}):
    if "x" not in _kept:
        _kept["x"] = T.prepared(args)[2]
    return _kept["x"]


def share_of_v66(m, foot, v67, shares=(.02, .05, .1, .2, .3)):
    """What each share of the football-only engine does beside V67, on the longer history that nobody fitted it on."""
    v66 = Y.grids(foot.old[[foot.at[i] for i in m.ids]][:, :2], poisson=True)
    k = np.arange(len(v67))
    a, b = (q[k, m.at[:, 0], m.at[:, 1]] for q in (v66, v67))
    return {str(s): gain(s*a + (1 - s)*b, b, m.day) for s in shares}


def lead(args, foot, v67, last):
    """The same matches six hours before kickoff and one hour before, with V67's forecast: what waiting is worth."""
    _, rates, found = T.prepared(args)
    early = Y.Both(foot, rates, found, "6 h")
    place = {i: n for n, i in enumerate(last.ids)}
    keep = [n for n, i in enumerate(early.ids) if i in place]
    k, q = np.array([place[early.ids[n]] for n in keep]), early.mixed(.9)[keep]
    at, day = np.minimum(last.goals[k], 10).astype(int), last.day[k]
    n = np.arange(len(k))
    return {"matches": len(k), "days": len(set(day)), "gain_of_the_last_hour_on_six_hours": gain(v67[k][n, at[:, 0], at[:, 1]], q[n, at[:, 0], at[:, 1]], day)}


def pool_size(m, q, sizes=(4, 8, 14, 24, 48)):
    """What a shortlist costs: the stated chance and the hits of the day's best pair when only so many matches are looked at."""
    out, rng = {}, np.random.default_rng(68)
    for size in sizes:
        hits, stated = [], []
        for d in sorted(set(m.day)):
            here = np.flatnonzero(m.day == d)
            if len(here) < 48:
                continue
            for _ in range(20):
                some = np.sort(rng.choice(here, min(size, len(here)), replace=False))
                h, c = played(m, q, best(m, q, some, 1), "B")
                hits += h
                stated += c
        out[str(size)] = {"draws": len(hits), "stated": round(float(np.mean(stated)), 4) if stated else None, "hit_rate": round(float(np.mean(hits)), 4) if hits else None}
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("root", type=Path)
    p.add_argument("work", type=Path)
    main(p.parse_args())


__all__ = ["C67", "combinations"]
