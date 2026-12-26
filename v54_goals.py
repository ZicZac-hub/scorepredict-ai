"""V54: score chances from every low-margin goal market (19 Dec 2026).

Bookmakers take about 25-40% margin on exact scores but only 5-10% on win / draw / win,
over / under and both-teams-to-score. Those markets say almost as much about the score, and
until V54 only two over / under lines were used, through an independent Poisson fit.

One game, one cutoff:

1. The newest single capture received by the cutoff with at least ``MIN_BOOKS`` bookmakers on
   both match winner and over / under 2.5. Prices of different captures are never mixed, so a
   bookmaker that left the feed cannot count with an old price.
2. Each bookmaker's margin is removed with Shin's method; the median of the bookmakers is the
   fair chance of each outcome, for every market at least ``MIN_BOOKS`` of them price.
3. A Dixon-Coles goals model (two means and the low-score dependence) is fitted to all of those
   chances at once by least relative entropy.

The result is one more grid the V52 layer can pool with (``w_goals`` in ``v52_model``). Its
weight is learned on earlier settled days; without usable prices the term contributes nothing.
"""
from functools import lru_cache
import json
import math
from pathlib import Path

import numpy as np

VERSION = "v54-goal-lines-v2"
G = 11
MIN_BOOKS = 3
LINES = range(0, 6)                # over / under 0.5 to 5.5
# From this instant on, bookmakers quoting exactly the same prices count as one towards
# MIN_BOOKS: 1xBet and Marathonbet share their over / under list on two matches in three.
# Locks before it replay under the rule they were made with.
DISTINCT_FROM_UTC = "2026-12-19T09:00:00+00:00"
MAX_MARGIN = 0.40                  # a list above this is a broken capture, not a price
RHO_PRIOR = (-0.05, 0.02)          # centre and weight of the mild pull on the dependence term
K = np.arange(G)
_H, _A = np.meshgrid(K, K, indexing="ij")
_LOGFACT = np.array([math.lgamma(i + 1) for i in K])
MASKS = {"1x2": {"home": _H > _A, "draw": _H == _A, "away": _H < _A},
         "btts": {"yes": (_H > 0) & (_A > 0), "no": (_H == 0) | (_A == 0)},
         **{f"over_{n}_5": {"yes": _H + _A > n + 0.5, "no": _H + _A <= n + 0.5} for n in LINES}}


def _v():
    import v47_pro_five
    return v47_pro_five


# ------------------------------------------------------------------ prices

def shin(implied):
    """Fair chances from one bookmaker's implied chances (Shin 1993); None without a margin."""
    x = np.array(list(implied.values()), dtype=float)
    total = float(x.sum())
    if not (1.0 < total <= 1.0 + MAX_MARGIN):
        return None

    def fair(z):
        return (np.sqrt(z * z + 4 * (1 - z) * x * x / total) - z) / (2 * (1 - z))

    lo, hi = 0.0, 0.6
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if fair(mid).sum() > 1 else (lo, mid)
    p = fair((lo + hi) / 2)
    return dict(zip(implied, (p / p.sum()).tolist()))


def _price(value):
    if isinstance(value, bool):
        return None
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) and value > 1 else None


def book_markets(kinds, latest=None):
    """{market: {outcome: price}} of one bookmaker; only complete markets updated by ``latest``."""
    out = {}
    for kind, entry in (kinds or {}).items():
        if not isinstance(entry, dict):
            continue
        if latest is not None:
            try:
                if _v().utc(entry["update_utc"]) > latest:
                    continue
            except (KeyError, *_v().BAD):
                continue
        prices = {" ".join(str(k).casefold().split()): _price(x) for k, x in (entry.get("prices") or {}).items()}
        wanted = {}
        if kind == "1x2":
            wanted["1x2"] = {k: prices.get(k) for k in ("home", "draw", "away")}
        elif kind == "btts":
            wanted["btts"] = {k: prices.get(k) for k in ("yes", "no")}
        elif kind == "over_under":
            for n in LINES:
                wanted[f"over_{n}_5"] = {"yes": prices.get(f"over {n}.5"), "no": prices.get(f"under {n}.5")}
        out.update({m: p for m, p in wanted.items() if all(p.values())})
    return out


def consensus(markets, latest=None, distinct=True):
    """Median fair chance per market of one capture, or None when it is too thin. ``distinct``:
    a market needs ``MIN_BOOKS`` different price lists, not just as many bookmakers' names."""
    fair, lists = {}, {}
    for book, kinds in sorted((markets or {}).items()):
        for market, prices in book_markets(kinds, latest).items():
            p = shin({k: 1 / x for k, x in prices.items()})
            if p:
                fair.setdefault(market, {})[book] = p
                lists.setdefault(market, set()).add(tuple(sorted(prices.items())))
    out = {}
    for market, books in fair.items():
        if (len(lists[market]) if distinct else len(books)) < MIN_BOOKS:
            continue
        med = {k: float(np.median([p[k] for p in books.values()])) for k in MASKS[market]}
        total = sum(med.values())
        out[market] = {k: v / total for k, v in med.items()}
    if "1x2" not in out or "over_2_5" not in out:
        return None
    return {"fair": out, "bookmakers": {m: len(fair[m]) for m in out}}


# ------------------------------------------------------------------ goals model

def dixon_coles(home, away, rho):
    g = np.outer(np.exp(-home + K * math.log(home) - _LOGFACT), np.exp(-away + K * math.log(away) - _LOGFACT))
    g[0, 0] *= max(1 - home * away * rho, 1e-6)
    g[0, 1] *= max(1 + home * rho, 1e-6)
    g[1, 0] *= max(1 + away * rho, 1e-6)
    g[1, 1] *= max(1 - rho, 1e-6)
    return g / g.sum()


def _entropy(x, fair):
    g = dixon_coles(math.exp(x[0]), math.exp(x[1]), x[2])
    out = 0.0
    for market, chances in fair.items():
        for outcome, p in chances.items():
            out += p * math.log(max(p, 1e-9) / max(float(g[MASKS[market][outcome]].sum()), 1e-9))
    return out


def fit(fair):
    """(home mean, away mean, dependence, relative entropy left) by Nelder-Mead; deterministic."""
    def cost(x):
        if max(abs(x[0]), abs(x[1])) > 3 or abs(x[2]) > 0.5:
            return 1e6
        return _entropy(x, fair) + RHO_PRIOR[1] * (x[2] - RHO_PRIOR[0]) ** 2

    start = np.array([0.2, 0.05, RHO_PRIOR[0]])
    points = [start] + [start + step for step in np.diag([0.15, 0.15, 0.05])]
    values = [cost(x) for x in points]
    for _ in range(160):
        order = np.argsort(values, kind="stable")
        points, values = [points[i] for i in order], [values[i] for i in order]
        if values[-1] - values[0] < 1e-10:
            break
        centre = np.mean(points[:-1], axis=0)
        move = centre - points[-1]
        trial = centre + move
        value = cost(trial)
        if value < values[0]:
            further = centre + 2 * move
            far = cost(further)
            points[-1], values[-1] = (further, far) if far < value else (trial, value)
        elif value < values[-2]:
            points[-1], values[-1] = trial, value
        else:
            inner = centre - 0.5 * move
            near = cost(inner)
            if near < values[-1]:
                points[-1], values[-1] = inner, near
            else:
                points = [points[0]] + [points[0] + 0.5 * (x - points[0]) for x in points[1:]]
                values = [values[0]] + [cost(x) for x in points[1:]]
    x = points[int(np.argmin(values))]
    return math.exp(x[0]), math.exp(x[1]), float(x[2]), _entropy(x, fair)


@lru_cache(maxsize=20000)
def _solved(key):
    return fit({market: dict(chances) for market, chances in key})


def solve(found):
    """{"grid", "home_goals", ...} for one consensus; None stays None."""
    if not found:
        return None
    home, away, rho, left = _solved(tuple((m, tuple(sorted(c.items()))) for m, c in sorted(found["fair"].items())))
    grid = dixon_coles(home, away, rho)
    if not np.all(np.isfinite(grid)):
        return None
    return {"version": VERSION, "grid": grid, "home_goals": round(home, 4), "away_goals": round(away, 4),
            "dependence": round(rho, 4), "misfit": round(left, 6), "markets": dict(sorted(found["bookmakers"].items()))}


def used_in(legs):
    """How many legs of a frozen record or preview used the goal-line grid."""
    return sum(bool(((leg.get("v52_layer") or {}).get("goal_lines") or {}).get("used")) for leg in legs)


def engine_name(legs, v525=False):
    """The engine behind one official double, named the same way everywhere."""
    return "V52.5" if v525 else "V54" if used_in(legs) else "V52"


# ------------------------------------------------------------------ one game

def _captures(root, fixture_id):
    v = _v()
    for path in sorted((Path(root) / v.OUT_NAME / "odds" / str(fixture_id)).glob("*.json")):
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(rec, dict) and rec.get("other_markets") and str(rec.get("fixture_id")) == str(fixture_id):
                yield v.utc(rec["observed_at_utc"]), rec
        except (OSError, *v.BAD):
            continue


def _same_kickoff(rec, kickoff):
    """A list captured for another kickoff time belongs to a match that has since been moved."""
    v = _v()
    for q in rec.get("correct_score_market_quotes") or []:
        try:
            return abs((v.utc(q["kickoff_utc"]) - kickoff).total_seconds()) <= 300
        except (KeyError, TypeError, *v.BAD):
            continue
    return True


def at_lock(root, fixture_id, *, cutoff, kickoff, distinct=None, support=None):
    """The goal-line grid a decision at ``cutoff`` may use, from captures received by then.

    ``support``: only the lists accepted by the official input rule (``v63_inputs.gather``), still one
    capture at a time. Without it, captures of the last 48 hours, as every earlier lock and replay."""
    v = _v()
    cutoff, kickoff = v.utc(cutoff), v.utc(kickoff)
    if not cutoff < kickoff:
        return None
    distinct = cutoff >= v.utc(DISTINCT_FROM_UTC) if distinct is None else distinct
    if support is not None:
        usable = [(seen, {"other_markets": books}) for seen, _, books in support["captures"]]
    else:
        usable = [(seen, rec) for seen, rec in _captures(root, fixture_id)
                  if seen <= cutoff and cutoff - seen <= v.MAX_QUOTE_AGE and _same_kickoff(rec, kickoff)]
    for seen, rec in sorted(usable, key=lambda x: x[0], reverse=True):
        out = solve(consensus(rec["other_markets"], latest=seen, distinct=distinct))
        if out:
            return dict(out, observed_at_utc=seen.isoformat())
    return None


def settled(root, rows, *, lead=None):
    """{fixture id: goal-line result} for settled games, as the lock ``lead`` before kickoff saw it.

    Live games use their own captures; archived games their bookmakers' publication times. The
    weights learned here serve coming locks, so every game is read under the rule those locks use
    (``distinct``), not the one in force on its own day. Frozen locks replay through ``at_lock``."""
    import v47_archive as A
    import v53_replay as P
    v, lead, archive = _v(), lead or P.LEAD, {}
    if any(r.get("source") == "archive" for r in rows):
        for path in sorted((A._dir(root) / "odds").glob("*.json")):
            archive.update((A._read(path, {}) or {}).get("fixtures") or {})
    out = {}
    for r in rows:
        fid, kickoff = str(r["fixture_id"]), v.utc(r["kickoff_utc"])
        try:
            if r.get("source") == "archive":
                found = solve(consensus((archive.get(fid) or {}).get("markets"), latest=kickoff - lead))
            else:
                found = at_lock(root, fid, cutoff=kickoff - lead, kickoff=kickoff, distinct=True)
        except (*v.BAD, ArithmeticError):
            found = None
        if found:
            out[fid] = found
    return out
