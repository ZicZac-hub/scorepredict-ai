"""What was really known about one match, input by input. Reporting only: no score or price reads this.

Until 26 Dec 2026 a record named "API-Football" as the source of injuries whenever that provider had
answered at all. In the six V63 matches settled by then the answer was "no injury feed for this league",
and ``api_football_share`` still read 1.0. That share only says who supplied what arrived. It never meant
that the evidence was complete.

Each input now has separate answers: who was asked, when it was received, what the provider covers, what
state that leaves, whether the forecast could use it, and the weight it really had.
"""
from datetime import timedelta

import v47_pro_five as V
import v51_full_evidence as F
import v51_sources as S

VERSION = "v63-evidence-1"
REPORTED, NONE_REPORTED, UNSUPPORTED = "reported", "none_reported", "unsupported"
UNKNOWN, FAILED, STALE, NOT_CHECKED = "unknown", "failed", "stale", "not_checked"
USABLE = (REPORTED, NONE_REPORTED)
INJURY_STATES = {"reported": REPORTED, "none_reported": NONE_REPORTED, "feed_not_covered": UNSUPPORTED,
                 "feed_unknown": UNKNOWN, "team_mismatch": UNKNOWN, "not_checked": NOT_CHECKED}
# Twice the collector's own refresh interval: one missed round is not yet stale.
MAX_AGE = {"injuries": 2*S.INJURY_REFRESH, "players": 2*S.PLAYER_REFRESH, "prediction": 2*S.PREDICTION_REFRESH}
WORDS = {REPORTED: "reported", NONE_REPORTED: "covered, nobody reported", UNSUPPORTED: "not supplied for this league",
         UNKNOWN: "coverage unknown", FAILED: "the last request failed", STALE: "too old to rely on",
         NOT_CHECKED: "not checked"}


def _aged(state, received, cutoff, part):
    limit = MAX_AGE.get(part)
    if state in USABLE and limit and (received is None or V.utc(cutoff) - V.utc(received) > limit):
        return STALE
    return state


def _failed(asked, part, received, cutoff):
    """True when the newest request for this part, known by the cutoff, ended without an answer."""
    note = ((asked or {}).get("parts") or {}).get(part) or {}
    try:
        return (note.get("outcome") == "no_usable_answer" and V.utc(note["at"]) <= V.utc(cutoff)
                and (received is None or V.utc(received) < V.utc(note["at"])))
    except V.BAD:
        return False


def _row(state, *, provider="API-Football", received=None, weight=0.0, coverage=None, **more):
    return {"requested_from": provider, "received_at_utc": received, "coverage": coverage, "state": state,
            "usable": state in USABLE, "model_weight": weight, **more}


def _xg_proof(info, ev, cutoff):
    """Only the measured games selected by the estimator, including the venue restriction."""
    source, receipts = info.get("xg_provider") or {}, ev.get("xg_receipts") or {}
    groups = source.get("fixtures") or {}
    try:
        if (ev.get("inputs") or {}).get("reconstructed") or any(
                not groups[k] or len(set(groups[k])) != len(groups[k]) or len(groups[k]) != source["games"][k]
                for k in ("h", "a")):
            return {}
        ids = sorted(set(groups["h"] + groups["a"]))
        used = {key: receipts[key] for key in ids}
        if any(V.utc(r["at"]) > V.utc(cutoff) or len(r["sha256"]) != 64
               or not all(c in "0123456789abcdef" for c in r["sha256"]) for r in used.values()):
            return {}
        return {"received_at_utc": max(V.utc(r["at"]) for r in used.values()).isoformat(),
                "fixtures": groups, "receipts": used, "receipts_verified": True}
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
        return {}


def states(model, cutoff, *, asked=None, coverage=None):
    """{input: row} for one match model at ``cutoff``. ``asked``: the collector's own note of its last
    requests for this match (``v59_owner_pair.asked``), so a failure is not shown as "nothing published"."""
    ev, info, used = model.get("evidence") or {}, model.get("info") or {}, set(model.get("used") or ())
    coverage = coverage or {}
    out = {}
    inj = ev.get("injuries") or {}
    state = INJURY_STATES.get(inj.get("status"), REPORTED if F.injury_covered(inj) else NOT_CHECKED if not inj.get("found") else UNKNOWN)
    state = _aged(state, inj.get("seen_at_utc"), cutoff, "injuries")
    if state in (NOT_CHECKED, STALE) and _failed(asked, "injuries", inj.get("seen_at_utc"), cutoff):
        state = FAILED
    out["injuries"] = _row(state, received=inj.get("seen_at_utc"), coverage=coverage.get("injuries"),
                           weight=float("injuries" in used))
    lu = ev.get("lineups") or {}
    parts = (ev.get("inputs") or {}).get("parts") or {}
    asked_xi = (parts.get("lineups") or {}).get("received_at_utc")
    state = (REPORTED if lu.get("found") else FAILED if _failed(asked, "lineups", asked_xi, cutoff)
             else UNSUPPORTED if coverage.get("lineups") is False else UNKNOWN if asked_xi else NOT_CHECKED)
    out["lineups"] = _row(state, provider={"goal_api": "GOAL API (fallback)"}.get(lu.get("source"), "API-Football"),
                          received=lu.get("seen_at_utc") or asked_xi, coverage=coverage.get("lineups"),
                          weight=float("lineups" in used), confirmed=bool(lu.get("found")))
    players = ev.get("players") or {}
    received = (parts.get("players") or {}).get("received_at_utc")
    state = (_aged(REPORTED, received, cutoff, "players") if received else REPORTED if players.get("found")
             else FAILED if _failed(asked, "players", received, cutoff)
             else UNSUPPORTED if coverage.get("player_statistics") is False else NOT_CHECKED)
    out["players"] = _row(state, received=received, coverage=coverage.get("player_statistics"),
                          weight=float("player_impact" in used), both_teams=bool(players.get("found")))
    received = (parts.get("prediction") or {}).get("received_at_utc")
    state = _aged(REPORTED, received, cutoff, "prediction") if ev.get("prediction") else UNKNOWN if received else (
        FAILED if _failed(asked, "prediction", None, cutoff) else NOT_CHECKED)
    out["outside_prediction"] = _row(state, received=received, weight=float("prediction" in used))
    out["team_history"] = _row(REPORTED if ev.get("games") else NOT_CHECKED, weight=float("history" in used),
                               matches=ev.get("team_games"))
    out["head_to_head"] = _row(REPORTED if ev.get("h2h") or (info.get("head_to_head") or {}).get("meetings_found")
                               else NONE_REPORTED if ev.get("games") else NOT_CHECKED, weight=float("h2h" in used))
    # Measured expected goals and an adjustment made from over/under prices are two different things.
    signal = ((model.get("v58") or {}).get("xg_totals") or {}).get("inputs") or {}
    out["measured_xg"] = _row(REPORTED if info.get("xg_provider") else NONE_REPORTED if info.get("xg_provider_short") else NOT_CHECKED,
                              weight=float("xg_provider" in used), both_teams=bool(info.get("xg_provider")),
                              used_in_goal_adjustment=bool(signal.get("relative_xg")))
    out["measured_xg"]["usable"] = bool(info.get("xg_provider"))
    out["measured_xg"].update(receipts_verified=False)
    out["measured_xg"].update(_xg_proof(info, ev, cutoff))
    out["totals_prices"] = _row(REPORTED if signal.get("totals") else NOT_CHECKED,
                                used_in_goal_adjustment=bool(signal.get("totals")))
    return {"version": VERSION, "inputs": out, "usable": sum(r["usable"] for r in out.values()), "of": len(out),
            "note": "usable inputs of those listed. Not a chance of winning, and not the provider's share"}


def of_record(leg, game):
    """The same answer for any stored lock, also one made before this module: derived, never written back."""
    saved = (game or {}).get("input_states")
    if isinstance(saved, dict) and saved.get("inputs"):
        return saved
    ev = (game or {}).get("evidence") or {}
    sources = (game or {}).get("data_sources") or {}
    known = "injury_status" in ev
    out = {"injuries": _row(INJURY_STATES.get(ev.get("injury_status"), UNKNOWN) if known else REPORTED if leg.get("injury_feed") else UNKNOWN),
           "lineups": _row(REPORTED if leg.get("lineup") else UNKNOWN, received=leg.get("lineup_at"), confirmed=bool(leg.get("lineup"))),
           "players": _row(REPORTED if sources.get("players") else NOT_CHECKED),
           "measured_xg": _row(REPORTED if sources.get("provider_xg") else NOT_CHECKED,
                               used_in_goal_adjustment=bool(goal_stage(leg, game)["measured_xg"]))}
    return {"version": VERSION, "derived": True, "inputs": out, "usable": sum(r["usable"] for r in out.values()), "of": len(out)}


def goal_stage(leg, game):
    """Where the once-only goal adjustment of this leg was made, and from what.

    ``xg_totals`` on a leg means "this step applied it". Since V58 the match forecast has already applied
    it, so the leg says False although the grid is adjusted. This names the stage instead."""
    trace = (game or {}).get("v58") or {}
    source, stage = None, "none"
    if trace.get("adjusted"):
        source, stage = trace.get("xg_totals"), "match forecast"
    elif leg.get("xg_totals"):
        source, stage = (game or {}).get("xg_totals"), "at the lock"
    used = ((source or {}).get("inputs") or {})
    return {"stage": stage, "applied": int(stage != "none"), "measured_xg": bool(used.get("relative_xg")),
            "totals_prices": bool(used.get("totals")), "bookmakers": (used.get("totals") or {}).get("books")}
