"""Everything that is known about both teams of a pair at one cutoff, looked at in the same way for match A and match B.

Every figure is counted from stored answers received by the cutoff, and says from how many matches. What the provider does not
deliver is named in ``NOT_COLLECTED``. An estimate is called an estimate: measured expected goals and the goal rates of a model
never stand in one column. Nothing here moves a grid, a line or a weight.
"""
from collections import Counter
import math
from pathlib import Path
from statistics import median
import time

import numpy as np

import v65_state as states
import v66_evidence as evidence
import v67_config as C67
import v67_market as K
import v67_players as P
import v67_select as S67
import v68_config as C
import v68_engines as E
import v68_math as M

VERSION = "v68-dossier-1"
WINDOWS = (5, 10, 15, 20, 30, 50)
SEASON = "07-01"                             # the date at which a new season is counted. Leagues that play by calendar year differ
DRAWS, SECONDS = 100_000, 25.                # drawn match courses for each match, and how long they may take
MEASURES = ("xg", "shots", "shots_on_target", "corners", "possession", "saves", "goals_prevented")
NOT_COLLECTED = {"weather, temperature, rain, wind, pitch": "no authorised source", "travel distance and time zones": "no stadium positions stored", "referee": "not stored with the fixture lists", "attendance": "not in the provider's answers",
                 "non-penalty expected goals, expected assists, expected goals of single players": "not in the provider's answers", "pressing, defensive line, width, tempo, counterattacks, set pieces": "not in the provider's answers",
                 "big chances, progressive and dangerous attacks": "not in the provider's answers", "previous match duration and extra time": "not stored", "contract, fitness and training data": "not in the provider's answers"}


# ------------------------------------------------------------------ results of one team

def side_rows(hist, team):
    """[(day number, at home, scored, conceded, opponent, league, scored by half-time, conceded by half-time, fixture)] oldest first."""
    out = []
    for r in hist.get(team, ()):
        home = r[3] == team
        half = (r[8][0], r[8][1]) if r[8] else None
        if half and not home:
            half = half[::-1]
        out.append((r[1]/86400, home, r[5] if home else r[6], r[6] if home else r[5], r[4] if home else r[3], r[7], half and half[0], half and half[1], r[2]))
    return out


def summary(rows):
    """What a set of matches says, each share with its own number of matches."""
    if not rows:
        return {"matches": 0}
    n, f, a = len(rows), [r[2] for r in rows], [r[3] for r in rows]
    half = [r for r in rows if r[6] is not None]
    behind, ahead = [r for r in half if r[6] < r[7]], [r for r in half if r[6] > r[7]]
    goals = Counter(min(x, 5) for x in f)
    return {"matches": n, "won": sum(x > y for x, y in zip(f, a)), "drawn": sum(x == y for x, y in zip(f, a)), "lost": sum(x < y for x, y in zip(f, a)), "scored": round(sum(f)/n, 3), "conceded": round(sum(a)/n, 3), "median_scored": median(f), "median_conceded": median(a),
            "goals": {("5+" if k == 5 else str(k)): goals.get(k, 0) for k in range(6)}, "spread_of_goals": round(float(np.std(f)), 3), "clean_sheets": sum(y == 0 for y in a), "without_a_goal": sum(x == 0 for x in f), "both_scored": sum(x > 0 and y > 0 for x, y in zip(f, a)), "over_2_5": sum(x + y > 2 for x, y in zip(f, a)),
            "behind_at_half_time": {"matches": len(behind), "not_lost": sum(r[2] >= r[3] for r in behind)}, "ahead_at_half_time": {"matches": len(ahead), "won": sum(r[2] > r[3] for r in ahead)}, "half_times_known": len(half)}


def strength_of(hist, rows):
    """The mean goal difference of the opponents over their own last 20 matches: how hard the schedule was."""
    out = []
    for r in rows:
        own = side_rows(hist, r[4])[-20:]
        if len(own) >= 8:
            out.append(sum(x[2] - x[3] for x in own)/len(own))
    return {"opponents_known": len(out), "mean_goal_difference": round(sum(out)/len(out), 3) if out else None}


def team(hist, fit, f, t, name, at_home):
    rows, now = side_rows(hist, t), f["ko"]/86400
    year = C.stamp(f["ko"]).year - (C.stamp(f["ko"]).strftime("%m-%d") < SEASON)
    start = C.utc(f"{year}-{SEASON}T00:00:00Z").timestamp()/86400
    last5, last20 = summary(rows[-5:]), summary(rows[-20:])
    scores = Counter(f"{r[2]}-{r[3]}" for r in rows[-50:])
    trend = None if len(rows) < 20 else round((last5["scored"] - last5["conceded"]) - (last20["scored"] - last20["conceded"]), 3)
    return {"team": name, "matches_known": len(rows), "last": {str(n): summary(rows[-n:]) for n in WINDOWS if len(rows) >= min(n, 5)}, "home": summary([r for r in rows if r[1]][-30:]), "away": summary([r for r in rows if not r[1]][-30:]), "here": "home" if at_home else "away",
            "this_season": summary([r for r in rows if r[0] >= start]), "last_season": summary([r for r in rows if start - 365.25 <= r[0] < start]), "this_league": summary([r for r in rows if r[5] == f["l"]][-50:]), "usual_scores": scores.most_common(6),
            "better_or_worse_than_its_20": trend, "schedule": strength_of(hist, rows[-10:]), "rest_days": round(now - rows[-1][0], 2) if rows else None, "matches_in_7_14_28_days": [sum(now - r[0] <= d for r in rows) for d in (7, 14, 28)],
            "new_in_this_league": sum(r[5] == f["l"] for r in rows) < 5}


def meetings(hist, f):
    """The last ten meetings from the home side's view. The age says how little an old one is worth."""
    rows = [r for r in side_rows(hist, f["h"]) if r[4] == f["a"]]
    now = f["ko"]/86400
    return {"known": len(rows), "last_5": summary(rows[-5:]), "last_10": summary(rows[-10:]), "at_this_ground": summary([r for r in rows if r[1]][-10:]), "latest": [{"day": C.stamp(r[0]*86400).date().isoformat(), "at_this_ground": r[1], "score": f"{r[2]}-{r[3]}" if r[1] else f"{r[3]}-{r[2]}", "years_ago": round((now - r[0])/365.25, 1)} for r in rows[-10:][::-1]],
            "older_than_two_years": sum(now - r[0] > 730 for r in rows[-10:]), "note": "Squads and coaches change. Meetings have no weight of their own in any grid"}


def measured(root, hist, t, cut):
    """Means of really measured match statistics, each with its own number of matches. Nothing is filled in."""
    got = evidence.measured(Path(root)/"v47_pro_five"/"v51", hist.get(t, []), t, cut)
    out = {"matches_asked": min(len(hist.get(t, [])), 20), "with_a_measurement": len(got["games"]), "source": got["source"]}
    for key in MEASURES:
        for k in (key, key + "_against"):
            some = [g[k] for g in got["games"] if k in g]
            if some:
                out[k] = {"mean": round(sum(some)/len(some), 3), "matches": len(some)}
    return out


# ------------------------------------------------------------------ courses of the match

def courses(root, rates):
    """100,000 drawn match courses from two goal rates with a fixed seed, checked against the exact calculation, and plain what-ifs."""
    model = C.read(Path(root)/"v67"/"state_model.json")
    if not C.intact(model):
        return {"error": "data/v67/state_model.json is missing or was changed"}
    fitted, shape = model["fitted"], model["minute_shape"]
    exact, total, n, runs, began = states.chain(rates, fitted, shape), np.zeros((M.G, M.G)), 0, [], time.monotonic()
    while n < DRAWS and time.monotonic() - began < SECONDS:
        q, about = states.simulate(rates, fitted, shape, seed=states.SEED + len(runs))
        total, n = total + q*about["draws"], n + about["draws"]
        runs.append(about)
    q = total/n
    sides = lambda g: {k: round(float(g[m].sum()), 4) for k, m in M.SIDES.items()}                                          # noqa: E731
    half = states.intensities(rates, fitted, shape)[0]
    scoreless = float(np.prod(1 - half[:states.HALF].sum(1)))
    return {"draws": n, "seeds": [states.SEED, states.SEED + len(runs) - 1], "largest_gap_to_exact": round(float(np.abs(q - exact).max()), 5), "largest_standard_error": round(float(np.sqrt(q*(1 - q)/n).max()), 5), "converged": float(np.abs(q - exact).max()) < .005,
            "result": sides(q), "result_exact": sides(exact), "no_goal_by_half_time": round(scoreless, 4), "scorer_of_first_goal_wins": round(float(np.mean([r["scorer_of_first_goal_wins"] for r in runs])), 4), "what_if": states.scenarios(rates, fitted, shape),
            "four_goals_or_more": round(float(q[M.H + M.A >= 4].sum()), 4), "fitted_on": "goals before and after half-time of finished matches. Red cards, penalties and single substitutions are inside those goals and are not drawn by themselves", "used_in_the_forecast": False}


def score_models(m, f, pool):
    """The mathematical families from the same two goal rates, each with its likeliest scores and its distance from the grid in use."""
    out = {}
    for name, q in E.families(m, f).items():
        v = M.X.view(q)
        out[name] = {"top": v["top"][:5], "result": v["result"], "distance_from_the_grid_in_use": round(M.X.X.moved(q, pool), 4)}
    return out


# ------------------------------------------------------------------ one match

def match(m, row, pool):
    """Both teams, their players, the prices and the match courses. ``row``: the raw fixture. ``pool``: V68's grid."""
    hist, cut, w = m.fit.hist, m.cutoff.timestamp(), S67.wide(row)
    out = {"fixture": {k: w.get(k) for k in ("fixture_id", "home_team", "away_team", "league", "country", "kickoff_utc")}, "cutoff": m.cutoff.isoformat(), "teams": [team(hist, m.fit, row, row["h"], row["home"], True), team(hist, m.fit, row, row["a"], row["away"], False)],
           "meetings": meetings(hist, row), "measured": [measured(m.root, hist, t, cut) for t in (row["h"], row["a"])]}

    def part(name, make):
        try:
            out[name] = make()
        except Exception as exc:  # noqa: BLE001  a gap is written down and costs nothing else
            out[name] = {"error": f"{type(exc).__name__}: {exc}"[:160]}
    part("strength", lambda: m.football.teams(row))
    part("players", lambda: P.report(m.root, m.squads, w, m.cutoff)[0])
    rates = list(M.X.view(pool)["expected_goals"])
    part("courses", lambda: courses(m.root, rates))
    part("score_models", lambda: score_models(m, row, pool))
    got, why = K.answer(m.root, w, m.cutoff, m.s67["market"])
    part("prices", lambda: {"why": why} if got is None else {"bookmakers": sorted(got["lists"]), "rates_said_by_prices": [round(x, 4) for x in got["rates"]], "refused": got["refused"], **K.doubts(got, m.s67["market"])[0], "handicaps": K.handicaps(K.answers(m.root, w["fixture_id"]), w, m.cutoff, got["grid"]),
                                                               "markets": sorted({k for b in got["goal_lists"].values() for k in b}), "capped": capped(got["lists"])})
    part("movement", lambda: K.movement(m.root, w, m.cutoff, m.s67["market"]))
    out["not_collected"] = NOT_COLLECTED
    out["findings"] = findings(out)
    return out


def capped(lists):
    """{bookmaker: {price, scores}} where one highest price stands on many scores: an artificial limit and no opinion."""
    out = {}
    for name, x in lists.items():
        top = max(x.values())
        n = sum(p == top for p in x.values())
        if n >= 5:
            out[name] = {"price": top, "scores": n}
    return out


def findings(d):
    """What stands out, in plain words. Facts with their counts, never a reason by itself to change a line."""
    out = []
    for t, x in zip(d["teams"], d["measured"]):
        five, twenty = t["last"].get("5"), t["last"].get("20")
        if twenty and twenty["matches"] >= 15:
            if twenty["without_a_goal"]/twenty["matches"] >= .4:
                out.append(f"{t['team']} stayed without a goal in {twenty['without_a_goal']} of the last {twenty['matches']} matches")
            if twenty["clean_sheets"]/twenty["matches"] >= .45:
                out.append(f"{t['team']} kept {twenty['clean_sheets']} clean sheets in the last {twenty['matches']} matches")
            if twenty["over_2_5"]/twenty["matches"] >= .65:
                out.append(f"{t['team']}'s matches had three goals or more in {twenty['over_2_5']} of the last {twenty['matches']}")
        if five and t["better_or_worse_than_its_20"] is not None and abs(t["better_or_worse_than_its_20"]) >= 1:
            out.append(f"{t['team']}: goal difference a match {'better' if t['better_or_worse_than_its_20'] > 0 else 'worse'} by {abs(t['better_or_worse_than_its_20']):.1f} in the last five than in the last twenty. Five matches say little")
        if t["matches_in_7_14_28_days"][0] >= 2:
            out.append(f"{t['team']} played {t['matches_in_7_14_28_days'][0]} matches in the seven days before")
        if t["matches_known"] < 20:
            out.append(f"only {t['matches_known']} earlier matches of {t['team']} are known")
        if x["with_a_measurement"] < 5:
            out.append(f"measured shots or expected goals of {t['team']}: {x['with_a_measurement']} matches, too few to say anything")
    gone = (d.get("players") or {}).get("absences") or {}
    if gone.get("state") in (None, "unknown", "unsupported by provider"):
        out.append("who is injured or suspended is not known: the provider has no usable list for this match")
    for side in ("home", "away"):
        p = (d.get("players") or {}).get(side) or {}
        if p.get("absent"):
            out.append(f"{d['teams'][side == 'away']['team']} without " + ", ".join(str(a.get("name") or a["id"]) for a in p["absent"][:6]))
    if (d.get("prices") or {}).get("outliers"):
        out.append("bookmakers far from the middle: " + ", ".join(d["prices"]["outliers"]))
    if (d.get("movement") or {}).get("abnormal"):
        out.append("the goals that prices imply moved by more than a third of a goal")
    return out


def build(root, day, rec, clock, kind="decision"):
    """The research about a decision's or an outlook's two matches as of its own cutoff, with one seal."""
    from v68_view import View
    fixtures, cutoff = rec["fixtures"], C.utc(rec["cutoff"])
    with View(root) as view:
        m = E.Moment(view.root, cutoff)
        listed = {str(f["id"]): f for f in S67.day_list(view.root, cutoff, day)[0]}
        out = [match(m, listed[f["fixture_id"]], x["grid"]) for f, x in zip(fixtures, rec["matches"])]
    return C.seal({"day": str(day), "kind": kind, "for": rec.get("sha256"), "cutoff": cutoff.isoformat(), "made": C.utc(clock()).isoformat(), "version": VERSION, "influence_on_the_forecast": 0, "matches": out})


__all__ = ["DRAWS", "NOT_COLLECTED", "WINDOWS", "build", "capped", "courses", "findings", "match", "summary"]
_ = (C67, math)
