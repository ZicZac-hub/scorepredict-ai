"""Automatic failure investigation for settled V51 picks (write-once, never touches the pick).

For every verified V51 double (big games and worldwide) whose Bet 1 lost, and
every verified one-game pick that lost, one report is written once to
``data/v47_pro_five/v51_failures/<universe>/<day>.json``:

* where each real score ranked in its game (V51 grid and the market grid) and its chance;
* where the real combination ranked among all joint lines, its chance, and the
  chance of the fifth and tenth lines (how far it was from Bet 1 and Bet 2);
* which step lost it: a leg's score outside its own top five (score ranking),
  both inside but the combination below the fifth line (combination ranking),
  or a score under 3% (the randomness of exact scores);
* goals scored above or below the expected goals for each side (attack or
  defence under- or over-estimated);
* how that scoreline has been calibrated on settled games (observed against
  expected, from ``v51/score_calibration.json`` when the research job wrote it);
* the evidence missing at the lock, and red cards, penalties and own goals;
* whether another model (Dixon-Coles, negative binomial, bivariate Poisson,
  the market alone) would have put the real combination in the five lines.
"""
import json
from pathlib import Path

import numpy as np

import v47_pro_five as V
import v51_model as M
import v51_score_research as SR
import v51_sources as S

FAIL_DIR = "v51_failures"
UNLIKELY = 0.03


def _grid(x):
    return np.array(x, dtype=float) if x is not None else None


def _calibration(root):
    rec = S._read(S.base(root) / "score_calibration.json") or {}
    return {row["score"]: row for row in rec.get("scorelines") or []}


def _alt_grids(market):
    out = {"market alone": market}
    try:
        out["Dixon-Coles"] = SR.M.dc_matrix(*SR.M.expected_goals(market))
        out["negative binomial"] = SR._nb_dc(market, 12.0)
        out["bivariate Poisson"] = SR.fit_bivariate(market)
    except Exception:  # noqa: BLE001
        pass
    return out


def _in_top5(m1, m2, a1, a2):
    rank, _ = SR.joint_rank(m1, m2, a1, a2)
    return rank <= 5, rank


def leg_report(root, leg, score, cutoff, calib):
    h, a = map(int, score.split("-"))
    cell = (min(h, M.G - 1), min(a, M.G - 1))
    grid, market = _grid(leg.get("v51_grid")), _grid(leg.get("market_grid"))
    out = {"match": f"{leg['home_team']} v {leg['away_team']}", "fixture_id": str(leg["fixture_id"]),
           "competition": leg.get("competition"), "actual": score}
    if grid is not None:
        rank, p = SR.leg_rank(grid, cell)
        out.update({"v51_rank": rank, "v51_probability": round(p, 6)})
        eh, ea = M.expected_goals(grid)
        out["expected_goals"] = [round(eh, 2), round(ea, 2)]
        out["goal_error"] = [round(h - eh, 2), round(a - ea, 2)]
        out["top_five"] = [f"{c[0]}-{c[1]}" for c, _ in SR._cells(grid, 5)]
    if market is not None:
        rank, p = SR.leg_rank(market, cell)
        out.update({"market_rank": rank, "market_probability": round(p, 6)})
    key = f"{cell[0]}-{cell[1]}" if cell[0] < 5 and cell[1] < 5 else "other"
    if key in calib:
        c = calib[key]
        out["scoreline_history"] = {"settled_games_expected": c["expected"], "observed": c["observed"],
                                    "ratio": c["ratio"], "z": c["z"]}
    ev = leg.get("v51_evidence") or {}
    out["evidence_missing_at_lock"] = ((ev.get("evidence_quality") or {}).get("missing")) or []
    events = (S.latest_part(root, leg["fixture_id"], "events", cutoff) or {}).get("events") or []
    out["red_cards"] = sum(1 for e in events if e.get("type") == "Card" and "Red" in str(e.get("detail")))
    out["penalties"] = sum(1 for e in events if e.get("type") == "Goal" and "Penalty" in str(e.get("detail")))
    out["own_goals"] = sum(1 for e in events if e.get("type") == "Goal" and "Own" in str(e.get("detail")))
    out["events_checked"] = bool(events)
    return out


def double_report(root, rec, row, cutoff, calib):
    legs = [leg_report(root, leg, s, cutoff, calib) for leg, s in zip(rec["fixtures"], row["actual_scores"])]
    cells = [tuple(min(int(x), M.G - 1) for x in s.split("-")) for s in row["actual_scores"]]
    g = [_grid(f.get("v51_grid")) for f in rec["fixtures"]]
    mk = [_grid(f.get("market_grid")) for f in rec["fixtures"]]
    out = {"legs": legs, "bet1_hit": row["five"]["hit"], "bet2_hit": row["ten"]["hit"]}
    if all(x is not None for x in g):
        rank, p = SR.joint_rank(g[0], g[1], *cells)
        out["combination"] = {"rank": rank, "probability": round(p, 6),
                              "fifth_line_probability": round(rec["five"]["lines"][4]["joint_probability"], 6),
                              "tenth_line_probability": round(rec["ten"]["lines"][9]["joint_probability"], 6),
                              "bet1_coverage": rec["five"]["estimated_coverage"],
                              "bet2_coverage": rec["ten"]["estimated_coverage"]}
    reasons = []
    if any(l.get("v51_probability") is not None and l["v51_probability"] < UNLIKELY for l in legs):
        reasons.append("unlikely_score: a real score had under 3% (randomness of exact scores)")
    out_of_top = [l["match"] for l in legs if l.get("v51_rank", 0) > 5]
    if out_of_top:
        reasons.append("score_ranking: real score outside its game's top five in " + ", ".join(out_of_top))
    elif not row["five"]["hit"]:
        reasons.append("combination_ranking: both real scores were in their games' top five, the combination "
                       f"ranked {out.get('combination', {}).get('rank')}")
    for l in legs:
        err = l.get("goal_error") or [0, 0]
        if err[0] >= 1.5:
            reasons.append(f"home_attack_underestimated: {l['match']} home scored {err[0]:+.1f} over expected")
        if err[1] >= 1.5:
            reasons.append(f"away_attack_underestimated: {l['match']} away scored {err[1]:+.1f} over expected")
        if err[0] <= -1.2 and err[1] <= -0.8:
            reasons.append(f"goals_overestimated: {l['match']} fewer goals than expected")
        hist = l.get("scoreline_history") or {}
        if (hist.get("z") or 0) >= 2:
            reasons.append(f"scoreline_under_predicted_historically: {l['actual']} (observed/expected "
                           f"{hist.get('ratio')})")
        if l.get("red_cards") or l.get("penalties") or l.get("own_goals"):
            reasons.append(f"match_events: {l['match']} red cards {l['red_cards']}, penalties {l['penalties']}, "
                           f"own goals {l['own_goals']}")
        if l.get("evidence_missing_at_lock"):
            reasons.append(f"evidence_missing: {l['match']}: " + ", ".join(l["evidence_missing_at_lock"]))
    out["reasons"] = reasons
    if all(x is not None for x in mk):
        alt = {}
        a1, a2 = _alt_grids(mk[0]), _alt_grids(mk[1])
        for name in a1:
            if name in a2:
                hit, rank = _in_top5(a1[name], a2[name], *cells)
                alt[name] = {"would_have_hit_bet1": hit, "combination_rank": rank}
        out["other_models_same_pair"] = alt
    return out


def write_reports(root, cutoff, rows_by_universe, *, publish=True):
    """Write a report once for every verified, lost V51 double. Returns {universe: [days written]}."""
    import v51_full_evidence as F
    root = Path(root)
    calib = _calibration(root)
    folders = {"big": F.SET_DIR, "world": F.WORLD_DIR}
    written = {}
    for universe, rows in rows_by_universe.items():
        for row in rows:
            if row.get("status") != "verified" or row["five"]["hit"]:
                continue
            path = root / V.OUT_NAME / FAIL_DIR / universe / f"{row['day']}.json"
            if path.exists():
                continue
            rec = S._read(root / V.OUT_NAME / folders[universe] / f"{row['day']}.json") or {}
            if not rec.get("fixtures"):
                continue
            body = {"version": "v51-failure-investigation-1", "universe": universe, "sydney_date": row["day"],
                    "pick_record_sha256": rec.get("record_sha256"), "actual_scores": row["actual_scores"],
                    "written_at_utc": V.utc(cutoff).isoformat(),
                    "note": "Investigation after settlement; the pick itself is unchanged.",
                    **double_report(root, rec, row, cutoff, calib)}
            body = json.loads(json.dumps(body, default=float))
            body["record_sha256"] = V.digest(body)
            if publish and V._once(path, body):
                written.setdefault(universe, []).append(row["day"])
    return written


def reports(root, universe):
    out = {}
    for path in sorted((Path(root) / V.OUT_NAME / FAIL_DIR / universe).glob("*.json")):
        rec = S._read(path)
        if rec:
            out[path.stem] = rec
    return out
