"""Prospective exact-five comparison using pre-match xG and total-goal prices.

Use archived API-Football data. The ratio of xG and historical outcome
probabilities isolates the incremental change in team strength. The 1.5
and 4.5 goal totals complement the base 2.5/3.5 Poisson fit.
Fixed research parameters, no training on final scores or primary routing.
"""
from collections import defaultdict
import json
import math
from pathlib import Path
from statistics import median

import numpy as np

import v47_pro_five as V
import v52_5_strength_shape as strength
import v52_score_shape as shape

ARM = "K_xg_totals_v1"
FROM_DAY = "2026-12-18"
XG_WEIGHT = .25
TOTAL_WEIGHT = .50
MIN_BOOKS = 4
ERRORS = (TypeError, KeyError, ValueError, AttributeError, OSError, OverflowError, IndexError)
GOALS = shape.H + shape.A
BANDS = (GOALS < 2, (GOALS >= 2) & (GOALS < 5), GOALS >= 5)


def _fair_under(prices, line):
    a, b = (float(prices[f"{side} {line}"]) for side in ("Under", "Over"))
    if not (math.isfinite(a) and math.isfinite(b) and min(a, b) > 1 and 1 <= 1/a + 1/b <= 1.20):
        raise ValueError("invalid_prices")
    return V.devig_power({"under": 1/a, "over": 1/b})["under"]


def totals(root, fixture, cutoff, support=None):
    """Require both lines in the same latest capture from each distinct book.

    ``support``: only the lists accepted by the official input rule (``v63_inputs.gather``)."""
    fid = str(fixture["fixture_id"])
    ko = V.utc(fixture["kickoff_utc"])
    cutoff = V.utc(cutoff)
    if not fid.isascii() or not fid.isdecimal() or fixture.get("provider") != "API-Football" or ko <= cutoff:
        return None
    captures = defaultdict(list)
    for seen, digest, books in support["captures"] if support is not None else ():
        for book, markets in books.items():
            if "over_under" in markets:
                captures[book.strip().casefold()].append((seen, digest, markets["over_under"]))
    for path in sorted((Path(root)/V.OUT_NAME/"odds"/fid).glob("*.json")) if support is None else ():
        try:
            snap = json.loads(path.read_text(encoding="utf-8"))
            seen = V.utc(snap["observed_at_utc"])
            if not cutoff - V.MAX_QUOTE_AGE <= seen <= cutoff or str(snap["fixture_id"]) != fid:
                continue
            digest = snap.pop("record_sha256")
            if V.digest(snap) != digest:
                continue
            # The totals share the containing response with the fixture's score quotes.
            anchors = snap["correct_score_market_quotes"]
            if not anchors or not all(str(r["fixture_id"]) == fid and r["provider"] == "API-Football"
                                      and V.utc(r["kickoff_utc"]) == ko
                                      and V.utc(r["observed_at_utc"]) == seen for r in anchors):
                continue
            for book, markets in snap["other_markets"].items():
                name = book.strip().casefold()
                if name and isinstance(markets, dict):
                    captures[name].append((seen, digest, markets.get("over_under")))
        except ERRORS:
            continue
    books = {}
    for name, quotes in captures.items():
        seen = max(row[0] for row in quotes)
        latest = [q for q in quotes if q[0] == seen]
        if len({q[1] for q in latest}) != 1:
            continue
        _, digest, entry = latest[0]
        try:
            if not cutoff - V.MAX_QUOTE_AGE <= V.utc(entry["update_utc"]) <= seen:
                continue
            lo, hi = (_fair_under(entry["prices"], line) for line in ("1.5", "4.5"))
            if 0 < lo < hi < 1:
                books[name] = (lo, hi, digest)
        except ERRORS:
            continue
    if len(books) < MIN_BOOKS:
        return None
    return {"under_1_5": median(v[0] for v in books.values()),
            "under_4_5": median(v[1] for v in books.values()),
            "books": len(books), "capture_sha256": sorted({v[2] for v in books.values()})}


def _relative_xg(evidence):
    if "xg_provider" in evidence.get("sources_with_weight", []):
        return None  # Do not count it twice if the base activates it later.
    try:
        wdw = evidence["win_draw_win"]
        xg, history = (np.array([wdw[k][side] for side in ("home", "draw", "away")], dtype=float)
                       for k in ("xg_provider", "history"))
        if any(not np.all(p > 0) or abs(float(p.sum()) - 1.) > .0002 for p in (xg, history)):
            return None
        return np.clip(xg / history, .5, 2.).tolist()
    except ERRORS:
        return None


def inputs(root, fixture, cutoff, evidence, support=None):
    return {"fixture_id": str(fixture["fixture_id"]), "cutoff_utc": V.utc(cutoff).isoformat(),
            "relative_xg": _relative_xg(evidence), "totals": totals(root, fixture, cutoff, support)}


def available(signal):
    return bool(signal.get("relative_xg") or signal.get("totals"))


def adjust(raw, signal):
    """Pool goal-band masses while preserving relative scores inside each band.
    Then adjust the three outcomes using a bounded fraction of the xG shift.
    Keep overflow cells intact, never interpreting 10+ as an exact score.
    """
    q = shape.grid(raw)
    out = q.copy()
    target = signal.get("totals")
    if target:
        lo, hi = target["under_1_5"], target["under_4_5"]
        if target["books"] < MIN_BOOKS or not 0 < lo < hi < 1:
            raise ValueError("invalid_total_probabilities")
        tail = float(q[~shape.EXACT].sum())
        mass = (lo, hi-lo, 1.-hi-tail)
        masks = [band & shape.EXACT for band in BANDS]
        if min(mass) > 0 and all(q[m].sum() > 0 for m in masks):
            for mask, value in zip(masks, mass):
                out[mask] *= 1. + TOTAL_WEIGHT * (value / q[mask].sum() - 1.)
    if signal.get("relative_xg") is not None:
        xg = np.array(signal["relative_xg"], dtype=float)
        if xg.shape != (3,) or not np.all((.5 <= xg) & (xg <= 2.)):
            raise ValueError("invalid_relative_xg")
        for mask, ratio in zip(shape.OUTCOMES, xg):
            out[mask & shape.EXACT] *= ratio ** XG_WEIGHT
        if out[shape.EXACT].sum() > 0:
            out[shape.EXACT] *= q[shape.EXACT].sum() / out[shape.EXACT].sum()
    return shape.grid(out)


def verified_as_of(rec, row, finals, cutoff):
    """Require a real receipt of both finals, including any later correction."""
    try:
        if (row["status"] != "verified" or rec["record_sha256"] != row["record_sha256"]
                or not rec["prospective"] or not rec["official"] or not rec["official_frozen"]
                or len(rec["fixtures"]) != 2):
            return False
        for leg in rec["fixtures"]:
            result = finals[("API-Football", str(leg["fixture_id"]))]
            if not V.utc(result["kickoff_utc"]) < V.utc(result["verified_at_utc"]) <= cutoff:
                return False
            if result.get("corrected_at_utc") and V.utc(result["corrected_at_utc"]) > cutoff:
                return False
        return True
    except ERRORS:
        return False


def source_grid(record):
    """Full-strength research adjustments always start on the pre-adjustment grid."""
    trace = record.get("v58")
    return trace["base_grid"] if trace else record["v52_grid"]


def frozen_signal(record):
    """V58 nests the receipt to keep old readers from adjusting its published grid again."""
    trace = record.get("v58")
    if not trace:
        return record.get("xg_totals")
    if record.get("xg_totals") or trace.get("engine") != "V58":
        raise ValueError("ambiguous_goal_snapshot")
    if V.utc(trace["cutoff_utc"]) != V.utc(record["cutoff_utc"]):
        raise ValueError("goal_cutoff_mismatch")
    frozen = trace.get("xg_totals")
    if trace["adjusted"] is not bool(frozen):
        raise ValueError("missing_or_unexpected_goal_snapshot")
    return frozen


def pair(root, legs, cutoff):
    """Freeze five predictions on the official two fixtures at one shared cutoff."""
    cutoff = V.utc(cutoff)
    if len(legs) != 2 or len({str(f["fixture_id"]) for f in legs}) != 2:
        return None
    if any(f.get("provider") != "API-Football" or V.utc(f["kickoff_utc"]) <= cutoff for f in legs):
        return None
    signals = [inputs(root, f, cutoff, f["v51_evidence"]) for f in legs]
    if not any(available(s) for s in signals):
        return None
    grids = [adjust(source_grid(f), s) for f, s in zip(legs, signals)]
    choice = strength.exact_five(*grids)
    if choice is None:
        return None
    lines, prob = choice
    if not 0 < prob <= 1 or any(grids[0][x]*grids[1][y] <= 0 for x, y in lines):
        return None
    return {"status": "study_only", "research_only": True, "promotion_allowed": False,
            "inputs": signals, "estimated_coverage": float(prob), "challenger_coverage": float(prob),
            "five": [[f"{a}-{b}", f"{c}-{d}"] for (a,b),(c,d) in lines]}


def freeze_game(root, body, cutoff, support=None):
    signal = inputs(root, body["fixture"], cutoff, body["evidence"], support)
    if not available(signal):
        return None
    q = adjust(body["v52_grid"], signal)
    return {"method": ARM, "research_only": True, "inputs": signal,
            "grid_sha256": V.digest(q.round(10).tolist())}


def game_scores(samples, *, replay_root=None):
    """Grade only frozen inputs live. Explicit development replay uses archived quotes."""
    import v52_double_calibration as double
    stats = {"eligible": 0, "with_xg": 0, "with_totals": 0, "matched": 0, "invalid": 0}
    scores = []
    for (day, q, y), rec, _ in samples:
        if replay_root is None and day < FROM_DAY:
            continue
        try:
            if double.exclusion(rec):
                continue
            stats["eligible"] += 1
            if replay_root is None:
                frozen = frozen_signal(rec)
                if not frozen:
                    continue
                s = frozen["inputs"]
                if (frozen["method"] != ARM or s["fixture_id"] != str(rec["fixture"]["fixture_id"])
                        or V.utc(s["cutoff_utc"]) != V.utc(rec["cutoff_utc"])):
                    raise ValueError("source_identity")
            else:
                s = inputs(replay_root, rec["fixture"], rec["cutoff_utc"], rec["evidence"])
            if not available(s):
                continue
            p = adjust(source_grid(rec), s)
            if replay_root is None and V.digest(p.round(10).tolist()) != frozen["grid_sha256"]:
                raise ValueError("source_replay_mismatch")
            published = rec["v52_prediction"]["top_scores"][0]["score"]
            stats["with_xg"] += int(bool(s["relative_xg"]))
            stats["with_totals"] += int(bool(s["totals"]))
            scores.append((q, p, y, published))
        except ERRORS:
            stats["invalid"] += 1
    stats["matched"] = len(scores)
    if scores:
        for idx, name in enumerate(("v52", ARM)):
            rows = [(r[idx], r[2]) for r in scores]
            # Match the score ordering in v51_full_evidence._prediction.
            if idx == 0:
                hits = sum(top == f"{h}-{a}" for _, _, (h,a), top in scores)
            else:
                hits = sum((h,a) == max((g[x,z], (x,z)) for x in range(11)
                                       for z in range(11))[1] for g,(h,a) in rows)
            stats[name] = {
                "log_loss": float(np.mean([-math.log(max(float(g[y]), 1e-12)) for g,y in rows])),
                "brier": float(np.mean([1. + np.sum(g*g) - 2*g[y] for g,y in rows])),
                "top_score_hits": hits}
    return stats


def report(graded, finals, cutoff, pairs):
    from datetime import timedelta
    day = (cutoff.astimezone(V.SYDNEY).date() + timedelta(days=1)).isoformat()
    samples = shape.training_rows(graded, finals, day, cutoff, V.utc, with_source=True)
    return {"method": ARM, "research_only": True, "promotion_allowed": False, "from_day": FROM_DAY,
            "eligible_games": game_scores(samples),
            "official_pair_comparison": strength.paired_results(pairs, required_status="study_only")}
