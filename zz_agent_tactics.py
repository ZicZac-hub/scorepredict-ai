"""zz-tactics: how the followed teams have scored and conceded lately, and how a match could go.

* **Windows**: goals scored and conceded over the last 5, 10, 20 and 50 matches against what each opponent's strength
  led one to expect, shrunk towards that expectation, attack and defence apart, and at the match's own venue.
* **Scenarios**: ``v65_state`` plays the match minute by minute with the measured effect of the score (behind, level,
  ahead). The exact calculation and the seeded simulation must agree. "What if" answers are conditional: they say what
  would follow from an early goal, not that it will come.

None of it moves a score. Every one of these ideas was tested beside V65's grid and none earned a weight
(``research/v65/REPORT.md``). A missing input is named, never filled in.
"""
from datetime import timedelta
import json
from pathlib import Path

import numpy as np

import v51_sources as S
import v64_data as data
import v64_model as M
import v64_worker
import v65_model as X
import v65_state as G
import zz_agent_v65 as shared
from zz_agent_tools import read, utc, write

VERSION = "zz-tactics-1"
WINDOWS = (5, 10, 20, 50)
PULL = 4.
KEEP = timedelta(hours=3)                         # a dossier is worked out again after this, or when its pair changes
UNSUPPORTED = ["substitutions and bench strength", "coaches", "set pieces and counterattacks", "big chances"]


def state_model(root):
    """The studied parameters (``data/v65/state_model.json``), sealed. No file, no scenarios."""
    rec = read(Path(root) / "v65" / "state_model.json")
    import v47_pro_five as V
    if not rec or V.digest({k: v for k, v in rec.items() if k != "record_sha256"}) != rec.get("record_sha256"):
        raise ValueError("The game-state model is missing or damaged")
    return rec


def _ratio(rows, real, expected):
    a, b = sum(r[real] for r in rows), sum(r[expected] for r in rows)
    return {"matches": len(rows), "goals": a, "expected": round(b, 1), "against_expectation": round((a + PULL)/(b + PULL), 3)} if rows else None


def pasts(root, teams, now, settings):
    """{team: its matches as (day, home?, for, expected for, against, expected against, extra, fixture)}, learned in time order."""
    model, out = M.Strength(settings["strength"]), {t: [] for t in teams}
    for m in data.history(root, now):
        lh, la = model.learn(m)
        for team, home, a, b, c, d in ((m[2], True, m[4], lh, m[5], la), (m[3], False, m[5], la, m[4], lh)):
            if team in out:
                out[team].append((m[1], home, a, b, c, d, m[7], m[0]))
    return model, out


def form(rows, day, home):
    """One team's windows, venue, rest and finishing before a match on ``day``."""
    out = {"attack": {}, "defence": {}, "matches_known": len(rows)}
    for n in WINDOWS:
        out["attack"][str(n)], out["defence"][str(n)] = _ratio(rows[-n:], 2, 3), _ratio(rows[-n:], 4, 5)
        if len(rows) < n:
            break                                       # a longer window would only repeat this one
    here = [r for r in rows if r[1] is home][-10:]
    out["at_this_venue"] = {"attack": _ratio(here, 2, 3), "defence": _ratio(here, 4, 5)}
    if rows:
        out["rest_days"], out["matches_in_14_days"] = round(day - rows[-1][0], 1), sum(day - r[0] < 14 for r in rows)
    side = 0 if home else 1
    measured = [(r[2], r[6][side if r[1] is home else 1 - side]) for r in rows[-20:] if r[6] and r[6][0] is not None and r[6][1] is not None]
    out["finishing"] = ({"matches": len(measured), "goals": sum(g for g, _ in measured), "measured_xg": round(sum(x for _, x in measured), 1)}
                        if len(measured) >= 5 else None)
    return out


def formations(root, team, rows):
    """The last stored starting formations, newest first, and how often they changed."""
    found = []
    for r in reversed(rows[-10:]):
        for folder in S._cache_dirs(root):
            x = ((read(Path(folder) / f"lineup_{r[7]}.json") or {}).get("teams") or {}).get(team) or {}
            if x.get("formation"):
                found.append(str(x["formation"]))
                break
    return {"last": found[:5], "changes": sum(a != b for a, b in zip(found, found[1:]))} if found else None


def scenario(rates, saved):
    """Exact and simulated course of a match with these goal rates."""
    model, shape = saved["fitted"], np.asarray(saved["minute_shape"])
    exact = G.chain(rates, model, shape)
    drawn, about = G.simulate(rates, model, shape)
    neutral = {**model, "multiplier": {k: 1. for k in model["multiplier"]}}
    plain = G.chain(rates, neutral, shape)
    result = lambda q: {"home": round(float(np.tril(q, -1).sum()), 4), "draw": round(float(np.trace(q)), 4), "away": round(float(np.triu(q, 1).sum()), 4)}      # noqa: E731
    about["largest_difference_from_exact"] = round(float(np.abs(exact - drawn).max()), 5)
    about["agrees"] = bool(about["largest_difference_from_exact"] <= 5*about["largest_standard_error"])
    return exact, plain, {"goal_rates": [round(float(x), 3) for x in rates], "with_score_effects": result(exact), "without": result(plain),
                          "simulation": about, "what_if": G.scenarios(rates, model, shape), "live_weight": saved["live_weight"]}


def _corrected(q, exact, plain):
    out = X.grid(q)*np.maximum(exact, 1e-15)/np.maximum(plain, 1e-15)
    return X.grid(out/out.sum())


def task(ctx):
    root, now = ctx.root, ctx.now
    saved, settings, folder = state_model(root), v64_worker.weights(root), shared.folder(root) / "tactics"
    open_sets = shared.sets(root, now)
    grids = {str(f["fixture_id"]): (q, s["sha256"]) for s in open_sets for f, q in zip(s["fixtures"], s["grids"])}
    wanted, due = shared.watched(root, now), []
    for why, f in wanted:
        old = read(folder / f"{f['fixture_id']}.json") or {}
        if not old or now - utc(old["written_at"]) > KEEP or old.get("set_sha256") != grids.get(str(f["fixture_id"]), (None, None))[1]:
            due.append((why, f))
    agree = True
    if due:
        teams = {str(f[k]) for _, f in due for k in ("home_team_id", "away_team_id")}
        model, past = pasts(root, teams, now, settings)
        for why, f in due:
            fid, home, away = str(f["fixture_id"]), str(f["home_team_id"]), str(f["away_team_id"])
            day = data.day_number(f["kickoff_utc"])
            q, sha = grids.get(fid, (None, None))
            seen = model.rates(home, away, int(f.get("league_id") or 0), day)
            own = M.strength_rates(seen, settings["strength_line"])
            rates = [float((X.grid(q)*m).sum()) for m in (X.H, X.A)] if q is not None else list(own) if own else None
            body = {"version": VERSION, "why": why, "written_at": now.isoformat(), "fixture_id": fid, "match": f"{f['home_team']} v {f['away_team']}", "kickoff": f["kickoff_utc"],
                    "set_sha256": sha, "rates_from": "the engine's grid" if q is not None else "team strength" if own else None,
                    "home": {"team": f["home_team"], **form(past[home], day, True), "formation": formations(root, home, past[home])},
                    "away": {"team": f["away_team"], **form(past[away], day, False), "formation": formations(root, away, past[away])},
                    "course": None, "not_available": UNSUPPORTED}
            if rates:
                _, _, body["course"] = scenario(rates, saved)
                agree &= body["course"]["simulation"]["agrees"]
            write(folder / f"{fid}.json", json.loads(json.dumps(body, allow_nan=False)))
    if not agree:
        ctx.issue("scenario_check", "simulation", "The simulated match scenarios do not agree with the exact calculation", "zz-tactics", "fail")
    views = {}
    for s in open_sets:
        changed = []
        for q in s["grids"]:
            exact, plain, _ = scenario([float((X.grid(q)*m).sum()) for m in (X.H, X.A)], saved)
            changed.append(_corrected(q, exact, plain))
        views[f"{s['day']}_{s['track']}"] = {"set_sha256": s["sha256"], "any_line": round(shared.coverage(changed, s["lines"]), 5)}
    for old in folder.glob("*.json"):
        if utc((read(old) or {}).get("kickoff") or now) < now - timedelta(days=3):
            old.unlink()
    notes = []
    for s in open_sets:
        v = views[f"{s['day']}_{s['track']}"]["any_line"]
        notes.append(f"{s['day']} {s['track']}: {v:.1%} with score effects against {s['coverage']:.1%}")
    return {"summary": f"{len(wanted)} matches followed, {len(due)} worked out again" + (f"; {notes[0]}" if notes else ""),
            "metrics": {"followed": len(wanted), "updated": len(due), "simulation_agrees": agree, "live_weight": saved["live_weight"], "research_only": True, "live_change": False},
            "views": views,
            "finding": {"sources": ["stored match history", f"game-state model of {saved['made'][:10]}, {saved['fitted']['matches']} matches"],
                        "confidence": "windows are shrunk towards expectation; scenarios agree with an exact calculation" if agree else "scenarios failed their check",
                        "observations": notes or [f"{len(due)} dossiers written"], "recommendations": [], "influence": "none: no scenario or form window earned a weight in its test",
                        "next": "again in three hours, or when the pair changes"}}
