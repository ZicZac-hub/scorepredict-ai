"""zz-critic: argues against the five lines before they lock, from their own grids.

For every match it counts how many lines need a team to stay scoreless, to score one fixed number of goals,
one particular winner or no more than some number of goals. Then it names the likeliest single event that
would end all five at once, says which source finds that event most likely, and works out one alternative line
with its price in expected hits. The alternative is a hypothesis for the matched tests. It never changes a line,
because every rule that forced a different line expected and hit fewer (``research/v65/REPORT.md``).

``review`` is plain arithmetic on two grids and five lines. The agent's task keeps its own view before it reads
what the other agents wrote, and may ask for one bounded recheck of the evidence before the cutoff.
"""
from datetime import timedelta
from pathlib import Path

import numpy as np

import v65_model as X
from zz_agent_tools import DIR, read, utc, write

VERSION = "zz-critic-2"
SHARED_RISK = .40  # review trigger only; never a change to a score or model weight
FOLDER = "v65/critic"
RECHECK = timedelta(minutes=30)                 # no recheck is asked for later than this before the first kickoff
FAR_APART = .06                                 # chances of the ending event by two sources this far apart: look again


def _chance(q, mask):
    return round(float(X.grid(q)[mask].sum()), 5)


def _events(home, away):
    """(name, cells) of every plain thing that can happen in one match."""
    out = [(f"{home} score", X.H > 0), (f"{away} score", X.A > 0), (f"{home} fail to score", X.H == 0), (f"{away} fail to score", X.A == 0),
           (f"{home} win", X.H > X.A), (f"{away} win", X.A > X.H), ("a draw", X.H == X.A), ("both teams score", (X.H > 0) & (X.A > 0))]
    for n in range(2, 5):
        out += [(f"{home} score {n} or more", X.H >= n), (f"{away} score {n} or more", X.A >= n)]
    return out + [(f"{n} or more goals", X.H + X.A >= n) for n in range(2, 6)]


def _match(fixture, q, scores, parts):
    """What the lines need from one match."""
    home, away = fixture["home_team"], fixture["away_team"]
    goals = [X.cell(s) for s in scores]
    n = len(goals)
    out = {"match": f"{home} v {away}", "teams": {}, "winners": {}, "distinct_scores": len(set(goals))}
    for team, axis in ((home, 0), (away, 1)):
        by = q.sum(axis=1 - axis)
        counts = {g: sum(s[axis] == g for s in goals) for g in {s[axis] for s in goals}}
        most = max(counts, key=lambda g: (counts[g], -g))
        out["teams"][team] = {"lines_needing_no_goal": counts.get(0, 0), "chance_of_no_goal": round(float(by[0]), 5),
                              "most_repeated_goals": most, "lines_with_it": counts[most], "chance_of_exactly_that": round(float(by[most]), 5)}
    for name, side in (("home", X.H > X.A), ("draw", X.H == X.A), ("away", X.H < X.A)):
        out["winners"][name] = {"lines": sum(bool(side[s]) for s in goals), "chance": _chance(q, side)}
    top = max(sum(s) for s in goals)
    out["goals_ceiling"] = {"most_goals_on_a_line": top, "chance_of_more": _chance(q, X.H + X.A > top),
                            "lines_with_two_goals_or_fewer": sum(sum(s) <= 2 for s in goals)}
    ends = []
    for name, mask in _events(home, away):
        if not any(mask[s] for s in goals):
            p = _chance(q, mask)
            if p > 0:
                ends.append({"event": name, "match": out["match"], "chance": p, "by_source": {k: _chance(g, mask) for k, g in (parts or {}).items()}})
    # "Chelsea score" already says everything "both teams score" would: the wider event is kept first.
    out["ending_events"] = sorted(ends, key=lambda e: -e["chance"])[:4]
    out["lines"] = n
    return out


def _together(fixtures, grids, matches):
    """The likeliest event of the same kind in both matches: one of them is enough to end every line."""
    first = [m["ending_events"][0] if m["ending_events"] else None for m in matches]
    if not all(first):
        return None
    chance = 1 - (1 - first[0]["chance"])*(1 - first[1]["chance"])
    return {"event": f"{first[0]['event']} or {first[1]['event']}", "chance": round(chance, 5), "assumes": "the two matches are independent"}


def _alternative(fixtures, grids, lines, worst):
    """The likeliest pair of scores in which the ending event does happen, in place of the last line."""
    if not worst:
        return None
    names = [f"{f['home_team']} v {f['away_team']}" for f in fixtures]
    i = names.index(worst["match"])
    mask = dict(_events(fixtures[i]["home_team"], fixtures[i]["away_team"]))[worst["event"]]
    a, b = (np.where(X.EXACT & (mask if k == i else True), X.grid(q), 0.).ravel() for k, q in enumerate(grids))
    joint = np.outer(a, b).ravel()
    at = int(np.argmax(joint))
    x, y = (divmod(n, X.G) for n in divmod(at, X.G**2))
    qa, qb = (X.grid(q) for q in grids)
    last = min(lines, key=lambda s: float(qa[X.cell(s[0])]*qb[X.cell(s[1])]))
    lost = float(qa[X.cell(last[0])]*qb[X.cell(last[1])])
    return {"line": [X.text(x), X.text(y)], "chance": round(float(joint[at]), 6), "instead_of": list(last), "its_chance": round(lost, 6),
            "change_in_expected_hits": round(float(joint[at]) - lost, 6), "used": False,
            "test": "matched on the same pair in the prospective register; five likeliest lines stay unless this wins there"}


def review(fixtures, grids, lines, parts=None):
    """Everything the critic says about one set of five lines. Deterministic: same grids and lines, same answer."""
    grids = [X.grid(q) for q in grids]
    parts = parts or [{}, {}]
    matches = [_match(f, q, [row[i] for row in lines], parts[i]) for i, (f, q) in enumerate(zip(fixtures, grids))]
    ends = sorted((e for m in matches for e in m["ending_events"]), key=lambda e: -e["chance"])
    worst = ends[0] if ends else None
    contrary = None
    if worst and worst["by_source"]:
        source = max(worst["by_source"], key=worst["by_source"].get)
        spread = max(worst["by_source"].values()) - min(worst["by_source"].values())
        contrary = {"event": worst["event"], "match": worst["match"], "source": source, "its_chance": worst["by_source"][source], "used_chance": worst["chance"],
                    "spread_between_sources": round(spread, 5)}
    scoreless = [team for m in matches for team, t in m["teams"].items() if t["lines_needing_no_goal"] == len(lines)]
    qa, qb = grids
    any_line = sum(float(qa[X.cell(a)]*qb[X.cell(b)]) for a, b in lines)
    return {"version": VERSION, "matches": matches, "one_event_ends_all": worst and {k: worst[k] for k in ("event", "match", "chance")},
            "either_match_ends_all": _together(fixtures, grids, matches), "must_stay_scoreless_on_every_line": scoreless,
            "strongest_contrary_evidence": contrary, "alternative": _alternative(fixtures, grids, lines, worst),
            "no_line_hits": round(1 - any_line, 5), "changes_scores": False}


SOURCE_WORDS = {"V63": "the earlier blend", "V64": "the second model", "V65": "the combined engine", "exact-score prices": "the exact-score prices", "prices": "the exact-score prices"}


def sentences(r):
    """The same in a few plain sentences for the page and the log."""
    out, n = [], r["matches"][0]["lines"] if r.get("matches") else 5
    teams = r.get("must_stay_scoreless_on_every_line") or []
    if teams:
        out.append(f"All {n} lines need {' and '.join(teams)} to stay scoreless.")
    one = r.get("one_event_ends_all")
    if one:
        out.append(f"All {n} lines miss if this happens in {one['match']} — {one['event']} ({one['chance']:.0%}).")
    # A shared clean sheet can be in the other match. Name each exposed leg
    # and quantify it even if that leg did not contain the largest event.
    for match in r.get("matches", []):
        events = match.get("ending_events", [])
        if events and events[0]["chance"] >= SHARED_RISK and (not one or events[0]["match"] != one["match"]):
            event = events[0]
            out.append(f"Another event also rules out every line in {event['match']} — {event['event']} ({event['chance']:.0%}).")
    both = r.get("either_match_ends_all")
    if both and len(teams) != 1:
        out.append(f"Assuming independent matches, the chance of at least one of these events ({both['event']}) is {both['chance']:.0%}.")
    other = r.get("strongest_contrary_evidence")
    if other and other["spread_between_sources"] >= .01:
        out.append(f"The highest estimate for {other['event']} in {other['match']} is {other['its_chance']:.0%}, from {SOURCE_WORDS.get(other['source'], other['source'])}.")
    if not one:
        out.append("No single plain event ends every line.")
    return out


# ------------------------------------------------------------------ the agent

def _path(root, day, track, kind):
    return Path(root) / DIR / FOLDER / f"{day}_{track}_{kind}.json"


def _cases(root):
    """The 28 December miss and the published win of 27 December, always checked: did the critic's rule see what mattered?"""
    out = []
    for day, note in (("2026-12-28", "missed"), ("2026-12-27", "won")):
        rec = read(Path(root) / DIR / "exact_five_big" / "decisions" / (day + ".json"))
        if not rec or not rec.get("legs"):
            continue
        r = review([x["fixture"] for x in rec["legs"]], [x["grid"] for x in rec["legs"]], rec["lines"])
        out.append({"day": day, "result": note, "scoreless_on_every_line": r["must_stay_scoreless_on_every_line"], "one_event_ends_all": r["one_event_ends_all"],
                    "either_match_ends_all": r["either_match_ends_all"]})
    return out


def task(ctx):
    """Review what is about to lock and what has just locked. Own view first, then the others' views beside it."""
    import zz_agent_v65 as shared
    import v65_beside
    import v65_coverage
    found, asked, summary = [], [], []
    for item in shared.sets(ctx.root, ctx.now):
        r = review(item["fixtures"], item["grids"], item["lines"], item["parts"])
        try:
            v65_coverage.capture(ctx.root, item, ctx.now)
        except (OSError, ValueError, TypeError, KeyError, IndexError, ArithmeticError) as exc:
            ctx.issue("coverage_trial", item["day"], f"Could not record the separate trial ({type(exc).__name__})", "zz-critic")
        try:
            v65_beside.capture(ctx.root, item, ctx.now)
        except (OSError, ValueError, TypeError, KeyError, IndexError, ArithmeticError) as exc:
            ctx.issue("beside_the_five", item["day"], f"Could not record the balanced five ({type(exc).__name__})", "zz-critic")
        kind = "lock" if item["locked"] else "preview"
        path = _path(ctx.root, item["day"], item["track"], kind)
        old = read(path)
        row = {"day": item["day"], "track": item["track"], "kind": kind, "engine": item["engine"], "source_sha256": item["sha256"], "review": r, "text": sentences(r)}
        if not old or old.get("source_sha256") != item["sha256"] or old.get("review", {}).get("version") != VERSION:
            if not (item["locked"] and old):             # a lock is reviewed once, and that review stays
                write(path, {**row, "written_at": ctx.now.isoformat(), "own_view_first": True})
        found.append(row)
        contrary = r["strongest_contrary_evidence"]
        soon = item["first"] - ctx.now
        split = contrary and contrary["spread_between_sources"] >= FAR_APART
        exposed = (item["track"] == "official" and item["engine"] == "V65" and
                   (r["one_event_ends_all"] or {}).get("chance", 0) >= SHARED_RISK)
        if not item["locked"] and (split or exposed) and RECHECK < soon <= timedelta(hours=12):
            # One recheck of prices and one of the news for a pair. ``ask`` refuses a repeat inside six hours.
            pair = "/".join(str(f["fixture_id"]) for f in item["fixtures"])
            for agent, kind_of in (("zz-market", "history"), ("zz-news", "search")):
                if ctx.ask(agent, kind_of, f"Review shared score risks for {pair}"):
                    asked.append(f"{agent}.{kind_of}")
        if r["must_stay_scoreless_on_every_line"]:
            summary.append(f"{item['day']} {item['track']}: every line needs {' and '.join(r['must_stay_scoreless_on_every_line'])} scoreless")
    views = shared.collect_views(ctx.root, found, ctx.now)
    cases = _cases(ctx.root)
    text = "; ".join(summary) if summary else f"{len(found)} {'set' if len(found) == 1 else 'sets'} reviewed, no team has to stay scoreless on every line" if found else "No open set to review"
    first = found[0]["review"] if found else {}
    return {"summary": text, "metrics": {"reviewed": [{k: f[k] for k in ("day", "track", "kind", "engine", "text")} for f in found], "asked": asked, "cases": cases,
                                         "spread": max((f["review"]["strongest_contrary_evidence"] or {}).get("spread_between_sources", 0.) for f in found) if found else 0.,
                                         "views": views, "research_only": True, "live_change": False},
            "finding": {"sources": [f"{f['day']} {f['track']} {f['kind']} {str(f['source_sha256'])[:12]}" for f in found],
                        "confidence": "exact arithmetic on the engine's own grids; the grids themselves are uncertain",
                        "observations": [t for f in found for t in f["text"]], "recommendations": [
                            f"Test {' & '.join(first['alternative']['line'])} against {' & '.join(first['alternative']['instead_of'])} on matched pairs"] if first.get("alternative") else [],
                        "influence": "none on the scores: a warning cannot change a line", "next": "review the next preview, or the lock"}}
