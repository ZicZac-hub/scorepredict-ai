"""V52.1 research challengers: each a separate exact-score model or layer (numpy only).

Every challenger here uses only what was known before the match it predicts: the team
history games played (and received) before the cutoff, the injury list and player shares
at the cutoff, and parameters fitted on earlier days. None of them is used for a live
pick unless ``v52_1_research`` validates it on genuinely unseen days (see the activation
rule there). They are research challengers, not production components.

Standalone models (each returns an 11x11 grid or None when the history is too thin):

* ``hb``  hierarchical Bayesian attack/defence: Poisson goals with a league level, home
          advantage, and team attack/defence drawn from a common prior (partial pooling,
          shrinkage for teams with few games); MAP by Newton with the Laplace posterior,
          predictive grid integrated over the posterior of both scoring rates.
* ``ss``  dynamic state-space strength: attack and defence follow a random walk in time;
          an extended Kalman filter (Poisson, log link) runs through every earlier game in
          order; the predictive grid uses the filtered mean and variance at kickoff.
* ``oa``  opponent-adjusted, venue-split strength: ``hb`` plus team-specific home/away
          deviations in attack and defence (each shrunk to zero), so a home-only or
          away-only record counts against the strength of the opponents faced.
* ``cp``  change-point aware: CUSUM on each team's state-space residuals; when a team's
          performance changed, its games before the change are down-weighted in ``hb``.

Layers on an existing grid (parameters fitted on earlier days by the research job):

* ``lhc`` conditional low/high-goal calibration: draw, 0-0 and 4+ goal multipliers that
          depend on the grid's expected total goals and on how lopsided the match is.
* ``pi``  player impact: scoring-rate tilts from the share of attacking output and of
          defensive/goalkeeper minutes missing at the cutoff.
* ``ls``  line-up scenarios: when the XI is unknown, a mixture of "key contributor plays"
          and "key contributor missing", weighted by how often he started the team's
          earlier games with a known line-up (none assumed).
* ``stack`` chronological stacking: a ridge-penalised log-linear pool of every grid above
          (and V51/V52/market grids), weights fitted on earlier days only.
"""
import math

import numpy as np

import v51_model as M

G = M.G
K = np.arange(G)
_H, _A = np.meshgrid(K, K, indexing="ij")
_LGF = np.array([math.lgamma(k + 1) for k in K])
GH_X, GH_W = np.polynomial.hermite_e.hermegauss(7)      # standard-normal quadrature
GH_W = GH_W / GH_W.sum()

HALF_LIFE = 180.0           # days; fixed before any test (not tuned on the test days)
MIN_TEAM_GAMES = 8
PRIOR_SD_TEAM = 0.30        # attack/defence prior sd (partial pooling)
PRIOR_SD_VENUE = 0.12       # team-specific home/away deviation prior sd
PRIOR_SD_LEAGUE = 0.25
PRIOR_HOME = (0.22, 0.10)   # home advantage prior mean, sd (log scale)
SS_Q = 0.00025              # state-space process variance per day (sd ~0.3 a year)
SS_P0 = 0.09                # initial variance of a team's attack/defence
CUSUM_K, CUSUM_H = 0.5, 4.0
CP_DOWNWEIGHT = 0.25


def _pois_vec(lam):
    lam = max(float(lam), 1e-6)
    v = np.exp(-lam + K * math.log(lam) - _LGF)
    return v / v.sum()


def predictive_grid(mh, vh, ma, va):
    """Grid of goals when log-rates are normal (mean m, variance v) per side: posterior
    predictive integrated with Gauss-Hermite quadrature (independent sides)."""
    ph = sum(w * _pois_vec(math.exp(mh + math.sqrt(max(vh, 0.0)) * x)) for x, w in zip(GH_X, GH_W))
    pa = sum(w * _pois_vec(math.exp(ma + math.sqrt(max(va, 0.0)) * x)) for x, w in zip(GH_X, GH_W))
    q = np.outer(ph, pa)
    q = np.maximum(q, 1e-15)
    return q / q.sum()


def _weights(games, half_life=HALF_LIFE, extra=None):
    w = np.array([0.5 ** (g[7] / half_life) for g in games])
    if extra is not None:
        w = w * extra
    return w


# --------------------------------------------------------------- hierarchical Bayesian (MAP + Laplace)

def _index(games, home, away):
    teams = sorted({g[2] for g in games} | {g[3] for g in games} | {home, away})
    leagues = sorted({str(g[6]) for g in games})
    return {t: i for i, t in enumerate(teams)}, {l: i for i, l in enumerate(leagues)}


def fit_hb(games, home, away, league=None, *, venue=False, weight_extra=None, iters=25):
    """MAP of the hierarchical Poisson model; returns the predictive log-rate means and
    variances for (home, away) or None. ``venue``: team home/away deviations (model oa)."""
    if not games:
        return None
    ti, li = _index(games, home, away)
    nt, nl = len(ti), len(li)
    hc = sum(1 for g in games if home in (g[2], g[3]))
    ac = sum(1 for g in games if away in (g[2], g[3]))
    if hc < MIN_TEAM_GAMES or ac < MIN_TEAM_GAMES:
        return None
    # parameter layout: mu, eta, league[nl], att[nt], def[nt], (u[nt], v[nt] if venue)
    P = 2 + nl + 2 * nt + (2 * nt if venue else 0)
    o_l, o_a, o_d = 2, 2 + nl, 2 + nl + nt
    o_u, o_v = o_d + nt, o_d + 2 * nt
    w = _weights(games, extra=weight_extra)
    rows, ys, ws = [], [], []
    for g, wt in zip(games, w):
        h, a, l = ti[g[2]], ti[g[3]], li[str(g[6])]
        # home goals: mu + eta + league + att_h - def_a (+ u_h - v_a away-def deviation)
        idx_h = [(0, 1.0), (1, 1.0), (o_l + l, 1.0), (o_a + h, 1.0), (o_d + a, -1.0)]
        idx_a = [(0, 1.0), (o_l + l, 1.0), (o_a + a, 1.0), (o_d + h, -1.0)]
        if venue:
            idx_h += [(o_u + h, 1.0), (o_v + a, 1.0)]       # home team attacks at home (+u), away team defends away (+v)
            idx_a += [(o_u + a, -1.0), (o_v + h, -1.0)]     # away team attacks away (-u), home team defends at home (-v)
        rows += [idx_h, idx_a]
        ys += [g[4], g[5]]
        ws += [wt, wt]
    X = np.zeros((len(rows), P))
    for r, idx in enumerate(rows):
        for j, v in idx:
            X[r, j] += v
    y, wv = np.array(ys, dtype=float), np.array(ws)
    prec = np.zeros(P)
    prior_mean = np.zeros(P)
    prec[1] = 1.0 / PRIOR_HOME[1] ** 2
    prior_mean[1] = PRIOR_HOME[0]
    prec[o_l:o_l + nl] = 1.0 / PRIOR_SD_LEAGUE ** 2
    prec[o_a:o_d + nt] = 1.0 / PRIOR_SD_TEAM ** 2
    if venue:
        prec[o_u:o_v + nt] = 1.0 / PRIOR_SD_VENUE ** 2
    prec[0] = 1e-4
    theta = np.zeros(P)
    theta[0] = math.log(max(float((y * wv).sum() / max(wv.sum(), 1e-9)), 0.3))
    theta[1] = PRIOR_HOME[0]
    for _ in range(iters):
        eta = X @ theta
        lam = np.exp(np.clip(eta, -6, 4))
        grad = X.T @ (wv * (y - lam)) - prec * (theta - prior_mean)
        H = (X * (wv * lam)[:, None]).T @ X + np.diag(prec)
        try:
            step = np.linalg.solve(H, grad)
        except np.linalg.LinAlgError:
            return None
        theta += step
        if float(np.abs(step).max()) < 1e-7:
            break
    try:
        cov = np.linalg.inv((X * (wv * np.exp(np.clip(X @ theta, -6, 4)))[:, None]).T @ X + np.diag(prec))
    except np.linalg.LinAlgError:
        return None
    h, a = ti[home], ti[away]
    lidx = li.get(str(league))
    zh, za = np.zeros(P), np.zeros(P)
    zh[[0, 1, o_a + h, o_d + a]] = [1.0, 1.0, 1.0, -1.0]
    za[[0, o_a + a, o_d + h]] = [1.0, 1.0, -1.0]
    if lidx is not None:
        zh[o_l + lidx] = 1.0
        za[o_l + lidx] = 1.0
    if venue:
        zh[o_u + h] += 1.0
        zh[o_v + a] += 1.0
        za[o_u + a] -= 1.0
        za[o_v + h] -= 1.0
    mh, ma = float(zh @ theta), float(za @ theta)
    vh, va = float(zh @ cov @ zh), float(za @ cov @ za)
    return {"mh": mh, "vh": vh, "ma": ma, "va": va, "teams": nt, "games": len(games), "home_games": hc,
            "away_games": ac}


def hb_grid(game, *, venue=False, weight_extra=None):
    fit = fit_hb(game["games"], game["home_id"], game["away_id"], game.get("league_id"), venue=venue,
                 weight_extra=weight_extra)
    if fit is None:
        return None, None
    return predictive_grid(fit["mh"], fit["vh"], fit["ma"], fit["va"]), fit


# --------------------------------------------------------------- dynamic state-space (EKF)

def run_ss(games, home=None, away=None, *, q=SS_Q, p0=SS_P0, record=False):
    """Extended Kalman filter over earlier games in time order. Returns the state at the end
    (and, with ``record``, each game's one-step-ahead expected goals for change points)."""
    if not games:
        return None
    hg = np.array([g[4] for g in games], dtype=float)
    ag = np.array([g[5] for g in games], dtype=float)
    mu = math.log(max(ag.mean(), 0.3))
    eta = math.log(max(hg.mean(), 0.3)) - mu
    lmu = {}
    for g in games:
        lmu.setdefault(str(g[6]), []).append(g[4] + g[5])
    lvl = {l: math.log(max(np.mean(v), 0.5) / max(hg.mean() + ag.mean(), 0.5)) * min(1.0, len(v) / 30.0)
           for l, v in lmu.items()}
    att, dfn, pa, pd, last = {}, {}, {}, {}, {}
    trace = []

    def get(t, age):
        if t not in att:
            att[t], dfn[t], pa[t], pd[t], last[t] = 0.0, 0.0, p0, p0, age
        dt = max(last[t] - age, 0.0)        # ages decrease as time moves forward
        pa[t] += q * dt
        pd[t] += q * dt
        last[t] = age
    for g in games:
        h, a, age = g[2], g[3], g[7]
        get(h, age)
        get(a, age)
        lv = lvl.get(str(g[6]), 0.0)
        lam_h = math.exp(mu + eta + lv + att[h] - dfn[a])
        lam_a = math.exp(mu + lv + att[a] - dfn[h])
        if record:
            trace.append((h, a, lam_h, lam_a, g[4], g[5]))
        for y, lam, at, de in ((g[4], lam_h, h, a), (g[5], lam_a, a, h)):
            s = lam * lam * (pa[at] + pd[de]) + lam
            ka, kd = pa[at] * lam / s, pd[de] * lam / s
            innov = y - lam
            att[at] += ka * innov
            dfn[de] -= kd * innov
            pa[at] *= max(1.0 - ka * lam, 0.05)
            pd[de] *= max(1.0 - kd * lam, 0.05)
    out = {"mu": mu, "eta": eta, "lvl": lvl, "att": att, "dfn": dfn, "pa": pa, "pd": pd, "last": last}
    if record:
        out["trace"] = trace
    return out


def ss_grid(game):
    games = game["games"]
    home, away = game["home_id"], game["away_id"]
    if sum(1 for g in games if home in (g[2], g[3])) < MIN_TEAM_GAMES or \
            sum(1 for g in games if away in (g[2], g[3])) < MIN_TEAM_GAMES:
        return None, None
    st = run_ss(games)
    if st is None or home not in st["att"] or away not in st["att"]:
        return None, None
    for t in (home, away):                       # predict to kickoff (age 0)
        st["pa"][t] += SS_Q * st["last"][t]
        st["pd"][t] += SS_Q * st["last"][t]
    lv = st["lvl"].get(str(game.get("league_id")), 0.0)
    mh = st["mu"] + st["eta"] + lv + st["att"][home] - st["dfn"][away]
    ma = st["mu"] + lv + st["att"][away] - st["dfn"][home]
    vh = st["pa"][home] + st["pd"][away]
    va = st["pa"][away] + st["pd"][home]
    return predictive_grid(mh, vh, ma, va), {"mh": mh, "ma": ma, "vh": vh, "va": va}


# --------------------------------------------------------------- change points

def change_points(games, teams):
    """{team: index into ``games`` of the detected change (None)} from two-sided CUSUM on
    standardised goal-difference residuals of the state-space one-step-ahead forecasts."""
    st = run_ss(games, record=True)
    out = {}
    if st is None:
        return out
    for team in teams:
        z = []
        for i, (h, a, lh, la, yh, ya) in enumerate(st["trace"]):
            if team == h:
                z.append((i, ((yh - lh) - (ya - la)) / math.sqrt(lh + la)))
            elif team == a:
                z.append((i, ((ya - la) - (yh - lh)) / math.sqrt(lh + la)))
        z = z[-30:]
        sp = sn = 0.0
        start_p = start_n = None
        alarm = None
        for i, x in z:
            sp, sn = max(0.0, sp + x - CUSUM_K), max(0.0, sn - x - CUSUM_K)
            if sp == 0.0:
                start_p = None
            elif start_p is None:
                start_p = i
            if sn == 0.0:
                start_n = None
            elif start_n is None:
                start_n = i
            if sp > CUSUM_H and start_p is not None:
                alarm = start_p
            if sn > CUSUM_H and start_n is not None:
                alarm = start_n
        out[team] = alarm
    return out


def cp_grid(game):
    games = game["games"]
    if not games:
        return None, None
    cps = change_points(games, (game["home_id"], game["away_id"]))
    extra = np.ones(len(games))
    changed = {t: i for t, i in cps.items() if i is not None}
    for t, i in changed.items():
        for j, g in enumerate(games[:i]):
            if t in (g[2], g[3]):
                extra[j] *= CP_DOWNWEIGHT
    grid, fit = hb_grid(game, weight_extra=extra)
    return grid, {"changed": changed, **(fit or {})}


# --------------------------------------------------------------- layers on an existing grid

def tilt(q, th, ta):
    w = np.exp(th * _H + ta * _A)
    out = q * w
    return out / out.sum()


LHC_NAMES = ("d0", "d1", "d2", "z0", "z1", "z2", "t0", "t1", "t2")
_DRAW = (_H == _A).astype(float)
_ZERO = ((_H == 0) & (_A == 0)).astype(float)
_FOUR = ((_H + _A) >= 4).astype(float)


def lhc_features(q):
    eh, ea = M.expected_goals(q)
    home, _, away = M.outcome(q)
    return np.array([1.0, (eh + ea) - 2.6, abs(home - away)])


def lhc_apply(q, params):
    if not params:
        return q
    x = lhc_features(q)
    p = np.array([params.get(n, 0.0) for n in LHC_NAMES]).reshape(3, 3)
    bd, bz, bt = p @ x
    out = q * np.exp(bd * _DRAW + bz * _ZERO + bt * _FOUR)
    return out / out.sum()


def pi_features(game):
    f = game.get("feats") or {}
    if not f.get("has_players"):
        return None
    return {"patt_h": f.get("patt_h", 0.0), "patt_a": f.get("patt_a", 0.0),
            "pdef_h": f.get("pdef_h", 0.0), "pdef_a": f.get("pdef_a", 0.0)}


def pi_apply(q, feats, params):
    """Home rate tilt: -alpha x home attacking share missing + beta x away defensive share missing."""
    if not feats or not params:
        return q
    al, be = params.get("alpha", 0.0), params.get("beta", 0.0)
    th = -al * feats["patt_h"] + be * feats["pdef_a"]
    ta = -al * feats["patt_a"] + be * feats["pdef_h"]
    return tilt(q, th, ta)


def ls_mixture(q, scenario, params):
    """Line-up scenario mixture for one match when the XI is unknown.

    ``scenario``: {"home": (p_start, share), "away": (p_start, share)} with p_start the
    historical start rate of the side's top contributor (from earlier known XIs) and share
    his share of the side's goals+assists. ``params["kappa"]``: scoring-rate loss per unit
    share when he is missing (fitted on earlier days)."""
    if not scenario or not params or not params.get("kappa"):
        return q
    kappa = params["kappa"]
    out = np.zeros_like(q)
    hs, as_ = scenario.get("home") or (1.0, 0.0), scenario.get("away") or (1.0, 0.0)
    for ph, th in ((hs[0], 0.0), (1 - hs[0], math.log(max(1 - kappa * hs[1], 0.2)))):
        for pa, ta in ((as_[0], 0.0), (1 - as_[0], math.log(max(1 - kappa * as_[1], 0.2)))):
            if ph * pa > 0:
                out += ph * pa * tilt(q, th, ta)
    return out / out.sum()


# --------------------------------------------------------------- pooling and fitting (chronological)

def pool(base, other, w):
    if other is None or not w:
        return base
    s = (1 - w) * np.log(np.maximum(base, 1e-15)) + w * np.log(np.maximum(other, 1e-15))
    s -= s.max()
    q = np.exp(s)
    return q / q.sum()


def ll(q, actual):
    h, a = actual
    return -math.log(max(float(q[min(h, G - 1), min(a, G - 1)]), 1e-15))


def fit_scalar(objective, lo, hi, n=41):
    """Minimise a 1-D objective on a grid then refine (golden section): robust, no gradients."""
    xs = np.linspace(lo, hi, n)
    vals = [objective(x) for x in xs]
    i = int(np.argmin(vals))
    a, b = xs[max(i - 1, 0)], xs[min(i + 1, n - 1)]
    gr = (math.sqrt(5) - 1) / 2
    c, d = b - gr * (b - a), a + gr * (b - a)
    fc, fd = objective(c), objective(d)
    for _ in range(30):
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - gr * (b - a)
            fc = objective(c)
        else:
            a, c, fc = c, d, fd
            d = a + gr * (b - a)
            fd = objective(d)
    x = (a + b) / 2
    return (x, objective(x)) if objective(x) <= vals[i] else (xs[i], vals[i])


def fit_pool_weight(pairs, ridge=2.0):
    """w in [0, 1] for pool(base, other, w), maximum penalised likelihood on ``pairs``
    [(base, other, actual)]; ridge in summed nats."""
    pairs = [p for p in pairs if p[1] is not None]
    if not pairs:
        return 0.0, 0.0
    cells = [(min(a[0], G - 1) * G + min(a[1], G - 1)) for _, _, a in pairs]
    lb = np.array([np.log(np.maximum(b, 1e-15)).ravel() for b, _, _ in pairs])
    lo = np.array([np.log(np.maximum(o, 1e-15)).ravel() for _, o, _ in pairs])
    idx = np.arange(len(pairs))

    def obj(w):
        s = (1 - w) * lb + w * lo
        mx = s.max(axis=1, keepdims=True)
        lz = np.log(np.exp(s - mx).sum(axis=1)) + mx[:, 0]
        return float((lz - s[idx, cells]).sum()) + 0.5 * ridge * w * w
    return fit_scalar(obj, 0.0, 1.0)


def fit_lhc(pairs, ridge=20.0):
    """Conditional calibration parameters on [(grid, actual)] (coordinate search, ridge)."""
    if len(pairs) < 300:
        return {}
    feats = np.array([lhc_features(q) for q, _ in pairs])
    lq = np.array([np.log(np.maximum(q, 1e-15)).ravel() for q, _ in pairs])
    cells = np.array([min(a[0], G - 1) * G + min(a[1], G - 1) for _, a in pairs])
    ind = np.stack([_DRAW.ravel(), _ZERO.ravel(), _FOUR.ravel()])       # (3, C)
    idx = np.arange(len(pairs))

    def nll(p):
        b = feats @ p.reshape(3, 3).T                                     # (N, 3)
        s = lq + b @ ind
        mx = s.max(axis=1, keepdims=True)
        lz = np.log(np.exp(s - mx).sum(axis=1)) + mx[:, 0]
        return float((lz - s[idx, cells]).sum()) + 0.5 * ridge * float(p @ p)
    p = np.zeros(9)
    best = nll(p)
    for _ in range(4):
        for j in range(9):
            def f(x, j=j):
                t = p.copy()
                t[j] = x
                return nll(t)
            x, v = fit_scalar(f, -0.6, 0.6, n=13)
            if v < best:
                p[j], best = x, v
    return {n: round(float(v), 5) for n, v in zip(LHC_NAMES, p) if abs(v) > 1e-6}


def fit_pi(items, ridge=5.0):
    """alpha, beta >= 0 on [(grid, feats, actual)] for games with player shares."""
    items = [x for x in items if x[1]]
    if len(items) < 150:
        return {}, len(items)
    best = ({}, sum(ll(q, a) for q, _, a in items))
    for al in np.linspace(0, 1.5, 7):
        for be in np.linspace(0, 1.5, 7):
            p = {"alpha": al, "beta": be}
            v = sum(ll(pi_apply(q, f, p), a) for q, f, a in items) + 0.5 * ridge * (al * al + be * be)
            if v < best[1]:
                best = (p, v)
    return best[0], len(items)


# --------------------------------------------------------------- registered prospective hypothesis

def dpm_apply(q, plain):
    """Draw-preserving market (hypothesis registered 13 Dec 2026 from the draw investigation,
    tested only on games after that day): give the grid the draw share the plain bookmaker
    exact-score market had, keeping the grid's home/away split and its shape within each part."""
    if plain is None:
        return q
    target = float(np.trace(plain))
    draw = float(np.trace(q))
    if not 0 < draw < 1 or not 0 < target < 1:
        return q
    out = q * np.where(_H == _A, target / draw, (1 - target) / (1 - draw))
    return out / out.sum()
