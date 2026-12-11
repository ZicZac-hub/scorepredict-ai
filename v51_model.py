"""V51 full-evidence model: the maths, with no network and no file access.

Owner's request (11 Dec 2026): use every source, not just bookmaker odds, so the
exact-score double is built from team history, head-to-head, form, injuries,
line-ups, expected goals and outside predictions as well. How much each source
counts is MEASURED on settled games (``fit``), never set by hand.

Pieces
======

* **Market.** V49 probabilities (bookmaker-led exact scores, smoothed with a
  fitted goal model): the starting point, because on 2,294 settled games no
  single extra fact beat them.
* **Team history.** A time-weighted Poisson team-strength model (attack,
  defence, home advantage, shrunk towards average) fitted on every finished
  game known before kickoff: both teams' last three seasons in all
  competitions plus the full fixture lists of the match's league(s). Recent
  games count more (half-life in days), so current form is inside it.
* **Home and away form (venue).** The home side's games AT HOME and the away
  side's games AWAY only, each compared with what the fitted strengths
  expected against those opponents, time-weighted and shrunk by six games
  towards "as expected" (``venue_rates``). Needs five or more of each.
* **Head-to-head.** Every past meeting the provider has (at least the last
  five where they exist): time-weighted, a meeting at the other team's ground
  counted 60%, shrunk towards the history rates (five games' worth of
  prior), so one old 4-0 cannot dominate.
* **Draw correction.** One fitted factor on every draw score (``c_draw``),
  in case all sources together give draws too little or too much.
* **Expected goals.** Sportmonks historical xG (top five leagues), when stored.
* **Predictions.** API-Football's and GOAL API's own win/draw/win chances,
  turned into goal rates with the market's total goals.
* **Availability.** Injured or suspended players and, once published,
  changes in the starting XI against each team's previous match. These tilt
  each side's goal rate: ``q(h, a) ~ q(h, a) * m_home**h * m_away**a``.

Sources are pooled geometrically: ``log q = (1 - sum w) log market + sum w log
source`` for the sources a match has. Weights and availability coefficients
come from ``fit`` (maximum likelihood on settled games with a prior that pulls
every weight to zero), so a source that does not predict real scores better
than the market ends up near zero weight. A source with fewer than
``MIN_ROWS`` settled games is not fitted at all (weight exactly zero).
"""
from collections import defaultdict
from datetime import datetime, timezone
import math

import numpy as np

G = 11                                 # goals 0..10 per side, as in V47/V49
COMPONENTS = ("history", "venue", "h2h", "xg", "prediction", "goal_api")
FEATURES = ("miss", "chg")             # players missing; starting-XI changes
COEFS = ("a_miss", "d_miss", "a_chg", "d_chg", "c_draw")
PARAMS = tuple("w_" + c for c in COMPONENTS) + COEFS
GROUPS = {"history": ("w_history",), "venue": ("w_venue",), "h2h": ("w_h2h",), "xg": ("w_xg",),
          "prediction": ("w_prediction",), "goal_api": ("w_goal_api",), "injuries": ("a_miss", "d_miss"),
          "lineups": ("a_chg", "d_chg"), "draw": ("c_draw",)}
MIN_ROWS = 150                         # settled games before a source may get any weight
WEIGHT_PRIOR_SD = 0.3                  # prior pulling each weight to 0
COEF_PRIOR_SD = 1.0                    # prior pulling each availability coefficient to 0
MAX_WEIGHT = 0.9
MAX_MISSING = 8                        # players missing counted up to this
HALF_LIVES = (90, 180, 365)            # days; chosen on the training days only
DEFAULT_HALF_LIFE = 180
H2H_PRIOR_GAMES = 5.0
H2H_HALF_LIFE = 730
H2H_OTHER_VENUE = 0.6                  # a meeting at the other team's ground counts 60%
VENUE_PRIOR_GAMES = 6.0                # home-only / away-only form shrunk towards overall strength
MIN_VENUE_GAMES = 5                    # at least five home games (home side) and five away games (away side)
DRAW_PRIOR_SD = 0.3
STRENGTH_RIDGE = 3.0                   # weighted games' worth of pull to league average
DEFAULT_RHO = -0.05


# --------------------------------------------------------------- grids

def _ts(value):
    if isinstance(value, datetime):
        dt = value
    else:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.timestamp()


def to_matrix(probs):
    """{(h, a): p} -> 11x11 array (scores above 10 folded into 10), normalised."""
    m = np.zeros((G, G))
    for (h, a), p in probs.items():
        m[min(int(h), G - 1), min(int(a), G - 1)] += float(p)
    s = m.sum()
    if not s > 0:
        raise ValueError("empty_grid")
    return m / s


def to_probs(m, floor=1e-12):
    return {(h, a): float(m[h, a]) for h in range(G) for a in range(G) if m[h, a] > floor}


def _poisson_vec(lam):
    k = np.arange(G)
    logp = -lam + k * math.log(max(lam, 1e-9)) - np.array([math.lgamma(x + 1) for x in k])
    return np.exp(logp)


def dc_matrix(lh, la, rho=DEFAULT_RHO):
    lh, la = max(float(lh), 0.02), max(float(la), 0.02)
    m = np.outer(_poisson_vec(lh), _poisson_vec(la))
    tau = np.ones((G, G))
    tau[0, 0] = max(1 - lh * la * rho, 1e-6)
    tau[0, 1] = max(1 + lh * rho, 1e-6)
    tau[1, 0] = max(1 + la * rho, 1e-6)
    tau[1, 1] = max(1 - rho, 1e-6)
    m = np.maximum(m * tau, 1e-12)
    return m / m.sum()


def expected_goals(m):
    k = np.arange(G)
    return float((m.sum(axis=1) * k).sum()), float((m.sum(axis=0) * k).sum())


def outcome(m):
    home = float(np.tril(m, -1).sum())
    away = float(np.triu(m, 1).sum())
    return home, max(0.0, 1 - home - away), away


# --------------------------------------------------------------- team history

def fit_strength(games, before, *, half_life=DEFAULT_HALF_LIFE, ridge=STRENGTH_RIDGE, iters=40):
    """Time-weighted Poisson team strengths from finished games before ``before``.

    ``games``: iterable of dicts with kickoff_utc, home_id, away_id, hg, ag.
    Returns None with fewer than 10 usable games.
    """
    cutoff = _ts(before)
    seen, rows = set(), []
    for g in games:
        try:
            key = str(g.get("fixture_id") or (g["kickoff_utc"], g["home_id"], g["away_id"]))
            t = _ts(g["kickoff_utc"])
            hg, ag = int(g["hg"]), int(g["ag"])
        except (KeyError, TypeError, ValueError):
            continue
        if t >= cutoff or key in seen or hg < 0 or ag < 0:
            continue
        seen.add(key)
        rows.append((str(g["home_id"]), str(g["away_id"]), hg, ag, t))
    if len(rows) < 10:
        return None
    teams = sorted({r[0] for r in rows} | {r[1] for r in rows})
    index = {t: i for i, t in enumerate(teams)}
    h = np.array([index[r[0]] for r in rows])
    a = np.array([index[r[1]] for r in rows])
    yh = np.array([r[2] for r in rows], dtype=float)
    ya = np.array([r[3] for r in rows], dtype=float)
    age = (cutoff - np.array([r[4] for r in rows])) / 86400.0
    w = 0.5 ** (age / float(half_life))
    n = len(teams)
    att, dfn = np.zeros(n), np.zeros(n)
    mu = math.log(max((yh * w).sum() + (ya * w).sum(), 1e-6) / (2 * w.sum()))
    home = 0.2
    for _ in range(iters):
        lh = np.exp(mu + home + att[h] - dfn[a])
        la = np.exp(mu + att[a] - dfn[h])
        # attack
        g_att = np.bincount(h, w * (yh - lh), n) + np.bincount(a, w * (ya - la), n) - ridge * att
        h_att = np.bincount(h, w * lh, n) + np.bincount(a, w * la, n) + ridge
        att += g_att / h_att
        lh = np.exp(mu + home + att[h] - dfn[a])
        la = np.exp(mu + att[a] - dfn[h])
        # defence (higher = concedes less)
        g_def = -np.bincount(a, w * (yh - lh), n) - np.bincount(h, w * (ya - la), n) - ridge * dfn
        h_def = np.bincount(a, w * lh, n) + np.bincount(h, w * la, n) + ridge
        dfn += g_def / h_def
        lh = np.exp(mu + home + att[h] - dfn[a])
        la = np.exp(mu + att[a] - dfn[h])
        mu += ((w * (yh - lh)).sum() + (w * (ya - la)).sum()) / ((w * lh).sum() + (w * la).sum())
        lh = np.exp(mu + home + att[h] - dfn[a])
        home += (w * (yh - lh)).sum() / ((w * lh).sum() + 1.0)
        home = min(max(home, -0.3), 0.7)
    return {"mu": mu, "home": home, "att": dict(zip(teams, att.tolist())),
            "def": dict(zip(teams, dfn.tolist())), "games": len(rows),
            "weight": float(w.sum()), "half_life": half_life,
            "team_games": {t: int(c) for t, c in zip(teams, np.bincount(h, minlength=n) + np.bincount(a, minlength=n))}}


def match_rates(strength, home_id, away_id):
    """Expected goals for this match from fitted strengths (unknown teams = average)."""
    if not strength:
        return None
    att, dfn = strength["att"], strength["def"]
    home_id, away_id = str(home_id), str(away_id)
    lh = math.exp(strength["mu"] + strength["home"] + att.get(home_id, 0.0) - dfn.get(away_id, 0.0))
    la = math.exp(strength["mu"] + att.get(away_id, 0.0) - dfn.get(home_id, 0.0))
    return min(max(lh, 0.05), 6.0), min(max(la, 0.05), 6.0)


def team_games(strength, team_id):
    return int(((strength or {}).get("team_games") or {}).get(str(team_id), 0))


def h2h_rates(games, home_id, away_id, before, prior, *, k=H2H_PRIOR_GAMES, half_life=H2H_HALF_LIFE):
    """Shrink the history rates towards what the two teams scored against each other."""
    if not prior:
        return None, 0
    cutoff = _ts(before)
    home_id, away_id = str(home_id), str(away_id)
    sw, gh, ga, n = 0.0, 0.0, 0.0, 0
    for g in games or ():
        try:
            t = _ts(g["kickoff_utc"])
            hid, aid, hg, ag = str(g["home_id"]), str(g["away_id"]), int(g["hg"]), int(g["ag"])
        except (KeyError, TypeError, ValueError):
            continue
        if t >= cutoff or {hid, aid} != {home_id, away_id}:
            continue
        w = 0.5 ** ((cutoff - t) / 86400.0 / half_life) * (1.0 if hid == home_id else H2H_OTHER_VENUE)
        ours, theirs = (hg, ag) if hid == home_id else (ag, hg)
        sw, gh, ga, n = sw + w, gh + w * ours, ga + w * theirs, n + 1
    if n == 0:
        return None, 0
    lh = (k * prior[0] + gh) / (k + sw)
    la = (k * prior[1] + ga) / (k + sw)
    return (max(lh, 0.05), max(la, 0.05)), n


def venue_rates(games, strength, home_id, away_id, before, *, half_life=DEFAULT_HALF_LIFE,
                k=VENUE_PRIOR_GAMES):
    """Goal rates from the home side's HOME games and the away side's AWAY games only.

    For each of those games the fitted strengths say how many goals were
    expected (opponent quality included); the team's real goals for and
    against are compared with that, time-weighted and shrunk by ``k`` games
    towards "as expected". The match rates are the overall history rates
    scaled by: home attack at home x away defence away (home goals), and
    away attack away x home defence at home (away goals).
    """
    if not strength:
        return None
    cutoff = _ts(before)
    home_id, away_id = str(home_id), str(away_id)
    att, dfn, mu, home = strength["att"], strength["def"], strength["mu"], strength["home"]
    sums = {"h_for": [0.0, 0.0, 0], "h_against": [0.0, 0.0, 0], "a_for": [0.0, 0.0, 0],
            "a_against": [0.0, 0.0, 0]}
    seen = set()
    for g in games or ():
        try:
            fid = str(g.get("fixture_id"))
            t = _ts(g["kickoff_utc"])
            hid, aid, hg, ag = str(g["home_id"]), str(g["away_id"]), int(g["hg"]), int(g["ag"])
        except (KeyError, TypeError, ValueError):
            continue
        if t >= cutoff or fid in seen:
            continue
        seen.add(fid)
        w = 0.5 ** ((cutoff - t) / 86400.0 / half_life)
        exp_h = math.exp(mu + home + att.get(hid, 0.0) - dfn.get(aid, 0.0))
        exp_a = math.exp(mu + att.get(aid, 0.0) - dfn.get(hid, 0.0))
        if hid == home_id:                      # home side playing at home
            for key, real, exp in (("h_for", hg, exp_h), ("h_against", ag, exp_a)):
                sums[key][0] += w * real
                sums[key][1] += w * exp
                sums[key][2] += 1
        if aid == away_id:                      # away side playing away
            for key, real, exp in (("a_for", ag, exp_a), ("a_against", hg, exp_h)):
                sums[key][0] += w * real
                sums[key][1] += w * exp
                sums[key][2] += 1
    n_home, n_away = sums["h_for"][2], sums["a_for"][2]
    if n_home < MIN_VENUE_GAMES or n_away < MIN_VENUE_GAMES:
        return {"rates": None, "home_games_at_home": n_home, "away_games_away": n_away}

    def ratio(key):
        real, exp, n = sums[key]
        per_game = exp / max(n, 1)
        return (real + k * per_game) / (exp + k * per_game)

    base = match_rates(strength, home_id, away_id)
    r = {key: ratio(key) for key in sums}
    lh = base[0] * r["h_for"] * r["a_against"]
    la = base[1] * r["a_for"] * r["h_against"]
    return {"rates": (min(max(lh, 0.05), 6.0), min(max(la, 0.05), 6.0)),
            "home_games_at_home": n_home, "away_games_away": n_away,
            "ratios": {key: round(v, 3) for key, v in r.items()}}


def venue_record(games, team_id, venue, before, n=10):
    """Last ``n`` games of a team at one venue ('H' or 'A'): W/D/L, goals and scores."""
    cutoff = _ts(before)
    team_id = str(team_id)
    rows = []
    for g in games or ():
        try:
            t = _ts(g["kickoff_utc"])
            hid, aid, hg, ag = str(g["home_id"]), str(g["away_id"]), int(g["hg"]), int(g["ag"])
        except (KeyError, TypeError, ValueError):
            continue
        if t >= cutoff or (venue == "H" and hid != team_id) or (venue == "A" and aid != team_id):
            continue
        gf, ga = (hg, ag) if venue == "H" else (ag, hg)
        rows.append((t, gf, ga, str(g.get("fixture_id"))))
    rows = sorted({r[3]: r for r in rows}.values(), reverse=True)[:n]
    if not rows:
        return None
    return {"games": len(rows), "won": sum(gf > ga for _, gf, ga, _ in rows),
            "drawn": sum(gf == ga for _, gf, ga, _ in rows), "lost": sum(gf < ga for _, gf, ga, _ in rows),
            "goals_for_per_game": round(sum(gf for _, gf, _, _ in rows) / len(rows), 2),
            "goals_against_per_game": round(sum(ga for _, _, ga, _ in rows) / len(rows), 2),
            "scores": [f"{gf}-{ga}" for _, gf, ga, _ in rows]}


def h2h_summary(games, home_id, away_id, before, n=10):
    """The last ``n`` meetings (all that exist if fewer), from the home side's point of view."""
    cutoff = _ts(before)
    home_id, away_id = str(home_id), str(away_id)
    rows = {}
    for g in games or ():
        try:
            t = _ts(g["kickoff_utc"])
            hid, aid, hg, ag = str(g["home_id"]), str(g["away_id"]), int(g["hg"]), int(g["ag"])
        except (KeyError, TypeError, ValueError):
            continue
        if t >= cutoff or {hid, aid} != {home_id, away_id}:
            continue
        ours, theirs = (hg, ag) if hid == home_id else (ag, hg)
        rows[str(g.get("fixture_id"))] = (t, ours, theirs, "H" if hid == home_id else "A",
                                          str(g["kickoff_utc"])[:10])
    rows = sorted(rows.values(), reverse=True)
    last = rows[:n]
    if not last:
        return {"meetings_found": 0}
    return {"meetings_found": len(rows), "used": len(last),
            "home_side_won": sum(o > t for _, o, t, _, _ in last), "drawn": sum(o == t for _, o, t, _, _ in last),
            "away_side_won": sum(o < t for _, o, t, _, _ in last),
            "avg_goals": round(sum(o + t for _, o, t, _, _ in last) / len(last), 2),
            "meetings": [{"date": d, "score": f"{o}-{t}", "venue": v} for _, o, t, v, d in last]}


def rates_from_outcome(p_home, p_draw, p_away, total):
    """Goal rates with this total whose home-minus-away win chance matches the given one."""
    s = p_home + p_draw + p_away
    if not s > 0 or not total > 0:
        return None
    target = (p_home - p_away) / s
    lo, hi = 0.02, 0.98
    for _ in range(50):
        mid = (lo + hi) / 2
        hw, _, aw = outcome(dc_matrix(total * mid, total * (1 - mid)))
        if hw - aw < target:
            lo = mid
        else:
            hi = mid
    share = (lo + hi) / 2
    return total * share, total * (1 - share)


def percent(value):
    """'45%' / 45 / 0.45 -> 0.45 (None if unreadable)."""
    try:
        x = float(str(value).strip().rstrip("%"))
    except (TypeError, ValueError):
        return None
    if not math.isfinite(x) or x < 0:
        return None
    return x / 100.0 if x > 1.0 else x


# --------------------------------------------------------------- availability

def features(home_missing, away_missing, home_changes, away_changes):
    """Scaled availability features; unknown values are neutral (0)."""
    def miss(x):
        return min(float(x or 0), MAX_MISSING) / MAX_MISSING
    def chg(x):
        return 0.0 if x is None else min(float(x), 11.0) / 11.0
    return {"miss_h": miss(home_missing), "miss_a": miss(away_missing),
            "chg_h": chg(home_changes), "chg_a": chg(away_changes)}


def multipliers(feats, coefs):
    f = feats or {}
    c = coefs or {}
    mh = math.exp(c.get("a_miss", 0.0) * f.get("miss_h", 0.0) + c.get("a_chg", 0.0) * f.get("chg_h", 0.0)
                  + c.get("d_miss", 0.0) * f.get("miss_a", 0.0) + c.get("d_chg", 0.0) * f.get("chg_a", 0.0))
    ma = math.exp(c.get("a_miss", 0.0) * f.get("miss_a", 0.0) + c.get("a_chg", 0.0) * f.get("chg_a", 0.0)
                  + c.get("d_miss", 0.0) * f.get("miss_h", 0.0) + c.get("d_chg", 0.0) * f.get("chg_h", 0.0))
    return mh, ma


_K = np.arange(G)


def tilt(m, mh, ma):
    """Exponential tilt of a score grid: each home goal x mh, each away goal x ma."""
    if mh == 1.0 and ma == 1.0:
        return m
    t = m * np.outer(mh ** _K, ma ** _K)
    return t / t.sum()


# --------------------------------------------------------------- pooling

def combine(market, comps, weights, feats=None, coefs=None):
    """V51 grid: geometric pool of the market and the available sources, then availability tilt."""
    total = sum(weights.get("w_" + c, 0.0) for c, m in comps.items() if m is not None)
    total = min(total, 0.95)
    logq = (1.0 - total) * np.log(np.maximum(market, 1e-15))
    for c, m in comps.items():
        w = weights.get("w_" + c, 0.0)
        if m is not None and w:
            logq += w * np.log(np.maximum(m, 1e-15))
    q = np.exp(logq - logq.max())
    q /= q.sum()
    q = tilt(q, *multipliers(feats, coefs))
    c = (coefs or {}).get("c_draw", 0.0)
    if c:
        q = q * np.where(np.eye(G, dtype=bool), math.exp(c), 1.0)
        q /= q.sum()
    return q


# --------------------------------------------------------------- fitting

def _stack(rows):
    n = len(rows)
    logm = np.stack([np.log(np.maximum(r["market"], 1e-15)).ravel() for r in rows])
    comps = {}
    for c in COMPONENTS:
        mask = np.array([r["comps"].get(c) is not None for r in rows])
        arr = np.zeros((n, G * G))
        for i, r in enumerate(rows):
            if mask[i]:
                arr[i] = np.log(np.maximum(r["comps"][c], 1e-15)).ravel()
        comps[c] = (mask, arr)
    feats = {k: np.array([(r.get("feats") or {}).get(k, 0.0) for r in rows]) for k in
             ("miss_h", "miss_a", "chg_h", "chg_a")}
    has = {"miss": np.array([bool((r.get("feats") or {}).get("has_injuries")) for r in rows]),
           "chg": np.array([bool((r.get("feats") or {}).get("has_lineups")) for r in rows])}
    actual = np.array([min(r["actual"][0], G - 1) * G + min(r["actual"][1], G - 1) for r in rows])
    hk = np.repeat(_K, G)[None, :]
    ak = np.tile(_K, G)[None, :]
    diag = (hk == ak).astype(float)
    return {"n": n, "logm": logm, "comps": comps, "feats": feats, "has": has, "actual": actual,
            "hk": hk, "ak": ak, "diag": diag}


def active_params(rows, min_rows=MIN_ROWS):
    """Which weights/coefficients have enough settled games to be fitted."""
    out = []
    for c in COMPONENTS:
        if sum(r["comps"].get(c) is not None for r in rows) >= min_rows:
            out.append("w_" + c)
    for f in FEATURES:
        key = "has_injuries" if f == "miss" else "has_lineups"
        if sum(bool((r.get("feats") or {}).get(key)) for r in rows) >= min_rows:
            out += ["a_" + f, "d_" + f]
    if len(rows) >= min_rows:
        out.append("c_draw")
    return out


def loglik(stack, params):
    """Per-game log probability of the real score under ``params``."""
    n = stack["n"]
    total = np.zeros(n)
    for c in COMPONENTS:
        w = params.get("w_" + c, 0.0)
        if w:
            total += w * stack["comps"][c][0]
    total = np.minimum(total, 0.95)
    logq = (1.0 - total)[:, None] * stack["logm"]
    for c in COMPONENTS:
        w = params.get("w_" + c, 0.0)
        if w:
            mask, arr = stack["comps"][c]
            logq += (w * mask)[:, None] * arr
    f = stack["feats"]
    lmh = (params.get("a_miss", 0.0) * f["miss_h"] + params.get("a_chg", 0.0) * f["chg_h"]
           + params.get("d_miss", 0.0) * f["miss_a"] + params.get("d_chg", 0.0) * f["chg_a"])
    lma = (params.get("a_miss", 0.0) * f["miss_a"] + params.get("a_chg", 0.0) * f["chg_a"]
           + params.get("d_miss", 0.0) * f["miss_h"] + params.get("d_chg", 0.0) * f["chg_h"])
    logq = logq + lmh[:, None] * stack["hk"] + lma[:, None] * stack["ak"]
    if params.get("c_draw", 0.0):
        logq = logq + params["c_draw"] * stack["diag"]
    top = logq.max(axis=1, keepdims=True)
    logz = top[:, 0] + np.log(np.exp(logq - top).sum(axis=1))
    return logq[np.arange(n), stack["actual"]] - logz


def _penalty(params, n):
    pen = 0.0
    for k, v in params.items():
        sd = WEIGHT_PRIOR_SD if k.startswith("w_") else DRAW_PRIOR_SD if k == "c_draw" else COEF_PRIOR_SD
        pen += v * v / (2 * sd * sd * n)
    return pen


def fit(rows, *, min_rows=MIN_ROWS, active=None):
    """Maximum-likelihood weights and coefficients with a prior pulling all of them to zero.

    Returns the fitted parameters (inactive ones exactly 0), the mean log
    probability of the real scores, and the market-only figure on the same games.
    """
    from v49_dc_challenger import _nelder_mead
    if not rows:
        return {"params": {p: 0.0 for p in PARAMS}, "active": [], "n": 0}
    stack = _stack(rows)
    active = list(active if active is not None else active_params(rows, min_rows))
    base = float(loglik(stack, {}).mean())

    def to_params(x):
        return dict(zip(active, x))

    def objective(x):
        p = to_params(x)
        bad = 0.0
        for k, v in p.items():
            if k.startswith("w_"):
                bad += max(0.0, -v) + max(0.0, v - MAX_WEIGHT)
            else:
                bad += max(0.0, abs(v) - 3.0)
        if sum(v for k, v in p.items() if k.startswith("w_")) > 0.95:
            bad += 1.0
        if bad:
            return 10.0 + bad
        return -float(loglik(stack, p).mean()) + _penalty(p, stack["n"])

    if active:
        x = _nelder_mead(objective, [0.05 if k.startswith("w_") else 0.0 for k in active],
                         step=0.1, iters=600)
        x = [min(max(v, 0.0), MAX_WEIGHT) if k.startswith("w_") else min(max(v, -3.0), 3.0)
             for k, v in zip(active, x)]
    else:
        x = []
    params = {p: 0.0 for p in PARAMS}
    params.update({k: round(float(v), 6) for k, v in zip(active, x)})
    return {"params": params, "active": active, "n": stack["n"],
            "mean_log_prob": float(loglik(stack, params).mean()), "market_mean_log_prob": base}


def mean_loglik(rows, params):
    return float(loglik(_stack(rows), params).mean()) if rows else None


def validated_groups(train, test, *, min_rows=MIN_ROWS):
    """Sources (in GROUPS order) that were fitted on the training days AND made the
    test days' real scores more likely than the sources accepted before them.

    A source that cannot be fitted on the training days (too few games there)
    or does not help on later days gets no live weight, however it fits overall.
    """
    trainable = set(active_params(train, min_rows))
    selected, steps = [], {}
    best = mean_loglik(test, {}) if test else None
    for group, names in GROUPS.items():
        if not all(n in trainable for n in names):
            steps[group] = {"status": "too_few_training_games"}
            continue
        if not test:
            steps[group] = {"status": "no_test_games"}
            continue
        trial = fit(train, active=[n for g in selected + [group] for n in GROUPS[g]])
        score = mean_loglik(test, trial["params"])
        keep = score > best
        steps[group] = {"status": "kept" if keep else "did_not_help_on_test_days",
                        "test_mean_log_prob": round(score, 5), "before": round(best, 5)}
        if keep:
            selected.append(group)
            best = score
    return selected, steps


def paired_gain(rows, params, *, reps=2000, seed=51):
    """Mean log-probability gain over the market on these games, with a 95% bootstrap range."""
    if not rows:
        return None
    stack = _stack(rows)
    diff = loglik(stack, params) - loglik(stack, {})
    rng = np.random.default_rng(seed)
    means = np.sort(np.array([diff[rng.integers(0, len(diff), len(diff))].mean() for _ in range(reps)]))
    return {"n": int(len(diff)), "mean": round(float(diff.mean()), 5),
            "low_95": round(float(means[int(0.025 * reps)]), 5),
            "high_95": round(float(means[int(0.975 * reps) - 1]), 5)}


def five_lines(first, second, k=10):
    """The k most likely joint scorelines of two independent grids."""
    a = sorted(((float(first[h, x]), (h, x)) for h in range(G) for x in range(G)), reverse=True)[:k]
    b = sorted(((float(second[h, x]), (h, x)) for h in range(G) for x in range(G)), reverse=True)[:k]
    joint = sorted(((pa * pb, sa, sb, pa, pb) for pa, sa in a for pb, sb in b),
                   key=lambda r: (-r[0], r[1], r[2]))[:k]
    return [{"score1": f"{sa[0]}-{sa[1]}", "score2": f"{sb[0]}-{sb[1]}", "first_probability": pa,
             "second_probability": pb, "joint_probability": p} for p, sa, sb, pa, pb in joint]
