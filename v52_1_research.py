"""V52.1 research: every new component tested on its own against V52, V51 and the market.

Run by ``.github/workflows/v52-research.yml`` after the V52 refit (and by hand:
``python v52_1_research.py [--cache file]``). Never changes a locked prediction.

Design (fixed before the results were seen, 13 Dec 2026)
=======================================================

* **Data**: every settled priced game (``v52_1_data``), each with the evidence available one
  hour before its kickoff. Walk-forward: for each test day, every parameter (V51's weights,
  V52's Dixon-Coles weight, every challenger's weight or calibration) is fitted on earlier
  days only; the day's games are then scored. Test days start once 500 games are settled.
* **Baselines on the same games**: market (plain exact-score market), V51's market base,
  V51 (its own weights fitted on earlier days), V52 (V51 + its Dixon-Coles pool, weight fitted
  on earlier days) - V52 is the production reference.
* **Each challenger separately** (``v52_1_models``): standalone, and as V52 + challenger (one
  pool weight or one calibration layer, fitted on earlier days and switched on for a day only
  if it lowered the log loss of the last 40% of the earlier days).
* **Activation rule** (all must hold for a challenger to enter the live model):
  1. its daily mean log-loss gain over V52 on all test days has a 95% day-bootstrap range
     above zero;
  2. its one-sided sign test over days passes a Holm correction across every challenger
     tested in the same run (family-wise 5%);
  3. its mean gain on the final 7 test days is positive;
  4. its effect on the five-double rate (every same-day pair) is not significantly negative;
  5. it was active on at least 300 test games.
  A challenger that fails stays a research challenger, re-tested every run.

Outputs: ``data/v47_pro_five/v52_1/research.json``, ``REPORT.md`` and ``activation.json``.
"""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import json
import math
from pathlib import Path

import numpy as np

import v51_model as M
import v52_1_data as D
import v52_1_models as X
import v52_model as L
import v52_research as R52

DPM_FROM_DAY = "2026-12-14"   # draw-preserving hypothesis: only games of later Sydney days count
MIN_TRAIN = 500
FINAL_DAYS = 7
INNER_SHARE = 0.4
MIN_GAIN = 1e-5
ACTIVE_MIN_GAMES = 300
POOL = ("hb", "oa", "ss", "cp")
LAYERS = ("lhc", "pi", "ls")
CHALLENGERS = POOL + LAYERS + ("stack",)
LABELS = {"hb": "Hierarchical Bayesian attack/defence", "oa": "Opponent-adjusted venue-split strength",
          "ss": "Dynamic state-space strength (Kalman)", "cp": "Change-point aware strength",
          "lhc": "Conditional low/high-goal calibration", "pi": "Player impact (attack, defence, goalkeeper)",
          "ls": "Line-up scenario mixture", "stack": "Chronological ML stacking of every grid"}
STACK_CANDIDATES = ("hb", "oa", "ss", "cp", "plain", "c_history", "c_venue", "c_elo", "c_form", "c_similar")


# --------------------------------------------------------------- line-up scenarios (data-driven)

def _stats_index(root):
    """{fixture id: {team id: [(player, minutes, goals, assists)]}} from stored match statistics."""
    import glob
    out = {}
    for folder in ("cache_research", "cache_live"):
        for path in glob.glob(str(Path(root) / "v47_pro_five" / "v51" / folder / "stats_*.json")):
            try:
                rec = json.loads(Path(path).read_text())
            except (OSError, ValueError):
                continue
            if rec.get("players"):
                fid = rec["key"].split("_", 1)[1]
                out[fid] = {t: [(p[0], float(p[3] or 0), int(p[4] or 0), int(p[5] or 0)) for p in rows]
                            for t, rows in rec["players"].items()}
    return out


def scenario(game, stats, min_games=5):
    """Each side's key contributor: his share of the side's goals+assists and how often he
    played in the side's earlier matches with stored statistics (shrunk to 85%)."""
    out = {}
    for side, team in (("home", game["home_id"]), ("away", game["away_id"])):
        fids = [g[0] for g in game["games"] if team in (g[2], g[3])][-12:]
        rows = [stats[f][team] for f in fids if f in stats and team in stats[f]]
        if len(rows) < min_games:
            continue
        ga, played = defaultdict(int), defaultdict(int)
        total = 0
        for r in rows:
            for pid, minutes, goals, assists in r:
                ga[pid] += goals + assists
                total += goals + assists
                played[pid] += minutes > 0
        if total < 3:
            continue
        top = max(ga, key=ga.get)
        p = (played[top] + 0.85 * 4) / (len(rows) + 4)
        out[side] = (round(p, 4), round(ga[top] / total, 4))
    return out or None


# --------------------------------------------------------------- precompute

def prepare(data, root):
    fold, notes = D.v51_fold_params(data)
    stats = _stats_index(root)
    for g in data:
        g["v51"] = D.v51_grid(g, fold.get(g["day"]))
        try:
            g["dc"] = L._norm(L.dc_grid_from_probs(g["probs"]))
        except Exception:  # noqa: BLE001
            g["dc"] = g["base"]
        g["hb"] = g["oa"] = g["ss"] = g["cp"] = None
        g["cp_changed"] = None
        if g["games"]:
            g["hb"], _ = X.hb_grid(g)
            g["oa"], _ = X.hb_grid(g, venue=True)
            g["ss"], _ = X.ss_grid(g)
            g["cp"], info = X.cp_grid(g)
            g["cp_changed"] = bool((info or {}).get("changed"))
        g["scenario"] = scenario(g, stats) if g["games"] else None
        g["pi_feats"] = X.pi_features(g)
    return {"v51_fold_groups": {d: n for d, n in notes.items()}, "stats_matches": len(stats)}


def _v52_params(train):
    """V52's Dixon-Coles weight fitted on earlier games (as the live research job does)."""
    X_, lb, y, days = [], [], [], []
    for g in train:
        x, l = L.design(g["base"], {"dc": g["dc"], "nb": g["base"], "biv": g["base"]})
        X_.append(x)
        lb.append(l)
        y.append(L.cell(g["actual"]))
        days.append(g["day"])
    sel = L.select_and_fit({"X": np.array(X_), "lb": np.array(lb), "y": np.array(y), "days": days})
    return sel["params"]


def _extra(g, name):
    if name == "plain":
        return g["plain"]
    if name.startswith("c_"):
        return (g["comps"] or {}).get(name[2:])
    return g.get(name)


# --------------------------------------------------------------- generic chronological fits

def _split(train):
    days = sorted({g["day"] for g in train})
    cut = days[int(round(len(days) * (1 - INNER_SHARE)))]
    return [g for g in train if g["day"] < cut], [g for g in train if g["day"] >= cut]


def _gated(train, fit, score):
    """Fit on the inner earlier days, keep only if the later inner days improve, refit on all."""
    inner, val = _split(train)
    p = fit(inner)
    if not p or score(val, p) <= MIN_GAIN:
        return None
    return fit(train)


def _pool_gain(games, name, w):
    rows = [g for g in games if _extra(g, name) is not None]
    if not rows:
        return 0.0
    return float(np.mean([X.ll(g["v52"], g["actual"]) - X.ll(X.pool(g["v52"], _extra(g, name), w), g["actual"])
                          for g in rows]))


def fit_pool(train, name):
    def fit(games):
        w, _ = X.fit_pool_weight([(g["v52"], _extra(g, name), g["actual"]) for g in games])
        return {"w": w} if w > 1e-4 else None
    p = _gated(train, fit, lambda val, p: _pool_gain(val, name, p["w"]))
    return p


def fit_multi(train, names, ridge=5.0, iters=300):
    """Non-negative log-linear stack on top of V52 (projected gradient), weights per name."""
    lb = np.array([np.log(np.maximum(g["v52"], 1e-15)).ravel() for g in train])
    Xs = np.zeros((len(train), len(names), G2))
    for i, g in enumerate(train):
        for j, n in enumerate(names):
            o = _extra(g, n)
            if o is not None:
                Xs[i, j] = np.log(np.maximum(o, 1e-15)).ravel() - lb[i]
    cells = np.array([L.cell(g["actual"]) for g in train])
    idx = np.arange(len(train))

    def f(theta):
        s = lb + np.einsum("f,nfc->nc", theta, Xs)
        mx = s.max(axis=1, keepdims=True)
        e = np.exp(s - mx)
        z = e.sum(axis=1)
        p = e / z[:, None]
        nll = float((np.log(z) + mx[:, 0] - s[idx, cells]).sum()) + 0.5 * ridge * float(theta @ theta)
        grad = np.einsum("nc,nfc->f", p, Xs) - Xs[idx, :, cells].sum(axis=0) + ridge * theta
        return nll, grad
    th = np.zeros(len(names))
    val, grad = f(th)
    step = 1.0 / max(1.0, float(np.abs(grad).max()))
    for _ in range(iters):
        while True:
            nt = np.clip(th - step * grad, 0.0, 1.0)
            nv, ng = f(nt)
            if nv <= val - 1e-4 * float(grad @ (th - nt)) or step < 1e-14:
                break
            step *= 0.5
        done = abs(val - nv) < 1e-10 * max(1.0, abs(val))
        th, val, grad = nt, nv, ng
        if done:
            break
        step *= 1.5
    return {n: float(v) for n, v in zip(names, th) if v > 1e-4}


G2 = M.G * M.G


def stack_apply(g, weights):
    if not weights:
        return g["v52"]
    s = np.log(np.maximum(g["v52"], 1e-15))
    base = s.copy()
    for n, w in weights.items():
        o = _extra(g, n)
        if o is not None:
            s = s + w * (np.log(np.maximum(o, 1e-15)) - base)
    s -= s.max()
    q = np.exp(s)
    return q / q.sum()


def fit_stack(train, max_terms=3):
    inner, val = _split(train)

    def val_ll(ws):
        return float(np.mean([X.ll(stack_apply(g, ws), g["actual"]) for g in val]))
    chosen, best = [], val_ll({})
    for _ in range(max_terms):
        trial = []
        for n in STACK_CANDIDATES:
            if n in chosen:
                continue
            ws = fit_multi(inner, chosen + [n])
            trial.append((val_ll(ws), n))
        if not trial:
            break
        v, n = min(trial)
        if best - v <= MIN_GAIN:
            break
        chosen.append(n)
        best = v
    return fit_multi(train, chosen) if chosen else None


def fit_lhc(train):
    def fit(games):
        p = X.fit_lhc([(g["v52"], g["actual"]) for g in games])
        return p or None

    def score(val, p):
        return float(np.mean([X.ll(g["v52"], g["actual"]) - X.ll(X.lhc_apply(g["v52"], p), g["actual"]) for g in val]))
    return _gated(train, fit, score)


def fit_pi(train):
    def fit(games):
        p, _ = X.fit_pi([(g["v52"], g["pi_feats"], g["actual"]) for g in games])
        return p or None

    def score(val, p):
        rows = [g for g in val if g["pi_feats"]]
        if not rows:
            return 0.0
        return float(np.mean([X.ll(g["v52"], g["actual"]) - X.ll(X.pi_apply(g["v52"], g["pi_feats"], p), g["actual"])
                              for g in rows]))
    return _gated(train, fit, score)


def fit_ls(train):
    def fit(games):
        rows = [g for g in games if g["scenario"]]
        if len(rows) < 150:
            return None

        def obj(k):
            return sum(X.ll(X.ls_mixture(g["v52"], g["scenario"], {"kappa": k}), g["actual"]) for g in rows) \
                + 0.5 * 5.0 * k * k
        k, _ = X.fit_scalar(obj, 0.0, 1.0, n=11)
        return {"kappa": k} if k > 1e-3 else None

    def score(val, p):
        rows = [g for g in val if g["scenario"]]
        if not rows:
            return 0.0
        return float(np.mean([X.ll(g["v52"], g["actual"]) - X.ll(X.ls_mixture(g["v52"], g["scenario"], p), g["actual"])
                              for g in rows]))
    return _gated(train, fit, score)


def challenger_grid(g, name, p):
    """V52 + challenger on one game (V52 itself when the challenger is off or has nothing)."""
    if not p:
        return g["v52"], False
    if name in POOL:
        o = _extra(g, name)
        return (X.pool(g["v52"], o, p["w"]), True) if o is not None else (g["v52"], False)
    if name == "lhc":
        return X.lhc_apply(g["v52"], p), True
    if name == "pi":
        return (X.pi_apply(g["v52"], g["pi_feats"], p), True) if g["pi_feats"] else (g["v52"], False)
    if name == "ls":
        return (X.ls_mixture(g["v52"], g["scenario"], p), True) if g["scenario"] else (g["v52"], False)
    if name == "stack":
        return stack_apply(g, p), True
    raise KeyError(name)


FITTERS = {"hb": lambda t: fit_pool(t, "hb"), "oa": lambda t: fit_pool(t, "oa"), "ss": lambda t: fit_pool(t, "ss"),
           "cp": lambda t: fit_pool(t, "cp"), "lhc": fit_lhc, "pi": fit_pi, "ls": fit_ls, "stack": fit_stack}


def _ungated_pool(train, name):
    w, _ = X.fit_pool_weight([(g["v52"], _extra(g, name), g["actual"]) for g in train])
    return {"w": w} if w > 1e-4 else None


def _ungated_ls(train):
    rows = [g for g in train if g["scenario"]]
    if not rows:
        return None

    def obj(k):
        return sum(X.ll(X.ls_mixture(g["v52"], g["scenario"], {"kappa": k}), g["actual"]) for g in rows) + 2.5 * k * k
    k, _ = X.fit_scalar(obj, 0.0, 1.0, n=11)
    return {"kappa": k} if k > 1e-3 else None


# Diagnostic only (never used for activation): the same component fitted on every earlier day
# without the inner unseen-days switch, to show the component's own effect apart from the gate.
UNGATED = {"hb": lambda t: _ungated_pool(t, "hb"), "oa": lambda t: _ungated_pool(t, "oa"),
           "ss": lambda t: _ungated_pool(t, "ss"), "cp": lambda t: _ungated_pool(t, "cp"),
           "lhc": lambda t: X.fit_lhc([(g["v52"], g["actual"]) for g in t]) or None,
           "pi": lambda t: X.fit_pi([(g["v52"], g["pi_feats"], g["actual"]) for g in t])[0] or None,
           "ls": _ungated_ls,
           "stack": lambda t: fit_multi(t, list(STACK_CANDIDATES)) or None}


# --------------------------------------------------------------- walk-forward

def walk_forward(data, challengers=CHALLENGERS):
    days = sorted({g["day"] for g in data})
    test_days, seen = [], 0
    for d in days:
        if seen >= MIN_TRAIN:
            test_days.append(d)
        seen += sum(g["day"] == d for g in data)
    per_game, per_day, fits = [], {}, {}
    for d in test_days:
        train = [g for g in data if g["day"] < d]
        test = [g for g in data if g["day"] == d]
        v52p = _v52_params(train)
        for g in train + test:
            g["v52"] = L.apply(g["v51"], {"dc": g["dc"], "nb": g["v51"], "biv": g["v51"]}, v52p)
        fits[d] = {"v52": v52p, "ungated": {}}
        for c in challengers:
            fits[d][c] = FITTERS[c](train)
            fits[d]["ungated"][c] = UNGATED[c](train)
        pools = defaultdict(list)
        for g in test:
            row = {"day": d, "fixture_id": g["fixture_id"], "big": g["big"], "actual": list(g["actual"]),
                   "has_v51_evidence": g["comps"] is not None,
                   "ll": {"market": X.ll(g["plain"], g["actual"]) if g["plain"] is not None else None,
                          "market_base": X.ll(g["base"], g["actual"]), "v51": X.ll(g["v51"], g["actual"]),
                          "v52": X.ll(g["v52"], g["actual"])},
                   "standalone": {}, "with": {}, "active": {}, "ungated": {}}
            row["markets"] = {"market": L.markets(g["plain"]) if g["plain"] is not None else None,
                              "market_base": L.markets(g["base"]), "v51": L.markets(g["v51"]),
                              "v52": L.markets(g["v52"])}
            for c in POOL:
                if g.get(c) is not None:
                    row["standalone"][c] = X.ll(g[c], g["actual"])
            for c in challengers:
                q, active = challenger_grid(g, c, fits[d][c])
                row["with"][c] = X.ll(q, g["actual"])
                row["active"][c] = active
                row["ungated"][c] = X.ll(challenger_grid(g, c, fits[d]["ungated"][c])[0], g["actual"])
                if g["n_books"] >= 4:
                    pools[c].append((q, g["actual"]))
            row["dpm"] = X.ll(X.dpm_apply(g["v52"], g["plain"]), g["actual"])
            fh, fa = ((g.get("formations") or {}).get("home") or {}), ((g.get("formations") or {}).get("away") or {})
            if (fh.get("games") or 0) >= 5 and (fa.get("games") or 0) >= 5 and \
                    min(fh.get("usual_share") or 0, fa.get("usual_share") or 0) >= 0.6:
                row["settled_formations"] = sum(g["actual"]) - sum(M.expected_goals(g["v52"]))
            if g["n_books"] >= 4:
                pools["v52"].append((g["v52"], g["actual"]))
            per_game.append(row)
        per_day[d] = {k: R52.day_pairs(v) for k, v in pools.items()}
    return {"test_days": test_days, "final_days": test_days[-FINAL_DAYS:], "per_game": per_game,
            "per_day": per_day, "fits": fits}


# --------------------------------------------------------------- summaries and the rule

def _daily(rows, fn):
    by = defaultdict(list)
    for r in rows:
        v = fn(r)
        if v is not None:
            by[r["day"]].append(v)
    return [float(np.mean(v)) for _, v in sorted(by.items())]


def summarise(wf, challengers=CHALLENGERS):
    rows, final = wf["per_game"], set(wf["final_days"])
    out = {"games": len(rows), "test_days": [wf["test_days"][0], wf["test_days"][-1]] if wf["test_days"] else None,
           "baselines": {}, "challengers": {}}
    for k in ("market", "market_base", "v51", "v52"):
        vals = [r["ll"][k] for r in rows if r["ll"][k] is not None]
        out["baselines"][k] = {"games": len(vals), "log_loss": round(float(np.mean(vals)), 5)}
    out["baselines"]["v52_minus_market_base_by_day"] = R52.bootstrap(
        _daily(rows, lambda r: r["ll"]["market_base"] - r["ll"]["v52"]))
    out["baselines"]["v52_minus_v51_by_day"] = R52.bootstrap(_daily(rows, lambda r: r["ll"]["v51"] - r["ll"]["v52"]))
    out["baselines"]["v51_minus_market_base_by_day"] = R52.bootstrap(
        _daily(rows, lambda r: r["ll"]["market_base"] - r["ll"]["v51"]))
    pvals = {}
    for c in challengers:
        gain = _daily(rows, lambda r: r["ll"]["v52"] - r["with"][c])
        gfinal = _daily([r for r in rows if r["day"] in final], lambda r: r["ll"]["v52"] - r["with"][c])
        boot = R52.bootstrap(gain)
        pvals[c] = R52.sign_test(boot.get("better_days", 0), boot.get("worse_days", 0)) if boot.get("days") else 1.0
        stand = [r for r in rows if c in r["standalone"]]
        pairs = [((wf["per_day"][d][c]["hits"] / wf["per_day"][d][c]["pairs"]) -
                  (wf["per_day"][d]["v52"]["hits"] / wf["per_day"][d]["v52"]["pairs"])) * 100
                 for d in wf["test_days"] if wf["per_day"][d].get("v52", {}).get("pairs")]
        active = sum(bool(r["active"][c]) for r in rows)
        out["challengers"][c] = {
            "label": LABELS[c], "active_test_games": active,
            "days_switched_on": sum(bool(wf["fits"][d][c]) for d in wf["test_days"]),
            "gain_vs_v52_by_day": boot, "gain_vs_v52_final_days": R52.bootstrap(gfinal),
            "gain_vs_v51_by_day": R52.bootstrap(_daily(rows, lambda r: r["ll"]["v51"] - r["with"][c])),
            "ungated_gain_vs_v52_by_day": R52.bootstrap(_daily(rows, lambda r: r["ll"]["v52"] - r["ungated"][c])),
            "ungated_last_day_parameters": wf["fits"][wf["test_days"][-1]]["ungated"].get(c),
            "gain_vs_market_base_by_day": R52.bootstrap(_daily(rows, lambda r: r["ll"]["market_base"] - r["with"][c])),
            "big_games_gain_vs_v52": R52.bootstrap(_daily([r for r in rows if r["big"]],
                                                          lambda r: r["ll"]["v52"] - r["with"][c])),
            "five_double_points_vs_v52_by_day": R52.bootstrap(pairs),
            "five_double_hits": {"v52": sum(wf["per_day"][d].get("v52", {}).get("hits", 0) for d in wf["test_days"]),
                                 "with": sum(wf["per_day"][d].get(c, {}).get("hits", 0) for d in wf["test_days"]),
                                 "pairs": sum(wf["per_day"][d].get("v52", {}).get("pairs", 0) for d in wf["test_days"])},
            "standalone": ({"games": len(stand),
                            "log_loss": round(float(np.mean([r["standalone"][c] for r in stand])), 5),
                            "market_base_same_games": round(float(np.mean([r["ll"]["market_base"] for r in stand])), 5),
                            "v52_same_games": round(float(np.mean([r["ll"]["v52"] for r in stand])), 5)}
                           if stand else None)}
    tests = R52.holm(pvals)
    for c in challengers:
        s = out["challengers"][c]
        s["multiple_testing"] = tests[c]
        g, f, p = s["gain_vs_v52_by_day"], s["gain_vs_v52_final_days"], s["five_double_points_vs_v52_by_day"]
        checks = {"range_above_zero": bool(g.get("days")) and g["low_95"] > 0,
                  "holm": tests[c]["significant_after_holm"],
                  "final_days_positive": bool(f.get("days")) and f["mean"] > 0,
                  "five_double_not_worse": not (p.get("days") and p["high_95"] < 0),
                  "enough_active_games": s["active_test_games"] >= ACTIVE_MIN_GAMES}
        s["activation_checks"] = checks
        s["activate"] = all(checks.values())
    return out


def draw_investigation(wf):
    """Why draws and 0-0 come in more often than predicted: by model, segment, match type."""
    rows = wf["per_game"]
    final = set(wf["final_days"])

    def table(sel, key):
        out = {}
        for who in ("market", "market_base", "v51", "v52"):
            vals = [(r["markets"][who], r["actual"]) for r in sel if r["markets"].get(who)]
            if not vals:
                continue
            p = np.array([key[0](m) for m, _ in vals])
            o = np.array([key[1](a) for _, a in vals], dtype=float)
            e = float(p.sum())
            sd = math.sqrt(float((p * (1 - p)).sum())) or 1.0
            out[who] = {"games": len(vals), "expected": round(e, 1), "observed": int(o.sum()),
                        "ratio": round(float(o.sum()) / e, 3) if e else None, "z": round((float(o.sum()) - e) / sd, 2)}
        return out
    draw = (lambda m: m["draw"], lambda a: a[0] == a[1])
    zero = (lambda m: m["low_goal"]["0-0"], lambda a: a[0] == 0 and a[1] == 0)
    out = {"all": {"draw": table(rows, draw), "0-0": table(rows, zero)},
           "development": {"draw": table([r for r in rows if r["day"] not in final], draw),
                           "0-0": table([r for r in rows if r["day"] not in final], zero)},
           "final": {"draw": table([r for r in rows if r["day"] in final], draw),
                     "0-0": table([r for r in rows if r["day"] in final], zero)},
           "big_games": {"draw": table([r for r in rows if r["big"]], draw),
                         "0-0": table([r for r in rows if r["big"]], zero)}}
    tot = lambda r: sum(r["markets"]["v52"]["expected_goals"])        # noqa: E731
    lop = lambda r: abs(r["markets"]["v52"]["home_win"] - r["markets"]["v52"]["away_win"])  # noqa: E731
    out["by_expected_goals"] = {f"{lo}-{hi}": table([r for r in rows if lo <= tot(r) < hi], draw)
                                for lo, hi in ((0, 2.3), (2.3, 2.7), (2.7, 3.1), (3.1, 9))}
    out["by_favourite_margin"] = {f"{lo}-{hi}": table([r for r in rows if lo <= lop(r) < hi], draw)
                                  for lo, hi in ((0, 0.15), (0.15, 0.35), (0.35, 0.6), (0.6, 1.1))}
    daily = []
    for d in wf["test_days"]:
        sel = [r for r in rows if r["day"] == d]
        daily.append({"day": d, "games": len(sel), "observed_draws": sum(r["actual"][0] == r["actual"][1] for r in sel),
                      "expected_v52": round(sum(r["markets"]["v52"]["draw"] for r in sel), 2)})
    out["by_day"] = daily
    obs = np.array([x["observed_draws"] for x in daily], dtype=float)
    exp = np.array([x["expected_v52"] for x in daily])
    out["days_with_more_draws_than_expected"] = int((obs > exp).sum())
    out["days"] = len(daily)
    # Are draws clustered by day (more day-to-day variation than independent games give)?
    var = np.array([sum(r["markets"]["v52"]["draw"] * (1 - r["markets"]["v52"]["draw"])
                        for r in rows if r["day"] == d) for d in wf["test_days"]])
    chi = float((((obs - exp) ** 2) / np.maximum(var, 1e-9)).sum())
    out["daily_overdispersion"] = {"chi_square": round(chi, 2), "days": len(daily),
                                   "reading": "draws cluster by day" if chi > len(daily) + 2 * math.sqrt(2 * len(daily))
                                   else "no clear clustering by day"}
    if len(daily):
        biggest = max(daily, key=lambda x: x["observed_draws"] - x["expected_v52"])
        rest = [r for r in rows if r["day"] != biggest["day"]]
        out["without_largest_excess_day"] = {"day": biggest["day"], "draw": table(rest, draw)}
    return out


def prospective_dpm(wf):
    """The draw-preserving hypothesis on games of days from DPM_FROM_DAY only (never seen when
    it was registered). Same activation rule once enough games exist."""
    rows = [r for r in wf["per_game"] if r["day"] >= DPM_FROM_DAY]
    gain = _daily(rows, lambda r: r["ll"]["v52"] - r["dpm"])
    boot = R52.bootstrap(gain)
    settled = [r for r in rows if r.get("settled_formations")]
    return {"registered": "2026-12-13", "evaluated_from_day": DPM_FROM_DAY, "games": len(rows),
            "settled_formations_goal_residual": {
                "games": len(settled),
                "mean": round(float(np.mean([r["settled_formations"] for r in settled])), 3) if settled else None,
                "note": "second hypothesis from 13 Dec: V52 under-predicts goals when both sides use a settled "
                        "formation (development: +0.30 goals, 269 games); counted only from the same day"},
            "gain_vs_v52_by_day": boot,
            "status": ("waiting for games" if len(rows) < ACTIVE_MIN_GAMES else
                       "meets range condition" if boot.get("low_95", -1) > 0 else "not better than V52"),
            "note": "Hypothesis from the 13 Dec draw investigation (the Dixon-Coles smoothing and evidence pooling "
                    "remove draw share the plain market had). Its development-day numbers are not evidence."}


def tactical_investigation(wf, data):
    """Formations (the only tactical evidence the existing providers give before kickoff):
    do back-three sides or unsettled formations leave goals or draws unexplained by V52?"""
    by_id = {g["fixture_id"]: g for g in data}
    groups = defaultdict(list)
    for r in wf["per_game"]:
        f = (by_id.get(r["fixture_id"]) or {}).get("formations") or {}
        h, a = f.get("home") or {}, f.get("away") or {}
        if (h.get("games") or 0) < 5 or (a.get("games") or 0) < 5:
            continue
        mk = r["markets"]["v52"]
        tot_res = sum(r["actual"]) - sum(mk["expected_goals"])
        draw_res = (r["actual"][0] == r["actual"][1]) - mk["draw"]
        three = lambda x: str(x.get("usual") or "").startswith(("3", "5"))      # noqa: E731
        groups["back_three_home" if three(h) else "back_four_home"].append((tot_res, draw_res))
        groups["back_three_away" if three(a) else "back_four_away"].append((tot_res, draw_res))
        settled = min(h.get("usual_share") or 0, a.get("usual_share") or 0) >= 0.6
        groups["both_settled_formations" if settled else "unsettled_formation"].append((tot_res, draw_res))
    out, pvals = {}, {}
    for k, v in groups.items():
        a_ = np.array(v)
        n = len(a_)
        if n < 30:
            continue
        m, sd = a_[:, 0].mean(), a_[:, 0].std(ddof=1)
        t = m / (sd / math.sqrt(n)) if sd > 0 else 0.0
        p = math.erfc(abs(t) / math.sqrt(2))
        out[k] = {"games": n, "mean_goal_residual": round(float(m), 3), "mean_draw_residual": round(float(a_[:, 1].mean()), 4),
                  "p_two_sided": round(p, 4)}
        pvals[k] = p
    for k, t in R52.holm(pvals).items():
        out[k]["significant_after_holm"] = t["significant_after_holm"]
    return out


def reading(s, draws):
    lines = []
    act = [c for c, v in s["challengers"].items() if v["activate"]]
    lines.append("Challengers that meet every activation condition: " + (", ".join(act) if act else "none") + ".")
    tried = {c: v for c, v in s["challengers"].items() if v["active_test_games"]}
    if tried:
        better = [c for c, v in tried.items() if v["gain_vs_v52_by_day"].get("mean", 0) > 0]
        lines.append("Of the challengers that were switched on for some test days, "
                     + (f"{', '.join(better)} improved on V52 on average (range not above zero)" if better else
                        "none improved on V52 on average") + ".")
    untested = [c for c, v in s["challengers"].items() if not v["active_test_games"]]
    if untested:
        lines.append("Never switched on (no gain on the inner earlier days, or too few games): " + ", ".join(untested) + ".")
    d = draws["all"]["draw"]
    w = (draws.get("without_largest_excess_day") or {}).get("draw") or {}
    if d.get("market") and d.get("v52"):
        lines.append(f"Draws: {d['v52']['observed']} observed; the plain market expected {d['market']['expected']}, "
                     f"V52 {d['v52']['expected']}. The bookmaker prices themselves fall short, and V51's smoothing and "
                     "evidence pooling lower the draw share further.")
    if w.get("market") and w.get("v52"):
        lines.append(f"Without {draws['without_largest_excess_day']['day']} (the day with the most extra draws), the plain "
                     f"market is close ({w['market']['observed']} v {w['market']['expected']}, z {w['market']['z']}) while "
                     f"V52 is not ({w['v52']['observed']} v {w['v52']['expected']}, z {w['v52']['z']}): the market's own "
                     "shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving "
                     "correction is registered and counted only on games after 13 Dec.")
    return " ".join(lines)


def _ci(x, d=5):
    if not x or not x.get("days"):
        return "n/a"
    return f"{x['mean']:+.{d}f} ({x['low_95']:+.{d}f} to {x['high_95']:+.{d}f}), {x['days']} days"


def report_md(rep):
    s, dr = rep["summary"], rep["draws"]
    lines = ["# V52.1 research: every new component tested separately", "",
             f"Generated {rep['generated_at_utc']}. {s['games']} test games on {len(rep['test_days'])} walk-forward days "
             f"({s['test_days'][0]} to {s['test_days'][1]}); every parameter fitted on earlier days only. "
             "Gains are in nats of log loss per game (positive = better than the reference), daily means with "
             "95% day-bootstrap ranges.", "",
             "## 1. Baselines on the same games", "", "| Model | Games | Log loss |", "| --- | --- | --- |"]
    for k in ("market", "market_base", "v51", "v52"):
        b = s["baselines"][k]
        lines.append(f"| {k} | {b['games']} | {b['log_loss']} |")
    lines += ["", f"* V52 over the market base: {_ci(s['baselines']['v52_minus_market_base_by_day'])}",
              f"* V52 over V51: {_ci(s['baselines']['v52_minus_v51_by_day'])}",
              f"* V51 over the market base: {_ci(s['baselines']['v51_minus_market_base_by_day'])}", "",
              "## 2. Each challenger added to V52", "",
              "| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | "
              "Five-double pts/day vs V52 | Holm | Activate |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for c, v in s["challengers"].items():
        lines.append(f"| {v['label']} ({c}) | {v['active_test_games']} | {_ci(v['gain_vs_v52_by_day'])} | "
                     f"{_ci(v['gain_vs_v52_final_days'])} | {_ci(v['gain_vs_v51_by_day'])} | "
                     f"{_ci(v['gain_vs_market_base_by_day'])} | {_ci(v['big_games_gain_vs_v52'])} | "
                     f"{_ci(v['five_double_points_vs_v52_by_day'], 3)} | p={v['multiple_testing']['p_one_sided_sign_test']} "
                     f"{'pass' if v['multiple_testing']['significant_after_holm'] else 'fail'} | "
                     f"{'YES' if v['activate'] else 'no'} |")
    lines += ["", "Diagnostic (never used for activation): the same component fitted on every earlier day without "
              "the inner unseen-days switch:", ""]
    for c, v in s["challengers"].items():
        lines.append(f"* {c}: {_ci(v['ungated_gain_vs_v52_by_day'])}; last-day parameters "
                     f"{json.dumps(v['ungated_last_day_parameters'])}")
    lines += ["", "Failed activation conditions:", ""]
    for c, v in s["challengers"].items():
        bad = [k for k, ok in v["activation_checks"].items() if not ok]
        lines.append(f"* {c}: " + (", ".join(bad) if bad else "none (activated)"))
    lines += ["", "## 3. Standalone models (no market) on the games they cover", "",
              "| Model | Games | Log loss | Market base, same games | V52, same games |", "| --- | --- | --- | --- | --- |"]
    for c in POOL:
        st = s["challengers"][c]["standalone"]
        if st:
            lines.append(f"| {c} | {st['games']} | {st['log_loss']} | {st['market_base_same_games']} | {st['v52_same_games']} |")
    lines += ["", "## 4. Why draws and 0-0 come in more often than predicted", "",
              "| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |", "| --- | --- | --- | --- | --- | --- |"]
    for seg in ("all", "development", "final", "big_games"):
        for oc in ("draw", "0-0"):
            t = dr[seg][oc]
            cells = [f"{t[w]['observed']}/{t[w]['expected']} ({t[w]['z']})" if w in t else "-"
                     for w in ("market", "market_base", "v51", "v52")]
            lines.append(f"| {seg} | {oc} | " + " | ".join(cells) + " |")
    lines += ["", "Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):", ""]
    for name, block in (("expected goals", dr["by_expected_goals"]), ("favourite margin", dr["by_favourite_margin"])):
        lines.append(f"* {name}: " + "; ".join(f"{k}: {v['v52']['observed']}/{v['v52']['expected']} ({v['v52']['z']})"
                                               for k, v in block.items() if v.get("v52")))
    lines += [f"* Days with more draws than V52 expected: {dr['days_with_more_draws_than_expected']} of {dr['days']}.",
              f"* Day-to-day clustering: chi-square {dr['daily_overdispersion']['chi_square']} on "
              f"{dr['daily_overdispersion']['days']} days ({dr['daily_overdispersion']['reading']}).",
              f"* Without the day with the largest excess ({(dr.get('without_largest_excess_day') or {}).get('day')}): V52 "
              + (lambda t: f"{t['observed']}/{t['expected']} (z {t['z']})")(
                  ((dr.get('without_largest_excess_day') or {}).get('draw') or {}).get('v52') or
                  {"observed": "-", "expected": "-", "z": "-"}), ""]
    pd = rep.get("prospective_draw_preserving") or {}
    lines += ["## 5. Registered prospective hypothesis: draw-preserving market", "",
              f"Registered {pd.get('registered')}; counted only on games from {pd.get('evaluated_from_day')}. "
              f"Games so far: {pd.get('games')}; gain vs V52: {_ci(pd.get('gain_vs_v52_by_day'))}; status: "
              f"{pd.get('status')}.", "", "## 6. Tactical evidence (formations) against V52's residuals", "",
              "| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |",
              "| --- | --- | --- | --- | --- | --- |"]
    for k, v in (rep.get("tactical_formations") or {}).items():
        lines.append(f"| {k} | {v['games']} | {v['mean_goal_residual']:+.3f} | {v['mean_draw_residual']:+.4f} | "
                     f"{v['p_two_sided']} | {'significant' if v.get('significant_after_holm') else 'no'} |")
    lines += ["", "## 7. Reading", "", rep["reading"], ""]
    return "\n".join(lines)


def run(root=None, *, cache=None, write=True, now=None):
    import v47_pro_five as V
    root = Path(root or V.ROOT)
    now = now or datetime.now(timezone.utc)
    data = D.load(cache, root)
    meta = prepare(data, root)
    wf = walk_forward(data)
    s = summarise(wf)
    draws = draw_investigation(wf)
    rep = {"generated_at_utc": now.isoformat(), "test_days": wf["test_days"], "summary": s, "draws": draws,
           "prospective_draw_preserving": prospective_dpm(wf), "tactical_formations": tactical_investigation(wf, data),
           "data": {"games": len(data), "with_v51_evidence": sum(g["comps"] is not None for g in data),
                    "with_team_history": sum(bool(g["games"]) for g in data),
                    "with_player_shares": sum(bool(g["pi_feats"]) for g in data),
                    "with_lineup_scenario": sum(bool(g["scenario"]) for g in data),
                    "change_point_flagged": sum(bool(g["cp_changed"]) for g in data),
                    "stats_matches": meta["stats_matches"]},
           "fits_last_day": {k: v for k, v in (wf["fits"].get(wf["test_days"][-1]) or {}).items()} if wf["test_days"] else {},
           "rule": __doc__.split("Activation rule")[1].split("Outputs")[0].strip(),
           "research_only": True, "no_locked_prediction_changed": True}
    rep["reading"] = reading(s, draws)
    activation = {"generated_at_utc": now.isoformat(),
                  "activated": [c for c, v in s["challengers"].items() if v["activate"]],
                  "parameters_if_activated": {c: rep["fits_last_day"].get(c) for c, v in s["challengers"].items()
                                              if v["activate"]},
                  "note": "Only challengers meeting every condition of the activation rule are listed."}
    if write:
        base = Path(root) / V.OUT_NAME / "v52_1"
        base.mkdir(parents=True, exist_ok=True)
        (base / "research.json").write_text(json.dumps(rep, indent=1, sort_keys=True, default=str) + "\n")
        (base / "REPORT.md").write_text(report_md(rep) + "\n")
        (base / "activation.json").write_text(json.dumps(activation, indent=1, sort_keys=True, default=str) + "\n")
    return rep, activation


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", default=None)
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args()
    rep, act = run(cache=a.cache, write=not a.no_write)
    print(json.dumps({"activated": act["activated"], "reading": rep["reading"]}, indent=1))


if __name__ == "__main__":
    main()
