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
* **Recent form (v3).** Each side's last ten games, goals for and against
  against what the strengths expected, shrunk by five games (``form_rates``).
* **Elo (v3).** Chronological Elo with a goal-difference multiplier over the
  same games, turned into goal rates with the market's draw chance and total.
* **Player impact (v3).** The share of a side's goals+assists and of its
  defenders' and goalkeeper's minutes that is missing (injury list, or not in
  the confirmed XI), from API-Football season player statistics seen before
  the lock; one fitted coefficient each.
* **Rest and congestion (v3).** Rest days (capped at seven) and games in the
  last 14 days, home minus away.
* **Calibration temperature (v3).** One fitted power on the whole grid
  (``c_temp``): corrects over- or under-confidence, kept only if it helps.

Scoring rules for research: log loss, Brier score over all scorelines, ranked
probability score of home/draw/away, and calibration tables (``reliability``).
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
COMPONENTS = ("history", "venue", "form", "elo", "h2h", "xg", "prediction", "goal_api", "xg_provider",
              "common", "similar")   # v6 (12 Dec): common opponents, similar-strength opponents
FEATURES = ("miss", "chg")             # players missing; starting-XI changes
# Goal-rate effects: coefficient -> (feature moving home goals, feature moving away goals);
# a leading "-" means the negative of that feature.
EFFECTS = {
    "a_miss": ("miss_h", "miss_a"),    # own players missing -> own goals
    "d_miss": ("miss_a", "miss_h"),    # opponent's players missing -> own goals
    "a_chg": ("chg_h", "chg_a"),       # own starting-XI changes -> own goals
    "d_chg": ("chg_a", "chg_h"),       # opponent's XI changes -> own goals
    "a_patt": ("patt_h", "patt_a"),    # share of own goals+assists missing -> own goals
    "d_pdef": ("pdef_a", "pdef_h"),    # share of opponent's defensive minutes missing -> own goals
    "c_rest": ("rest", "-rest"),       # rest-day advantage of the home side (home minus away, /7)
    "c_cong": ("cong", "-cong"),       # games in the last 14 days, home minus away (/3)
}
FEATURE_NAMES = ("miss_h", "miss_a", "chg_h", "chg_a", "patt_h", "patt_a", "pdef_h", "pdef_a", "rest", "cong")
COEFS = tuple(EFFECTS) + ("c_draw", "c_temp")
PARAMS = tuple("w_" + c for c in COMPONENTS) + COEFS
GROUPS = {"history": ("w_history",), "venue": ("w_venue",), "form": ("w_form",), "elo": ("w_elo",),
          "h2h": ("w_h2h",), "xg": ("w_xg",), "prediction": ("w_prediction",), "goal_api": ("w_goal_api",),
          "xg_provider": ("w_xg_provider",), "common": ("w_common",), "similar": ("w_similar",),
          "injuries": ("a_miss", "d_miss"), "lineups": ("a_chg", "d_chg"), "players": ("a_patt", "d_pdef"),
          "rest": ("c_rest", "c_cong"), "draw": ("c_draw",), "temperature": ("c_temp",)}
GROUP_FLAGS = {"injuries": "has_injuries", "lineups": "has_lineups", "players": "has_players",
               "rest": "has_rest"}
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
FORM_WINDOW = 10                       # recent-form residual: last ten games in any competition
FORM_PRIOR_GAMES = 5.0
ELO_K = 20.0
ELO_HOME = 60.0
MIN_ELO_GAMES = 10
MIN_VENUE_GAMES = 5                    # at least five home games (home side) and five away games (away side)
DRAW_PRIOR_SD = 0.3
STRENGTH_RIDGE = 3.0                   # weighted games' worth of pull to league average
DEFAULT_RHO = -0.05
XG_WINDOW = 20                         # each side's last 20 games with provider xG
XG_PRIOR_GAMES = 6.0                   # xG ratios shrunk by six games towards "as expected"
MIN_XG_GAMES = 5                       # at least five games with provider xG per side
# v6 (owner's upgrade brief, 12 Dec 2026). Both new sources start at weight 0 and only
# get live weight through ``validated_groups`` (fitted on 150+ settled games and better
# on unseen days), like every other source.
COMMON_PRIOR_GAMES = 6.0               # common-opponent strength ratio shrunk towards the history ratio
MIN_COMMON_OPPONENTS = 3               # at least three opponents both sides have played
COMMON_HALF_LIFE = 365                 # days; a common-opponent result from last season counts half
SIMILAR_ELO = 75.0                     # "similar strength": opponent's Elo at the time within this of the target
SIMILAR_PRIOR_GAMES = 6.0              # similar-opponent rates shrunk towards the history rates
MIN_SIMILAR_GAMES = 5                  # at least five games against similar opponents per side
SIMILAR_HALF_LIFE = 365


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


def meetings(home_id, away_id, *lists):
    """Every past meeting of the two teams found in any of ``lists`` (game dicts), one per fixture.

    v5 (12 Dec 2026): head-to-head used to read only the dedicated head-to-head
    list, which is fetched for big games only, so 137 of 1,604 research games
    had a meeting and the source could never be fitted (150 needed). The team
    and league histories already hold most past meetings; they are used too.
    A game without a fixture id is keyed by kickoff and team ids. No time
    filter here: ``h2h_rates`` and ``h2h_summary`` drop games at or after the cutoff.
    """
    pair = {str(home_id), str(away_id)}
    out = {}
    for games in lists:
        for g in games or ():
            try:
                hid, aid = str(g["home_id"]), str(g["away_id"])
                key = str(g.get("fixture_id") or (g["kickoff_utc"], hid, aid))
            except (KeyError, TypeError):
                continue
            if {hid, aid} == pair and key not in out:
                out[key] = g
    return list(out.values())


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


def xg_rates(games, stats, strength, home_id, away_id, before, *, n=XG_WINDOW, k=XG_PRIOR_GAMES,
             half_life=DEFAULT_HALF_LIFE, min_games=MIN_XG_GAMES):
    """Goal rates from PROVIDER-MEASURED expected goals (API-Football ``expected_goals``).

    For each side, its last ``n`` finished games before ``before`` that have provider
    xG for both teams: the side's xG for and against are compared with the goals the
    fitted strengths expected in that game (opponent quality and home advantage
    included), time-weighted and shrunk by ``k`` games towards "as expected". The home
    side's HOME games are used when it has ``min_games`` of them with xG, otherwise all
    its games; the same for the away side's AWAY games. Match rates = history rates x
    (home xG-for ratio x away xG-against ratio) for home goals, and the mirror for away.

    ``stats``: {fixture_id: {"home": {"xg": ...}, "away": {"xg": ...}}}, only records
    received by the decision cutoff (``v51_sources.evidence``). Only real provider xG is
    used: a game without it is skipped, never filled with a goal-based estimate.
    """
    if not strength or not stats:
        return None
    cutoff = _ts(before)
    att, dfn, mu, home = strength["att"], strength["def"], strength["mu"], strength["home"]
    per_team = {}
    for g in games or ():
        try:
            fid = str(g.get("fixture_id"))
            t = _ts(g["kickoff_utc"])
            hid, aid = str(g["home_id"]), str(g["away_id"])
        except (KeyError, TypeError, ValueError):
            continue
        st = stats.get(fid) or {}
        xh, xa = (st.get("home") or {}).get("xg"), (st.get("away") or {}).get("xg")
        if t >= cutoff or xh is None or xa is None:
            continue
        try:
            xh, xa = float(xh), float(xa)
        except (TypeError, ValueError):
            continue
        if not (math.isfinite(xh) and math.isfinite(xa)) or xh < 0 or xa < 0:
            continue
        eh = math.exp(mu + home + att.get(hid, 0.0) - dfn.get(aid, 0.0))
        ea = math.exp(mu + att.get(aid, 0.0) - dfn.get(hid, 0.0))
        for team, venue, xf, xag, ef, eag in ((hid, "H", xh, xa, eh, ea), (aid, "A", xa, xh, ea, eh)):
            per_team.setdefault(team, {})[fid] = (t, venue, xf, xag, ef, eag, fid)
    out = {"basis": {}, "games": {}, "fixtures": {}}
    ratios = {}
    for side, team, venue in (("h", str(home_id), "H"), ("a", str(away_id), "A")):
        mine = sorted((per_team.get(team) or {}).values(), reverse=True)
        at_venue = [r for r in mine if r[1] == venue][:n]
        use, basis = (at_venue, "home_games" if venue == "H" else "away_games") \
            if len(at_venue) >= min_games else (mine[:n], "all_games")
        out["basis"][side] = basis
        out["games"][side] = len(use)
        if len(use) < min_games:
            return {"rates": None, **out}
        sf = ef = sa = ea = 0.0
        out["fixtures"][side] = [row[-1] for row in use]
        for t, _, xf, xag, e_f, e_a, _ in use:
            w = 0.5 ** ((cutoff - t) / 86400.0 / half_life)
            sf, ef, sa, ea = sf + w * xf, ef + w * e_f, sa + w * xag, ea + w * e_a
        pf, pa = ef / len(use), ea / len(use)
        ratios[side + "_xg_for"] = (sf + k * pf) / (ef + k * pf)
        ratios[side + "_xg_against"] = (sa + k * pa) / (ea + k * pa)
    base = match_rates(strength, home_id, away_id)
    lh = base[0] * ratios["h_xg_for"] * ratios["a_xg_against"]
    la = base[1] * ratios["a_xg_for"] * ratios["h_xg_against"]
    return {"rates": (min(max(lh, 0.05), 6.0), min(max(la, 0.05), 6.0)), **out,
            "ratios": {key: round(v, 3) for key, v in ratios.items()}}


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


def _clean(games, before):
    cutoff = _ts(before)
    out = {}
    for g in games or ():
        try:
            t = _ts(g["kickoff_utc"])
            if t >= cutoff:
                continue
            out[str(g.get("fixture_id") or (g["kickoff_utc"], g["home_id"], g["away_id"]))] = (
                t, str(g["home_id"]), str(g["away_id"]), int(g["hg"]), int(g["ag"]))
        except (KeyError, TypeError, ValueError):
            continue
    return sorted(out.values())


def form_rates(games, strength, home_id, away_id, before, *, n=FORM_WINDOW, k=FORM_PRIOR_GAMES):
    """Recent form: each side's last ``n`` games (any venue), goals for and against
    compared with what the strengths expected against those opponents, shrunk by ``k``."""
    if not strength:
        return None
    att, dfn, mu, home = strength["att"], strength["def"], strength["mu"], strength["home"]
    rows = _clean(games, before)
    out = {}
    for side, team in (("h", str(home_id)), ("a", str(away_id))):
        mine = [r for r in rows if team in (r[1], r[2])][-n:]
        if len(mine) < 5:
            return {"rates": None, "games": len(mine)}
        sf = ef = sa = ea = 0.0
        for _, hid, aid, hg, ag in mine:
            eh = math.exp(mu + home + att.get(hid, 0.0) - dfn.get(aid, 0.0))
            eaw = math.exp(mu + att.get(aid, 0.0) - dfn.get(hid, 0.0))
            if hid == team:
                sf, ef, sa, ea = sf + hg, ef + eh, sa + ag, ea + eaw
            else:
                sf, ef, sa, ea = sf + ag, ef + eaw, sa + hg, ea + eh
        pf, pa = ef / len(mine), ea / len(mine)
        out[side + "_for"] = (sf + k * pf) / (ef + k * pf)
        out[side + "_against"] = (sa + k * pa) / (ea + k * pa)
    base = match_rates(strength, home_id, away_id)
    lh = base[0] * out["h_for"] * out["a_against"]
    la = base[1] * out["a_for"] * out["h_against"]
    return {"rates": (min(max(lh, 0.05), 6.0), min(max(la, 0.05), 6.0)), "games": n,
            "ratios": {key: round(v, 3) for key, v in out.items()}}


def elo_ratings(games, before, *, k=ELO_K, home=ELO_HOME):
    """Chronological Elo with a goal-difference multiplier (World Football Elo style)."""
    rating, played = {}, {}
    for _, hid, aid, hg, ag in _clean(games, before):
        rh, ra = rating.get(hid, 1500.0), rating.get(aid, 1500.0)
        expected = 1.0 / (1.0 + 10 ** (-(rh + home - ra) / 400.0))
        result = 1.0 if hg > ag else 0.5 if hg == ag else 0.0
        gd = abs(hg - ag)
        mult = 1.0 if gd <= 1 else 1.5 if gd == 2 else (11.0 + gd) / 8.0
        delta = k * mult * (result - expected)
        rating[hid], rating[aid] = rh + delta, ra - delta
        played[hid], played[aid] = played.get(hid, 0) + 1, played.get(aid, 0) + 1
    return rating, played


def elo_outcome(games, home_id, away_id, before, p_draw):
    """Home win / draw / away win from Elo, with the draw chance taken from the market."""
    rating, played = elo_ratings(games, before)
    home_id, away_id = str(home_id), str(away_id)
    if played.get(home_id, 0) < MIN_ELO_GAMES or played.get(away_id, 0) < MIN_ELO_GAMES:
        return None
    diff = rating[home_id] + ELO_HOME - rating[away_id]
    expected = 1.0 / (1.0 + 10 ** (-diff / 400.0))
    p_draw = min(max(float(p_draw), 0.05), 0.6)
    ph = min(max(expected - 0.5 * p_draw, 0.02), 1.0 - p_draw - 0.02)
    pa = 1.0 - ph - p_draw
    return {"home": ph, "draw": p_draw, "away": pa, "elo_home": round(rating[home_id], 1),
            "elo_away": round(rating[away_id], 1)}


def rest_features(games, home_id, away_id, kickoff):
    """Rest days (capped at 7) and games in the last 14 days, home side minus away side."""
    rows = _clean(games, kickoff)
    t0 = _ts(kickoff)
    out = {}
    for side, team in (("h", str(home_id)), ("a", str(away_id))):
        times = [r[0] for r in rows if team in (r[1], r[2])]
        if not times:
            return None
        out[side + "_rest"] = min((t0 - max(times)) / 86400.0, 7.0)
        out[side + "_14"] = sum(1 for t in times if t0 - t <= 14 * 86400)
    return {"rest": max(-1.0, min(1.0, (out["h_rest"] - out["a_rest"]) / 7.0)),
            "cong": max(-1.0, min(1.0, (out["h_14"] - out["a_14"]) / 3.0)),
            "home_rest_days": round(out["h_rest"], 1), "away_rest_days": round(out["a_rest"], 1),
            "home_games_14d": out["h_14"], "away_games_14d": out["a_14"]}


# --------------------------------------------------------------- v6: opponent-aware sources

def _neutral(team, home_id, away_id, hg, ag, home_factor):
    """``team``'s goals for and against in one game, with the home side's advantage taken out."""
    if home_id == team:
        return hg / home_factor, float(ag)
    return float(ag), hg / home_factor


def _clamp_rates(lh, la):
    return min(max(lh, 0.05), 6.0), min(max(la, 0.05), 6.0)


def common_rates(games, strength, home_id, away_id, before, total, *, k=COMMON_PRIOR_GAMES,
                 half_life=COMMON_HALF_LIFE, min_opponents=MIN_COMMON_OPPONENTS):
    """Common opponents: how each side did against the SAME opponents, home advantage removed.

    In the multiplicative goal model a side's goals against a shared opponent depend
    only on its own attack/defence and that opponent's, so over the common opponents
    goals_for(home)/goals_for(away) measures the home side's attack against the away
    side's, and goals_against(away)/goals_against(home) its defence. Their product,
    times the home factor, is the ratio of the two sides' expected goals in this match.
    That ratio is shrunk by ``k`` games towards the history model's ratio (results are
    not assumed to be transitive) and spread over the market's total goals: this source
    says who is stronger, not how many goals there will be. Meetings of the two sides
    are left to the head-to-head source.
    """
    if not strength or not total or total <= 0:
        return None
    hid, aid = str(home_id), str(away_id)
    hf = math.exp(strength["home"])
    t0 = _ts(before)
    per = {hid: defaultdict(lambda: [0.0, 0.0, 0.0, 0]), aid: defaultdict(lambda: [0.0, 0.0, 0.0, 0])}
    for t, h, a, hg, ag in _clean(games, before):
        if {h, a} == {hid, aid}:
            continue
        w = 0.5 ** ((t0 - t) / 86400.0 / half_life)
        for team in (hid, aid):
            if team in (h, a):
                gf, ga = _neutral(team, h, a, hg, ag, hf)
                cell = per[team][a if h == team else h]
                cell[0] += w * gf
                cell[1] += w * ga
                cell[2] += w
                cell[3] += 1
    common = sorted((set(per[hid]) & set(per[aid])) - {hid, aid})
    if len(common) < min_opponents:
        return {"rates": None, "opponents": len(common)}
    gf_h = ga_h = gf_a = ga_a = wsum = 0.0
    games_used = 0
    for c in common:
        ch, ca = per[hid][c], per[aid][c]
        wc = min(ch[2], ca[2])     # an opponent counts as much as the side that met it least (time-weighted)
        gf_h += wc * ch[0] / ch[2]
        ga_h += wc * ch[1] / ch[2]
        gf_a += wc * ca[0] / ca[2]
        ga_a += wc * ca[1] / ca[2]
        wsum += wc
        games_used += min(ch[3], ca[3])
    eps = 0.1 * wsum               # 0.1 goal per weighted game keeps a ratio finite when a side never scored
    ratio = hf * ((gf_h + eps) / (gf_a + eps)) * ((ga_a + eps) / (ga_h + eps))
    base = match_rates(strength, hid, aid)
    prior = base[0] / base[1]
    log_r = (games_used * math.log(ratio) + k * math.log(prior)) / (games_used + k)
    r = math.exp(log_r)
    lh, la = _clamp_rates(total * r / (1.0 + r), total / (1.0 + r))
    return {"rates": (lh, la), "opponents": len(common), "games": games_used,
            "ratio_common": round(ratio, 3), "ratio_history": round(prior, 3), "ratio_used": round(r, 3),
            "per_opponent_goals": {"home_for": round(gf_h / wsum, 3), "home_against": round(ga_h / wsum, 3),
                                   "away_for": round(gf_a / wsum, 3), "away_against": round(ga_a / wsum, 3)}}


def elo_history(games, before, *, k=ELO_K, home=ELO_HOME):
    """``elo_ratings`` plus every game with both sides' ratings BEFORE it was played."""
    rating, played, rows = {}, {}, []
    for t, hid, aid, hg, ag in _clean(games, before):
        rh, ra = rating.get(hid, 1500.0), rating.get(aid, 1500.0)
        rows.append((t, hid, aid, hg, ag, rh, ra))
        expected = 1.0 / (1.0 + 10 ** (-(rh + home - ra) / 400.0))
        result = 1.0 if hg > ag else 0.5 if hg == ag else 0.0
        gd = abs(hg - ag)
        mult = 1.0 if gd <= 1 else 1.5 if gd == 2 else (11.0 + gd) / 8.0
        delta = k * mult * (result - expected)
        rating[hid], rating[aid] = rh + delta, ra - delta
        played[hid], played[aid] = played.get(hid, 0) + 1, played.get(aid, 0) + 1
    return rating, played, rows


def similar_rates(games, strength, home_id, away_id, before, *, band=SIMILAR_ELO, k=SIMILAR_PRIOR_GAMES,
                  half_life=SIMILAR_HALF_LIFE, min_games=MIN_SIMILAR_GAMES):
    """Similar-strength opponents: the home side against opponents rated like the away side
    (Elo at the time of that game within ``band`` of the away side's Elo now), and the
    away side against opponents rated like the home side. Home advantage removed; each
    side's goals for and against shrunk by ``k`` games towards the history model, then

        home goals = home factor * sqrt(home scored v away-like * away conceded v home-like)
        away goals = sqrt(away scored v home-like * home conceded v away-like)
    """
    if not strength:
        return None
    hid, aid = str(home_id), str(away_id)
    rating, played, rows = elo_history(games, before)
    if played.get(hid, 0) < MIN_ELO_GAMES or played.get(aid, 0) < MIN_ELO_GAMES:
        return None
    hf = math.exp(strength["home"])
    t0 = _ts(before)

    def side(team, target):
        sf = sa = w = 0.0
        n = 0
        for t, h, a, hg, ag, rh, ra in rows:
            if team not in (h, a):
                continue
            opp, opp_rating = (a, ra) if h == team else (h, rh)
            if opp in (hid, aid) or abs(opp_rating - rating[target]) > band:
                continue
            wt = 0.5 ** ((t0 - t) / 86400.0 / half_life)
            gf, ga = _neutral(team, h, a, hg, ag, hf)
            sf, sa, w, n = sf + wt * gf, sa + wt * ga, w + wt, n + 1
        return sf, sa, w, n

    sf_h, sa_h, w_h, n_h = side(hid, aid)
    sf_a, sa_a, w_a, n_a = side(aid, hid)
    if n_h < min_games or n_a < min_games:
        return {"rates": None, "games": [n_h, n_a]}
    base = match_rates(strength, hid, aid)
    lh_n, la_n = base[0] / hf, base[1]          # neutral-ground expectations from the history model
    gf_h = (sf_h + k * lh_n) / (w_h + k)
    ga_a = (sa_a + k * lh_n) / (w_a + k)
    gf_a = (sf_a + k * la_n) / (w_a + k)
    ga_h = (sa_h + k * la_n) / (w_h + k)
    lh, la = _clamp_rates(hf * math.sqrt(gf_h * ga_a), math.sqrt(gf_a * ga_h))
    return {"rates": (lh, la), "games": [n_h, n_a], "elo": [round(rating[hid], 1), round(rating[aid], 1)],
            "band": band, "per_game": {"home_for_v_away_like": round(gf_h, 3),
                                       "home_against_v_away_like": round(ga_h, 3),
                                       "away_for_v_home_like": round(gf_a, 3),
                                       "away_against_v_home_like": round(ga_a, 3)}}


def grid_check(m, tol=1e-9):
    """Integrity of a score grid: finite, non-negative, sums to one, shape GxG.

    Scores above G-1 goals are folded into the last row/column by ``to_matrix``, so the
    high-score tail is inside the grid, never dropped. Returns the problems found (empty
    list = valid) and the derived home/draw/away, which add up to one by construction.
    """
    problems = []
    a = np.asarray(m, dtype=float)
    if a.shape != (G, G):
        problems.append(f"shape {a.shape}")
        return {"valid": False, "problems": problems}
    if not np.all(np.isfinite(a)):
        problems.append("non_finite")
    if np.any(a < 0):
        problems.append("negative")
    total = float(a.sum()) if np.all(np.isfinite(a)) else float("nan")
    if not abs(total - 1.0) <= tol:
        problems.append(f"sum {total}")
    out = {"valid": not problems, "problems": problems}
    if not problems:
        h, d, w = outcome(a)
        out.update({"home": h, "draw": d, "away": w,
                    "tail_mass_last_row_col": float(a[G - 1, :].sum() + a[:, G - 1].sum() - a[G - 1, G - 1])})
    return out


# --------------------------------------------------------------- scoring rules

def brier(m, actual):
    """Brier score over every scoreline (lower is better)."""
    y = np.zeros((G, G))
    y[min(actual[0], G - 1), min(actual[1], G - 1)] = 1.0
    return float(((m - y) ** 2).sum())


def rps(m, actual):
    """Ranked probability score of home win / draw / away win (lower is better)."""
    h, d, _ = outcome(m)
    o = (1.0, 0.0) if actual[0] > actual[1] else (0.0, 1.0) if actual[0] == actual[1] else (0.0, 0.0)
    return ((h - o[0]) ** 2 + (h + d - o[0] - o[1]) ** 2) / 2.0


def reliability(pairs, edges=(0.0, 0.06, 0.08, 0.10, 0.12, 0.14, 0.17, 1.0)):
    """Calibration table: predicted chance of the most likely score against how often it happened."""
    out = []
    for lo, hi in zip(edges, edges[1:]):
        sel = [(p, hit) for p, hit in pairs if lo <= p < hi]
        if sel:
            out.append({"bin": f"{lo:.0%}-{hi:.0%}", "games": len(sel),
                        "predicted": round(sum(p for p, _ in sel) / len(sel), 4),
                        "happened": round(sum(h for _, h in sel) / len(sel), 4)})
    return out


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
    """'45%' / 45 / 0.45 -> 0.45 (None if unreadable).

    A string with a percent sign is always a percentage ('0.5%' is 0.005). A bare
    number above 1 is a percentage; at or below 1 it is a fraction. Use
    ``percent_triplet`` for home/draw/away sets: it decides the unit once for
    the whole set and rejects mixed or impossible units.
    """
    text = str(value).strip() if value is not None else ""
    try:
        x = float(text.rstrip("%"))
    except (TypeError, ValueError):
        return None
    if not math.isfinite(x) or x < 0:
        return None
    if text.endswith("%"):
        return x / 100.0 if x <= 100.0 else None
    return x / 100.0 if x > 1.0 else x


def percent_triplet(values, tolerance=0.03):
    """Home/draw/away chances with one unit for the whole set, normalised; None if unclear.

    Accepted: three percent strings summing to about 100, three numbers summing
    to about 100 (percentages) or three numbers summing to about 1 (fractions).
    Anything else (mixed units, sums far from 1 or 100, negatives) is rejected.
    """
    vals = list(values)
    if len(vals) != 3:
        return None
    texts = [str(v).strip() if v is not None else "" for v in vals]
    try:
        nums = [float(t.rstrip("%")) for t in texts]
    except ValueError:
        return None
    if any(not math.isfinite(x) or x < 0 for x in nums):
        return None
    signs = [t.endswith("%") for t in texts]
    total = sum(nums)
    if all(signs) or (not any(signs) and abs(total - 100.0) <= 100.0 * tolerance):
        if abs(total - 100.0) > 100.0 * tolerance:
            return None
    elif not any(signs) and abs(total - 1.0) <= tolerance:
        pass
    else:
        return None
    return [x / total for x in nums] if total > 0 else None


# --------------------------------------------------------------- availability

def features(home_missing, away_missing, home_changes, away_changes):
    """Scaled availability features; unknown values are neutral (0)."""
    def miss(x):
        return min(float(x or 0), MAX_MISSING) / MAX_MISSING
    def chg(x):
        return 0.0 if x is None else min(float(x), 11.0) / 11.0
    return {"miss_h": miss(home_missing), "miss_a": miss(away_missing),
            "chg_h": chg(home_changes), "chg_a": chg(away_changes)}


def _feat(f, name):
    return -f.get(name[1:], 0.0) if name.startswith("-") else f.get(name, 0.0)


def multipliers(feats, coefs):
    f = feats or {}
    c = coefs or {}
    lh = sum(c.get(k, 0.0) * _feat(f, home) for k, (home, _) in EFFECTS.items())
    la = sum(c.get(k, 0.0) * _feat(f, away) for k, (_, away) in EFFECTS.items())
    return math.exp(lh), math.exp(la)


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
    t = (coefs or {}).get("c_temp", 0.0)
    if t:   # calibration: >0 sharpens (more confident), <0 flattens
        q = np.exp((1.0 + t) * np.log(np.maximum(q, 1e-15)))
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
    feats = {k: np.array([float((r.get("feats") or {}).get(k, 0.0) or 0.0) for r in rows]) for k in FEATURE_NAMES}
    has = {flag: np.array([bool((r.get("feats") or {}).get(flag)) for r in rows]) for flag in GROUP_FLAGS.values()}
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
    for group, flag in GROUP_FLAGS.items():
        if sum(bool((r.get("feats") or {}).get(flag)) for r in rows) >= min_rows:
            out += list(GROUPS[group])
    if len(rows) >= min_rows:
        out += ["c_draw", "c_temp"]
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
    lmh, lma = np.zeros(n), np.zeros(n)
    for k, (home, away) in EFFECTS.items():
        c = params.get(k, 0.0)
        if c:
            lmh += c * (-f[home[1:]] if home.startswith("-") else f[home])
            lma += c * (-f[away[1:]] if away.startswith("-") else f[away])
    logq = logq + lmh[:, None] * stack["hk"] + lma[:, None] * stack["ak"]
    if params.get("c_draw", 0.0):
        logq = logq + params["c_draw"] * stack["diag"]
    if params.get("c_temp", 0.0):
        top = logq.max(axis=1, keepdims=True)
        logq = (logq - top - np.log(np.exp(logq - top).sum(axis=1, keepdims=True))) * (1.0 + params["c_temp"])
    top = logq.max(axis=1, keepdims=True)
    logz = top[:, 0] + np.log(np.exp(logq - top).sum(axis=1))
    return logq[np.arange(n), stack["actual"]] - logz


def _penalty(params, n):
    pen = 0.0
    for k, v in params.items():
        sd = WEIGHT_PRIOR_SD if k.startswith("w_") else DRAW_PRIOR_SD if k in ("c_draw", "c_temp") else COEF_PRIOR_SD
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
            elif k == "c_temp":
                bad += max(0.0, abs(v) - 0.5)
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


def day_block_gain(rows, params, base=None, *, reps=2000, seed=51):
    """Mean log-probability gain of ``params`` over ``base`` (default: market alone) on these
    games, with a 95% range from resampling whole Sydney days (games on one day share
    conditions, so they are not independent) and the one-sided share of resamples <= 0."""
    if not rows:
        return None
    stack = _stack(rows)
    diff = loglik(stack, params) - loglik(stack, base or {})
    days = sorted({r["day"] for r in rows})
    index = {d: i for i, d in enumerate(days)}
    di = np.array([index[r["day"]] for r in rows])
    sums = np.bincount(di, weights=diff, minlength=len(days))
    counts = np.bincount(di, minlength=len(days)).astype(float)
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, len(days), (reps, len(days)))
    means = sums[pick].sum(axis=1) / np.maximum(counts[pick].sum(axis=1), 1.0)
    means.sort()
    return {"games": int(len(diff)), "days": len(days), "mean": round(float(diff.mean()), 5),
            "low_95": round(float(means[int(0.025 * reps)]), 5),
            "high_95": round(float(means[int(0.975 * reps) - 1]), 5),
            "p_not_better": round(float((means <= 0).mean()), 4)}


def holm(pvalues):
    """Holm-Bonferroni adjusted p-values (dict name -> p), for many sources tested at once."""
    items = sorted(pvalues.items(), key=lambda kv: kv[1])
    m, out, running = len(items), {}, 0.0
    for i, (name, p) in enumerate(items):
        running = max(running, min(1.0, (m - i) * p))
        out[name] = round(running, 4)
    return out


def ablation(train, test, selected, *, min_rows=MIN_ROWS):
    """Each evidence group on unseen days: alone against the market, and removed from the
    selected set (its own contribution), with day-block ranges and Holm-adjusted p-values.
    Report only: the live weights come from ``validated_groups``."""
    trainable = set(active_params(train, min_rows))
    names = [n for g in selected for n in GROUPS[g]]
    full = fit(train, active=names)["params"] if names else {}
    alone, dropped = {}, {}
    for group, params in GROUPS.items():
        if not all(n in trainable for n in params):
            alone[group] = {"status": "too_few_training_games",
                            "training_games": sum(1 for r in train if _has(r, group))}
            continue
        one = fit(train, active=list(params))["params"]
        alone[group] = {"status": "tested", "params": {k: one[k] for k in params},
                        **(day_block_gain(test, one) or {})}
        if group in selected:
            rest = [n for g in selected if g != group for n in GROUPS[g]]
            without = fit(train, active=rest)["params"] if rest else {}
            dropped[group] = day_block_gain(test, full, without)
    tested = {g: v["p_not_better"] for g, v in alone.items() if v.get("status") == "tested"}
    adjusted = holm(tested)
    for g, p in adjusted.items():
        alone[g]["p_holm"] = p
        alone[g]["meaningful"] = bool(alone[g]["low_95"] > 0 and p < 0.05)
    return {"alone_vs_market": alone, "contribution_in_selected_set": dropped,
            "note": "unseen test days only; day-block bootstrap; Holm correction over the sources tested"}


def _has(row, group):
    if group in COMPONENTS:
        return row["comps"].get(group) is not None
    flag = GROUP_FLAGS.get(group)
    return bool((row.get("feats") or {}).get(flag)) if flag else True


def five_lines(first, second, k=10):
    """The k most likely joint scorelines of two independent grids."""
    a = sorted(((float(first[h, x]), (h, x)) for h in range(G) for x in range(G)), reverse=True)[:k]
    b = sorted(((float(second[h, x]), (h, x)) for h in range(G) for x in range(G)), reverse=True)[:k]
    joint = sorted(((pa * pb, sa, sb, pa, pb) for pa, sa in a for pb, sb in b),
                   key=lambda r: (-r[0], r[1], r[2]))[:k]
    return [{"score1": f"{sa[0]}-{sa[1]}", "score2": f"{sb[0]}-{sb[1]}", "first_probability": pa,
             "second_probability": pb, "joint_probability": p} for p, sa, sb, pa, pb in joint]
