"""V67's training and tests on finished matches. Offline: it reads stored files, asks no provider and changes no engine.

    python research/v67/replay.py data work/v67 --study      every test, results.json and REPORT.md
    python research/v67/replay.py data work/v67 --fit        the three settings files of data/v67 as candidates only

The rules were written into ``protocol.json`` before the tables were made. Two things are said there plainly: the days had
been looked at by earlier versions, and an old result counts as known three hours after kickoff because the archive does
not say when each became known. Everything here is a replay. Nothing here is a live result.

Every forecast is frozen an hour before its kickoff and uses results that had arrived by then (``in_time``). The equation is
fitted again at the start of each month, the rate tables each week. A range draws whole Sydney days again.

Until 29 December 2026 ``walk_features`` learned each match right after it was forecast, in the order of kickoff. A match then
knew the final score of every match listed before it, also of one that started at the same minute or was still being played.
``fault=True`` keeps that order so that the difference can be measured. Nothing else uses it.
"""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from multiprocessing import Pool
import os
from pathlib import Path
import pickle
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import v64_model as M                                       # noqa: E402
import v67_config as C                                      # noqa: E402
import v67_football as F                                    # noqa: E402
import v67_market as K                                      # noqa: E402
import v67_math as X                                        # noqa: E402

RULES = json.loads((HERE / "protocol.json").read_text(encoding="utf-8"))
STRENGTH, SHAPE = RULES["strength"], RULES["shape"]
KNOWN_AFTER = 3*3600                         # a result without a genuine receipt counts as known this long after kickoff
GENUINE = 48*3600                            # a receipt later than this after kickoff belongs to a bulk download, not to the result
FROZEN = 3600                                # every replayed forecast is frozen this long before its own kickoff
RIDGE, LEAST = RULES["ridge"], RULES["least_matches"]
MONTHS = [C.utc(f"{y}-{m:02d}-01T00:00:00Z").timestamp() for y in (2025, 2026) for m in range(1, 13) if (y, m) >= (2025, 10)]


FOOTBALL = ("research/v67/replay.py", "v67_football.py", "v67_players.py", "v64_model.py", "v66_model.py", "v66_data.py")
MARKET = ("v67_market.py", "v62_prices.py", "v63_inputs.py", "v64_model.py", "v64_data.py", "v53_market.py")


def kept(path, make, uses=FOOTBALL):
    """A saved step. It is made again when any file it was made with has changed: an old cache never outlives a repair."""
    mark = hashlib.sha256(b"".join((HERE.parents[1] / name).read_bytes() for name in uses)).hexdigest()
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        old, got = pickle.loads(path.read_bytes())
        if old == mark:
            return got
    except (OSError, ValueError, TypeError, EOFError, pickle.UnpicklingError):
        pass
    got = make()
    path.write_bytes(pickle.dumps((mark, got)))
    return got


# ------------------------------------------------------------------ the football side

def past_rows(root):
    """All verified results, oldest first. The first number is when each became known: its genuine receipt where the archive
    has one from within 48 hours of kickoff, otherwise three hours after kickoff, which is an assumption (``assumed``)."""
    now = datetime.now(timezone.utc)
    rows, _ = F.results(root, now)
    final, first = {r[2]: tuple(r[1:8]) for r in rows}, {}
    for o in F.raw.history(root, now)[0]:
        if final.get(o[2]) == tuple(o[1:8]):
            first[o[2]] = min(o[0], first.get(o[2], math.inf))
    known = lambda r: first[r[2]] if first.get(r[2], math.inf) - r[1] <= GENUINE else r[1] + KNOWN_AFTER       # noqa: E731
    return [(known(r), *r[1:8], None, None) for r in rows]


def assumed(row):
    """Is this row's time of arrival an assumption and not a receipt?"""
    return row[0] == row[1] + KNOWN_AFTER


def frozen(row):
    return row[1] - FROZEN


def in_time(rows, start, cutoff=frozen):
    """Every step in the order in which it could really happen: ("learn", row) when its result had arrived, ("ask", row) at its
    own cutoff. A result that arrives after a cutoff is learned after that forecast, whatever the two kickoffs are."""
    steps = [(r[0], 0, r[1], r[2], r) for r in rows] + [(cutoff(r), 1, r[1], r[2], r) for r in rows if r[1] >= start]
    for _, ask, _, _, r in sorted(steps, key=lambda x: x[:4]):
        yield ("ask" if ask else "learn"), r


def by_kickoff(rows, start):
    """The faulty order of the first replay. See the note at the top."""
    for r in rows:
        if r[1] >= start:
            yield "ask", r
        yield "learn", r


def walk_features(root, rows, start, watch=None, *, cutoff=frozen, fault=False, extra=None):
    """[(row, Strength.rates, features, players)] of every match from ``start``, in the order of kickoff. Each is worked out
    from the results that had arrived by ``cutoff(row)``. ``extra``: measured statistics, {} for none."""
    extra, past, out = F.statistics(root, datetime.now(timezone.utc)) if extra is None else extra, F.Past(STRENGTH), []
    for step, r in by_kickoff(rows, start) if fault else in_time(rows, start, cutoff):
        if step == "ask":
            seen = past.model.rates(r[3], r[4], r[7], F.day_number(r[1]))
            out.append((r, seen, past.features(r[3], r[4], r[7], F.day_number(r[1])), watch.before(r) if watch else None))
            continue
        expected = past.learn(F.model_form(r, extra))
        if watch:
            watch.learn(r, expected)
    return sorted(out, key=lambda x: (x[0][1], x[0][2]))


def walk_tables(rows, start):
    """{fixture: {half-life: rates}} with the three tables fitted again each Sydney week."""
    kicks, out = np.array([r[1] for r in rows]), {}
    week = C.stamp(start).astimezone(C.SYDNEY).replace(hour=0, minute=0, second=0, microsecond=0)
    while week.timestamp() < rows[-1][1]:
        cut, end = week.timestamp(), (week + timedelta(days=7)).timestamp()
        week += timedelta(days=7)
        games = rows[np.searchsorted(kicks, cut): np.searchsorted(kicks, end)]
        if not games:
            continue
        tables = F.fits([r for r in rows[:np.searchsorted(kicks, cut)] if r[0] <= cut], cut)
        for r in games:
            row = {}
            for name, fit in tables.items():
                a, b = fit.rates({"h": r[3], "a": r[4], "l": r[7]})
                row[name] = (a["mu"], b["mu"], a["shape"], b["shape"])
            out[r[2]] = row, min(len(tables["all"].hist.get(t, ())) for t in r[3:5])
    return out


def solve(D, goals, ridge, start=None, offset=0.):
    """Poisson regression with a ridge on everything after the base columns, in standard units. Convex: one answer."""
    size = D.std(0)
    size[size == 0] = 1
    Z, pull, b = D/size, np.full(D.shape[1], float(ridge)), np.zeros(D.shape[1]) if start is None else start*size
    pull[:min(len(F.BASE), len(pull))] = .01
    if start is None and D.shape[1] >= 3:
        b[2] = size[2]
    for _ in range(40):
        mu = np.exp(np.clip(offset + Z@b, -4, 2.5))
        move = np.linalg.solve((Z*mu[:, None]).T@Z + np.diag(pull), Z.T@(goals - mu) - pull*b)
        b = b + np.clip(move, -1, 1)
        if np.abs(move).max() < 1e-10:
            break
    return b/size


class Football:
    """The walk-forward football forecasts of every match since the first test month."""

    def __init__(self, root, work, watch=None, *, name="features", **how):
        """``name`` and ``how``: another walk over the same results, kept under its own name (``walk_features``)."""
        rows = kept(work / "rows.pkl", lambda: past_rows(root))
        start = C.utc("2025-07-07T00:00:00+10:00").timestamp()
        walked = kept(work / f"{name}.pkl", lambda: walk_features(root, rows, start, watch() if callable(watch) else watch, **how))
        tables = kept(work / "tables.pkl", lambda: walk_tables(rows, start))
        got = [(r, s, f, w, *tables[r[2]]) for r, s, f, w in walked if r[2] in tables]
        self.all = rows
        self.rows = [g[0] for g in got]
        self.seen = np.array([g[4 + 1] for g in got])
        self.watch = [g[3] for g in got]
        self.D = np.array([F.design(s, t, f) for _, s, f, _, t, _ in got])        # (matches, 2, columns)
        self.old = np.array([[*t["all"][:2], *t["365"][:4]] for *_, t, _ in got])
        self.t, self.known = np.array([r[1] for r in self.rows]), np.array([r[0] for r in self.rows])
        self.goals = np.array([[r[5], r[6]] for r in self.rows], dtype=float)
        self.day = np.array([C.sydney_day(C.stamp(r[1])) for r in self.rows])
        self.at = {r[2]: i for i, r in enumerate(self.rows)}
        self.ok = self.seen >= LEAST

    def forecast(self, columns=None, ridge=RIDGE):
        """Goal rates of every test match, each month with coefficients from the matches before it."""
        D = self.D if columns is None else self.D[:, :, columns]
        out, b = np.full((len(D), 2), np.nan), None
        for low, high in zip(MONTHS, [*MONTHS[1:], 1e12]):
            past, held = self.ok & (self.known < low), (self.t >= low) & (self.t < high)
            if not held.any():
                continue
            b = solve(D[past].reshape(-1, D.shape[2]), np.minimum(self.goals[past], 6).ravel(), ridge, b)
            out[held] = np.exp(D[held]@b).clip(.05, 7)
        return out

    def final(self, ridge=RIDGE):
        return solve(self.D[self.ok].reshape(-1, self.D.shape[2]), np.minimum(self.goals[self.ok], 6).ravel(), ridge)


def grids(rates, shape=SHAPE, poisson=False):
    lh, la = rates[:, 0], rates[:, 1]
    ph, pa = (M.poisson(x) if poisson else M.negative_binomial(x, shape["size"]) for x in (lh, la))
    q = ph[:, :, None]*pa[:, None, :]
    q = q if poisson else M.dixon_coles(q, lh, la, shape["rho"])
    return q/q.sum((1, 2), keepdims=True)


def loss(q, goals):
    i, j = np.minimum(goals, 10).astype(int).T
    return -np.log(np.maximum(q[np.arange(len(q)), i, j], 1e-12))


def spread(gain, days, level=.05, draws=4000):
    """Mean and range of a gain per match. Whole days are drawn again."""
    names, at = np.unique(days, return_inverse=True)
    out = {"mean": round(float(np.mean(gain)), 5), "low": None, "high": None, "matches": len(gain), "days": len(names)}
    if len(names) > 1:
        total, count = np.bincount(at, gain), np.bincount(at)
        pick = np.random.default_rng(67).integers(0, len(names), (draws, len(names)))
        low, high = np.quantile(total[pick].sum(1)/count[pick].sum(1), [level/2, 1 - level/2])
        out.update(low=round(float(low), 5), high=round(float(high), 5))
    return out


def measure(q, goals):
    n, at = len(q), np.minimum(goals, 10).astype(int)
    own = q[np.arange(n), at[:, 0], at[:, 1]]
    flat = np.where(X.EXACT, q, 0).reshape(n, -1)
    order = np.argsort(-flat, 1, kind="stable")[:, :5]
    real = at[:, 0]*X.G + at[:, 1]
    wdl = np.stack([q[:, X.SIDES[k]].sum(1) for k in ("home", "draw", "away")], 1)
    won = np.where(at[:, 0] > at[:, 1], 0, np.where(at[:, 0] == at[:, 1], 1, 2))
    return {"matches": n, "log_loss": round(float(-np.log(np.maximum(own, 1e-12)).mean()), 5), "brier": round(float((1 - 2*own + (q**2).sum((1, 2))).mean()), 5),
            "exact": round(float((order[:, 0] == real).mean()), 4), "in_five": round(float((order == real[:, None]).any(1).mean()), 4),
            "result": round(float((wdl.argmax(1) == won).mean()), 4), "result_log_loss": round(float(-np.log(np.maximum(wdl[np.arange(n), won], 1e-12)).mean()), 5)}


# ------------------------------------------------------------------ bias

def bias(q, goals, where=None):
    """Said against seen: how often each score and event was forecast, added up over all matches, and how often it came."""
    q, goals = (q, goals) if where is None else (q[where], goals[where])
    n, h, a = len(q), goals[:, 0].astype(int), goals[:, 1].astype(int)
    hh, aa = np.minimum(h, 10), np.minimum(a, 10)
    out = {}
    for s in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 0), (0, 2), (2, 1), (1, 2), (2, 2), (3, 0), (0, 3), (3, 1), (1, 3)):
        out[X.text(s)] = (float(q[:, s[0], s[1]].sum()), int(((h == s[0]) & (a == s[1])).sum()))
    events = {"home win": X.H > X.A, "draw": X.H == X.A, "away win": X.H < X.A, "home clean sheet": X.A == 0, "away clean sheet": X.H == 0, "both score": (X.H > 0) & (X.A > 0),
              "four or more goals": X.H + X.A >= 4, "home three or more": X.H >= 3, "away three or more": X.A >= 3, "away two or more": X.A >= 2}
    for name, mask in events.items():
        out[name] = (float(q[:, mask].sum()), int(mask[hh, aa].sum()))
    table = {k: {"said": round(p/n, 4), "seen": round(c/n, 4), "z": round((c - p)/math.sqrt(max(p*(1 - p/n), 1e-9)), 1)} for k, (p, c) in out.items()}
    top = Counter(X.text(divmod(int(k), X.G)) for k in np.where(X.EXACT, q, 0).reshape(n, -1).argmax(1))
    return {"matches": n, "table": table, "goals": {"home": [round(float((q*X.H).sum()/n), 4), round(float(h.mean()), 4)], "away": [round(float((q*X.A).sum()/n), 4), round(float(a.mean()), 4)]},
            "likeliest_score_was": {k: round(c/n, 4) for k, c in top.most_common(8)}}


# ------------------------------------------------------------------ the bookmakers' side

LEADS = {"last": 0, "6 h": 6, "24 h": 24}
_ROOT = _SET = None


def _start(root, settings):
    global _ROOT, _SET
    _ROOT, _SET = Path(root), settings


def _prices(r):
    """Engine M's answer for a finished match at the last moments a lock would have accepted."""
    fid, kickoff = str(r[2]), C.stamp(r[1])
    fixture, saved, out = {"fixture_id": fid, "kickoff_utc": kickoff.isoformat()}, K.answers(_ROOT, fid), {}
    stamps = set()
    for q in K.quotes(_ROOT, fid):
        try:
            stamps.add(C.utc(q["observed_at_utc"]))
        except C.BAD:
            continue
    for name, hours in LEADS.items():
        for at in [s for s in sorted(stamps, reverse=True) if (kickoff - s).total_seconds() >= max(hours*3600, 60)][:6]:
            got, _ = K.answer(_ROOT, fixture, at + timedelta(seconds=30), _SET, saved)
            if got:
                shape, method = _SET["shape"], {}
                for margin in ("shin", "power"):
                    parts = K.readings(list(got["lists"].values()), list(got["goal_lists"].values()), shape, margin)[0]
                    method.update({(margin, k): q.astype(np.float32) for k, q in parts.items()})
                out[name] = {"parts": method, "quoted": got["quoted"], "hours": (kickoff - at).total_seconds()/3600, "books": len(got["lists"]), "age": got["age_minutes"]}
                break
    return r[2], out


def with_prices(root, rows, settings):
    names = {p.name for p in (Path(root) / "v47_pro_five" / "odds").iterdir()} | {p.name for p in (Path(root) / "v24_market_catalog" / "fixtures").iterdir()}
    todo = [r for r in rows if str(r[2]) in names]
    with Pool(max(os.cpu_count() or 1, 1), _start, (str(root), settings)) as pool:
        return {k: v for k, v in pool.imap_unordered(_prices, todo, 10) if v}


def pool(parts, share, method="shin"):
    z = share*np.log(np.maximum(parts[method, "scores"], 1e-15)) + (1 - share)*np.log(np.maximum(parts[method, "goals"], 1e-15))
    q = np.exp(z - z.max((1, 2), keepdims=True))
    return q/q.sum((1, 2), keepdims=True)


def combined(f, m, quoted, w):
    """``v67_math.combine`` for many matches. ``w`` may be 0 or 1 here, as a benchmark only."""
    inside = np.where(quoted, m, 0).sum((1, 2))[:, None, None]
    held = np.where(quoted, f, 0).sum((1, 2))[:, None, None]
    q = np.where(quoted, (1 - w)*f + w*held*m/inside, f)
    return q/q.sum((1, 2), keepdims=True)


class Both:
    """Matches with both engines at one lead. Engine F's grid uses only matches that were over three hours earlier."""

    def __init__(self, foot, rates, found, lead):
        ids = [i for i in sorted(found) if lead in found[i] and i in foot.at and foot.ok[foot.at[i]] and np.isfinite(rates[foot.at[i], 0])]
        at = np.array([foot.at[i] for i in ids])
        order = np.argsort(foot.t[at], kind="stable")
        ids, at = [ids[i] for i in order], at[order]
        rec = [found[i][lead] for i in ids]
        self.ids, self.rows, self.t, self.day, self.goals, self.known = ids, [foot.rows[i] for i in at], foot.t[at], foot.day[at], foot.goals[at], foot.known[at]
        self.F, self.quoted = grids(rates[at]), np.array([r["quoted"] for r in rec])
        self.parts = {k: np.array([r["parts"][k] for r in rec], dtype=float) for k in rec[0]["parts"]}
        self.hours, self.books = np.array([r["hours"] for r in rec]), np.array([r["books"] for r in rec])
        self.M = pool(self.parts, RULES["scores_share"])

    def mixed(self, w):
        return combined(self.F, self.M, self.quoted, w)


def walk_weight(both, ladder=np.linspace(.05, .95, 19), least=200):
    """The bookmakers' weight learned each day from earlier days only, and the grids it gives."""
    table = np.stack([loss(both.mixed(w), both.goals) for w in ladder])
    out, used, tested = np.zeros_like(both.F), {}, np.zeros(len(both.t), dtype=bool)
    for d in sorted(set(both.day)):
        held, start = both.day == d, C.midnight(d).timestamp()
        past = both.known < start
        if past.sum() < least:
            continue
        w = float(ladder[int(np.argmin(table[:, past].sum(1)))])
        used[d], tested = round(w, 2), tested | held
        out[held] = both.mixed(w)[held]
    return out, used, tested


# ------------------------------------------------------------------ doubles

def daily(qs, both_or_foot, idx, worth=None):
    """The best pair of every day under one set of grids, with every five-line strategy graded."""
    out, b = [], both_or_foot
    for d in sorted(set(b.day[idx])):
        here = [i for i in idx[b.day[idx] == d]]
        if len(here) < C.LEAST_MATCHES:
            continue
        rows = [b.rows[i] for i in here]
        use = [qs[i] for i in here]
        pairs, count = X.best_pairs(use, [(r[3], r[4]) for r in rows], None if worth is None else [worth[i] for i in here])
        if not pairs:
            continue
        i, j = (here[k] for k in pairs[0][2:])
        out.append({"day": d, "matches": len(here), "pairs": count, "i": int(i), "j": int(j), **graded(qs[i], qs[j], b.goals[i], b.goals[j])})
    return out


def graded(a, b, first, second):
    real = (tuple(int(min(x, 10)) for x in first), tuple(int(min(x, 10)) for x in second))
    got = X.strategies(a, b)
    rank = X.joint_rank(a, b, *real)[0] if got else None
    return {"rank": rank, "strategies": {k: [round(v["coverage"], 6), [X.text(real[0]), X.text(real[1])] in v["lines"]] for k, v in (got or {}).items()}}


def tally(rows, strategy="A"):
    done = [r["strategies"][strategy] for r in rows if strategy in r["strategies"]]
    hits, n = sum(h for _, h in done), len(done)
    from v66_scoreboard import wilson
    return {"doubles": n, "hits": hits, "rate": round(hits/n, 4) if n else None, "range": wilson(hits, n), "stated": round(sum(c for c, _ in done)/n, 4) if n else None}


def disjoint(both, qs_by_name):
    """All matches of a day paired one after the other by kickoff: every match counts once, so the doubles do not overlap."""
    out = {k: [] for k in qs_by_name}
    for d in sorted(set(both.day)):
        here = np.flatnonzero(both.day == d)
        for i, j in zip(here[::2], here[1::2]):
            if len({*both.rows[i][3:5], *both.rows[j][3:5]}) == 4:
                for k, qs in qs_by_name.items():
                    out[k].append({"day": d, **graded(qs[i], qs[j], both.goals[i], both.goals[j])})
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("root", type=Path)
    p.add_argument("work", type=Path)
    p.add_argument("--study", action="store_true")
    p.add_argument("--fit", action="store_true")
    args = p.parse_args()
    import study                                             # research/v67/study.py: which tables are made and how they are written
    study.main(args)
