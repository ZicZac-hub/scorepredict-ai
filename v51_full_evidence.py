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

Never official: nothing here writes to the official folders. Graded on the
90-minute score next to the official pick on the same days.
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
import v51_model as M
import v51_sources as S

VERSION = "v51-full-evidence-v3"   # v3 (11 Dec): form, Elo, player impact, rest, calibration, evidence gate
SET_DIR = "v51_sets"
WORLD_DIR = "v51_world_sets"            # same model, every league (tracked separately)
WORLD_LEGS = 12                         # most concentrated priced games per day researched for it
MODE = "v51_full_evidence_five_plus_ten"
REGISTERED_FROM_DAY = "2026-12-12"   # first Sydney day whose games were all unplayed when this was written
DEFAULT_LOCK_MINUTES = 60
ODDS_REFRESH_BEFORE = timedelta(minutes=75)
COLLECT_HORIZON = timedelta(hours=30)
MIN_TEAM_GAMES = 10                  # per team, before the history model is used
MIN_H2H_GAMES = 1                    # every meeting counts (shrunk towards history: five games' worth)
FORM_GAMES = 10                      # home side's last home games / away side's last away games shown
H2H_SHOWN = 10                       # last meetings shown (all of them if fewer)
CALLS_PER_CYCLE = 60                 # API-Football requests per live cycle (the loop runs every ~4 minutes)
LIVE_ACCOUNT_SHARE = 0.85            # V51 stops collecting once the API-Football account used this share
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


def load_weights(root):
    rec = S._read(S.base(root) / "weights.json", {}) or {}
    params = {p: 0.0 for p in M.PARAMS}
    params.update({k: float(v) for k, v in (rec.get("params") or {}).items() if k in params})
    return {"params": params, "half_life": int(rec.get("half_life") or M.DEFAULT_HALF_LIFE),
            "fitted_through_day": rec.get("fitted_through_day"), "n": rec.get("n", 0),
            "active": rec.get("active") or [], "file_sha256": V.digest(rec) if rec else None,
            "measured": bool(rec)}


# --------------------------------------------------------------- per-match model

def components(root, market, ev, fixture, cutoff, half_life):
    """Each source's score grid (None when the source has nothing for this match) and a summary."""
    kickoff = V.utc(fixture["kickoff_utc"])
    hid, aid = str(fixture["home_team_id"]), str(fixture["away_team_id"])
    comps = {c: None for c in M.COMPONENTS}
    info = {"history": None, "venue": None, "form": None, "elo": None, "h2h": None, "xg": False,
            "prediction": None, "goal_api": None}
    total = sum(M.expected_goals(market))
    strength = M.fit_strength(ev["games"], kickoff, half_life=half_life)
    rates = M.match_rates(strength, hid, aid) if strength else None
    hn, an = M.team_games(strength, hid), M.team_games(strength, aid)
    # Research the owner can read: home side at home, away side away, and the meetings.
    info["home_side_at_home"] = M.venue_record(ev["games"], hid, "H", kickoff, FORM_GAMES)
    info["away_side_away"] = M.venue_record(ev["games"], aid, "A", kickoff, FORM_GAMES)
    info["head_to_head"] = M.h2h_summary(ev["h2h"], hid, aid, kickoff, H2H_SHOWN)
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
        h2h, n = M.h2h_rates(ev["h2h"], hid, aid, kickoff, rates)
        if h2h and n >= MIN_H2H_GAMES:
            comps["h2h"] = M.dc_matrix(*h2h)
            info["h2h"] = {"meetings": n, "expected_goals": [round(h2h[0], 3), round(h2h[1], 3)]}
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


def feats_of(ev, fixture=None):
    inj, lu = ev["injuries"], ev["lineups"]
    f = M.features(inj["home_missing"] if inj["found"] else 0, inj["away_missing"] if inj["found"] else 0,
                   lu.get("home_changes"), lu.get("away_changes"))
    f["has_injuries"] = bool(inj["found"])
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


def evidence_quality(ev, info):
    """How complete the evidence is (0-1) and how much the sources disagree. Not a chance of winning."""
    tg = ev["team_games"]
    checks = {
        "history_50_plus_games_each": min(tg.values() or [0]) >= 50,
        "home_and_away_form": bool(info.get("venue")),
        "head_to_head_5_plus": (info.get("head_to_head") or {}).get("meetings_found", 0) >= 5,
        "injury_list": bool(ev["injuries"]["found"]),
        "confirmed_lineups": bool(ev["lineups"]["found"]),
        "player_statistics": bool((ev.get("players") or {}).get("found")),
        "outside_prediction": bool(ev.get("prediction") or (ev.get("goal_api") or {}).get("prediction")),
    }
    score = round(sum(checks.values()) / len(checks), 3)
    wdw = info.get("win_draw_win") or {}
    market = (wdw.get("market") or {}).get("home")
    spread = max([abs(v["home"] - market) for k, v in wdw.items() if k != "market"] or [0.0]) if market else None
    return {"score": score, "label": "high" if score >= 0.7 else "medium" if score >= 0.45 else "low",
            "checks": checks, "missing": [k for k, v in checks.items() if not v],
            "model_spread_home_win": round(spread, 4) if spread is not None else None,
            "note": "evidence completeness only; it is not the chance of the pick winning"}


def _empty_evidence():
    return {"games": [], "team_games": {"home": 0, "away": 0}, "league_games": 0, "leagues": [], "h2h": [],
            "players": {"found": False},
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
                                                         "goal_api": None, "evidence_error": type(exc).__name__}
        feats = feats_of(ev)
    q = M.combine(market, comps, weights["params"], feats, weights["params"])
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


def _prediction(model):
    q = model["matrix"]
    top = sorted(((float(q[h, a]), (h, a)) for h in range(M.G) for a in range(M.G)), reverse=True)[:6]
    home, draw, away = M.outcome(q)
    eh, ea = M.expected_goals(q)
    return {"top_scores": [{"score": f"{h}-{a}", "probability": p} for p, (h, a) in top],
            "home_win": home, "draw": draw, "away_win": away, "expected_goals": [round(eh, 3), round(ea, 3)]}


def _evidence_summary(model):
    ev, info, feats = model["evidence"], model["info"], model["feats"]
    wdw = dict(info.get("win_draw_win") or {})
    wdw["v51_final"] = _wdw(model["matrix"])
    return {"team_games": ev["team_games"], "league_games": ev["league_games"], "leagues": ev["leagues"],
            "head_to_head_meetings": len(ev["h2h"]), "history": info["history"],
            "home_side_at_home": info.get("home_side_at_home"), "away_side_away": info.get("away_side_away"),
            "head_to_head": info.get("head_to_head"), "venue": info.get("venue"),
            "venue_short": info.get("venue_short"), "win_draw_win": wdw,
            "recent_form": info.get("form"), "elo": info.get("elo"),
            "players": model["evidence"].get("players"), "rest": feats.get("rest_detail"),
            "evidence_quality": model["quality"], "core_evidence": model["core_evidence"],
            "history_short": info.get("history_short"), "h2h": info["h2h"], "xg": info["xg"],
            "evidence_error": info.get("evidence_error"),
            "api_football_prediction": info["prediction"], "goal_api_prediction": info["goal_api"],
            "goal_api": {k: ev["goal_api"][k] for k in ("checked", "matched")},
            "injuries": ev["injuries"], "lineups": ev["lineups"],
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


def _body(root, day, ranked, cutoff, weights, minutes):
    _, first, second, lines = ranked[0]
    legs = []
    for model in (first, second):
        leg = v50._leg(model["row"])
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
                                                "file_sha256", "measured")},
            "lineups_confirmed_legs": sum(bool(l["v51_evidence"]["lineups"]["found"]) for l in legs)}


# --------------------------------------------------------------- collection

def _api_clients(root, now, environ):
    env = os.environ if environ is None else environ
    ledger = S.Ledger(root, now, "live", S.limits("live", env))
    api = (S.ApiFootball(env.get("API_FOOTBALL_KEY"), ledger, max_calls=CALLS_PER_CYCLE, min_interval=0.25)
           if env.get("API_FOOTBALL_KEY") else None)
    goal = None
    if str(env.get("GOAL_API_ENABLED", "")).lower() == "true" and env.get("GOAL_API_KEY"):
        goal = S.GoalApi(env.get("GOAL_API_KEY"), ledger)
    return ledger, api, goal


UNIVERSES = {"big": SET_DIR, "world": WORLD_DIR}


def _concentration(row):
    return sum(sorted(v50.smoothed(row).values(), reverse=True)[:5])


def _candidates(root, cutoff, worldwide=None):
    """{universe: {sydney day: rows}}. "big": the official rule (UEFA + top five leagues).
    "world": every priced senior league game, the WORLD_LEGS most concentrated per day
    (research showed these give more expected wins; tracked separately)."""
    rows = V.candidate_rows(root, cutoff, worldwide=worldwide)
    out = {"big": defaultdict(list), "world": defaultdict(list)}
    for row in rows:
        if V.utc(row["forecast"]["kickoff_utc"]) - cutoff <= V.MIN_LEAD or not v50.v49_leg(row):
            continue
        day = V.sydney_day(row["forecast"]["kickoff_utc"])
        out["world"][day].append(row)
        if v50.is_big(row):
            out["big"][day].append(row)
    for day, items in out["world"].items():
        out["world"][day] = sorted(items, key=_concentration, reverse=True)[:WORLD_LEGS]
    return out


def collect(root, now, universes, weights, api, goal, report):
    """Evidence for the legs that matter most first: today's best pairs, then by kickoff."""
    now = V.utc(now)
    order, seen = [], set()
    todo = [(name, day, rows) for name in ("big", "world") for day, rows in sorted(universes[name].items())]
    for name, day, rows in todo:
        if (Path(root) / V.OUT_NAME / UNIVERSES[name] / f"{day}.json").exists():
            continue
        models = [leg_model(root, r, now, weights) for r in rows]
        ranked = rank_pairs(models, require_core=False)
        top = []
        for _, a, b, _ in ranked[:3]:
            top += [a["row"], b["row"]]
        rest = sorted(rows, key=lambda r: V.utc(r["forecast"]["kickoff_utc"]))
        for r in top + rest:
            fid = str(r["forecast"]["fixture_id"])
            if fid not in seen and V.utc(r["forecast"]["kickoff_utc"]) - now <= COLLECT_HORIZON:
                seen.add(fid)
                order.append(r)
        if ranked:
            _, a, b, _ = ranked[0]
            first = min(V.utc(m["row"]["forecast"]["kickoff_utc"]) for m in (a, b))
            if first - now <= ODDS_REFRESH_BEFORE and api is not None:
                for m in (a, b):
                    report["odds_refreshed"] += bool(S.refresh_odds(root, api, m["row"]["forecast"], now))
    # Goals, cards and substitutions of finished V51 legs, for the failure investigation.
    for path in sorted([*(Path(root) / V.OUT_NAME / SET_DIR).glob("*.json"),
                        *(Path(root) / V.OUT_NAME / WORLD_DIR).glob("*.json")])[-28:]:
        rec = S._read(path) or {}
        for leg in rec.get("fixtures") or []:
            if V.utc(leg["kickoff_utc"]) + timedelta(hours=2, minutes=30) < now and api is not None:
                report["events"] = report.get("events", 0) + bool(S.match_events(root, api, leg["fixture_id"], now))
    for row in order:
        if (api is None or not api.ready) and (goal is None or not goal.ready):
            report["stopped"] = "budget_or_provider_pause"
            break
        try:
            res = S.collect_leg(root, row["forecast"], now, api=api, goal=goal, job="live",
                                league_id=v50.league_id(row["forecast"]))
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
        if api is not None and not S.headroom(account, LIVE_ACCOUNT_SHARE):
            api = None   # leave the rest of the day's allowance to the official pick
            out["api_football_paused"] = f"account used {LIVE_ACCOUNT_SHARE:.0%} of its daily requests"
        report = {"legs": 0, "new_lists": 0, "new_parts": {}, "odds_refreshed": 0, "errors": [],
                  "api_football": api is not None, "goal_api": goal is not None}
        collect(root, cutoff, universes, weights, api, goal, report)
        ledger.save()
        out["collection"] = report
        out["requests"] = ledger.summary()
        if report["odds_refreshed"]:
            universes = _candidates(root, cutoff, worldwide)
    base = root / v.OUT_NAME
    out["world_days"] = {}
    for universe, day, rows in [(u, d, r) for u in ("big", "world") for d, r in sorted(universes[u].items())]:
        summary = (out["days"] if universe == "big" else out["world_days"])[day] = {"games": len(rows)}
        path = base / UNIVERSES[universe] / f"{day}.json"
        if path.exists():
            summary["status"] = "already_frozen"
            continue
        if day < REGISTERED_FROM_DAY:
            summary["status"] = "before_registration"
            continue
        models = [leg_model(root, r, cutoff, weights) for r in rows]
        ranked = rank_pairs(models)
        summary["eligible_pairs"] = len(ranked)
        summary["games_with_core_evidence"] = sum(bool(m["core_evidence"]) for m in models)
        if not ranked:
            summary["status"] = ("no_pick_insufficient_evidence" if len(rank_pairs(models, require_core=False))
                                 else "no_valid_pair")
            continue
        kickoffs = [v.utc(m["row"]["forecast"]["kickoff_utc"]) for m in ranked[0][1:3]]
        lock = min(kickoffs) - timedelta(minutes=minutes)
        body = _body(root, day, ranked, cutoff, weights, minutes)
        body["universe"] = universe
        if universe == "world":
            body["mode"] = MODE + "_worldwide"
            body["rule"] = RULE.replace("Big games only (UEFA club competitions and the top five European leagues)",
                                        f"Every priced senior league game (the {WORLD_LEGS} most concentrated a day)")
        if cutoff < lock or not publish:
            summary["status"] = "preview"
            summary["locks_at_utc"] = lock.isoformat()
            summary["preview"] = {"fixtures": [{"home_team": f["home_team"], "away_team": f["away_team"],
                                                "kickoff_utc": f["kickoff_utc"],
                                                "top_scores": f["v51_prediction"]["top_scores"][:5],
                                                "evidence": f["v51_evidence"]} for f in body["fixtures"]],
                                  "five": body["five"], "ten_extra_lines": body["ten"]["lines"][5:],
                                  "eligible_pairs": body["eligible_pairs"]}
            continue
        predicted = observed()
        if any(k - predicted <= v.MIN_LEAD for k in kickoffs):
            summary["status"] = "decision_expired_retry"
            continue
        record = {**body, "status": "frozen", "official_frozen": True, "prospective": True,
                  "cutoff_utc": cutoff.isoformat(), "predicted_at_utc": predicted.isoformat(),
                  "predicted_at_sydney": predicted.astimezone(V.SYDNEY).strftime("%Y-%m-%d %H:%M"),
                  "locked_by": "v51_before_first_kickoff", "locks_at_utc": lock.isoformat()}
        record = json.loads(json.dumps(record, allow_nan=False))
        record["record_sha256"] = v.digest(record)
        summary["status"] = "frozen" if v._once(path, record) else "already_frozen"
        summary["frozen"] = {"fixtures": [f"{f['home_team']} v {f['away_team']}" for f in record["fixtures"]],
                             "five": [f"{x['score1']} & {x['score2']}" for x in record["five"]["lines"]],
                             "estimated_coverage": record["five"]["estimated_coverage"]}
    return out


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


def evaluate(*, root=None, now=None):
    root = Path(root or V.ROOT)
    cutoff = V.utc(now or datetime.now(timezone.utc))
    finals = V._results(root)
    out = _evaluate_dir(root, cutoff, finals, SET_DIR)
    world = _evaluate_dir(root, cutoff, finals, WORLD_DIR)
    out["worldwide"] = {k: world[k] for k in ("rows", "five", "ten", "head_to_head", "pending_sets",
                                               "invalid_records", "failure_investigation")}
    return out


def _evaluate_dir(root, cutoff, finals, folder):
    rows, invalid = v49._grade_dir(root, folder, cutoff, finals)
    official, _ = v49._grade_dir(root, v48.SET_DIR, cutoff, finals)
    same = {r["day"]: r for r in official}
    both = [r for r in rows if r["day"] in same and r["status"] == same[r["day"]]["status"] == "verified"]
    return {"mode": MODE, "version": VERSION, "registered_from_day": REGISTERED_FROM_DAY, "official": False,
            "rows": rows, "five": v48._summary(rows, "five"), "ten": v48._summary(rows, "ten"),
            "head_to_head": {name: {"days": len(both), "v51_wins": sum(bool(r[name]["hit"]) for r in both),
                                    "official_wins": sum(bool(same[r["day"]][name]["hit"]) for r in both)}
                             for name in v48.BETS},
            "evidence_coverage": _coverage(root, folder),
            "failure_investigation": investigate(root, rows, cutoff, folder),
            "pending_sets": sum(r["status"] == "pending" for r in rows),
            "void_sets": sum(r["status"] == "void" for r in rows), "invalid_records": invalid}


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


if __name__ == "__main__":
    main()
