"""The outside AI services on V65's own two matches.

The older panel asks about matches that have a frozen V8 record. V65 picks from every league, so its pair often has none
(28 December 2026: both matches of the Egyptian preview). Then this module gives the panel the facts the project itself
stores about those two matches, in place of a V8 record.

* It uses the panel's own two places in a run, never more, and asks about a match once. Same switches, same services,
  same pauses after a refusal.
* The services get facts only: form, meetings, rest, players, line-ups, bookmakers' result prices and what is missing.
  No engine's scores, lines or chances, and no text found on the web.
* Answers go to ``data/llm_research/v65``, apart from the older study. They have weight 0: zz-audit compares V65 with
  and without them on the matches of the pair.
"""
from datetime import timedelta
import hashlib
import json
from pathlib import Path

from zz_agent_tools import read, utc

MODEL = "v65-evidence-1"
FOLDER = "v65"
FRESH = timedelta(hours=24)
VIEW = ("all", "last_10", "venue", "venue_last_10", "usual_scores", "latest")


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def facts(root, fixture, now):
    """The stored facts about one match as they stood at ``now``, or None when there are none for this kickoff."""
    x = read(Path(root) / "zz_agents" / "matches" / f"{fixture['fixture_id']}.json") or {}
    try:
        if (str(x["fixture_id"]) != str(fixture["fixture_id"]) or utc(x["kickoff"]) != utc(fixture["kickoff_utc"])
                or not utc(now) - FRESH <= utc(x["made_at"]) <= utc(now) or not (x.get("home_view") and x.get("away_view"))):
            return None
        out = {"home_team": x["home"], "away_team": x["away"], "league": x.get("competition"), "kickoff_utc": fixture["kickoff_utc"], "facts_made_at": x["made_at"],
               **{f"{side}_results": {k: x[f"{side}_view"].get(k) for k in VIEW} for side in ("home", "away")},
               "meetings_seen_from_home": x.get("meetings"), "rest": x.get("rest"), "players_this_season": x.get("player_facts"),
               "absences": x.get("absences") if x.get("injury_feed") not in ("feed_not_covered", None) else "no injury list for this competition",
               "confirmed_lineups": bool(x.get("lineups")), "formations": x.get("formations"),
               "bookmakers_home_draw_away_without_margin": [{"at": p["at"], "bookmakers": p["bookmakers"], "chances": p["hda"]} for p in x.get("prices") or []],
               "missing": x.get("missing") or [], "statistical_forecast": "none is supplied, so that your answer stays independent"}
        json.dumps(out, allow_nan=False)
        return out
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


def asked(root, targets):
    """Which of these matches have a saved answer for V65 about their present kickoff. One per kickoff is kept, the first.

    A match that was moved is asked about again: the old answer is not used for it (``zz_agent_v65.panel``)."""
    out = set()
    for t in targets:
        for path_ in (Path(root) / FOLDER).glob(f"{t['fixture_id']}_*.json"):
            try:
                if utc((read(path_) or {})["kickoff_utc"]) == utc(t["kickoff_utc"]):
                    out.add(str(t["fixture_id"]))
            except (KeyError, TypeError, ValueError):
                continue
    return out


def pair(data_root, panel_root, targets, bound, now, taken, least, most):
    """The two rows the panel can ask about, or ([], why not). ``taken``: matches the older panel has answers for."""
    names = {t["fixture_id"] for t in targets}
    if names & taken or names & asked(panel_root, targets):
        return [], "already answered"
    if not all(least < utc(t["kickoff_utc"]) - now <= most for t in targets):
        return [], "outside the time in which matches are asked about"
    rows = []
    for t in targets:
        known = facts(data_root, t, now)
        if known is None:
            return [], "no stored facts about one of the matches"
        rows.append({"provider": "API-Football", **t, "home_team": known["home_team"], "away_team": known["away_team"], "model_key": MODEL, "forecast_id": None,
                     "captured_at_utc": known["facts_made_at"], "input_digest": _digest(known), "predicted_score": None, "outcome_probabilities": None,
                     "facts": known, "bound_to": bound})
    return rows, "selected"


def mine(row):
    return row.get("model_key") == MODEL


def path(row, root):
    return Path(root) / FOLDER / f"{row['fixture_id']}_{row['input_digest'][:16]}.json"


def evidence(row):
    return {**row["facts"], "ai_prompt_format": "compact_v3"}
