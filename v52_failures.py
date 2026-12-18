"""V52 failure-analysis engine: why each settled, lost exact five double missed.

Every verified double that lost is classified into one or more categories, from
what was frozen before kickoff (the record's own grids, evidence and lines) and
the verified regulation score. Nothing here changes a record, and a known result
never changes a prediction: the categories explain a miss, they do not replay it.

Categories (a miss can have several; ``ordinary_statistical_uncertainty`` is
given when no modelling, data or software category applies):

    score_omitted_from_distribution      no positive probability in the saved grid
    score_in_folded_tail                 no individual probability for 10 or more goals
    score_present_low_probability        positive probability below the top five
    combination_outside_selected_lines   (every miss) the real pair is not on lines 1-5
    both_scores_predicted_joint_omitted  both real scores in their legs' top five, pair not selected
    excessive_score_concentration        4+ lines lean on one leg score that did not happen
    scoring_rate_error                   a side scored 1.5+ goals more or fewer than expected
    defence_underestimated               2+ fewer goals in the game than expected
    attack_overestimated                 a side expected 1.5+ goals scored none
    draw_underestimated                  a draw with the model's draw chance under 25%
    high_scoring_underestimated          4+ goals with the model's 4+ chance under 30%
    lineups_missing_at_lock              no confirmed XI at the cutoff
    injuries_missing_at_lock             no injury list at the cutoff
    provider_xg_missing                  no provider-measured xG in the evidence
    stale_market                         bookmaker prices older than 2 h at the cutoff
    incomplete_evidence                  evidence-completeness label "low" or core evidence missing
    in_game_events                       red card, penalty or own goal (API-Football events)
    settlement_or_identity_error         a leg's result could not be matched (never on verified rows)
    ordinary_statistical_uncertainty     every real score had 3%+ and the pair ranked in the top 25

Reports for V52's own doubles are written once to ``data/v47_pro_five/v52_failures``
(read by the website's "Why it lost").
"""
from datetime import datetime, timezone
import json
from pathlib import Path

import numpy as np

import v47_pro_five as V
import v51_model as M

FAIL_DIR = "v52_failures"
UNLIKELY = 0.03
CATEGORIES = ("score_omitted_from_distribution", "score_in_folded_tail", "score_present_low_probability",
              "combination_outside_selected_lines", "both_scores_predicted_joint_omitted",
              "excessive_score_concentration", "scoring_rate_error", "defence_underestimated",
              "attack_overestimated", "draw_underestimated", "high_scoring_underestimated",
              "lineups_missing_at_lock", "injuries_missing_at_lock", "provider_xg_missing", "stale_market",
              "incomplete_evidence", "in_game_events", "settlement_or_identity_error",
              "ordinary_statistical_uncertainty")
MODELLING = {"score_omitted_from_distribution", "scoring_rate_error", "defence_underestimated",
             "attack_overestimated", "draw_underestimated", "high_scoring_underestimated",
             "excessive_score_concentration"}
DATA = {"lineups_missing_at_lock", "injuries_missing_at_lock", "provider_xg_missing", "stale_market",
        "incomplete_evidence", "settlement_or_identity_error"}


def _grid(leg, keys=("v52_grid", "v51_grid", "market_grid")):
    for k in keys:
        g = leg.get(k)
        if g:
            return np.asarray(g, dtype=float), k
    return None, None


def _cell(score):
    h, a = map(int, score.split("-"))
    return (h, a) if 0 <= h < M.G - 1 and 0 <= a < M.G - 1 else None


def leg_rank(g, cell):
    p = float(g[cell])
    return int((g[:-1, :-1] > p).sum()) + 1, p


def joint_rank(g1, g2, c1, c2):
    joint = np.outer(g1[:-1, :-1].ravel(), g2[:-1, :-1].ravel())
    p = float(g1[c1] * g2[c2])
    return int((joint > p).sum()) + 1, p


def _events(root, fixture_id, cutoff):
    try:
        import v51_sources as S
        ev = (S.latest_part(root, fixture_id, "events", cutoff) or {}).get("events") or []
    except Exception:  # noqa: BLE001
        return None
    return {"red_cards": sum(1 for e in ev if e.get("type") == "Card" and "Red" in str(e.get("detail"))),
            "penalties": sum(1 for e in ev if e.get("type") == "Goal" and "Penalty" in str(e.get("detail"))),
            "own_goals": sum(1 for e in ev if e.get("type") == "Goal" and "Own" in str(e.get("detail"))),
            "checked": bool(ev)}


def analyse(rec, actual_scores, *, root=None, cutoff=None, lines=None):
    """Classify one settled double from its frozen record. ``lines``: the five lines as
    [[s1, s2], ...] (default: the record's own five)."""
    legs_rec = rec.get("fixtures") or []
    if lines is None:
        lines = [[x["score1"], x["score2"]] for x in (rec.get("five") or {}).get("lines") or []]
    lines = [list(x) for x in lines][:5]
    actual = list(actual_scores)
    hit = actual in lines
    cats, legs, grids = set(), [], []
    for i, (leg, score) in enumerate(zip(legs_rec, actual)):
        primary = (rec.get("v525_primary") or {}).get("status") == "v525_primary"
        g, key = _grid(leg, ("v525_grid",)) if primary else _grid(leg)
        grids.append(g)
        out = {"match": f"{leg.get('home_team')} v {leg.get('away_team')}", "actual": score, "grid": key}
        if g is not None:
            c = _cell(score)
            rank, p = leg_rank(g, c) if c is not None else (None, None)
            exact = g[:-1, :-1]
            top = np.argsort(-exact.ravel(), kind="stable")[:5]
            eh, ea = M.expected_goals(g)
            h, a = map(int, score.split("-"))
            home, draw, away = M.outcome(g)
            tot = np.add.outer(np.arange(M.G), np.arange(M.G))
            p4 = float(g[tot >= 4].sum())
            out.update({"rank": rank, "probability": round(p, 6) if p is not None else None,
                        "expected_goals": [round(eh, 2), round(ea, 2)],
                        "goal_error": [round(h - eh, 2), round(a - ea, 2)], "draw_chance": round(draw, 4),
                        "four_plus_chance": round(p4, 4),
                        "top_five": [f"{x // (M.G-1)}-{x % (M.G-1)}" for x in top if exact.flat[x] > 0]})
            if not hit:
                if c is None:
                    cats.add("score_in_folded_tail")
                elif p == 0:
                    cats.add("score_omitted_from_distribution")
                elif rank > 5:
                    cats.add("score_present_low_probability")
                if abs(h - eh) >= 1.5 or abs(a - ea) >= 1.5:
                    cats.add("scoring_rate_error")
                if (h + a) <= (eh + ea) - 2.0:
                    cats.add("defence_underestimated")
                if (eh >= 1.5 and h == 0) or (ea >= 1.5 and a == 0):
                    cats.add("attack_overestimated")
                if h == a and draw < 0.25:
                    cats.add("draw_underestimated")
                if h + a >= 4 and p4 < 0.30:
                    cats.add("high_scoring_underestimated")
        ev = leg.get("v51_evidence") or leg.get("evidence") or {}
        q = ev.get("evidence_quality") or {}
        out["evidence_label"] = q.get("label")
        out["evidence_missing"] = q.get("missing") or []
        lineups = (ev.get("lineups") or {}).get("found") if "lineups" in ev else ev.get("lineups_confirmed")
        injuries = (ev.get("injuries") or {}).get("found") if isinstance(ev.get("injuries"), dict) else None
        out["lineups_at_lock"], out["injuries_at_lock"] = lineups, injuries
        if not hit and ev:
            if lineups is False:
                cats.add("lineups_missing_at_lock")
            if injuries is False:
                cats.add("injuries_missing_at_lock")
            if "provider_xg" in out["evidence_missing"] or (ev.get("xg_provider") is None and "xg_provider" in ev):
                cats.add("provider_xg_missing")
            if q.get("label") == "low" or ev.get("core_evidence") is False:
                cats.add("incomplete_evidence")
        prices, decided = leg.get("prices_observed_utc"), rec.get("decision_cutoff_utc") or rec.get("cutoff_utc")
        try:
            if not hit and prices and decided and V.utc(decided) - V.utc(prices) > _two_hours():
                cats.add("stale_market")
        except V.BAD:
            pass
        if root is not None and leg.get("fixture_id"):
            events = _events(root, str(leg["fixture_id"]), cutoff or datetime.now(timezone.utc))
            out["events"] = events
            if not hit and events and (events["red_cards"] or events["penalties"] or events["own_goals"]):
                cats.add("in_game_events")
        legs.append(out)
    comb = {}
    if len(grids) == 2 and all(leg.get("rank") is not None for leg in legs):
        rank, p = joint_rank(grids[0], grids[1], _cell(actual[0]), _cell(actual[1]))
        comb = {"rank": rank, "probability": round(p, 6)}
    if not hit:
        cats.add("combination_outside_selected_lines")
        if len(legs) == 2 and all(l.get("probability") and l["rank"] <= 5 for l in legs):
            cats.add("both_scores_predicted_joint_omitted")
        counts = {}
        for i in (0, 1):
            for line in lines:
                counts[(i, line[i])] = counts.get((i, line[i]), 0) + 1
        for (i, s), n in counts.items():
            if n >= 4 and i < len(actual) and actual[i] != s:
                cats.add("excessive_score_concentration")
        if not (cats & MODELLING) and not (cats & DATA) and "in_game_events" not in cats and \
                all((l.get("probability") or 0) >= UNLIKELY for l in legs) and comb.get("rank", 99) <= 25:
            cats.add("ordinary_statistical_uncertainty")
    concentration = {}
    for i in (0, 1):
        for line in lines:
            concentration.setdefault(i, {}).setdefault(line[i], 0)
            concentration[i][line[i]] += 1
    return {"hit": hit, "actual": actual, "lines": lines, "categories": [c for c in CATEGORIES if c in cats],
            "legs": legs, "combination": comb,
            "concentration": {("first" if i == 0 else "second"): v for i, v in concentration.items()}}


def _two_hours():
    from datetime import timedelta
    return timedelta(hours=2)


WEBSITE_REASONS = {
    "score_omitted_from_distribution": "zero_score_mass",
    "score_in_folded_tail": "ten_plus",
    "score_present_low_probability": "score_ranking",
    "both_scores_predicted_joint_omitted": "combination_ranking",
    "scoring_rate_error": "home_attack_underestimated",
    "defence_underestimated": "goals_overestimated",
    "in_game_events": "match_events",
    "lineups_missing_at_lock": "evidence_missing",
    "incomplete_evidence": "evidence_missing",
}


def website_reasons(result):
    """The website's short 'Why it lost' kinds (matchday_site._reason_text)."""
    out = []
    if any((l.get("probability") or 1) < UNLIKELY for l in result["legs"]):
        out.append("unlikely_score: a real score had under 3% (randomness of exact scores)")
    for c in result["categories"]:
        kind = WEBSITE_REASONS.get(c)
        if kind == "home_attack_underestimated":
            for l in result["legs"]:
                err = l.get("goal_error") or [0, 0]
                if err[0] >= 1.5:
                    out.append(f"home_attack_underestimated: {l['match']}")
                if err[1] >= 1.5:
                    out.append(f"away_attack_underestimated: {l['match']}")
        elif kind and not any(x.startswith(kind) for x in out):
            out.append(kind)
    return out


def write_reports(root, cutoff, rows, folder="v52_sets", universe="big", *, publish=True):
    """Once per verified, lost V52 double: the analysis, written write-once."""
    root = Path(root)
    written = []
    for row in rows:
        if row.get("status") != "verified" or row["five"]["hit"]:
            continue
        path = root / V.OUT_NAME / FAIL_DIR / universe / f"{row['day']}.json"
        if path.exists():
            continue
        try:
            rec = json.loads((root / V.OUT_NAME / folder / f"{row['day']}.json").read_text())
        except (OSError, ValueError):
            continue
        res = analyse(rec, row["actual_scores"], root=root, cutoff=cutoff)
        body = {"day": row["day"], "version": rec.get("version"), "record_sha256": rec.get("record_sha256"),
                "written_at_utc": V.utc(cutoff).isoformat(), **res, "reasons": website_reasons(res),
                "note": "Explains a miss from what was frozen before kickoff; never changes the prediction."}
        if publish:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(body, indent=1, sort_keys=True, default=str) + "\n")
        written.append(row["day"])
    return written


def reports(root, universe):
    """The original write-once report of each lost double. For official ones, what has been
    learned since (late match events, a corrected score) is laid over the copy returned here;
    the original file and every revision stay as written (``v53_diagnostics``)."""
    out = {}
    for path in sorted((Path(root) / V.OUT_NAME / FAIL_DIR / universe).glob("*.json")):
        try:
            out[path.stem] = json.loads(path.read_text())
        except (OSError, ValueError):
            continue
    if universe == "big":
        import v53_diagnostics
        for day, later in v53_diagnostics.latest(root).items():
            first = out.get(day)
            if first and not later["hit"] and first.get("record_sha256") == later["pick_record_sha256"]:
                out[day] = {**first, "actual": later["actual"], "categories": later["categories"],
                            "reasons": later["reasons"], "combination": later["combination"] or {},
                            "revision": later["revision"], "events_outstanding": later["events_outstanding"]}
    return out
