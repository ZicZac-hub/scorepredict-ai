"""V51 exact-score research: score-distribution calibration, score models, five-line
selection and daily pair selection (research only: writes no pick, changes no weight).

Everything is chronological. A method that learns anything (a calibration, a
weight, a fitted model) learns it from Sydney days strictly before the day it
is scored on, and the final segment (the FINAL_DAYS most recent settled days)
is never used to choose anything here.

Data: every settled, priced senior league game the app recorded (``v51_research.settled``):
bookmaker exact-score probabilities captured before kickoff and the verified
90-minute score. Five-double results come from the live-policy replay
(``v51_replay``): one pair per Sydney day, the same decision cutoff, bookmaker
eligibility, evidence gate and ranking as the live code.
"""
from collections import defaultdict
import math

import numpy as np

import v51_model as M

FINAL_DAYS = 7
SCORES = [(h, a) for h in range(5) for a in range(5)]
OTHER = "other"


def label(cell):
    return f"{cell[0]}-{cell[1]}"


def matrix(probs):
    return M.to_matrix(probs)


# --------------------------------------------------------------- 1. calibration diagnostics

def _cell_prob(m, cell):
    if cell == OTHER:
        return float(m[5:, :].sum() + m[:5, 5:].sum())
    return float(m[cell])


def _actual_cell(actual):
    h, a = actual
    return (h, a) if h < 5 and a < 5 else OTHER


def scoreline_calibration(items):
    """Predicted against observed count for every scoreline up to 4-4 and 'other'.

    ``items``: [(grid, actual)]. z is the binomial z-score of observed minus expected.
    """
    out = []
    for cell in SCORES + [OTHER]:
        ps = np.array([_cell_prob(m, cell) for m, _ in items])
        obs = sum(_actual_cell(a) == cell for _, a in items)
        exp = float(ps.sum())
        var = float((ps * (1 - ps)).sum())
        out.append({"score": cell if cell == OTHER else label(cell), "expected": round(exp, 2), "observed": int(obs),
                    "ratio": round(obs / exp, 3) if exp > 0 else None,
                    "z": round((obs - exp) / math.sqrt(var), 2) if var > 0 else None})
    return out


def _dist(items, fn, keys):
    exp = defaultdict(float)
    obs = defaultdict(int)
    for m, actual in items:
        for h in range(M.G):
            for a in range(M.G):
                exp[fn(h, a)] += float(m[h, a])
        obs[fn(*actual)] += 1
    out = []
    for k in keys:
        e, o = exp[k], obs[k]
        p = e / len(items) if items else 0
        var = len(items) * p * (1 - p)
        out.append({"bucket": k, "expected": round(e, 2), "observed": o,
                    "ratio": round(o / e, 3) if e > 0 else None,
                    "z": round((o - e) / math.sqrt(var), 2) if var > 0 else None})
    return out


def total_goals(items):
    return _dist(items, lambda h, a: min(h + a, 6), list(range(7)))


def margins(items):
    def f(h, a):
        d = h - a
        if d == 0:
            return "draw" if h <= 1 else "draw 2-2+"
        side = "home" if d > 0 else "away"
        return f"{side} by {min(abs(d), 4)}{'+' if abs(d) >= 4 else ''}"
    keys = ["draw", "draw 2-2+"] + [f"{s} by {k}" for s in ("home", "away") for k in ("1", "2", "3", "4+")]
    return _dist(items, f, keys)


def match_events(items):
    """Both teams scoring, clean-sheet wins, home / away goals 0..4+."""
    out = _dist(items, lambda h, a: "both score" if h and a else "not both", ["both score", "not both"])
    out += _dist(items, lambda h, a: ("clean-sheet home win" if h > a and a == 0 else
                                      "clean-sheet away win" if a > h and h == 0 else "other"),
                 ["clean-sheet home win", "clean-sheet away win"])
    out += _dist(items, lambda h, a: f"home {min(h, 4)}{'+' if h >= 4 else ''} goals",
                 [f"home {k} goals" for k in ("0", "1", "2", "3", "4+")])
    out += _dist(items, lambda h, a: f"away {min(a, 4)}{'+' if a >= 4 else ''} goals",
                 [f"away {k} goals" for k in ("0", "1", "2", "3", "4+")])
    return out


def rank_profile(items, ks=(1, 3, 5, 7, 10)):
    """How often the real score is among the grid's k most likely: expected against observed."""
    out = []
    for k in ks:
        exp = obs = 0.0
        for m, actual in items:
            flat = np.sort(m.ravel())[::-1]
            exp += float(flat[:k].sum())
            thr = flat[k - 1]
            obs += float(m[min(actual[0], M.G - 1), min(actual[1], M.G - 1)] >= thr)
        out.append({"top_k": k, "expected_share": round(exp / len(items), 4),
                    "observed_share": round(obs / len(items), 4), "games": len(items)})
    return out


def favourite_bucket(m):
    h, d, a = M.outcome(m)
    fav = max(h, a)
    side = "home" if h >= a else "away"
    if fav < 0.45:
        return "balanced"
    if fav < 0.60:
        return f"{side} favourite"
    return f"{side} strong favourite"


def calibration_report(rows, grid_of):
    """All the distribution checks for one grid, overall and by match type and competition."""
    items = [(grid_of(r), r["actual"]) for r in rows]
    out = {"games": len(items), "scorelines": scoreline_calibration(items), "total_goals": total_goals(items),
           "margins": margins(items), "events": match_events(items), "rank": rank_profile(items)}
    by_type = defaultdict(list)
    for (m, a), r in zip(items, rows):
        by_type[favourite_bucket(m)].append((m, a))
    out["by_match_type"] = {k: {"games": len(v), "total_goals": total_goals(v), "margins": margins(v),
                                "rank": rank_profile(v, (1, 5))} for k, v in sorted(by_type.items())}
    by_comp = defaultdict(list)
    for (m, a), r in zip(items, rows):
        by_comp["big" if r["big"] else "other"].append((m, a))
    out["by_competition"] = {k: {"games": len(v), "scorelines": scoreline_calibration(v), "total_goals": total_goals(v),
                                 "margins": margins(v)} for k, v in sorted(by_comp.items())}
    leagues = defaultdict(list)
    for (m, a), r in zip(items, rows):
        leagues[r["league_id"]].append((m, a))
    out["leagues_total_goals"] = []
    for lid, v in leagues.items():
        if len(v) >= 25:
            mean_exp = float(np.mean([M.expected_goals(m)[0] + M.expected_goals(m)[1] for m, _ in v]))
            mean_obs = float(np.mean([a[0] + a[1] for _, a in v]))
            sd = float(np.std([a[0] + a[1] for _, a in v])) / math.sqrt(len(v))
            out["leagues_total_goals"].append({"league_id": lid, "games": len(v), "expected_goals": round(mean_exp, 3),
                                               "observed_goals": round(mean_obs, 3),
                                               "z": round((mean_obs - mean_exp) / sd, 2) if sd > 0 else None})
    out["leagues_total_goals"].sort(key=lambda x: -abs(x["z"] or 0))
    return out


# --------------------------------------------------------------- scoring rules

def log_loss(m, actual):
    return -math.log(max(float(m[min(actual[0], M.G - 1), min(actual[1], M.G - 1)]), 1e-12))


def joint_rank(m1, m2, a1, a2):
    """1-based rank of the real combination among all joint scorelines, and its probability."""
    p = float(m1[min(a1[0], M.G - 1), min(a1[1], M.G - 1)] * m2[min(a2[0], M.G - 1), min(a2[1], M.G - 1)])
    joint = np.outer(m1.ravel(), m2.ravel()).ravel()
    return int((joint > p).sum()) + 1, p


def leg_rank(m, a):
    p = float(m[min(a[0], M.G - 1), min(a[1], M.G - 1)])
    return int((m.ravel() > p).sum()) + 1, p


# --------------------------------------------------------------- 2. score models

_LGAMMA = np.vectorize(math.lgamma)
K = np.arange(M.G)


def _pois(lam):
    lam = max(float(lam), 1e-6)
    v = np.exp(-lam + K * math.log(lam) - _LGAMMA(K + 1))
    return v / v.sum()


def _nb(mu, size):
    mu = max(float(mu), 1e-6)
    if size is None or size > 1e5:
        return _pois(mu)
    lp = (_LGAMMA(K + size) - _LGAMMA(size) - _LGAMMA(K + 1)
          + size * math.log(size / (size + mu)) + K * math.log(mu / (size + mu)))
    v = np.exp(lp)
    return v / v.sum()


def _tau(m, lh, la, rho):
    t = np.ones((M.G, M.G))
    t[0, 0] = max(1 - lh * la * rho, 1e-6)
    t[0, 1] = max(1 + lh * rho, 1e-6)
    t[1, 0] = max(1 + la * rho, 1e-6)
    t[1, 1] = max(1 - rho, 1e-6)
    out = np.maximum(m * t, 1e-12)
    return out / out.sum()


def bivariate_poisson(lh, la, lc):
    """Bivariate Poisson (Karlis-Ntzoufras): X = A + C, Y = B + C, C ~ Poisson(lc)."""
    a, b = max(lh - lc, 1e-6), max(la - lc, 1e-6)
    pa, pb, pc = _pois(a), _pois(b), _pois(lc) if lc > 1e-9 else np.eye(1, M.G, 0).ravel()
    m = np.zeros((M.G, M.G))
    for c in range(M.G):
        if pc[c] < 1e-12:
            continue
        sub = np.outer(pa[:M.G - c], pb[:M.G - c]) * pc[c]
        m[c:, c:] += sub
    return m / m.sum()


def fit_bivariate(market):
    """Same expected goals as the market; the common component matches the market's draw chance."""
    lh, la = M.expected_goals(market)
    draw = float(np.trace(market))
    best = None
    for lc in np.linspace(0.0, 0.9 * min(lh, la), 19):
        m = bivariate_poisson(lh, la, lc)
        err = abs(float(np.trace(m)) - draw)
        if best is None or err < best[0]:
            best = (err, m)
    return best[1]


def _minimize(f, x0, iters=3000, tol=1e-10):
    """Gradient descent with backtracking (Armijo) for the convex fits here; numpy only.

    ``f(x) -> (value, gradient)``. The objectives (multinomial log-likelihood with a
    ridge penalty) are convex, so this reaches the same optimum as L-BFGS.
    """
    x = np.array(x0, dtype=float)
    val, grad = f(x)
    step = 1.0 / max(1.0, float(np.abs(grad).max()))
    for _ in range(iters):
        gnorm = float(grad @ grad)
        if gnorm < tol:
            break
        while True:
            nx = x - step * grad
            nval, ngrad = f(nx)
            if nval <= val - 0.5 * step * gnorm or step < 1e-12:
                break
            step *= 0.5
        if abs(val - nval) < tol * max(1.0, abs(val)):
            x, val, grad = nx, nval, ngrad
            break
        x, val, grad = nx, nval, ngrad
        step *= 1.5
    return x


class Learned:
    """Models with parameters learned from earlier days only (``fit`` then ``grid``)."""

    def __init__(self, kind, ridge=None):
        self.kind, self.ridge = kind, ridge
        self.params = None

    # classes for the cell recalibration: every score up to 3-3, then '4+ for either side'
    @staticmethod
    def cls(h, a):
        return h * 4 + a if h < 4 and a < 4 else 16

    CLS = None

    def fit(self, rows, base):
        mats = np.array([base(r) for r in rows])
        actual = [r["actual"] for r in rows]
        if self.kind in ("cells", "cells_by_total"):
            if Learned.CLS is None:
                Learned.CLS = np.array([[Learned.cls(h, a) for a in range(M.G)] for h in range(M.G)])
            onehot = np.zeros((17, M.G, M.G))
            for c in range(17):
                onehot[c] = Learned.CLS == c
            groups = np.zeros(len(rows), dtype=int)
            if self.kind == "cells_by_total":
                tot = np.array([sum(M.expected_goals(m)) for m in mats])
                groups = np.digitize(tot, [2.45, 2.95])        # low / middle / high expected total
            ng = groups.max() + 1 if self.kind == "cells_by_total" else 1
            ng = 3 if self.kind == "cells_by_total" else 1
            act_cls = np.array([Learned.CLS[min(h, M.G - 1), min(a, M.G - 1)] for h, a in actual])
            lam = self.ridge if self.ridge is not None else 20.0

            def f(beta):
                beta = beta.reshape(ng, 17)
                nll, grad = 0.0, np.zeros_like(beta)
                for g in range(ng):
                    sel = groups == g
                    if not sel.any():
                        continue
                    w = np.exp(beta[g])[Learned.CLS]                    # (G, G)
                    q = mats[sel] * w
                    z = q.sum(axis=(1, 2))
                    mass = np.einsum("nij,cij->nc", q, onehot) / z[:, None]
                    nll += float(np.log(z).sum() - beta[g][act_cls[sel]].sum())
                    grad[g] = mass.sum(axis=0) - np.bincount(act_cls[sel], minlength=17)
                nll += 0.5 * lam * float((beta ** 2).sum())
                grad += lam * beta
                return nll, grad.ravel()
            x = _minimize(f, np.zeros(ng * 17))
            self.params = {"beta": x.reshape(ng, 17), "groups": ng}
        elif self.kind == "league_total":
            # Tilt on total goals per league, partially pooled toward one shared tilt.
            leagues = sorted({r["league_id"] for r in rows}, key=str)
            index = {l: i for i, l in enumerate(leagues)}
            li = np.array([index[r["league_id"]] for r in rows])
            tot = np.add.outer(K, K)
            act_t = np.array([h + a for h, a in actual], dtype=float)
            lam = self.ridge if self.ridge is not None else 30.0

            def f(x):
                g0, d = x[0], x[1:]
                gam = g0 + d[li]
                w = np.exp(gam[:, None, None] * tot[None])
                q = mats * w
                z = q.sum(axis=(1, 2))
                et = (q * tot).sum(axis=(1, 2)) / z
                nll = float(np.log(z).sum() - (gam * act_t).sum()) + 0.5 * lam * float((d ** 2).sum())
                gi = et - act_t
                grad_d = np.bincount(li, weights=gi, minlength=len(leagues)) + lam * d
                return nll, np.concatenate([[gi.sum()], grad_d])
            x = _minimize(f, np.zeros(1 + len(leagues)))
            self.params = {"g0": x[0], "d": dict(zip(leagues, x[1:]))}
        elif self.kind == "nb_size":
            best = None
            for size in (3.0, 5.0, 8.0, 12.0, 20.0, 40.0, 1e9):
                ll = 0.0
                for m, (h, a) in zip(mats, actual):
                    q = _nb_dc(m, size)
                    ll += math.log(max(float(q[min(h, M.G - 1), min(a, M.G - 1)]), 1e-12))
                if best is None or ll > best[0]:
                    best = (ll, size)
            self.params = {"size": best[1]}
        return self

    def grid(self, row, base_m):
        if self.params is None:
            return base_m
        if self.kind in ("cells", "cells_by_total"):
            g = 0
            if self.params["groups"] == 3:
                g = int(np.digitize([sum(M.expected_goals(base_m))], [2.45, 2.95])[0])
            q = base_m * np.exp(self.params["beta"][g])[Learned.CLS]
            return q / q.sum()
        if self.kind == "league_total":
            gam = self.params["g0"] + self.params["d"].get(row["league_id"], 0.0)
            q = base_m * np.exp(gam * np.add.outer(K, K))
            return q / q.sum()
        if self.kind == "nb_size":
            return _nb_dc(base_m, self.params["size"])
        return base_m


def _nb_dc(market, size):
    lh, la = M.expected_goals(market)
    m = np.outer(_nb(lh, size), _nb(la, size))
    rho = 0.0
    # The draw-zone correction that matches the market's 0-0 + 1-1 share.
    target = float(market[0, 0] + market[1, 1])
    for r in np.linspace(-0.2, 0.3, 26):
        t = _tau(m, lh, la, r)
        if abs(float(t[0, 0] + t[1, 1]) - target) < abs(float(_tau(m, lh, la, rho)[0, 0] + _tau(m, lh, la, rho)[1, 1]) - target):
            rho = r
    return _tau(m, lh, la, rho)


# --------------------------------------------------------------- five doubles over all same-day pairs

def top5(m):
    """Five most likely cells and their probabilities (descending)."""
    flat = m.ravel()
    idx = np.argpartition(-flat, 5)[:5]
    idx = idx[np.argsort(-flat[idx])]
    return flat[idx]


def all_pairs_bet1(games):
    """Every pair of games in ``games`` (one Sydney day): observed and expected Bet 1 hits.

    ``games``: [(grid, actual)]. Bet 1 = the five most likely joint lines; the real
    combination is in them only if each leg's real score is in that leg's top five
    and its joint probability reaches the fifth-largest joint line.
    Returns (pairs, hits, expected).
    """
    n = len(games)
    if n < 2:
        return 0, 0.0, 0.0
    T = np.array([top5(m) for m, _ in games])                       # n x 5
    ranks = np.array([leg_rank(m, a)[0] for m, a in games])
    ap = np.array([leg_rank(m, a)[1] for m, a in games])
    iu, ju = np.triu_indices(n, 1)
    prods = T[iu][:, :, None] * T[ju][:, None, :]                   # pairs x 5 x 5
    flat = prods.reshape(len(iu), 25)
    top = -np.sort(-flat, axis=1)[:, :5]
    expected = float(top.sum())
    fifth = top[:, 4]
    ok = (ranks[iu] <= 5) & (ranks[ju] <= 5) & (ap[iu] * ap[ju] >= fifth - 1e-15)
    return len(iu), float(ok.sum()), expected


# --------------------------------------------------------------- walk-forward comparison

FIXED = {
    "market_plain": lambda r, b: M.to_matrix(r["probs_plain"]),
    "v47_calibrated": lambda r, b: M.to_matrix(r["probs"]),
    "v49_smoothed_v51_base": lambda r, b: b,
    "dixon_coles": lambda r, b: r["_dc"],
    "bivariate_poisson": lambda r, b: fit_bivariate(b),
}
LEARNED = {
    "neg_binomial_dc": ("nb_size", None),
    "cell_recalibration": ("cells", 20.0),
    "cell_recalibration_by_total_ml": ("cells_by_total", 20.0),
    "league_total_hierarchical": ("league_total", 30.0),
}
BASELINE = "v49_smoothed_v51_base"


def _bootstrap(diffs, reps=4000, seed=51):
    arr = np.array(diffs, dtype=float)
    if not len(arr):
        return {"days": 0}
    rng = np.random.default_rng(seed)
    means = np.sort([arr[rng.integers(0, len(arr), len(arr))].mean() for _ in range(reps)])
    return {"days": len(arr), "mean": round(float(arr.mean()), 6), "low_95": round(float(means[int(0.025 * reps)]), 6),
            "high_95": round(float(means[int(0.975 * reps) - 1]), 6), "better_days": int((arr > 0).sum()),
            "worse_days": int((arr < 0).sum())}


def model_comparison(rows, *, min_train=500, extra=None, final_days=FINAL_DAYS, nb_sample=800):
    """Walk-forward: every learned model is refitted each day on earlier days only.

    ``extra``: {name: fn(row, base, day) -> grid or None} for models that only cover
    some games (e.g. V51's pooled grid); they are compared on the games they cover.
    """
    import v49_dc_challenger as C
    rows = sorted(rows, key=lambda r: (r["day"], r["kickoff_utc"], r["fixture_id"]))
    base = {}
    for r in rows:
        if r["fixture_id"] not in base:
            sm = C.smooth(r["probs"])
            base[r["fixture_id"]] = M.to_matrix(sm)
            r["_dc"] = M.to_matrix(C.dc_grid(*C.fit_dc(r["probs"])))
    days = sorted({r["day"] for r in rows})
    seen, test_days = 0, []
    for d in days:
        if seen >= min_train:
            test_days.append(d)
        seen += sum(r["day"] == d for r in rows)
    final = set(test_days[-final_days:])
    names = list(FIXED) + list(LEARNED) + list(extra or {})
    per_game = defaultdict(list)          # name -> [(day, fid, logloss, brier, rps, rank<=5, exp_top5)]
    per_day = defaultdict(dict)           # name -> day -> (pairs, hits, expected)
    choices = {}
    for d in test_days:
        train = [r for r in rows if r["day"] < d]
        test = [r for r in rows if r["day"] == d]
        fitted = {}
        for name, (kind, ridge) in LEARNED.items():
            sample = train[-nb_sample:] if kind == "nb_size" else train
            fitted[name] = Learned(kind, ridge).fit(sample, lambda r: base[r["fixture_id"]])
        choices[d] = {n: (float(f.params["size"]) if f.kind == "nb_size" else None) for n, f in fitted.items()}
        grids = defaultdict(dict)
        for r in test:
            b = base[r["fixture_id"]]
            for name, fn in FIXED.items():
                grids[name][r["fixture_id"]] = fn(r, b)
            for name, f in fitted.items():
                grids[name][r["fixture_id"]] = f.grid(r, b)
            for name, fn in (extra or {}).items():
                g = fn(r, b, d)
                if g is not None:
                    grids[name][r["fixture_id"]] = g
        for name in names:
            pool = []
            for r in test:
                m = grids[name].get(r["fixture_id"])
                if m is None:
                    continue
                rk, _ = leg_rank(m, r["actual"])
                per_game[name].append((d, r["fixture_id"], log_loss(m, r["actual"]), M.brier(m, r["actual"]),
                                       M.rps(m, r["actual"]), rk <= 5, float(top5(m).sum())))
                if r["n_books"] >= 4:
                    pool.append((m, r["actual"]))
            per_day[name][d] = all_pairs_bet1(pool)
    return (summarise_models(per_game, per_day, final, test_days, names, extra), choices,
            {"per_game": per_game, "per_day": per_day, "final": final, "test_days": test_days})


def paired_models(raw, a, b, seg="all"):
    """b against a on the same games and pairs, per Sydney day: log loss gain (a - b) and
    Bet 1 all-pairs rate gain (b - a)."""
    final, days = raw["final"], raw["test_days"]
    days = [d for d in days if seg == "all" or ((d in final) == (seg == "final"))]
    ga = {(d, f): ll for d, f, ll, *_ in raw["per_game"][a]}
    by_day = defaultdict(list)
    for d, f, ll, *_ in raw["per_game"][b]:
        if d in days and (d, f) in ga:
            by_day[d].append(ga[(d, f)] - ll)
    rate = []
    for d in days:
        pa, pb = raw["per_day"][a].get(d), raw["per_day"][b].get(d)
        if pa and pb and pa[0] and pa[0] == pb[0]:
            rate.append(pb[1] / pb[0] - pa[1] / pa[0])
    return {"log_loss_gain": _bootstrap([np.mean(v) for v in by_day.values()]),
            "bet1_pair_rate_gain": _bootstrap(rate)}


def summarise_models(per_game, per_day, final, test_days, names, extra):
    out = {"test_days": test_days, "final_days": sorted(final), "models": {}}
    base_games = {(d, f): (ll, b, rp) for d, f, ll, b, rp, _, _ in per_game[BASELINE]}
    for seg in ("development", "final", "all"):
        block = {}
        for name in names:
            g = [x for x in per_game[name] if seg == "all" or ((x[0] in final) == (seg == "final"))]
            if not g:
                continue
            days = [d for d in test_days if seg == "all" or ((d in final) == (seg == "final"))]
            pairs = sum(per_day[name][d][0] for d in days if d in per_day[name])
            hits = sum(per_day[name][d][1] for d in days if d in per_day[name])
            exp = sum(per_day[name][d][2] for d in days if d in per_day[name])
            # Paired with the baseline on the same games, averaged per Sydney day.
            by_day = defaultdict(list)
            for d, f, ll, b, rp, _, _ in g:
                if (d, f) in base_games:
                    by_day[d].append(base_games[(d, f)][0] - ll)       # positive: better than baseline
            pair_rate = defaultdict(list)
            for d in days:
                if d in per_day[name] and per_day[BASELINE].get(d, (0,))[0] and per_day[name][d][0]:
                    pair_rate[d] = (per_day[name][d][1] / per_day[name][d][0]
                                    - per_day[BASELINE][d][1] / per_day[BASELINE][d][0])
            block[name] = {
                "games": len(g), "mean_log_loss": round(float(np.mean([x[2] for x in g])), 5),
                "mean_brier": round(float(np.mean([x[3] for x in g])), 5),
                "mean_rps": round(float(np.mean([x[4] for x in g])), 5),
                "top5_observed": round(float(np.mean([x[5] for x in g])), 4),
                "top5_expected": round(float(np.mean([x[6] for x in g])), 4),
                "pairs": pairs, "bet1_pair_hits": int(hits), "bet1_pair_rate": round(hits / pairs, 5) if pairs else None,
                "bet1_pair_expected_rate": round(exp / pairs, 5) if pairs else None,
                "log_loss_gain_vs_baseline_per_day": _bootstrap([np.mean(v) for v in by_day.values()]),
                "bet1_pair_rate_gain_vs_baseline_per_day": _bootstrap(list(pair_rate.values())),
                "covers_all_games": name not in (extra or {}),
            }
        out["models"][seg] = block
    return out


# --------------------------------------------------------------- 3. five-line selection methods

def _cells(m, k=8):
    flat = m.ravel()
    idx = np.argsort(-flat)[:k]
    return [((i // M.G, i % M.G), float(flat[i])) for i in idx]


def lines_top5(grids, base="v49", k=5):
    a, b = _cells(grids[base][0]), _cells(grids[base][1])
    joint = sorted(((pa * pb, sa, sb) for sa, pa in a for sb, pb in b), key=lambda x: (-x[0], x[1], x[2]))
    return [(sa, sb) for _, sa, sb in joint[:k]]


def lines_diversified(grids, base="v49", cap=2):
    """Top joint lines, no single leg score used in more than ``cap`` lines."""
    a, b = _cells(grids[base][0]), _cells(grids[base][1])
    joint = sorted(((pa * pb, sa, sb) for sa, pa in a for sb, pb in b), key=lambda x: (-x[0], x[1], x[2]))
    used1, used2, out = defaultdict(int), defaultdict(int), []
    for _, sa, sb in joint:
        if used1[sa] < cap and used2[sb] < cap:
            out.append((sa, sb))
            used1[sa] += 1
            used2[sb] += 1
        if len(out) == 5:
            break
    return out


def _margin(c):
    return int(np.sign(c[0] - c[1])) * min(abs(c[0] - c[1]), 3)


def lines_margin(grids, base="v49"):
    """Winning-margin first: each leg limited to its two most likely margins, then top joint lines."""
    out_legs = []
    for m in grids[base]:
        mp = defaultdict(float)
        for h in range(M.G):
            for a in range(M.G):
                mp[_margin((h, a))] += float(m[h, a])
        keep = {x for x, _ in sorted(mp.items(), key=lambda kv: -kv[1])[:2]}
        out_legs.append([(c, p) for c, p in _cells(m, 12) if _margin(c) in keep][:8])
    joint = sorted(((pa * pb, sa, sb) for sa, pa in out_legs[0] for sb, pb in out_legs[1]),
                   key=lambda x: (-x[0], x[1], x[2]))
    return [(sa, sb) for _, sa, sb in joint[:5]]


def _joint_table(grids, names, k=8):
    cands = set()
    for n in names:
        a, b = _cells(grids[n][0], k), _cells(grids[n][1], k)
        cands |= {(sa, sb) for sa, _ in a for sb, _ in b}
    return sorted(cands), {n: np.array([float(grids[n][0][sa] * grids[n][1][sb]) for sa, sb in sorted(cands)])
                           for n in names}


def lines_uncertainty(grids, names):
    """Mean joint chance across plausible models minus one standard deviation."""
    cands, table = _joint_table(grids, names)
    mat = np.array([table[n] for n in names])
    score = mat.mean(axis=0) - mat.std(axis=0)
    order = np.lexsort((np.arange(len(cands)), -score))
    return [cands[i] for i in order[:5]]


def lines_consensus(grids, names):
    """Lowest average rank of the joint line across the models (rank aggregation)."""
    cands, table = _joint_table(grids, names)
    ranks = np.array([np.argsort(np.argsort(-table[n])) for n in names])
    score = ranks.mean(axis=0)
    order = np.lexsort((np.arange(len(cands)), score))
    return [cands[i] for i in order[:5]]


def lines_robust(grids, names):
    """Lines whose worst-case chance across the models is highest (max-min)."""
    cands, table = _joint_table(grids, names)
    score = np.array([table[n] for n in names]).min(axis=0)
    order = np.lexsort((np.arange(len(cands)), -score))
    return [cands[i] for i in order[:5]]


ENSEMBLE = ("v47", "v49", "dc", "nb", "biv")
SELECTION = {
    "top5_joint (live)": lambda g: lines_top5(g, "v49"),
    "calibrated_ranking (V47 grid)": lambda g: lines_top5(g, "v47"),
    "uncertainty_adjusted": lambda g: lines_uncertainty(g, ENSEMBLE),
    "diversified (cap 2)": lambda g: lines_diversified(g, "v49", 2),
    "diversified (cap 3)": lambda g: lines_diversified(g, "v49", 3),
    "winning_margin_first": lambda g: lines_margin(g, "v49"),
    "model_consensus": lambda g: lines_consensus(g, ENSEMBLE),
    "robust_max_min": lambda g: lines_robust(g, ENSEMBLE),
}


def ensemble_grids(r, base, nb_size=12.0):
    return {"v47": M.to_matrix(r["probs"]), "v49": base, "dc": r["_dc"], "nb": _nb_dc(base, nb_size),
            "biv": fit_bivariate(base)}


def selection_comparison(rows, *, pairs_per_day=2500, seed=51, final_days=FINAL_DAYS):
    """Every selection method on the same sampled same-day pairs (eligible games: 4+ bookmakers)."""
    import v49_dc_challenger as C
    rng = np.random.default_rng(seed)
    by_day = defaultdict(list)
    for r in rows:
        if r["n_books"] >= 4:
            by_day[r["day"]].append(r)
    days = sorted(by_day)
    final = set(days[-final_days:])
    per_day = defaultdict(dict)
    for d in days:
        games = by_day[d]
        if len(games) < 2:
            continue
        grids = {}
        for r in games:
            if "_dc" not in r:
                r["_dc"] = M.to_matrix(C.dc_grid(*C.fit_dc(r["probs"])))
            base = M.to_matrix(C.smooth(r["probs"]))
            grids[r["fixture_id"]] = ensemble_grids(r, base)
        iu, ju = np.triu_indices(len(games), 1)
        pick = rng.choice(len(iu), size=min(pairs_per_day, len(iu)), replace=False)
        hits = defaultdict(int)
        cover = defaultdict(float)
        for k in pick:
            ra, rb = games[iu[k]], games[ju[k]]
            g = {n: (grids[ra["fixture_id"]][n], grids[rb["fixture_id"]][n]) for n in ENSEMBLE}
            actual = (tuple(min(x, M.G - 1) for x in ra["actual"]), tuple(min(x, M.G - 1) for x in rb["actual"]))
            for name, fn in SELECTION.items():
                lines = fn(g)
                assert len(lines) == 5 and len(set(lines)) == 5
                hits[name] += actual in lines
                cover[name] += sum(float(g["v49"][0][sa] * g["v49"][1][sb]) for sa, sb in lines)
        for name in SELECTION:
            per_day[name][d] = (len(pick), hits[name], cover[name])
    out = {}
    for seg in ("development", "final", "all"):
        ds = [d for d in days if d in per_day["top5_joint (live)"] and
              (seg == "all" or ((d in final) == (seg == "final")))]
        block = {}
        for name in SELECTION:
            n = sum(per_day[name][d][0] for d in ds)
            h = sum(per_day[name][d][1] for d in ds)
            c = sum(per_day[name][d][2] for d in ds)
            diff = [per_day[name][d][1] / per_day[name][d][0]
                    - per_day["top5_joint (live)"][d][1] / per_day["top5_joint (live)"][d][0] for d in ds]
            block[name] = {"pairs": n, "hits": h, "hit_rate": round(h / n, 5) if n else None,
                           "v49_coverage": round(c / n, 5) if n else None,
                           "gain_vs_live_per_day": _bootstrap(diff)}
        out[seg] = block
    out["days"], out["final_days"] = days, sorted(final)
    return out


# --------------------------------------------------------------- 4. daily pair selection

def _pair_lines(m1, m2):
    T1, T2 = _cells(m1, 5), _cells(m2, 5)
    joint = sorted(((pa * pb, sa, sb) for sa, pa in T1 for sb, pb in T2), key=lambda x: (-x[0], x[1], x[2]))[:10]
    return joint


def daily_selection(rows, *, final_days=FINAL_DAYS, min_reliability_games=200):
    """One pair per Sydney day under several selection rules (same games, same grids).

    Grid: the V51 market base (V49-smoothed). Rules:
      big_v49_rule  - big games, 4+ bookmakers, no 2-0 / 0-2 favourite legs (the live rule)
      big_no_20_rule- the same without the 2-0 / 0-2 exclusion
      world_v49_rule- every league, live leg rules
      world_no_20_rule
      world_8_books - every league, 8+ bookmakers
      world_reliability - every league, coverage scaled by the league's observed / expected
                          top-five rate on earlier days (shrunk to 1)
    Also: for every day, all eligible pairs ranked by coverage, observed against expected
    Bet 1 hits by rank band (does choosing the highest coverage keep its promise?).
    """
    import v49_dc_challenger as C
    by_day = defaultdict(list)
    for r in rows:
        by_day[r["day"]].append(r)
    days = sorted(by_day)
    final = set(days[-final_days:])
    grid = {}
    for r in rows:
        grid[r["fixture_id"]] = M.to_matrix(C.smooth(r["probs"]))
    history = []          # (league, top5 expected, top5 hit) of earlier days
    rules = ("big_v49_rule", "big_no_20_rule", "world_v49_rule", "world_no_20_rule", "world_8_books",
             "world_reliability")
    picks = {k: {} for k in rules}
    bands = defaultdict(lambda: [0, 0.0, 0.0])            # band -> pairs, hits, expected
    band_days = defaultdict(lambda: defaultdict(lambda: [0, 0.0, 0.0]))
    for d in days:
        games = by_day[d]
        # league reliability from earlier days only
        rel = defaultdict(lambda: [0.0, 0.0, 0])
        for lid, e, h in history:
            rel[lid][0] += e
            rel[lid][1] += h
            rel[lid][2] += 1

        def reliability(lid):
            e, h, n = rel[lid]
            prior = 30.0                         # pseudo-games at ratio 1
            return (h + prior * 0.5) / (e + prior * 0.5) if n else 1.0

        def eligible(r, books, rule20):
            if r["n_books"] < books:
                return False
            return not rule20 or C.eligible(r["probs"])

        pools = {"big_v49_rule": [r for r in games if r["big"] and eligible(r, 4, True)],
                 "big_no_20_rule": [r for r in games if r["big"] and eligible(r, 4, False)],
                 "world_v49_rule": [r for r in games if eligible(r, 4, True)],
                 "world_no_20_rule": [r for r in games if eligible(r, 4, False)],
                 "world_8_books": [r for r in games if eligible(r, 8, True)],
                 "world_reliability": [r for r in games if eligible(r, 4, True)]}
        for rule, pool in pools.items():
            best = None
            for i in range(len(pool)):
                for j in range(i + 1, len(pool)):
                    a, b = pool[i], pool[j]
                    if len(set(a["teams"]) | set(b["teams"])) < 4:
                        continue
                    lines = _pair_lines(grid[a["fixture_id"]], grid[b["fixture_id"]])
                    cov = sum(x[0] for x in lines[:5])
                    score = cov
                    if rule == "world_reliability":
                        score = cov * reliability(a["league_id"]) * reliability(b["league_id"])
                    key = (score, -int(a["fixture_id"]) - int(b["fixture_id"]))
                    if best is None or key > best[0]:
                        best = (key, a, b, lines, cov)
            if best:
                _, a, b, lines, cov = best
                actual = (tuple(a["actual"]), tuple(b["actual"]))
                joint = [(sa, sb) for _, sa, sb in lines]
                picks[rule][d] = {"fixtures": [a["fixture_id"], b["fixture_id"]], "coverage5": round(cov, 5),
                                  "coverage10": round(sum(x[0] for x in lines), 5),
                                  "hit5": actual in joint[:5], "hit10": actual in joint[:10]}
        # coverage-rank calibration over all eligible pairs (live leg rules, every league)
        pool = pools["world_v49_rule"]
        scored = []
        for i in range(len(pool)):
            for j in range(i + 1, len(pool)):
                a, b = pool[i], pool[j]
                lines = _pair_lines(grid[a["fixture_id"]], grid[b["fixture_id"]])
                joint = [(sa, sb) for _, sa, sb in lines[:5]]
                scored.append((sum(x[0] for x in lines[:5]), (tuple(a["actual"]), tuple(b["actual"])) in joint))
        scored.sort(key=lambda x: -x[0])
        for k, (cov, hit) in enumerate(scored):
            band = "rank 1" if k == 0 else "ranks 2-10" if k < 10 else "ranks 11-100" if k < 100 else "rank 101+"
            for target in (bands[band], band_days[band][d]):
                target[0] += 1
                target[1] += hit
                target[2] += cov
        for r in games:
            m = grid[r["fixture_id"]]
            history.append((r["league_id"], float(top5(m).sum()), leg_rank(m, r["actual"])[0] <= 5))
    out = {"days": days, "final_days": sorted(final), "rules": {}, "coverage_rank_bands": {}}
    for rule in rules:
        for seg in ("development", "final", "all"):
            ds = [d for d in days if seg == "all" or ((d in final) == (seg == "final"))]
            got = [picks[rule][d] for d in ds if d in picks[rule]]
            base = [picks["big_v49_rule"].get(d) for d in ds]
            diff = [float(picks[rule][d]["hit5"]) - float(picks["big_v49_rule"][d]["hit5"]) for d in ds
                    if d in picks[rule] and d in picks["big_v49_rule"]]
            out["rules"].setdefault(rule, {})[seg] = {
                "slates": len(got), "no_pick": len(ds) - len(got), "bet1_wins": sum(x["hit5"] for x in got),
                "bet2_wins": sum(x["hit10"] for x in got),
                "bet1_expected": round(sum(x["coverage5"] for x in got), 3),
                "bet2_expected": round(sum(x["coverage10"] for x in got), 3),
                "mean_coverage5": round(float(np.mean([x["coverage5"] for x in got])), 4) if got else None,
                "bet1_vs_live_rule_per_day": _bootstrap(diff)}
    for band, (n, h, c) in bands.items():
        rates = [v[1] / v[0] - v[2] / v[0] for d, v in band_days[band].items() if v[0]]
        out["coverage_rank_bands"][band] = {"pairs": n, "observed": round(h / n, 5), "expected": round(c / n, 5),
                                            "observed_minus_expected_per_day": _bootstrap(rates)}
    out["picks"] = picks
    return out


def comfortable_wins(rows, grid_of, edges=(0.0, 0.2, 0.3, 0.4, 0.5, 1.0)):
    """Does the grid know when a comfortable (2+ goal) win is coming? Predicted against observed."""
    out = []
    items = []
    for r in rows:
        m = grid_of(r)
        p2 = sum(float(m[h, a]) for h in range(M.G) for a in range(M.G) if abs(h - a) >= 2)
        items.append((p2, abs(r["actual"][0] - r["actual"][1]) >= 2))
    for lo, hi in zip(edges, edges[1:]):
        sel = [x for x in items if lo <= x[0] < hi]
        if not sel:
            continue
        n = len(sel)
        exp = sum(p for p, _ in sel)
        obs = sum(o for _, o in sel)
        var = sum(p * (1 - p) for p, _ in sel)
        out.append({"predicted_range": [lo, hi], "games": n, "expected": round(exp / n, 4),
                    "observed": round(obs / n, 4), "z": round((obs - exp) / math.sqrt(var), 2) if var else None})
    return out


def run_all(root=None):
    """Every study in this module on the settled games; returns one JSON-able report."""
    import v47_pro_five as V
    import v49_dc_challenger as C
    import v51_full_evidence as F
    import v51_replay as RP
    import v51_research as R
    root = root or V.ROOT
    rows = R.settled(root)
    base = {}

    def v49(r):
        if r["fixture_id"] not in base:
            base[r["fixture_id"]] = M.to_matrix(C.smooth(r["probs"]))
        return base[r["fixture_id"]]
    rep = {"games": len(rows), "days": sorted({r["day"] for r in rows})}
    rep["calibration_v51_base"] = calibration_report(rows, v49)
    rep["calibration_v47"] = {k: v for k, v in calibration_report(rows, lambda r: M.to_matrix(r["probs"])).items()
                              if k in ("scorelines", "total_goals", "margins", "rank")}
    rep["comfortable_wins"] = comfortable_wins(rows, v49)
    # model comparison, with the V51 pooled grid on the games that have V51 evidence
    w = F.load_weights(root)
    built = R.build(root, rows, w["half_life"])
    fits, _ = RP.fold_params(built, sorted({r["day"] for r in rows}))
    by_fid = {str(b.get("fixture_id")): b for b in built}
    zero = {p: 0.0 for p in M.PARAMS}

    def pooled(r, b, d):
        x = by_fid.get(str(r["fixture_id"]))
        if x is None:
            return None
        params = fits["bugfix"].get(d, zero)
        return M.combine(b, x["comps"], params, x["feats"], params)

    def subset(r, b, d):
        return b if str(r["fixture_id"]) in by_fid else None

    def comp(name):
        def fn(r, b, d):
            x = by_fid.get(str(r["fixture_id"]))
            return None if x is None else x["comps"].get(name)
        return fn
    extra = {"subset_v51_base": subset, "v51_pooled_bugfix": pooled, "history_poisson_only": comp("history"),
             "elo_only": comp("elo"), "venue_only": comp("venue"), "form_only": comp("form")}
    summary, _, raw = model_comparison(rows, extra=extra)
    rep["models"] = summary
    rep["models_paired_on_subset"] = {seg: {n: paired_models(raw, "subset_v51_base", n, seg)
                                            for n in ("v51_pooled_bugfix", "history_poisson_only", "elo_only",
                                                      "venue_only", "form_only")}
                                      for seg in ("development", "final", "all")}
    rep["models_paired_all"] = {seg: {n: paired_models(raw, BASELINE, n, seg)
                                      for n in list(FIXED) + list(LEARNED) if n != BASELINE}
                                for seg in ("development", "final", "all")}
    rep["selection"] = selection_comparison(rows)
    daily = daily_selection(rows)
    rep["daily_selection"] = {k: v for k, v in daily.items() if k != "picks"}
    return rep


def _ci(x, scale=1.0, digits=4):
    if not x or not x.get("days"):
        return "–"
    return (f"{scale * x['mean']:+.{digits}f} ({scale * x['low_95']:+.{digits}f} to {scale * x['high_95']:+.{digits}f}), "
            f"{x['days']} days")


def report_md(rep):
    L = ["# V51 exact-score research: calibration, score models, five-line and pair selection", "",
         f"Settled, priced senior league games: {rep['games']} ({rep['days'][0]} to {rep['days'][-1]}). "
         "Every learned method is fitted on earlier Sydney days only; the final segment is the last "
         f"{FINAL_DAYS} test days and nothing was chosen on it. Research only: no pick or weight changes here.", ""]
    cal = rep["calibration_v51_base"]
    L += ["## 1. Is there a low-score bias? Scoreline calibration of the V51 market base", "",
          f"{cal['games']} games. Expected = sum of predicted chances; z = (observed - expected) / sd. "
          "With 26 scorelines, one or two |z| near 2 are expected by chance.", "",
          "| Score | Expected | Observed | Observed / expected | z |", "| --- | --- | --- | --- | --- |"]
    for x in cal["scorelines"]:
        L.append(f"| {x['score']} | {x['expected']} | {x['observed']} | {x['ratio']} | {x['z']} |")
    L += ["", "Total goals:", "", "| Goals | Expected | Observed | z |", "| --- | --- | --- | --- |"]
    for x in cal["total_goals"]:
        L.append(f"| {x['bucket']}{'+' if x['bucket'] == 6 else ''} | {x['expected']} | {x['observed']} | {x['z']} |")
    L += ["", "Winning margins:", "", "| Margin | Expected | Observed | z |", "| --- | --- | --- | --- |"]
    for x in cal["margins"]:
        L.append(f"| {x['bucket']} | {x['expected']} | {x['observed']} | {x['z']} |")
    L += ["", "Comfortable (2+ goal) wins by predicted chance:", "",
          "| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |", "| --- | --- | --- | --- | --- |"]
    for x in rep["comfortable_wins"]:
        L.append(f"| {x['predicted_range'][0]:.1f}–{x['predicted_range'][1]:.1f} | {x['games']} | {x['expected']} | "
                 f"{x['observed']} | {x['z']} |")
    L += ["", "Real score among the grid's k most likely (expected share against observed):", ""]
    L += [f"* top {x['top_k']}: {x['expected_share']} expected, {x['observed_share']} observed" for x in cal["rank"]]
    L += ["", "By match type (total goals expected / observed are in score_research.json).", ""]
    m = rep["models"]
    L += ["## 2. Score models, walk-forward (refitted every day on earlier days)", "",
          "Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real "
          "combination was in its five most likely lines; days are the unit of uncertainty.", ""]
    for seg in ("development", "final", "all"):
        L += [f"### {seg.capitalize()}", "",
              "| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
        for name, b in m["models"][seg].items():
            L.append(f"| {name} | {b['games']} | {b['mean_log_loss']} | {b['mean_rps']} | {b['top5_observed']} / "
                     f"{b['top5_expected']} | {b['bet1_pair_rate']} / {b['bet1_pair_expected_rate']} | {b['pairs']} |")
        L += ["", f"Paired against the V51 market base ({seg}): log-loss gain (positive = better) and Bet 1 "
              "pair-rate gain in percentage points, mean (95% range):", ""]
        for name, p in rep["models_paired_all"][seg].items():
            L.append(f"* {name}: log loss {_ci(p['log_loss_gain'])}; Bet 1 {_ci(p['bet1_pair_rate_gain'], 100, 2)}")
        for name, p in rep["models_paired_on_subset"][seg].items():
            L.append(f"* {name} (games with V51 evidence only): log loss {_ci(p['log_loss_gain'])}; "
                     f"Bet 1 {_ci(p['bet1_pair_rate_gain'], 100, 2)}")
        L.append("")
    sel = rep["selection"]
    L += ["## 3. Five-line selection methods on the same pairs", "",
          f"Sampled same-day pairs of eligible games, the same pairs for every method.", "",
          "| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |",
          "| --- | --- | --- | --- | --- | --- | --- |"]
    for seg in ("development", "final", "all"):
        for name, b in sel[seg].items():
            L.append(f"| {name} | {seg} | {b['pairs']} | {b['hits']} | {b['hit_rate']} | {b['v49_coverage']} | "
                     f"{_ci(b['gain_vs_live_per_day'], 100, 2)} |")
    d = rep["daily_selection"]
    L += ["", "## 4. Daily pair selection rules (one pair a day, same grids)", "",
          "| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |",
          "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for rule, segs in d["rules"].items():
        for seg in ("all", "final"):
            b = segs[seg]
            L.append(f"| {rule} | {seg} | {b['slates']} | {b['no_pick']} | {b['bet1_wins']} / {b['bet1_expected']} | "
                     f"{b['bet2_wins']} / {b['bet2_expected']} | {b['mean_coverage5']} | {_ci(b['bet1_vs_live_rule_per_day'], 1, 3)} |")
    L += ["", "Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by "
          "Bet 1 coverage:", "", "| Rank band | Pairs | Observed | Expected | Observed - expected per day |",
          "| --- | --- | --- | --- | --- |"]
    for band in ("rank 1", "ranks 2-10", "ranks 11-100", "rank 101+"):
        b = d["coverage_rank_bands"].get(band)
        if b:
            L.append(f"| {band} | {b['pairs']} | {b['observed']} | {b['expected']} | "
                     f"{_ci(b['observed_minus_expected_per_day'], 100, 2)} |")
    L.append("")
    return "\n".join(L) + "\n"
