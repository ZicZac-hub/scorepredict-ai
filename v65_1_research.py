"""V65.1's historical tests. Offline: reads stored files, asks no provider, changes no engine, weight or pick.

    python v65_1_research.py --study             every test of research/v65_1/protocol.json, results.json and REPORT.md
    python v65_1_research.py --fit               the football blocks' coefficients from all received results, as a candidate file

The rules were committed before the first idea was scored. Every forecast of a day uses only results that had been
received before that day's first cutoff, and only price lists that a lock accepts. All of it is exploratory: these days
had been looked at before. Nothing here counts as a V65.1 result.
"""
import argparse
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from itertools import combinations
import json
import math
from pathlib import Path

import numpy as np

import v47_pro_five as V
import v56_double as base
import v62_prices as prices
import v64_data as data
import v64_model as M
import v64_train as T
import v65_1_intel as intel
import v65_1_model as D
import v65_early as early
import v65_model as X
import v65_train as T65

HERE = Path(__file__).resolve().parent
FOLDER = HERE / "research" / "v65_1"
RULES = json.loads((FOLDER / "protocol.json").read_text(encoding="utf-8"))
BLOCKS = tuple(intel.BLOCKS)
IDEAS = ("blend_40_60", "pool", "power", "league", "uncapped", *BLOCKS, "all_blocks")
RIDGE = {"pool": 25., "power": 20., "league": 40., "blocks": 20.}
FIRST = {"matched": "2026-12-13", "wide": "2026-12-05"}
LEVEL = .05/(len(IDEAS) + 1)                      # one more look was added after the first results, see ``carried``
ALL = tuple(range(intel.WIDTH))
CARRIED = "blocks_from_history"
MANY_ALIKE = 8                                    # a list's highest price on this many scores is a limit, not an estimate
WEIGHTS = "v65.1-intel-weights-1"


# ------------------------------------------------------------------ the matches

def uncapped(lists):
    """The same price lists without the prices a bookmaker gives to many scores alike as its highest."""
    out = []
    for x in lists:
        top = max(x.values())
        many = sum(v == top for v in x.values()) >= MANY_ALIKE
        out.append({k: v for k, v in x.items() if not (many and v == top)})
    return [x for x in out if len(x) >= 5]


class Data:
    """Every match with accepted prices, its engines' grids and the football blocks, all as of its own cutoff."""

    def __init__(self, root, log=print):
        self.root = Path(root)
        self.m, _, (h, self.settings, self.table) = T65.components(root, log)
        self.h = h
        rows = self.table.rows
        self.known = np.array([data.day_number(r["known"]) for r in rows])
        self.cut = np.array([data.day_number(r["kickoff"]) - 1/24 for r in rows])
        self.grids, self.used = T.walk(self.table, FIRST["wide"])
        log("price lists without limits")
        parts = []
        for r in rows:
            lists, offered = r["at"][60]
            got = M.sources(uncapped(lists), offered, r["seen"], self.settings)[0]
            parts.append({"grids": {60: got}, **{k: r[k] for k in ("score", "day")}})
        clean = T.Table(parts)
        self.clean = np.zeros_like(self.grids)
        for day, w in self.used.items():
            held = self.table.day == day
            self.clean[held] = clean.mix(w, held)
        log("football blocks")
        self.x, self.seen = self._blocks(rows)

    def _blocks(self, rows):
        """The blocks of every match, learned in the order in which results were received."""
        evidence = intel.Evidence(self.root)
        self.evidence = evidence
        past = intel.Past(self.settings["strength"], evidence)
        received = T._receipts(V._results(self.root))
        events = [(data.day_number(received[x[0]]) if x[0] in received else x[1] + data.PUBLIC_AFTER, 1, i) for i, x in enumerate(self.h.matches)]
        events += [(c, 0, i) for i, c in enumerate(self.cut)]
        x, known = np.zeros((len(rows), intel.WIDTH, 2)), np.zeros((len(rows), intel.WIDTH, 2), dtype=bool)
        for _, kind, i in sorted(events):
            if kind:
                past.learn(self.h.matches[i])
            else:
                r = rows[i]
                home, away = map(str, r["teams"])
                x[i], known[i] = past.match(home, away, r["league"], data.day_number(r["kickoff"]), (evidence.eleven(r["id"], home), evidence.eleven(r["id"], away)))
        return x, known


class Set:
    """One comparison: a base grid per match, the tested days and what an idea may learn from."""

    def __init__(self, base_grids, rows, x, known, cut, first, least=200, days=4):
        self.q, self.rows, self.x, self.known, self.cut = base_grids, rows, x, known, cut
        self.logs = np.log(np.maximum(base_grids, X.FLOOR))
        self.day, self.score = np.array([r["day"] for r in rows], dtype=str), np.array([r["score"] for r in rows], dtype=int)
        self.folds = []
        for day in sorted(set(self.day)):
            held = self.day == day
            past = (self.day < day) & (known < cut[held].min())
            if day >= first and past.sum() >= least and len(set(self.day[past])) >= days:
                self.folds.append((day, past, held))
        self.tested = np.zeros(len(rows), dtype=bool)
        for _, _, held in self.folds:
            self.tested |= held

    def walk(self, forecast):
        """``forecast(past, held) -> grids of held`` for every tested day, fitted on its past only."""
        out = self.q.copy()
        for _, past, held in self.folds:
            out[held] = forecast(past, held)
        return out

    def gain(self, q, level):
        at = np.flatnonzero(self.tested)
        own = lambda g: np.log(np.maximum(g[at, self.score[at, 0], self.score[at, 1]], 1e-12))            # noqa: E731
        return T.spread(own(q) - own(self.q), self.day[at], level)


def _league_design(rows, held, past):
    names = sorted({r["league"] for r, p in zip(rows, past) if p})
    place = {n: i for i, n in enumerate(names)}
    one = np.zeros((len(rows), len(names)))
    for i, r in enumerate(rows):
        if r["league"] in place:
            one[i, place[r["league"]]] = 1
    zero = np.zeros_like(one)
    return np.hstack([one, zero]), np.hstack([zero, one])


def ideas_on(s, extra):
    """{idea: walk-forward grids} on one set. ``extra``: grids that need no fit, and the parts of the pool."""
    out = {k: v for k, v in extra.items() if k != "pool"}
    if "pool" in extra:
        logs = np.log(np.maximum(np.stack([s.q, *extra["pool"]], 1), 1e-6))
        prior = np.r_[1., np.zeros(len(extra["pool"]))]
        out["pool"] = s.walk(lambda past, held: D._mixed(logs[held], D.pool(logs[past], s.score[past], prior, RIDGE["pool"])))
    one = s.logs[:, None]
    out["power"] = s.walk(lambda past, held: D._mixed(one[held], D.pool(one[past], s.score[past], [1.], RIDGE["power"])))

    def league(past, held):
        home, away = _league_design(s.rows, held, past)
        w = D.slope(s.logs[past], home[past], away[past], s.score[past], RIDGE["league"])
        return D.tilted(s.logs[held], home[held]@w, away[held]@w)
    out["league"] = s.walk(league)
    for name, columns in (*intel.COLUMNS.items(), ("all_blocks", tuple(range(intel.WIDTH)))):
        home, away = intel.own_and_other(s.x, columns)

        def block(past, held, home=home, away=away):
            w = D.slope(s.logs[past], home[past], away[past], s.score[past], RIDGE["blocks"])
            return D.tilted(s.logs[held], home[held]@w, away[held]@w)
        out[name] = s.walk(block)
    return out


# ------------------------------------------------------------------ doubles

def pairs_of(s):
    rows = [s.rows[i] for i in np.flatnonzero(s.tested)]
    at = np.flatnonzero(s.tested)
    return [(at[i], at[j]) for i, j in T.doubles(rows, None)]


def lines_table(s, pairs, grids, caps=None):
    """Hits and expected hits of every idea on the same doubles, with what it gained and lost against the control."""
    from zz_agent_tools import wilson
    real = lambda i: tuple(int(n) for n in s.score[i])                                                     # noqa: E731
    hit, expected, loss, shared, given = ({} for _ in range(5))
    caps = caps or {}
    names = ["control", *(k for k in grids if k != "control"), *caps]
    keep = []
    for i, j in pairs:
        made = {k: D.five(grids[k][i], grids[k][j]) for k in names if k not in caps}
        made.update({k: D.five(grids["control"][i], grids["control"][j], cap) for k, cap in caps.items()})
        if all(made.values()):
            keep.append((i, j, made))
    for k in names:
        g = grids["control" if k in caps else k]
        hit[k] = np.array([(real(i), real(j)) in {r[1:] for r in made[k]} for i, j, made in keep])
        expected[k] = np.array([sum(r[0] for r in made[k]) for _, _, made in keep])
        loss[k] = np.array([-math.log(max(float(g[i][real(i)]*g[j][real(j)]), 1e-15)) for i, j, _ in keep])
        shared[k] = np.array([len({r[1:] for r in made[k]} & {r[1:] for r in made["control"]}) for _, _, made in keep])
        given[k] = [D.describe(grids["control"][i], grids["control"][j], made[k])["given_up_for_variety"] for i, j, made in keep]
    days = np.array([s.day[i] for i, _, _ in keep])
    out = {}
    for k in names:
        up, down = int((hit[k] & ~hit["control"]).sum()), int((hit["control"] & ~hit[k]).sum())
        out[k] = {"doubles": len(keep), "hits": int(hit[k].sum()), "expected": round(float(expected[k].sum()), 2), "range": wilson(int(hit[k].sum()), len(keep)) if keep else None,
                  "gained": up, "lost": down, "sign_test_p": sign_test(up, down), "shared_lines": round(float(shared[k].mean()), 3) if keep else None,
                  "mean_joint_log_loss": round(float(loss[k].mean()), 5) if keep else None, "joint_gain": T.spread(loss["control"] - loss[k], days, LEVEL) if k != "control" and keep else None,
                  "coverage_given_up": round(float(np.mean(given[k])), 6) if k in caps else None}
    return out


def sign_test(up, down):
    """Two-sided exact chance of a split at least this uneven when both sides are equally good."""
    n = up + down
    return 1. if n == 0 else round(min(1., 2*sum(math.comb(n, i) for i in range(min(up, down) + 1))/2**n), 4)


BANDS = ((1, 5), (6, 10), (11, 20), (21, 50), (51, 100), (101, 10000))


def ranks(s, pairs):
    """Where the real pair of scores stood in the control's order, against what the grids themselves expect."""
    real, want = defaultdict(int), defaultdict(float)
    single = {"both scores right but not together": 0, "one score missing": 0, "both scores missing": 0, "misses": 0}
    for i, j in pairs:
        a, b = X.grid(s.q[i]), X.grid(s.q[j])
        order = np.sort(np.outer(a[X.EXACT], b[X.EXACT]).ravel())[::-1]
        ra, rb = (tuple(int(n) for n in s.score[k]) for k in (i, j))
        rank, _ = X.joint_rank(a, b, ra, rb)
        for low, high in BANDS:
            real[low, high] += low <= rank <= high
            want[low, high] += float(order[low - 1:high].sum())
        lines = D.five(a, b)
        if lines and (ra, rb) not in {r[1:] for r in lines}:
            single["misses"] += 1
            have = (ra in {r[1] for r in lines}) + (rb in {r[2] for r in lines})
            single[("both scores missing", "one score missing", "both scores right but not together")[have]] += 1
    n = len(pairs)
    return {"doubles": n, "bands": [{"ranks": f"{low} to {high}", "real": real[low, high], "expected": round(want[low, high], 1),
                                     "z": round((real[low, high] - want[low, high])/math.sqrt(max(want[low, high]*(1 - want[low, high]/n), 1e-9)), 2)} for low, high in BANDS], "misses": single}


# ------------------------------------------------------------------ which two matches

RULE_NAMES = {"shortlist": "the 14 most concentrated, ranked with the reliability discounts (V65)", "wide": "every match, same ranking", "wide_coverage": "every match, coverage alone"}


def selection(d, s):
    """The best, best three and best six disjoint pairs of every day under each rule: what they expect and what came in."""
    from zz_agent_tools import wilson
    names, chosen, changed = list(RULE_NAMES), {k: defaultdict(list) for k in RULE_NAMES}, defaultdict(int)
    rely, crowd = _reliability(d, s), np.array([_concentration(r) for r in s.rows])
    per_day = []
    for day in sorted(set(s.day)):
        at = np.flatnonzero(s.day == day)
        short = set(sorted(at, key=lambda i: (-crowd[i], s.rows[i]["id"]))[:early.SHORTLIST])
        mass = D.table(s.q[at])
        table = [(at[i], at[j], float(mass[i, j])) for i, j in combinations(range(len(at)), 2)
                 if mass[i, j] >= early.LEAST and len({*s.rows[at[i]]["teams"], *s.rows[at[j]]["teams"]}) == 4]
        first = {}
        for name in names:
            use = [r for r in table if name != "shortlist" or r[0] in short and r[1] in short]
            use.sort(key=lambda r: (-(r[2]*(1 if name == "wide_coverage" else rely[r[0]]*rely[r[1]])), s.rows[r[0]]["id"], s.rows[r[1]]["id"]))
            taken, rank = set(), 0
            for i, j, chance in use:
                if i in taken or j in taken:
                    continue
                taken |= {i, j}
                rank += 1
                real = tuple(int(n) for n in s.score[i]), tuple(int(n) for n in s.score[j])
                chosen[name][rank].append((chance, real in {r[1:] for r in D.five(s.q[i], s.q[j])}))
                if rank == 1:
                    first[name] = {i, j}
                if rank == 6:
                    break
        for name in names[1:]:
            changed[name] += first.get(name) != first.get("shortlist")
        per_day.append({"day": day, "matches": len(at), "pairs": len(table), "possible": len(at)*(len(at) - 1)//2})
    out = {}
    for name in names:
        out[name] = {"rule": RULE_NAMES[name], "days_with_another_best_pair": changed[name]}
        for most in (1, 3, 6):
            got = [r for rank in range(1, most + 1) for r in chosen[name][rank]]
            hits, p = sum(h for _, h in got), np.array([m for m, _ in got])
            sd = float(np.sqrt((p*(1 - p)).sum())) if len(p) else 0.
            out[name][f"best_{most}"] = {"pairs": len(got), "hits": int(hits), "expected": round(float(p.sum()), 2), "mean_coverage": round(float(p.mean()), 5) if len(p) else None,
                                         "z": round((hits - float(p.sum()))/sd, 2) if sd else None, "range": wilson(int(hits), len(got)) if got else None}
    return {"days": per_day, "rules": out}


def _concentration(r):
    """How much chance the prices put on five scores: V65's order for its shortlist."""
    return float(np.sort(r["price_grid"].ravel())[-5:].sum())


def _reliability(d, s):
    """The two hand-set discounts of V56 as a lock would have used them, from each match's own frozen record."""
    out = np.ones(len(s.rows))
    for n, r in enumerate(s.rows):
        rec = base.read(d.root / V.OUT_NAME / "v52_game_sets" / r["day"] / f"{r['id']}.json")
        try:
            cutoff = r["kickoff"] - timedelta(hours=1)
            offered = prices.consensus(prices.for_fixture(d.root, rec["fixture"], cutoff))
            age = float(np.median([b["provider_update_age_minutes"] for b in offered["quality"]["books"]]))
            q, m = base.base_grid(rec)[0], base.shape.grid(base.model.to_matrix(offered["probs"]))
            gap = .5*sum(abs(float(q[k].sum() - m[k].sum())) for k in (X.H > X.A, X.H == X.A, X.H < X.A))
            ev = rec["evidence"]
            out[n] = base.reliability(age, gap, ev.get("injury_status") in ("reported", "none_reported"), bool(ev.get("lineups_confirmed")))
        except (*base.BAD, TypeError):
            out[n] = base.reliability(180, 0, False, False)
    return out


# ------------------------------------------------------------------ when the forecast is made

def timing(d, log=print):
    """V64's grid of the same matches at Sydney midnight, 60 and 25 minutes before kickoff, each from prices a lock accepts then."""
    import v59_owner_pair as owner
    got, reasons = defaultdict(dict), defaultdict(int)
    for n, r in enumerate(d.table.rows):
        if r["day"] not in d.used or r["usable"][60] is None:
            continue
        quotes = V.load_quotes(d.root, r["id"])
        leads = {"midnight": (r["kickoff"] - owner.midnight(r["day"])).total_seconds()/60, "60 minutes": 60, "25 minutes": 25}
        for name, lead in leads.items():
            if lead < (60 if name == "midnight" else 1):
                reasons[name + ": kickoff too soon after midnight"] += 1
                continue
            lists, books, usable = T._books_at({}, r["id"], r["kickoff"], lead, quotes, d.root)
            if not usable or len(lists) < data.MIN_BOOKS:
                reasons[name + ": prices refused"] += 1
                continue
            parts = M.sources(lists, data.offers(books, d.settings["margin_method"]), r["seen"], d.settings)[0]
            got[n][name] = M.combine(parts, d.used[r["day"]])
    same = [n for n in got if len(got[n]) == 3]
    score, day = d.table.score[same], d.table.day[same]
    loss = {k: np.array([math.log(max(float(got[n][k][tuple(s)]), 1e-12)) for n, s in zip(same, score)]) for k in ("midnight", "60 minutes", "25 minutes")}
    log("timing", len(same), "matches at all three moments")
    out = {"matches": len(same), "days": len(set(day)), "refused": dict(reasons), "log_loss": {k: round(-float(v.mean()), 5) for k, v in loss.items()} if same else {},
           "gain_on_midnight": {k: T.spread(loss[k] - loss["midnight"], day, .05/2) for k in ("60 minutes", "25 minutes")} if same else {}, "gain_of_25_on_60": T.spread(loss["25 minutes"] - loss["60 minutes"], day) if same else None}
    rows = [{**d.table.rows[n]} for n in same]
    hits = {k: 0 for k in loss}
    want = {k: 0. for k in loss}
    pairs = T.doubles(rows, None)
    for i, j in pairs:
        for k in loss:
            five = D.five(got[same[i]][k], got[same[j]][k])
            if five:
                want[k] += sum(r[0] for r in five)
                hits[k] += (tuple(map(int, score[i])), tuple(map(int, score[j]))) in {r[1:] for r in five}
    return {**out, "doubles": len(pairs), "hits": hits, "expected": {k: round(v, 2) for k, v in want.items()}}


# ------------------------------------------------------------------ the blocks on the long history, and possible elevens

class Long:
    """The blocks of every league match since March, learned in time order, beside the goals its strengths alone expect."""

    def __init__(self, d, log=print):
        h, start = d.h, T._day("2026-03-01")
        past = intel.Past(d.settings["strength"], d.evidence)
        keep, x, known, seen = [], [], [], []
        for n, m in enumerate(h.matches):
            if m[1] >= start and m[6] != M.FRIENDLY:
                expected = past.model.rates(m[2], m[3], m[6], m[1])
                if min(expected[4:]) >= M.KNOWN_MATCHES:
                    a, b = past.match(m[2], m[3], m[6], m[1], (d.evidence.eleven(m[0], m[2]), d.evidence.eleven(m[0], m[3])))
                    keep.append(n), x.append(a), known.append(b), seen.append((expected[0], expected[2]))
            past.learn(m)
        keep = np.array(keep)
        self.x, self.known, self.seen = np.array(x), np.array(known), np.array(seen)
        self.time, self.goals = h.time[keep], h.goals[keep].astype(float)
        log("long history", len(keep), "matches")

    SIZE, PULL = 40., 20.

    def design(self, m, columns):
        home, away = intel.own_and_other(self.x[m], columns)
        one, zero = np.ones((m.sum(), 1)), np.zeros((m.sum(), 1))
        return np.vstack([np.hstack([one, zero, self.seen[m][:, [0]], zero, home]), np.hstack([zero, one, zero, self.seen[m][:, [1]], away])])

    def solve(self, m, columns):
        """Negative binomial regression of the goals on strength and the blocks, with a ridge on the blocks only."""
        z, y = self.design(m, columns), np.concatenate([self.goals[m, 0], self.goals[m, 1]])
        w = np.zeros(z.shape[1])
        w[2:4] = 1
        pull = np.r_[np.zeros(4), np.full(len(w) - 4, self.PULL)] + 1e-9
        for _ in range(15):
            rate = np.exp(np.clip(z@w, -4, 3))
            w = w + np.linalg.solve((z*(rate/(1 + rate/self.SIZE))[:, None]).T@z + np.diag(pull), z.T@((y - rate)/(1 + rate/self.SIZE)) - pull*w)
        return w

    def alone(self):
        """Do the blocks improve the goals expected from team strength? Fitted March to September, judged from October."""
        middle, out = T._day("2026-10-01"), {}
        for name, columns in (*intel.COLUMNS.items(), ("all_blocks", ALL)):
            need = self.known[:, list(columns)].any(1).all(1)            # both sides have something of this block
            f, g = need & (self.time < middle), need & (self.time >= middle)
            real = np.concatenate([self.goals[g, 0], self.goals[g, 1]])
            gain = (T._count_loss(np.exp(self.design(g, columns)@self.solve(f, columns)), real, self.SIZE)
                    - T._count_loss(np.exp(self.design(g, ())@self.solve(f, ())), real, self.SIZE))
            out[name] = {"fitted_on": int(f.sum()), **T.spread(gain[:g.sum()] + gain[g.sum():], np.floor(self.time[g]), .05/7)}
        return out

    def coefficients(self, until):
        """(own side's, opponent's) coefficients of all blocks from matches before the day number ``until``."""
        w = self.solve(self.time < until, ALL)[4:]
        return w[:intel.WIDTH], w[intel.WIDTH:]


def moves(x, own, other):
    """The blocks' log move of the home and of the away side's goals."""
    return x[:, :, 0]@own + x[:, :, 1]@other, x[:, :, 1]@own + x[:, :, 0]@other


def carried(s, own, other):
    """All blocks with coefficients from the long history and one strength for all of them, fitted beside the grid on earlier days."""
    home, away = (m[:, None] for m in moves(s.x, own, other))
    strengths = {}

    def forecast(past, held):
        w = D.slope(s.logs[past], home[past], away[past], s.score[past], RIDGE["blocks"])
        strengths[str(s.day[held][0])] = round(float(w[0]), 4)
        return D.tilted(s.logs[held], home[held]@w, away[held]@w)
    return s.walk(forecast), strengths


def elevens(d, decays=(.1, .2, .3, .4, .5, .6, .7, .8, .9, 1.)):
    """How much more the newer of a side's earlier elevens say about the next one. The weight is the one with the smallest squared
    error of every candidate's chance to start, on matches to September. Judged on the later ones."""
    used, middle = defaultdict(list), T._day("2026-10-01")
    error, n = np.zeros((2, len(decays))), np.zeros(2)
    for m in d.h.matches:
        for team in (m[2], m[3]):
            now = d.evidence.eleven(m[0], team)
            if not now:
                continue
            before = used[team][-8:][::-1]
            if len(before) >= 4:
                names = sorted(set().union(*before))
                was = np.array([[i in ids for i in names] for ids in before], dtype=float)
                real, late = np.array([i in now[0] for i in names], dtype=float), int(m[1] >= middle)
                for k, decay in enumerate(decays):
                    w = decay**np.arange(len(before))
                    error[late, k] += float((((w@was)/w.sum() - real)**2).sum())
                n[late] += len(names)
            used[team].append(frozenset(now[0]))
    best = int(np.argmin(error[0]))
    return {"candidates": n.astype(int).tolist(), "squared_error": {str(x): [round(float(error[i, k]/max(n[i], 1)), 5) for i in (0, 1)] for k, x in enumerate(decays)}, "chosen": decays[best],
            "chosen_is_best_later": bool(np.argmin(error[1]) == best)}


# ------------------------------------------------------------------ the study

def matched_set(d):
    """The control on every match that both engines forecast, with the four parts of the pool."""
    m = d.m
    q = np.array([X.combine(a, b, "linear", {"v63": .65, "v64": .35}) for a, b in zip(m.grids["v63"], m.grids["v64"])])
    place = {r["id"]: i for i, r in enumerate(d.table.rows)}
    at = np.array([place[r["id"]] for r in m.rows])
    rows = [{**r, "price_grid": g} for r, g in zip(m.rows, m.grids["market"])]
    s = Set(q, rows, d.x[at], d.known[at], d.cut[at], FIRST["matched"])
    part = lambda i: np.where(d.table.has[at, i][:, None, None], np.exp(d.table.logs[at, i]), q)            # noqa: E731
    v58 = np.maximum(2*m.grids["v63"] - m.grids["market"], 0)
    v58 /= v58.sum((1, 2), keepdims=True)
    extra = {"blend_40_60": .4*m.grids["v63"] + .6*m.grids["v64"], "uncapped": .65*m.grids["v63"] + .35*d.clean[at], "pool": [v58, part(0), part(1), part(2)]}
    return s, extra, at


def wide_set(d):
    """V64's walk-forward grid on every match with accepted prices, archive days included."""
    keep = d.table.day >= FIRST["wide"]
    at = np.flatnonzero(keep)
    rows = [d.table.rows[i] for i in at]
    return Set(d.grids[at], rows, d.x[at], d.known[at], d.cut[at], FIRST["wide"]), {"uncapped": d.clean[at]}, at


def study(root, log=print):
    d = Data(root, log)
    s, extra, at = matched_set(d)
    w, more, _ = wide_set(d)
    log("walk-forward: matched", int(s.tested.sum()), "on", len(s.folds), "days; wide", int(w.tested.sum()), "on", len(w.folds), "days")
    one, two, long = ideas_on(s, extra), ideas_on(w, more), Long(d, log)
    own, other = long.coefficients(T._day("2026-12-01"))
    (one[CARRIED], strength), (two[CARRIED], strength_wide) = carried(s, own, other), carried(w, own, other)
    table = {}
    for k in (*IDEAS, CARRIED):
        a, b = s.gain(one[k], LEVEL), w.gain(two[k], LEVEL) if k in two else None
        table[k] = {"beside_v65": a, "beside_v64": b, "passes": bool(a and b and a["low"] > 0 and b["low"] > 0)}
    pairs = pairs_of(s)
    doubles = lines_table(s, pairs, {"control": s.q, "v63": d.m.grids["v63"], "v64": d.m.grids["v64"], "market": d.m.grids["market"], **one}, caps=D.CAPPED)
    wide_pairs = pairs_of(w)
    wide_doubles = lines_table(w, wide_pairs, {"control": w.q, **two}, caps=D.CAPPED)
    adopted = [k for k in (*IDEAS, CARRIED) if table[k]["passes"] and doubles[k]["hits"] >= doubles["control"]["hits"]]
    chosen = selection(d, s)
    rule = chosen["rules"]
    fits = lambda k: abs(rule[k]["best_6"]["z"] or 0) <= 1.96                                                # noqa: E731
    wider = [k for k in ("wide", "wide_coverage") if rule[k]["best_1"]["mean_coverage"] >= rule["shortlist"]["best_1"]["mean_coverage"] and fits(k)]
    kept = s.tested
    result = {
        "version": "v65.1-study-1", "protocol": RULES["version"], "made": datetime.now(timezone.utc).isoformat(), "research_only": True, "counts_as_v65_1_results": False,
        "inputs": {"accepted_price_matches": len(d.table.rows), "matched": len(s.rows), "matched_tested": int(s.tested.sum()), "matched_days": [f[0] for f in s.folds],
                   "wide_tested": int(w.tested.sum()), "wide_days": [f[0] for f in w.folds], "result_times_assumed": sum(bool(r["assumed"]) for r in d.table.rows),
                   "receipts_not_judged": sum(r["usable"][60] is None for r in d.table.rows)},
        "single_match": {k: T65.measure(q[kept], s.score[kept]) for k, q in (("control", s.q), ("v63", d.m.grids["v63"]), ("v64", d.m.grids["v64"]), ("market", d.m.grids["market"]), *one.items())},
        "grid_ideas": table, "adopted_grid_ideas": adopted, "doubles": doubles, "wide_doubles": wide_doubles,
        "calibration": T65.calibration(s.q[kept], s.score[kept]), "ranks": {"matched": ranks(s, pairs), "wide": ranks(w, wide_pairs)},
        "selection": chosen, "adopted_selection": wider, "timing": timing(d, log), "blocks_alone": long.alone(), "carried_strength": {"beside_v65": strength, "beside_v64": strength_wide}, "possible_elevens": elevens(d),
        "coverage_of_blocks": {b: {"matched": round(float(d.seen[at][:, list(c)].mean()), 3), "all_priced": round(float(d.seen[:, list(c)].mean()), 3)} for b, c in intel.COLUMNS.items()},
        "not_collected": intel.NOT_COLLECTED}
    return json.loads(json.dumps(result, default=float)), (d, long)


def weights(root, log=print, made=None):
    """The football blocks for the ``intel`` arm: coefficients from the long history, one strength beside V65's grid. A candidate only."""
    d, long = made or (None, None)
    d = d or Data(root, log)
    long = long or Long(d, log)
    s, _, _ = matched_set(d)
    own, other = long.coefficients(float(d.cut.min()))                       # nothing that the strength is then judged on
    home, away = (m[:, None] for m in moves(s.x, own, other))
    strength = float(D.slope(s.logs, home, away, s.score, RIDGE["blocks"])[0])
    body = {"version": WEIGHTS, "intel": intel.VERSION, "names": list(intel.NAMES), "own": np.round(own, 6).tolist(), "other": np.round(other, 6).tolist(), "strength": round(strength, 6),
            "ridge": RIDGE["blocks"], "history_matches": int((long.time < d.cut.min()).sum()), "matches": len(s.rows), "from_day": str(min(s.day)), "through_day": str(max(s.day)),
            "fitted_at": datetime.now(timezone.utc).isoformat(), "team_strength": d.settings["strength"], "used_by": "the shadow arm intel only", "proven": False}
    return {**body, "record_sha256": V.digest(body)}


def main(argv=None):
    from zz_agent_tools import write
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--root", default=str(V.ROOT))
    p.add_argument("--study", action="store_true")
    p.add_argument("--fit", action="store_true")
    p.add_argument("--out", help="where --study writes (default research/v65_1)")
    args = p.parse_args(argv)
    made = None
    if args.study:
        import v65_1_report
        found, made = study(args.root)
        target = Path(args.out or FOLDER)
        write(target / "results.json", found)
        (target / "REPORT.md").write_text(v65_1_report.study(found), encoding="utf-8")
    if args.fit:
        got = weights(args.root, made=made)
        write(Path(args.root) / "v65_1" / "candidates" / f"{got['through_day']}.json", got)
        print(json.dumps({k: got[k] for k in ("matches", "from_day", "through_day", "strength", "history_matches")}))


if __name__ == "__main__":
    main()
