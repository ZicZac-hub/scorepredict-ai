"""Dedicated, prospectively validated 1X2 calibration. Never changes score grids.
Train only from immutable pre-match forecasts and verified regulation outcomes.
The historical V51 records bootstrap the challenger; prospective V52 shadow
records alone determine whether it can replace the official outcome pick.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import numpy as np
import v47_pro_five as V

VERSION = "wdl-residual-v1"
SOURCES = ("market", "history", "venue", "form", "elo", "h2h", "common",
           "similar", "xg_provider", "xg", "prediction", "goal_api")
FACTORS = ("miss_h", "miss_a", "chg_h", "chg_a", "patt_h", "patt_a",
           "pdef_h", "pdef_a", "rest", "cong", "has_lineups", "has_injuries",
           "has_players", "has_rest")
MIN_TRAIN = 150
MIN_TEST = 500
MIN_DAYS = 14
LABELS = ("home", "draw", "away")


def probabilities(value):
    if isinstance(value, dict):
        value = [value.get(k, value.get(k + "_win")) for k in LABELS]
    try:
        p = np.asarray(value, dtype=float)
    except (TypeError, ValueError):
        return None
    if p.shape != (3,) or not np.all(np.isfinite(p)) or np.any(p < 0) or p.sum() <= 0:
        return None
    p = np.clip(p, 1e-6, None)
    return p / p.sum()


def features(base, evidence):
    p = probabilities(base)
    if p is None:
        raise ValueError("invalid baseline")
    logp = np.log(p)
    # Three-way residual model. Missing sources contribute zero differences
    # plus an explicit availability indicator, never invented probabilities.
    x = [1.0, *logp]
    wdw = evidence.get("win_draw_win") or {}
    for name in SOURCES:
        q = probabilities(wdw.get(name))
        x.extend([0.0, 0.0, 0.0, 0.0] if q is None else
                 [*np.clip(np.log(q) - logp, -3, 3), 1.0])
    factors = evidence.get("features") or {}
    for name in FACTORS:
        try:
            n = float(factors.get(name, 0))
            x.append(float(np.clip(n, -3, 3)) if np.isfinite(n) else 0.0)
        except (ValueError, TypeError):
            x.append(0.0)
    return np.array(x), logp


def softmax(z):
    z = z - np.max(z, axis=-1, keepdims=True)
    p = np.exp(z)
    return p / p.sum(axis=-1, keepdims=True)


def fit(rows):
    if len(rows) < MIN_TRAIN or len({r["day"] for r in rows}) < 2:
        return None
    x = np.stack([r["x"] for r in rows])
    offset = np.stack([r["offset"] for r in rows])
    y = np.eye(3)[[r["actual"] for r in rows]]
    if np.any(y.sum(axis=0) < 15):
        return None
    w = np.zeros((x.shape[1], 3))
    # Shrink towards the existing model, particularly for sparse team evidence.
    scale = max(1.0, float(np.mean(np.sum(x*x, axis=1))))
    for _ in range(350):
        grad = x.T @ (softmax(offset + x @ w) - y) / len(y) + 0.12 * w
        w -= (1.0 / scale) * grad
    return w.tolist()


def predict(base, evidence, weights):
    x, offset = features(base, evidence)
    w = np.asarray(weights, dtype=float)
    if w.shape != (len(x), 3) or not np.isfinite(w).all():
        raise ValueError("invalid weights")
    return softmax(offset + x @ w).tolist()


def _dir(root):
    return Path(root) / V.OUT_NAME / "wdl_research"


def load(root, cutoff):
    cutoff = V.utc(cutoff)
    for path in sorted((_dir(root) / "weights_history").glob("*.json"), reverse=True):
        try:
            item = json.loads(path.read_text())
            if item["version"] == VERSION and V.utc(item["fitted_at_utc"]) <= cutoff:
                return item
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return None


def shadow(root, cutoff, base, evidence):
    item = load(root, cutoff)
    if item is None or item.get("weights") is None:
        return {"version": VERSION, "status": "insufficient_training"}
    try:
        p = predict(base, evidence, item["weights"])
    except (ValueError, TypeError):
        return {"version": VERSION, "status": "invalid_weights"}
    return {"version": VERSION, "status": "active" if item.get("approved") is True else "shadow",
            "fitted_at_utc": item["fitted_at_utc"], "probabilities": p}


def rows(root, now):
    import v51_full_evidence as F
    import v52_live as F52
    finals = V._results(root)
    indexed = {}
    for module in (F, F52.E):
        for item in module.grade_games(root, now, finals, from_day="0000"):
            rec = item["record"]
            if item["final"] in (None, "void"):
                continue
            try:
                leg = rec["fixture"]
                fid = str(leg["fixture_id"])
                verified = V.utc(finals[("API-Football", fid)]["verified_at_utc"])
                issued = V.utc(rec["predicted_at_utc"])
                if not issued < V.utc(leg["kickoff_utc"]) < verified <= now:
                    continue
                base = probabilities(rec.get("v52_prediction") or rec["v51_prediction"])
                if base is None:
                    continue
                evidence = rec.get("evidence") or {}
                x, offset = features(base, evidence)
                h, a = map(int, item["final"].split("-"))
                actual = 0 if h > a else 1 if h == a else 2
                shadow_rec = rec.get("wdl_research") or {}
                q = probabilities(shadow_rec.get("probabilities"))
                if (shadow_rec.get("version") != VERSION or shadow_rec.get("status") not in ("shadow", "active")
                        or not shadow_rec.get("fitted_at_utc")
                        or V.utc(shadow_rec["fitted_at_utc"]) > issued):
                    q = None
                market = probabilities((evidence.get("win_draw_win") or {}).get("market"))
                indexed[fid] = {"day": rec["sydney_date"], "issued": issued, "verified": verified,
                                "x": x, "offset": offset, "actual": actual, "base": base,
                                "market": market, "shadow": q, "evidence": evidence}
            except (KeyError, ValueError, TypeError, OSError):
                continue
    return list(indexed.values())


def metrics(entries):
    if not entries:
        return {"games": 0}
    p = np.asarray([q for r, q in entries])
    y = np.asarray([r["actual"] for r, q in entries])
    picked = p.argmax(axis=1)
    return {"games": len(y), "correct": int((picked == y).sum()),
            "accuracy": float((picked == y).mean()),
            "log_loss": float(-np.log(np.clip(p[np.arange(len(y)), y], 1e-9, 1)).mean()),
            "brier": float(np.mean(np.sum((p - np.eye(3)[y])**2, axis=1))),
            "class_counts": np.bincount(y, minlength=3).tolist(),
            "class_correct": np.bincount(y[picked == y], minlength=3).tolist(),
            "confusion": [[int(np.sum((y == i) & (picked == j))) for j in range(3)] for i in range(3)],
            "draw_expected": float(p[:, 1].sum()), "draw_observed": int((y == 1).sum())}


def walk_forward(data):
    entries = []
    for day in sorted({r["day"] for r in data}):
        test = [r for r in data if r["day"] == day]
        cutoff = min(r["issued"] for r in test)
        train = [r for r in data if r["day"] < day and r["verified"] < cutoff]
        w = fit(train)
        if w is not None:
            entries.extend((r, predict(r["base"], r["evidence"], w)) for r in test)
    return entries


def approval(entries):
    # Compare on identical prospectively frozen matches; no historical replay
    # can approve deployment. Require both baseline and market to be beaten.
    entries = [(r, p) for r, p in entries if r["market"] is not None]
    days = sorted({r["day"] for r, p in entries})
    candidate = metrics(entries)
    baseline = metrics([(r, r["base"]) for r, p in entries])
    market = metrics([(r, r["market"]) for r, p in entries])
    ready = len(entries) >= MIN_TEST and len(days) >= MIN_DAYS
    bounds = {}
    for name in ("base", "market"):
        gains = []
        for day in days:
            test = [(r, p) for r, p in entries if r["day"] == day]
            gains.append(np.mean([int(np.argmax(p) == r["actual"]) -
                                  int(np.argmax(r[name]) == r["actual"]) for r, p in test]))
        if gains:
            rng = np.random.default_rng(52)
            sampled = rng.choice(gains, size=(4000, len(gains)), replace=True).mean(axis=1)
            bounds[name] = float(np.quantile(sampled, 0.025))
    approved = bool(ready and all(bounds.get(k, -1) > 0 for k in ("base", "market"))
                    and candidate["accuracy"] > max(baseline["accuracy"], market["accuracy"])
                    and candidate["log_loss"] < min(baseline["log_loss"], market["log_loss"])
                    and candidate["brier"] < min(baseline["brier"], market["brier"])
                    and candidate["class_counts"][1] >= 50
                    and candidate["class_correct"][1] >= baseline["class_correct"][1])
    return {"approved": approved, "days": len(days), "candidate": candidate,
            "baseline": baseline, "market": market, "accuracy_gain_lower_95": bounds,
            "minimum_games": MIN_TEST, "minimum_days": MIN_DAYS}


def run(root=V.ROOT, now=None):
    fixed_now = now is not None
    now = V.utc(now or datetime.now(timezone.utc))
    data = rows(root, now)
    wf = walk_forward(data)
    prospective = [(r, r["shadow"]) for r in data if r["shadow"] is not None]
    gate = approval(prospective)
    weights = fit(data)
    fitted = now if fixed_now else datetime.now(timezone.utc)
    report = {"version": VERSION, "fitted_at_utc": fitted.isoformat(), "training_games": len(data),
              "approved": bool(gate["approved"] and weights is not None), "weights": weights,
              "walk_forward": {"candidate": metrics(wf), "baseline": metrics([(r, r["base"]) for r, p in wf])},
              "prospective": gate, "scope": "WDL only; frozen score grids and doubles unchanged"}
    base = _dir(root)
    history = base / "weights_history"
    history.mkdir(parents=True, exist_ok=True)
    path = history / (fitted.strftime("%Y%m%dT%H%M%S%fZ") + ".json")
    with path.open("x") as f:
        json.dump(report, f, indent=1, allow_nan=False)
    (base / "report.json").write_text(json.dumps(report, indent=1, allow_nan=False) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "weights"}, allow_nan=False))
    return report


if __name__ == "__main__":
    run()
