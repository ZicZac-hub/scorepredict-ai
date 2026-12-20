"""V52 score engine: a leakage-safe calibration and stacking layer on top of V51.

What V52 adds to a V51 leg (numpy only: the live job installs no scipy)
=====================================================================

V51 gives each game an 11x11 grid of exact-score chances (bookmaker market
pooled with team-history, home/away, Elo, head-to-head, rest and other evidence,
weights fitted on settled games). V52 keeps that grid as its base ``B`` and
adds one log-linear layer whose every term is learned on earlier settled days
only, and switched on only if it improved unseen days:

    log Q = log B
            + w_dc  (log DC  - log B)    Dixon-Coles fitted to the bookmaker scores
            + w_nb  (log NB  - log B)    negative binomial goals with the same means
            + w_biv (log BIV - log B)    bivariate Poisson with the same means and draws
            + t      log B               temperature (over/under-confidence)
            + b00 [0-0] + b10 [1-0 or 0-1]              low-goal engine
            + bdraw [draw]                              draw engine
            + btail [4+ goals] + bm2 [won by exactly 2] high-goal / margin engine
    Q = exp(log Q) / sum

Every term starts at zero. ``select_and_fit`` (used by the research job and by
the walk-forward test) chooses terms by forward selection on a chronological
inner split of the earlier days and refits the chosen ones on all earlier days.
A term that does not lower the log loss of unseen days is never used.

The grid stays one normalised 11x11 distribution (scores above 10 folded into
10), so exact scores, home/draw/away, both-teams-to-score, over/under and
expected goals are always derived from the same numbers.
"""
from itertools import combinations
import math

import numpy as np

import v51_model as M

G = M.G
CELLS = G * G
K = np.arange(G)
_H, _A = np.meshgrid(K, K, indexing="ij")

# Terms of the layer, grouped: a group is switched on or off as a whole.
GROUPS = {
    "pool_dc": ("w_dc",),
    "pool_nb": ("w_nb",),
    "pool_biv": ("w_biv",),
    "temperature": ("t",),
    "low_goal": ("b00", "b10"),
    "draw": ("bdraw",),
    "high_goal": ("btail",),
    "two_goal_margin": ("bm2",),
    "goal_lines": ("w_goals",),
}
FEATURES = tuple(f for g in GROUPS.values() for f in g)
# Terms the production layer may switch on (chosen 13 Dec 2026 after the walk-forward
# comparison of four layer variants in v52_research; see V52_UPGRADE.md). Only the
# Dixon-Coles pool lowered the log loss of unseen days with a 95% day-bootstrap range above
# zero; after a Holm correction for the four variants tried it is NOT significant (one-sided
# sign test p = 0.038 against a threshold of 0.0125), so V52 is not research-approved. Every
# other group stays a research challenger, refitted and reported by v52_research, never used
# for a pick. The DC term itself is still switched off at any cutoff where it does not lower
# the log loss of the inner unseen days.
PRODUCTION_GROUPS = ("pool_dc",)
# V54 (owner, 19 Dec 2026): the goal model fitted to every low-margin goal market
# (``v54_goals``). Full goal lines are only stored since 6 Dec 2026, so the chronological inner
# split above has no such game to learn from; ``production`` tests this one term on blocks of
# held-out days instead and uses it only while it lowers their log loss.
GOAL_GROUP = "goal_lines"
MIN_GOAL_GAMES = 300
MIN_GOAL_DAYS = 5
GOAL_FOLDS = 5
BOUNDS = {"w_dc": (0.0, 1.0), "w_nb": (0.0, 1.0), "w_biv": (0.0, 1.0), "t": (-0.5, 0.5),
          "b00": (-1.0, 1.0), "b10": (-1.0, 1.0), "bdraw": (-1.0, 1.0), "btail": (-1.0, 1.0),
          "bm2": (-1.0, 1.0), "w_goals": (0.0, 1.0)}
RIDGE = 20.0                # total penalty, in units of summed log loss (pulls every term to 0)
NB_SIZE = 12.0              # negative-binomial size (V51 score research: 8-20 chosen walk-forward)
MIN_TRAIN_GAMES = 400       # no layer at all below this many settled games
INNER_TEST_SHARE = 0.4      # last 40% of the earlier days score the inner selection
MAX_GROUPS = 4
MIN_GAIN = 1e-5             # per game, in nats: smaller improvements are noise
FLOOR = 1e-12


# --------------------------------------------------------------- component grids

def _pois(lam):
    lam = max(float(lam), 1e-6)
    v = np.exp(-lam + K * math.log(lam) - np.array([math.lgamma(x + 1) for x in K]))
    return v / v.sum()


def _nb(mu, size):
    mu = max(float(mu), 1e-6)
    lp = (np.array([math.lgamma(k + size) for k in K]) - math.lgamma(size)
          - np.array([math.lgamma(k + 1) for k in K])
          + size * math.log(size / (size + mu)) + K * math.log(mu / (size + mu)))
    v = np.exp(lp)
    return v / v.sum()


def _tau(m, lh, la, rho):
    t = np.ones((G, G))
    t[0, 0] = max(1 - lh * la * rho, 1e-6)
    t[0, 1] = max(1 + lh * rho, 1e-6)
    t[1, 0] = max(1 + la * rho, 1e-6)
    t[1, 1] = max(1 - rho, 1e-6)
    out = np.maximum(m * t, FLOOR)
    return out / out.sum()


def nb_grid(base, size=NB_SIZE):
    """Negative-binomial goals with the base's expected goals, low-score corner matched
    to the base's 0-0 + 1-1 share (the V51 score-research construction)."""
    lh, la = M.expected_goals(base)
    m = np.outer(_nb(lh, size), _nb(la, size))
    target = float(base[0, 0] + base[1, 1])
    best = min(np.linspace(-0.2, 0.3, 26),
               key=lambda r: abs(float(_tau(m, lh, la, r)[0, 0] + _tau(m, lh, la, r)[1, 1]) - target))
    return _tau(m, lh, la, float(best))


def biv_grid(base):
    """Bivariate Poisson (X = A + C, Y = B + C) with the base's expected goals and the
    common part chosen to match the base's draw chance."""
    lh, la = M.expected_goals(base)
    draw = float(np.trace(base))
    best = None
    for lc in np.linspace(0.0, 0.9 * min(lh, la), 19):
        a, b = max(lh - lc, 1e-6), max(la - lc, 1e-6)
        pa, pb = _pois(a), _pois(b)
        pc = _pois(lc) if lc > 1e-9 else np.eye(1, G, 0).ravel()
        m = np.zeros((G, G))
        for c in range(G):
            if pc[c] < 1e-12:
                continue
            m[c:, c:] += np.outer(pa[:G - c], pb[:G - c]) * pc[c]
        m /= m.sum()
        err = abs(float(np.trace(m)) - draw)
        if best is None or err < best[0]:
            best = (err, m)
    return best[1]


def dc_grid_from_probs(probs):
    """Dixon-Coles fitted to the bookmaker exact-score probabilities (V49's fit)."""
    import v49_dc_challenger as C
    return M.to_matrix(C.dc_grid(*C.fit_dc(probs)))


def components(base, probs=None, goals=None):
    """Every grid the layer can pool with. ``probs`` (bookmaker scores) gives the DC
    grid; without it the DC term falls back to the base (contributes nothing). ``goals`` is
    the goal-line grid; without it that term is absent and contributes nothing."""
    base = _norm(base)
    try:
        dc = dc_grid_from_probs(probs) if probs else base
    except Exception:  # noqa: BLE001  a failed fit contributes nothing
        dc = base
    out = {"dc": _norm(dc), "nb": nb_grid(base), "biv": biv_grid(base)}
    if goals is not None:
        out["goals"] = _norm(goals)
    return out


def _norm(m):
    m = np.maximum(np.asarray(m, dtype=float), FLOOR)
    return m / m.sum()


# --------------------------------------------------------------- the layer

INDICATORS = {
    "b00": ((_H == 0) & (_A == 0)).astype(float),
    "b10": (((_H == 1) & (_A == 0)) | ((_H == 0) & (_A == 1))).astype(float),
    "bdraw": (_H == _A).astype(float),
    "btail": ((_H + _A) >= 4).astype(float),
    "bm2": (np.abs(_H - _A) == 2).astype(float),
}


def _feature(f, lb, comps):
    # Every grid is floored and renormalised first: a frozen grid rounded to 6 decimals has
    # exact zeros, and log(0) would turn the whole grid into NaN even at weight 0 (found in
    # the 13 Dec reconstruction; regression test tests/test_v52.py).
    if f == "w_dc":
        return np.log(_norm(comps["dc"])) - lb
    if f == "w_nb":
        return np.log(_norm(comps["nb"])) - lb
    if f == "w_biv":
        return np.log(_norm(comps["biv"])) - lb
    if f == "w_goals":
        return np.log(_norm(comps["goals"])) - lb if comps.get("goals") is not None else np.zeros_like(lb)
    if f == "t":
        return lb - lb.mean()
    return INDICATORS[f]


def design(base, comps):
    """(len(FEATURES), CELLS) feature maps and the base log grid for one game."""
    lb = np.log(_norm(base))
    return np.array([_feature(f, lb, comps).ravel() for f in FEATURES]), lb.ravel()


def apply(base, comps, params):
    """V52 grid: the base with the fitted layer; zero/absent params leave it unchanged.
    Only the terms with a non-zero parameter are computed."""
    params = {k: float(v) for k, v in (params or {}).items() if k in FEATURES and v}
    if not params:
        return _norm(base)
    lb = np.log(_norm(base))
    s = lb.copy()
    for f, w in params.items():
        s = s + w * _feature(f, lb, comps)
    s = s.ravel()
    if not np.all(np.isfinite(s)):
        raise ValueError("non_finite_layer")
    s -= s.max()
    q = np.exp(s)
    q /= q.sum()
    return q.reshape(G, G)


def cell(actual):
    h, a = actual
    return min(int(h), G - 1) * G + min(int(a), G - 1)


def _project(x, names):
    lo = np.array([BOUNDS[n][0] for n in names])
    hi = np.array([BOUNDS[n][1] for n in names])
    return np.clip(x, lo, hi)


def fit(Xs, lbs, ys, names, ridge=RIDGE, iters=500):
    """Penalised maximum likelihood of the chosen terms (convex; projected gradient with
    Armijo backtracking inside the bounds). Xs: (N, F, CELLS); lbs: (N, CELLS); ys: (N,)."""
    if not names:
        return {}
    idx = [FEATURES.index(n) for n in names]
    X = Xs[:, idx, :]
    n = len(ys)
    rows = np.arange(n)

    def f(theta):
        s = lbs + np.einsum("f,nfc->nc", theta, X)
        mx = s.max(axis=1, keepdims=True)
        e = np.exp(s - mx)
        z = e.sum(axis=1)
        p = e / z[:, None]
        nll = float((np.log(z) + mx[:, 0] - s[rows, ys]).sum()) + 0.5 * ridge * float(theta @ theta)
        grad = np.einsum("nc,nfc->f", p, X) - X[rows, :, ys].sum(axis=0) + ridge * theta
        return nll, grad

    x = np.zeros(len(names))
    val, grad = f(x)
    step = 1.0 / max(1.0, float(np.abs(grad).max()))
    for _ in range(iters):
        while True:
            nx = _project(x - step * grad, names)
            nval, ngrad = f(nx)
            if nval <= val - 1e-4 * float(grad @ (x - nx)) or step < 1e-14:
                break
            step *= 0.5
        done = abs(val - nval) < 1e-10 * max(1.0, abs(val)) or float(np.abs(nx - x).max()) < 1e-9
        x, val, grad = nx, nval, ngrad
        if done:
            break
        step *= 1.5
    return {n_: round(float(v), 6) for n_, v in zip(names, x)}


def log_losses(Xs, lbs, ys, params):
    """Per-game log loss (nats) of the layer with ``params`` (base when empty)."""
    theta = np.array([float((params or {}).get(f, 0.0)) for f in FEATURES])
    s = lbs + np.einsum("f,nfc->nc", theta, Xs)
    mx = s.max(axis=1, keepdims=True)
    lz = np.log(np.exp(s - mx).sum(axis=1)) + mx[:, 0]
    return lz - s[np.arange(len(ys)), ys]


def select_and_fit(data, *, ridge=RIDGE, inner_share=INNER_TEST_SHARE, max_groups=MAX_GROUPS,
                   groups=PRODUCTION_GROUPS, min_gain=None):
    """Choose the layer's terms on earlier days only, then fit them on all of them.

    ``data``: dict with arrays X (N, F, CELLS), lb (N, CELLS), y (N,) and list ``days``
    (Sydney day per game), every game already settled before the cutoff.

    Forward selection: on the first ``1 - inner_share`` of the days fit each candidate
    group added to those already chosen; keep the one that lowers the log loss of the
    last ``inner_share`` of the days most, while it lowers it by more than MIN_GAIN per
    game. The chosen groups are then refitted on every earlier day.
    """
    days = sorted(set(data["days"]))
    n = len(data["y"])
    min_gain = MIN_GAIN if min_gain is None else min_gain
    out = {"games": n, "days": len(days), "groups": [], "params": {}, "inner": None,
           "candidates": list(groups),
           "rule": "forward selection on a chronological inner split; zero unless unseen days improve"}
    if n < MIN_TRAIN_GAMES or len(days) < 5:
        out["reason"] = f"too few settled games ({n}) or days ({len(days)})"
        return out
    cut = days[int(round(len(days) * (1 - inner_share)))]
    day_arr = np.array(data["days"])
    tr, te = day_arr < cut, day_arr >= cut
    X, lb, y = data["X"], data["lb"], data["y"]
    base_ll = float(log_losses(X[te], lb[te], y[te], {}).mean())
    chosen, best_ll, steps = [], base_ll, []
    while len(chosen) < max_groups:
        trial = []
        for g in groups:
            if g in chosen:
                continue
            names = [f for c in chosen + [g] for f in GROUPS[c]]
            p = fit(X[tr], lb[tr], y[tr], names, ridge=ridge)
            ll = float(log_losses(X[te], lb[te], y[te], p).mean())
            trial.append((ll, g, p))
        if not trial:
            break
        ll, g, p = min(trial)
        steps.append({"added": g, "inner_test_log_loss": round(ll, 6),
                      "gain_vs_previous": round(best_ll - ll, 6)})
        if best_ll - ll <= min_gain:
            break
        chosen.append(g)
        best_ll = ll
    out["inner"] = {"train_days": [days[0], max(d for d in days if d < cut)], "test_days": [cut, days[-1]],
                    "test_games": int(te.sum()), "base_log_loss": round(base_ll, 6),
                    "chosen_log_loss": round(best_ll, 6), "gain_per_game": round(base_ll - best_ll, 6),
                    "steps": steps}
    out["groups"] = chosen
    names = [f for c in chosen for f in GROUPS[c]]
    out["params"] = fit(X, lb, y, names, ridge=ridge) if names else {}
    return out


def production(data):
    """The live layer: ``select_and_fit`` plus the goal-line term while it earns its place.

    The term is judged on games that have goal lines, in ``GOAL_FOLDS`` blocks of consecutive
    days: both layers are fitted on every other day and scored on the held-out block. Every day
    in ``data`` is already settled before the decision the layer is used for."""
    out = select_and_fit(data)
    out["params_without_goal_lines"] = dict(out["params"])
    X, lb, y = data["X"], data["lb"], data["y"]
    note = out["goal_lines"] = {"used": False, "games": 0, "days": 0}
    if not len(y):
        return dict(out, goal_lines=dict(note, reason="too_few_games"))
    has = np.abs(X[:, FEATURES.index("w_goals"), :]).max(axis=1) > 0
    days = np.array(data["days"])
    with_lines = sorted(set(days[has].tolist()))
    note.update(games=int(has.sum()), days=len(with_lines))
    if note["games"] < MIN_GOAL_GAMES or note["days"] < MIN_GOAL_DAYS or len(y) < MIN_TRAIN_GAMES:
        note["reason"] = "too_few_games"
        return out
    plain = [f for g in out["groups"] for f in GROUPS[g]]
    names = plain + list(GROUPS[GOAL_GROUP])
    gain = []
    for block in np.array_split(np.array(with_lines), GOAL_FOLDS):
        held = np.isin(days, block)
        rest, test = ~held, held & has
        before = log_losses(X[test], lb[test], y[test], fit(X[rest], lb[rest], y[rest], plain))
        after = log_losses(X[test], lb[test], y[test], fit(X[rest], lb[rest], y[rest], names))
        gain.append(before - after)
    note["gain_per_game_held_out"] = round(float(np.concatenate(gain).mean()), 6)
    note["blocks_better"] = int(sum(float(g.mean()) > 0 for g in gain))
    if note["gain_per_game_held_out"] <= MIN_GAIN:
        note["reason"] = "no_gain_on_held_out_days"
        return out
    out["params"] = fit(X, lb, y, names)
    out["groups"] = out["groups"] + [GOAL_GROUP]
    note["used"] = bool(out["params"].get("w_goals"))
    return out


# --------------------------------------------------------------- derived markets (always from one grid)

def markets(q):
    """Low-goal and high-goal engines' outputs and the usual markets, from one grid."""
    q = np.asarray(q, dtype=float)
    tot = _H + _A
    home, draw, away = M.outcome(q)
    eh, ea = M.expected_goals(q)
    p = lambda mask: round(float(q[mask].sum()), 6)   # noqa: E731
    out = {
        "home_win": round(home, 6), "draw": round(draw, 6), "away_win": round(away, 6),
        "expected_goals": [round(eh, 4), round(ea, 4)],
        "both_teams_score": p((_H > 0) & (_A > 0)),
        "low_goal": {"0-0": p((_H == 0) & (_A == 0)), "1-0": p((_H == 1) & (_A == 0)),
                     "0-1": p((_H == 0) & (_A == 1)), "1-1": p((_H == 1) & (_A == 1)),
                     "home_fails_to_score": p(_H == 0), "away_fails_to_score": p(_A == 0),
                     "under_0_5": p(tot < 1), "under_1_5": p(tot < 2), "under_2_5": p(tot < 3),
                     "home_clean_sheet": p(_A == 0), "away_clean_sheet": p(_H == 0)},
        "high_goal": {s: p((_H == int(s[0])) & (_A == int(s[2])))
                      for s in ("2-0", "0-2", "2-1", "1-2", "2-2", "3-0", "0-3", "3-1", "1-3", "3-2", "2-3")},
    }
    out["high_goal"].update({"over_2_5": p(tot >= 3), "over_3_5": p(tot >= 4), "four_plus_goals": p(tot >= 4),
                             "six_plus_goals": p(tot >= 6),
                             "extreme_any_side_5_plus": p((_H >= 5) | (_A >= 5)),
                             "folded_tail_10_plus": p((_H == G - 1) | (_A == G - 1))})
    return out


def consistency(q, tol=1e-6):
    """Every derived market adds up: grid sums to one, 1X2 sums to one, over+under = 1."""
    chk = M.grid_check(np.asarray(q, dtype=float), tol=tol)
    if not chk["valid"]:
        return chk
    mk = markets(q)
    problems = []
    if abs(mk["home_win"] + mk["draw"] + mk["away_win"] - 1) > 1e-4:
        problems.append("1x2_sum")
    if abs(mk["low_goal"]["under_2_5"] + mk["high_goal"]["over_2_5"] - 1) > 1e-4:
        problems.append("over_under_2_5")
    return {**chk, "valid": not problems, "problems": problems}


# --------------------------------------------------------------- five-line selection arms

def top_cells(q, k=10, *, exact_only=False):
    """The k most likely cells of one grid.

    ``exact_only`` drops the folded overflow row and column (index ``G - 1``
    is "10 or more goals", not a literal 10). Selection arms must set it:
    an overflow cell is a bucket of many scorelines, so naming it as an exact
    line would claim a settled score the grid never predicted. Display and
    audit callers keep the default so their reported mass still sums with
    ``markets()["folded_tail_10_plus"]``.
    """
    m = np.asarray(q, dtype=float)
    if exact_only:
        m = m.copy()
        m[G - 1, :] = -np.inf
        m[:, G - 1] = -np.inf
    flat = m.ravel()
    idx = np.argsort(-flat, kind="stable")[:k]
    return [((int(i) // G, int(i) % G), float(flat[i])) for i in idx
            if np.isfinite(flat[i])]


def _joint(qa, qb, k=10):
    """Joint cells ranked by probability, folded overflow excluded.

    Taking the top ``k >= n`` cells of each leg is exact, not a heuristic: if
    leg cell ``i`` ranks below ``n`` then ``n`` larger products already exist
    for every partner cell, so the true top ``n`` joint lines always lie
    inside the top ``n`` of each leg. ``tests/test_v52_tail_exclusion.py``
    certifies this against exhaustive enumeration of all cells.
    """
    a, b = top_cells(qa, k, exact_only=True), top_cells(qb, k, exact_only=True)
    out = [(pa * pb, sa, sb) for sa, pa in a for sb, pb in b]
    out.sort(key=lambda r: (-r[0], r[1], r[2]))
    return out


def lines_top(qa, qb, n=5):
    """Arm A/E: the n most likely joint lines (optimal when the grids are right)."""
    return [(sa, sb) for _, sa, sb in _joint(qa, qb)[:n]]


def lines_capped(qa, qb, cap, n=5):
    """Arm B (V13-style diversified): most likely lines, no leg score in more than ``cap``."""
    out, used_a, used_b = [], {}, {}
    for _, sa, sb in _joint(qa, qb, 12):
        if used_a.get(sa, 0) >= cap or used_b.get(sb, 0) >= cap:
            continue
        out.append((sa, sb))
        used_a[sa] = used_a.get(sa, 0) + 1
        used_b[sb] = used_b.get(sb, 0) + 1
        if len(out) == n:
            break
    return out


def lines_balanced(qa, qb, n=5):
    """Arm C (balanced marginal coverage): greedy, each line scored by its joint chance
    times the share of each leg's chance not yet covered."""
    cand = _joint(qa, qb, 8)
    out, cov_a, cov_b = [], set(), set()
    pa = {s: p for s, p in top_cells(qa, 8)}
    pb = {s: p for s, p in top_cells(qb, 8)}
    while len(out) < n:
        best = max((r for r in cand if (r[1], r[2]) not in out),
                   key=lambda r: (r[0] * (1.0 + (pa[r[1]] if r[1] not in cov_a else 0.0)
                                          + (pb[r[2]] if r[2] not in cov_b else 0.0)), -cand.index(r)))
        out.append((best[1], best[2]))
        cov_a.add(best[1])
        cov_b.add(best[2])
    return out


def _subset_scores(lines, grids_a, grids_b):
    return [sum(float(ga[sa]) * float(gb[sb]) for sa, sb in lines) for ga, gb in zip(grids_a, grids_b)]


def lines_robust(grids_a, grids_b, *, mode, n=5, kappa=1.0):
    """Arms D/G: choose lines across several plausible grids.

    mode "mean_sd" (D, uncertainty-adjusted): each line's mean joint chance minus
    ``kappa`` x its spread across the grids. mode "max_min" (G, scenario-robust): greedy
    five lines maximising the worst grid's total coverage."""
    pool = set()
    for ga, gb in zip(grids_a, grids_b):
        pool.update((sa, sb) for _, sa, sb in _joint(ga, gb, 6)[:10])
    pool = sorted(pool)
    vals = {l: np.array([float(ga[l[0]]) * float(gb[l[1]]) for ga, gb in zip(grids_a, grids_b)]) for l in pool}
    if mode == "mean_sd":
        return sorted(pool, key=lambda l: (-(vals[l].mean() - kappa * vals[l].std()), l))[:n]
    chosen = []
    while len(chosen) < n:
        best = max((l for l in pool if l not in chosen),
                   key=lambda l: (min(_subset_scores(chosen + [l], grids_a, grids_b)), vals[l].mean(), l))
        chosen.append(best)
    return chosen


def scenario_grids(q, shifts=(-0.15, 0.0, 0.15)):
    """Goal-rate scenarios of one grid: each side's scoring rate moved by +/-15%
    (exponential tilt of the grid), nine grids."""
    out = []
    for sh in shifts:
        for sa in shifts:
            w = np.exp(math.log1p(sh) * _H + math.log1p(sa) * _A)
            g = q * w
            out.append(g / g.sum())
    return out


ARMS = ("A_v51_max_probability", "B_v13_diversified_cap2", "B3_diversified_cap3", "C_balanced_marginal",
        "D_uncertainty_adjusted", "E_v52_calibrated_joint", "F_bayesian_model_average", "G_scenario_robust")
PRODUCTION_ARM = "E_v52_calibrated_joint"


def selection_arms(q52a, q52b, *, q51a=None, q51b=None, ens_a=None, ens_b=None):
    """Five lines of every registered arm on one pair (lists of ((h, a), (h, a)))."""
    q51a = q52a if q51a is None else q51a
    q51b = q52b if q51b is None else q51b
    ens_a = ens_a or [q52a]
    ens_b = ens_b or [q52b]
    avg_a = sum(ens_a) / len(ens_a)
    avg_b = sum(ens_b) / len(ens_b)
    sc_a, sc_b = scenario_grids(q52a), scenario_grids(q52b)
    pairs_a = [a for a in sc_a for _ in sc_b]
    pairs_b = [b for _ in sc_a for b in sc_b]
    return {
        "A_v51_max_probability": lines_top(q51a, q51b),
        "B_v13_diversified_cap2": lines_capped(q52a, q52b, 2),
        "B3_diversified_cap3": lines_capped(q52a, q52b, 3),
        "C_balanced_marginal": lines_balanced(q52a, q52b),
        "D_uncertainty_adjusted": lines_robust(ens_a, ens_b, mode="mean_sd"),
        "E_v52_calibrated_joint": lines_top(q52a, q52b),
        "F_bayesian_model_average": lines_top(avg_a, avg_b),
        "G_scenario_robust": lines_robust(pairs_a, pairs_b, mode="max_min"),
    }


def concentration(lines):
    """How much five lines lean on single leg scores (the 13 Dec Cagliari 1-1 question)."""
    a, b = {}, {}
    for sa, sb in lines:
        a[sa] = a.get(sa, 0) + 1
        b[sb] = b.get(sb, 0) + 1
    top_a, top_b = max(a.values()), max(b.values())
    return {"first_leg_distinct_scores": len(a), "second_leg_distinct_scores": len(b),
            "max_lines_on_one_first_leg_score": top_a, "max_lines_on_one_second_leg_score": top_b,
            "depends_on_one_outcome": max(top_a, top_b) >= 4}


def coverage(lines, qa, qb):
    return float(sum(float(qa[sa]) * float(qb[sb]) for sa, sb in lines))


def label(s):
    return f"{s[0]}-{s[1]}"


def parse(label_):
    h, a = label_.split("-")
    return int(h), int(a)


def leg_marginal_coverage(lines, qa, qb):
    """Share of each leg's chance that at least one line covers."""
    sa = {l[0] for l in lines}
    sb = {l[1] for l in lines}
    return round(float(sum(qa[s] for s in sa)), 6), round(float(sum(qb[s] for s in sb)), 6)


def all_pairs(items):
    """Every unordered pair of distinct items."""
    return combinations(items, 2)
