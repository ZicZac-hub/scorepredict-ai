"""Daily auto-research bench, 20 Dec 2026: three more ideas against the CURRENT V51.

Research only. It never touches a locked record, V49's rules or V51's / V52's live
weights; it reads settled games and the local evidence caches and writes a report.

Same data, split, fitting and ranges as ``v51_bench.py``, ``v51_bench_shapes.py`` and
``v51_bench_squad.py``, whose functions are reused: settled games from ``v51_research.settled``,
evidence as of 60 minutes before kickoff, BUILD = the first 60% of Sydney days, UNSEEN = the
rest, every weight fitted on BUILD days only with ``v51_model.fit`` (prior pulling to zero).

"Current V51" = its live validated sources refitted on BUILD days. That source list was itself
chosen on all days, UNSEEN ones included, which favours V51, not the new ideas.

All settings below were fixed before the first run and were not tuned. The ideas come from the
owner's V51 brief:

``half_state``   several exact-score models. A two-half goal model: first-half goals are
                 Poisson; second-half rates depend on the half-time state (0-0, level with
                 goals, one or two-plus ahead or behind). The multipliers are estimated on
                 half-time scores of ``STATE_FROM``..``STATE_TO`` (before the first BUILD day)
                 against team strengths fitted only on games before ``STATE_FROM``. The match
                 rates are then scaled to the market's expected goals, so it changes the shape
                 of the scores, not the goals. Control ``half_control`` is the same grid with
                 every multiplier at 1 (independent Poisson): a gain of half_state that the
                 control shares is not due to the half-time state.
``steadiness``   team consistency (open in V51_V6_UPGRADE.md, brief item 2). Each side's goals
                 for and against measured against what the strengths expected: the mean squared
                 Pearson residual, shrunk by 30 goal counts, relative to the same figure for all
                 games in the match's history. Unsteady sides flatten the market's grid, steady
                 sides sharpen it.
``finishing``    attack v defence. Goals scored and conceded against provider-measured xG in
                 each side's last 20 games with xG (five needed), shrunk by six games: sides
                 living off finishing or goalkeeping luck may fall back. Two coefficients: own
                 finishing and the opponent's goals conceded above xG.

Every idea whose range is above zero is followed by a placebo test (``--placebo``): its values
are shuffled between games of the same day and the whole fit is repeated.

It also re-measures the two earlier promising ideas with their FROZEN weights on later days
only: ``league_shape`` (frozen 18 Dec) and ``missing_regulars`` (frozen 19 Dec, only with injury
lists received before the lock), as those reports promised.

Added after the first run, with no setting changed: the direct comparison of half_state with its
control, the counts of the commonest scores, and a walk-forward over the later days for an idea
with fewer than 150 BUILD games.

Run: ``python research/auto/v51_bench_dynamics.py [--cache PATH] [--out PATH] [--placebo NAME --reps N]``
"""
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
import argparse
import json
import math
import os
import pickle
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import v47_pro_five as V  # noqa: E402
import v49_dc_challenger as C  # noqa: E402
import v51_bench as B  # noqa: E402
import v51_bench_shapes as SH  # noqa: E402
import v51_bench_squad as SQ  # noqa: E402
import v51_full_evidence as F  # noqa: E402
import v51_model as M  # noqa: E402
import v51_research as R  # noqa: E402
import v51_sources as S  # noqa: E402
import v52_model as L  # noqa: E402

# ------------------------------------------------------------------ pre-specified settings
STATE_FROM = "2026-07-01T00:00:00+00:00"    # state effects measured on games from here ...
STATE_TO = "2026-11-18T13:00:00+00:00"      # ... to here: 19 Nov 00:00 Sydney, the first BUILD day
STATE_HALF_LIFE = 365
STATE_MIN_GAMES = 10                        # games of both sides before STATE_FROM
STATE_PRIOR = 200.0                         # expected goals' worth of "no effect"
STATES = ("level_0_0", "level_goals", "ahead_1", "ahead_2", "behind_1", "behind_2")
HT_MAX = 7                                  # first-half goals 0..6 per side
STEADY_PRIOR = 30.0                         # goal counts' worth of the average
STEADY_MIN_GAMES = 15                       # per side
FIN_PRIOR_GAMES = 6.0
FROZEN_SHAPE, FROZEN_SHAPE_FROM = "v51_bench_2026-12-18.json", "2026-12-18"
FROZEN_REG, FROZEN_REG_FROM = "v51_bench_2026-12-19.json", "2026-12-19"
GRIDS = ("half_state", "steadiness")
CONTROL = "half_control"
NEW = ("half_state", "steadiness", "finishing")

G = M.G
_K = np.arange(G)
_FACT = np.array([math.factorial(k) for k in _K], dtype=float)


def extend_model():
    """Add the ideas (and the two frozen ones) in this process only; nothing on disk changes."""
    if GRIDS[0] in M.COMPONENTS:
        return
    M.COMPONENTS = M.COMPONENTS + GRIDS + (CONTROL, "league_shape")
    M.EFFECTS = dict(M.EFFECTS, a_fin=("fin_h", "fin_a"), d_fin=("leak_a", "leak_h"),
                     a_reg=("reg_h", "reg_a"), d_reg=("reg_a", "reg_h"))
    M.FEATURE_NAMES = M.FEATURE_NAMES + ("fin_h", "fin_a", "leak_h", "leak_a", "reg_h", "reg_a")
    M.COEFS = tuple(M.EFFECTS) + ("c_draw", "c_temp")
    M.PARAMS = tuple("w_" + c for c in M.COMPONENTS) + M.COEFS
    M.GROUPS = dict(M.GROUPS, finishing=("a_fin", "d_fin"), missing_regulars=("a_reg", "d_reg"),
                    league_shape=("w_league_shape",), **{n: ("w_" + n,) for n in GRIDS + (CONTROL,)})
    M.GROUP_FLAGS = dict(M.GROUP_FLAGS, finishing="has_finishing", missing_regulars="has_regulars")


# ------------------------------------------------------------------ half-time state model

def state_of(own, other):
    d = own - other
    if d == 0:
        return 0 if own == 0 else 1
    return (2 if d == 1 else 3) if d > 0 else (4 if d == -1 else 5)


def half_parameters(root):
    """Second-half multipliers by half-time state, home and away, from out-of-sample strengths."""
    games, half = {}, {}
    for folder in S._cache_dirs(root):
        for pattern in ("team_*.json", "league_*.json"):
            for path in folder.glob(pattern):
                rec = S._read(path) or {}
                ht = rec.get("halftime") or {}
                for g in rec.get("games") or ():
                    games[str(g[0])] = g
                    if str(g[0]) in ht:
                        half[str(g[0])] = ht[str(g[0])]
    early = [{"fixture_id": k, "kickoff_utc": g[1], "home_id": g[2], "away_id": g[3], "hg": g[4], "ag": g[5]}
             for k, g in games.items() if g[1] < STATE_FROM]
    st = M.fit_strength(early, STATE_FROM, half_life=STATE_HALF_LIFE)
    att, dfn, count = st["att"], st["def"], st["team_games"]
    rows = []
    for k, (h1, a1) in half.items():
        g = games[k]
        hid, aid = str(g[2]), str(g[3])
        if not STATE_FROM <= g[1] < STATE_TO or min(count.get(hid, 0), count.get(aid, 0)) < STATE_MIN_GAMES:
            continue
        h2, a2 = g[4] - h1, g[5] - a1
        if min(h1, a1, h2, a2) < 0:
            continue
        lh = min(max(math.exp(st["mu"] + st["home"] + att[hid] - dfn[aid]), 0.05), 6.0)
        la = min(max(math.exp(st["mu"] + att[aid] - dfn[hid]), 0.05), 6.0)
        rows.append((lh, la, h1, a1, h2, a2, state_of(h1, a1), state_of(a1, h1)))
    x = np.array(rows, dtype=float)
    share = [float(x[:, 2 + i].sum() / x[:, i].sum()) for i in (0, 1)]          # first-half goals per expected goal
    rest = [float(x[:, 4 + i].sum() / x[:, i].sum()) for i in (0, 1)]           # second-half, all states together
    mult, counts = [[], []], []
    for s in range(len(STATES)):
        for side in (0, 1):
            own = x[x[:, 6 + side] == s]
            e = own[:, side].sum() * rest[side]
            mult[side].append(float((own[:, 4 + side].sum() + STATE_PRIOR) / (e + STATE_PRIOR)))
        counts.append(int((x[:, 6] == s).sum()))
    return {"games": len(rows), "strength_games": st["games"], "first_half_share": share, "second_half_share": rest,
            "states": list(STATES), "home_multiplier": mult[0], "away_multiplier": mult[1],
            "games_by_home_state": counts}


def _pois(lam):
    v = np.exp(-lam) * lam ** _K / _FACT
    return v / v.sum()


def half_grid(lh, la, par, control=False):
    s, r = par["first_half_share"], par["second_half_share"]
    mh, ma = ([1.0] * 6, [1.0] * 6) if control else (par["home_multiplier"], par["away_multiplier"])
    fh, fa = _pois(lh * s[0]), _pois(la * s[1])
    sh = [_pois(lh * r[0] * m) for m in mh]
    sa = [_pois(la * r[1] * m) for m in ma]
    out = np.zeros((G, G))
    for h in range(HT_MAX):
        for a in range(HT_MAX):
            p = fh[h] * fa[a]
            row = np.zeros(G)
            row[h:] = sh[state_of(h, a)][:G - h]
            col = np.zeros(G)
            col[a:] = sa[state_of(a, h)][:G - a]
            out += p * np.outer(row, col)
    return out / out.sum()


def half_state(market, par, control=False):
    """The two-half grid whose expected goals equal the market's."""
    th, ta = M.expected_goals(market)
    lh, la = th, ta
    for _ in range(12):
        q = half_grid(lh, la, par, control)
        eh, ea = M.expected_goals(q)
        lh, la = min(max(lh * th / eh, 0.02), 9.0), min(max(la * ta / ea, 0.02), 9.0)
        if abs(eh - th) + abs(ea - ta) < 1e-5:
            break
    return half_grid(lh, la, par, control)


# ------------------------------------------------------------------ consistency and finishing

def _residuals(games, strength):
    att, dfn, mu, home = strength["att"], strength["def"], strength["mu"], strength["home"]
    out = []
    for _, h, a, hg, ag in games:
        eh = min(max(math.exp(mu + home + att.get(h, 0.0) - dfn.get(a, 0.0)), 0.05), 6.0)
        ea = min(max(math.exp(mu + att.get(a, 0.0) - dfn.get(h, 0.0)), 0.05), 6.0)
        out.append(((hg - eh) ** 2 / eh, (ag - ea) ** 2 / ea))
    return out


def steadiness(games, strength, hid, aid, kickoff, market):
    """(market grid flattened or sharpened by both sides' consistency, dispersion ratio) or (None, None)."""
    clean = M._clean(games, kickoff)
    res = _residuals(clean, strength)
    avg = float(np.mean(res))
    ratio = 1.0
    for team in (hid, aid):
        own = [r for g, r in zip(clean, res) if team in (g[1], g[2])]
        if len(own) < STEADY_MIN_GAMES:
            return None, None
        phi = (float(np.sum(own)) + STEADY_PRIOR * avg) / (2 * len(own) + STEADY_PRIOR)
        ratio *= math.sqrt(phi / avg)
    q = np.maximum(market, 1e-15) ** (1.0 / ratio)
    return q / q.sum(), ratio


def finishing(games, stats, hid, aid, kickoff):
    """Per side (log goals for / xG for, log goals against / xG against), shrunk; None when too few."""
    out = {}
    clean = {str(g.get("fixture_id")): g for g in games}
    for side, team in (("h", hid), ("a", aid)):
        own = []
        for fid, st in (stats or {}).items():
            g = clean.get(str(fid))
            if g is None or team not in (str(g["home_id"]), str(g["away_id"])) or M._ts(g["kickoff_utc"]) >= M._ts(kickoff):
                continue
            try:
                xh, xa = float(st["home"]["xg"]), float(st["away"]["xg"])
            except (KeyError, TypeError, ValueError):
                continue
            if not (math.isfinite(xh) and math.isfinite(xa)) or min(xh, xa) < 0:
                continue
            row = (int(g["hg"]), xh, int(g["ag"]), xa)
            own.append((M._ts(g["kickoff_utc"]),) + (row if team == str(g["home_id"]) else row[2:] + row[:2]))
        own = sorted(own, reverse=True)[:M.XG_WINDOW]
        if len(own) < M.MIN_XG_GAMES:
            return None
        gf, xf, ga, xag = (sum(r[i] for r in own) for i in (1, 2, 3, 4))
        pf, pa = FIN_PRIOR_GAMES * xf / len(own), FIN_PRIOR_GAMES * xag / len(own)
        out["fin_" + side] = math.log(max(gf + pf, 0.1) / max(xf + pf, 0.1))
        out["leak_" + side] = math.log(max(ga + pa, 0.1) / max(xag + pa, 0.1))
    return out


# ------------------------------------------------------------------ rows

_HALF_LIFE = None
_PAR = None


def _init(half_life, par):
    global _HALF_LIFE, _PAR
    _HALF_LIFE, _PAR = half_life, par
    extend_model()


def _one(r):
    root = V.ROOT
    kickoff = V.utc(r["kickoff_utc"])
    fixture = R._fixture(r)
    try:
        market = M.to_matrix(C.smooth(r["probs"]))
        ev = S.evidence(root, fixture, kickoff - R.LOCK_BEFORE, league_id=r["league_id"], backfilled=True)
        comps, _ = F.components(root, market, ev, fixture, kickoff - R.LOCK_BEFORE, _HALF_LIFE)
    except V.BAD:
        return None
    feats = F.feats_of(ev, fixture)
    if not any(m is not None for m in comps.values()) and not (feats["has_injuries"] or feats["has_lineups"]):
        return None
    hid, aid = str(fixture["home_team_id"]), str(fixture["away_team_id"])
    comps.update({n: None for n in GRIDS + (CONTROL, "league_shape")})
    comps["half_state"] = half_state(market, _PAR)
    comps[CONTROL] = half_state(market, _PAR, control=True)
    ratio = None
    if comps.get("history") is not None:          # same gate as V51's team-history sources
        strength = M.fit_strength(ev["games"], kickoff, half_life=_HALF_LIFE)
        comps["steadiness"], ratio = steadiness(ev["games"], strength, hid, aid, kickoff, market)
        comps["league_shape"], _ = SH.league_shape(ev["games"], strength, r["league_id"], kickoff, market)
    fin = finishing(ev["games"], ev.get("stats"), hid, aid, kickoff)
    feats["has_finishing"] = fin is not None
    feats.update(fin or {"fin_h": 0.0, "fin_a": 0.0, "leak_h": 0.0, "leak_a": 0.0})
    reg = {s: SQ.missing_regulars(root, ev["games"], t, side, r["fixture_id"], kickoff)
           for s, t, side in (("h", hid, "home"), ("a", aid, "away"))}
    feats["has_regulars"] = reg["h"] is not None and reg["a"] is not None
    for s in ("h", "a"):
        feats["reg_" + s] = min(reg[s], SQ.REGULARS_SCALE) / SQ.REGULARS_SCALE if feats["has_regulars"] else 0.0
    return {"fixture_id": r["fixture_id"], "day": r["day"], "big": r["big"], "market": market,
            "league_id": r["league_id"], "core": comps.get("history") is not None and comps.get("venue") is not None,
            "comps": comps, "feats": feats, "actual": tuple(r["actual"]), "probs": r["probs"], "teams": r["teams"],
            "kickoff_utc": r["kickoff_utc"], "n_books": r["n_books"], "dispersion": ratio,
            "dc": L._norm(L.dc_grid_from_probs(r["probs"]))}


def build(rows_raw, half_life, par, workers=2):
    with ProcessPoolExecutor(workers, initializer=_init, initargs=(half_life, par)) as pool:
        return [x for x in pool.map(_one, rows_raw, chunksize=20) if x]


# ------------------------------------------------------------------ frozen earlier ideas

def frozen(rows, name, file, from_day, keep=None):
    """An earlier idea against that day's V51, both with the weights fitted then, on later days only."""
    old = json.loads((ROOT / "research/auto" / file).read_text())
    base = {**{p: 0.0 for p in M.PARAMS}, **old["v51_build_fit"]}
    new = {**{p: 0.0 for p in M.PARAMS}, **old["methods"][name]["fit"]}
    rows = [r for r in rows if r["day"] >= from_day]
    used = [r for r in rows if M._has(r, name) and (keep is None or keep(r))]
    out = {"half_life": old["half_life"], "own_params": {k: new[k] for k in M.GROUPS[name]}, "from_day": from_day,
           "through_day": max((r["day"] for r in rows), default=None), "games": len(rows), "games_with_it": len(used)}
    if not used:
        return out
    st = M._stack(used)
    diff = M.loglik(st, new) - M.loglik(st, base)
    days = np.array([r["day"] for r in used])
    out["per_day"] = {d: {"games": int((days == d).sum()), "mean_gain": round(float(diff[days == d].mean()), 5)}
                      for d in sorted(set(days.tolist()))}
    g = B.gain_vs(used, new, base)
    out.update({"mean_gain_games_with_it": g["mean"], "game_low_95": g["game_low_95"], "game_high_95": g["game_high_95"],
                "note": "too few days for a day range; the game range ignores that games of one day belong together"})
    return out


# ------------------------------------------------------------------ checks added after the first run (no setting changed)

def shape_count(rows, grid):
    """Expected against real number of the commonest scores."""
    ps = np.array([grid(r) for r in rows])
    return {f"{h}-{a}": [round(float(ps[:, h, a].sum()), 1), sum(r["actual"] == (h, a) for r in rows)]
            for h, a in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 0), (2, 1), (2, 2))}


def late_walk_forward(rows, base_names, name, days):
    """For an idea with too few BUILD games: walk-forward over the UNSEEN days that had
    ``M.MIN_ROWS`` earlier games with it."""
    ok = [d for d in days if sum(M._has(r, name) for r in rows if r["day"] < d) >= M.MIN_ROWS]
    if not ok:
        return {"days": 0}
    last = M.fit([r for r in rows if r["day"] < ok[-1]], active=base_names + list(M.GROUPS[name]))["params"]
    return dict(B.walk_forward(rows, base_names, list(M.GROUPS[name]), ok), first_day=ok[0], last_day=ok[-1],
                games_with_it=sum(M._has(r, name) for r in rows if r["day"] in ok),
                own_params_last_fit={k: last[k] for k in M.GROUPS[name]})


# ------------------------------------------------------------------ placebo

def placebo(rows, split, base_names, name, reps, seed=20):
    """Shuffle the idea's values between games of the same day, refit on BUILD, score UNSEEN."""
    rng = np.random.default_rng(seed)
    names = list(M.GROUPS[name])
    train, test = [r for r in rows if r["day"] < split], [r for r in rows if r["day"] >= split]
    base = M.fit(train, active=base_names)["params"]
    real = M.day_block_gain(test, M.fit(train, active=base_names + names)["params"], base)
    # the idea's own features, whichever idea it is (a leading "-" is only a sign)
    moved = sorted({f.lstrip("-") for c in names for f in M.EFFECTS.get(c, ())})
    if name not in M.COMPONENTS and not moved:
        raise SystemExit(f"no placebo for {name}: it has neither a score grid nor features to shuffle")
    by_day = {}
    for i, r in enumerate(rows):
        if M._has(r, name):
            by_day.setdefault(r["day"], []).append(i)
    means, above = [], 0
    for _ in range(reps):
        fake = list(rows)
        for idx in by_day.values():
            for i, j in zip(idx, rng.permutation(idx)):
                if name in M.COMPONENTS:      # the correction (idea / market) moves, the prices stay
                    lift = rows[j]["comps"][name] / np.maximum(rows[j]["market"], 1e-15)
                    fake[i] = dict(rows[i], comps=dict(rows[i]["comps"], **{name: SH._norm(rows[i]["market"] * lift)}))
                else:
                    fake[i] = dict(rows[i], feats=dict(rows[i]["feats"], **{k: rows[j]["feats"][k] for k in moved}))
        ftr, fte = [r for r in fake if r["day"] < split], [r for r in fake if r["day"] >= split]
        g = M.day_block_gain(fte, M.fit(ftr, active=base_names + names)["params"], base)
        means.append(g["mean"])
        above += g["low_95"] > 0
    return {"idea": name, "reps": reps, "real_gain": real, "shuffles_as_good": int(sum(m >= real["mean"] for m in means)),
            "p": round((1 + sum(m >= real["mean"] for m in means)) / (reps + 1), 4),
            "shuffles_with_range_above_zero": int(above), "shuffle_mean": round(float(np.mean(means)), 5),
            "shuffle_95th": round(float(np.quantile(means, 0.95)), 5)}


# ------------------------------------------------------------------ report

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache")
    ap.add_argument("--out")
    ap.add_argument("--placebo")
    ap.add_argument("--reps", type=int, default=100)
    args = ap.parse_args()
    args.cache, args.out = (str(Path(p).resolve()) if p else None for p in (args.cache, args.out))
    os.chdir(ROOT)                            # V.ROOT is the relative "data" folder
    extend_model()
    live = json.loads((ROOT / "data/v47_pro_five/v51/weights.json").read_text())
    half_life = int(live.get("half_life") or M.DEFAULT_HALF_LIFE)
    base_groups = list(live.get("validated_sources") or [])
    cache = Path(args.cache) if args.cache else None
    if cache and cache.exists():
        rows, rows_shape, rows_reg, par = pickle.loads(cache.read_bytes())
    else:
        raw = R.settled(V.ROOT)
        par = half_parameters(V.ROOT)
        rows = build(raw, half_life, par)
        hl = {f: json.loads((ROOT / "research/auto" / f).read_text())["half_life"] for f in (FROZEN_SHAPE, FROZEN_REG)}
        rows_shape = build([r for r in raw if r["day"] >= FROZEN_SHAPE_FROM], hl[FROZEN_SHAPE], par)
        rows_reg = build([r for r in raw if r["day"] >= FROZEN_REG_FROM], hl[FROZEN_REG], par)
        if cache:
            cache.write_bytes(pickle.dumps((rows, rows_shape, rows_reg, par)))
    days = sorted({r["day"] for r in rows})
    split = days[int(len(days) * R.TRAIN_SHARE)]
    base_names = [n for g in base_groups for n in M.GROUPS[g]]
    if args.placebo:
        text = json.dumps(placebo(rows, split, base_names, args.placebo, args.reps), indent=1)
        if args.out:
            Path(args.out).write_text(text + "\n")
        print(text)
        return
    train = [r for r in rows if r["day"] < split]
    test = [r for r in rows if r["day"] >= split]
    test_days = sorted({r["day"] for r in test})
    trainable = set(M.active_params(train))
    base = M.fit(train, active=base_names)["params"]
    base_layer = SH.v52_weight(train, base)
    grids = {"market": lambda r: r["market"], "v51": lambda r: R._grid(r, base)}
    grids52 = {"v52": lambda r: SH.v52_grid(r, base, base_layer)}
    lp52 = SH.log_probs(test, grids52["v52"])
    disp = np.array([r["dispersion"] for r in rows if r["dispersion"]])
    rep = {"generated_for": "auto research 2026-12-20", "written_at_utc": datetime.now(timezone.utc).isoformat(),
           "half_life": half_life, "v51_sources": base_groups,
           "games": len(rows), "build_days": f"{days[0]} to {days[days.index(split) - 1]}",
           "n_build_days": days.index(split), "unseen_days": f"{split} to {days[-1]}",
           "n_unseen_days": len(test_days), "build_games": len(train), "unseen_games": len(test),
           "unseen_big_games": sum(r["big"] for r in test),
           "v51_build_fit": {k: v for k, v in base.items() if v}, "v52_layer_build_fit": base_layer,
           "v51_vs_market_unseen": B.gain_vs(test, base, {}),
           "v52_vs_v51_unseen": SH.block_range(test, lp52 - SH.log_probs(test, grids["v51"])),
           "v52_note": "V52's Dixon-Coles pool only; its goal-line term (V54) has no BUILD days to be fitted on",
           "half_time_state": par,
           "dispersion_ratio_quantiles": [round(float(x), 3) for x in np.quantile(disp, (0.05, 0.25, 0.5, 0.75, 0.95))],
           "methods": {}}
    fits = {}
    for name in NEW + (CONTROL,):
        names = list(M.GROUPS[name])
        entry = {"build_games_with_it": sum(M._has(r, name) for r in train),
                 "unseen_games_with_it": sum(M._has(r, name) for r in test)}
        if name == CONTROL:
            entry["note"] = "control for half_state, not an idea of its own"
        rep["methods"][name] = entry
        if not all(n in trainable for n in names):
            entry["status"] = "too_few_build_games"
            entry["walk_forward_late_days"] = late_walk_forward(rows, base_names, name, test_days)
            continue
        p = fits[name] = M.fit(train, active=base_names + names)["params"]
        layer = SH.v52_weight(train, p)
        if name != CONTROL:
            grids[name] = lambda r, p=p: R._grid(r, p)
        grids52[name] = lambda r, p=p, layer=layer: SH.v52_grid(r, p, layer)
        entry.update({"status": "tested", "fit": {k: v for k, v in p.items() if v},
                      "own_params": {k: p[k] for k in names},
                      "gain_vs_v51_unseen_all": B.gain_vs(test, p, base),
                      "gain_vs_v51_unseen_with_it": B.gain_vs([r for r in test if M._has(r, name)], p, base),
                      "gain_vs_v51_unseen_big": B.gain_vs([r for r in test if r["big"]], p, base),
                      "gain_vs_v51_build": B.gain_vs(train, p, base),
                      "walk_forward_vs_v51": B.walk_forward(rows, base_names, names, test_days),
                      "v52_layer": layer,
                      "gain_vs_v52_unseen_all": SH.block_range(test, SH.log_probs(test, grids52[name]) - lp52)})
    if "half_state" in fits and CONTROL in fits:          # both need MIN_ROWS BUILD games
        rep["half_state_vs_its_control_unseen"] = B.gain_vs(test, fits["half_state"], fits[CONTROL])
        rep["half_state_vs_its_control_unseen_over_v52"] = SH.block_range(
            test, SH.log_probs(test, grids52["half_state"]) - SH.log_probs(test, grids52[CONTROL]))
    rep["common_scores_unseen_expected_real"] = {n: shape_count(test, grids[n])
                                                  for n in ("market", "v51", "half_state") if n in grids}
    rep["holm_p"] = M.holm({n: rep["methods"][n]["gain_vs_v51_unseen_all"]["p_not_better"] for n in NEW
                            if rep["methods"][n]["status"] == "tested"})
    rep["doubles_unseen_big"] = B.daily_doubles(test, grids, "big")
    rep["doubles_unseen_all"] = B.daily_doubles(test, grids, "all")
    grids52.pop(CONTROL, None)
    rep["doubles_unseen_all_v52"] = B.daily_doubles(test, grids52, "all")
    rep["frozen_league_shape"] = frozen(rows_shape, "league_shape", FROZEN_SHAPE, FROZEN_SHAPE_FROM)
    rep["frozen_missing_regulars"] = frozen(rows_reg, "missing_regulars", FROZEN_REG, FROZEN_REG_FROM,
                                            keep=SQ.received_before_lock)
    text = json.dumps(rep, indent=1, default=str)
    if args.out:
        Path(args.out).write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
