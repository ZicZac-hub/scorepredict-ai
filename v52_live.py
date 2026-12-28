"""V58 uses the existing V52 storage schema and its calibrated base distribution.
For new forecasts the V58 half-strength goal adjustment below feeds the game,
outcome, market, single and pair predictions. The original V52 description follows.

Owner, 13 Dec 2026 (Sydney): "Merge and make it live and make V52 predict onwards
from now." V52 makes every prediction the website shows from:

* **every game** whose own lock (kickoff - 60 minutes) is at or after
  ``START_UTC`` (the deployment instant), including the rest of 13 Dec (Sydney);
* **the one-game pick and the exact five / ten double** from Sydney day
  ``FROM_DAY`` (14 Dec 2026). 13 Dec's double and one-game pick were already
  locked by V51 before V52 existed and stay exactly as they were.

How a V52 prediction is made
============================

1. **Evidence and V51's grid, unchanged.** The same leg model V51 runs
   (``v51_full_evidence.leg_model``): bookmaker scores pooled with team history,
   home/away form, Elo, head-to-head, similar-strength opponents, rest and the
   other sources, with V51's fitted weights in force at the cutoff. V52 collects
   no evidence of its own: V51's collector runs just before it in the same loop.
2. **The V52 layer** (``v52_model``): V51's grid pooled log-linearly with a
   Dixon-Coles grid fitted to the bookmaker scores, weight fitted on settled
   games before the cutoff (``v52_research``, ``data/v47_pro_five/v52/weights_history``)
   and used only when it lowered the log loss of unseen earlier days.
   Since 19 Dec 2026 (V54, owner's decision) the layer also pools a goals model fitted to
   every over / under line, win / draw / win and both-teams-to-score (``v54_goals``), while
   that term improves held-out days; a game without those prices uses the layer without it.
3. **Low- and high-goal engines** stored with every prediction: 0-0, 1-0, 0-1,
   1-1, failing to score, under 0.5/1.5/2.5, clean sheets, 2-0 to 3-2, four or
   more goals and the folded 10+ tail, all from the same normalised grid.
4. **Five lines:** arm E, the five most likely joint lines of the V52 grids
   (the maximum-probability selection is optimal when the grids are right).
   Arms A-G (V51 maximum probability, V13-style diversified, balanced
   marginal, uncertainty-adjusted, Bayesian model average, scenario-robust)
   are frozen next to it in every record and graded prospectively; none
   replaces E without a validated advantage (``v52_research``).
5. **Lock, pair rule, grace, missed locks, settlement:** V51's, unchanged
   (one shared cutoff 60 minutes before the pair's first kickoff, write-once,
   hashed; ``v51_settle`` rules). The machinery is V51's own code, loaded as a
   separate module copy whose folders, version, model and record fields are
   V52's (``_engine``), so V51 keeps running untouched beside it as a shadow.

Records: ``data/v47_pro_five/v52_sets``, ``v52_world_sets`` (comparison),
``v52_single_sets``, ``v52_game_sets/<day>/<fixture>.json``, ``v52_game_missed``,
``v52_outcomes``; previews and status in ``data/v47_pro_five/v52/``.
Switch off with the repository variable ``V52_ENABLED=false``.
"""
import argparse
from datetime import datetime, timedelta, timezone
import importlib.util
import json
import os
from pathlib import Path
import sys
import types

import numpy as np

import v47_pro_five as V
import v51_full_evidence as F51
import v51_model as M
import v51_sources as S
import v52_model as L
import v54_goals
import v52_xg_totals as XT
import v52_research as R52
import website_routing

VERSION = "v52-calibrated-ensemble-v1"
FROM_DAY = website_routing.V52_FROM_DAY          # Sydney day of the first V52 double and one-game pick
START_UTC = website_routing.V52_START_UTC        # every game locking at or after this instant is V52's
# (Both are read from website_routing at run time, so the website, the archive and the live
# job always agree; the two names above are for readers.)


def from_day():
    return website_routing.V52_FROM_DAY


def start_utc():
    return V.utc(website_routing.V52_START_UTC)
SUB = "v52"
SET_DIR = "v52_sets"
WORLD_DIR = "v52_world_sets"
GAME_DIR = "v52_game_sets"
SINGLE_DIR = "v52_single_sets"
OUTCOME_DIR = "v52_outcomes"
GAME_MISSED_DIR = "v52_game_missed"
PREVIEW_FILE = "games_preview.json"
MODE = "v52_calibrated_five_plus_ten"
PRODUCTION_DECISION = ("owner, 13 Dec 2026 (Sydney): merge V52 and make it live; V52 predicts every game "
                       "locking from the deployment on, and the double and one-game pick from 14 Dec 2026")


def base_dir(root):
    return Path(root) / V.OUT_NAME / SUB


class _Sources:
    """``v51_sources`` with V52's own folder for decisions, previews and status.
    Evidence, caches and V51's weights are read through the real module."""

    def __getattr__(self, name):
        return getattr(S, name)

    @staticmethod
    def base(root):
        return base_dir(root)


def _load_engine():
    """A separate copy of V51's live module (its own globals), configured for V52."""
    spec = importlib.util.spec_from_file_location("v52_engine_core", F51.__file__)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["v52_engine_core"] = mod
    spec.loader.exec_module(mod)
    return mod


E = _load_engine()


# --------------------------------------------------------------- V52 leg model

def _needed(params):
    need = set()
    for key, comp in (("w_dc", "dc"), ("w_nb", "nb"), ("w_biv", "biv"), ("w_goals", "goals")):
        if (params or {}).get(key):
            need.add(comp)
    return need


def _goal_lines(root, row, cutoff, support=None):
    """The goal-line grid of one game at this cutoff (V54), or None; it never blocks a pick."""
    try:
        return v54_goals.at_lock(root, row["forecast"]["fixture_id"], cutoff=cutoff,
                                 kickoff=row["forecast"]["kickoff_utc"], **({"support": support} if support else {}))
    except Exception:  # noqa: BLE001
        return None


def layer_at(root, cutoff):
    return R52.load_weights(root, as_of=cutoff)


def leg_model(root, row, cutoff, weights, *, backfilled=False, support=None):
    """V51's leg model with the V52 layer on top (as of ``cutoff``). ``support``: the only win/draw/win,
    totals and both-teams-to-score prices it may read (``v63_inputs``); without it, the 48-hour window."""
    model = F51.leg_model(root, row, cutoff, weights, backfilled=backfilled)
    q51 = np.asarray(model["matrix"], dtype=float)
    layer = layer_at(root, cutoff)
    info = {"version": layer.get("version"), "params": layer.get("params") or {}, "groups": layer.get("groups") or [],
            "file_sha256": layer.get("file_sha256"), "fitted_at_utc": layer.get("fitted_at_utc"),
            "measured": bool(layer.get("measured")), "status": "applied"}
    q52 = plain = q51
    try:
        need = _needed(info["params"])
        lines = _goal_lines(root, row, cutoff, *((support,) if support else ())) if "goals" in need else None
        if "goals" in need:
            info["goal_lines"] = ({"used": True, **{k: v for k, v in lines.items() if k != "grid"}} if lines
                                  else {"used": False, "reason": "no_full_goal_lines_at_the_cutoff"})
            if not lines:            # the layer fitted without that term, not the other with a hole in it
                info["params"] = layer.get("params_without_goal_lines") or {}
                need = _needed(info["params"])
        raw = row.get("v48_probs") or row.get("probs")
        comps = {"dc": q51, "nb": q51, "biv": q51}
        if "dc" in need and raw:
            comps["dc"] = L._norm(L.dc_grid_from_probs(raw))
        if "nb" in need:
            comps["nb"] = L.nb_grid(q51)
        if "biv" in need:
            comps["biv"] = L.biv_grid(q51)
        if lines:
            comps["goals"] = lines["grid"]
        if info["params"]:
            q52 = plain = L.apply(q51, comps, info["params"])
        else:
            info["status"] = "no_layer_in_force"
        if lines:
            plain = L.apply(q51, comps, layer.get("params_without_goal_lines"))
        chk = L.consistency(q52)
        if not chk["valid"]:
            info.update({"status": "grid_check_failed", "problems": chk["problems"]})
            q52 = plain = q51
    except Exception as exc:  # noqa: BLE001  the layer never blocks a pick: V51's grid stands in, recorded
        info.update({"status": "layer_error", "error": type(exc).__name__})
        q52 = plain = q51
    out = dict(model)
    if not backfilled:
        out["_source_context"] = (str(root), V.utc(cutoff).isoformat())
    out.update({"score_neutral": F51.score_neutral_active(cutoff), "matrix": q52, "probs": M.to_probs(q52), "v51_matrix": q51,
                "matrix_without_goal_lines": plain, "v52_layer": info})
    if V.utc(cutoff) >= V.utc(website_routing.V58_START_UTC) and not backfilled:
        _apply_v58(root, out, cutoff, support)
    return out


def _apply_v58(root, model, cutoff, support=None):
    """Run the same half-strength goal adjustment as a V58 leg, once.
    Keep the source grid and inputs for independent reconstruction. Late lineup
    evidence can still enter at the daily double lock, never at an earlier cutoff.
    """
    import v56_double as five
    fixture = model["row"]["forecast"]
    raw = _round(model["matrix"])
    trace = {"engine": "V58", "cutoff_utc": V.utc(cutoff).isoformat(),
             "base_grid": raw, "adjusted": False}
    model["v58"] = trace
    try:
        evidence = {"win_draw_win": model["info"].get("win_draw_win") or {},
                    "sources_with_weight": model["used"]}
        snapshot = XT.freeze_game(root, {"fixture": fixture, "v52_grid": raw, "evidence": evidence}, cutoff,
                                  *((support,) if support else ()))
        if not snapshot:
            trace["reason"] = "no_eligible_xg_or_totals"
            return
        q, _ = five.base_grid({"v52_grid": raw, "xg_totals": snapshot})
        if not L.consistency(q)["valid"]:
            raise ValueError("invalid_v58_grid")
        trace.update(adjusted=True, xg_totals=snapshot)
        model.update(matrix=q, probs=M.to_probs(q))
    except (OSError, ValueError, TypeError, KeyError, IndexError, ArithmeticError) as exc:
        trace["reason"] = type(exc).__name__



def _round(m):
    return [[round(float(x), 6) for x in r] for r in m]


def _v51_view(model):
    return {"matrix": model["v51_matrix"]}


def data_sources(model):
    """Which provider supplied each piece of this leg's evidence (owner, 13 Dec 2026: API-Football
    is the main source; GOAL API only fills missing line-ups; nothing else enters a V52 pick).

    A provider is named only for data that could be used. Until 26 Dec 2026 injuries named it for any
    answer, also "no feed for this league". ``api_football_share`` is the share of these suppliers, not
    how complete the evidence is: that is ``input_states`` (``v63_evidence``)."""
    ev, info = model.get("evidence") or {}, model.get("info") or {}
    lu = ev.get("lineups") or {}
    out = {"odds": "API-Football",
           "team_history": "API-Football" if ev.get("games") else None,
           "head_to_head": "API-Football" if (ev.get("h2h") or (info.get("head_to_head") or {}).get("meetings_found"))
           else None,
           "injuries": "API-Football" if F51.injury_covered(ev.get("injuries") or {}) else None,
           "players": "API-Football" if (ev.get("players") or {}).get("found") else None,
           "lineups": ({"api_football": "API-Football", "goal_api": "GOAL API (fallback)"}.get(lu.get("source"),
                                                                                             lu.get("source"))
                       if lu.get("found") else None),
           "outside_prediction": "API-Football" if ev.get("prediction") else None,
           "provider_xg": "API-Football" if info.get("xg_provider") else None,
           "results_and_settlement": "API-Football"}
    used = [v for v in out.values() if v]
    out["main_source"] = "API-Football"
    out["api_football_share"] = round(sum(v == "API-Football" for v in used) / len(used), 4) if used else None
    return out


def input_states(root, model, cutoff):
    """Every input of one match: asked, received, covered, usable, weighted. Reporting only."""
    import v59_owner_pair as owner
    import v63_evidence
    f = model["row"]["forecast"]
    try:
        return v63_evidence.states(model, cutoff, asked=owner.asked(root, f["fixture_id"]),
                                   coverage=S.league_coverage(root, F51.v50.league_id(f), cutoff))
    except (*V.BAD, IndexError) as exc:      # a report never blocks a forecast
        return {"error": type(exc).__name__}


def _relabel_leg(leg, model):
    """Record fields: ``v52_*`` = this record's own numbers; ``v51_*`` = V51's numbers for the
    same game, same evidence, same cutoff (kept for the side-by-side comparison)."""
    leg["v52_prediction"] = leg.pop("v51_prediction")
    leg["v52_grid"] = leg.pop("v51_grid")
    leg["v51_prediction"] = F51._prediction(_v51_view(model))
    leg["v51_grid"] = _round(model["v51_matrix"])
    leg["v52_markets"] = L.markets(model["matrix"])
    leg["v52_layer"] = model["v52_layer"]
    if "v58" in model:
        leg.update(prediction_engine="V58", v58=model["v58"])
    leg["data_sources"] = data_sources(model)
    ev = leg.get("v51_evidence")
    if isinstance(ev, dict) and isinstance(ev.get("win_draw_win"), dict):
        ev["win_draw_win"]["v52_final"] = ev["win_draw_win"].get("v51_final")
        ev["win_draw_win"]["v51_final"] = F51._wdw(model["v51_matrix"])


def _lines_json(lines):
    return [[L.label(a), L.label(b)] for a, b in lines]


def _arms(first, second):
    """Every registered five-line arm on the locked pair (frozen, graded prospectively)."""
    qa, qb = np.asarray(first["matrix"]), np.asarray(second["matrix"])
    try:
        arms = L.selection_arms(qa, qb, q51a=np.asarray(first["v51_matrix"]), q51b=np.asarray(second["v51_matrix"]),
                                ens_a=[qa, np.asarray(first["v51_matrix"]), np.asarray(first["market"])],
                                ens_b=[qb, np.asarray(second["v51_matrix"]), np.asarray(second["market"])])
    except Exception as exc:  # noqa: BLE001
        return {"error": type(exc).__name__}
    return {name: {"five": _lines_json(lines), "v52_coverage": round(L.coverage(lines, qa, qb), 6),
                   "concentration": L.concentration(lines)} for name, lines in arms.items()}


_ORIG = {name: getattr(E, name) for name in ("_body", "_single_body", "_game_body", "_compact_evidence", "_preview_entry",
                                             "decide_day")}


def certified_pairs(models, *, require_core=True):
    """Same policy for preview and lock. Keep the original mass outside exact cells."""
    import v52_score_shape as shape
    candidates, rejected = {}, set()
    for model in models:
        forecast = model["row"]["forecast"]
        fid = str(forecast["fixture_id"])
        try:
            q = shape.grid(model["matrix"])
        except (TypeError, ValueError, KeyError):
            rejected.add(fid)
            continue
        if fid in candidates:
            old = candidates[fid]
            if (not np.array_equal(old["matrix"], q)
                    or old.get("core_evidence") != model.get("core_evidence")
                    or any(old["row"]["forecast"].get(k) != forecast.get(k)
                           for k in ("kickoff_utc", "home_team_id", "away_team_id"))):
                rejected.add(fid)
            continue
        probs = {k: v for k, v in M.to_probs(q, floor=0).items() if shape.EXACT[k]}
        candidates[fid] = dict(model, matrix=q, probs=probs)
    valid = [m for fid, m in candidates.items() if fid not in rejected]
    ranked = F51.rank_pairs(valid, require_core=require_core)
    result = []
    for item in ranked:
        _, a, b, lines = item
        if len(lines) < 5:
            continue
        qa, qb = a["matrix"], b["matrix"]
        bound = max(qa[~shape.EXACT].max()*qb.max(), qb[~shape.EXACT].max()*qa.max())
        if lines[4]["joint_probability"] > bound:
            result.append(item)
    if valid and valid[0].get("_official_pool") and valid[0].get("_big_games_first", True):
        major = [r for r in result if all(m["_official_pool"] == "big" for m in r[1:3])]
        if major:
            return major
    return result


FALLBACK_FROM_DAY = "2026-12-16"  # first prospective Sydney day
# The owner's decision of 19 Dec 2026, replacing the big-games-first rule of 11 Dec: the official
# double is the pair with the best estimated five-line chance from every league. Earlier days keep
# the rule they were made under, also when replayed.
EVERY_LEAGUE_FROM_DAY = "2026-12-20"


def selection_pool(day, majors):
    """Name of the rule behind one official double; ``majors``: whether each leg is a big game."""
    if day >= EVERY_LEAGUE_FROM_DAY:
        return "every_league"
    return "big" if all(majors) else "worldwide_fallback"


# Until 20 Dec 2026 the pool was the big games plus the 12 most predictable matches of the first
# fixture list; leagues found by the second one (``v52_coverage``) could not be picked. This many
# of the day's most predictable matches of either list now compete, big games aside.
OFFICIAL_LEGS = 40


class _OfficialPairSlates:
    """Expand only the official double, including its historical as-of lock scans."""

    def __init__(self, source, day=None):
        self.source, self.day = source, day          # ``day``: the only Sydney day asked for
        self.weights = source.weights

    def rows_at(self, at):
        pools = self.source.rows_at(at)
        big = dict(pools["big"])
        for day, rows in pools["world"].items():
            if day >= FALLBACK_FROM_DAY:
                big[day] = list(big.get(day, [])) + [
                    r for r in rows if F51.v50.league_id(r["forecast"]) not in F51.v50.BIG]
        for day in [d for d in big if d >= EVERY_LEAGUE_FROM_DAY and self.day in (None, d)]:
            have = {str(r["forecast"]["fixture_id"]) for r in big[day]}
            big[day] = list(big[day]) + [r for r in self.source.widest_rows_at(at).get(day, [])
                                         if str(r["forecast"]["fixture_id"]) not in have]
        return {**pools, "big": big}

    def model(self, row, at):
        # Keep shared models untouched for the comparison series and singles.
        major = F51.v50.league_id(row["forecast"]) in F51.v50.BIG
        return dict(self.source.model(row, at), _official_pool="big" if major else "world",
                    _big_games_first=V.sydney_day(row["forecast"]["kickoff_utc"]) < EVERY_LEAGUE_FROM_DAY)


def _candidates(root, cutoff, worldwide=None):
    """Allow 2-0/0-2 market modes to compete after the forward-only policy date."""
    pools = F51._candidates(root, cutoff, worldwide,
                            score_neutral=F51.score_neutral_active(cutoff))
    # Schedule the official decision even on days with zero big games.
    for day in pools["world"]:
        if day >= FALLBACK_FROM_DAY:
            pools["big"].setdefault(day, [])
    return pools


def decide_day(root, slates, universe, day, now, observed, minutes, grace, *, publish=True):
    """V51's decision rule unchanged; a double's preview shows V52's top scores per leg (V51's
    preview builder reads the ``v51_prediction`` field, which in a V52 body holds V51's numbers)."""
    official = universe == "big" and day >= FALLBACK_FROM_DAY
    world_single = universe == E.SINGLE_UNIVERSE and website_routing.v58(day)
    view = _OfficialPairSlates(slates, day) if official or world_single else slates
    summary = _ORIG["decide_day"](root, view, universe, day, now, observed, minutes, grace, publish=publish)
    prev = summary.get("preview") if isinstance(summary, dict) else None
    if isinstance(prev, dict) and prev.get("fixtures"):
        import v52_5_strength_shape as strength
        if official:
            prev["selection_pool"] = selection_pool(day, [F51.v50.league_id(f) in F51.v50.BIG
                                                          for f in prev["fixtures"]])
        prev["candidate_policy"] = ("score_neutral" if F51.score_neutral_active(now)
                                    else "legacy_v49")
        prev["v525_primary"] = {
            "status": "not_evaluated_preview",
            "preview_engine": "v52",
            "reason": "chronological_gate_evaluated_at_lock",
            "minimum_training_games": strength.MIN_GAMES,
            "minimum_training_days": strength.MIN_DAYS,
        }
        for f in prev["fixtures"]:
            m = slates._models.get((str(f.get("fixture_id")), now))
            if m is not None and "v51_matrix" in m:
                f["top_scores"] = F51._prediction(m)["top_scores"][:5]
                f["v51_top_scores"] = F51._prediction(_v51_view(m))["top_scores"][:5]
                f["v52_layer"] = {"goal_lines": m["v52_layer"].get("goal_lines")}
    return summary


def _score_shape_shadow(root, day, cutoff, qa, qb):
    """Freeze an additional research challenger only if earlier V52 games pass
    the chronological gate. Do not modify the official five or routing.
    """
    import v52_score_shape as shape
    from datetime import date
    if (date.fromisoformat(day) - date.fromisoformat(from_day())).days < shape.MIN_DAYS:
        return {"status": "insufficient_history", "research_only": True}
    finals = V._results(root)
    graded = E.grade_games(root, cutoff, finals, from_day="0000")
    rows = shape.training_rows(graded, finals, day, cutoff, V.utc)
    ratios, meta = shape.calibrate(rows)
    if ratios is None:
        return meta
    ca, cb = shape.apply(qa, ratios), shape.apply(qb, ratios)
    lines = shape.five_lines(ca, cb)
    return {**meta, "five": _lines_json(lines),
            "v52_coverage": round(L.coverage(lines, qa, qb), 6),
            "challenger_coverage": round(L.coverage(lines, ca, cb), 6),
            "concentration": L.concentration(lines)}


def _strength_shape_shadow(root, day, cutoff, qa, qb):
    """Evaluate strength-conditioned score shape on the same official pair."""
    import v52_5_strength_shape as strength
    import v52_double_calibration as double
    finals = V._results(root)
    graded = E.grade_games(root, cutoff, finals, from_day="0000")
    rows, ratios, meta = double.assess(graded, finals, day, cutoff)
    meta["score_family_audit"] = strength.bias_diagnostics(rows)
    if day >= double.FROM_DAY:
        try:
            study = double.study(rows, qa, qb)
            if study:
                meta["paired_study"] = study
        except Exception as exc:  # a research-only arm cannot interrupt qualification
            meta["paired_study_error"] = type(exc).__name__
    if ratios is None:
        return meta
    ca, cb = strength.apply(qa, ratios), strength.apply(qb, ratios)
    selection = strength.exact_five(ca, cb)
    if selection is None:
        return {**meta, "status": "unresolved_tail"}
    lines, coverage = selection
    return {**meta, "five": _lines_json(lines),
            "v52_coverage": round(L.coverage(lines, qa, qb), 6),
            "challenger_coverage": round(coverage, 6),
            "concentration": L.concentration(lines)}


def _body(root, day, ranked, cutoff, weights, minutes):
    body = _ORIG["_body"](root, day, ranked, cutoff, weights, minutes)
    _, first, second, lines = ranked[0]
    if first.get("_official_pool"):
        pool = body["selection_pool"] = selection_pool(day, [m["_official_pool"] == "big" for m in (first, second)])
        wording = {"worldwide_fallback": "Worldwide fallback when no certified major-league pair qualifies",
                   "every_league": "Every league alike: the certified pair with the best estimated five-line chance"}
        if pool in wording:
            body["rule"] = body["rule"].replace(
                "Big games only (UEFA club competitions and the top five European leagues)", wording[pool])
    for leg, model in zip(body["fixtures"], (first, second)):
        _relabel_leg(leg, model)
    five = [(L.parse(x["score1"]), L.parse(x["score2"])) for x in body["five"]["lines"]]
    qa, qb = np.asarray(first["matrix"]), np.asarray(second["matrix"])
    v51_five = L.lines_top(np.asarray(first["v51_matrix"]), np.asarray(second["v51_matrix"]))
    body["v52"] = {
        "selection_arm": L.PRODUCTION_ARM,
        "selection_arms": _arms(first, second),
        "concentration": L.concentration(five),
        "leg_marginal_coverage": L.leg_marginal_coverage(five, qa, qb),
        "v51_five_same_pair": _lines_json(v51_five),
        "v51_coverage_of_v52_lines": round(L.coverage(five, np.asarray(first["v51_matrix"]),
                                                      np.asarray(second["v51_matrix"])), 6),
        "layer": first["v52_layer"],
        "note": ("Five lines = the five most likely joint scores of the V52 grids (arm E). Concentration on one "
                 "leg score is reported, not capped: capping lowered the hit rate on unseen days (V52 research)."),
    }
    body["v52"]["candidate_policy"] = ("score_neutral" if F51.score_neutral_active(cutoff)
                                        else "legacy_v49")
    body["lock_policy"] = "V51 shared decision cutoff: the pair's first kickoff minus the lock minutes, unchanged"
    return body


def _freeze_pair_body(root, day, ranked, cutoff, weights, minutes):
    """Only actual locks run the expensive research calibration, never previews."""
    body = _body(root, day, ranked, cutoff, weights, minutes)
    _, first, second, _ = ranked[0]
    qa, qb = np.asarray(first["matrix"]), np.asarray(second["matrix"])
    # Paired, pre-kickoff market control. Never substitute for an official line.
    try:
        import v52_5_strength_shape as strength
        control = strength.exact_five(first["market"], second["market"])
        if control:
            lines, coverage = control
            body["v52"]["market_exact_five_v526"] = {
                "five": _lines_json(lines), "research_only": True,
                "estimated_coverage": float(coverage),
                "v52_coverage": float(L.coverage(lines, qa, qb))}
        else:
            body["v52"]["market_control_skip"] = "uncertified_tail"
    except (KeyError, TypeError, ValueError) as exc:
        body["v52"]["market_control_skip"] = type(exc).__name__
    try:
        shadow = _score_shape_shadow(root, day, cutoff, qa, qb)
        body["v52"]["score_shape_research"] = {k: v for k, v in shadow.items() if k != "five"}
        if "five" in shadow:
            body["v52"]["selection_arms"]["H_conditional_score_shape_v1"] = shadow
    except Exception as exc:  # research must never block the official lock
        body["v52"]["score_shape_research"] = {"status": "error", "error": type(exc).__name__,
                                                 "research_only": True}
    try:
        from copy import deepcopy
        import v52_5_strength_shape as strength
        shadow = _strength_shape_shadow(root, day, cutoff, qa, qb)
        study = shadow.pop("paired_study", None)
        if study:
            import v52_double_calibration as double
            body["v52"]["selection_arms"][double.ARM] = study
        body["v52"]["strength_shape_research"] = {k: v for k, v in shadow.items() if k != "five"}
        if "five" in shadow:
            body["v52"]["selection_arms"][strength.NAME] = shadow
        if shadow.get("status") == "shadow_eligible":
            try:
                # Rank the entire eligible snapshot under one fitted ratio
                # set. This is a research comparison, not a new lock policy.
                candidates = [(a["row"]["forecast"]["fixture_id"],
                               b["row"]["forecast"]["fixture_id"],
                               a["matrix"], b["matrix"])
                              for _, a, b, _ in ranked]
                comparison = strength.rank_calibrated_pairs(candidates, shadow["ratios"])
                comparison["official_pair_coverage"] = shadow["challenger_coverage"]
                comparison["official_fixture_ids"] = [str(m["row"]["forecast"]["fixture_id"])
                                                       for m in (first, second)]
                body["v52"]["strength_pair_research"] = comparison
            except Exception as exc:
                body["v52"]["strength_pair_research"] = {"status": "error",
                    "error": type(exc).__name__, "research_only": True}
        primary = strength.primary_lines(qa, qb, shadow, cutoff)
        body["v525_primary"] = {"status": "fallback_v52", "reason": shadow.get("status"),
                               "activation_cutoff_utc": strength.PRIMARY_FROM_UTC,
                               "research_approved": False, "scope": "same_pair_exact_five"}
        if primary is not None:
            # Freeze baseline separately so matched evaluation stays independent.
            staged = deepcopy(body)
            base = staged["five"]
            import v48_daily_pair
            ca, cb = strength.apply(qa, shadow["ratios"]), strength.apply(qb, shadow["ratios"])
            bets = {name: v48_daily_pair._bet(root, staged["fixtures"], group, cutoff)
                    for name, group in v48_daily_pair.split(primary).items()}
            for leg, q in zip(staged["fixtures"], (ca, cb)):
                leg["v525_grid"] = _round(q)
                leg["v525_prediction"] = F51._prediction({"matrix": q})
            staged["five"], staged["ten"] = bets["five"], bets["ten"]
            staged["v525_primary"].update(status="v525_primary", reason="owner_authorised_chronological_gate",
                                        baseline_five=base, selection_arm=strength.NAME)
            staged["v52"]["selection_arm"] = strength.NAME
            selected = [(L.parse(x["score1"]), L.parse(x["score2"]))
                        for x in staged["five"]["lines"]]
            staged["v52"]["baseline_concentration"] = staged["v52"]["concentration"]
            staged["v52"]["baseline_leg_marginal_coverage"] = staged["v52"]["leg_marginal_coverage"]
            staged["v52"]["concentration"] = L.concentration(selected)
            staged["v52"]["leg_marginal_coverage"] = L.leg_marginal_coverage(selected, ca, cb)
            staged["v52"]["note"] = ("V52.5 strength-conditioned lines on the V52-selected pair; "
                                    "owner-authorised, not independently prospectively approved.")
            certified = strength.exact_five(ca, cb)
            if (not certified or selected != certified[0] or len(set(selected)) != 5
                    or not np.isclose(staged["five"]["estimated_coverage"], certified[1], rtol=1e-10)):
                raise ValueError("invalid_primary_five")
            body = staged
        elif shadow.get("status") == "shadow_eligible":
            body["v525_primary"]["reason"] = "activation_cutoff_or_uncertified_tail"
    except Exception as exc:
        body["v525_primary"] = {"status": "fallback_v52", "reason": "activation_error",
                                "error": type(exc).__name__, "research_approved": False}
        body["v52"]["strength_shape_research"] = {"status": "error", "error": type(exc).__name__,
                                                  "research_only": True}
    try:
        import v52_7_monitor as monitor
        meta = body["v52"]["strength_shape_research"]
        ratios = meta.get("ratios") if meta.get("status") == "shadow_eligible" else None
        if ratios is not None:
            body["v525_primary"]["ratios_sha256"] = V.digest(ratios)
        body["v52"]["v527_comparison"] = monitor.comparison(ranked, cutoff, ratios)
    except Exception as exc:
        body["v52"]["v527_comparison"] = {"research_only":True,"error":type(exc).__name__}
    if isinstance(day, str) and day >= XT.FROM_DAY:
        try:
            alternate = XT.pair(root, body["fixtures"], cutoff)
            if alternate:
                body["v52"]["selection_arms"][XT.ARM] = alternate
        except Exception as exc:  # Source diagnostics cannot block the official lock.
            body["v52"]["xg_totals_error"] = type(exc).__name__
    return body


def _single_body(root, day, res, at, weights, minutes):
    body = _ORIG["_single_body"](root, day, res, at, weights, minutes)
    _, m, _ = res["ranked"][0]
    body["mode"] = "v52_one_game_seven"
    body["v52_grid"] = body.pop("v51_grid")
    body["v51_grid"] = _round(m["v51_matrix"])
    body["v51_seven"] = E._top_list(_round(m["v51_matrix"]))
    body["v52_markets"] = L.markets(m["matrix"])
    body["v52_layer"] = m["v52_layer"]
    body["data_sources"] = data_sources(m)
    if "v58" in m:
        body.update(prediction_engine="V58", v58=m["v58"])
    return body


def _compact_evidence(model):
    out = _ORIG["_compact_evidence"](model)
    wdw = out.get("win_draw_win") or {}
    wdw["v52_final"] = wdw.get("v51_final")
    wdw["v51_final"] = F51._wdw(model["v51_matrix"])
    return out


def _context(model):
    """(data folder, model, cutoff) of a live forecast."""
    root, cutoff = model["_source_context"]
    return Path(root), model, V.utc(cutoff)


def _game_body(model, minutes):
    body = _ORIG["_game_body"](model, minutes)
    body["mode"] = "v52_every_game"
    body["v52_prediction"] = body.pop("v51_prediction")
    body["v52_grid"] = body.pop("v51_grid")
    body["v51_prediction"] = F51._prediction(_v51_view(model), E.SEVEN)
    body["v51_grid"] = _round(model["v51_matrix"])
    body["v52_markets"] = L.markets(model["matrix"])
    body["v52_layer"] = model["v52_layer"]
    body["data_sources"] = data_sources(model)
    if "_source_context" in model:
        body["input_states"] = input_states(*_context(model))
    if "support" in model:                   # made from accepted prices only (``v63_inputs``)
        body["support"] = model["support"]
    elif "v58" in model and "_source_context" in model:
        import v59_owner_pair as owner
        import v63_inputs
        # A day the owner named locks from its own forecasts at midnight, never from this record. A name
        # V65 gave can still be withdrawn, and the automatic rule then needs these inputs.
        if v63_inputs.wanted(body["sydney_date"]) and not (owner.early(body["sydney_date"]) and owner.by(body["sydney_date"]) == "owner"):
            root, _, cutoff = _context(model)
            try:
                body["v63_inputs"] = json.loads(json.dumps(v63_inputs.beside(root, model, cutoff), allow_nan=False))
            except (OSError, *V.BAD, IndexError) as exc:      # V58's own forecast never waits for it
                body["v63_inputs"] = {"version": v63_inputs.VERSION, "ready": False, "reason": type(exc).__name__}
    if "v58" in model:
        # The published grid is already adjusted. A second top-level xg_totals
        # would cause double selection and historical training to apply it twice.
        body.update(prediction_engine="V58", v58=model["v58"])
    elif body["sydney_date"] >= XT.FROM_DAY and "_source_context" in model:
        try:
            root, cutoff = model["_source_context"]
            frozen = XT.freeze_game(root, body, cutoff)
            if frozen:
                body["xg_totals"] = frozen
        except Exception as exc:
            body["xg_totals_error"] = type(exc).__name__
    return body


# --------------------------------------------------------------- identity, registration

def is_production(universe, day):
    return universe == "big" and website_routing.shows(website_routing.V52_BIG, day)


def record_identity(universe, day, version):
    production = is_production(universe, day)
    return {"production": production, "series": website_routing.V52_BIG if universe == "big" else "v52_" + universe,
            "role": "website_daily" if production else ("comparison" if universe == "world" else "challenger"),
            "prediction_version": version, "official_frozen": True, "provisional": False,
            "production_decision": PRODUCTION_DECISION if production else None,
            "research_approved": False,
            "note": "production is the owner's decision; research approval is reported separately (v52/research.json)"}


def _started(row, lead):
    return V.utc(row["forecast"]["kickoff_utc"]) - lead >= start_utc()


class Slates(E.Slates):
    """V51's as-of slates, limited to games whose own lock is at or after V52's start:
    a game already locked (or due to lock) before V52 existed is never V52's."""

    def __init__(self, root, worldwide=None, minutes=None):
        super().__init__(root, worldwide)
        self._lead = timedelta(minutes=minutes or E.lock_minutes())
        self._expanded_at = set()
        self._widest = {}

    def widest_rows_at(self, at):
        """{Sydney day: the ``OFFICIAL_LEGS`` most predictable eligible matches of every league}
        among those whose own lock is not before ``at``. Prices only: evidence is checked later."""
        if at not in self._widest:
            import v52_coverage as coverage
            rows = list(super().all_rows_at(at))
            worldwide = V.worldwide_enabled() if self.worldwide is None else self.worldwide
            if worldwide:
                rows += coverage.rows(self.root, at, {str(r["forecast"]["fixture_id"]) for r in rows})
            days = {}
            for row in {str(r["forecast"]["fixture_id"]): r for r in rows}.values():
                kickoff = V.utc(row["forecast"]["kickoff_utc"])
                if kickoff - at >= self._lead and kickoff - at > V.MIN_LEAD and F51.score_neutral_leg(row):
                    days.setdefault(V.sydney_day(kickoff), []).append(row)
            self._widest[at] = {day: sorted(found, key=lambda r: (-F51._concentration(r), str(r["forecast"]["fixture_id"])))
                                [:OFFICIAL_LEGS] for day, found in days.items()}
        return self._widest[at]

    def rows_at(self, at):
        out = super().rows_at(at)
        return {u: {d: [r for r in rows if _started(r, self._lead)] for d, rows in days.items()}
                for u, days in out.items()}

    def all_rows_at(self, at):
        rows = super().all_rows_at(at)
        worldwide = V.worldwide_enabled() if self.worldwide is None else self.worldwide
        if worldwide and at not in self._expanded_at:
            import v52_coverage as coverage
            # Additional leagues contribute to individual prospective records and, from
            # EVERY_LEAGUE_FROM_DAY, to the official pair (widest_rows_at); never to the single.
            seen = {str(r["forecast"]["fixture_id"]) for r in rows}
            for row in coverage.rows(self.root, at, seen):
                try:
                    if F51.score_neutral_leg(row) and self.model(row, at)["core_evidence"]:
                        rows.append(row)
                except V.BAD:
                    continue
            self._expanded_at.add(at)
        return [r for r in rows if _started(r, self._lead)]


def _open_days(base, universe):
    out = set()
    for path in (base / SUB / E.DECISIONS).glob(f"{universe}_*.json"):
        day = path.stem.split("_", 1)[1]
        if not (base / E._record_dir(universe) / f"{day}.json").exists() and \
                not E._outcome_path(base, universe, day).exists():
            out.add(day)
    return out


def game_summary(graded):
    """Exact score (top pick), seven scores and win/draw/loss on locked, verified V52 games."""
    done = [g for g in graded if g["final"] not in (None, "void")]
    if not done:
        return {"verified": 0}

    def pred(g):
        return g["record"].get("v52_prediction") or g["record"]["v51_prediction"]

    def pick(p):
        return max(("home", p["home_win"]), ("draw", p["draw"]), ("away", p["away_win"]), key=lambda x: x[1])[0]

    def real(s):
        h, a = map(int, s.split("-"))
        return "home" if h > a else "away" if h < a else "draw"
    return {"verified": len(done),
            "exact_top_score_hits": sum(pred(g)["top_scores"][0]["score"] == g["final"] for g in done),
            "seven_score_hits": sum(g["final"] in [x["score"] for x in pred(g)["top_scores"]] for g in done),
            "win_draw_win_correct": sum(pick(pred(g)) == real(g["final"]) for g in done),
            "expected_top_score_hits": round(sum(pred(g)["top_scores"][0]["probability"] for g in done), 2),
            "v51_side_by_side": {
                "exact_top_score_hits": sum(g["record"]["v51_prediction"]["top_scores"][0]["score"] == g["final"]
                                            for g in done),
                "win_draw_win_correct": sum(pick(g["record"]["v51_prediction"]) == real(g["final"]) for g in done)}}


def _big_game(model):
    """Use the same dated eligibility policy for V52 singles, board and doubles."""
    row = model["row"]
    if model.get("score_neutral"):
        return F51.score_neutral_leg(row) and F51.v50.league_id(row["forecast"]) in F51.v50.BIG
    return F51.v50.is_big(row)


def _rank_single(models):
    """Use the worldwide candidate list from the same instant as the daily single."""
    rows = []
    for model in models:
        if not model.get("core_evidence"):
            continue
        if "v58" not in model and not _big_game(model):
            continue
        top = E._top_list(model["matrix"])
        rows.append((sum(item["probability"] for item in top), model, top))
    return sorted(rows, key=lambda item: (-item[0], str(item[1]["row"]["forecast"]["fixture_id"])))


def _preview_entry(model):
    item = _ORIG["_preview_entry"](model)
    if "v58" in model:
        item["prediction_engine"] = "V58"
    return item


def _configure(engine):
    engine.VERSION = VERSION
    engine.SET_DIR, engine.WORLD_DIR = SET_DIR, WORLD_DIR
    engine.GAME_DIR, engine.SINGLE_DIR = GAME_DIR, SINGLE_DIR
    engine.OUTCOME_DIR, engine.GAME_MISSED_DIR = OUTCOME_DIR, GAME_MISSED_DIR
    engine.PREVIEW_FILE = PREVIEW_FILE
    engine.UNIVERSES = {"big": SET_DIR, "world": WORLD_DIR}
    engine.MODE = MODE
    engine.RULE = F51.RULE + " V52: V51's grid with the V52 layer; five most likely joint lines (arm E)."
    engine.REGISTERED_FROM_DAY = FROM_DAY
    engine.WEBSITE_FROM_DAY = FROM_DAY
    engine.S = _Sources()
    engine.MI = types.SimpleNamespace(is_production=is_production, record_identity=record_identity)
    engine.load_weights = F51.load_weights          # V51's evidence weights, as of each cutoff
    engine._big_game = _big_game
    engine.rank_pairs = certified_pairs
    engine.rank_single = _rank_single
    engine.leg_model = leg_model
    engine._candidates = _candidates
    engine._body = _body
    engine._freeze_pair_body = _freeze_pair_body
    engine._single_body = _single_body
    engine._game_body = _game_body
    engine._preview_entry = _preview_entry
    engine._compact_evidence = _compact_evidence
    engine._open_days = _open_days
    engine.decide_day = decide_day
    engine.Slates = Slates
    engine.game_summary = game_summary
    return engine


_configure(E)


# --------------------------------------------------------------- run, grade, status

def freeze(*, root=None, now=None, publish=True, environ=None, worldwide=None):
    """One V52 cycle: previews, every-game locks, the one-game pick and the doubles.
    Evidence comes from V51's collector (run just before in the live loop)."""
    return E.freeze(root=root, now=now, publish=publish, collect_evidence=False, environ=environ, worldwide=worldwide)


def grade_doubles(root, cutoff, finals=None, folder=SET_DIR):
    import v51_settle
    return v51_settle.grade_pair_dir(Path(root), folder, cutoff, finals)


def outcomes(root, universe):
    import v51_settle
    return v51_settle.outcomes(root, universe, folder=OUTCOME_DIR)


def arms_record(root, cutoff, finals=None):
    """Prospective record of every five-line arm on verified V52 doubles (same pairs)."""
    rows, _ = grade_doubles(root, cutoff, finals)
    out = {}
    for row in rows:
        if row["status"] != "verified":
            continue
        rec = S._read(Path(root) / V.OUT_NAME / SET_DIR / f"{row['day']}.json") or {}
        actual = list(row["actual_scores"])
        meta = rec.get("v52") or {}
        arms = dict(meta.get("selection_arms") or {})
        if "market_exact_five_v526" in meta:
            arms["market_exact_five_v526"] = meta["market_exact_five_v526"]
        for name, arm in arms.items():
            if not isinstance(arm, dict) or "five" not in arm:
                continue
            o = out.setdefault(name, {"verified": 0, "five_wins": 0, "expected": 0.0})
            o["verified"] += 1
            o["five_wins"] += actual in arm["five"]
            o["expected"] = round(o["expected"] + float(arm.get("estimated_coverage", arm.get("v52_coverage")) or 0.0), 4)
    return out


def evaluate(root=None, now=None, *, publish=False):
    root = Path(root or V.ROOT)
    cutoff = V.utc(now or datetime.now(timezone.utc))
    finals = V._results(root)
    rows, invalid = grade_doubles(root, cutoff, finals)
    try:
        import v52_failures
        written = v52_failures.write_reports(root, cutoff, rows, publish=publish)
    except Exception as exc:  # noqa: BLE001  an investigation never blocks grading
        written = {"error": type(exc).__name__}
    later = {}
    try:      # Append-only diagnosis of every settled official double, and the shadow pair tests.
        import v53_diagnostics
        import v53_slate
        later["revisions_written"] = v53_diagnostics.update(root, rows, finals, cutoff, publish=publish)
        later["diagnosis"] = v53_diagnostics.summary(root)
        later["shadow"] = v53_slate.grade(root, finals, cutoff, rows)
    except Exception as exc:  # noqa: BLE001  research never blocks settlement
        later["error"] = type(exc).__name__
    import v52_5_strength_shape as strength
    import v52_double_calibration as double
    observations, studies, source_pairs = [], [], []
    for row in rows:
        if row["status"] != "verified":
            continue
        rec = S._read(root / V.OUT_NAME / SET_DIR / f"{row['day']}.json") or {}
        arm = ((rec.get("v52") or {}).get("selection_arms") or {}).get(strength.NAME)
        baseline = row["five"]
        original = (rec.get("v525_primary") or {}).get("baseline_five")
        if original is not None:
            baseline = {"estimated_coverage": original["estimated_coverage"],
                        "hit": list(row["actual_scores"]) in
                        [[x["score1"], x["score2"]] for x in original["lines"]]}
        observations.append((row["day"], row["actual_scores"], baseline, arm))
        if row["day"] >= double.FROM_DAY:
            study = ((rec.get("v52") or {}).get("selection_arms") or {}).get(double.ARM)
            studies.append((row["day"], row["actual_scores"], baseline, study))
        if row["day"] >= XT.FROM_DAY and XT.verified_as_of(rec, row, finals, cutoff):
            source = ((rec.get("v52") or {}).get("selection_arms") or {}).get(XT.ARM)
            source_pairs.append((row["day"], row["actual_scores"], row["five"], source))
    paired = strength.paired_results(observations)
    study_pairs = strength.paired_results(studies, required_status="study_only")
    world, _ = grade_doubles(root, cutoff, finals, WORLD_DIR)
    singles = E.grade_singles(root, cutoff, finals)

    def tally(rs, bet):
        done = [r for r in rs if r["status"] == "verified"]
        return {"verified": len(done), "wins": sum(bool(r[bet]["hit"]) for r in done),
                "pending": sum(r["status"] == "pending" for r in rs), "void": sum(r["status"] == "void" for r in rs),
                "eliminated_early": sum(bool((r.get("early_elimination") or {}).get(bet)) for r in rs
                                        if r["status"] == "pending"),
                "expected_wins": round(sum(r[bet]["estimated_coverage"] for r in done), 3)}
    graded = E.grade_games(root, cutoff, finals, from_day="0000")
    try:
        import v52_7_monitor as monitor
        readiness = monitor.monitor(root, graded, finals, cutoff, GAME_DIR)
    except Exception as exc:
        readiness = {"error":type(exc).__name__, "as_of":cutoff.isoformat()}
    try:
        source_report = XT.report(graded, finals, cutoff, source_pairs)
    except Exception as exc:
        source_report = {"research_only": True, "error": type(exc).__name__}
    try:
        records = ((row, S._read(root / V.OUT_NAME / SET_DIR / f"{row['day']}.json")) for row in rows)
        selection_results = monitor.selection_results(root, records, finals, cutoff)
    except Exception as exc:  # Optional comparisons cannot block official settlement.
        selection_results = {"research_only": True, "promotion_allowed": False, "error": type(exc).__name__}
    official = []
    for row in sorted(rows,key=lambda x:x["day"],reverse=True)[:7]:
        try:
            rec = S._read(root / V.OUT_NAME / SET_DIR / f"{row['day']}.json")
            item = monitor.public_record(rec,row)
            if item:
                official.append(item)
        except Exception:
            # A malformed or changed lock cannot be published as authoritative.
            continue
    return {"official_five":official, "v527_readiness":readiness, "version": VERSION, "from_day": from_day(), "start_utc": website_routing.V52_START_UTC,
            "five": tally(rows, "five"), "ten": tally(rows, "ten"), "invalid_records": invalid,
            "worldwide": {"five": tally(world, "five"), "ten": tally(world, "ten")},
            "single": {k: singles[k] for k in ("verified", "hits", "expected_hits_from_model")},
            "games": game_summary(graded),
            "selection_arms": arms_record(root, cutoff, finals), "xg_totals": source_report,
            "v527_pair_results": selection_results,
            "v525_strength_paired": paired, "double_eligible_paired": study_pairs,
            "outcomes": {d: r.get("status") for d, r in outcomes(root, "big").items()},
            "failure_reports_written": written,
            "v53": later,
            "model_identity": {"production_series": website_routing.V52_BIG, "production_from_day": from_day(),
                               "production_decision": PRODUCTION_DECISION, "research_approved": False,
                               "research": "data/v47_pro_five/v52/REPORT.md"}}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-publish", action="store_true")
    args = ap.parse_args()
    if str(os.environ.get("V52_ENABLED", "")).lower() == "false":
        print(json.dumps({"status": "disabled"}))
        return
    status = {"version": VERSION}
    try:
        status["scan"] = freeze(publish=not args.no_publish)
    except Exception as exc:  # noqa: BLE001  never break the live loop
        status["scan"] = {"error": type(exc).__name__, "detail": str(exc)[:300]}
    try:
        status["record"] = evaluate(publish=not args.no_publish)
    except Exception as exc:  # noqa: BLE001
        status["record"] = {"error": type(exc).__name__, "detail": str(exc)[:300]}
    path = base_dir(V.ROOT) / "status.json"
    errors = {}
    for section in ("scan", "record"):
        if status[section].get("error"):
            errors[section] = status[section]["error"]
            # Carry a successful section with its original timestamps only.
            # No prior payload is used for a new decision or a new settlement.
            previous = (S._read(path) or {}).get(section)
            if isinstance(previous, dict) and not previous.get("error"):
                status[section] = previous
    scan, record = status["scan"], status["record"]
    for label, sub in (("game_locks", scan.get("games")), ("qualification", record.get("v527_readiness"))):
        if isinstance(sub, dict) and sub.get("error"):
            errors[label] = sub["error"]
    status["cycle"] = {"checked_at_utc": datetime.now(timezone.utc).isoformat(),
                       "state": "delayed" if errors else "ok", "errors": errors}
    if not args.no_publish:
        S._write(path, json.loads(json.dumps(status, default=str)))
    gate = (record.get("v527_readiness") or {}).get("next_day_as_of_now") or {}
    print(json.dumps({"cycle": status["cycle"], "official": record.get("five"),
                      "target": gate.get("target_sydney_day"), "eligible": gate.get("training_games"),
                      "validation": gate.get("validation_games"), "blockers": gate.get("blockers"),
                      "picks": {k: v.get("status") for k, v in (scan.get("days") or {}).items()}},
                     default=str))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
