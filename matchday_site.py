"""The website: one clean set of screens fed only by the newest prediction method.

Everything a visitor sees is built here as one small dictionary (``payload``)
and drawn by the static page in ``matchday_web``. It only reads the saved
records; it never writes, changes or grades them. The older research pages stay
in ``app.py`` for the automatic GitHub checks and open only when the
``ZICZAC_STUDIO`` environment variable is set to 1.

Ordinary prediction screens hide internal model labels. A separate read-only
archive exposes selected model names and published results, not raw diagnostics.
"""
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading

import website_routing

WEB = Path(__file__).with_name("matchday_web")
REFRESH_SECONDS = 60      # the page is rebuilt at least this often while somebody looks at it
CHECK_SECONDS = 10        # GitHub is asked this often whether anything new was saved; if so, rebuild at once
HISTORY_SECONDS = 300     # the slow Exact Five history, or sooner when a new result is verified
BUILD_LIMIT = 150         # seconds one build may take
SCORES = 7
LOG = logging.getLogger(__name__)
LEAGUE_NAMES = {"DED": "Eredivisie", "PPL": "Primeira Liga", "BSA": "Brazil Serie A", "ELC": "Championship",
                "EL1": "League One", "CIT": "Coppa Italia", "LMX": "Liga MX"}


def studio_enabled(environ=None):
    """True only where the owner's research pages are switched on (GitHub checks)."""
    env = os.environ if environ is None else environ
    return str(env.get("ZICZAC_STUDIO", "")).strip() == "1"


# ------------------------------------------------------------------ data

def _read(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _pct(value):
    return round(100 * float(value), 1)


def _league(forecast, big):
    """Plain league name of a fixture ("Egypt · Premier League", "Europa League")."""
    name = big.BIG.get(big.league_id(forecast))
    if name:
        return name
    comp = forecast.get("competition")
    if isinstance(comp, dict):
        comp = comp.get("name") or comp.get("code")
    comp = str(comp or "Other").replace("World · ", "")
    return LEAGUE_NAMES.get(comp, comp).replace(" · ", ", ")


def _split(probs):
    """Win / draw / lose whole percentages that add up to 100."""
    home = sum(p for (h, a), p in probs.items() if h > a)
    away = sum(p for (h, a), p in probs.items() if h < a)
    return _whole([home, max(0.0, 1 - home - away), away])


def _whole(shares):
    total = sum(shares) or 1
    exact = [100 * s / total for s in shares]
    out = [int(x) for x in exact]
    for i in sorted(range(len(out)), key=lambda i: out[i] - exact[i])[:100 - sum(out)]:
        out[i] += 1
    return out


def _top(probs, n=SCORES):
    ranked = sorted(probs.items(), key=lambda kv: (-kv[1], kv[0]))[:n]
    return [[f"{h}-{a}", _pct(p)] for (h, a), p in ranked]


def _game(row, probs, big, v):
    f = row["forecast"]
    return {"id": str(f["fixture_id"]), "day": v.sydney_day(f["kickoff_utc"]),
            "ko": v.utc(f["kickoff_utc"]).isoformat(), "home": f["home_team"], "away": f["away_team"],
            "league": _league(f, big), "big": big.league_id(f) in big.BIG,
            "top": _top(probs), "hda": _split(probs), "state": "next", "final": None, "won": None}


def _played(record, graded, cutoff, big, v, *, include_all=False):
    """Big games of a locked day that have kicked off, with their final score if known."""
    finals = {str(g["fixture_id"]): g for g in (graded or {}).get("games") or []}
    out = []
    for leg in record.get("fixtures") or []:
        if not include_all and v.utc(leg["kickoff_utc"]) > cutoff:
            continue
        game = finals.get(str(leg["fixture_id"])) or {}
        final = game.get("actual_score")
        if final == "void" and not include_all:
            continue
        pred = leg["v50_prediction"]
        top = [[x["score"], _pct(x["probability"])] for x in pred["top_scores"]]
        out.append({"id": str(leg["fixture_id"]), "day": record["sydney_date"],
                    "ko": v.utc(leg["kickoff_utc"]).isoformat(), "home": leg["home_team"],
                    "away": leg["away_team"], "league": _league(leg, big), "big": big.league_id(leg) in big.BIG, "top": top,
                    "hda": _whole([pred["home_win"], pred["draw"], pred["away_win"]]),
                    "state": ("void" if final == "void" else "done" if final else
                              "next" if v.utc(leg["kickoff_utc"]) > cutoff else "live"),
                    "final": final, "locked": True, "issued": record.get("predicted_at_utc"),
                    "outcome_pick": _outcome_pick([pred["home_win"], pred["draw"], pred["away_win"]]),
                    "won": (final == top[0][0]) if final not in (None, "void") else None})
    return out


def _pick(day, leg, lines, locked, v, result=None):
    result = result or {}
    final = result.get("final")
    return {"day": day, "id": str(leg["fixture_id"]), "home": leg["home_team"], "away": leg["away_team"],
            "ko": v.utc(leg["kickoff_utc"]).isoformat(), "top": [[s, _pct(p)] for s, p in lines],
            "chance": _pct(sum(p for _, p in lines)), "locked": locked, "final": final, "won": result.get("won"),
            "status": result.get("status") or ("preview" if not locked else "pending")}


def _picks(base, by_day, boards, sevens, v, big, seven):
    """The one-game pick of each day: the newest method's, else the one it replaced."""
    out = []
    for day in sorted(set(by_day) | set(boards) | set(sevens)):
        board = _read(base / big.BOARD_DIR / f"{day}.json") if day in boards else None
        chosen = (board or {}).get("big_seven")
        if chosen:
            graded = boards[day].get("seven") or {}
            result = {"final": graded.get("actual_score"), "won": graded.get("hit"), "status": graded.get("status")}
            lines = [(x["score"], x["probability"]) for x in chosen["lines"]]
            item = _pick(day, chosen["fixture"], lines, True, v, result)
        elif day in sevens and (record := _read(base / seven.SET_DIR / f"{day}.json")):
            row = sevens[day]
            lines = [(x["score"], x["probability"]) for x in record[seven.NAME]["lines"]]
            item = _pick(day, record["fixture"], lines, True, v,
                         {"final": row.get("actual_score"), "won": row[seven.NAME]["hit"], "status": row["status"]})
        elif board is None and day in by_day and (ranked := big.rank_seven(by_day[day])):
            _, row, top = ranked[0]
            item = _pick(day, row["forecast"], [(f"{h}-{a}", p) for (h, a), p in top], False, v)
        elif day in by_day and (ranked := seven.rank_matches(by_day[day])):
            _, row, top = ranked[0]
            item = _pick(day, row["forecast"], [(f"{h}-{a}", p) for (h, a), p in top], False, v)
        else:
            continue
        out.append(item)
    return out


def _double(day, legs, lines, locked, v, big, graded=None):
    graded = graded or {}
    hit = {name: (graded.get(name) or {}).get("hit") for name in ("five", "ten")}
    finals = graded.get("actual_scores") or [None, None]
    chance = [x["joint_probability"] for x in lines]
    return {"day": day, "locked": locked, "ko": min(v.utc(x["kickoff_utc"]) for x in legs).isoformat(),
            "games": [{"id": str(x["fixture_id"]), "home": x["home_team"], "away": x["away_team"],
                       "ko": v.utc(x["kickoff_utc"]).isoformat(), "league": _league(x, big)} for x in legs],
            "lines": [[x["score1"], _pct(x["first_probability"]), x["score2"], _pct(x["second_probability"]),
                       _pct(x["joint_probability"])] for x in lines],
            "five": _pct(sum(chance[:5])), "ten": _pct(sum(chance[:10])),
            "finals": finals, "won5": hit["five"], "won10": hit["ten"],
            "status": graded.get("status") or ("pending" if locked else "preview")}


def _doubles(root, base, by_day, graded, today, cutoff, v, big, pair):
    out = []
    for day in sorted(set(by_day) | set(graded)):
        record = _read(base / pair.SET_DIR / f"{day}.json") if day in graded else None
        if record:
            if day >= big.BIG_OFFICIAL_FROM_DAY and not (record.get("policy") or {}).get("v49_approval"):
                continue  # Do not advertise an unapproved fallback as the latest pick.
            out.append(_double(day, record["fixtures"], record["ten"]["lines"], True, v, big, graded[day]))
            continue
        if day < today or day not in by_day or (base / pair.CUSTOM_DIR / f"{day}.json").exists():
            continue
        ranked, _ = pair.official_ranking(root, by_day[day], day, cutoff)
        if not ranked:
            continue
        _, first, second, _ = ranked[0]
        lines, _ = v.optimal_five(first["probs"], second["probs"], k=pair.LINES)
        out.append(_double(day, [first["forecast"], second["forecast"]], lines, False, v, big))
    return out


# ------------------------------------------------------------------ newest method (V51, from 12 Dec 2026)

def _v51_locked_game(rec, final, cutoff, big, v):
    # V52 records keep V51's numbers beside their own: show the record's own (v52_*) first.
    leg, pred = rec["fixture"], rec.get("v52_prediction") or rec["v51_prediction"]
    top = [[x["score"], _pct(x["probability"])] for x in pred["top_scores"]]
    hda = [pred["home_win"], pred["draw"], pred["away_win"]]
    ko = v.utc(leg["kickoff_utc"])
    return {"id": str(leg["fixture_id"]), "day": rec["sydney_date"], "ko": ko.isoformat(),
            "home": leg["home_team"], "away": leg["away_team"], "league": _league(leg, big),
            "big": big.league_id(leg) in big.BIG, "top": top, "hda": _whole(hda),
            "state": ("void" if final == "void" else "done" if final else "next" if ko > cutoff else "live"),
            "final": final, "locked": True, "issued": rec.get("predicted_at_utc"),
            "outcome_pick": _outcome_pick(hda),
            "won": (final == top[0][0]) if final not in (None, "void") else None}


def _v51_preview_game(g, big, v):
    return {"id": g["fixture_id"], "day": g["day"], "ko": v.utc(g["kickoff_utc"]).isoformat(),
            "home": g["home_team"], "away": g["away_team"], "league": _league(g, big),
            "big": big.league_id(g) in big.BIG, "top": [[s, _pct(p)] for s, p in g["top"]],
            "hda": _whole(g["hda"]), "state": "next", "final": None, "won": None}


def _v51_picks(base, F, singles, cutoff, v, sub="v51"):
    """The one-game pick from 12 Dec: locked record, else the preview (``sub``: the
    series' own folder, "v51" or "v52"; ``F``: its live module)."""
    out = {}
    for row in singles["rows"]:
        rec = row["record"]
        lines = [(x["score"], x["probability"]) for x in rec["seven"]["lines"]]
        out[row["day"]] = _pick(row["day"], rec["fixture"], lines, True, v,
                                {"final": row["actual_score"], "won": row["seven"]["hit"], "status": row["status"]})
    preview = _read(base / sub / F.PREVIEW_FILE) or {}
    for day, item in (preview.get("single") or {}).items():
        lock = v.utc(item.get("locks_at_utc") or (v.utc(item["kickoff_utc"]) - timedelta(minutes=60)).isoformat())
        if day not in out and day >= F.WEBSITE_FROM_DAY and cutoff < lock:   # previews expire at their lock
            out[day] = _pick(day, item, [(s, p) for s, p in item["top"]], False, v)
    return out


STATE_NOTES = {
    "locking": "Checking the pre-match lock. The preview has expired.",
    "awaiting_decision": "Preview expired. Waiting for a published lock or a confirmed no-pick.",
    "missed_lock": "No pick: the lock was missed",
    "no_eligible_pair": "No pick: no eligible pair",
    "no_pick_insufficient_evidence": "No pick: not enough evidence",
    "no_eligible_pair_yet": "Still checking for two eligible matches. No pick is locked yet.",
    "no_pick_insufficient_evidence_yet": "Waiting for team history and venue form for both matches.",
    "v56_waiting": "No pick yet. The pick is made 20 to 45 minutes before kick-off from two big-league "
                   "matches, once line-ups are confirmed. If no pair qualifies, there is no pick for this day.",
    "v56_no_pair": "No pick: no big-league pair qualified before the deadline",
    "owner_waiting": "No pick yet. The two matches are chosen by the owner. The five scores are locked 20 to 45 "
                     "minutes before the first kick-off, once line-ups and prices are in.",
    "owner_no_pair": "No pick: the chosen matches did not pass the price and evidence checks before the deadline",
    "world_waiting": "Waiting for two matches with enough history and recent prices. The five scores lock 20 to 25 minutes before the first kick-off.",
    "world_owner_waiting": "The two matches are chosen. The five scores lock 20 to 25 minutes before the first kick-off if the evidence and prices qualify.",
    "world_skipped": "No pair qualified before the deadline.",
    "v56_invalid": "No pick: the saved pick failed its checks",
    "v56_not_recorded": "No pick was recorded for this day",
}


def _no_double(day, status, ko):
    """A day without lines to show: missed lock, no eligible pair, or locking right now."""
    return {"day": day, "locked": False, "ko": ko, "games": [], "lines": [], "five": None, "ten": None,
            "finals": [], "won5": None, "won10": None, "status": status, "note": STATE_NOTES.get(status, status)}


def _reason_text(reason):
    """A failure-report reason in plain words for the page."""
    kind, _, rest = reason.partition(": ")
    words = {"unlikely_score": "A score under 3% came in",
             "score_ranking": "A real score was outside its game's top five",
             "zero_score_mass": "A final score had zero probability in the saved forecast",
             "ten_plus": "Goals of 10 or more were grouped together, so an exact rank is unavailable",
             "combination_ranking": "Both scores were in their games' top five, but the pair of them was not in the five lines",
             "home_attack_underestimated": "Home goals above expectation",
             "away_attack_underestimated": "Away goals above expectation",
             "goals_overestimated": "Fewer goals than expected",
             "scoreline_under_predicted_historically": "This score has come in more often than predicted before",
             "match_events": "Red card, penalty or own goal",
             "evidence_missing": "Evidence missing at the lock"}
    return words.get(kind, kind.replace("_", " ")) + (f" ({rest})" if rest else "")


WARNING_TEXT = {
    "lineups_unconfirmed": "Line-ups not confirmed",
    "injuries_not_covered": "No injury reports for this league",
    "injuries_unknown": "Injuries unknown",
    "model_disagreement": "Team models and prices disagree on the home win",
    "outside_advice_differs": "Outside tips differ (not used)",
    "fixture_identity": "Fixture identity not confirmed",
}


def _warnings(quality):
    """Plain-word evidence warnings (v5 records), at most two; never a win chance."""
    out = []
    for w in (quality or {}).get("warnings") or []:
        text = WARNING_TEXT.get((w or {}).get("kind"))
        if text and text not in out:
            out.append(text)
    return out[:2]


def _enrich(item, rec, row, report):
    """Evidence completeness per game, the winning line's number, and why a loss lost."""
    for game, leg in zip(item["games"], rec["fixtures"]):
        q = ((leg.get("v51_evidence") or {}).get("evidence_quality") or {})
        game["evidence"] = q.get("label")
        game["evidence_score"] = q.get("score")
        game["warnings"] = _warnings(q)
    item["winning_line"] = None
    if row.get("status") == "verified":
        actual = tuple(row["actual_scores"])
        for i, line in enumerate(rec["ten"]["lines"], 1):
            if (line["score1"], line["score2"]) == actual:
                item["winning_line"] = i
                break
    if report:
        item["reasons"] = [_reason_text(r) for r in report.get("reasons") or []][:4]
        comb = report.get("combination") or {}
        item["combination_rank"] = comb.get("rank")


def _progress(kickoff, state, cutoff, v):
    """Pregame, verification and void reasons are independent of calibration."""
    if state["state"] == "verified":
        return "Verified final " + state["score"]
    if state["state"] == "void":
        return "Void · kickoff changed" if state.get("reason") == "rescheduled" else "Void"
    if v.utc(kickoff) > cutoff:
        return "Kickoff pending"
    reasons = {"identity_mismatch": "Team IDs do not match the locked fixture",
               "missing_receipt": "Missing confirmation time",
               "no_regulation_final": "Waiting for a regulation score",
               "later_correction": "Waiting for the corrected score",
               "disputed_result": "Two saved results differ. Not counted until one is confirmed",
               "not_yet_verified": "Waiting for score confirmation",
               "unreadable_result": "Final needs a data check"}
    return reasons.get(state.get("reason"), "Waiting for full time" if
                       cutoff < v.utc(kickoff) + timedelta(minutes=90)
                       else "Waiting for the provider’s final")


def _review(snapshot, day, cutoff, v):
    """Only publish counts for this Sydney day, never convert a rehearsal into approval."""
    readiness = (snapshot.get("record") or {}).get("v527_readiness") or {}
    for name in ("current", "next_day_as_of_now"):
        value = readiness.get(name) or {}
        if value.get("target_sydney_day") != day:
            continue
        try:
            checked = v.utc(value["as_of"])
            if checked > cutoff:
                continue
            checks = [(value[k], value[limit]) for k, limit in
                      (("training_games", "minimum_games"), ("training_days", "minimum_days"),
                       ("fit_games", "minimum_fit"), ("validation_games", "minimum_validation"))]
            if not all(type(n) is int and n >= 0 for pair in checks for n in pair):
                continue
        except (TypeError, KeyError, ValueError):
            continue
        control = value.get("all_games_control") or {}
        excluded = value.get("excluded_from_doubles") or {}
        settled = readiness.get("settlement") or {}
        counts = [settled.get(k) for k in ("verified", "pending", "void")]
        pending = value.get("pending_evidence") or {}
        if not isinstance(pending, dict):
            pending = {}
        breakdown = [pending.get(k) for k in ("possible_prior_games", "same_or_future_day",
                                             "invalid_or_ineligible", "duplicates")]
        if (not all(type(n) is int and n >= 0 for n in breakdown)
                or sum(breakdown) != counts[1]):
            breakdown = None
        return {"checked": checked.isoformat(), "checks": checks, "pending_breakdown": breakdown,
                "settlement": counts if all(type(n) is int and n >= 0 for n in counts) else None,
                "delayed": bool((snapshot.get("cycle") or {}).get("errors"))
                           or cutoff - checked > timedelta(hours=1),
                "eligible": value.get("qualified") is True,
                "accuracy_short": any(r.get("status") == "chronological_gate_failed"
                                      for r in (value, control)),
                "excluded": [excluded.get(k, 0) for k in
                             ("outside_exact_pool", "insufficient_books", "missing_core_evidence")]}
    return None


CHECK_NAMES = {"training_games": "settled games", "training_days": "days of games", "fit_games": "games to fit on",
               "validation_games": "later games to test on",
               "validation_gain_vs_v52": "accuracy against the current engine",
               "validation_gain_vs_unsegmented": "accuracy against the simpler version"}


def _blockers(items):
    """Why the waiting engine is not used, in plain words; the strictest shortfall of each check."""
    worst = {}
    for x in items or []:
        try:
            name, actual, minimum = CHECK_NAMES[x["check"]], x["actual"], x["minimum"]
            if name not in worst or minimum - actual > worst[name][1] - worst[name][0]:
                worst[name] = (actual, minimum)
        except (KeyError, TypeError):
            continue
    return [f"{name}: {a} of {m} needed" if isinstance(m, int) and isinstance(a, int)
            else f"{name}: {a:+.4f}, needs {m:+.4f}" for name, (a, m) in worst.items()]


def _prices(leg, at, v):
    """Bookmakers behind one match and the age of their prices at ``at`` (minutes)."""
    quality = leg.get("market_quality") or {}
    out = {"books": len(leg.get("bookmakers") or []) or None, "newest": None, "oldest": None}
    if quality.get("books"):
        out.update(books=len(quality["books"]), newest=quality.get("newest_receipt_age_minutes"),
                   oldest=quality.get("oldest_receipt_age_minutes"))
    elif leg.get("prices_observed_utc"):
        out["newest"] = round((v.utc(at) - v.utc(leg["prices_observed_utc"])).total_seconds() / 60, 1)
    return out


POOLS = {"every_league": "Every league", "big": "Big games", "big_leagues": "Big leagues (UEFA and top five)", "owner_pair": "Two matches chosen by the owner", "worldwide_fallback": "Every league, as no big games qualified"}
NAMED_POOLS = {"owner": POOLS["owner_pair"], "V65": "Two matches V65 named a day ahead, from every league"}


INJURY_TEXT = {"none_reported": "injuries: none reported", "feed_not_covered": "no injury reports for this league",
               "feed_unknown": "injuries unknown", "not_checked": "injuries not checked",
               "team_mismatch": "injuries unknown"}
# The same for an official five, by what was really known at the lock (``v63_evidence``).
KNOWN_INJURIES = {"none_reported": INJURY_TEXT["none_reported"], "unsupported": INJURY_TEXT["feed_not_covered"],
                  "unknown": INJURY_TEXT["feed_unknown"], "not_checked": INJURY_TEXT["not_checked"],
                  "failed": "the injury request failed", "stale": "the injury report was too old"}


def _known_words(known):
    """(injury wording, goal-adjustment wording) of one official match."""
    if not known:
        return None, None
    goals, used = known["goals"], []
    if goals["totals_prices"]:
        used.append("over/under prices")
    if goals["measured_xg"]:
        used.append("measured expected goals")
    text = f"goals adjusted once, from {' and '.join(used)}" if used else "no goal adjustment"
    return KNOWN_INJURIES.get(known["inputs"]["inputs"]["injuries"]["state"]), text


def _injuries(inj):
    """Injury wording. "None reported" only where the provider says it covers this league;
    records from before the status was kept say nothing rather than guess."""
    inj = inj or {}
    if inj.get("status") == "reported":
        n = len(inj.get("home") or []) + len(inj.get("away") or [])
        return f"{n} players listed injured, suspended or doubtful" if n else None
    return INJURY_TEXT.get(inj.get("status"))


def _measured_xg(cov):
    """[home, away] recent matches with measured xG, with the number looked at. None if not recorded."""
    try:
        return [[cov[s]["measured_xg"], cov[s]["recent_matches"]] for s in ("home", "away")]
    except (KeyError, TypeError):
        return None


def _standing(legs, at, v, *, record=None, waiting=None, diagnosis=None, pool=None):
    """The facts behind one V52 double: engine, why the other one was not used, evidence, prices."""
    routing = (record or {}).get("v525_primary") or {}
    primary = routing.get("status") == "v525_primary"
    matches = []
    for leg in legs:
        ev = leg.get("v51_evidence") or leg.get("evidence") or {}
        matches.append({"match": f"{leg['home_team']} v {leg['away_team']}", "injuries": _injuries(ev.get("injuries")),
                        "measured_xg": _measured_xg(ev.get("xg_coverage")),
                        "lineups": bool((ev.get("lineups") or {}).get("found")),
                        "missing": len((ev.get("evidence_quality") or {}).get("missing") or []),
                        "checks": len((ev.get("evidence_quality") or {}).get("checks") or {}),
                        "prices": _prices(leg, at, v)})
    if record is None:
        blockers = waiting
    else:
        import v52_7_monitor
        blockers = [] if primary else v52_7_monitor.blockers(
            (record.get("v52") or {}).get("strength_shape_research") or {})
    # Picks locked before every list's age was frozen: the audit of the saved prices knows it.
    if diagnosis and diagnosis.get("pick_record_sha256") == (record or {}).get("record_sha256"):
        for match, leg in zip(matches, diagnosis["legs"]):
            gone = leg["market"]["withdrawn_but_counted"]
            if gone and match["prices"]["oldest"] is None:
                match["prices"].update(stale=len(gone), stale_age=max(x["receipt_age_minutes"] for x in gone))
    import v54_goals
    return {"engine": v54_goals.engine_name(legs, primary), "goal_lines": v54_goals.used_in(legs),
            "waiting_engine": None if primary else "V52.5",
            "blockers": _blockers(blockers), "checked_at_lock": record is not None, "matches": matches,
            "pool": POOLS.get((record or {}).get("selection_pool") or pool)}


def _waiting(snapshot, day):
    readiness = (snapshot.get("record") or {}).get("v527_readiness") or {}
    for name in ("current", "next_day_as_of_now"):
        if (readiness.get(name) or {}).get("target_sydney_day") == day:
            return readiness[name].get("blockers")
    return (readiness.get("next_day_as_of_now") or {}).get("blockers")


def _v51_doubles(root, base, F, cutoff, finals, v, big, *, series=website_routing.V51_BIG, sub="v51",
                 outcome_folder=None, reports=None):
    """The exact five / ten double from 12 Dec, from the same frozen record as the archive.

    ``series`` / ``sub`` / ``F``: V51 (12-13 Dec) or V52 (from 14 Dec, ``v52_live.E``).

    States: preview (until its declared lock, never after), locking (the lock
    instant passed, still inside the grace period), locked (frozen, not started),
    pending, verified, void (v51_settle rules), missed_lock, no_eligible_pair and
    no_pick_insufficient_evidence (recorded outcomes). A pending double whose first
    verified leg already rules out every line says so (``eliminated5`` /
    ``eliminated10``) and stays pending until the second leg is verified.
    """
    import v51_settle
    out = {}
    graded, _ = v51_settle.grade_pair_dir(Path(root), F.SET_DIR, cutoff, finals)
    if reports is None:
        import v51_failures
        reports = v51_failures.reports(root, "big")
    diagnoses = {}
    if sub == "v52":
        try:
            import v53_diagnostics
            diagnoses = v53_diagnostics.latest(root)
        except Exception:  # noqa: BLE001  details never hide the pick
            LOG.exception("Diagnoses unavailable")
    for row in graded:
        rec = _read(base / F.SET_DIR / f"{row['day']}.json")
        if rec and website_routing.shows(series, row["day"]):
            item = _double(row["day"], rec["fixtures"], rec["ten"]["lines"], True, v, big, row)
            if row["status"] == "pending" and min(v.utc(x["kickoff_utc"]) for x in rec["fixtures"]) > cutoff:
                item["status"] = "locked"
            early = row.get("early_elimination") or {}
            if row["status"] == "pending":
                item["eliminated5"], item["eliminated10"] = bool(early.get("five")), bool(early.get("ten"))
                if item["eliminated5"]:
                    item["note"] = v51_settle.EARLY_LOSS_NOTE["five"]
            for game, state in zip(item["games"], row["legs"]):
                game["progress"] = _progress(game["ko"], state, cutoff, v)
            item["issued"] = rec.get("predicted_at_utc")
            item["eligible_pairs"] = rec.get("eligible_pairs")
            if sub == "v52":
                routing = rec.get("v525_primary") or {}
                gate = (rec.get("v52") or {}).get("strength_shape_research") or {}
                if routing.get("status") == "fallback_v52":
                    item["selection_note"] = {
                        "insufficient_history": "The alternate method needed more eligible games at lock.",
                        "chronological_gate_failed": "The alternate method did not improve accuracy enough.",
                        "all_games_control_failed": "The alternate method missed the all-game accuracy threshold.",
                        "activation_error": "The alternate calculation was unavailable at lock."
                    }.get(routing.get("reason"), "The alternate method did not pass every check at lock.")
                    if gate.get("training_games") is not None:
                        item["selection_note"] += (f' The check used {gate["training_games"]} games'
                                                   f' across {gate.get("training_days", 0)} days.')
            if sub == "v52":
                item["estimate"] = rec["five"]["estimated_coverage"]
                try:
                    item["standing"] = _standing(rec["fixtures"], rec["decision_cutoff_utc"], v, record=rec,
                                                 diagnosis=diagnoses.get(row["day"]))
                except Exception:  # noqa: BLE001  details never hide the pick
                    LOG.exception("Pick details unavailable")
            report = reports.get(row["day"])
            if report:
                # The earlier format signs the investigation itself and stores
                # the original pick digest separately. Both must refer to this loss.
                digest_key, scores_key = (("record_sha256", "actual") if sub == "v52"
                                          else ("pick_record_sha256", "actual_scores"))
                if (row["status"] != "verified" or row["five"]["hit"] is not False
                        or report.get(scores_key) != row["actual_scores"]
                        or report.get(digest_key) != row["record_sha256"]):
                    report = None
            _enrich(item, rec, row, report)
            out[row["day"]] = item
    for day, rec in v51_settle.outcomes(root, "big", folder=outcome_folder).items():
        if day not in out and website_routing.shows(series, day):
            out[day] = _no_double(day, rec["status"], rec.get("decision_cutoff_utc") or rec["written_at_utc"])
    snapshot = _read(base / sub / "status.json") or {}
    scan = snapshot.get("scan") or {}
    grace = timedelta(minutes=int(scan.get("grace_minutes", F.DEFAULT_GRACE_MINUTES)))
    for day, summary in (scan.get("days") or {}).items():
        if day in out or not website_routing.shows(series, day) or not isinstance(summary, dict):
            continue
        prev, status = summary.get("preview"), summary.get("status")
        if status in STATE_NOTES:
            out[day] = _no_double(day, status, summary.get("decision_cutoff_utc") or scan.get("checked_at_utc"))
            if sub == "v52" and status.endswith("_yet"):
                out[day]["review"] = _review(snapshot, day, cutoff, v)
            if status.endswith("_yet") and "games_with_core_evidence" in summary:
                out[day]["note"] += (f' {summary["games_with_core_evidence"]} of '
                                      f'{summary.get("games", 0)} games have core evidence.')
            continue
        if not prev or not all(f.get("fixture_id") for f in prev["fixtures"]):
            continue
        lock = v.utc(summary.get("locks_at_utc") or prev.get("locks_at_utc")
                     or (min(v.utc(x["kickoff_utc"]) for x in prev["fixtures"]) - timedelta(minutes=60)).isoformat())
        if cutoff >= lock:
            # A preview expires at its declared lock: never show its lines as the pick.
            expired = "awaiting_decision" if sub == "v52" else "missed_lock"
            out[day] = _no_double(day, "locking" if cutoff <= lock + grace else expired, lock.isoformat())
            continue
        legs = prev["fixtures"]
        item = _double(day, legs, prev["five"]["lines"] + prev["ten_extra_lines"], False, v, big)
        item["locks_at"] = lock.isoformat()
        item["eligible_pairs"] = summary.get("eligible_pairs")
        if sub == "v52":
            item["review"] = _review(snapshot, day, cutoff, v)
            try:
                item["standing"] = _standing(legs, scan.get("checked_at_utc") or cutoff, v,
                                             waiting=_waiting(snapshot, day), pool=prev.get("selection_pool"))
            except Exception:  # noqa: BLE001
                LOG.exception("Pick details unavailable")
        for game, leg in zip(item["games"], legs):
            q = (leg.get("evidence") or {}).get("evidence_quality") or {}
            game["evidence"] = q.get("label")
            game["warnings"] = _warnings(q)
        out[day] = item
    return out


def _risk_view(risk):
    """``v63_double.concentration`` in percent, for the page. Not a win rate and not a past result."""
    if not risk:
        return None
    pct = lambda p: None if p is None else round(100*p, 1)  # noqa: E731
    try:
        return {"any": pct(risk["any_line"]), "none": pct(risk["no_line"]), "matches": [
            {"match": m["match"], "scores": m["scores"], "covered": pct(m["covered"]), "left_out": pct(m["left_out"]),
             "by_result": {k: pct(p) for k, p in m["left_out_by_result"].items()}, "repeated": m["repeated"],
             "fixed": [{"team": t["team"], "goals": t["goals"], "chance": pct(t["chance"]), "no_goal": pct(t["no_goal_chance"])}
                       for t in m["same_goals_on_every_line"]]} for m in risk["matches"]]}
    except (KeyError, TypeError, ValueError):
        return None


def _v57_miss(row):
    """Why five lines lost: where both real scores stood in the grids frozen with the pick."""
    try:
        from zz_agent_diagnosis import WORDS, explain
        got = explain([leg["grid"] for leg in row["record"]["legs"]], row["record"]["lines"], row["actual_scores"])
        reasons = [WORDS[got["reason"]]]
        for f, score, rank, chance in zip(row["fixtures"], row["actual_scores"], got["ranks"], got["chances"]):
            reasons.append(f"{f['home_team']} v {f['away_team']} ended {score}: number {rank} on the list, {100*chance:.1f}% chance")
        return {"reasons": reasons, "combination_rank": got["joint_rank"]}
    except (KeyError, TypeError, ValueError, IndexError):
        LOG.exception("Miss diagnosis unavailable")
        return {}


def _named_pair(O, root, cutoff, day):
    """A named pair without a lock, in the words the page shows. It must never look locked."""
    try:
        named = O.owner_status(root, cutoff, day)
    except Exception:  # noqa: BLE001  the day still shows its ordinary state
        LOG.exception("Named pair status unavailable")
        return None
    if not named:
        return None
    named["by"] = by = O.named_by(day)
    saved = "V65 has named the two matches" if by == "V65" else "Your two matches are saved"
    if named["state"] == "closed":
        note = STATE_NOTES["owner_no_pair"]
    elif named["state"] == "trying":
        note = f"{saved}, but the five scores are not locked yet. The app tries again on every run until the last chance."
    elif named["opens"]:
        note = f"{saved}. The five scores are not locked yet."
    else:
        note = STATE_NOTES["world_owner_waiting"]
    return {**named, "note": note}


def _v56_doubles(root, cutoff, finals, v, big):
    """The exact five from V56_FROM_DAY: the V57 big-league decision of each Sydney day (owner,
    21 Dec 2026: V56's rules primary with no fallback, then "start predicting big league").

    No fallback: a day V56 skips, or has not decided yet, shows no lines. V56 makes five
    lines only, so these days have no exact ten (``ten`` is None).
    """
    import v56_official as O
    out = {}
    for row in O.rows(root, cutoff, finals):
        day = row["day"]
        if row["status"] in (O.SKIPPED, O.INVALID):
            when = row.get("closed") or O.end_of_day_utc(day).isoformat()
            out[day] = _no_double(day, "owner_no_pair" if row["status"] == O.SKIPPED and O.owner_day(day)
                                  else "world_skipped" if row["status"] == O.SKIPPED and website_routing.v58(day) else row["status"], when)
            out[day]["skip"] = _v65("skipped", root, day)
            continue
        graded = {"status": row["status"], "actual_scores": row["actual_scores"] or [None, None],
                  "five": {"hit": row["hit"]}}
        item = _double(day, row["fixtures"], row["lines"], True, v, big, graded)
        item.update(ten=None, won10=None, five_only=True, engine=website_routing.five_engine(day, row.get("record")), issued=row["issued"],
                    estimate=row["coverage"], winning_line=row["winning_line"])
        for game, state in zip(item["games"], row["leg_states"]):
            game["progress"] = _progress(game["ko"], state, cutoff, v)
        if row["hit"] is False:
            item.update(_v57_miss(row))
        item["standing"] = {
            "engine": website_routing.five_label(day, row.get("record")), "goal_lines": 0, "waiting_engine": None, "blockers": [], "checked_at_lock": True,
            "pool": NAMED_POOLS.get(O.named_by(day, row["record"])) or POOLS["every_league" if website_routing.v58(day) else "big_leagues"],
            "matches": [{"match": f"{f['home_team']} v {f['away_team']}", "lineups": lineup,
                         "injuries": _known_words(known)[0], "goals": _known_words(known)[1],
                         "measured_xg": None, "missing": 0, "checks": 0, "prices": prices}
                        for f, lineup, known, prices in zip(row["fixtures"], row["lineups"], row["known"], row["prices"])]}
        item["risk"] = _risk_view(row["risk"])
        item["standing"]["made"] = _v65("of_record", root, day, row["record"], "official", row["actual_scores"])
        item["ahead"] = _ahead(root, day)
        out[day] = item
    for day in O.closed_days(root, cutoff):
        out.setdefault(day, _no_double(day, O.NOT_RECORDED, O.end_of_day_utc(day).isoformat()))
    for day in O.open_days(cutoff):
        if day in out:
            continue
        named = _named_pair(O, root, cutoff, day)
        if named and named["state"] == "closed":     # its deadline passed: never "still waiting"
            out[day] = {**_no_double(day, "owner_no_pair", named["closes"]), "named": named}
            continue
        # Before V56 decides: a labelled preview of its likeliest pair (owner, 21 Dec 2026), or
        # no lines when no kickoff window can still qualify. A preview never counts as a pick.
        try:
            preview = O.outlook(root, cutoff, day)
        except Exception:  # noqa: BLE001  a preview is optional; the day still shows its state
            LOG.exception("V56 preview unavailable")
            preview = None
        if not preview:
            waiting = "owner_waiting" if O.owner_day(day) else O.WAITING
            if website_routing.v58(day):
                waiting = "world_owner_waiting" if O.owner_day(day) else "world_waiting"
            out[day] = _no_double(day, waiting, O.end_of_day_utc(day).isoformat())
            out[day]["ahead"] = _ahead(root, day, cutoff)
            if named:
                out[day].update(named=named, note=named["note"])
            continue
        item = _double(day, preview["fixtures"], preview["lines"], False, v, big)
        item.update(ten=None, won10=None, five_only=True, preview_only=True, locks_at=preview["decides_from"],
                    decides_by=preview["decides_by"], preview_pairs=preview["pairs"], as_of=preview["as_of"],
                    owner_pair=bool(O.owner_day(day)), named_by=O.named_by(day), ahead=_ahead(root, day, cutoff), engine=website_routing.five_engine(day, preview), named=named,
                    risk=_risk_view(preview.get("risk")), blend=preview.get("blend"), readiness=preview.get("readiness") or [], readiness_at=preview.get("readiness_at"))
        if preview.get("combined"):
            item["standing"] = {"engine": website_routing.five_label(day, preview), "goal_lines": 0, "waiting_engine": None, "blockers": [], "checked_at_lock": False, "matches": [],
                                "pool": NAMED_POOLS.get(item["named_by"], "Eligible matches"), "made": preview["combined"]}
        out[day] = item
    return out


def _ahead(root, day, now=None):
    """How V65 named this day's two matches a day ahead, or what it is waiting for, or None."""
    try:
        import v65_early
        return v65_early.about(root, day, now)
    except Exception:  # noqa: BLE001
        LOG.exception("The day-ahead choice is unavailable")
        return None


def _week(root, now):
    """The coming days: the pair V65 named or, further ahead, its favourite, which is no pick. Or None."""
    try:
        import v65_week
        return v65_week.view(root, now)
    except Exception:  # noqa: BLE001
        LOG.exception("The week ahead is unavailable")
        return None


def _v65(what, *args):
    """One view of the engine that decides now (``v65_site``), or None. The page never depends on it."""
    try:
        import v65_site
        return getattr(v65_site, what)(*args)
    except Exception:  # noqa: BLE001
        LOG.exception("The engine's own details are unavailable")
        return None


def _unofficial(root, cutoff, finals):
    """The pairs the owner named himself, by day. Never part of the official picks or their record."""
    try:
        import unofficial_pair
        import v59_owner_pair as owner
        rows = [unofficial_pair.view(root, cutoff, day, finals, track) for day in owner.own_days()[-7:] for track, _ in owner.extras(day)]
        return [{**r, "lines": [[a, b, round(100*p, 2)] for (a, b), p in zip(r.get("lines") or [], r.get("chances") or [])],
                 "coverage": round(100*r["coverage"], 1) if r.get("coverage") else None} for r in rows]
    except Exception:  # noqa: BLE001  the page never depends on it
        LOG.exception("Unofficial pick unavailable")
        return []


def _unofficial_waits(rows):
    """What each open unofficial pick still waits for. With the pick's details, which may speak of prices and their sources."""
    return {r["day"] if r["track"] == "unofficial" else f"{r['day']} {r['track']}": r.pop("problems") for r in rows if "problems" in r}


def _data_check(root, now):
    """What had been received for each match of the official and the owner's own pairs, and what Claude found for it. Weight zero."""
    try:
        import v68_ai
        import v68_check
        from v68_config import later, sydney_day
        today, out = sydney_day(now), {}
        for n in range(-3, 3):
            rows = [v68_check.view(c) for c in v68_check.cards(root, later(today, n)) if any(w.startswith("V65") for w in c["for"])]
            if rows:
                out[later(today, n)] = rows
        import claude_first
        from zz_agent_tools import TRACKS
        first = {day if track == "official" else f"{day} {track}": {"state": note["state"], "said": note["said"]}
                 for n in range(-3, 3) for day in [later(today, n)] for track in TRACKS for note in [claude_first.kept(root, day, track)] if note}
        return {"days": out, "today": v68_ai.day_record(root, now.date().isoformat()), "first": first}
    except Exception:  # noqa: BLE001  the page never depends on it
        LOG.exception("The data check is unavailable")
        return {"days": {}, "today": None, "first": {}}


def _unofficial_made(root, rows):
    """How each unofficial pick was made and what its review says: shown with the pick's details, which may name engines."""
    try:
        import unofficial_pair
        first = unofficial_pair.FIRST          # its key is the plain day, the second pair's is "<day> unofficial_2"
        saved = {(r["day"], r["track"]): _read(unofficial_pair.path_of(root, r["day"], r["track"])) for r in rows if r["state"] in ("locked", "verified", "void")}
        return {day if track == first else f"{day} {track}": _v65("of_record", root, day, rec, track) for (day, track), rec in saved.items() if rec}
    except Exception:  # noqa: BLE001
        LOG.exception("Unofficial details unavailable")
        return {}


def _v64(root, cutoff, finals):
    """The separate V64 Unofficial section, or nothing at all: it is private until the owner switches it on."""
    try:
        import v64_site
        found = v64_site.view(root, cutoff, finals)
        return {"v64": found} if found else {}
    except Exception:  # noqa: BLE001  the page never depends on it
        LOG.exception("V64 section unavailable")
        return {}


OUTCOMES = ("win", "draw", "loss")


def _outcome_pick(probabilities):
    return OUTCOMES[max(range(3), key=lambda i: probabilities[i])]


def _match_outcome(score):
    try:
        home, away = map(int, score.split("-"))
        if min(home, away) < 0:
            return None
        return "win" if home > away else "loss" if home < away else "draw"
    except (AttributeError, TypeError, ValueError):
        return None


def _outcome_results(games):
    """Only verified finished fixtures with a frozen pre-match 1X2 prediction."""
    rows = []
    seen = set()
    for game in games:
        actual = _match_outcome(game.get("final"))
        pick = game.get("outcome_pick")
        if (not game.get("locked") or game.get("state") != "done" or
                actual is None or pick not in OUTCOMES or game["id"] in seen):
            continue
        seen.add(game["id"])
        rows.append({**game, "outcome": actual, "correct": actual == pick})
    return sorted(rows, key=lambda g: (g["ko"], g["id"]), reverse=True)


def _outcome_summary(rows):
    total = len(rows)
    correct = sum(row["correct"] for row in rows)
    counts = {key: sum(row["outcome"] == key for row in rows) for key in OUTCOMES}
    return {"total": total, "correct": correct, "incorrect": total - correct,
            "accuracy": round(100 * correct / total, 1) if total else None,
            "loss_rate": round(100 * (total - correct) / total, 1) if total else None,
            "counts": counts,
            "rates": {key: round(100 * count / total, 1) if total else None
                      for key, count in counts.items()}}


def _service(base, doubles, today=None):
    """What is running now, when it last finished a cycle, and its record against its own estimates."""
    status = _read(base / "v52" / "status.json") or {}
    cycle = status.get("cycle") or {}
    if today is None:   # the Sydney date now, never the latest day listed (tomorrow can be listed)
        from zoneinfo import ZoneInfo
        today = datetime.now(ZoneInfo("Australia/Sydney")).date().isoformat()
    v56 = website_routing.shows(website_routing.V56_BIG, today)
    since = website_routing.V56_FROM_DAY if v56 else website_routing.V52_FROM_DAY
    if v56 and website_routing.v58(today):
        since = website_routing.V58_FROM_DAY
    engine = website_routing.five_engine(today) if v56 else "V52"
    if v56:
        import v63_double as hybrid
        import v57_big_five as daily
        try:
            import v65_double as v65
            folder = daily.folder(base.parent)
            reg, own = hybrid.registration(folder), v65.registration(folder) if v65.enabled(base.parent) else None
            if reg and today >= max(hybrid.FIRST, hybrid.V.sydney_day(reg["started"])):
                engine, since = "V63", max(hybrid.FIRST, hybrid.V.sydney_day(reg["started"]))
            if own and today >= max(v65.FIRST, hybrid.V.sydney_day(own["started"])):
                engine, since = "V65", max(v65.FIRST, hybrid.V.sydney_day(own["started"]))
        except hybrid.base.BAD:
            engine = "unverified"
    # Each engine's record against its own estimates, from the day it became the website's pick.
    settled = [d for d in doubles if d.get("estimate") is not None and isinstance(d.get("won5"), bool)
               and d["day"] >= since and bool(d.get("five_only")) == v56
               and (engine not in ("V63", "V65") or d.get("engine") == engine)]
    # Days that should have a recorded outcome but do not (a V56 skip is a no-pick day, not a miss).
    failed = ("v56_not_recorded", "v56_invalid") if v56 else ("missed_lock", "awaiting_decision")
    missed = [d["day"] for d in doubles if d.get("status") in failed]
    checks = ((_read(base / "v51" / "status.json") or {}).get("scan") or {}).get("price_checks") or {}
    return {"engine": engine, "release": _v65("release", base.parent, datetime.now(timezone.utc)), "last_cycle": cycle.get("checked_at_utc"), "state": cycle.get("state"),
            "locking_soon": checks.get("locking_soon"), "freshly_priced": checks.get("priced_within_the_hour"),
            "settled": len(settled), "wins": sum(d["won5"] for d in settled),
            "expected": round(sum(d["estimate"] for d in settled), 2), "since": since,
            "missed_days": len(missed)}


_CODE = None


def _agents(root, now):
    """The agents' own records, and whether this server runs the website code last checked on main."""
    try:
        import zz_agents
        if _CODE is None:          # what this process loaded, not what a later update leaves on disk
            _served_code()
        view = zz_agents.control_centre(root, now)
        newest = view.get("code")
        view["newest_code"] = None if not newest else newest == _CODE
        return view
    except Exception:  # noqa: BLE001  the match screens never depend on the agents
        LOG.exception("The agents' records could not be read")
        return {"available": False, "agents": []}


def _performance(items, field):
    """Observed hit rate: one trial per locked, verified prediction, never previews."""
    locked = [x for x in items if x.get("locked")]
    settled = [x[field] for x in locked
               if x.get("status") != "void" and x.get("state") != "void"
               and isinstance(x.get(field), bool)]
    wins = sum(settled)
    void = sum(x.get("status") == "void" or x.get("state") == "void" for x in locked)
    return {"wins": wins, "losses": len(settled) - wins, "settled": len(settled),
            "pending": len(locked) - len(settled) - void, "void": void,
            "rate": round(100 * wins / len(settled), 1) if settled else None}


_HISTORY = {"view": None, "busy": False}


def _history_job(root, now):
    import exact_five_history
    try:
        view = exact_five_history.build(root, now)
        with _LOCK:
            _HISTORY["view"] = view
    except Exception:  # noqa: BLE001  keep the last good history
        LOG.exception("The Exact Five history could not be built")
    finally:
        with _LOCK:
            _HISTORY["busy"] = False


def _history(root, now, *, wait, build_view=True):
    """Exact Five history and the method catalogue for the records pages (read-only).

    Built apart from the match screens so they never wait for it or fail with it:
    the live site rebuilds it in the background and shows the last good copy
    meanwhile (``wait`` is for direct calls and tests)."""
    try:
        import method_registry
        registry = method_registry.registry(Path(__file__).parent)
    except Exception:  # noqa: BLE001
        LOG.exception("The method list could not be built")
        registry = None
    if not build_view:
        return {"exact_five": None, "registry": registry}
    if wait:
        _history_job(root, now)
    else:
        with _LOCK:
            start = not _HISTORY["busy"]
            _HISTORY["busy"] = True
        if start:
            threading.Thread(target=_history_job, args=(root, now), daemon=True).start()
    with _LOCK:
        return {"exact_five": _HISTORY["view"], "registry": registry}


def build(root=None, now=None, *, history=True):
    """Everything the website shows, from the saved records at ``now``.

    ``history=False`` leaves out the slow Exact Five history; the caller adds its last good copy."""
    import v47_pro_five as v
    import v48_daily_pair as pair
    import v49_single_seven as seven
    import v50_big_games as big
    import v50_match_coverage as coverage
    import v51_full_evidence as F
    import v52_live as F52
    root = Path(root or v.ROOT)
    base = root / v.OUT_NAME
    cutoff = v.utc(now or datetime.now(timezone.utc))
    today = v.sydney_day(cutoff)
    newest = F.WEBSITE_FROM_DAY      # from this Sydney day every score shown is V51's
    finals = v._results(root)

    rows = [r for r in v.candidate_rows(root, cutoff) if r.get("probs")
            and v.utc(r["forecast"]["kickoff_utc"]) > cutoff]
    by_day, games, views = {}, [], {}
    for row in rows:
        day = v.sydney_day(row["forecast"]["kickoff_utc"])
        if day >= newest:
            continue
        if v.utc(row["forecast"]["kickoff_utc"]) - cutoff > v.MIN_LEAD:
            by_day.setdefault(day, []).append(row)
        if day not in views:
            views[day] = big.analyst(root, day, cutoff)
        probs = coverage.approved_grid(row, views[day], big)
        if probs is not None:
            games.append(_game(row, probs, big, v))

    # From 12 Dec every game shown is the newest model's: V51 until V52's start, then V52
    # (every game locking from V52_START_UTC; only V52 from V52_FROM_DAY). A V52 record of
    # a game replaces V51's record of the same game on the transition day.
    v51_locked = {}
    for item in F.grade_games(root, cutoff, finals):
        game = _v51_locked_game(item["record"], item["final"], cutoff, big, v)
        if game["day"] < website_routing.V52_FROM_DAY:
            v51_locked[game["id"]] = game
    for item in F52.E.grade_games(root, cutoff, finals, from_day="0000"):
        game = _v51_locked_game(item["record"], item["final"], cutoff, big, v)
        v51_locked[game["id"]] = game
    previewed = set()
    for sub, module, last_day in (("v52", F52.E, "9999-12-31"), ("v51", F, website_routing.V52_FROM_DAY)):
        preview = _read(base / sub / module.PREVIEW_FILE) or {}
        for g in preview.get("games") or []:
            lock = v.utc(g.get("locks_at_utc") or (v.utc(g["kickoff_utc"]) - timedelta(minutes=60)).isoformat())
            if (newest <= g["day"] < last_day and g["fixture_id"] not in v51_locked
                    and g["fixture_id"] not in previewed and cutoff < lock):
                games.append(_v51_preview_game(g, big, v))
                previewed.add(g["fixture_id"])

    boards = {r["day"]: r for r in big.evaluate(root=root, now=cutoff)["board"]["rows"] if r["day"] < newest}
    sevens = {r["day"]: r for r in seven.evaluate(root=root, now=cutoff)["rows"] if r["day"] < newest}
    pairs = {r["day"]: r for r in pair.evaluate(root=root, now=cutoff)["rows"] if r["day"] < newest}
    yesterday = (date.fromisoformat(today) - timedelta(days=1)).isoformat()
    for day in (yesterday, today):
        record = _read(base / big.BOARD_DIR / f"{day}.json") if day in boards else None
        if record:
            games += _played(record, boards[day], cutoff, big, v)
    seen = set()
    games = [g for g in games if not (g["id"] in seen or seen.add(g["id"]))]
    order = {"next": 0, "live": 1, "done": 2, "void": 3}
    games.sort(key=lambda g: (g["day"], order[g["state"]], not g["big"], g["ko"], g["home"]))

    picks = _picks(base, by_day, boards, sevens, v, big, seven)
    picks = [p for p in picks if p["day"] < newest]
    v51_picks = {d: p for d, p in _v51_picks(base, F, F.grade_singles(root, cutoff, finals), cutoff, v).items()
                 if d < website_routing.V52_FROM_DAY}
    v52_picks = _v51_picks(base, F52.E, F52.E.grade_singles(root, cutoff, finals), cutoff, v, sub="v52")
    picks += sorted({**v51_picks, **{d: p for d, p in v52_picks.items() if d >= website_routing.V52_FROM_DAY}}.values(),
                    key=lambda p: p["day"])
    upcoming = next((p for p in picks if p["status"] != "void" and v.utc(p["ko"]) > cutoff), None)
    focus = (upcoming or next((g for g in games if g["state"] == "next"), None) or {"day": today})["day"]
    first = date.fromisoformat(yesterday if any(g["day"] == yesterday for g in games) else today)
    # Keep the short match calendar unchanged, but expose every saved board
    # forecast in the archive. Locked records take precedence over previews.
    archived = {}
    for day, graded in sorted(boards.items()):
        record = _read(base / big.BOARD_DIR / f"{day}.json")
        if record:
            for game in _played(record, graded, cutoff, big, v, include_all=True):
                archived[game["id"]] = game
    for record, graded in coverage.records(root, cutoff, v, big):
        if record.get("sydney_date", "") >= newest:
            continue
        for game in _played(record, graded, cutoff, big, v, include_all=True):
            previous = archived.get(game["id"])
            if not previous or (game.get("issued") or "") < (previous.get("issued") or ""):
                archived[game["id"]] = game
    archived = {fid: g for fid, g in archived.items() if g["day"] < newest}
    archived.update(v51_locked)
    # Use immutable predictions on the match screens, including recently settled games.
    visible = {g["id"]: g for g in games}
    visible.update({fid: g for fid, g in archived.items() if g["day"] >= yesterday and g["state"] != "void"})
    games = sorted(visible.values(), key=lambda g: (g["day"], order[g["state"]], not g["big"], g["ko"], g["home"]))
    highlights = {g["id"]: g for g in games}
    highlights.update(archived)
    all_games = sorted(highlights.values(), key=lambda g: (g["ko"], g["id"]), reverse=True)
    # One date-based mapping (website_routing) decides which series is each day's double,
    # here and in the records archive.
    doubles = [d for d in _doubles(root, base, by_day, pairs, today, cutoff, v, big, pair)
               if website_routing.shows(website_routing.V48_DAILY, d["day"])]
    doubles += [d for _, d in sorted(_v51_doubles(root, base, F, cutoff, finals, v, big).items())]
    try:
        import v52_failures
        reports52 = v52_failures.reports(root, "big")
    except Exception:  # noqa: BLE001  reports are optional on the page
        reports52 = {}
    doubles += [d for _, d in sorted(_v51_doubles(root, base, F52.E, cutoff, finals, v, big,
                                                  series=website_routing.V52_BIG, sub="v52",
                                                  outcome_folder=F52.OUTCOME_DIR, reports=reports52).items())]
    try:   # from V56_FROM_DAY the daily exact five is V56's (owner, 21 Dec 2026), never V52's
        doubles += [d for _, d in sorted(_v56_doubles(root, cutoff, finals, v, big).items())]
    except Exception:  # noqa: BLE001  the rest of the page never depends on the V56 records
        LOG.exception("V56 doubles unavailable")
    _attach_corrections(finals, games, all_games, picks, doubles)
    # Live scores are not part of this data: ``_with_live`` lays them over it at every visit.
    from website_prediction_archive import archive
    prediction_archive = archive(root, now=cutoff, finals=finals)
    prediction_archive.update(_history(root, cutoff, wait=now is not None, build_view=history))
    outcome_results = _outcome_results(all_games)
    verified_times = []
    for row in finals.values():
        try:
            stamp = v.utc(row["verified_at_utc"])
            if stamp <= cutoff:
                verified_times.append(stamp)
        except (KeyError, *v.BAD):
            continue
    unofficial = _unofficial(root, cutoff, finals)
    waits = _unofficial_waits(unofficial)
    return {"now": cutoff.isoformat(), "today": today, "focus": focus,
            "latest_verified_at": max(verified_times).isoformat() if verified_times else None,
            "days": [(first + timedelta(days=i)).isoformat() for i in range(5)],
            "games": games, "pick": upcoming,
            "results": [p for p in reversed(picks) if isinstance(p["won"], bool)],
            "picks": picks, "highlight_games": all_games, "doubles": doubles, "unofficial": unofficial, "week": _week(root, cutoff) if website_routing.shows(website_routing.V56_BIG, today) else None,
            **_v64(root, cutoff, finals),
            "prediction_archive": prediction_archive, "service": {**_service(base, doubles, today), "unofficial_made": _unofficial_made(root, unofficial), "data_check": _data_check(root, datetime.now(timezone.utc)), "unofficial_waits": waits},
            "outcome_results": outcome_results, "outcome_summary": _outcome_summary(outcome_results),
            "agents": _agents(root, cutoff),
            "performance": {"single": _performance(picks, "won"),
                            "exact": _performance(all_games, "won"),
                            "five": _performance(doubles, "won5"),
                            # V56 days have five lines only: never a pending exact ten.
                            "ten": _performance([d for d in doubles if not d.get("five_only")], "won10")}}


# ------------------------------------------------------------------ result corrections

def _attach_corrections(finals, games, all_games, picks, doubles):
    """Say where a shown final was corrected by the provider after it was first verified
    (``result_recheck``); the corrected score is already the one graded."""
    fixed = {fid: row for (provider, fid), row in finals.items()
             if provider == "API-Football" and row.get("corrected_from")}
    if not fixed:
        return
    for g in [*games, *all_games, *picks]:
        row = fixed.get(str(g.get("id")))
        if row and g.get("final") not in (None, "void"):
            g["corrected_from"] = row["corrected_from"]
            g["corrected_at"] = row.get("corrected_at_utc")
    for d in doubles:
        for g, final in zip(d.get("games") or [], d.get("finals") or []):
            row = fixed.get(str(g.get("id")))
            if row and final not in (None, "void"):
                g["corrected_from"] = row["corrected_from"]
                g["corrected_at"] = row.get("corrected_at_utc")


# ------------------------------------------------------------------ live scores

def _attach_live(games, all_games, picks, doubles, cutoff):
    """Mark games being played with their live score (``live_board``). A live score is shown
    only: it is never written to a record and never decides a hit; verified finals still do."""
    import live_board
    if abs((cutoff - datetime.now(timezone.utc)).total_seconds()) > 3600:
        return {}   # live scores belong to the present only (tests and replays never ask)
    pool = {}
    for g in [*games, *all_games, *picks, *(x for d in doubles for x in d.get("games") or [])]:
        if g.get("ko") and not g.get("final") and g.get("state") != "void" and g.get("status") != "void":
            pool[str(g["id"])] = {"id": str(g["id"]), "ko": g["ko"]}
    live = live_board.scores(list(pool.values()), cutoff)
    if not live:
        return {}

    def mark(g, pick=None):
        entry = live.get(str(g.get("id")))
        if not entry or g.get("final") or g.get("state") in ("done", "void"):
            return None
        g["live"] = dict(entry)
        if pick is not None:
            g["live"]["pick_possible"] = live_board.still_possible(pick, entry["score"])
        if "state" in g:
            g["state"] = "live"
        return entry

    for g in [*games, *all_games]:
        mark(g, (g.get("top") or [[None]])[0][0])
    for p in picks:
        entry = mark(p)
        if entry:
            p["live"]["lines_possible"] = sum(bool(live_board.still_possible(s, entry["score"])) for s, _ in p["top"])
    for d in doubles:
        if not d.get("lines") or d.get("status") == "void" or all(d.get("finals") or [None]):
            continue
        current = [None if done else mark(x) for x, done in zip(d.get("games") or [], d["finals"])]
        if not any(current):
            continue
        now_scores = [(c or {}).get("score") for c in current]   # a game not live yet constrains nothing

        def alive(line):
            return all((pick == final if final is not None else
                        score is None or live_board.still_possible(pick, score))
                       for pick, score, final in zip((line[0], line[2]), now_scores, d["finals"]))
        d["live_lines_possible"] = {"five": sum(alive(x) for x in d["lines"][:5]),
                                    "ten": sum(alive(x) for x in d["lines"][:10])}
    return live


def _with_live(data, now=None):
    """(the page data with live scores on it, the live part alone).

    The stored page data is never changed: only copies of the rows being played are marked. The
    live part is what an open page needs to update itself without receiving everything again."""
    import live_board
    now = now or datetime.now(timezone.utc)
    lists = {k: data.get(k) or [] for k in ("games", "highlight_games", "picks", "doubles")}
    rows = {}
    for g in [*lists["games"], *lists["highlight_games"], *lists["picks"], *(x for d in lists["doubles"] for x in d.get("games") or [])]:
        if g.get("ko") and not g.get("final") and "void" not in (g.get("state"), g.get("status")) \
                and live_board.in_window(live_board._utc(g["ko"]), now):
            rows[str(g["id"])] = g
    if not rows:
        return data, {"games": {}, "doubles": {}, "problem": None}

    def copies(items):
        return [dict(x) if str(x.get("id")) in rows else x for x in items]
    marked = {k: copies(lists[k]) for k in ("games", "highlight_games", "picks")}
    marked["doubles"] = [dict(d, games=copies(d["games"])) if any(str(x.get("id")) in rows for x in d.get("games") or []) else d
                         for d in lists["doubles"]]
    live = _attach_live(marked["games"], marked["highlight_games"], marked["picks"], marked["doubles"], now)
    pick = data.get("pick")
    if pick:
        marked["pick"] = next((p for p in marked["picks"] if p.get("id") == pick.get("id") and p.get("day") == pick.get("day")), pick)
    return {**data, **marked}, {
        "games": live, "problem": live_board.status(list(rows.values()), now),
        "doubles": {d["day"]: d["live_lines_possible"] for d in marked["doubles"] if d.get("live_lines_possible")}}


# ------------------------------------------------------------------ cache

_LOCK = threading.Lock()
_STATE = {"payload": None, "built": 0.0, "busy": False}


def _version(data):
    """Names one state of the page. Two builds that show the same thing have the same name."""
    shown = {k: x for k, x in data.items() if k not in ("now", "source_checked_at")}
    return hashlib.sha256(json.dumps(shown, sort_keys=True, default=str).encode()).hexdigest()[:16]


SECRET = re.compile(r"KEY|TOKEN|SECRET|PASSWORD|DATABASE|CREDENTIAL|DSN", re.I)


def _build_beside(code, what):
    """Run ``website_build`` of the repository copy in ``code``. It gets no key or password."""
    with tempfile.TemporaryDirectory(prefix="ziczac-build-") as folder:
        out = Path(folder) / "out.json"
        env = {k: x for k, x in os.environ.items() if not SECRET.search(k)}
        done = subprocess.run([sys.executable, str(code / "website_build.py"), what, str(out)], cwd=code, env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, timeout=BUILD_LIMIT)
        if done.returncode:
            raise RuntimeError(done.stderr[-1500:])
        return json.loads(out.read_text(encoding="utf-8"))


def _build_from(root):
    """The page from the repository copy, read by the code saved with it (see ``website_build``)."""
    code = Path(root).parent
    if not (code / "website_build.py").is_file():
        return build(root=root)
    try:
        fresh = _build_beside(code, "payload")
    except Exception:  # noqa: BLE001  this process can still read the same data itself
        LOG.exception("The separate website build failed")
        return build(root=root)
    agents = fresh.get("agents") or {}
    # A refresh can use an older builder that replaced V66 with "engine" before
    # passing through the raw shadow report. Translate only those legacy fields.
    for group, field in (("agents", "last_result"), ("messages", "answer")):
        for row in agents.get(group) or []:
            value = row.get(field)
            if isinstance(value, str) and value.startswith("engine shadow · {"):
                from zz_agents import _shadow_summary
                row[field] = "Shadow research · " + _shadow_summary(value.removeprefix("engine shadow · "))
    if agents.get("code"):           # the build says which code is newest; the page is served by this one
        agents["newest_code"] = agents["code"] == _served_code()
    with _LOCK:
        view = _HISTORY["view"]
        due = (not _HISTORY["busy"] and (_HISTORY.get("results") != fresh.get("latest_verified_at") or
                                         datetime.now(timezone.utc).timestamp() - _HISTORY.get("built", 0) > HISTORY_SECONDS))
        if due:
            _HISTORY.update(busy=True, results=fresh.get("latest_verified_at"), built=datetime.now(timezone.utc).timestamp())
    fresh["prediction_archive"]["exact_five"] = view
    if due:
        threading.Thread(target=_history_beside, args=(code,), daemon=True).start()
    return fresh


def _history_beside(code):
    view = None
    try:
        view = _build_beside(code, "history")
    except Exception:  # noqa: BLE001  keep the last good history
        LOG.exception("The Exact Five history could not be built")
    with _LOCK:
        _HISTORY["busy"] = False
        if view is not None:
            _HISTORY["view"] = view
            current = _STATE["payload"]
            if current and current.get("prediction_archive"):   # show it now, not at the next build
                new = {**current, "prediction_archive": {**current["prediction_archive"], "exact_five": view}}
                _STATE.update(payload=new, version=_version(new))


def _served_code():
    """The fingerprint of the code this process loaded, taken once."""
    global _CODE
    if _CODE is None:
        import zz_agent_tasks
        _CODE = zz_agent_tasks.code_mark()
    return _CODE


def _refresh(only_if_changed=False):
    try:
        with _LOCK:
            use_remote = _STATE.get("sync_enabled", False) and _STATE["payload"] is not None
        checked = None
        if use_remote:
            import website_data_sync
            if only_if_changed:
                try:
                    newer = website_data_sync.changed()
                except Exception:  # noqa: BLE001  one missed look: the full refresh reports a real outage
                    return
                if not newer:
                    with _LOCK:
                        _STATE["source_checked_at"] = datetime.now(timezone.utc).isoformat()
                    return
            root, checked = website_data_sync.snapshot()
            fresh = _build_from(root)
            fresh["source_checked_at"] = checked
        else:
            fresh = build()
        with _LOCK:
            _STATE.update(payload=fresh, version=_version(fresh), built=datetime.now(timezone.utc).timestamp(), sync_error=False)
            if checked:
                _STATE["source_checked_at"] = checked
            # Serve the bundled scores immediately; then trigger the first remote
            # sync without waiting for the normal one-minute refresh interval.
            if _STATE.get("sync_enabled") and not use_remote:
                _STATE["built"] = 0.0
    except Exception:  # keep the last good payload, and label it stale
        LOG.exception("The website data could not be refreshed")
        with _LOCK:
            _STATE["sync_error"] = True
            _STATE["built"] = datetime.now(timezone.utc).timestamp() - REFRESH_SECONDS + 15
    finally:
        with _LOCK:
            _STATE["busy"] = False


def payload():
    """The shared page data. Every call also looks, at most every ``CHECK_SECONDS``, for a new save."""
    now = datetime.now(timezone.utc).timestamp()
    with _LOCK:
        current, stale = _STATE["payload"], now - _STATE["built"] > REFRESH_SECONDS
        look = bool(_STATE.get("sync_enabled")) and now - _STATE.get("looked", 0.0) >= CHECK_SECONDS
        start = (stale or look) and not _STATE["busy"]
        if start:
            _STATE.update(busy=True, looked=now)
    if current is None:
        if start:
            _refresh()
        with _LOCK:
            current = _STATE["payload"]
            if current is None:
                return {"error": True}
            return dict(current, refreshing=_STATE.get("sync_enabled", False) and not _STATE.get("source_checked_at"),
                        source_stale=_STATE.get("sync_error", False))
    if start:
        threading.Thread(target=_refresh, kwargs={"only_if_changed": not stale}, daemon=True).start()
    with _LOCK:
        out = dict(_STATE["payload"], refreshing=stale and _STATE["busy"],
                   source_stale=_STATE.get("sync_error", False))
        if _STATE.get("source_checked_at"):
            out["source_checked_at"] = _STATE["source_checked_at"]
        if _STATE.get("version"):
            out["version"] = _STATE["version"]
        return out


# ------------------------------------------------------------------ page

PAGE_CSS = """<style>
[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stDecoration"],[data-testid="stStatusWidget"],
[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="stExpandSidebarButton"],
#MainMenu,footer{display:none!important}
html,body,.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:#071713!important;overflow:hidden!important}
[data-testid="stMainBlockContainer"],.block-container{padding:0!important;max-width:none!important}
[data-stale="true"]{opacity:1!important}
iframe[data-testid="stCustomComponentV1"],iframe[title*="ziczac_matchday"]{position:fixed!important;top:0;left:0;
width:100vw!important;height:100vh!important;height:100dvh!important;border:0!important;z-index:100000;display:block!important}
.zz-loading{position:fixed;inset:0;display:grid;place-items:center;background:#071713;color:#f5f8f4;
font:500 17px/1.4 "DM Sans",system-ui,sans-serif;text-align:center}
</style>"""
_COMPONENT = None


def _compact(data):
    """The same data with repeated matches sent once: the lists below are rows of ``highlight_games``.

    matchday_web/app.js (``unpack``) puts them back. Anything that is not an exact copy is sent whole."""
    rows = {g["id"]: g for g in data.get("highlight_games") or []}
    if not rows:
        return data
    games = [g["id"] if rows.get(g["id"]) == g else g for g in data["games"]]
    results = [[g["id"], g["outcome"], g["correct"]]
               if rows.get(g["id"]) == {k: v for k, v in g.items() if k not in ("outcome", "correct")} else g
               for g in data["outcome_results"]]
    return {**data, "games": games, "outcome_results": results}


def _component():
    global _COMPONENT
    if _COMPONENT is None:
        import streamlit.components.v1 as components
        _COMPONENT = components.declare_component("ziczac_matchday", path=str(WEB))
    return _COMPONENT


def render(st):
    if st.query_params.get("view") == "v69":       # the V69 testing engine's own page, from its own saved records
        import night_style
        import v69_site
        import website_data_sync
        with _LOCK:
            _STATE["sync_enabled"] = True
        payload()
        root = website_data_sync._MIRROR
        _component(), night_style.apply(st)
        v69_site.render(st, (root if root and (root / "data" / "v69").exists() else Path(__file__).parent) / "data")
        return
    if st.query_params.get("view") == "v68":       # the V68 consensus testing engine's own page, from its own saved records
        import v68_site
        import website_data_sync
        with _LOCK:
            _STATE["sync_enabled"] = True
        payload()
        root = website_data_sync._MIRROR
        v68_site.render(st, (root if root and (root / "data" / "v68").exists() else Path(__file__).parent) / "data")
        return
    if st.query_params.get("view") == "v67":       # the V67 testing engine's own page, from its own saved records
        import night_style
        import v67_site
        import website_data_sync
        with _LOCK:
            _STATE["sync_enabled"] = True
        payload()
        root = website_data_sync._MIRROR
        _component(), night_style.apply(st)      # the same fonts and colours as the match centre
        v67_site.render(st, (root if root and (root / "data" / "v67").exists() else Path(__file__).parent) / "data")
        return
    if st.query_params.get("view") == "v66":
        import night_style
        import v66_site
        import website_data_sync
        with _LOCK:
            _STATE["sync_enabled"] = True
        payload()
        root = website_data_sync._MIRROR
        _component(), night_style.apply(st)
        v66_site.render(st, (root if root and (root / "data").exists() else Path(__file__).parent) / "data")
        return
    with _LOCK:
        _STATE["sync_enabled"] = True
    try:   # live scores read the existing API-Football key from the app's secrets
        import live_board
        live_board.set_key(st.secrets.get("API_FOOTBALL_KEY", ""))
    except Exception:  # noqa: BLE001  no secrets file: environment variable or no live scores
        pass
    st.markdown(PAGE_CSS, unsafe_allow_html=True)
    waiting = st.empty()
    if _STATE["payload"] is None:
        waiting.markdown('<div class="zz-loading">Loading today\'s scores</div>', unsafe_allow_html=True)
    data = payload()
    try:   # live, unofficial scores of games being played (never stored, never graded)
        shown, live = _with_live(data)
    except Exception:  # noqa: BLE001  the page never fails because of live scores
        LOG.exception("Live scores could not be attached")
        shown, live = data, {"games": {}, "doubles": {}, "problem": "provider"}
    waiting.empty()
    # An open page says which version it holds. When that is still the newest, only the live part and
    # the check time are sent (about 1 KB instead of 1.5 MB), so it can ask every few seconds.
    asked = st.session_state.get("ziczac_matchday")
    asked = asked if isinstance(asked, dict) else {}
    held = asked.get("have")
    if held and held == data.get("version"):
        sent = {k: data.get(k) for k in ("version", "now", "source_checked_at", "source_stale", "refreshing")}
        sent["same"] = True
    else:
        sent = _compact(data)
    # ``answers``: Streamlit passes nothing on when all is identical, and the page would wait for a reply.
    request = _component()(data={**sent, "live": live, "answers": asked.get("at")}, view=str(st.query_params.get("view", "")),
                           date=str(st.query_params.get("date", "")),
                           chat_reply=st.session_state.get("zz_chat_reply"),
                           key="ziczac_matchday", default=None)
    chat = request.get("chat") if isinstance(request, dict) else None
    if isinstance(chat, dict) and isinstance(chat.get("id"), str):
        previous = st.session_state.get("zz_chat_reply") or {}
        if chat["id"] != previous.get("id"):
            import ziczac_chatbot
            answer = ziczac_chatbot.respond(st, chat, shown)
            st.session_state["zz_chat_reply"] = {"id": chat["id"], "answer": answer}
            st.rerun()
