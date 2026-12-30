"""V51 full-evidence five exact double: every source, measured weights, locked 1 hour before kickoff.

Owner's request (11 Dec 2026): make the exact five double use team history,
head-to-head, form, injuries, line-ups and every other available source, not
just bookmaker odds, with API-Football (paid Pro plan), GOAL API (free plan)
and any other API the app can reach. Tracked side by side with the official
pick; the owner decides later whether it replaces it.

How a V51 pick is made
======================

1. **Same games as the official pick.** Big games only (Champions League,
   Europa League, Conference League and the top five European leagues), V49's
   leg rules (prices from at least four bookmakers, no clear favourite's 2-0).
2. **Evidence** (``v51_sources.py``), collected through the day within a
   request budget: three seasons of each team's games in all competitions,
   the full fixture lists of the leagues around them, head-to-head,
   injuries and suspensions, API-Football's and GOAL API's predictions,
   Sportmonks xG, confirmed line-ups from 90 minutes before kickoff, and fresh
   odds 75 minutes before kickoff.
3. **Probabilities** (``v51_model.py``): V49's market probabilities pooled
   with a team-history model, the home side's home form and the away side's
   away form (v2), every head-to-head meeting, xG and the outside predictions,
   then tilted for missing players and line-up changes. The weight of every
   source comes from ``v51_research.py`` (fitted on settled games, earlier
   days only, every weight pulled towards zero), recorded in
   ``data/v47_pro_five/v51/weights.json``. A source with too few settled games
   has weight 0 until it has them.
4. **The pair:** the two big games of the Sydney day whose five most likely
   joint scorelines have the highest V51 chance. Bet 1 = those five doubles,
   Bet 2 = the ten.
5. **The lock:** ``V51_LOCK_MINUTES`` (default 60) before the pair's first
   kickoff, write-once and hashed, so confirmed line-ups are used when they
   are published by then. Each leg records what evidence it actually had.

Nothing here writes to the official folders. Graded on the 90-minute score
next to the official pick on the same days.

On the website from 12 Dec 2026 (owner, 11 Dec 2026): every game's scores, the
one-game pick and the exact five / ten double shown on the website are V51's.
Every game is predicted until 60 minutes before its kickoff and then locked
write-once (``v51_game_sets``); the one-game pick is the big game whose seven
most likely scores have the highest chance, locked with its game
(``v51_single_sets``). Older locked picks of every version stay untouched.
"""
import argparse
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from itertools import combinations
import json
import os
from pathlib import Path

import v47_pro_five as V
import v48_daily_pair as v48
import v49_dc_challenger as v49
import v50_big_games as v50
import model_identity as MI
import v51_model as M
import v51_sources as S

VERSION = "v51-full-evidence-v6"   # v6: opponent-aware sources (12 Dec 2026), see V51_V6_UPGRADE.md
# v6 (owner's upgrade brief, 12 Dec 2026): two new evidence sources, common opponents and
# similar-strength opponents (``v51_model.common_rates`` / ``similar_rates``). Both start at
# weight 0 and reach the pick only through the unchanged fitting and validation procedure
# (``v51_research.fit_and_test``). Lock, pair rule and five/ten lines unchanged.
# v4 changes no model maths and no weights procedure: it fixes when and with what a pick is
# made. Records made by v3 stay as they were.
# v5 repairs evidence extraction and collection, not the weights procedure: head-to-head
# from every stored list (137 -> 1,202 research games), provider xG (API-Football
# expected_goals) as a new source with weight 0 until it is fitted and validated, GOAL API
# predictions recognised as outside the free plan (no more provider-wide pauses), GOAL day
# lists read to the end, outside advice kept out of the disagreement measure, and an explicit
# model_identity in every record. Records made by v4 stay as they were.
SET_DIR = "v51_sets"
WORLD_DIR = "v51_world_sets"            # same model, every league (tracked separately)
WORLD_LEGS = 12                         # most concentrated priced games per day researched for it
MODE = "v51_full_evidence_five_plus_ten"
REGISTERED_FROM_DAY = "2026-12-12"   # first Sydney day whose games were all unplayed when this was written
# Owner, 11 Dec 2026 (6:40pm Sydney): V51 predicts every game, the one-game pick and the
# exact five/ten double on the website from 12 Dec. Older locked picks stay as they were.
WEBSITE_FROM_DAY = "2026-12-12"
GAME_DIR = "v51_game_sets"           # every game: write-once <day>/<fixture id>.json at its lock
SINGLE_DIR = "v51_single_sets"       # the day's one big game and its seven most likely scores
PREVIEW_FILE = "games_preview.json"  # upcoming games' V51 scores (rewritten only when a chance moves)
SEVEN = 7
DEFAULT_LOCK_MINUTES = 60
# Publication grace: a pick decided at its scheduled cutoff may still be written this long
# after it, using only inputs received by the cutoff. Later than that it is a missed lock.
DEFAULT_GRACE_MINUTES = 10
OUTCOME_DIR = "v51_outcomes"         # write-once <universe>/<day>.json: missed lock or no pick
GAME_MISSED_DIR = "v51_game_missed"  # write-once <day>/<fixture>.json: a game lock not published in time
SINGLE_UNIVERSE = "single"
DECISIONS = "decisions"              # v51/decisions/<universe>_<day>.json: instants already examined
SCAN_STEP = timedelta(minutes=15)    # how finely a long gap is re-scanned for lock instants
ODDS_REFRESH_BEFORE = timedelta(minutes=75)
COLLECT_HORIZON = timedelta(hours=30)
MIN_TEAM_GAMES = 10                  # per team, before the history model is used
MIN_H2H_GAMES = 1                    # every meeting counts (shrunk towards history: five games' worth)
FORM_GAMES = 10                      # home side's last home games / away side's last away games shown
H2H_SHOWN = 10                       # last meetings shown (all of them if fewer)
CALLS_PER_CYCLE = 60                 # API-Football requests per live cycle (the loop runs every ~4 minutes)
DAILY_RESERVE = 80                   # of V51's daily API-Football requests, kept for the pairs' late refreshes
CYCLE_RESERVE = 16                   # of each cycle's requests, kept for them
LATE_WINDOW = timedelta(hours=2)     # before a candidate pair's first kickoff: its legs come first
LIVE_ACCOUNT_SHARE = 0.85            # V51 stops collecting once the API-Football account used this share
OFFICIAL_STATS_REQUESTS = 4          # per cycle, for the four teams of the official preview, before background work
URGENT_CALLS = 24                    # a cycle's requests for the official pair once the account is nearly used up
LIVE_STATS_REQUESTS = 3              # v5: batched match-statistics requests per live cycle (60 games)
RULE = ("Big games only (UEFA club competitions and the top five European leagues), V49 leg rules; "
        "V49 market probabilities pooled with team history, head-to-head, xG and outside predictions, "
        "tilted for injuries and line-up changes, with weights fitted on settled games; "
        "locked one hour before the pair's first kickoff.")


def lock_minutes(environ=None):
    env = os.environ if environ is None else environ
    try:
        value = int(env.get("V51_LOCK_MINUTES") or DEFAULT_LOCK_MINUTES)
    except (TypeError, ValueError):
        value = DEFAULT_LOCK_MINUTES
    return max(25, min(240, value))


def grace_minutes(environ=None):
    env = os.environ if environ is None else environ
    try:
        value = int(env.get("V51_LOCK_GRACE_MINUTES") or DEFAULT_GRACE_MINUTES)
    except (TypeError, ValueError):
        value = DEFAULT_GRACE_MINUTES
    return max(0, min(20, value))


def _weights_candidates(root):
    base = S.base(root)
    out = [S._read(path) for path in sorted((base / "weights_history").glob("*.json"))]
    out.append(S._read(base / "weights.json"))
    return [r for r in out if isinstance(r, dict) and r.get("params") is not None]


def load_weights(root, as_of=None):
    """Weights in force at ``as_of``: the newest fitted at or before it.

    Without ``as_of`` the current file. With it and nothing fitted by then,
    every weight is 0 (the market alone), flagged ``measured`` False.
    """
    if as_of is None:
        rec = S._read(S.base(root) / "weights.json", {}) or {}
    else:
        at = V.utc(as_of)
        dated = [r for r in _weights_candidates(root) if r.get("fitted_at_utc") and V.utc(r["fitted_at_utc"]) <= at]
        rec = max(dated, key=lambda r: r["fitted_at_utc"]) if dated else {}
    params = {p: 0.0 for p in M.PARAMS}
    params.update({k: float(v) for k, v in (rec.get("params") or {}).items() if k in params})
    return {"params": params, "half_life": int(rec.get("half_life") or M.DEFAULT_HALF_LIFE),
            "fitted_through_day": rec.get("fitted_through_day"), "n": rec.get("n", 0),
            "active": rec.get("active") or [], "file_sha256": V.digest(rec) if rec else None,
            "fitted_at_utc": rec.get("fitted_at_utc"), "measured": bool(rec)}


# --------------------------------------------------------------- per-match model

def components(root, market, ev, fixture, cutoff, half_life):
    """Each source's score grid (None when the source has nothing for this match) and a summary."""
    kickoff = V.utc(fixture["kickoff_utc"])
    hid, aid = str(fixture["home_team_id"]), str(fixture["away_team_id"])
    comps = {c: None for c in M.COMPONENTS}
    info = {"history": None, "venue": None, "form": None, "elo": None, "h2h": None, "xg": False,
            "prediction": None, "goal_api": None, "xg_provider": None}
    total = sum(M.expected_goals(market))
    strength = M.fit_strength(ev["games"], kickoff, half_life=half_life)
    rates = M.match_rates(strength, hid, aid) if strength else None
    hn, an = M.team_games(strength, hid), M.team_games(strength, aid)
    # Research the owner can read: home side at home, away side away, and the meetings.
    info["home_side_at_home"] = M.venue_record(ev["games"], hid, "H", kickoff, FORM_GAMES)
    info["away_side_away"] = M.venue_record(ev["games"], aid, "A", kickoff, FORM_GAMES)
    meetings = M.meetings(hid, aid, ev["h2h"], ev["games"])   # v5: every stored list, not only the H2H one
    info["head_to_head"] = M.h2h_summary(meetings, hid, aid, kickoff, H2H_SHOWN)
    if rates and hn >= MIN_TEAM_GAMES and an >= MIN_TEAM_GAMES:
        comps["history"] = M.dc_matrix(*rates)
        info["history"] = {"home_games": hn, "away_games": an, "games_in_model": strength["games"],
                           "expected_goals": [round(rates[0], 3), round(rates[1], 3)],
                           "half_life_days": half_life}
        venue = M.venue_rates(ev["games"], strength, hid, aid, kickoff, half_life=half_life)
        if venue and venue.get("rates"):
            comps["venue"] = M.dc_matrix(*venue["rates"])
            info["venue"] = {"home_games_at_home": venue["home_games_at_home"],
                             "away_games_away": venue["away_games_away"], "ratios": venue["ratios"],
                             "expected_goals": [round(venue["rates"][0], 3), round(venue["rates"][1], 3)]}
        elif venue:
            info["venue_short"] = {k: venue[k] for k in ("home_games_at_home", "away_games_away")}
        form = M.form_rates(ev["games"], strength, hid, aid, kickoff)
        if form and form.get("rates"):
            comps["form"] = M.dc_matrix(*form["rates"])
            info["form"] = {"ratios": form["ratios"], "expected_goals": [round(x, 3) for x in form["rates"]]}
        elo = M.elo_outcome(ev["games"], hid, aid, kickoff, M.outcome(market)[1])
        if elo:
            r = M.rates_from_outcome(elo["home"], elo["draw"], elo["away"], total)
            if r:
                comps["elo"] = M.dc_matrix(*r)
                info["elo"] = {k: round(v, 4) if isinstance(v, float) else v for k, v in elo.items()}
        h2h, n = M.h2h_rates(meetings, hid, aid, kickoff, rates)
        if h2h and n >= MIN_H2H_GAMES:
            comps["h2h"] = M.dc_matrix(*h2h)
            info["h2h"] = {"meetings": n, "expected_goals": [round(h2h[0], 3), round(h2h[1], 3)]}
        # v5: provider-measured xG (API-Football expected_goals) of both sides' recent games.
        xgr = M.xg_rates(ev["games"], ev.get("stats") or {}, strength, hid, aid, kickoff, half_life=half_life)
        if xgr and xgr.get("rates"):
            comps["xg_provider"] = M.dc_matrix(*xgr["rates"])
            info["xg_provider"] = {"source": "API-Football expected_goals (provider-measured, not estimated)",
                                   "games": xgr["games"], "basis": xgr["basis"], "ratios": xgr["ratios"],
                                   "fixtures": xgr["fixtures"],
                                   "expected_goals": [round(x, 3) for x in xgr["rates"]]}
        elif xgr:
            info["xg_provider_short"] = {"games": xgr["games"], "basis": xgr["basis"]}
        # v6 (owner's upgrade brief, 12 Dec): opponent-aware sources. Weight 0 until validated.
        for name, fn in (("common", lambda: M.common_rates(ev["games"], strength, hid, aid, kickoff, total)),
                         ("similar", lambda: M.similar_rates(ev["games"], strength, hid, aid, kickoff))):
            try:
                got = fn()
            except (ValueError, ZeroDivisionError, OverflowError, KeyError, TypeError):
                got = None
            if got and got.get("rates"):
                comps[name] = M.dc_matrix(*got["rates"])
                info[name] = {k: v for k, v in got.items() if k != "rates"}
                info[name]["expected_goals"] = [round(x, 3) for x in got["rates"]]
            elif got:
                info[name + "_short"] = {k: v for k, v in got.items() if k != "rates"}
    else:
        info["history_short"] = {"home_games": hn, "away_games": an}
    try:
        from v47_sportmonks_shadow import xg_probs
        xg = xg_probs(root, str(fixture["fixture_id"]), V.utc(cutoff), kickoff)
    except Exception:  # noqa: BLE001  optional source
        xg = None
    if xg:
        comps["xg"] = M.to_matrix(xg)
        info["xg"] = True
    ids = ((ev.get("prediction_detail") or {}).get("team_ids") or [])
    if ids:   # the outside prediction is fetched by fixture id; its team ids must be this match's
        info["fixture_identity"] = "confirmed" if [str(i) for i in ids] == [hid, aid] else "team_ids_differ"
    for name, outcome in (("prediction", ev.get("prediction")), ("goal_api", (ev.get("goal_api") or {}).get("prediction"))):
        if outcome:
            r = M.rates_from_outcome(outcome["home"], outcome["draw"], outcome["away"], total)
            if r:
                comps[name] = M.dc_matrix(*r)
                info[name] = {k: round(float(v), 4) for k, v in outcome.items()}
    # Home win / draw / away win from every source, side by side.
    info["win_draw_win"] = {"market": _wdw(market)}
    info["win_draw_win"].update({c: _wdw(m) for c, m in comps.items() if m is not None})
    return comps, info


def _wdw(m):
    h, d, a = M.outcome(m)
    return {"home": round(h, 4), "draw": round(d, 4), "away": round(a, 4)}


def injury_covered(injury):
    """A received response may say the provider does not cover this league."""
    if not injury.get("found"):
        return False
    if "status" in injury:
        return injury["status"] in ("reported", "none_reported")
    return bool(injury.get("home_missing") or injury.get("away_missing") or injury.get("home") or injury.get("away"))


def feats_of(ev, fixture=None):
    inj, lu = ev["injuries"], ev["lineups"]
    covered = injury_covered(inj)
    f = M.features(inj["home_missing"] if covered else 0, inj["away_missing"] if covered else 0,
                   lu.get("home_changes"), lu.get("away_changes"))
    f["has_injuries"] = covered
    f["has_lineups"] = lu.get("home_changes") is not None and lu.get("away_changes") is not None
    pl = ev.get("players") or {}
    f["has_players"] = bool(pl.get("found"))
    for side, key in (("home", "h"), ("away", "a")):
        f["patt_" + key] = float((pl.get(side) or {}).get("attack_share_missing") or 0.0)
        f["pdef_" + key] = float((pl.get(side) or {}).get("defence_share_missing") or 0.0)
    rest = None
    if fixture is not None and ev.get("games"):
        rest = M.rest_features(ev["games"], fixture["home_team_id"], fixture["away_team_id"], fixture["kickoff_utc"])
    f["has_rest"] = rest is not None
    f["rest"], f["cong"] = (rest["rest"], rest["cong"]) if rest else (0.0, 0.0)
    f["rest_detail"] = {k: v for k, v in (rest or {}).items() if k not in ("rest", "cong")} or None
    return f


UNCALIBRATED = ("prediction", "goal_api")   # outside "predictions": advice splits, not probabilities
DISAGREEMENT_WARN = 0.15                   # home-win spread between model sources and the market
ADVICE_WARN = 0.25


def evidence_quality(ev, info):
    """How complete the evidence is (0-1) and how much the sources disagree. Not a chance of winning.

    v5: the disagreement spread is measured over the MODEL sources only (team history,
    home/away, form, Elo, head-to-head, xG). Outside "predictions" are reported apart:
    API-Football's percent field is an advice split (Como v Bologna, 13 Dec 2026: advice
    "double chance: draw or Bologna" gave 10% / 45% / 45%, while the same answer's own
    Poisson comparison gave Como 83%), so it is not read as a calibrated win chance.
    """
    tg = ev["team_games"]
    checks = {
        "history_50_plus_games_each": min(tg.values() or [0]) >= 50,
        "home_and_away_form": bool(info.get("venue")),
        "head_to_head_5_plus": (info.get("head_to_head") or {}).get("meetings_found", 0) >= 5,
        "injury_list": injury_covered(ev["injuries"]),
        "confirmed_lineups": bool(ev["lineups"]["found"]),
        "player_statistics": bool((ev.get("players") or {}).get("found")),
        "outside_prediction": bool(ev.get("prediction") or (ev.get("goal_api") or {}).get("prediction")),
        "provider_xg": bool(info.get("xg_provider")),
    }
    score = round(sum(checks.values()) / len(checks), 3)
    wdw = info.get("win_draw_win") or {}
    market = (wdw.get("market") or {}).get("home")
    spread = advice = None
    warnings = []
    if market is not None:
        model = {k: abs(v["home"] - market) for k, v in wdw.items() if k != "market" and k not in UNCALIBRATED}
        outside = {k: abs(v["home"] - market) for k, v in wdw.items() if k in UNCALIBRATED}
        spread = max(model.values() or [0.0])
        advice = max(outside.values() or [0.0]) if outside else None
        if spread >= DISAGREEMENT_WARN:
            far = sorted((k for k, d in model.items() if d >= DISAGREEMENT_WARN), key=lambda k: -model[k])
            warnings.append({"kind": "model_disagreement", "home_win_spread": round(spread, 4), "sources": far,
                             "note": "model sources differ from the market on the home win by this much"})
        if advice is not None and advice >= ADVICE_WARN:
            warnings.append({"kind": "outside_advice_differs", "home_win_spread": round(advice, 4),
                             "sources": sorted(outside, key=lambda k: -outside[k]),
                             "note": "outside advice split, not a calibrated chance; carries no weight "
                                     "until it improves settled games"})
    if not ev["lineups"]["found"]:
        warnings.append({"kind": "lineups_unconfirmed", "note": "no confirmed starting XI by the cutoff"})
    if ev["injuries"].get("status") in ("feed_not_covered", "feed_unknown"):
        warnings.append({"kind": "injuries_not_covered" if ev["injuries"]["status"] == "feed_not_covered"
                         else "injuries_unknown", "note": "an empty injury list here does not mean nobody is missing"})
    identity = info.get("fixture_identity")
    if identity and identity != "confirmed":
        warnings.append({"kind": "fixture_identity", "state": identity})
    return {"score": score, "label": "high" if score >= 0.7 else "medium" if score >= 0.45 else "low",
            "checks": checks, "missing": [k for k, v in checks.items() if not v],
            "model_spread_home_win": round(spread, 4) if spread is not None else None,
            "outside_advice_spread_home_win": round(advice, 4) if advice is not None else None,
            "warnings": warnings,
            "note": "evidence completeness only; it is not the chance of the pick winning"}


def _empty_evidence():
    return {"games": [], "team_games": {"home": 0, "away": 0}, "league_games": 0, "leagues": [], "h2h": [],
            "players": {"found": False}, "stats": {}, "formations": None,
            "injuries": {"found": False, "home_missing": 0, "away_missing": 0},
            "lineups": {"found": False, "home_changes": None, "away_changes": None},
            "prediction": None, "goal_api": {"checked": False, "matched": False, "prediction": None}}


def leg_model(root, row, cutoff, weights, *, backfilled=False):
    f = row["forecast"]
    lid = v50.league_id(f)
    market = M.to_matrix(v50.smoothed(row))
    try:
        ev = S.evidence(root, f, cutoff, league_id=lid, backfilled=backfilled)
        comps, info = components(root, market, ev, f, cutoff, weights["half_life"])
        feats = feats_of(ev, f)
    except Exception as exc:  # noqa: BLE001  bad evidence never blocks the pick: market only, recorded
        ev = _empty_evidence()
        comps, info = {c: None for c in M.COMPONENTS}, {"history": None, "venue": None, "form": None, "elo": None,
                                                         "h2h": None, "xg": False, "prediction": None,
                                                         "goal_api": None, "xg_provider": None,
                                                         "evidence_error": type(exc).__name__}
        feats = feats_of(ev)
    q = M.combine(market, comps, weights["params"], feats, weights["params"])
    check = M.grid_check(q, tol=1e-6)
    if not check["valid"]:   # v5: an invalid pooled grid is never published; the market grid stands in
        info["grid_check_failed"] = check["problems"]
        q = market
    used = [c for c in M.COMPONENTS if comps[c] is not None and weights["params"].get("w_" + c, 0.0) > 0]
    if feats["has_injuries"] and (weights["params"].get("a_miss") or weights["params"].get("d_miss")):
        used.append("injuries")
    if feats["has_lineups"] and (weights["params"].get("a_chg") or weights["params"].get("d_chg")):
        used.append("lineups")
    if weights["params"].get("c_draw"):
        used.append("draw_correction")
    if feats.get("has_players") and (weights["params"].get("a_patt") or weights["params"].get("d_pdef")):
        used.append("player_impact")
    if feats.get("has_rest") and (weights["params"].get("c_rest") or weights["params"].get("c_cong")):
        used.append("rest")
    if weights["params"].get("c_temp"):
        used.append("calibration_temperature")
    core = comps.get("history") is not None and comps.get("venue") is not None
    return {"row": row, "matrix": q, "probs": M.to_probs(q), "market": market, "comps": comps,
            "info": info, "feats": feats, "evidence": ev, "used": used, "core_evidence": core,
            "quality": evidence_quality(ev, info)}


def _prediction(model, n=6):
    q = model["matrix"]
    top = sorted(((float(q[h, a]), (h, a)) for h in range(M.G) for a in range(M.G)), reverse=True)[:n]
    home, draw, away = M.outcome(q)
    eh, ea = M.expected_goals(q)
    return {"top_scores": [{"score": f"{h}-{a}", "probability": p} for p, (h, a) in top],
            "home_win": home, "draw": draw, "away_win": away, "expected_goals": [round(eh, 3), round(ea, 3)],
            "margins": margins(q)}


def margins(q):
    """Winning-margin view of a score grid: draws, wins by 1, 2, 3, 4+, both teams scoring,
    clean-sheet wins, high-scoring draws and an upset (the less likely winner winning)."""
    out = {"draw": 0.0, "high_scoring_draw": 0.0, "both_score": 0.0, "home_clean_sheet_win": 0.0,
           "away_clean_sheet_win": 0.0}
    for k in ("1", "2", "3", "4+"):
        out[f"home_by_{k}"] = 0.0
        out[f"away_by_{k}"] = 0.0
    for h in range(M.G):
        for a in range(M.G):
            p = float(q[h, a])
            d = h - a
            if d == 0:
                out["draw"] += p
                if h >= 2:
                    out["high_scoring_draw"] += p
            else:
                side = "home" if d > 0 else "away"
                out[f"{side}_by_{min(abs(d), 4)}{'+' if abs(d) >= 4 else ''}"] += p
            if h and a:
                out["both_score"] += p
            if d > 0 and a == 0:
                out["home_clean_sheet_win"] += p
            if d < 0 and h == 0:
                out["away_clean_sheet_win"] += p
    home, _, away = M.outcome(q)
    out["upset"] = min(home, away)
    out["win_by_two_or_more"] = sum(out[f"{s}_by_{k}"] for s in ("home", "away") for k in ("2", "3", "4+"))
    return {k: round(v, 5) for k, v in out.items()}


def leg_profiles(root, model, cutoff, half_life):
    """Attacking and defensive profiles of both teams (descriptive, no weight), from the
    games already received by the cutoff, plus match statistics received by then."""
    ev, f = model["evidence"], model["row"]["forecast"]
    games = ev.get("games") or []
    rows = [[g["fixture_id"], g["kickoff_utc"], g["home_id"], g["away_id"], g["hg"], g["ag"]] for g in games]
    kickoff = V.utc(f["kickoff_utc"])
    try:
        strength = M.fit_strength(games, kickoff, half_life=half_life) if len(games) >= 20 else None
    except Exception:  # noqa: BLE001
        strength = None
    stats, half = {}, {}
    for g in rows:
        rec = S.stats_record(root, g[0], cutoff)
        if rec and rec.get("teams"):
            stats[str(g[0])] = rec
    for team in (f["home_team_id"], f["away_team_id"]):
        for season in S.seasons_for(kickoff):
            for rec in S._cache_records(root, f"team_{team}_{season}"):
                half.update(rec.get("halftime") or {})
    return {side: S.team_profile(rows, team, cutoff, stats=stats, halftime=half, strength=strength)
            for side, team in (("home", f["home_team_id"]), ("away", f["away_team_id"]))}


def _evidence_summary(model):
    ev, info, feats = model["evidence"], model["info"], model["feats"]
    wdw = dict(info.get("win_draw_win") or {})
    wdw["v51_final"] = _wdw(model["matrix"])
    return {"team_games": ev["team_games"], "league_games": ev["league_games"], "leagues": ev["leagues"],
            "head_to_head_meetings": (info.get("head_to_head") or {}).get("meetings_found", 0),
            "head_to_head_list_meetings": len(ev["h2h"]), "history": info["history"],
            "home_side_at_home": info.get("home_side_at_home"), "away_side_away": info.get("away_side_away"),
            "head_to_head": info.get("head_to_head"), "venue": info.get("venue"),
            "venue_short": info.get("venue_short"), "win_draw_win": wdw,
            "recent_form": info.get("form"), "elo": info.get("elo"),
            "players": model["evidence"].get("players"), "rest": feats.get("rest_detail"),
            "evidence_quality": model["quality"], "core_evidence": model["core_evidence"],
            "history_short": info.get("history_short"), "h2h": info["h2h"], "xg": info["xg"],
            "xg_provider": info.get("xg_provider"), "xg_provider_short": info.get("xg_provider_short"),
            # v6: opponent-aware sources (shown whether or not they carry weight)
            "common_opponents": info.get("common") or info.get("common_short"),
            "similar_opponents": info.get("similar") or info.get("similar_short"),
            "formations": ev.get("formations"),
            "evidence_error": info.get("evidence_error"),
            "api_football_prediction": info["prediction"], "goal_api_prediction": info["goal_api"],
            "goal_api": {k: ev["goal_api"][k] for k in ("checked", "matched")},
            "injuries": ev["injuries"], "lineups": ev["lineups"], "xg_coverage": ev.get("xg_coverage"),
            "features": {k: round(float(v), 4) if not isinstance(v, bool) else v for k, v in feats.items()
                         if k != "rest_detail"},
            "sources_with_weight": model["used"]}


# --------------------------------------------------------------- ranking

def rank_pairs(models, *, require_core=True):
    """Pairs ranked by their five lines. With ``require_core`` both games need the
    team-history and home/away-form evidence; no pick is forced without it."""
    ranked = []
    if require_core:
        models = [m for m in models if m.get("core_evidence")]
    for a, b in combinations(models, 2):
        ra, rb = a["row"], b["row"]
        if not V._distinct(ra, rb):
            continue
        if V.sydney_day(ra["forecast"]["kickoff_utc"]) != V.sydney_day(rb["forecast"]["kickoff_utc"]):
            continue
        first, second = sorted((a, b), key=lambda m: (V.utc(m["row"]["forecast"]["kickoff_utc"]),
                                                       str(m["row"]["forecast"]["fixture_id"])))
        lines, _ = V.optimal_five(first["probs"], second["probs"], k=v48.TEN)
        five = sum(x["joint_probability"] for x in lines[:v48.FIVE])
        ranked.append((five, first, second, lines))
    ranked.sort(key=lambda r: (-r[0], str(r[1]["row"]["forecast"]["fixture_id"]),
                               str(r[2]["row"]["forecast"]["fixture_id"])))
    return ranked


def odds_reference(root, fixture, cutoff):
    """The bookmaker quotes eligible at ``cutoff`` for this leg (the same rule as the market):
    counts, receipt and provider-update times, and a hash of the exact quote list."""
    cutoff, kickoff = V.utc(cutoff), V.utc(fixture["kickoff_utc"])
    rows = []
    for q in V.load_quotes(root, fixture["fixture_id"]):
        try:
            if q.get("market") != "correct_score_90min":
                continue
            observed = V.utc(q["observed_at_utc"])
            updated = V.utc(q.get("updated_at_utc") or q["observed_at_utc"])
            if abs((V.utc(q["kickoff_utc"]) - kickoff).total_seconds()) > 300:
                continue
            if not (updated <= cutoff and observed <= cutoff < kickoff and cutoff - observed <= V.MAX_QUOTE_AGE):
                continue
            h, a = V._score_key(q["score"])
            rows.append([str(q["bookmaker"]).strip(), f"{h}-{a}", float(q["decimal_odds"]),
                         observed.isoformat(), updated.isoformat()])
        except (*V.BAD, TypeError):
            continue
    rows.sort()
    # The lists the market really used, each with its own ages: the newest receipt above says
    # nothing about the other bookmakers (18 Dec 2026: newest 12.6 minutes, three at 29 hours).
    import v53_market
    selected = {}
    if v53_market.active(cutoff):
        snap = v53_market.snapshots(V.load_quotes(root, fixture["fixture_id"]), cutoff=cutoff, kickoff=kickoff)
        used = sorted([b["bookmaker"], f"{h}-{a}", p, b["receipt"].isoformat(), b["provider_update"].isoformat()]
                      for b in snap["books"].values() for (h, a), p in b["prices"].items())
        selected = {"used": v53_market.quality(snap, cutoff), "used_quotes": len(used),
                    "used_quotes_sha256": V.digest(used) if used else None}
    return {**selected, "quotes_eligible": len(rows), "bookmakers": len({r[0] for r in rows}),
            "oldest_receipt_utc": min((r[3] for r in rows), default=None),
            "newest_receipt_utc": max((r[3] for r in rows), default=None),
            "newest_provider_update_utc": max((r[4] for r in rows), default=None),
            "quotes_sha256": V.digest(rows) if rows else None}


def leg_inputs(root, model, cutoff):
    """Immutable references to every input of one leg at the decision cutoff, with ages."""
    f, ev = model["row"]["forecast"], model["evidence"]
    cutoff = V.utc(cutoff)
    inputs = ev.get("inputs") or {}
    odds = odds_reference(root, f, cutoff)

    def age(t):
        return None if not t else round((cutoff - V.utc(t)).total_seconds() / 60.0, 1)

    parts = {k: ({**v, "age_minutes": age(v["received_at_utc"])} if v else None)
             for k, v in (inputs.get("parts") or {}).items()}
    lists = inputs.get("history_lists") or []
    return {"cutoff_utc": cutoff.isoformat(),
            "forecast": {"forecast_id": f.get("forecast_id"), "input_digest": f.get("input_digest"),
                         "captured_at_utc": f.get("captured_at_utc"), "age_minutes": age(f.get("captured_at_utc"))},
            "odds": {**odds, "newest_age_minutes": age(odds["newest_receipt_utc"])},
            "parts": parts, "history_lists": lists,
            "history_newest_receipt_age_minutes": age(max((r["newest_receipt_utc"] for r in lists
                                                            if r.get("newest_receipt_utc")), default=None)),
            "rejected_received_after_cutoff": inputs.get("rejected_received_after_cutoff", 0),
            "reconstructed": bool(inputs.get("reconstructed"))}


def _body(root, day, ranked, cutoff, weights, minutes):
    _, first, second, lines = ranked[0]
    legs = []
    for model in (first, second):
        leg = v50._leg(model["row"])
        leg["v51_inputs"] = leg_inputs(root, model, cutoff)
        try:
            leg["v51_team_profiles"] = leg_profiles(root, model, cutoff, weights["half_life"])
        except Exception as exc:  # noqa: BLE001  descriptive only
            leg["v51_team_profiles"] = {"error": type(exc).__name__}
        leg["v51_prediction"] = _prediction(model)
        leg["v51_evidence"] = _evidence_summary(model)
        # Full 11x11 grids (rounded), so every score's original chance stays on record.
        leg["v51_grid"] = [[round(float(x), 6) for x in row] for row in model["matrix"]]
        leg["market_grid"] = [[round(float(x), 6) for x in row] for row in model["market"]]
        legs.append(leg)
    bets = {name: v48._bet(root, legs, group, cutoff) for name, group in v48.split(lines).items()}
    return {"version": VERSION, "mode": MODE, "rule": RULE, "sydney_date": day, "fixtures": legs,
            "five": bets["five"], "ten": bets["ten"], "eligible_pairs": len(ranked), "official": False,
            "compared_with": v48.SET_DIR, "lock_minutes_before_first_kickoff": minutes,
            "weights": {k: weights[k] for k in ("params", "half_life", "fitted_through_day", "n", "active",
                                                "file_sha256", "fitted_at_utc", "measured")},
            "lineups_confirmed_legs": sum(bool(l["v51_evidence"]["lineups"]["found"]) for l in legs),
            "shadow_challengers": shadow_lines(first, second)}


def shadow_lines(first, second):
    """Shadow only (never shown, never graded as the pick): the five and ten lines that
    challengers would give on the same pair at the same cutoff. Tracked so a challenger
    can show a prospective record before anyone considers it.

    calibrated_ranking: the same pair ranked on the V47-calibrated grid (no V49 smoothing,
    whose top five are the best calibrated). On settled days: +0.14 points over all
    211,991 same-day pairs (95% range +0.01 to +0.28) but +0.10 (-0.05 to +0.21) on the
    final days and -0.04 on a 45,962-pair sample, so it stays in shadow until live
    pairs show otherwise.
    """
    out = {}
    try:
        a, b = first["row"].get("probs"), second["row"].get("probs")
        if a and b:
            lines, _ = V.optimal_five(a, b, k=10)
            out["calibrated_ranking"] = {"five": [[x["score1"], x["score2"]] for x in lines[:5]],
                                         "ten": [[x["score1"], x["score2"]] for x in lines[:10]]}
    except Exception:  # noqa: BLE001
        pass
    return out


def shadow_record(rows, folder, root):
    """Prospective record of each shadow challenger on verified V51 pairs (Bet 1 and Bet 2)."""
    out = {}
    for row in rows:
        if row.get("status") != "verified":
            continue
        rec = S._read(Path(root) / V.OUT_NAME / folder / f"{row['day']}.json") or {}
        actual = list(row["actual_scores"])
        for name, ch in (rec.get("shadow_challengers") or {}).items():
            o = out.setdefault(name, {"verified": 0, "bet1_wins": 0, "bet2_wins": 0})
            o["verified"] += 1
            o["bet1_wins"] += actual in ch["five"]
            o["bet2_wins"] += actual in ch["ten"]
    return out


# --------------------------------------------------------------- collection

def _api_clients(root, now, environ):
    env = os.environ if environ is None else environ
    ledger = S.Ledger(root, now, "live", S.limits("live", env))
    api = (S.ApiFootball(env.get("API_FOOTBALL_KEY"), ledger, max_calls=CALLS_PER_CYCLE, min_interval=0.25,
                         reserve=DAILY_RESERVE, cycle_reserve=CYCLE_RESERVE)
           if env.get("API_FOOTBALL_KEY") else None)
    goal = None
    if str(env.get("GOAL_API_ENABLED", "")).lower() == "true" and env.get("GOAL_API_KEY"):
        goal = S.GoalApi(env.get("GOAL_API_KEY"), ledger,
                         reserve=min(S.GOAL_RESERVE, ledger.limit.get("goal_api", 0) // 2))
    ledger.autosave = True
    return ledger, api, goal


UNIVERSES = {"big": SET_DIR, "world": WORLD_DIR}


def _concentration(row):
    return sum(sorted(v50.smoothed(row).values(), reverse=True)[:5])


# Future-only V52 candidate policy. Keep historical V51 eligibility intact.
V52_SCORE_NEUTRAL_FROM_UTC = "2026-12-14T12:00:00+00:00"


def score_neutral_active(cutoff):
    return V.utc(cutoff) >= datetime.fromisoformat(V52_SCORE_NEUTRAL_FROM_UTC)


def distinct_books(row):
    books = (row.get("market") or {}).get("bookmakers") or ()
    if not isinstance(books, (set, list, tuple, frozenset)):
        return 0
    # Some archived feeds use integer source IDs. Normalise names and IDs
    # together so repeated prices, blank names and booleans never add votes.
    return len({str(b).strip().casefold() for b in books
                if (type(b) is int and b >= 0) or (isinstance(b, str) and b.strip())})


def score_neutral_leg(row):
    """Use the same distinct-price-source test as calibration."""
    return bool(row["market"] and row.get("exact_pool", True)
                and distinct_books(row) >= v49.MIN_BOOKS)


def _candidates(root, cutoff, worldwide=None, *, score_neutral=False, background=None):
    """{universe: {sydney day: rows}}. "big": the official rule (UEFA + top five leagues).
    "world": every priced senior league game, the WORLD_LEGS most concentrated per day
    (research showed these give more expected wins; tracked separately)."""
    rows = V.candidate_rows(root, cutoff, worldwide=worldwide)
    out = {"big": defaultdict(list), "world": defaultdict(list)}
    keep = score_neutral_leg if score_neutral else v50.v49_leg
    lead = timedelta(minutes=lock_minutes())
    for row in rows:
        kickoff = V.utc(row["forecast"]["kickoff_utc"])
        if (background is not None and lead < kickoff - cutoff <= COLLECT_HORIZON
                and row.get("exact_pool", True) and distinct_books(row) >= v49.MIN_BOOKS - 1):
            background.append(row)
        if kickoff - cutoff <= V.MIN_LEAD or not keep(row):
            continue
        day = V.sydney_day(row["forecast"]["kickoff_utc"])
        out["world"][day].append(row)
        # is_big() itself repeats the old 2-0/0-2 exclusion. Use league
        # membership only after the selected eligibility rule has passed.
        if v50.league_id(row["forecast"]) in v50.BIG:
            out["big"][day].append(row)
    for day, items in out["world"].items():
        ranked = sorted(items, key=_concentration, reverse=True)
        if score_neutral and day >= "2026-12-18":
            # A game inside its final hour must not displace a future candidate.
            # Retain recent lock instants for walk_day to replay as of the cutoff.
            open_rows = [r for r in ranked if V.utc(r["forecast"]["kickoff_utc"]) >= cutoff + lead]
            recent = [r for r in ranked if V.utc(r["forecast"]["kickoff_utc"]) < cutoff + lead]
            out["world"][day] = open_rows[:WORLD_LEGS] + recent
        else:
            out["world"][day] = ranked[:WORLD_LEGS]
    return out


def _official_refresh(root, now, universes, lead, horizon=None):
    """Use the last official V52 preview only to schedule evidence collection.

    ``horizon``: how long before its lock a pair is returned (default: the late window).

    Re-match both legs against this cycle. Never reuse preview probabilities,
    make selections from stale files or refresh after the shared cutoff.
    """
    if not score_neutral_active(now) or os.getenv("V52_ENABLED", "").lower() == "false":
        return []
    base = Path(root) / V.OUT_NAME
    status = S._read(base / "v52" / "status.json") or {}
    pending = []
    try:
        scan = status["scan"]
        if not timedelta(0) <= now - V.utc(scan["checked_at_utc"]) <= LATE_WINDOW:
            return []
        for day, item in scan["days"].items():
            if item.get("status") != "preview" or (base / "v52_sets" / f"{day}.json").exists():
                continue
            if (base / "v52_outcomes" / "big" / f"{day}.json").exists():
                continue
            lock = V.utc(item["locks_at_utc"])
            if not now < lock <= now + (LATE_WINDOW - lead if horizon is None else horizon):
                continue
            legs = item["preview"]["fixtures"]
            if len(legs) != 2 or len({str(f["fixture_id"]) for f in legs}) != 2:
                continue
            rows = {str(r["forecast"]["fixture_id"]): r for pool in ("big", "world")
                    for r in universes[pool].get(day, [])}
            missing = {str(f["fixture_id"]) for f in legs} - set(rows)
            if missing:          # a league that only the second fixture list covers
                import v52_coverage as coverage
                rows.update({str(r["forecast"]["fixture_id"]): r
                             for r in coverage.rows(root, now, set(), only=missing)})
            pair = [rows[str(f["fixture_id"])] for f in legs]
            kicks = [V.utc(r["forecast"]["kickoff_utc"]) for r in pair]
            if kicks != [V.utc(f["kickoff_utc"]) for f in legs] or min(kicks) - lead != lock:
                continue
            pending.append((min(kicks), {"row": pair[0]}, {"row": pair[1]}))
    except (KeyError, ValueError, TypeError, AttributeError, OverflowError):
        # A missing or damaged optional hint must not stop normal collection.
        pass
    return pending


def official_statistics(root, now, pairs, api, report):
    """Measured xG of the four teams in the official preview, before any background work.

    Their recent matches used to wait behind every other candidate's: in 31 of 413 working
    cycles of 17 to 20 Dec 2026 the cycle's requests were gone before the statistics step."""
    if api is None or not api.ready or not pairs:
        return
    games = {}
    for pair in pairs:
        for m in pair[1:]:
            f = m["row"]["forecast"]
            lid = v50.league_id(f)
            for team in (f["home_team_id"], f["away_team_id"]):
                for fid, ko, league in S.recent_games(root, team, V.utc(f["kickoff_utc"]), S.STATS_LOOKUP // 2,
                                                      [lid] if lid is not None else []):
                    games.setdefault(fid, (ko, league if league is not None else lid))
    if games:
        order = sorted(games, key=lambda fid: games[fid][0], reverse=True)
        report["official_statistics"] = S.fixture_details(root, api, order, now, job="live", games=games,
                                                          max_requests=OFFICIAL_STATS_REQUESTS)


def _urgent_room(api, account):
    """A few requests only the official pair can reach when the account's counter did not answer.

    Without a verified counter the day's allowance falls back to its base of 800. Once that is
    spent, one failed status call used to cancel the official pair's refresh for the cycle."""
    if api is None or getattr(api, "urgent_only", False) or not isinstance(account, dict) or not account.get("error") \
            or account["error"] == "ProviderQuotaError":
        return 0
    ledger = api.ledger
    extra = min(URGENT_CALLS - (ledger.limit[api.PROVIDER] - ledger.used(api.PROVIDER)),
                S.MAX_LIMIT - ledger.limit[api.PROVIDER])
    if extra <= 0:
        return 0
    ledger.limit[api.PROVIDER] += extra
    api.reserve += extra
    return extra


def collect(root, now, universes, weights, api, goal, report, log=None):
    """Evidence, most urgent first, within the request budget.

    0. The official pair: prices of both matches, then line-ups of both matches (API-Football,
       then the fallback), then the rest of its evidence. Nothing else comes before it.
    1. Late refreshes (prices, injuries, line-ups) for both legs of each day's
       leading pairs whose lock is still ahead and within LATE_WINDOW: these may
       use the reserved requests.
    2. Background: histories and early parts of every other candidate leg,
       which may not touch the reserve.
    3. Post-match events of finished V51 legs, last.
    """
    now = V.utc(now)
    lead = timedelta(minutes=lock_minutes())
    official = _official_refresh(root, now, universes, lead)
    report["v52_priority_fixtures"] = [str(m["row"]["forecast"]["fixture_id"])
                                       for pair in official for m in pair[1:]]
    report.setdefault("priority_legs", 0)
    done = set()
    # 0. Nothing is modelled or collected before the official pair has been asked for.
    for provider in (api, goal):
        if provider is not None:
            provider.priority = True
    try:
        for first, a, b in sorted(official, key=lambda x: x[0]):
            _refresh_pair(root, now, first, (a, b), api, goal, report, done, log=log, cutoff=first - lead)
    finally:
        for provider in (api, goal):
            if provider is not None:
                provider.priority = False
    if getattr(api, "urgent_only", False):
        report["account_reserved_for_urgent_work"] = True
        api = None                   # from here on exactly as with a paused account
    try:
        official_statistics(root, now, _official_refresh(root, now, universes, lead, horizon=COLLECT_HORIZON), api, report)
    except Exception as exc:  # noqa: BLE001  missing statistics never stop the rest
        report["errors"].append({"step": "official_statistics", "type": type(exc).__name__})
    urgent, order, seen = [], [], set()
    todo = [(name, day, rows) for name in ("big", "world") for day, rows in sorted(universes[name].items())]
    for name, day, rows in todo:
        base = Path(root) / V.OUT_NAME
        legacy_locked = (base / UNIVERSES[name] / f"{day}.json").exists()
        shared = score_neutral_active(now) and os.getenv("V52_ENABLED", "").lower() != "false"
        current_folder = "v52_sets" if name == "big" else "v52_world_sets"
        current_open = shared and not (base / current_folder / f"{day}.json").exists()
        if legacy_locked and not shared:
            continue
        # Expired candidates must not crowd out the upcoming pairs. After both
        # pair locks, future individual games still need background evidence.
        if shared:
            rows = [r for r in rows if V.utc(r["forecast"]["kickoff_utc"]) > now + lead]
        pair_rows = [] if legacy_locked and not current_open else rows
        models = [leg_model(root, r, now, weights) for r in pair_rows]
        ranked = rank_pairs(models, require_core=False)
        top = []
        for _, a, b, _ in ranked[:3]:
            first = min(V.utc(m["row"]["forecast"]["kickoff_utc"]) for m in (a, b))
            if first - now <= LATE_WINDOW and now < first - lead:
                urgent.append((first, a, b))
            top += [a["row"], b["row"]]
        rest = sorted(rows, key=lambda r: V.utc(r["forecast"]["kickoff_utc"]))
        for r in top + rest:
            fid = str(r["forecast"]["fixture_id"])
            if fid not in seen and V.utc(r["forecast"]["kickoff_utc"]) - now <= COLLECT_HORIZON:
                seen.add(fid)
                order.append(r)
    if api is not None:
        api.priority = True
    try:
        for first, a, b in sorted(urgent, key=lambda x: x[0]):
            _refresh_pair(root, now, first, (a, b), api, goal, report, done, log=log)
    finally:
        if api is not None:
            api.priority = False
    for row in order:
        if str(row["forecast"]["fixture_id"]) in done:
            continue
        if (api is None or not api.ready) and (goal is None or not goal.ready):
            report["stopped"] = "budget_or_provider_pause"
            break
        _collect_one(root, row, now, api, goal, report, **({"log": log} if log is not None else {}))
    if api is not None and api.ready:
        try:                     # what the provider covers, once a day, if the league search has not asked already
            S.refresh_league_coverage(root, api, now)
        except Exception as exc:  # noqa: BLE001
            report["errors"].append({"step": "league_coverage", "type": type(exc).__name__})
    # v5: provider statistics (xG, shots, formations) of the candidate legs' teams' recent
    # games, 20 games per request, bounded per cycle and outside the late-refresh reserve.
    if api is not None and api.ready and order:
        ids, games = [], {}
        for row in order:
            f = row["forecast"]
            lid = v50.league_id(f)
            for team in (f["home_team_id"], f["away_team_id"]):
                for fid, ko, league in S.recent_games(root, team, V.utc(f["kickoff_utc"]), S.STATS_LOOKUP // 2,
                                                      [lid] if lid is not None else []):
                    ids.append(fid)
                    games.setdefault(fid, (ko, league if league is not None else lid))
        try:
            res = S.fixture_details(root, api, ids, now, job="live", max_requests=LIVE_STATS_REQUESTS, games=games)
            report["match_statistics"] = res
        except Exception as exc:  # noqa: BLE001
            report["errors"].append({"step": "match_statistics", "type": type(exc).__name__})
    # Eligible games missing from the small pair shortlist still feed the
    # every-game training archive. Use only leftover, non-reserved requests.
    if api is not None and api.ready and universes.get("background"):
        _cover_upcoming(root, now, lead, universes["background"], seen, api, report)
    # Goals, cards and substitutions of finished picks, for the failure investigation (last).
    if api is not None and api.ready:
        attempts = V._Attempts(S.base(root) / "requests_live" / "events", now)
        official = {str(f["fixture_id"]) for f in finished_pick_legs(root, now, series=("v52_sets",))}
        asked = 0
        for leg in finished_pick_legs(root, now):
            fid = str(leg["fixture_id"])
            if not api.ready or asked >= EVENTS_PER_CYCLE:
                break
            if S.latest_part(root, fid, "events", now) is not None or attempts.recent(fid, EVENTS_RETRY):
                continue
            before = getattr(api, "calls", None)
            api.priority = fid in official        # two legs a day: never starved by background work
            try:
                report["events"] = report.get("events", 0) + bool(S.match_events(root, api, fid, now))
            finally:
                api.priority = False
            # A request refused by the allowance was never made: try again next cycle.
            if before is None or api.calls > before:
                asked += 1
                attempts.mark(fid)


def _refresh_pair(root, now, first, pair, api, goal, report, done, *, log=None, cutoff=None):
    """One pair's last refresh: both prices, then (official pair) both line-ups, then the rest.

    The slow part (histories, squads) of the first match must never use up the time or the
    requests that the second match's prices and line-ups need."""
    refresh = []
    for m in pair:
        fid = str(m["row"]["forecast"]["fixture_id"])
        if fid in done:
            continue
        done.add(fid)
        if first - now <= ODDS_REFRESH_BEFORE and api is not None:
            try:
                report["odds_refreshed"] += bool(S.refresh_odds(root, api, m["row"]["forecast"], now))
            except Exception as exc:  # noqa: BLE001
                report["errors"].append({"fixture_id": fid, "step": "late_odds", "type": type(exc).__name__})
        refresh.append(m)
    for m in refresh if cutoff is not None else ():       # the official pair; others get theirs below
        f = m["row"]["forecast"]
        try:
            got = S.capture_lineups(root, f, now, api=api, goal=goal, log=log, cutoff=cutoff, league_id=v50.league_id(f))
            for part in got["new_parts"]:
                report["new_parts"][part] = report["new_parts"].get(part, 0) + 1
        except Exception as exc:  # noqa: BLE001
            report["errors"].append({"fixture_id": str(f["fixture_id"]), "step": "lineups", "type": type(exc).__name__})
    for m in refresh:
        _collect_one(root, m["row"], now, api, goal, report, **({"log": log} if log is not None else {}))
        report["priority_legs"] += 1


EVENT_SERIES = ("v52_sets", "v52_world_sets", SET_DIR, WORLD_DIR, "v52_single_sets")
EVENT_DAYS = 7
EVENTS_PER_CYCLE = 4                     # an empty answer is asked again after EVENTS_RETRY, not every cycle
EVENTS_RETRY = timedelta(minutes=30)


def finished_pick_legs(root, now, days=EVENT_DAYS, series=None):
    """Legs of the last ``days`` frozen picks per series whose match should be over, official V52
    first and newest first, each fixture once.

    The earlier list joined the V51 folders end to end and kept the last 28 files, so V52's
    official legs were only covered when V51 had happened to pick the same match."""
    out, seen = [], set()
    for folder in series or EVENT_SERIES:
        for path in sorted((Path(root) / V.OUT_NAME / folder).glob("*.json"), reverse=True)[:days]:
            rec = S._read(path) or {}
            for leg in rec.get("fixtures") or ([rec["fixture"]] if isinstance(rec.get("fixture"), dict) else []):
                try:
                    fid, kickoff = str(leg["fixture_id"]), V.utc(leg["kickoff_utc"])
                except (KeyError, *V.BAD):
                    continue
                if fid not in seen and kickoff + timedelta(hours=2, minutes=30) < now:
                    seen.add(fid)
                    out.append(leg)
    return out


def _cover_upcoming(root, now, lead, rows, seen, api, report):
    """Recover team history or refresh a three-book market before its lock."""
    extra = report["additional_coverage"] = {"odds_checks": 0, "team_checks": 0, "new_lists": 0}
    # Remember real background requests across cycles, including empty replies.
    # Keep this separate from official price refreshes and the V47 collection job.
    attempts = V._Attempts(S.base(root) / "requests_live" / "background_prices", now)

    def order(row):
        f = row["forecast"]
        # Untested games first, then the least recently requested. For equal
        # request times the earliest kickoff still takes priority.
        last = attempts.rows.get(str(f["fixture_id"])) if distinct_books(row) == v49.MIN_BOOKS - 1 else None
        return (V.utc(last[0]) if last else datetime.min.replace(tzinfo=timezone.utc), V.utc(f["kickoff_utc"]))

    for row in sorted(rows, key=order):
        if not api.ready or api.priority:
            break
        f = row["forecast"]
        fid = str(f["fixture_id"])
        kickoff = V.utc(f["kickoff_utc"])
        if fid in seen or kickoff <= S.receipt_time(api, now) + lead or not row.get("exact_pool", True):
            continue
        seen.add(fid)
        try:
            if distinct_books(row) == v49.MIN_BOOKS - 1:
                if (kickoff - now <= LATE_WINDOW and extra["odds_checks"] < 2
                        and not attempts.recent(fid, timedelta(minutes=10))):
                    before = getattr(api, "calls", None)
                    try:
                        report["odds_refreshed"] += bool(S.refresh_odds(root, api, f, now))
                    finally:
                        # A cache cooldown or a protected request reserve must
                        # not use a slot or delay a fixture we never requested.
                        if before is None or api.calls > before:
                            extra["odds_checks"] += 1
                            attempts.mark(fid)
                continue
            if not score_neutral_leg(row):
                continue
            for side in ("home_team_id", "away_team_id"):
                if not api.ready or extra["team_checks"] >= 4 or kickoff <= S.receipt_time(api, now) + lead:
                    break
                team = f[side]
                cached, _, _ = S.team_history(root, None, "live", team, kickoff, now)
                if len(cached) >= MIN_TEAM_GAMES:
                    continue
                extra["team_checks"] += 1
                _, _, count = S.team_history(root, api, "live", team, kickoff, now)
                extra["new_lists"] += count
                report["new_lists"] += count
        except Exception as exc:
            report["errors"].append({"step": "extra_coverage", "fixture_id": fid,
                                     "type": type(exc).__name__})


def provider_health(ledger, report=None):
    """One honest line per provider: client configured, endpoints answering, endpoints
    outside the plan, endpoints failing; and what V51 actually received this cycle."""
    out = {}
    paused = (report or {}).get("api_football_paused")  # key works; V51 is saving the day's allowance
    refused = (report or {}).get("api_football_refused")  # key works; the provider refuses: quota or rate limit
    configured = {"api_football": bool((report or {}).get("api_football") or paused),
                  "goal_api": bool((report or {}).get("goal_api"))}
    for provider in ("api_football", "goal_api"):
        caps = ledger.capabilities(provider) if ledger is not None else {}
        states = {ep: c["state"] for ep, c in caps.items()}
        if not configured[provider]:
            overall = "not_configured"
        elif provider == "api_football" and paused:
            overall = "paused_daily_limit"
        elif provider == "api_football" and refused:
            overall = "quota_refused"   # today's earlier answers do not make it "working" now
        elif not caps:
            overall = "no_requests_today"
        elif all(v == "working" for v in states.values()):
            overall = "working"
        elif any(v == "working" for v in states.values()):
            overall = "partial"
        else:
            overall = "not_delivering_data"
        out[provider] = {"configured": configured[provider], "overall": overall, "endpoints": caps,
                         "paused_until": (ledger.paused if ledger is not None else {}).get(provider)}
    return out


def _collect_one(root, row, now, api, goal, report, log=None):
    try:
        res = S.collect_leg(root, row["forecast"], now, api=api, goal=goal, job="live",
                            league_id=v50.league_id(row["forecast"]), **({"log": log} if log is not None else {}))
        report["legs"] += 1
        report["new_lists"] += res["new_lists"]
        for part in res["new_parts"]:
            report["new_parts"][part] = report["new_parts"].get(part, 0) + 1
    except Exception as exc:  # noqa: BLE001  one bad leg never stops the rest
        report["errors"].append({"fixture_id": str(row["forecast"]["fixture_id"]), "type": type(exc).__name__})


# --------------------------------------------------------------- freeze

def freeze(*, root=None, now=None, publish=True, collect_evidence=True, environ=None, worldwide=None):
    v = V
    root = Path(root or v.ROOT)
    cutoff, observed = v.capture_clock(now)
    minutes = lock_minutes(environ)
    weights = load_weights(root)
    out = {"checked_at_utc": cutoff.isoformat(), "version": VERSION, "lock_minutes": minutes, "days": {},
           "weights": {k: weights[k] for k in ("params", "half_life", "fitted_through_day", "n", "measured")}}
    universes = _candidates(root, cutoff, worldwide)
    ledger = None
    if collect_evidence:
        ledger, api, goal = _api_clients(root, cutoff, environ)
        account = S.account_status(api)
        out["api_football_account"] = account
        import v55_collection as collection
        mode = out["account_mode"] = collection.account_mode(account, share=LIVE_ACCOUNT_SHARE)
        if publish:
            collection.note_usage(root, cutoff, account, mode=mode)
            if ledger.paused.get("api_football") and ledger.refusals.get("api_football", {}).get("daily") \
                    and (account or {}).get("used_today") is not None and mode != "results_only":
                ledger.resume("api_football")       # the account answers again and has room
        if api is not None and not S.headroom(account, LIVE_ACCOUNT_SHARE):
            # Background work stops. Until 20 Dec 2026 the official pair's own last refresh stopped
            # with it; it now goes on until only the final results' share is left.
            out["api_football_paused"] = f"account used {LIVE_ACCOUNT_SHARE:.0%} of its daily requests"
            if mode == "urgent_only":
                api.urgent_only = True
                api.max_calls = URGENT_CALLS
                ledger.limit["api_football"] = max(ledger.limit["api_football"],
                                                   min(S.MAX_LIMIT, ledger.used("api_football") + URGENT_CALLS))
            else:
                api = None
        # Extra collection shares the existing guarded live client and ledger.
        import v52_coverage as coverage
        expand = (api is not None and not getattr(api, "urgent_only", False) and publish and score_neutral_active(cutoff)
                  and (V.worldwide_enabled(environ) if worldwide is None else worldwide)
                  and str(os.getenv("V52_ENABLED", "")).lower() != "false")
        if expand:
            out["live_allowance"] = coverage.live_allowance(ledger, account, LIVE_ACCOUNT_SHARE)
            coverage.protect_lock(api, out["live_allowance"])
        _urgent_room(api, account)
        report = {"legs": 0, "new_lists": 0, "new_parts": {}, "odds_refreshed": 0, "errors": [],
                  "api_football": api is not None, "goal_api": goal is not None}
        if out.get("api_football_paused"):
            report["api_football_paused"] = out["api_football_paused"]
        if (account or {}).get("error") == "ProviderQuotaError":
            report["api_football_refused"] = True
        # V52 consumes this evidence collector too. Collect the expanded
        # future slate while preserving V51's own ranking/settlement rules.
        collection_universes = universes
        if score_neutral_active(cutoff):
            background = []
            expanded = _candidates(root, cutoff, worldwide, score_neutral=True, background=background)
            # Union both shortlists: expanded worldwide top 12 can displace
            # legacy candidates, which still need their original evidence.
            collection_universes = {}
            for universe in ("big", "world"):
                merged = defaultdict(list)
                for day in sorted(set(universes[universe]) | set(expanded[universe])):
                    by_id = {str(r["forecast"]["fixture_id"]): r
                             for r in universes[universe].get(day, []) + expanded[universe].get(day, [])}
                    merged[day] = list(by_id.values())
                collection_universes[universe] = merged
            if str(os.getenv("V52_ENABLED", "")).lower() != "false":
                collection_universes["background"] = background
        log = collection.Log(root, cutoff, "live") if publish else None
        if log and mode in ("normal", "urgent_only") and api is not None and score_neutral_active(cutoff):
            try:
                import v59_owner_pair     # owner, 22 Dec 2026: a pair named for one day comes first
                report["owner_pair"] = v59_owner_pair.prepare(root, cutoff, api, log)
                report["odds_refreshed"] += report["owner_pair"]["prices"]
            except Exception as exc:  # noqa: BLE001  it can never stop the day's other work
                report["errors"].append({"step": "owner_pair", "type": type(exc).__name__})
        with coverage.reserve_discovery(api, out.get("live_allowance")):
            collect(root, cutoff, collection_universes, weights, api, goal, report, **({"log": log} if log else {}))
        # The official V57 pick's late line-ups: also once only urgent work may run (they are
        # the official pair's requests now); ``collect`` keeps its own priority room.
        if log and mode in ("normal", "urgent_only") and api is not None and score_neutral_active(cutoff):
            try:
                import v57_big_five   # owner, 21 Dec 2026: the official five is big-league only
                report["late_team_checks"] = v57_big_five.collect(root, cutoff, api, log, account)
            except Exception as exc:  # An optional late check cannot prevent a lock.
                report["errors"].append({"step": "late_team_checks", "type": type(exc).__name__})
        if log and mode == "normal" and api is not None:
            try:
                import v60_ahead          # big-league matches of the coming days, for the agents' research
                report["ahead"] = v60_ahead.collect(root, cutoff, api, account, log)
            except Exception as exc:  # noqa: BLE001
                report["errors"].append({"step": "ahead", "type": type(exc).__name__})
            try:
                import v65_week           # prices of the coming week, for V65's favourites and its choice of a pair
                report["week"] = v65_week.collect(root, cutoff, api, account)
            except Exception as exc:  # noqa: BLE001
                report["errors"].append({"step": "week", "type": type(exc).__name__})
            try:
                import v65_1_collect      # last of all: a few requests for the private shadow's own pair, capped a day
                report["shadow_pair"] = v65_1_collect.collect(root, cutoff, api, account, log, goal=goal)
            except Exception as exc:  # noqa: BLE001  an experiment can never stop the live work
                report["errors"].append({"step": "shadow_pair", "type": type(exc).__name__})
        if log:
            log.save()
        if expand and out["live_allowance"]["can_expand"]:
            try:
                report["additional_leagues"] = coverage.collect_reserved(
                    root, api, cutoff, timedelta(minutes=minutes), out["live_allowance"])
            except Exception as exc:  # A missing optional market must never delay publication.
                report["errors"].append({"step": "additional_leagues", "type": type(exc).__name__})
        ledger.save()
        if publish and score_neutral_active(cutoff):
            # Every match about to lock gets current prices, not only the official pair.
            try:
                import v54_prices
                out["price_checks"] = v54_prices.run(
                    root, cutoff, timedelta(minutes=minutes), account=account, environ=environ,
                    spent=getattr(api, "calls", 0) or 0,
                    worldwide=V.worldwide_enabled(environ) if worldwide is None else worldwide)
                report["odds_refreshed"] += out["price_checks"].get("saved", 0)
            except Exception as exc:  # noqa: BLE001  a price check never stops a lock
                report["errors"].append({"step": "price_checks", "type": type(exc).__name__})
        out["collection"] = report
        out["requests"] = ledger.summary()
        out["collection_health"] = {
            "api_football_account": account, "v51_headroom": out["requests"]["headroom"],
            "endpoint_errors": out["requests"]["endpoint_errors"], "paused_until": out["requests"]["paused_until"],
            "priority_legs_refreshed": report.get("priority_legs", 0), "stopped": report.get("stopped"),
            # v5: each provider judged per endpoint. A provider whose key works and whose
            # fixtures match is NOT reported as delivering data unless its data endpoints answer.
            "providers": provider_health(ledger, report)}
        if report["odds_refreshed"]:
            universes = _candidates(root, cutoff, worldwide)
    base = root / v.OUT_NAME
    out["world_days"] = {}
    slates = Slates(root, worldwide)
    grace = timedelta(minutes=grace_minutes(environ))
    out["grace_minutes"] = int(grace.total_seconds() // 60)
    try:
        out["games"] = board(root, cutoff, observed, weights, minutes, publish=publish, worldwide=worldwide,
                             grace=grace, slates=slates)
    except Exception as exc:  # noqa: BLE001  the game board never blocks the double
        out["games"] = {"error": type(exc).__name__, "detail": str(exc)[:300]}
    days_seen = {(u, d) for u in ("big", "world") for d in universes[u]}
    days_seen |= {(u, d) for u in ("big", "world") for d in _open_days(base, u)}
    for universe, day in sorted(days_seen):
        target = out["days"] if universe == "big" else out["world_days"]
        target[day] = decide_day(root, slates, universe, day, cutoff, observed, minutes, grace,
                                 publish=publish)
    return out


# --------------------------------------------------------------- shared decision cutoff

class Slates:
    """As-of candidate slates, weights and leg models, memoised for one run.

    Everything is read as of the instant asked for: forecasts and bookmaker
    quotes received by then (``V.candidate_rows``), evidence received by then
    (``S.evidence``) and the weights fitted by then (``load_weights``).
    """

    def __init__(self, root, worldwide=None):
        self.root, self.worldwide = Path(root), worldwide
        self._rows, self._all, self._models, self._weights = {}, {}, {}, {}

    def rows_at(self, at):
        if at not in self._rows:
            self._rows[at] = _candidates(self.root, at, self.worldwide)
        return self._rows[at]

    def all_rows_at(self, at):
        if at not in self._all:
            self._all[at] = V.candidate_rows(self.root, at, worldwide=self.worldwide)
        return self._all[at]

    def weights(self, at):
        if at not in self._weights:
            self._weights[at] = load_weights(self.root, as_of=at)
        return self._weights[at]

    def model(self, row, at):
        key = (str(row["forecast"]["fixture_id"]), at)
        if key not in self._models:
            self._models[key] = leg_model(self.root, row, at, self.weights(at))
        return self._models[key]


def day_window(day, minutes):
    """(earliest, latest) possible lock instant for a Sydney day's games."""
    local_start = datetime.fromisoformat(day).replace(tzinfo=V.SYDNEY)
    local_end = local_start + timedelta(days=1)
    lead = timedelta(minutes=minutes)
    return (local_start.astimezone(timezone.utc) - lead,
            local_end.astimezone(timezone.utc) - lead)


def _kickoff(model):
    return V.utc(model["row"]["forecast"]["kickoff_utc"])


def _big_game(model):
    return v50.is_big(model["row"])


def rank_single(models):
    """The one-game pick: big games with core evidence, by the chance of their seven
    most likely scores (ties by fixture id)."""
    out = []
    for m in models:
        if not m.get("core_evidence") or not _big_game(m):
            continue
        top = _top_list([[float(x) for x in r] for r in m["matrix"]])
        out.append((sum(x["probability"] for x in top), m, top))
    out.sort(key=lambda r: (-r[0], str(r[1]["row"]["forecast"]["fixture_id"])))
    return out


def evaluate_instant(slates, universe, day, at, minutes):
    """The live selection policy at one scheduled cutoff ``at``.

    Candidates: the day's games whose own lock (kickoff - ``minutes``) is not
    before ``at``, priced and modelled with inputs received by ``at``. The pick
    is decided at ``at`` when the top-ranked choice locks exactly then.
    """
    lead = timedelta(minutes=minutes)
    pool = "big" if universe == SINGLE_UNIVERSE else universe
    rows = [r for r in slates.rows_at(at)[pool].get(day, []) if V.utc(r["forecast"]["kickoff_utc"]) - lead >= at]
    models = [slates.model(r, at) for r in rows]
    if universe == SINGLE_UNIVERSE:
        ranked = rank_single(models)
        members = [ranked[0][1]] if ranked else []
        loose = bool(models)
    else:
        ranked = rank_pairs(models)
        members = list(ranked[0][1:3]) if ranked else []
        loose = bool(rank_pairs(models, require_core=False)) if not ranked else True
    top_lock = min(_kickoff(m) for m in members) - lead if members else None
    return {"at": at, "decided": top_lock == at, "ranked": ranked, "models": models,
            "top_lock": top_lock, "candidates": len(models), "pairs_without_core": loose and not ranked}


def lock_instants(slates, universe, day, after, until, minutes):
    """Every scheduled lock instant in (after, until] of the day's candidate games,
    found from slates as of ``after``, every SCAN_STEP and ``until``."""
    pool = "big" if universe == SINGLE_UNIVERSE else universe
    lead = timedelta(minutes=minutes)
    times, t = [], after
    while t < until:
        times.append(t)
        t += SCAN_STEP
    times.append(until)
    found = set()
    for t in times:
        for r in slates.rows_at(t)[pool].get(day, []):
            lock = V.utc(r["forecast"]["kickoff_utc"]) - lead
            if after < lock <= until:
                found.add(lock)
    return sorted(found)


def _log_path(root, universe, day):
    return S.base(root) / DECISIONS / f"{universe}_{day}.json"


def walk_day(slates, universe, day, now, minutes, log, instants=None):
    """Examine the day's lock instants up to ``now`` in order; stop at the decision.

    ``log`` (examined instants) only saves work: the walk gives the same answer
    without it because every instant is evaluated as of itself. ``instants``
    (research replays) may list extra candidate instants: evaluating an
    instant at which nothing locks changes nothing, so a superset of the live
    instants gives the live decision.
    """
    first, last = day_window(day, minutes)
    if now < first:
        return {"state": "waiting"}
    after = V.utc(log["examined_through_utc"]) if log.get("examined_through_utc") else first - timedelta(microseconds=1)
    until = min(now, last)
    if instants is not None:
        todo = sorted(t for t in set(instants) if after < t <= until)
    else:
        todo = lock_instants(slates, universe, day, after, until, minutes) if now > after else []
    for at in todo:
        res = evaluate_instant(slates, universe, day, at, minutes)
        log.setdefault("instants", []).append({"at_utc": at.isoformat(), "decided": res["decided"],
                                               "candidates": res["candidates"],
                                               "top_lock_utc": res["top_lock"].isoformat() if res["top_lock"] else None,
                                               "pairs_without_core": res["pairs_without_core"]})
        if res["decided"]:
            return {"state": "decided", "at": at, "result": res}
        log["examined_through_utc"] = at.isoformat()
    log["examined_through_utc"] = max(after, min(now, last)).isoformat()
    return {"state": "closed" if now >= last else "waiting"}


def _outcome_path(base, universe, day):
    return base / OUTCOME_DIR / universe / f"{day}.json"


def _record_dir(universe):
    return {"big": SET_DIR, "world": WORLD_DIR, SINGLE_UNIVERSE: SINGLE_DIR}[universe]


def _open_days(base, universe):
    """Days with a decision log still open (so a day is finished even once its games left the slate)."""
    out = set()
    for path in (base / "v51" / DECISIONS).glob(f"{universe}_*.json"):
        day = path.stem.split("_", 1)[1]
        if not (base / _record_dir(universe) / f"{day}.json").exists() and not _outcome_path(base, universe, day).exists():
            out.add(day)
    return out


def _write_outcome(base, universe, day, body, cutoff):
    rec = {"version": VERSION, "universe": universe, "sydney_date": day, "official": False,
           "written_at_utc": V.utc(cutoff).isoformat(), **body}
    rec = json.loads(json.dumps(rec, allow_nan=False))
    rec["record_sha256"] = V.digest(rec)
    return V._once(_outcome_path(base, universe, day), rec)


def _preview(slates, universe, day, now, minutes):
    lead = timedelta(minutes=minutes)
    pool = "big" if universe == SINGLE_UNIVERSE else universe
    rows = [r for r in slates.rows_at(now)[pool].get(day, []) if V.utc(r["forecast"]["kickoff_utc"]) - lead > now]
    models = [slates.model(r, now) for r in rows]
    return models, (rank_single(models) if universe == SINGLE_UNIVERSE else rank_pairs(models))


def _freeze_pair_body(root, day, ranked, cutoff, weights, minutes):
    """Lock-only body hook; the ordinary V51 path is identical to its preview."""
    return _body(root, day, ranked, cutoff, weights, minutes)


def decide_day(root, slates, universe, day, now, observed, minutes, grace, *, publish=True):
    """One universe's pick for one Sydney day under the shared-cutoff rule.

    * Before the decision: a preview, with the instant it will lock.
    * At the decision instant C (the top pair's first kickoff minus ``minutes``),
      the record is written with inputs received by C only, if publication
      happens by C + ``grace``; otherwise a missed lock is recorded instead.
    * A day whose lock window closes without a decision records no pick.
    Records already written (v3's included) are never touched.
    """
    root = Path(root)
    base = root / V.OUT_NAME
    path = base / _record_dir(universe) / f"{day}.json"
    if path.exists():
        return {"status": "already_frozen"}
    outcome = _outcome_path(base, universe, day)
    if outcome.exists():
        return {"status": (S._read(outcome) or {}).get("status", "outcome_recorded")}
    if day < REGISTERED_FROM_DAY:
        return {"status": "before_registration"}
    log_path = _log_path(root, universe, day)
    log = S._read(log_path) or {}
    before = json.dumps(log, sort_keys=True)
    walk = walk_day(slates, universe, day, now, minutes, log)
    if publish and json.dumps(log, sort_keys=True) != before:
        S._write(log_path, log)
    summary = {"games": len(slates.rows_at(now)[("big" if universe == SINGLE_UNIVERSE else universe)].get(day, []))}
    if walk["state"] == "decided":
        at, res = walk["at"], walk["result"]
        summary.update({"decision_cutoff_utc": at.isoformat(), "eligible": len(res["ranked"])})
        if now > at + grace:
            summary["status"] = "missed_lock"
            members = [res["ranked"][0][1]] if universe == SINGLE_UNIVERSE else list(res["ranked"][0][1:3])
            if publish:
                _write_outcome(base, universe, day, {
                    "status": "missed_lock", "decision_cutoff_utc": at.isoformat(),
                    "grace_minutes": int(grace.total_seconds() // 60), "first_run_after_cutoff_utc": now.isoformat(),
                    "fixture_ids": [str(m["row"]["forecast"]["fixture_id"]) for m in members],
                    "note": "Not published within the grace period; never graded or counted as a pick."}, now)
            return summary
        if not publish:
            summary["status"] = "decided_not_published"
            return summary
        predicted = observed()
        if universe == SINGLE_UNIVERSE:
            body = _single_body(root, day, res, at, slates.weights(at), minutes)
        else:
            body = _freeze_pair_body(root, day, res["ranked"], at, slates.weights(at), minutes)
            body["universe"] = universe
            # v5: one source of truth for what this record is (model_identity). The website's
            # daily double since 12 Dec 2026 is V51 big; v4 records still say official=false.
            body["official"] = MI.is_production(universe, day)
            body["model_identity"] = MI.record_identity(universe, day, VERSION)
            if universe == "world":
                body["mode"] = MODE + "_worldwide"
                body["rule"] = RULE.replace("Big games only (UEFA club competitions and the top five European leagues)",
                                            f"Every priced senior league game (the {WORLD_LEGS} most concentrated a day)")
        kickoffs = [V.utc(f["kickoff_utc"]) for f in (body.get("fixtures") or [body["fixture"]])]
        if predicted > at + grace:
            # The run started inside the grace period but finished after it: a missed lock.
            summary["status"] = "missed_lock"
            members = [res["ranked"][0][1]] if universe == SINGLE_UNIVERSE else list(res["ranked"][0][1:3])
            _write_outcome(base, universe, day, {
                "status": "missed_lock", "decision_cutoff_utc": at.isoformat(),
                "grace_minutes": int(grace.total_seconds() // 60), "first_run_after_cutoff_utc": now.isoformat(),
                "publication_attempt_utc": predicted.isoformat(),
                "fixture_ids": [str(m["row"]["forecast"]["fixture_id"]) for m in members],
                "note": "Publication finished after the grace period; never graded or counted as a pick."}, now)
            return summary
        if any(k - predicted <= V.MIN_LEAD for k in kickoffs):
            summary["status"] = "decision_expired"
            return summary
        record = {**body, "status": "frozen", "official_frozen": True, "prospective": True,
                  "cutoff_utc": at.isoformat(), "decision_cutoff_utc": at.isoformat(),
                  "predicted_at_utc": predicted.isoformat(),
                  "predicted_at_sydney": predicted.astimezone(V.SYDNEY).strftime("%Y-%m-%d %H:%M"),
                  "published_minutes_after_cutoff": round((predicted - at).total_seconds() / 60.0, 2),
                  "grace_minutes": int(grace.total_seconds() // 60),
                  "locked_by": "v51_shared_decision_cutoff", "locks_at_utc": at.isoformat()}
        record = json.loads(json.dumps(record, allow_nan=False))
        record["record_sha256"] = V.digest(record)
        summary["status"] = "frozen" if V._once(path, record) else "already_frozen"
        if universe != SINGLE_UNIVERSE:
            summary["frozen"] = {"fixtures": [f"{f['home_team']} v {f['away_team']}" for f in record["fixtures"]],
                                 "five": [f"{x['score1']} & {x['score2']}" for x in record["five"]["lines"]],
                                 "estimated_coverage": record["five"]["estimated_coverage"]}
        return summary
    if walk["state"] == "closed":
        loose = any(x.get("pairs_without_core") for x in log.get("instants") or [])
        status = "no_pick_insufficient_evidence" if loose else "no_eligible_pair"
        summary["status"] = status
        if publish:
            _write_outcome(base, universe, day, {"status": status, "instants_examined": len(log.get("instants") or []),
                                                 "note": "No eligible choice locked in the day's lock window."}, now)
        return summary
    models, ranked = _preview(slates, universe, day, now, minutes)
    summary["eligible_now"] = len(ranked)
    summary["games_with_core_evidence"] = sum(bool(m["core_evidence"]) for m in models)
    if not ranked:
        summary["status"] = ("no_pick_insufficient_evidence_yet" if models and universe != SINGLE_UNIVERSE
                             and rank_pairs(models, require_core=False) else "no_eligible_pair_yet")
        return summary
    lead = timedelta(minutes=minutes)
    if universe == SINGLE_UNIVERSE:
        chance, m, top = ranked[0]
        f = m["row"]["forecast"]
        summary.update({"status": "preview", "locks_at_utc": (_kickoff(m) - lead).isoformat(),
                        "preview": {"fixture_id": str(f["fixture_id"]), "home_team": f["home_team"],
                                    "away_team": f["away_team"], "kickoff_utc": _kickoff(m).isoformat(),
                                    "competition": f.get("competition"), "league_id": v50.league_id(f),
                                    "top": [[x["score"], round(x["probability"], 4)] for x in top],
                                    "chance": round(chance, 4)}})
        return summary
    body = _body(root, day, ranked, now, slates.weights(now), minutes)
    lock = min(V.utc(f["kickoff_utc"]) for f in body["fixtures"]) - lead
    summary.update({"status": "preview", "locks_at_utc": lock.isoformat(), "eligible_pairs": len(ranked),
                    "preview": {"fixtures": [{"home_team": f["home_team"], "away_team": f["away_team"],
                                              "kickoff_utc": f["kickoff_utc"], "fixture_id": f["fixture_id"],
                                              "competition": f.get("competition"),
                                              "league_id": f.get("league_id"),
                                              "top_scores": f["v51_prediction"]["top_scores"][:5],
                                              "bookmakers": f.get("bookmakers"),
                                              "prices_observed_utc": f.get("prices_observed_utc"),
                                              "market_quality": f.get("market_quality"),
                                              "evidence": f["v51_evidence"]} for f in body["fixtures"]],
                                "five": body["five"], "ten_extra_lines": body["ten"]["lines"][5:],
                                "eligible_pairs": body["eligible_pairs"], "locks_at_utc": lock.isoformat()}})
    return summary


def _single_body(root, day, res, at, weights, minutes):
    chance, m, top = res["ranked"][0]
    leg = V._leg(m["row"])
    leg.pop("calibrated_grid", None)
    leg.pop("top_scores", None)
    leg["league_id"] = v50.league_id(m["row"]["forecast"])
    game = S._read(Path(root) / V.OUT_NAME / GAME_DIR / day / f"{leg['fixture_id']}.json") or {}
    return {"version": VERSION, "mode": "v51_one_game_seven", "sydney_date": day, "fixture": leg,
            "game_record_sha256": game.get("record_sha256") if game.get("cutoff_utc") == at.isoformat() else None,
            "seven": {"lines": top, "estimated_coverage": round(chance, 6)},
            "v51_grid": [[round(float(x), 6) for x in r] for r in m["matrix"]],
            "v51_inputs": leg_inputs(root, m, at), "candidates": len(res["ranked"]),
            "lock_minutes_before_kickoff": minutes,
            "weights": {k: weights[k] for k in ("file_sha256", "fitted_at_utc", "measured")}}


# --------------------------------------------------------------- every game and the one-game pick

def _compact_evidence(model):
    info, ev = model["info"], model["evidence"]
    return {"evidence_quality": {k: model["quality"][k] for k in ("score", "label", "missing")},
            "core_evidence": model["core_evidence"], "sources_with_weight": model["used"],
            "win_draw_win": {**(info.get("win_draw_win") or {}), "v51_final": _wdw(model["matrix"])},
            "history_expected_goals": (info.get("history") or {}).get("expected_goals"),
            "venue_expected_goals": (info.get("venue") or {}).get("expected_goals"),
            "head_to_head_meetings": (info.get("head_to_head") or {}).get("meetings_found", 0),
            "team_games": ev["team_games"],
            "injuries_missing": [ev["injuries"].get("home_missing", 0), ev["injuries"].get("away_missing", 0)]
            if injury_covered(ev["injuries"]) else None,
            "injury_status": ev["injuries"].get("status"),
            "lineups_confirmed": bool(ev["lineups"].get("found"))}


def _top_list(grid, n=SEVEN):
    cells = sorted(((float(grid[h][a]), (h, a)) for h in range(len(grid)) for a in range(len(grid[h]))),
                   reverse=True)[:n]
    return [{"score": f"{h}-{a}", "probability": round(p, 6)} for p, (h, a) in cells]


def _game_body(model, minutes):
    leg = V._leg(model["row"])
    leg.pop("calibrated_grid", None)
    leg.pop("top_scores", None)
    leg["league_id"] = v50.league_id(model["row"]["forecast"])
    leg["big"] = bool(_big_game(model))
    return {"version": VERSION, "mode": "v51_every_game", "sydney_date": V.sydney_day(leg["kickoff_utc"]),
            "fixture": leg, "v51_prediction": _prediction(model, SEVEN),
            "v51_grid": [[round(float(x), 6) for x in row] for row in model["matrix"]],
            "market_grid": [[round(float(x), 6) for x in row] for row in model["market"]],
            "evidence": _compact_evidence(model), "lock_minutes_before_kickoff": minutes}


def _locked(record, cutoff, predicted):
    record = {**record, "status": "frozen", "prospective": True, "cutoff_utc": cutoff.isoformat(),
              "predicted_at_utc": predicted.isoformat(),
              "predicted_at_sydney": predicted.astimezone(V.SYDNEY).strftime("%Y-%m-%d %H:%M")}
    record = json.loads(json.dumps(record, allow_nan=False))
    record["record_sha256"] = V.digest(record)
    return record


def _preview_entry(model):
    f = model["row"]["forecast"]
    pred = _prediction(model, SEVEN)
    return {"fixture_id": str(f["fixture_id"]), "day": V.sydney_day(f["kickoff_utc"]),
            "kickoff_utc": V.utc(f["kickoff_utc"]).isoformat(), "home_team": f["home_team"],
            "away_team": f["away_team"], "competition": f.get("competition"),
            "league_id": v50.league_id(f), "big": bool(_big_game(model)),
            "top": [[x["score"], round(x["probability"], 4)] for x in pred["top_scores"]],
            "hda": [round(pred["home_win"], 4), round(pred["draw"], 4), round(pred["away_win"], 4)],
            "core": model["core_evidence"], "quality": model["quality"]["label"],
            "locks_at_utc": (V.utc(f["kickoff_utc"]) - timedelta(minutes=lock_minutes())).isoformat()}


def board(root, cutoff, observed, weights, minutes, *, publish=True, worldwide=None, grace=None, slates=None):
    """V51 scores for every priced game, and each day's one-game pick.

    Every game: a preview until its own lock (kickoff - ``minutes``); at the lock
    it is written once from inputs received by the lock, if that happens within
    the grace period, else a missed game lock is recorded. The one-game pick
    follows the same shared-cutoff rule as the double (``decide_day``).
    ``weights`` is kept for callers; each lock uses the weights in force at it.
    """
    root = Path(root)
    base = root / V.OUT_NAME
    grace = timedelta(minutes=DEFAULT_GRACE_MINUTES) if grace is None else grace
    slates = slates or Slates(root, worldwide)
    lead = timedelta(minutes=minutes)
    report = {"games": 0, "locked_now": 0, "already_locked": 0, "previews": 0, "missed_now": 0, "single": {}}
    preview, single_preview = [], {}
    for row in slates.all_rows_at(cutoff):
        f = row["forecast"]
        kickoff = V.utc(f["kickoff_utc"])
        if not row.get("probs") or kickoff - cutoff <= V.MIN_LEAD:
            continue
        report["games"] += 1
        day = V.sydney_day(kickoff)
        fid = str(f["fixture_id"])
        path = base / GAME_DIR / day / f"{fid}.json"
        missed = base / GAME_MISSED_DIR / day / f"{fid}.json"
        lock = kickoff - lead
        if path.exists() or missed.exists():
            report["already_locked"] += 1
            continue
        if cutoff < lock:
            preview.append(_preview_entry(slates.model(row, cutoff)))
            report["previews"] += 1
            continue
        if not publish:
            continue
        if cutoff > lock + grace:
            rec = {"version": VERSION, "status": "missed_lock", "fixture_id": fid, "sydney_date": day,
                   "decision_cutoff_utc": lock.isoformat(), "first_run_after_cutoff_utc": cutoff.isoformat(),
                   "grace_minutes": int(grace.total_seconds() // 60)}
            rec["record_sha256"] = V.digest(rec)
            report["missed_now"] += bool(V._once(missed, rec))
            continue
        at_lock = next((r for r in slates.all_rows_at(lock) if str(r["forecast"]["fixture_id"]) == fid
                        and r.get("probs")), None)
        if at_lock is None:      # not priced or not modelled by the lock: nothing honest to publish
            rec = {"version": VERSION, "status": "not_priced_at_lock", "fixture_id": fid, "sydney_date": day,
                   "decision_cutoff_utc": lock.isoformat()}
            rec["record_sha256"] = V.digest(rec)
            report["missed_now"] += bool(V._once(missed, rec))
            continue
        model = slates.model(at_lock, lock)
        predicted = observed()
        if kickoff - predicted <= V.MIN_LEAD or predicted > lock + grace:
            continue
        body = {**_game_body(model, minutes), "locks_at_utc": lock.isoformat(),
                "v51_inputs": leg_inputs(root, model, lock),
                "weights": {k: slates.weights(lock)[k] for k in ("file_sha256", "fitted_at_utc", "measured")}}
        record = _locked(body, lock, predicted)
        report["locked_now"] += bool(V._once(path, record))
    days = sorted(set(slates.rows_at(cutoff)["big"]) | _open_days(base, SINGLE_UNIVERSE))
    for day in days:
        if day < WEBSITE_FROM_DAY:
            continue
        summary = decide_day(root, slates, SINGLE_UNIVERSE, day, cutoff, observed, minutes, grace, publish=publish)
        report["single"][day] = summary["status"]
        if summary.get("status") == "preview":
            single_preview[day] = {**summary["preview"], "locks_at_utc": summary["locks_at_utc"]}
    preview.sort(key=lambda g: (g["kickoff_utc"], g["fixture_id"]))
    content = {"version": VERSION, "games": preview, "single": single_preview}
    path = S.base(root) / PREVIEW_FILE
    old = S._read(path) or {}
    if publish and {k: old.get(k) for k in content} != content:
        S._write(path, {**content, "updated_at_utc": cutoff.isoformat()})
        report["preview_written"] = True
    return report


def grade_games(root, cutoff, finals=None, *, from_day=WEBSITE_FROM_DAY):
    """Locked V51 game predictions with the verified 90-minute score (None until known)."""
    root = Path(root)
    finals = V._results(root) if finals is None else finals
    out = []
    for path in sorted((root / V.OUT_NAME / GAME_DIR).glob("*/*.json")):
        if path.parent.name < from_day:
            continue
        rec = S._read(path)
        try:
            body = {k: v for k, v in rec.items() if k != "record_sha256"}
            leg = rec["fixture"]
            if V.digest(body) != rec["record_sha256"] or not V.utc(rec["predicted_at_utc"]) < V.utc(leg["kickoff_utc"]):
                continue
        except (TypeError, KeyError, ValueError):
            continue
        import v51_settle
        state = v51_settle.leg_state(root, leg, rec["predicted_at_utc"], finals, cutoff)
        final = "void" if state["state"] == "void" else state["score"]
        out.append({"record": rec, "final": final, "leg_state": state})
    return out


def grade_singles(root, cutoff, finals=None):
    root = Path(root)
    finals = V._results(root) if finals is None else finals
    rows = []
    for path in sorted((root / V.OUT_NAME / SINGLE_DIR).glob("*.json")):
        rec = S._read(path)
        try:
            body = {k: v for k, v in rec.items() if k != "record_sha256"}
            leg = rec["fixture"]
            if (V.digest(body) != rec["record_sha256"] or rec["sydney_date"] != path.stem
                    or not V.utc(rec["predicted_at_utc"]) < V.utc(leg["kickoff_utc"])):
                continue
        except (TypeError, KeyError, ValueError):
            continue
        import v51_settle
        state = v51_settle.leg_state(root, leg, rec["predicted_at_utc"], finals, cutoff)
        void = state["state"] == "void"
        final = state["score"]
        lines = [x["score"] for x in rec["seven"]["lines"]]
        hit = None if void or final is None else final in lines
        rows.append({"day": path.stem, "fixture": {k: leg.get(k) for k in ("fixture_id", "home_team", "away_team",
                                                                             "kickoff_utc", "competition")},
                     "actual_score": final, "status": "void" if void else "verified" if hit is not None else "pending",
                     "seven": {"hit": hit, "lines": lines, "estimated_coverage": rec["seven"]["estimated_coverage"]},
                     "record": rec})
    settled = [r for r in rows if r["status"] == "verified"]
    return {"rows": rows, "verified": len(settled), "hits": sum(r["seven"]["hit"] for r in settled),
            "expected_hits_from_model": round(sum(r["seven"]["estimated_coverage"] for r in settled), 3)}


def game_summary(graded):
    """Exact score (top pick), seven scores and win/draw/loss on locked, verified V51 games."""
    done = [g for g in graded if g["final"] not in (None, "void")]
    if not done:
        return {"verified": 0}
    top1 = sum(g["record"]["v51_prediction"]["top_scores"][0]["score"] == g["final"] for g in done)
    seven = sum(g["final"] in [x["score"] for x in g["record"]["v51_prediction"]["top_scores"]] for g in done)
    def pick(p):
        return max(("home", p["home_win"]), ("draw", p["draw"]), ("away", p["away_win"]), key=lambda x: x[1])[0]
    def real(s):
        h, a = map(int, s.split("-"))
        return "home" if h > a else "away" if h < a else "draw"
    wdl = sum(pick(g["record"]["v51_prediction"]) == real(g["final"]) for g in done)
    return {"verified": len(done), "exact_top_score_hits": top1, "seven_score_hits": seven,
            "win_draw_win_correct": wdl,
            "expected_top_score_hits": round(sum(g["record"]["v51_prediction"]["top_scores"][0]["probability"]
                                                 for g in done), 2)}


# --------------------------------------------------------------- grading

def _coverage(root, folder=SET_DIR):
    legs = []
    for path in sorted((Path(root) / V.OUT_NAME / folder).glob("*.json")):
        rec = S._read(path) or {}
        legs += [f.get("v51_evidence") or {} for f in rec.get("fixtures") or []]
    if not legs:
        return None
    def share(pred):
        return round(sum(1 for e in legs if pred(e)) / len(legs), 3)
    return {"legs": len(legs),
            "history_100_plus_games_each": share(lambda e: min((e.get("team_games") or {}).values() or [0]) >= 100),
            "head_to_head": share(lambda e: (e.get("head_to_head_meetings") or 0) > 0),
            "injuries": share(lambda e: (e.get("injuries") or {}).get("found")),
            "lineups_at_lock": share(lambda e: (e.get("lineups") or {}).get("found")),
            "api_football_prediction": share(lambda e: e.get("api_football_prediction")),
            "goal_api_matched": share(lambda e: (e.get("goal_api") or {}).get("matched")),
            "xg": share(lambda e: e.get("xg"))}


UNLIKELY = 0.03     # a real score the model gave under 3%: mostly the randomness of exact scores


def investigate(root, rows, cutoff, folder=SET_DIR):
    """After every settled V51 pick: what was predicted, what happened, and why it missed."""
    out, legs_seen = [], []
    for row in rows:
        if row["status"] != "verified":
            continue
        rec = S._read(Path(root) / V.OUT_NAME / folder / f"{row['day']}.json") or {}
        legs = []
        for leg, score in zip(rec.get("fixtures") or [], row["actual_scores"]):
            h, a = map(int, score.split("-"))
            grid, market = leg.get("v51_grid"), leg.get("market_grid")
            entry = {"match": f"{leg['home_team']} v {leg['away_team']}", "actual": score}
            if grid:
                cells = sorted(((grid[i][j], (i, j)) for i in range(M.G) for j in range(M.G)), reverse=True)
                cap = (min(h, M.G - 1), min(a, M.G - 1))
                prob = grid[cap[0]][cap[1]]
                entry.update({"v51_probability": round(prob, 6),
                              "rank": 1 + [c for _, c in cells].index(cap),
                              "market_probability": round(market[cap[0]][cap[1]], 6) if market else None})
                eg = (leg.get("v51_prediction") or {}).get("expected_goals") or [None, None]
                entry["goal_error"] = [round(h - eg[0], 2), round(a - eg[1], 2)] if None not in eg else None
            ev = leg.get("v51_evidence") or {}
            entry["lineups_at_lock"] = (ev.get("lineups") or {}).get("found")
            entry["evidence_quality"] = (ev.get("evidence_quality") or {}).get("label")
            events = (S.latest_part(root, leg["fixture_id"], "events", cutoff) or {}).get("events") or []
            entry["red_cards"] = sum(1 for e in events if e.get("type") == "Card" and "Red" in str(e.get("detail")))
            entry["penalties"] = sum(1 for e in events if e.get("type") == "Goal" and "Penalty" in str(e.get("detail")))
            entry["own_goals"] = sum(1 for e in events if e.get("type") == "Goal" and "Own" in str(e.get("detail")))
            legs.append(entry)
            legs_seen.append(entry)
        if not legs:
            continue
        if row["five"]["hit"]:
            why = "hit"
        elif all(e.get("rank") and e["rank"] <= 5 for e in legs):
            why = "pair_combination_miss"        # each real score was in its game's top five
        elif any(e.get("v51_probability") is not None and e["v51_probability"] < UNLIKELY for e in legs):
            why = "unlikely_score"               # mostly the randomness of exact scores
        else:
            why = "outside_top_lines"            # a candidate modelling error
        flags = [f for f, test in (("red_card", lambda e: e.get("red_cards")), ("penalty", lambda e: e.get("penalties")),
                                   ("own_goal", lambda e: e.get("own_goals")),
                                   ("no_lineups_at_lock", lambda e: e.get("lineups_at_lock") is False),
                                   ("low_evidence", lambda e: e.get("evidence_quality") == "low"))
                 if any(test(e) for e in legs)]
        out.append({"day": row["day"], "result": why, "flags": flags, "legs": legs})
    probs = [(max(e["v51_probability"], 1e-9), max(e["market_probability"], 1e-9)) for e in legs_seen
             if e.get("v51_probability") is not None and e.get("market_probability") is not None]
    import math as _m
    return {"picks": out, "by_result": {k: sum(1 for x in out if x["result"] == k)
                                       for k in ("hit", "pair_combination_miss", "unlikely_score", "outside_top_lines")},
            "real_scores_log_probability": None if not probs else {
                "games": len(probs), "v51": round(sum(_m.log(p) for p, _ in probs) / len(probs), 4),
                "market": round(sum(_m.log(q) for _, q in probs) / len(probs), 4)}}


def evaluate(*, root=None, now=None, publish_reports=True):
    root = Path(root or V.ROOT)
    cutoff = V.utc(now or datetime.now(timezone.utc))
    finals = V._results(root)
    out = _evaluate_dir(root, cutoff, finals, SET_DIR)
    world = _evaluate_dir(root, cutoff, finals, WORLD_DIR)
    out["worldwide"] = {k: world[k] for k in ("rows", "five", "ten", "head_to_head", "pending_sets",
                                               "void_sets", "invalid_records", "failure_investigation",
                                               "outcomes", "slates", "shadow_challengers")}
    try:
        import v51_failures
        out["failure_reports_written"] = v51_failures.write_reports(
            root, cutoff, {"big": out["rows"], "world": world["rows"]}, publish=publish_reports)
    except Exception as exc:  # noqa: BLE001  an investigation never blocks grading
        out["failure_reports_written"] = {"error": type(exc).__name__, "detail": str(exc)[:200]}
    singles = grade_singles(root, cutoff, finals)
    out["single"] = {**{k: singles[k] for k in ("verified", "hits", "expected_hits_from_model")},
                     "rows": [{k: v for k, v in r.items() if k != "record"} for r in singles["rows"]]}
    out["games"] = game_summary(grade_games(root, cutoff, finals, from_day="0000"))
    return out


def _evaluate_dir(root, cutoff, finals, folder):
    import v51_settle
    rows, invalid = v51_settle.grade_pair_dir(root, folder, cutoff, finals)
    universe = "big" if folder == SET_DIR else "world"
    missed = v51_settle.outcomes(root, universe)
    official, _ = v49._grade_dir(root, v48.SET_DIR, cutoff, finals)
    same = {r["day"]: r for r in official}
    both = [r for r in rows if r["day"] in same and r["status"] == same[r["day"]]["status"] == "verified"]
    today = V.sydney_day(cutoff)
    return {"mode": MODE, "version": VERSION, "registered_from_day": REGISTERED_FROM_DAY,
            "official": MI.is_production(universe, today),
            "model_identity": MI.identity(root, today, VERSION) if universe == "big" else
            {"role": "comparison", "production": False},
            "rows": rows, "five": v48._summary(rows, "five"), "ten": v48._summary(rows, "ten"),
            "head_to_head": {name: {"days": len(both), "v51_wins": sum(bool(r[name]["hit"]) for r in both),
                                    "official_wins": sum(bool(same[r["day"]][name]["hit"]) for r in both)}
                             for name in v48.BETS},
            "evidence_coverage": _coverage(root, folder),
            "failure_investigation": investigate(root, rows, cutoff, folder),
            "pending_sets": sum(r["status"] == "pending" for r in rows),
            "void_sets": sum(r["status"] == "void" for r in rows), "invalid_records": invalid,
            "outcomes": {day: {k: rec.get(k) for k in ("status", "decision_cutoff_utc", "fixture_ids")}
                         for day, rec in missed.items()},
            "shadow_challengers": shadow_record(rows, folder, root),
            "slates": v51_settle.slate_table(rows, missed)}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--no-collect", action="store_true", help="use stored evidence only")
    args = parser.parse_args()
    if str(os.environ.get("V51_ENABLED", "")).lower() == "false":
        print(json.dumps({"status": "disabled"}))
        return
    status = {"version": VERSION}
    try:
        status["scan"] = freeze(collect_evidence=not args.no_collect)
    except Exception as exc:  # noqa: BLE001  never break the live loop
        status["scan"] = {"error": type(exc).__name__, "detail": str(exc)[:300]}
    try:
        status["record"] = evaluate()
    except Exception as exc:  # noqa: BLE001
        status["record"] = {"error": type(exc).__name__}
    path = S.base(V.ROOT) / "status.json"
    S._write(path, json.loads(json.dumps(status, default=str)))
    print(json.dumps({k: v for k, v in status.get("scan", {}).items() if k != "days"}, default=str)[:3000])
    _run_v52_once()


def _run_v52_once():
    """V52 (owner, 13 Dec 2026: live from now). A live-loop job already running when V52 was
    merged keeps its old loop script until it restarts (up to ~5 hours), so V51 starts V52 right
    after itself in a separate process. The new loop script runs ``v52_live.py`` on its own and
    sets V52_IN_LOOP=true, so V52 never runs twice in one cycle. Locks are evaluated as of their
    cutoff, so running here or from the script gives the same pick."""
    if str(os.environ.get("V52_IN_LOOP", "")).lower() == "true" or \
            str(os.environ.get("V52_ENABLED", "")).lower() == "false":
        return
    import subprocess
    import sys
    try:
        subprocess.run([sys.executable, str(Path(__file__).with_name("v52_live.py"))], timeout=150, check=False,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:  # noqa: BLE001  V52 never breaks V51
        pass


if __name__ == "__main__":
    main()
