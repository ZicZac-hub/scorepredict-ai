"""Side-by-side Sportmonks test for V47 (never changes picks unless it proves itself).

Challengers are built on the same fixtures, using only Sportmonks data archived
before the V47 decision time (kickoff - 20 min):

* ``v47_xg10`` / ``v47_xg20``: V47 blended 10% / 20% with a Poisson grid from
  Sportmonks historical xG (attack xG of one team averaged with the defence
  xG conceded by the other, as archived by the Sportmonks xG collector);
* ``v47_pred15``: V47 blended 15% with the Sportmonks Predictions add-on's
  correct-score probabilities (only once SPORTMONKS_PREDICTIONS_ENABLED is on);
* ``sportmonks_pred``: the Predictions add-on on its own.

Evidence: score log loss on every settled fixture, a paired bootstrap of the
difference against V47, five-double hits on every same-day pair, and the
challenger's own five picks on each officially frozen V47 pair.

Automatic switch-on rule (all required): at least 150 settled fixtures, a
paired log-loss improvement whose 95% bootstrap lower bound is above zero,
and a same-day-pair five-double hit rate at least as high as V47's. Until
then the status is "collecting evidence" and V47 picks are unchanged.
"""
from collections import defaultdict
from datetime import datetime, timezone
from itertools import combinations
import json
import math
from pathlib import Path
import random

from five_double_accuracy import wilson

XG_ROOT = ("sportmonks_xg", "forecasts")
PRED_ROOT = ("independent_football", "forecasts")
METHODS = {"v47_xg10": ("xg", 0.10), "v47_xg20": ("xg", 0.20),
           "v47_pred15": ("pred", 0.15), "sportmonks_pred": ("pred", 1.0)}
PROMOTION_MIN_FIXTURES = 150
BOOTSTRAP = 2000
HOME_EDGE = 1.05
MAX_GOALS = 10
SHADOW_DIR = "sportmonks_shadow"


def _v():
    import v47_pro_five
    return v47_pro_five


def _read(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


# ------------------------------------------------------------------ sources

def _xg_record(root, fixture_id, cutoff):
    v = _v()
    best = None
    for path in (Path(root).joinpath(*XG_ROOT)).glob(f"API-Football_{fixture_id}_*.json"):
        rec = _read(path)
        try:
            if str(rec["api_football_fixture_id"]) != str(fixture_id):
                continue
            captured = v.utc(rec["captured_at_utc"])
            if captured <= cutoff and (best is None or captured > v.utc(best["captured_at_utc"])):
                best = rec
        except (KeyError, TypeError, ValueError):
            continue
    return best


def _team_avg(history, team, kind, kickoff):
    v = _v()
    values = []
    for m in history:
        try:
            if not m.get("available_before_target_kickoff") or v.utc(m["kickoff_utc"]) >= kickoff:
                continue
            home, away = str(m["home_team_id"]), str(m["away_team_id"])
            if team == home:
                values.append(float(m["home_xg"] if kind == "for" else m["away_xg"]))
            elif team == away:
                values.append(float(m["away_xg"] if kind == "for" else m["home_xg"]))
        except (KeyError, TypeError, ValueError):
            continue
    values = [x for x in values if math.isfinite(x) and x >= 0]
    return sum(values) / len(values) if len(values) >= 3 else None


def _poisson(lam):
    return [math.exp(-lam) * lam ** k / math.factorial(k) for k in range(MAX_GOALS + 1)]


def xg_probs(root, fixture_id, cutoff, kickoff):
    rec = _xg_record(root, fixture_id, cutoff)
    if rec is None:
        return None
    history = rec.get("historical_xg") or []
    home, away = str(rec.get("sportmonks_home_team_id")), str(rec.get("sportmonks_away_team_id"))
    parts = [_team_avg(history, home, "for", kickoff), _team_avg(history, home, "against", kickoff),
             _team_avg(history, away, "for", kickoff), _team_avg(history, away, "against", kickoff)]
    if None in parts:
        return None
    hf, ha, af, aa = parts
    lh, la = max(0.05, (hf + aa) / 2 * HOME_EDGE), max(0.05, (af + ha) / 2 / HOME_EDGE)
    ph, pa = _poisson(lh), _poisson(la)
    grid = {(h, a): ph[h] * pa[a] for h in range(MAX_GOALS + 1) for a in range(MAX_GOALS + 1)}
    total = sum(grid.values())
    return {k: p / total for k, p in grid.items()}


def pred_probs(root, fixture_id, cutoff):
    v = _v()
    rec = _read(Path(root).joinpath(*PRED_ROOT) / f"API-Football_{fixture_id}.json")
    try:
        if not rec or str(rec["fixture_id"]) != str(fixture_id) or v.utc(rec["captured_at_utc"]) > cutoff:
            return None
        probs = {}
        for key, p in rec["score_probabilities"].items():
            h, a = (int(x) for x in key.split("-"))
            if p > 0:
                probs[(h, a)] = float(p)
        total = sum(probs.values())
        return {k: p / total for k, p in probs.items()} if total > 0 else None
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


def challengers(root, fixture_id, cutoff, kickoff, base):
    """Challenger distributions for one fixture; only methods with data."""
    sources = {"xg": xg_probs(root, fixture_id, cutoff, kickoff),
               "pred": pred_probs(root, fixture_id, cutoff)}
    out = {}
    for name, (source, weight) in METHODS.items():
        extra = sources[source]
        if extra is None:
            continue
        keys = set(base) | set(extra)
        mix = {k: (1 - weight) * base.get(k, 0.0) + weight * extra.get(k, 0.0) for k in keys}
        total = sum(mix.values())
        out[name] = {k: p / total for k, p in mix.items() if p > 0}
    return out


def has_sportmonks(root, fixture_id):
    root = Path(root)
    return (any(root.joinpath(*XG_ROOT).glob(f"API-Football_{fixture_id}_*.json"))
            or (root.joinpath(*PRED_ROOT) / f"API-Football_{fixture_id}.json").exists())


# ----------------------------------------------------------------- promotion

def promoted(root):
    """(method, source, weight) once the switch-on rule has been met, else None."""
    status = _read(Path(root) / _v().OUT_NAME / SHADOW_DIR / "status.json") or {}
    pick = status.get("promoted")
    if isinstance(pick, dict) and pick.get("method") in METHODS:
        source, weight = METHODS[pick["method"]]
        return pick["method"], source, weight
    return None


def apply_promoted(root, fixture_id, cutoff, kickoff, base):
    pick = promoted(root)
    if pick is None:
        return base, None
    method, _, _ = pick
    probs = challengers(root, fixture_id, cutoff, kickoff, base).get(method)
    return (probs, method) if probs else (base, None)


# ---------------------------------------------------------------- evaluation

def _fixture_ids(root):
    root = Path(root)
    ids = set()
    for path in root.joinpath(*XG_ROOT).glob("API-Football_*.json"):
        parts = path.name.split("_")
        if len(parts) >= 3:
            ids.add(parts[1])
    for path in root.joinpath(*PRED_ROOT).glob("API-Football_*.json"):
        ids.add(path.stem.split("_", 1)[1])
    return ids


def _base(root, fixture_id, kickoff, cutoff, v8):
    v = _v()
    market = v.market_distribution(v.load_quotes(root, fixture_id), cutoff=cutoff, kickoff=kickoff)
    model = v.grid_probs(v8["score_matrix"]) if v8 else None
    if market is None and model is None:
        return None
    if market is None:
        return None  # V47 never issues a leg without bookmaker prices
    return v.calibrated(model, market["probs"], market_draw_lift=v.EXACT_MARKET_DRAW_LIFT)


def _v8_forecasts(root, ids):
    v = _v()
    best = {}
    for fid in ids:
        for path in (Path(root) / "v10_prospective" / "forecasts" / "API-Football" / fid).glob("*.json"):
            rec = _read(path)
            try:
                if rec["model_key"] not in v.MODEL_KEYS:
                    continue
                cutoff = v.utc(rec["kickoff_utc"]) - v.DECISION_LEAD
                captured = v.utc(rec["captured_at_utc"])
                if captured <= cutoff and (fid not in best or captured > v.utc(best[fid]["captured_at_utc"])):
                    best[fid] = rec
            except (KeyError, TypeError, ValueError):
                continue
    return best


def _bootstrap(diffs, seed=47):
    if not diffs:
        return None
    rng = random.Random(seed)
    n = len(diffs)
    means = sorted(sum(rng.choice(diffs) for _ in range(n)) / n for _ in range(BOOTSTRAP))
    return {"mean": sum(diffs) / n, "lower_95": means[int(0.025 * BOOTSTRAP)],
            "upper_95": means[int(0.975 * BOOTSTRAP) - 1]}


def evaluate(root=None, now=None):
    v = _v()
    root = Path(root or v.ROOT)
    now = v.utc(now or datetime.now(timezone.utc))
    finals = v._results(root)
    ids = _fixture_ids(root)
    v8 = _v8_forecasts(root, ids)
    rows = []
    for fid in sorted(ids):
        res = finals.get(("API-Football", fid))
        if not res:
            continue
        try:
            kickoff = v.utc(res["kickoff_utc"])
            cutoff = kickoff - v.DECISION_LEAD
            actual = (int(res["home_goals"]), int(res["away_goals"]))
            base = _base(root, fid, kickoff, cutoff, v8.get(fid))
        except (KeyError, TypeError, ValueError):
            continue
        if base is None:
            continue
        rows.append({"fixture_id": fid, "actual": actual, "day": v.sydney_day(kickoff),
                     "teams": {str(res.get("home_team_id")), str(res.get("away_team_id"))},
                     "probs": {"v47": base, **challengers(root, fid, cutoff, kickoff, base)}})
    loss = lambda probs, a: -math.log(max(probs.get(a, 0.0), 1e-4))
    methods = {}
    for name in ("v47", *METHODS):
        items = [r for r in rows if name in r["probs"]]
        if not items:
            methods[name] = {"settled_fixtures": 0}
            continue
        diffs = [loss(r["probs"]["v47"], r["actual"]) - loss(r["probs"][name], r["actual"])
                 for r in items] if name != "v47" else []
        hit, pairs = _pairs(items, name)
        base_hit, _ = _pairs(items, "v47")
        methods[name] = {
            "settled_fixtures": len(items),
            "score_log_loss": round(sum(loss(r["probs"][name], r["actual"]) for r in items) / len(items), 4),
            "v47_log_loss_same_fixtures": round(sum(loss(r["probs"]["v47"], r["actual"]) for r in items) / len(items), 4),
            "log_loss_improvement_vs_v47": _bootstrap(diffs) if diffs else None,
            "same_day_pairs": pairs, "pair_hit_rate": hit, "v47_pair_hit_rate_same_pairs": base_hit}
    live = _live_sets(root, finals, now)
    best, reason = None, "collecting_evidence"
    for name in METHODS:
        m = methods.get(name) or {}
        imp = m.get("log_loss_improvement_vs_v47")
        if m.get("settled_fixtures", 0) < PROMOTION_MIN_FIXTURES or not imp:
            continue
        if imp["lower_95"] > 0 and (m["pair_hit_rate"] or 0) >= (m["v47_pair_hit_rate_same_pairs"] or 0):
            if best is None or imp["mean"] > methods[best]["log_loss_improvement_vs_v47"]["mean"]:
                best = name
    if best:
        reason = "switch_on_rule_met"
    elif any((methods.get(n) or {}).get("settled_fixtures", 0) >= PROMOTION_MIN_FIXTURES for n in METHODS):
        reason = "enough_fixtures_but_not_better_than_v47"
    return {"checked_at_utc": now.isoformat(), "fixtures_with_sportmonks_data": len(ids),
            "settled_fixtures_compared": len(rows), "methods": methods, "live_sets": live,
            "rule": {"min_settled_fixtures": PROMOTION_MIN_FIXTURES,
                     "log_loss_lower_95_above": 0, "pair_hit_rate_not_below_v47": True},
            "status": reason,
            "promoted": {"method": best, "weight": METHODS[best][1]} if best else None,
            "predictions_add_on_records": sum(
                1 for _ in Path(root).joinpath(*PRED_ROOT).glob("API-Football_*.json"))}


def _pairs(items, name):
    v = _v()
    by_day = defaultdict(list)
    for r in items:
        by_day[r["day"]].append(r)
    hits = total = 0
    for day_items in by_day.values():
        for a, b in combinations(day_items, 2):
            if len(a["teams"] | b["teams"]) < 4 or name not in a["probs"] or name not in b["probs"]:
                continue
            five, _ = v.optimal_five(a["probs"][name], b["probs"][name])
            act = [f"{a['actual'][0]}-{a['actual'][1]}", f"{b['actual'][0]}-{b['actual'][1]}"]
            hits += any([p["score1"], p["score2"]] == act for p in five)
            total += 1
    return (round(hits / total, 4) if total else None), total


def _live_sets(root, finals, now):
    """Challenger picks frozen inside official V47 sets, graded like V47."""
    v = _v()
    out = defaultdict(lambda: {"sets": 0, "verified": 0, "hits": 0})
    for path in sorted((Path(root) / v.OUT_NAME / "sets").glob("*.json")):
        rec = _read(path) or {}
        shadow = rec.get("sportmonks_shadow") or {}
        legs = rec.get("fixtures") or []
        scores = []
        for leg in legs:
            goals = v._final(leg, finals.get(("API-Football", str(leg.get("fixture_id")))), now)
            scores.append(f"{goals[0]}-{goals[1]}" if goals else None)
        picks = {"v47": rec.get("five_doubles") or [], **(shadow.get("five_doubles") or {})}
        for name, five in picks.items():
            row = out[name]
            row["sets"] += 1
            if None not in scores and len(scores) == 2:
                row["verified"] += 1
                row["hits"] += any([p["score1"], p["score2"]] == scores for p in five)
    return {k: {**val, "wilson_95": wilson(val["hits"], val["verified"])} for k, val in out.items()}


def frozen_shadow(root, first, second, cutoff):
    """Challenger five-doubles for an official pair (stored inside the V47 set)."""
    v = _v()
    legs = []
    for row in (first, second):
        f = row["forecast"]
        legs.append(challengers(root, str(f["fixture_id"]), cutoff, v.utc(f["kickoff_utc"]), row["probs"]))
    common = sorted(set(legs[0]) & set(legs[1]))
    return {"available": {name: [name in legs[0], name in legs[1]] for name in METHODS},
            "five_doubles": {name: v.optimal_five(legs[0][name], legs[1][name])[0] for name in common}}


def main():
    v = _v()
    report = evaluate()
    out = Path(v.ROOT) / v.OUT_NAME / SHADOW_DIR
    out.mkdir(parents=True, exist_ok=True)
    path = out / "status.json"
    old = _read(path) or {}
    stable = {k: val for k, val in report.items() if k != "checked_at_utc"}
    if {k: val for k, val in old.items() if k != "checked_at_utc"} != stable:
        path.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: report[k] for k in ("settled_fixtures_compared", "status", "promoted")}))


if __name__ == "__main__":
    main()
