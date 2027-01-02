"""V65.1's results: every frozen forecast against the verified 90-minute scores, beside the other engines.

Reads saved records only and changes none. What counts as V65.1's own result is the main arm at stage 1 on the pair
V65.1 chose, and nothing else. Experiments, V65's pair, previews, replays, voids and skipped days are shown apart and
never added to it. A comparison uses the same days for both sides.
"""
from collections import defaultdict
import json
import math
from pathlib import Path

import numpy as np

import v47_pro_five as V
import v51_settle as settle
import v65_1_config as config
import v65_1_choices as choices
import v65_1_midnight as at_midnight
import v65_1_model as D
import v65_1_worker as worker
import v65_1_trials as trials
import v65_model as X
import zz_agent_v65 as shared
from v64_worker import intact, read, renew
from zz_agent_tools import BIG_FIVE_DIR, DIR, UNOFFICIAL_DIR, wilson

BAD = (*V.BAD, IndexError, StopIteration, OSError)
NEEDS = {"days": 60, "settled_doubles": 60, "matches": 1000}
REVIEW = {"days": 28, "matches": 400}
MATCH_ARMS = ("control", "blend_40_60", "intel", "v63", "v64")
ENGINES = (("unofficial-pair", "V63"), ("v63", "V63"), ("v58", "V58"), ("v57", "V57"))        # records made before they named their engine
ONE_SIDED = .05/4                                   # four experimental arms run beside the main one


def graded(root, fixtures, made, finals, now):
    states = [settle.leg_state(root, f, made, finals, now) for f in fixtures]
    return settle.pair_state(states), [s["score"] for s in states]


def _cells(scores):
    return tuple(X.cell(s) for s in scores)


def forecasts(root):
    """[(day, track, stage, record or None when it fails its checks)], oldest first."""
    out = []
    for path in sorted((config.folder(root) / "forecasts").glob("????-??-??/*_?.json")):
        rec, (track, stage) = read(path), path.stem.rsplit("_", 1)
        if track in worker.TRACKS and stage in config.STAGES:
            out.append((path.parent.name, track, stage, rec if worker.valid(rec, path.parent.name) and (rec["track"], rec["stage"]) == (track, stage) else None, rec))
    return out


def sign(gained, lost):
    """One-sided exact chance of gaining at least this much when both are equally good."""
    n = gained + lost
    return 1. if n == 0 else round(sum(math.comb(n, i) for i in range(gained, n + 1))/2**n, 5)


def _arm_rows(rec, scores):
    cells = _cells(scores)
    out = {}
    for arm, a in rec["arms"].items():
        if not a.get("lines"):
            continue
        qa, qb = (trials.trials(r, D.arms(r["v63"], r["v64"], r["intel"]["moves"]))[arm] for r in rec["matches"])
        chance = max(float(qa[cells[0]]*qb[cells[1]]), 1e-15)
        out[arm] = {"hit": scores in a["lines"], "expected": a["coverage"], "loss": -math.log(chance), "rank": X.joint_rank(qa, qb, *cells)[0]}
    for name, variant in rec["choices"]["variants"].items():
        out[name] = {**out["control"], "expected": variant["coverage"], "hit": scores in variant["lines"]}
    return out


def track_table(rows, track):
    """Hits and expected hits per stage and arm. Each arm is paired with its own controls, so one missing grid cannot erase other days."""
    mine = [r for r in rows if r["track"] == track]
    out = {"days": len({r["day"] for r in mine}), "stages": {}, **{k: len({r["day"] for r in mine if r["state"] == k}) for k in ("verified", "pending", "void")}}
    for stage in config.STAGES:
        done = [r for r in mine if r["stage"] == stage and r["state"] == "verified"]
        counts = choices.calibration(done)
        out.setdefault("calibration", {})[stage] = counts
        out["stages"][stage] = {}
        for arm, summary in counts["paired"].items():
            group = [r["arms"][arm] for r in done if arm in r["arms"]]
            out["stages"][stage][arm] = {**summary, "range": wilson(summary["hits"], len(group)),
                "joint_log_loss": round(float(np.mean([g["loss"] for g in group])), 5),
                "median_rank": float(np.median([g["rank"] for g in group]))}
    same = [d for d in {r["day"] for r in mine if r["state"] == "verified"} if len([r for r in mine if r["day"] == d and r["state"] == "verified"]) == 3]
    out["all_three_stages"] = {"days": len(same), **{stage: {"hits": sum(r["arms"][config.MAIN]["hit"] for r in mine if r["day"] in same and r["stage"] == stage),
                                                             "expected": round(sum(r["arms"][config.MAIN]["expected"] for r in mine if r["day"] in same and r["stage"] == stage), 4)} for stage in config.STAGES}}
    return out


def matches(root, now, finals):
    """Every match worked out for the selection, graded once on all arms: the number the protocol's 1,000 matches mean."""
    loss, days = {k: [] for k in MATCH_ARMS}, []
    waiting = 0
    for path in sorted((config.folder(root) / "grids").glob("????-??-??.json")):
        rec = read(path)
        if not intact(rec):
            continue
        for r in rec["matches"]:
            state = settle.leg_state(root, r["fixture"], rec["made"], finals, now)
            waiting += state["state"] == "pending"
            moves = (r.get("intel") or {}).get("moves")
            if state["state"] != "verified" or r["v64"] is None or moves is None:
                continue
            cell, arms = X.cell(state["score"]), D.arms(r["v63"], r["v64"], moves)
            days.append(path.stem)
            for k in MATCH_ARMS:
                loss[k].append(-math.log(max(float(arms[k][cell]), 1e-12)))
    out = {"compared": len(days), "days": len(set(days)), "pending": waiting, "log_loss": {k: round(float(np.mean(v)), 5) for k, v in loss.items()} if days else {}}
    if days:
        base = np.array(loss["control"])
        out["gain_on_v65"] = {k: shared.spread(base - np.array(loss[k]), days, ONE_SIDED*2) for k in MATCH_ARMS if k != "control"}
    return out


def decisions(root, now, finals):
    """Every official and unofficial pick with the engine that made it, for the comparison page. Read only."""
    out = []
    for track, folder in (("official", BIG_FIVE_DIR), ("unofficial", UNOFFICIAL_DIR), ("unofficial_2", "unofficial_pairs_2")):
        for path in sorted((Path(root) / DIR / folder / "decisions").glob("????-??-??.json")):
            rec = read(path)
            if not isinstance(rec, dict):
                out.append({"day": path.stem, "track": track, "engine": None, "state": "invalid", "matches": [], "scores": [], "hit": None})
                continue
            engine = rec.get("prediction_engine") or next((e for mark, e in ENGINES if mark in str(rec.get("version"))), str(rec.get("version")))
            row = {"day": path.stem, "track": track, "engine": engine, "matches": [], "scores": [], "hit": None, "state": "skipped"}
            try:
                if rec.get("legs"):
                    if rec.get("prediction_engine") == "V65" and (rec.get("day") != path.stem or shared.reproduce(rec)):
                        raise ValueError("Invalid decision")
                    fixtures = [x["fixture"] for x in rec["legs"]]
                    state, scores = graded(root, fixtures, rec["issued"], finals, now)
                    first = worker.first_kickoff(fixtures)
                    row.update(state="locked" if state == "pending" and now < first else state, matches=[f"{f['home_team']} v {f['away_team']}" for f in fixtures], scores=scores,
                               hit=scores in rec["lines"] if state == "verified" else None, chance=rec.get("coverage"), lines=rec["lines"], fixtures=[str(f["fixture_id"]) for f in fixtures])
                    if state == "verified":
                        row.update(legs=rec["legs"], cutoff=rec["cutoff"])
                        row["arms"] = {k: {"hit": scores in a[1], "expected": round(a[2], 6)} for k, a in shared._arms(rec).items()}
            except BAD:
                row["state"] = "invalid"
            out.append(row)
    return out


def engines(picks, own, v64):
    """One line per engine and kind of pick. Kinds are never added together."""
    table = defaultdict(lambda: {"picks": 0, "wins": 0, "losses": 0, "pending": 0, "locked": 0, "void": 0, "skipped": 0, "invalid": 0, "expected": 0.})

    def add(engine, kind, state, hit, chance):
        row = table[engine, kind]
        if state == "skipped":
            row["skipped"] += 1
            return
        row["picks"] += 1
        if state == "verified":
            row["wins" if hit else "losses"] += 1
            row["expected"] = round(row["expected"] + (chance or 0), 4)
        else:
            row[state if state in row else "invalid"] += 1
    for p in picks:
        add(p["engine"] or "unknown", p["track"], p["state"], p["hit"], p.get("chance"))
    for p in v64:
        add("V64", "shadow", p["state"], p["hit"], p.get("chance"))
    for r in own:
        add("V65.1", "shadow", r["state"], r["arms"].get(config.MAIN, {}).get("hit") if r["arms"] else None, r["chance"])
    out = []
    for (engine, kind), row in sorted(table.items(), key=lambda x: (x[0][1], x[0][0])):
        n = row["wins"] + row["losses"]
        out.append({"engine": engine, "kind": kind, **row, "hit_rate": round(row["wins"]/n, 4) if n else None, "range": wilson(row["wins"], n) if n else None})
    return out


def _v64(root, now, finals):
    import v64_worker
    out = []
    for r in v64_worker.results(root, now, finals):
        if r["record"] is None:
            continue
        first = worker.first_kickoff([x["fixture"] for x in r["record"]["legs"]])
        state = r["lock"]["state"]
        out.append({"day": r["day"], "state": "locked" if state == "pending" and now < first else state, "hit": r["lock"].get("hit"), "chance": r["record"]["any_line"],
                    "matches": [f"{x['fixture']['home_team']} v {x['fixture']['away_team']}" for x in r["record"]["legs"]], "scores": r["lock"]["scores"]})
    return out


def selections(root, now, finals):
    """The ways to choose on V65's own information, each with its own best pair of the day and the lines it had then."""
    hits, days, other = defaultdict(lambda: [0, 0, 0.]), 0, 0
    for path in sorted((config.folder(root) / "selection").glob("????-??-??.json")):
        rec = read(path)
        if not intact(rec):
            continue
        days += 1
        rules = rec.get("rules") or {}
        other += len({frozenset(f["fixture_id"] for f in r["fixtures"]) for r in rules.values() if r}) > 1
        for rule, r in rules.items():
            if r:
                state, scores = graded(root, r["fixtures"], rec["made"], finals, now)
                if state == "verified":
                    row = hits[rule]
                    row[0], row[1], row[2] = row[0] + 1, row[1] + (scores in r["lines"]), row[2] + r["coverage"]
    return {"days": days, "days_on_which_the_rules_differ": other, "rules": {k: {"verified": n, "hits": h, "expected": round(e, 4)} for k, (n, h, e) in sorted(hits.items())}}


def claim(own, picks, table):
    """What the protocol asks before anyone may say that V65.1 is better, and how far it is.

    It asks for more hits and for better chances of single matches. While the main arm is V65's own grid the second part is
    zero by construction, so V65.1 can then be ahead by its choice of matches only and the claim stays open."""
    official = {p["day"]: p for p in picks if p["track"] == "official" and p["engine"] == "V65" and p["state"] == "verified"}
    both = [(r["arms"][config.MAIN]["hit"], official[r["day"]]["hit"]) for r in own if r["state"] == "verified" and r["day"] in official]
    gained, lost = sum(a and not b for a, b in both), sum(b and not a for a, b in both)
    p, enough = sign(gained, lost), len(both) >= NEEDS["settled_doubles"] and table["compared"] >= NEEDS["matches"] and table["days"] >= NEEDS["days"]
    better = (table.get("gain_on_v65") or {}).get(config.MAIN) or {}
    more_hits, sharper = enough and p < .05, bool(better.get("low") is not None and better["low"] > 0)
    met = more_hits and sharper
    return {"days": table["days"], "doubles": len(both), "matches": table["compared"], "needs": NEEDS, "first_review": REVIEW, "hits": sum(a for a, _ in both), "v65_hits": sum(b for _, b in both),
            "gained": gained, "lost": lost, "p": p, "numbers_met": bool(enough), "more_hits": bool(more_hits), "better_chances": sharper, "statistics_met": bool(met), "independent_reproduction": False,
            "state": "The numbers are met. An independent reproduction and the owner's decision are still needed." if met else
            "More hits than V65, but not better chances for single matches, which the rule also asks for." if more_hits else
            "Not shown: enough days, but the difference can be chance." if enough else "Not proven. The shadow run goes on."}


def board(root, now):
    """Everything the private page and the report show, from saved records alone."""
    from zoneinfo import ZoneInfo
    root, now = Path(root), V.utc(now)
    finals, rows, broken = V._results(root), [], 0
    for day, track, stage, rec, raw in forecasts(root):
        if rec is None:
            if (raw or {}).get("status") == "no_forecast" and intact(raw):
                rows.append({"day": day, "track": track, "stage": stage, "state": "no_forecast", "scores": [], "arms": {}, "chance": None, "why": raw["why"], "fixtures": raw["fixtures"], "record": None})
            else:
                broken += 1
            continue
        state, scores = graded(root, rec["fixtures"], rec["made"], finals, now)
        rows.append({"day": day, "track": track, "stage": stage, "state": state, "scores": scores, "arms": _arm_rows(rec, scores) if state == "verified" else {},
                     "chance": rec["arms"][config.MAIN]["coverage"], "why": None, "fixtures": rec["fixtures"], "record": rec})
    good = [r for r in rows if r["record"]]
    own = [{**r, "state": "locked" if r["state"] == "pending" and now < worker.first_kickoff(r["fixtures"]) else r["state"]} for r in good if r["track"] == "own" and r["stage"] == "1"]
    picks, v64, table = decisions(root, now, finals), _v64(root, now, finals), matches(root, now, finals)
    made = reviews(root, good, now)
    listed = []
    for day, track in sorted({(r["day"], r["track"]) for r in rows}, reverse=True):
        mine = [r for r in rows if (r["day"], r["track"]) == (day, track)]
        best = next((r for r in mine if r["stage"] == "1" and r["record"]), next((r for r in mine if r["record"]), mine[0]))
        listed.append({"day": day, "track": track, "matches": [f"{f['home_team']} v {f['away_team']}" for f in best["fixtures"]], "stages": [r["stage"] for r in mine if r["record"]],
                       "why": next((r["why"] for r in mine if r["why"]), None), "scores": best["scores"], "chance": best["chance"], "lines": best["record"]["arms"][config.MAIN]["lines"] if best["record"] else [],
                       "result": {"pending": "pending", "void": "void", "no_forecast": "no forecast"}.get(best["state"]) or ("hit" if best["arms"][config.MAIN]["hit"] else "miss"),
                       "known": _completeness(best["record"]),
                       "comparisons": [{"stage": r["stage"], "cutoff": r["record"]["cutoff"],
                                        "control": r["record"]["arms"]["control"]["lines"],
                                        "known": _completeness(r["record"]), **r["record"]["choices"]}
                                       for r in mine if r["record"]]})
    skipped = [p.stem for p in sorted((config.folder(root) / "selection").glob("????-??-??.json")) if not (read(p) or {}).get("pair")]
    return {"version": config.VERSION, "updated_at": now.isoformat(), "updated_sydney": now.astimezone(ZoneInfo("Australia/Sydney")).strftime("%a %d %b %Y, %I:%M %p"), "official_engine": "V65",
            "research_only": True, "main": {"arm": config.MAIN, "choice": config.CHOICE, "stage": "1"}, "engines": engines(picks, own, v64), "tracks": {t: track_table(good, t) for t in worker.TRACKS},
            "tails": trials.diagnostics(good), "agent_scores": trials.agents(root, picks, shared),
            "matches": table, "selection": selections(root, now, finals), "midnight": at_midnight.board(root, now, finals, picks, graded, sign), "claim": claim(own, picks, table), "days": listed, "skipped_days": skipped, "failed_checks": broken, "reviews": made,
            "picks": [{k: p.get(k) for k in ("day", "track", "engine", "state", "matches", "scores", "hit", "chance")} for p in reversed(picks)]}


def _completeness(rec):
    """What was known about both matches: the share of the listed football values, line-ups, absences, both engines."""
    if not rec:
        return None
    share = [((m["intel"].get("about") or {}).get("known_share") or {}) for m in rec["matches"]]
    return {"football_blocks": {b: round(float(np.mean([s[b] for s in share])), 2) for b in share[0]} if all(share) else None, "line_ups": [bool(m["lineup"]) for m in rec["matches"]],
            "injury_lists": [bool(m["injury_list"]) for m in rec["matches"]], "both_engines": [m["v64"] is not None for m in rec["matches"]], "bookmakers": [m["bookmakers"] for m in rec["matches"]]}


# ------------------------------------------------------------------ learning from every result

AVOIDABLE, OPEN, CHANCE = "process", "open question", "chance"


def review(rec, later, scores):
    """What one finished pair says, wins and misses alike. ``later``: the valid records of the later stages.

    Each point is one of three kinds. ``process``: something that this project could have known or done by then and did not.
    ``chance``: an event the grids gave the stated chance to. ``open question``: a possible weakness that one match cannot
    show; it is only counted, and tested when enough of them are there. No weight changes because of a review."""
    main, points = rec["arms"][config.MAIN], []
    cells = _cells(scores)
    grids = [D.arms(m["v63"], m["v64"])["control"] for m in rec["matches"]]
    rank, chance = X.joint_rank(*grids, *cells)
    hit = scores in main["lines"]
    add = lambda kind, topic, text: points.append({"kind": kind, "topic": topic, "text": text})            # noqa: E731
    singles = []
    for q, c, m, column in zip(grids, cells, rec["matches"], (0, 1)):
        name, on = f"{m['fixture']['home_team']} v {m['fixture']['away_team']}", [x[column] for x in main["lines"]]
        place = int((q[X.EXACT] > q[c]*(1 + 1e-12)).sum()) + 1
        sides = {"home win": float(q[X.H > X.A].sum()), "draw": float(q[X.H == X.A].sum()), "away win": float(q[X.H < X.A].sum())}
        real = "home win" if c[0] > c[1] else "draw" if c[0] == c[1] else "away win"
        total, goals = c[0] + c[1], float((q*(X.H + X.A)).sum())
        singles.append({"match": name, "score": X.text(c), "rank": place, "chance": round(float(q[c]), 6), "on_a_line": X.text(c) in on, "result": real, "result_chance": round(sides[real], 4),
                        "goals": total, "goals_expected": round(goals, 2), "chance_of_this_many_goals_or_more": round(float(q[X.H + X.A >= total].sum()), 4),
                        "events": {**{k: [round(v, 6), k == real] for k, v in sides.items()}, "4 or more goals": [round(float(q[X.H + X.A >= 4].sum()), 6), total >= 4]}})
        if sides[real] < .25:
            add(CHANCE, "favourite" if real != "draw" else "draw", f"{name}: the {real} had {sides[real]:.0%}.")
        if total >= 4 and float(q[X.H + X.A >= total].sum()) < .2:
            add(CHANCE, "many goals", f"{name}: {total} goals or more had {float(q[X.H + X.A >= total].sum()):.0%}.")
        if m["v64"] is None:
            add(AVOIDABLE, "engine", f"{name}: V64 gave no answer ({m['v64_why']}), so V63's grid stood alone.")
        if not m["lineup"]:
            add(OPEN, "line-up", f"{name}: the line-ups were not out at this stage.")
        if not m["injury_list"]:
            add(OPEN, "missing data", f"{name}: no injury list.")
    if hit:
        add(CHANCE, "result", f"The five lines had {main['coverage']:.1%}. A win is the less likely outcome and proves no skill by itself.")
    else:
        add(CHANCE, "result", f"The five lines had {main['coverage']:.1%}, so a miss was the normal outcome. The real pair was ranked {rank} with {chance:.2%}.")
        if all(s["on_a_line"] for s in singles):
            add(OPEN, "combination", "Both real scores were on a line, but not on the same one.")
        for arm, a in {**rec["arms"], **rec["choices"]["variants"]}.items():
            if a.get("lines") and arm != config.MAIN and scores in a["lines"]:
                add(OPEN, "arm", f"The experiment {arm} had the real pair on a line.")
        for other in later:
            if scores in (other["arms"][config.MAIN].get("lines") or ()):
                add(OPEN, "timing", f"Stage {other['stage']} had the real pair on a line.")
    for other in later:
        for change, m in zip((other.get("since_last_stage") or {}).get("matches") or (), rec["matches"]):
            if change["moved"] >= .03:
                add(OPEN, "price movement", f"{m['fixture']['home_team']} v {m['fixture']['away_team']}: {change['moved']:.1%} of the chance moved by stage {other['stage']}.")
    return {"day": rec["day"], "track": rec["track"], "result": "hit" if hit else "miss", "scores": scores, "rank": rank, "chance": round(chance, 7), "coverage": main["coverage"], "singles": singles,
            "points": points, "avoidable": sorted({p["topic"] for p in points if p["kind"] == AVOIDABLE}), "forecast_sha256": rec["record_sha256"], "changes_weights": False}


def reviews(root, good, now):
    """One file per finished pair, and the questions that enough of them raise together. Rewritten only when a score is corrected."""
    where, found = config.folder(root) / "reviews", []
    for r in good:
        if r["stage"] != "1" or r["state"] != "verified":
            continue
        later = [x["record"] for x in good if (x["day"], x["track"]) == (r["day"], r["track"]) and x["stage"] != "1"]
        body = review(r["record"], later, r["scores"])
        found.append(body)
        path = where / f"{r['day']}_{r['track']}.json"
        old = read(path)
        if not old or old["scores"] != body["scores"] or old["points"] != body["points"]:
            renew(path, json.dumps({**body, "written_at": now.isoformat()}, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    return {"written": len(found), "topics": dict(sorted(_count(found).items())), "candidates": candidates(found)}


def _count(found):
    out = defaultdict(int)
    for body in found:
        for p in body["points"]:
            out[f"{p['kind']}: {p['topic']}"] += 1
    return out


def candidates(found, least=60, far=2.5):
    """Questions worth a test, from all reviewed matches together: an event that came clearly more or less often than forecast.

    Only a suggestion for ``v65_1_research``. Below ``least`` matches nothing is suggested at all."""
    singles = list({(b["day"], s["match"]): s for b in found for s in b["singles"]}.values())
    if len(singles) < least:
        return []
    out = []
    for name in singles[0]["events"]:
        p, real = np.array([s["events"][name][0] for s in singles]), sum(bool(s["events"][name][1]) for s in singles)
        z = (real - float(p.sum()))/max(float(np.sqrt((p*(1 - p)).sum())), 1e-9)
        if abs(z) >= far:
            out.append({"event": name, "matches": len(singles), "real": real, "expected": round(float(p.sum()), 1), "z": round(z, 2), "next": "test it on all matches before anything changes"})
    return out
