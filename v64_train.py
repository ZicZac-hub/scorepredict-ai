"""V64's own training and testing. Offline: reads stored files, asks no provider, imports nothing into V63.

    python v64_train.py --settings            choose the team-strength settings again (about ten minutes)
    python v64_train.py --study               every test of research/v64/protocol.json, REPORT.md and results.json
    python v64_train.py --fit                 new weights from all settled matches, as a candidate file

The rules, periods and measures were written down in ``research/v64/protocol.json`` before the final period
was scored. A setting is only ever chosen on days before those it is judged on. The two matches of the
27 December case are left out everywhere. ``--fit`` writes ``data/v64/candidates/<day>.json``; the worker
uses ``data/v64/weights.json`` only, so new weights take effect by a reviewed commit and never by themselves.
"""
import argparse
from collections import Counter, defaultdict, deque
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import gammaln

import v47_archive as archive
import v47_pro_five as V
import v51_research as research
import v51_sources as S
import v53_market as lists_of
import v62_prices as prices
import v62_shadow as shadow
import v63_inputs as gate
import v64_config as config
import v64_data as data
import v64_model as M

HERE = Path(__file__).resolve().parent
PROTOCOL = HERE / "research" / "v64" / "protocol.json"
RULES = json.loads(PROTOCOL.read_text(encoding="utf-8"))
SKIP = set(RULES["excluded_everywhere"])
PERIODS = RULES["periods"]
NAMES = ("scores", "market", "strength")
LEADS = (120, 60, 30)
FIRST = {"team_var": .05, "league_var": .1, "fade": 8e-5, "link": .85, "xg_share": .85, "shot_share": .7, "goals_per_shot": .31}
SEARCH = {"link": (0., .3, .5, .7, .85), "team_var": (.03, .05, .08, .12), "fade": (4e-5, 8e-5, 1.5e-4, 2.5e-4), "league_var": (.02, .05, .1)}
RIDGE = 3.                               # matches' worth of pull towards equal shares of the three sources
PUBLIC = timedelta(days=data.PUBLIC_AFTER)       # for a result without a stored receipt
DRAWS, SEED = 4000, 20261227
CELLS = M.G - 1


def _day(text, end=False):
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc).timestamp()/86400 + end


def spread(gain, days, level=.05):
    """Mean gain per match and its range, resampling whole days: matches of one day share conditions."""
    gain = np.asarray(gain, dtype=float)
    _, at = np.unique(days, return_inverse=True)
    if at.size == 0 or at.max() < 1:
        return None
    total, size = np.bincount(at, gain), np.bincount(at)
    pick = np.random.default_rng(SEED).integers(0, len(size), (DRAWS, len(size)))
    means = total[pick].sum(1)/size[pick].sum(1)
    return {"matches": int(size.sum()), "days": len(size), "gain": round(float(gain.mean()), 5),
            "low": round(float(np.quantile(means, level/2)), 5), "high": round(float(np.quantile(means, 1 - level/2)), 5)}


# ------------------------------------------------------------------ the long history: strengths, goal models, features

def replay(matches, settings, until=None):
    """What ``Strength`` expected before every match of the history, in order."""
    model, out = M.Strength(settings), np.zeros((len(matches), 6))
    for i, m in enumerate(matches):
        if until is not None and m[1] > until:
            break
        out[i] = model.rates(m[2], m[3], m[6], m[1])
        model.learn(m)
    return out


class History:
    def __init__(self, root):
        self.matches = [m for m in data.history(root) if m[0] not in SKIP]
        self.time = np.array([m[1] for m in self.matches])
        self.goals = np.array([[min(m[4], CELLS), min(m[5], CELLS)] for m in self.matches])
        self.league = np.array([m[6] for m in self.matches])
        count, seen = Counter(), []
        for m in self.matches:
            seen.append(min(count[m[2]], count[m[3]]))
            if m[7] and m[7][0] is not None and m[7][1] is not None:
                count.update((m[2], m[3]))
        self.measured = np.array(seen)              # earlier matches with measured xG, of the team with fewer

    def period(self, name, expected):
        a, b = PERIODS[name]
        return ((self.time >= _day(a)) & (self.time < _day(b, True)) & (self.league != M.FRIENDLY)
                & (expected[:, 4] >= M.KNOWN_MATCHES) & (expected[:, 5] >= M.KNOWN_MATCHES))


def _count_loss(rate, goals, size=40.):
    return gammaln(goals + size) - gammaln(size) - gammaln(goals + 1) + size*np.log(size/(size + rate)) + goals*np.log(rate/(size + rate))


def _rate_score(h, settings, period, enough=0):
    e = replay(h.matches, settings, _day(PERIODS[period][1], True))
    m = h.period(period, e) & (h.measured >= enough)
    return float(sum(_count_loss(np.exp(e[m, 2*i] + e[m, 2*i+1]/2), h.goals[m, i]) for i in (0, 1)).mean())


def choose_settings(h, log=print):
    """One setting after another on 2025-26, then the shares of measured xG and shots on later months."""
    now, best = dict(FIRST), None
    for _ in range(3):
        before = dict(now)
        for name, values in SEARCH.items():
            got = [_rate_score(h, {**now, name: v}, "team_strength_settings") for v in values]
            if best is None or max(got) > best:
                best, now = max(got), {**now, name: values[int(np.argmax(got))]}
            log(name, dict(zip(values, np.round(got, 5))))
        if now == before:
            break
    for name, values in (("xg_share", (0., .3, .5, .7, .85, 1.)), ("shot_share", (0., .3, .5, .7))):
        got = [_rate_score(h, {**now, name: v}, "xg_and_shot_share", 5) for v in values]
        now = {**now, name: values[int(np.argmax(got))]}
        log(name, dict(zip(values, np.round(got, 5))))
    return now


def _picked(q, goals):
    return np.log(np.maximum(q[np.arange(len(goals)), goals[:, 0], goals[:, 1]], 1e-12))


def _side_by_side(a, b):
    return a[:, :, None]*b[:, None, :]


GOAL_MODELS = {
    "Poisson": ((), lambda lh, la, v, p: _side_by_side(M.poisson(lh), M.poisson(la))),
    "Dixon-Coles": ((-.04,), lambda lh, la, v, p: M.dixon_coles(_side_by_side(M.poisson(lh), M.poisson(la)), lh, la, p[0])),
    "Bivariate Poisson": ((.05,), lambda lh, la, v, p: M.bivariate_poisson(lh, la, abs(p[0]))),
    "Negative binomial": ((3.5,), lambda lh, la, v, p: _side_by_side(M.negative_binomial(lh, math.exp(p[0])), M.negative_binomial(la, math.exp(p[0])))),
    "Bayesian (uncertain strength)": ((-.5,), lambda lh, la, v, p: _side_by_side(
        M.uncertain_poisson(np.log(lh), v[:, 0]*math.exp(p[0])), M.uncertain_poisson(np.log(la), v[:, 1]*math.exp(p[0])))),
    "Negative binomial with Dixon-Coles": ((3.5, -.04), lambda lh, la, v, p: M.dixon_coles(_side_by_side(
        M.negative_binomial(lh, math.exp(p[0])), M.negative_binomial(la, math.exp(p[0]))), lh, la, p[1])),
}
CHOSEN_MODEL = "Negative binomial with Dixon-Coles"


def goal_models(h, expected):
    """Every goal distribution on the same rates: fitted March to September, judged October to mid December."""
    fit, test = (h.period("goal_shape_and_features_" + x, expected) for x in ("fit", "test"))
    rows, plain, found = [], None, {}
    for name, (start, model) in GOAL_MODELS.items():
        def grids(p, m):
            lh, la = np.exp(p[0] + p[1]*expected[m, 0]), np.exp(p[2] + p[3]*expected[m, 2])
            return model(lh, la, expected[m][:, [1, 3]], p[4:])
        got = minimize(lambda p: -_picked(grids(p, fit), h.goals[fit]).mean(), [.05, .95, .05, .95, *start],
                       method="Powell", options={"maxiter": 30, "xtol": 1e-3, "ftol": 1e-8})
        value = _picked(grids(got.x, test), h.goals[test])
        plain = value if plain is None else plain
        found[name] = got.x.tolist()
        rows.append({"model": name, "log_loss": round(-float(value.mean()), 5), "fitted": np.round(got.x[4:], 4).tolist(),
                     "against_poisson": spread(value - plain, np.floor(h.time[test]))})
    x = found[CHOSEN_MODEL]
    return rows, {"size": round(math.exp(x[4]), 3), "rho": round(x[5], 5)}, [round(v, 5) for v in x[:4]]


FEATURES = {"recent form": (0, 1), "form at home and away": (2, 3), "rest days": (4,), "matches in 14 days": (5,), "head to head": (6,),
            "shots on target": (7, 8), "goalkeeper: goals against shots faced": (9,), "absent regulars in the line-up": (10,),
            "absent goals in the line-up": (11,), "goalkeeper changed": (12,), "back five or more": (13,), "conceding heavily": (14,)}
NEEDS = {7: 0, 8: 0, 9: 0, 10: 1, 11: 1, 12: 1, 13: 1}       # which completeness flag a feature needs


def _cards(root):
    """Starting elevens with formation, and each player's goals and assists, by (fixture, team)."""
    elevens, output = {}, {}
    for folder in S._cache_dirs(root):
        for path in folder.glob("lineup_*.json"):
            for team, x in ((data._json(path) or {}).get("teams") or {}).items():
                if x and len(x.get("ids") or ()) == 11:
                    elevens[path.stem[7:], team] = [str(i) for i in x["ids"]], str(x.get("formation") or "")
        for path in folder.glob("stats_*.json"):
            for team, x in ((data._json(path) or {}).get("players") or {}).items():
                if x:
                    output[path.stem[6:], team] = {str(p[0]): (p[4] or 0) + .7*(p[5] or 0) for p in x if len(p) >= 6}
    return elevens, output


def features(root, matches, settings):
    """Each side's own features before every match, from its earlier matches only (its eleven: of the match itself)."""
    elevens, output = _cards(root)
    model, x, full = M.Strength(settings), np.zeros((len(matches), 15, 2)), np.zeros((len(matches), 2, 2), dtype=bool)
    past, met, used = defaultdict(lambda: deque(maxlen=12)), defaultdict(lambda: deque(maxlen=6)), defaultdict(lambda: deque(maxlen=6))

    def ratio(rows, i, j, pull=4.):
        return math.log((sum(r[i] for r in rows) + pull)/(sum(r[j] for r in rows) + pull)) if rows else 0.
    for n, m in enumerate(matches):
        fid, t, home, away, hg, ag, _, extra = m
        for side, (team, other) in enumerate(((home, away), (away, home))):
            rows, v = list(past[team]), x[n, :, side]
            v[0], v[1] = ratio(rows[-6:], 2, 3), ratio(rows[-6:], 4, 5)
            here = [r for r in rows if r[1] == side]
            v[2], v[3] = ratio(here, 2, 3), ratio(here, 4, 5)
            if rows:
                v[4], v[5] = t - rows[-1][0] < 3.6, sum(t - r[0] < 14 for r in rows) >= 4
            v[6] = ratio(met[team, other], 0, 1)
            shots = [r for r in rows if r[6] is not None]
            if len(shots) >= 4:
                full[n, 0, side] = True
                aimed, faced = (settings["goals_per_shot"]*sum(r[i] for r in shots) for i in (6, 7))
                v[7] = math.log((aimed + 2)/(sum(r[3] for r in shots) + 2))
                v[8] = math.log((faced + 2)/(sum(r[5] for r in shots) + 2))
                v[9] = math.log((sum(r[4] for r in shots) + 4)/(faced + 4))
            eleven, earlier = elevens.get((fid, team)), used[team]
            if eleven and len(earlier) >= 4:
                full[n, 1, side] = True
                starts, scored = Counter(i for ids, _ in earlier for i in ids), Counter()
                for _, match in earlier:
                    scored.update(output.get((match, team), {}))
                v[10] = sum(c/len(earlier) for i, c in starts.items() if i not in eleven[0] and c >= .6*len(earlier))
                v[11] = sum(c for i, c in scored.items() if i not in eleven[0])/(sum(scored.values()) + 3)
                v[12], v[13] = earlier[-1][0][0] != eleven[0][0], eleven[1].startswith("5")
            v[14] = float(np.mean([r[4] >= 3 for r in rows])) if len(rows) >= 6 else 0.
        lh, la = model.learn(m)
        sh, sa = extra[2:4] if extra and extra[2] is not None and extra[3] is not None else (None, None)
        past[home].append((t, 0, hg, lh, ag, la, sh, sa))
        past[away].append((t, 1, ag, la, hg, lh, sa, sh))
        met[home, away].append((hg, lh))
        met[away, home].append((ag, la))
        for team in (home, away):
            if (fid, team) in elevens:
                used[team].append((elevens[fid, team][0], fid))
    return x, full


def _own_and_other(x, columns):
    """The same coefficients for both teams: a side's own value, then its opponent's."""
    c = list(columns)
    return np.concatenate([x[:, c, 0], x[:, c, 1]], 1), np.concatenate([x[:, c, 1], x[:, c, 0]], 1)


def feature_tests(h, expected, x, full):
    """Does a feature improve the goals expected from team strength alone?"""
    fit, test = (h.period("goal_shape_and_features_" + p, expected) for p in ("fit", "test"))
    size, out = 40., []

    def table(m, columns):
        home, away = _own_and_other(x[m], columns)
        one, zero = np.ones((m.sum(), 1)), np.zeros((m.sum(), 1))
        return (np.vstack([np.hstack([one, zero, expected[m][:, [0]], zero, home]), np.hstack([zero, one, zero, expected[m][:, [2]], away])]),
                np.concatenate([h.goals[m, 0], h.goals[m, 1]]).astype(float))

    def solve(z, y):
        b = np.zeros(z.shape[1])
        b[2:4] = 1
        pull = np.r_[np.zeros(4), np.full(len(b) - 4, 20.)] + 1e-9
        for _ in range(12):
            rate = np.exp(np.clip(z@b, -4, 3))
            b = b + np.linalg.solve((z*(rate/(1 + rate/size))[:, None]).T@z + np.diag(pull), z.T@((y - rate)/(1 + rate/size)) - pull*b)
        return b
    for name, columns in FEATURES.items():
        need = full[:, NEEDS[columns[0]]].all(1) if columns[0] in NEEDS else np.ones(len(x), dtype=bool)
        a, b = fit & need, test & need
        (z0, y), (z1, _), (t0, real), (t1, _) = table(a, ()), table(a, columns), table(b, ()), table(b, columns)
        gain = _count_loss(np.exp(t1@solve(z1, y)), real, size) - _count_loss(np.exp(t0@solve(z0, y)), real, size)
        got = spread(gain[:b.sum()] + gain[b.sum():], np.floor(h.time[b]), .05/len(FEATURES))
        out.append({"feature": name, "fitted_on": int(a.sum()), **got, "helps": got["low"] > 0})
    return out


# ------------------------------------------------------------------ priced matches

ACCEPTED, PUBLISHED = "accepted-prices-1", "every-stored-list"      # which price lists training may read


def _books_at(cache, fid, kickoff, lead, live, root, policy=ACCEPTED):
    """(exact-score lists, goal-market books, did the live time limits accept it) ``lead`` minutes before kickoff.

    ``ACCEPTED``: only what ``v62_prices.evaluate`` lets a lock use, and nothing for a match it refuses. The archive of
    finished days holds no receipt times. There the provider's own limit is checked and the third answer is None: not
    judged. ``PUBLISHED``: every list of the last 48 hours, as the studies of 27 and 28 December 2026 read them. Kept
    only to repeat those studies: 332 of V65's 1,275 training matches had prices that every lock refuses."""
    cutoff = kickoff - timedelta(minutes=lead)
    if live is not None:
        judged = prices.evaluate(live, cutoff=cutoff, kickoff=kickoff, fixture_id=fid)
        found = lists_of.snapshots(live, cutoff=cutoff, kickoff=kickoff) if policy == PUBLISHED else {"books": judged["books"] if judged["ok"] else {}}
        fixture, books = {"fixture_id": fid, "kickoff_utc": kickoff.isoformat()}, {}
        for _, _, capture in gate.gather(root, fixture, cutoff)["captures"]:
            for name, kinds in capture.items():
                for kind, entry in kinds.items():
                    books.setdefault(name, {})[kind] = entry["prices"]
        usable = judged["ok"]
    else:
        found, books, usable = lists_of.snapshots(archive._archive_quotes(fid, cache[fid]), cutoff=cutoff, kickoff=kickoff, publication_only=True), {}, None
        oldest = cutoff - (prices.PROVIDER_LIMIT if policy == ACCEPTED else timedelta(days=3650))
        found = {"books": {k: b for k, b in found["books"].items() if b["provider_update"] >= oldest}}
        for name, kinds in (cache[fid].get("markets") or {}).items():
            for kind, entry in kinds.items():
                if oldest <= V.utc(entry["update_utc"]) <= cutoff:
                    books.setdefault(name, {})[kind] = entry["prices"]
    return [b["prices"] for b in found["books"].values()], list(books.values()), usable


def _receipts(finals):
    """{fixture: when its final score, or the last correction of it, was received}. Only times that were written down."""
    out = {}
    for (provider, fid), row in finals.items():
        try:
            if provider == "API-Football":
                out[str(fid)] = max(V.utc(row[k]) for k in ("verified_at_utc", "corrected_at_utc") if row.get(k))
        except V.BAD:
            continue
    return out


def priced(root, h, settings, *, leads=(60,), last_day=None, policy=ACCEPTED):
    """Settled senior matches with exact-score prices, V64's three grids at each lead and V63's frozen grid if any.

    ``known``: when the result was received. Without a stored receipt (matches of the archive) it is the moment 135
    minutes after kickoff, and ``assumed`` says so. ``policy``: see ``_books_at``. ``PUBLISHED`` assumes all of them."""
    root = Path(root)
    finals = V._results(root)
    seen_at = {} if policy == PUBLISHED else _receipts(finals)
    rows = [r for r in research.settled(root, last_day=last_day) if r["fixture_id"] not in SKIP]
    cache = {}
    for path in sorted((archive._dir(Path(root)) / "odds").glob("*.json")):
        cache.update((data._json(path) or {}).get("fixtures") or {})
    official = {r["id"]: r for r in shadow.games(root, datetime.now(timezone.utc), finals)}
    out, events = [], [(data.day_number(seen_at[m[0]]) if m[0] in seen_at else m[1] + data.PUBLIC_AFTER, 1, i) for i, m in enumerate(h.matches)]
    for r in rows:
        kickoff, fid = V.utc(r["kickoff_utc"]), str(r["fixture_id"])
        live = V.load_quotes(root, fid) if r["source"] == "live" else None
        # A postponed match can still carry its first kickoff here. Its prices belong to another day, and it would
        # date a whole day's fold back by weeks.
        if live is None and fid not in cache or V.sydney_day(kickoff) != r["day"]:
            continue
        row = {"id": fid, "day": r["day"], "kickoff": kickoff, "teams": r["teams"], "league": int(r["league_id"] or 0),
               "score": tuple(min(int(n), CELLS) for n in r["actual"]), "at": {}, "usable": {}, "v63": None,
               "known": seen_at.get(fid) or kickoff + PUBLIC, "assumed": fid not in seen_at}
        for lead in leads:
            lists, books, usable = _books_at(cache, fid, kickoff, lead, live, root, policy)
            row["at"][lead], row["usable"][lead] = (lists, data.offers(books, settings["margin_method"])) if len(lists) >= data.MIN_BOOKS else None, usable
        frozen = official.get(fid)
        if frozen and abs((kickoff - frozen["cutoff"]).total_seconds() - 3600) < 60:
            row["v63"] = (frozen["v58"] + frozen["market"])/2
        events.append((data.day_number(kickoff) - max(leads)/1440, 0, len(out)))
        out.append(row)
    model = M.Strength(settings["strength"])
    for _, kind, i in sorted(events):
        if kind:
            model.learn(h.matches[i])
        else:
            r = out[i]
            r["seen"] = model.rates(*map(str, r["teams"]), r["league"], data.day_number(r["kickoff"]))
    for r in out:
        r["grids"] = {lead: M.sources(*x, r["seen"], settings)[0] for lead, x in r["at"].items() if x}
    return sorted(out, key=lambda r: (r["kickoff"], r["id"]))


class Table:
    """Grids of many matches as arrays, and the mixture of ``v64_model.combine`` on all of them at once."""

    def __init__(self, rows, lead=60):
        self.rows = [r for r in rows if lead in r["grids"]]
        self.score = np.array([r["score"] for r in self.rows], dtype=int).reshape(-1, 2)
        self.day = np.array([r["day"] for r in self.rows], dtype=str)
        blank = np.full((M.G, M.G), 1/M.G**2)
        self.has = np.array([[r["grids"][lead][k] is not None for k in NAMES] for r in self.rows], dtype=bool).reshape(-1, len(NAMES))
        self.logs = np.log(np.maximum(np.array([[r["grids"][lead][k] if r["grids"][lead][k] is not None else blank for k in NAMES] for r in self.rows],
                                               dtype=float).reshape(-1, len(NAMES), M.G, M.G), 1e-15))

    def mix(self, weights, m):
        w = np.array([weights[k] for k in NAMES])*self.has[m]
        w = w/w.sum(1, keepdims=True)*sum(weights.values())
        z = np.einsum("nk,nkij->nij", w, self.logs[m])
        q = np.exp(z - z.max((1, 2), keepdims=True))
        return q/q.sum((1, 2), keepdims=True)

    def fit(self, m):
        n, even = int(m.sum()), 1/len(NAMES)
        if n == 0:                       # nothing to learn from: the equal shares that the ridge pulls towards
            return {k: round(even, 5) for k in NAMES}

        def cost(w):
            return -_picked(self.mix(dict(zip(NAMES, w)), m), self.score[m]).mean() + RIDGE*float(((w - even)**2).sum())/n
        # Two different starts must agree.
        found = [minimize(cost, start, method="L-BFGS-B", bounds=[(1e-6, 3.)]*len(NAMES), options={"ftol": 1e-12, "gtol": 1e-7})
                 for start in (np.full(len(NAMES), even), np.array([.1, .1, .8]))]
        if abs(found[0].fun - found[1].fun) > 1e-5:
            raise RuntimeError("the mixture's weights did not settle")
        return {k: round(float(x), 5) for k, x in zip(NAMES, min(found, key=lambda f: f.fun).x)}


def walk(table, first):
    """V64's grid of every match from ``first`` on, each day with weights from earlier days only."""
    out, used = np.zeros((len(table.rows), M.G, M.G)), {}
    for day in sorted(set(table.day[table.day >= first])):
        held = table.day == day
        opens = min(r["kickoff"] for r, x in zip(table.rows, held) if x) - timedelta(hours=1)
        past = np.array([r["day"] < day and r["known"] < opens for r in table.rows])
        used[day] = table.fit(past)
        out[held] = table.mix(used[day], held)
    return out, used


def beside_prices(table, h, x, full, weights):
    """Does a feature still help once the bookmakers' prices are in? Fitted to 12 December, judged 13 to 21."""
    place = {m[0]: i for i, m in enumerate(h.matches)}
    at = np.array([place.get(r["id"], -1) for r in table.rows])
    fit = (at >= 0) & (table.day <= PERIODS["market_mixture_first_fit"][1])
    test = (at >= 0) & (table.day >= PERIODS["walk_forward_against_v63"][0]) & (table.day <= PERIODS["walk_forward_against_v63"][1])
    base, out = table.mix(weights, np.ones(len(at), dtype=bool)), []
    goals = np.minimum(M.H, 6), np.minimum(M.A, 6)
    for name, columns in FEATURES.items():
        need = full[at, NEEDS[columns[0]]].all(1) if columns[0] in NEEDS else np.ones(len(at), dtype=bool)
        home, away = _own_and_other(x[at], columns)
        a, b = fit & need, test & need

        def move(beta, m):
            z = np.log(base[m]) + (home[m]@beta)[:, None, None]*goals[0] + (away[m]@beta)[:, None, None]*goals[1]
            q = np.exp(z - z.max((1, 2), keepdims=True))
            return q/q.sum((1, 2), keepdims=True)
        got = np.atleast_1d(minimize(lambda beta: -_picked(move(beta, a), table.score[a]).sum() + 20*float((beta**2).sum()),
                                     np.zeros(2*len(columns)), method="Powell", options={"xtol": 1e-3, "ftol": 1e-9}).x)
        gain = _picked(move(got, b), table.score[b]) - _picked(base[b], table.score[b])
        result = spread(gain, table.day[b], .05/len(FEATURES))
        out.append({"feature": name, "fitted_on": int(a.sum()), **result, "helps": result["low"] > 0})
    return out


EVENTS = {"home win": M.H > M.A, "draw": M.H == M.A, "away win": M.H < M.A, "away win without conceding": (M.H == 0) & (M.A > 0),
          "home team fails to score": M.H == 0, "away team fails to score": M.A == 0, "0-0": (M.H == 0) & (M.A == 0), "1-0": (M.H == 1) & (M.A == 0),
          "1-1": (M.H == 1) & (M.A == 1), "a team scores 3 or more": np.maximum(M.H, M.A) >= 3, "a team scores 4 or more": np.maximum(M.H, M.A) >= 4,
          "4 or more goals": M.H + M.A >= 4, "won by 3 or more": np.abs(M.H - M.A) >= 3}


def calibration(grids, score):
    out = {}
    for name, mask in EVENTS.items():
        p = grids[:, mask].sum(1)
        real, sd = int(mask[score[:, 0], score[:, 1]].sum()), float(np.sqrt((p*(1 - p)).sum()))
        out[name] = {"expected": round(float(p.sum()), 1), "real": real, "z": round((real - float(p.sum()))/sd, 2)}
    return out


def favourites(grids, score):
    """Goals of clear favourites and the winner called, to see whether strong attacks or away sides are misjudged."""
    p = np.stack([grids[:, m].sum(1) for m in M.SIDES.values()], 1)
    real = np.where(score[:, 0] > score[:, 1], 0, np.where(score[:, 0] == score[:, 1], 1, 2))
    lam = np.stack([(grids*M.H).sum((1, 2)), (grids*M.A).sum((1, 2))], 1)
    out = {}
    for name, m, axis in (("home side expected 2 or more goals", lam[:, 0] >= 2, 0), ("away side expected 1.75 or more goals", lam[:, 1] >= 1.75, 1),
                          ("away side favourite", p[:, 2] > p[:, 0], 1)):
        out[name] = {"matches": int(m.sum()), "expected_goals": round(float(lam[m, axis].sum()), 1), "real_goals": int(score[m, axis].sum()),
                     "expected_wins": round(float(p[m, 2*axis].sum()), 1), "real_wins": int((real[m] == 2*axis).sum())}
    called = p.argmax(1)
    out["winner called right"] = {"matches": len(real), "right": int((called == real).sum())}
    out["away wins called right"] = {"called": int((called == 2).sum()), "right": int(((called == 2) & (real == 2)).sum())}
    return out


# ------------------------------------------------------------------ five lines

def _limited(a, b, most):
    pa, pb = (np.where(M.EXACT, q, 0.) for q in (a, b))
    joint = np.outer(pa.ravel(), pb.ravel()).ravel()
    out, count = [], Counter()
    for i in np.argsort(-joint, kind="stable")[:400]:
        x, y = (divmod(int(n), M.G) for n in divmod(int(i), M.G**2))
        if count["a", x] < most and count["b", y] < most:
            out.append((float(joint[i]), x, y))
            count.update((("a", x), ("b", y)))
        if len(out) == 5:
            return out


def _swap_in(a, b, lines, *wishes):
    """The likeliest five pairs in which every wish is met by at least one line. ``lines``: the likeliest five of all.

    Until 28 December 2026 each wish replaced the last line by itself, so the second one threw out the line that the
    first had just put in. Some best set holds one line for each unmet wish, or one line for several of them, and is
    filled up with the likeliest pairs. With two wishes those are the only possibilities, and all are compared."""
    if all(any(w(x, y) for _, x, y in lines) for w in wishes):
        return lines
    pa, pb = (np.where(M.EXACT, q, 0.) for q in (a, b))
    joint = np.outer(pa.ravel(), pb.ravel()).ravel()
    pairs = [(float(joint[i]), *(divmod(int(n), M.G) for n in divmod(int(i), M.G**2))) for i in np.argsort(-joint, kind="stable")]
    first = lambda *met: next(p for p in pairs if all(w(p[1], p[2]) for w in met))                         # noqa: E731
    best = None
    for needed in ([first(w) for w in wishes], [first(*wishes)]):
        needed = list(dict.fromkeys(needed))
        rest = [p for p in pairs[:5 + len(needed)] if p not in needed][:5 - len(needed)]
        found = sorted(needed + rest, key=lambda p: (-p[0], p[1], p[2]))
        if best is None or sum(p for p, _, _ in found) > sum(p for p, _, _ in best):
            best = found
    return best


def _away_line(a, b, lines):
    return _swap_in(a, b, lines, *(lambda x, y, i=i: (x, y)[i][1] > (x, y)[i][0] for i, q in enumerate((a, b)) if q[M.SIDES["away"]].sum() >= M.REALISTIC))


LINE_RULES = {"five likeliest pairs": lambda a, b, five: five,
              "no score of one match on more than 3 lines": lambda a, b, five: _limited(a, b, 3),
              "no score on more than 2 lines": lambda a, b, five: _limited(a, b, 2),
              "at least one away win when it is 20% or more": _away_line,
              "at least one line with 4 or more goals": lambda a, b, five: _swap_in(a, b, five, lambda x, y: max(sum(x), sum(y)) >= 4)}


def doubles(rows, grids):
    """Pairs that kick off together, formed by fixture id alone, each match once."""
    groups = defaultdict(list)
    for i, r in enumerate(rows):
        groups[r["day"], r["kickoff"]].append(i)
    out = []
    for _, members in sorted(groups.items()):
        members.sort(key=lambda i: rows[i]["id"])
        for i, j in zip(members[::2], members[1::2]):
            if len({*rows[i]["teams"], *rows[j]["teams"]}) == 4:
                out.append((i, j))
    return out


def line_rules(rows, grids):
    from zz_agent_tools import wilson
    out = {k: {"doubles": 0, "expected": 0., "hits": 0} for k in LINE_RULES}
    for i, j in doubles(rows, grids):
        five = M.five_lines(grids[i], grids[j])
        for name, rule in LINE_RULES.items() if five else ():
            lines = rule(grids[i], grids[j], five)
            out[name]["doubles"] += 1
            out[name]["expected"] += sum(p for p, _, _ in lines)
            out[name]["hits"] += any((x, y) == (rows[i]["score"], rows[j]["score"]) for _, x, y in lines)
    return {k: {**v, "expected": round(v["expected"], 2), "range": wilson(v["hits"], v["doubles"])} for k, v in out.items()}


def head_to_head(rows, ours, theirs):
    """The same doubles with V64's and with V63's grids."""
    from zz_agent_tools import wilson
    pairs, table, days = doubles(rows, ours), defaultdict(int), []
    ranks, expected, chance = {"v64": [], "v63": []}, {"v64": 0., "v63": 0.}, []
    for i, j in pairs:
        hit, joint = {}, {}
        for name, q in (("v64", ours), ("v63", theirs)):
            five = M.five_lines(q[i], q[j])
            if not five:
                break
            hit[name] = any((x, y) == (rows[i]["score"], rows[j]["score"]) for _, x, y in five)
            rank, joint[name] = M.joint_rank(q[i], q[j], rows[i]["score"], rows[j]["score"])
            ranks[name].append(rank)
            expected[name] += sum(p for p, _, _ in five)
        if len(hit) == 2:
            table[hit["v64"], hit["v63"]] += 1
            chance.append(math.log(max(joint["v64"], 1e-12)) - math.log(max(joint["v63"], 1e-12)))
            days.append(rows[i]["day"])
    n = sum(table.values())
    wins = {"v64": table[True, True] + table[True, False], "v63": table[True, True] + table[False, True]}
    return {"doubles": n, **{k: {"hits": wins[k], "expected": round(expected[k], 2), "range": wilson(wins[k], n),
                                 "median_rank": float(np.median(ranks[k])) if n else None} for k in wins},
            "gained": table[True, False], "lost": table[False, True], "joint_gain": spread(chance, np.array(days)) if n else None}


def compare(table, grids, m):
    """V64 against V63 on matches that have V63's own frozen forecast of the same moment."""
    keep = np.array([bool(x) and r["v63"] is not None for r, x in zip(table.rows, m)])
    rows = [r for r, x in zip(table.rows, keep) if x]
    if not rows:
        return None
    theirs, ours, score = np.array([r["v63"] for r in rows]), grids[keep], table.score[keep]
    theirs = np.array([M.grid(q) for q in theirs])

    def single(q):
        value = _picked(q, score)
        order = np.sort(np.where(M.EXACT, q, 0).reshape(len(q), -1), 1)[:, ::-1]
        own = np.exp(value)
        brier = (q**2).sum((1, 2)) - 2*own + 1
        return {"log_loss": round(-float(value.mean()), 5), "brier": round(float(brier.mean()), 5), "likeliest_score_right": int((own >= order[:, 0] - 1e-15).sum()),
                "in_five_likeliest": int((own >= order[:, 4] - 1e-15).sum()), "expected_in_five": round(float(order[:, :5].sum()), 1)}
    return {"matches": len(rows), "v64": single(ours), "v63": single(theirs),
            "gain": spread(_picked(ours, score) - _picked(theirs, score), table.day[keep]),
            "calibration": {"v64": calibration(ours, score), "v63": calibration(theirs, score)},
            "favourites": {"v64": favourites(ours, score), "v63": favourites(theirs, score)},
            "doubles": head_to_head(rows, ours, theirs)}


def windows(rows, weights):
    """The same matches 120, 60 and 30 minutes before kickoff, and how often the live time limits accept the prices."""
    live = [r for r in rows if r["usable"].get(60) is not None]
    same = [r for r in rows if all(lead in r["grids"] for lead in LEADS)]
    out = {"live_price_matches": len(live), "same_matches": len(same), "windows": {}}
    values = {}
    for lead in LEADS:
        t = Table(same, lead)
        values[lead] = _picked(t.mix(weights, np.ones(len(same), dtype=bool)), t.score)
        out["windows"][str(lead)] = {"prices_accepted": sum(bool(r["usable"][lead]) for r in live), "log_loss": round(-float(values[lead].mean()), 5)}
    days = np.array([r["day"] for r in same])
    for lead in (120, 30):
        out["windows"][str(lead)]["against_60"] = spread(values[lead] - values[60], days)
    return out


# ------------------------------------------------------------------ reports

def base_settings(h, log=print):
    expected = replay(h.matches, FIRST)
    table, shape, line = goal_models(h, expected)
    log("goal shape", shape, line)
    return {"strength": FIRST, "shape": shape, "strength_line": line, "margin_method": "shin"}, expected, table


def study(root, log=print, policy=ACCEPTED):
    h = History(root)
    settings, expected, models = base_settings(h, log)
    x, full = features(root, h.matches, settings["strength"])
    alone = feature_tests(h, expected, x, full)
    rows = priced(root, h, settings, leads=LEADS, last_day=(datetime.fromisoformat(PERIODS["final"][1]) + timedelta(days=1)).date().isoformat(), policy=policy)
    log("priced matches", len(rows))
    table = Table(rows)
    early = table.day <= PERIODS["market_mixture_first_fit"][1]
    margins = {}
    for method in ("power", "shin", "proportional"):
        q = [M.score_grid(r["at"][60][0], method, settings["shape"], M.market_rates(r["at"][60][1], settings["shape"]) if r["at"][60][1] else None)
             for r, e in zip(table.rows, early) if e]
        margins[method] = round(-float(_picked(np.array(q), table.score[early]).mean()), 5)
    weights = table.fit(early)
    log("margin methods", margins, "first weights", weights)
    parts = {k: round(-float(_picked(np.exp(table.logs[early & table.has[:, i], i]), table.score[early & table.has[:, i]]).mean()), 5) for i, k in enumerate(NAMES)}
    also = beside_prices(table, h, x, full, weights)
    grids, used = walk(table, PERIODS["walk_forward_against_v63"][0])
    inside = lambda p: (table.day >= PERIODS[p][0]) & (table.day <= PERIODS[p][1])                       # noqa: E731
    tested = inside("walk_forward_against_v63") | inside("final")
    return json.loads(json.dumps({
        "version": config.VERSION, "protocol": RULES["version"], "made": datetime.now(timezone.utc).isoformat(), "research_only": True, "inputs": policy,
        "history_matches": len(h.matches), "with_measured_xg": sum(bool(m[7] and m[7][0] is not None) for m in h.matches), "settings": settings,
        "goal_models": models, "features_alone": alone, "features_beside_prices": also, "margin_methods": margins, "sources_alone": parts,
        "first_weights": weights, "weights_by_day": used,
        "walk_forward": compare(table, grids, inside("walk_forward_against_v63")), "final": compare(table, grids, inside("final")),
        "both": compare(table, grids, tested), "line_rules": line_rules([r for r, t in zip(table.rows, tested) if t], grids[tested]),
        "all_tested": {"matches": int(tested.sum()), "calibration": calibration(grids[tested], table.score[tested])},
        "windows": windows([r for r in rows if r["day"] >= PERIODS["walk_forward_against_v63"][0]], weights)}, default=float))


def fit(root, log=print):
    """Weights from everything settled so far. The settings and the goal shape stay as studied."""
    h = History(root)
    studied = json.loads((HERE / "research" / "v64" / "results.json").read_text(encoding="utf-8"))["settings"]
    table = Table(priced(root, h, studied))
    days = sorted(set(table.day))
    body = {"version": config.VERSION, **studied, "mixture": table.fit(np.ones(len(table.rows), dtype=bool)), "matches": len(table.rows),
            "from_day": str(days[0]), "through_day": str(days[-1]), "fitted_at": datetime.now(timezone.utc).isoformat(), "never_used": sorted(SKIP), "inputs": ACCEPTED,
            "receipts_not_judged": sum(r["usable"].get(60) is None for r in table.rows), "result_times_assumed": sum(r["assumed"] for r in table.rows)}
    log(body)
    return {**body, "record_sha256": V.digest(body)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--root", default=str(V.ROOT))
    p.add_argument("--settings", action="store_true")
    p.add_argument("--study", action="store_true")
    p.add_argument("--fit", action="store_true")
    p.add_argument("--as-published", action="store_true", help="--study with every stored list and assumed result times, as on 27 December 2026")
    p.add_argument("--out", help="where --study writes results.json (default research/v64)")
    args = p.parse_args(argv)
    from zz_agent_tools import write
    if args.as_published and (args.fit or not args.out):
        p.error("--as-published repeats a study: use it with --study and --out")
    if args.settings:
        print(json.dumps(choose_settings(History(args.root)), indent=1))
    if args.study:
        import v64_report
        found, target = study(args.root, policy=PUBLISHED if args.as_published else ACCEPTED), Path(args.out or HERE / "research" / "v64")
        write(target / "results.json", found)
        (target / "REPORT.md").write_text(v64_report.study(found), encoding="utf-8")
    if args.fit:
        got = fit(args.root)
        write(config.folder(args.root) / "candidates" / (got["through_day"] + ".json"), got)


if __name__ == "__main__":
    main()
