"""Pure numerical engine. Inputs are receipt-filtered football observations and identity tuples."""

import math
from collections import defaultdict
from itertools import combinations
import numpy as np

SETTINGS = dict(pool=12, league_pool=60, cap=6, half_life_days=180, iterations=6)
LABELS = [f"{h}-{a}" for h in range(10) for a in range(10)]


def pmf(mu, shape=None):
    # Recurrences preserve tiny cells. Fold the residual only after computing match markets.
    out = [math.exp(-mu) if not shape else math.exp(-shape * math.log1p(mu / shape))]
    for k in range(1, 61):
        out.append(
            out[-1] * mu / k * (1 if not shape else (shape + k - 1) / (shape + mu))
        )
    return np.array(out)


def fold(q):
    if not np.isfinite(q).all() or q.min() < -1e-14 or abs(q.sum() - 1) > 1e-8:
        raise ValueError("invalid probability mass")
    grid = np.add.reduceat(
        np.add.reduceat(q, np.arange(11), axis=0), np.arange(11), axis=1
    )
    return grid / grid.sum()


def dc(q, rho):
    delta = min(min(q[0, 0], q[1, 1]), max(-min(q[1, 0], q[0, 1]), rho * q[1, 1]))
    q[:2, :2] += delta * np.array([[-1, 1], [1, -1]])
    return q


def describe(q):
    g = fold(q)
    i, j = np.indices(q.shape)
    return dict(
        grid=g.tolist(),
        top=[
            [LABELS[k], float(g[k // 10, k % 10])]
            for k in np.argsort(-g[:10, :10].ravel(), kind="stable")[:5]
        ],
        wdl=[float(q[m].sum()) for m in (i > j, i == j, i < j)],
        clean=[float(q[:, 0].sum()), float(q[0].sum())],
        btts=float(q[1:, 1:].sum()),
        totals=np.bincount(np.minimum(10, i + j).ravel(), q.ravel()).tolist(),
        entropy=float(-(g * np.log(np.maximum(g, 1e-300))).sum()),
        concentration=float((g * g).sum()),
        tail=float(1 - g[:10, :10].sum()),
    )


class Fit:
    """League intercepts, opponent offsets, venue attack and concession rates.
    Gamma priors use the pooled rate as mean. Only the baseline issues forecasts.
    """

    def __init__(self, rows, cut, dynamic=False):
        if not rows or any(
            r[0] > cut or r[1] >= cut or r[9] and r[9] > cut for r in rows
        ):
            raise ValueError("empty or late training")
        self.cut = cut
        _, start, _, h, a, x, y, l = np.array([r[:8] for r in rows]).T
        h, a, l = (v.astype(int) for v in (h, a, l))
        self.hist = defaultdict(list)
        for r in sorted(rows, key=lambda r: r[1]):
            for side in (3, 4):
                self.hist[r[side]].append(r)
        wt = (
            np.exp2((start - cut) / (86400 * SETTINGS["half_life_days"]))
            if dynamic
            else np.ones(len(rows))
        )
        self.sides = []
        for team, opp, goals in ((h, a, x), (a, h, y)):
            z = np.minimum(SETTINGS["cap"], goals)
            avg = (wt @ z + 1) / (wt.sum() + 1)
            k = SETTINGS["league_pool"]
            means = (np.bincount(l, weights=wt * z) + avg * k) / (
                np.bincount(l, weights=wt) + k
            )
            off = means[l]
            pool = SETTINGS["pool"]
            gf, ga = [np.bincount(t, weights=wt * z) + pool * avg for t in (team, opp)]
            defense = np.ones(len(ga))
            for _ in range(SETTINGS["iterations"]):
                attack = gf / (
                    pool * avg + np.bincount(team, weights=wt * off * defense[opp])
                )
                defense = ga / (
                    pool * avg + np.bincount(opp, weights=wt * off * attack[team])
                )
            self.sides.append((means, avg, attack, defense, gf, ga))
        self.half = None
        if not dynamic:
            u, v = (
                means[l] * att[t] * de[o]
                for (means, _, att, de, _, _), (t, o) in zip(
                    self.sides, ((h, a), (a, h))
                )
            )
            self.alpha = max(
                0.0,
                float(
                    (((x - u) ** 2 - x).sum() + ((y - v) ** 2 - y).sum())
                    / ((u * u + v * v).sum())
                ),
            )
            self.shared = max(0.0, float(np.mean((x - u) * (y - v))))
            low = (x <= 1) & (y <= 1)
            factor = np.where(x, np.where(y, -1, u * 0 + v), np.where(y, u, -u * v))[
                low
            ]
            rho = 0.0
            for _ in range(8):
                score = factor / (1 + rho * factor)
                rho = float(
                    np.clip(
                        rho + score.sum() / (score @ score + 1),
                        -0.1,
                        min(0.1, 0.95 / max(1, -factor.min(initial=0))),
                    )
                )
            self.rho = rho
            sample = [(*r[8], r[5] - r[8][0], r[6] - r[8][1]) for r in rows if r[8]]
            if sample:
                fh, fa, sh, sa = np.array(sample).T
                state = np.sign(fh - fa)
                self.half = (
                    len(sample),
                    fh.sum() / max(1, (fh + sh).sum()),
                    fa.sum() / max(1, (fa + sa).sum()),
                    {
                        k: tuple(
                            float(
                                (v[state == k].sum() + 1)
                                / (v.mean() * (state == k).sum() + 1)
                            )
                            for v in (sh, sa)
                        )
                        for k in (-1, 0, 1)
                    },
                )

    def rates(self, f):
        def value(vec, key, default):
            return float(vec[key]) if key < len(vec) else default

        out = []
        for (means, avg, att, de, gf, ga), (t, o) in zip(
            self.sides, ((f["h"], f["a"]), (f["a"], f["h"]))
        ):
            league = value(means, f["l"], avg)
            x, y = value(att, t, 1), value(de, o, 1)
            a, b = value(gf, t, avg * SETTINGS["pool"]), value(
                ga, o, avg * SETTINGS["pool"]
            )
            mu = league * x * y
            var = math.log1p(1 / a + 1 / b + 1 / (a * b))
            out.append(
                dict(
                    mu=mu,
                    league=league,
                    attack=x,
                    concession=y,
                    shape=1 / math.expm1(var),
                    interval=[
                        mu * math.exp(-var / 2 + s * 1.96 * math.sqrt(var))
                        for s in (-1, 1)
                    ],
                )
            )
        return out

    def matrix(self, f, arm="A"):
        a, b = self.rates(f)
        x, y = a["mu"], b["mu"]
        if arm == "F":
            if self.half is None:
                raise ValueError("no verified half times")
            _, u, v, effects = self.half
            first = np.outer(pmf(x * u), pmf(y * v))
            q = np.zeros_like(first)
            # Exact half-time state mixture, no invented minute-by-minute transitions.
            for state, (dh, da) in effects.items():
                second = np.outer(pmf(x * (1 - u) * dh), pmf(y * (1 - v) * da))
                for i, j in zip(
                    *np.where(
                        (first > 1e-15)
                        & (
                            np.sign(np.subtract.outer(np.arange(61), np.arange(61)))
                            == state
                        )
                    )
                ):
                    q[i:, j:] += first[i, j] * second[: 61 - i, : 61 - j]
            return q / q.sum()
        if arm == "BP":
            s = min(self.shared, x, y)
            q = np.outer(pmf(x - s), pmf(y - s))
            res = np.zeros_like(q)
            for n, p in enumerate(pmf(s)):
                if p < 1e-15:
                    break
                res[n:, n:] += p * q[: 61 - n, : 61 - n]
            return res

        def margin(r):
            shape = (
                r["shape"]
                if arm == "C"
                else 1 / self.alpha if arm == "D" and self.alpha else None
            )
            return pmf(r["mu"], shape)

        q = np.outer(margin(a), margin(b))
        return dc(q, self.rho) if arm == "B" else q

    def evidence(self, f):
        teams = []
        for t in (f["h"], f["a"]):
            rows = self.hist.get(t, [])

            def stats(rs):
                if not rs:
                    return None
                goals = [r[5:7] if t == r[3] else (r[6], r[5]) for r in rs]
                return dict(
                    n=len(rs),
                    gf=sum(x for x, y in goals),
                    ga=sum(y for x, y in goals),
                    clean=sum(y == 0 for x, y in goals),
                    scored=sum(x > 0 for x, y in goals),
                )

            teams.append(
                dict(
                    form={str(n): stats(rows[-n:]) for n in (5, 10, 20, 50)},
                    all=stats(rows),
                    home=stats([r for r in rows if r[3] == t]),
                    away=stats([r for r in rows if r[4] == t]),
                    rest_days=(f["ko"] - rows[-1][1]) / 86400 if rows else None,
                    week=sum(f["ko"] - r[1] <= 604800 for r in rows) if rows else None,
                    last_received=rows[-1][0] if rows else None,
                )
            )
        meetings = [r[1:7] for r in self.hist.get(f["h"], []) if f["a"] in r[3:5]][-5:]
        return dict(
            teams=teams,
            h2h=meetings,
            source="API-Football regulation scores",
            asof=self.cut,
        )


def joint(a, b):
    p = np.multiply.outer(
        np.asarray(a)[:10, :10].reshape(100), np.asarray(b)[:10, :10].reshape(100)
    ).ravel()
    if not np.isfinite(p).all() or p.min() < 0:
        raise ValueError("invalid joint probability")
    threshold = np.partition(p, -5)[-5]
    ids = np.flatnonzero(p >= threshold)
    ids = ids[np.argsort(-p[ids], kind="stable")[:5]]
    return [[LABELS[i // 100], LABELS[i % 100], float(p[i])] for i in ids]


def rank(games, keep=True):
    best = None
    decisions = []
    for a, b in combinations(sorted(games, key=lambda g: g["id"]), 2):
        ids = [a["id"], b["id"]]
        if len({a["h"], a["a"], b["h"], b["a"]}) != 4 or a["day"] != b["day"]:
            if keep:
                decisions.append([*ids, "overlap or different dates"])
            continue
        lines = joint(a["grid"], b["grid"])
        coverage = sum(l[2] for l in lines)
        if keep:
            decisions.append([*ids, coverage])
        if best is None or coverage > best["coverage"]:
            best = dict(
                ids=ids,
                lines=lines,
                coverage=coverage,
                miss=1 - coverage,
                distinct=[len({l[i] for l in lines}) for i in range(2)],
            )
    return best, decisions
