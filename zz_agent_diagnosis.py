"""Monitoring, miss diagnosis and the independent check of research, for the six agents.

Read-only on every frozen record. ``misses`` explains each settled daily double from the grids
that were frozen with it. ``ideas`` reports the nightly forward tests (``v59_run``), and
``ideas_check`` grades their replayed doubles again from the raw result files.
"""
from __future__ import annotations

from collections import Counter
from datetime import timedelta
from statistics import median

import website_routing as routing
from zz_agent_tools import Unavailable, plural_days, read, utc, wilson

REPORT = "research/v59.json"
WORDS = {"both_scores_not_on_the_lines": "Neither real score was on any line",
         "first_score_not_on_the_lines": "The first match's real score was on no line",
         "second_score_not_on_the_lines": "The second match's real score was on no line",
         "both_scores_on_the_lines_but_not_together": "Both real scores were picked, but not on the same line"}


# ------------------------------------------------------------------ every settled daily double

def daily_doubles(root, now):
    """The website's own series, day by day: (day, legs, grids or None, five lines, estimate)."""
    from zz_agent_tasks import frozen
    import v56_official
    import v57_big_five as big
    base = root / "v47_pro_five"
    for folder, series, key in (("pair_sets", routing.V48_DAILY, None), ("v51_sets", routing.V51_BIG, "v51_grid"),
                                ("v52_sets", routing.V52_BIG, "v52_grid")):
        for path, rec in frozen(base, folder):
            if rec and routing.shows(series, path.stem):
                legs = rec["fixtures"]
                yield (path.stem, legs, [leg[key] for leg in legs] if key else None,
                       [[x["score1"], x["score2"]] for x in rec["five"]["lines"]], rec["five"]["estimated_coverage"])
    registration = read(big.folder(root) / "registration.json")
    for day, rec in v56_official.decisions(root).items():
        try:
            if big.validate(root, rec, day, registration, now) and rec["status"] == "frozen":
                yield day, [x["fixture"] for x in rec["legs"]], [x["grid"] for x in rec["legs"]], rec["lines"], rec["coverage"]
        except big.BAD:
            continue


def explain(grids, lines, scores):
    """The reason, and where both real scores stood in the frozen grids when those were kept."""
    import v59_research as E
    goals = [tuple(map(int, s.split("-"))) for s in scores]
    if grids:
        out = E.why_missed(grids, [tuple(x) for x in lines], goals)
        return {"reason": out["reason"], "ranks": [x["rank"] for x in out["legs"]], "joint_rank": out["joint_rank"],
                "chances": [round(x["chance"], 4) for x in out["legs"]], "joint_chance": round(out["joint_chance"], 5)}
    used = [{line[i] for line in lines} for i in (0, 1)]
    gone = [s not in u for s, u in zip(scores, used)]
    reason = (None if list(scores) in [list(x) for x in lines] else "both_scores_not_on_the_lines" if all(gone) else
              ("first" if gone[0] else "second") + "_score_not_on_the_lines" if any(gone) else
              "both_scores_on_the_lines_but_not_together")
    return {"reason": reason, "ranks": None, "joint_rank": None, "chances": None, "joint_chance": None}


def misses(ctx):
    from zz_agent_tasks import leg_final, raw_finals
    finals, _ = raw_finals(ctx.root, ctx.now)
    rows, waiting = [], 0
    for day, legs, grids, lines, estimate in daily_doubles(ctx.root, ctx.now):
        states = [leg_final(ctx.root, leg, finals, ctx.now) for leg in legs]
        if any(s != "verified" for s, _ in states):
            waiting += any(s == "pending" for s, _ in states)
            continue
        scores = [x for _, x in states]
        if len({tuple(x) for x in lines}) != 5:
            ctx.issue("five_lines", day, f"The double of {day} does not hold five different combinations", "zz-pairs", "fail")
        rows.append({"day": day, "teams": [f"{x['home_team']} v {x['away_team']}" for x in legs], "scores": scores,
                     "estimate": round(estimate, 4), "hit": scores in [list(x) for x in lines], "lines": lines,
                     **explain(grids, lines, scores)})
    lost = [r for r in rows if not r["hit"]]
    reasons = Counter(r["reason"] for r in lost)
    ranked = [r for r in lost if r["ranks"]]
    legs_ranked = [k for r in ranked for k in r["ranks"]]
    import v62_late_locks
    late = v62_late_locks.report(ctx.root, ctx.now)         # its own report: never part of any count below
    out = {"unofficial": late, "settled": len(rows), "wins": len(rows) - len(lost), "expected": round(sum(r["estimate"] for r in rows), 2),
           "range": wilson(len(rows) - len(lost), len(rows)), "waiting": waiting,
           "reasons": {WORDS[k]: n for k, n in reasons.most_common()},
           "with_grids": len(ranked), "median_joint_rank": median(r["joint_rank"] for r in ranked) if ranked else None,
           "scores_outside_top_five": sum(k > 5 for k in legs_ranked), "scores_ranked": len(legs_ranked),
           "scores_outside_top_ten": sum(k > 10 for k in legs_ranked), "rows": rows[-30:]}
    top = reasons.most_common(1)
    text = f"{out['wins']} of {out['settled']} daily doubles won, {out['expected']} expected"
    if top:
        text += f". Most common miss: {WORDS[top[0][0]].lower()} ({top[0][1]} of {len(lost)})"
    return {"summary": text, "metrics": out}


# ------------------------------------------------------------------ is the named pair ready

def named_readiness(ctx, day, first, track="official", found=None):
    """A pair that locks at midnight: is it saved, and would the lock accept its prices right now? ``found``: one of
    the owner's own pairs, which gets the same checks under its own name."""
    import v59_owner_pair as owner
    name = {"official": "named pair", "unofficial": "unofficial pair"}.get(track, "second unofficial pair")
    rows, opens = owner.readiness(ctx.root, ctx.now, day, *owner._other(found)), owner.lock_opens(day, first, found)
    closes = first - owner.LAST_LOCK if first else None
    if closes and ctx.now > closes:
        ctx.issue("named_closed", day if not found else f"{track} {day}", f"The {name} of {day} was not locked before its deadline", "zz-pairs", "fail")
        return {"day": day, "decided": False, "state": "EXPIRED", "matches": rows, "first_kickoff": first.isoformat(),
                "opens": opens.isoformat(), "closes": closes.isoformat(),
                "summary": f"{name} of {day}: the deadline passed without a lock. No further try"}
    near = ctx.now >= opens - timedelta(hours=3)
    for r in rows:
        wrong = r["state"] in ("off", "ambiguous", "swapped", "moved")       # no price update can repair these
        if r["state"] == "ready" or not near and not wrong:
            continue
        late = ctx.now >= opens and r["state"] != "ageing" or wrong
        ctx.issue("named_ready", r["match"], f"{name.capitalize()} of {day} not locked yet. {r['text']}", "zz-data",
                  "fail" if late else "warn")
    ready = sum(r["state"] in ("ready", "ageing") for r in rows)
    soonest = min((r["good_until"] for r in rows if r.get("good_until")), default=None) if ready == len(rows) else None
    return {"day": day, "decided": False, "matches": rows, "first_kickoff": first.isoformat() if first else None,
            "state": ("REQUESTED" if ctx.now < opens else "ELIGIBLE") if ready == len(rows) else "WAITING_FOR_DATA",
            "opens": opens.isoformat(), "closes": closes.isoformat() if closes else None, "prices_good_until": soonest,
            "summary": f"{name} of {day}: saved, not locked, {ready} of 2 matches have prices the lock accepts"}


def own_pairs(ctx):
    """The same check for every pair the owner named himself that is not locked yet: a day ahead, one row each."""
    import v59_owner_pair as owner
    from zz_agent_tools import DIR, OWN_TRACKS
    out = []
    for day in owner.days_ahead(ctx.now):
        for track, found in owner.extras(day):
            if (ctx.root / DIR / OWN_TRACKS[track] / "decisions" / (day + ".json")).exists():
                continue
            first = owner.first_kickoff(ctx.root, day, found)
            if first and first < ctx.now:
                continue
            out.append({"track": track, **named_readiness(ctx, day, first, track, found)})
    return out


def named_pair(ctx):
    """For a pair the owner named: what is stored for both matches, from a day ahead of the lock."""
    import v47_pro_five as V
    import v51_sources as S
    import v53_market
    import v59_owner_pair as owner
    last_word = None
    for day in owner.days_ahead(ctx.now):
        found = owner.pair(day)
        if not found:
            continue
        import v62_official
        done = v62_official.state(ctx.root, day, ctx.now)
        games = owner.fixtures(ctx.root, ctx.now, day)
        started = owner.first_kickoff(ctx.root, day)
        if done or (started and started < ctx.now):
            # Keep looking: the next day may have a pair too, and that one still needs its checks.
            said = {"INVALID": "has a saved decision that failed its checks. It is not a pick",
                    "SKIPPED": "was closed without a pick"}
            if done and done["state"] == "INVALID":
                ctx.issue("named_decision", day, f"The named pair of {day} {said['INVALID']}", "zz-pairs", "fail")
            text = "has kicked off" if not done else said.get(done["state"], "is locked")
            last_word = last_word or {"day": day, "decided": bool(done) and done["state"] in v62_official.LOCKED,
                                      "state": done["state"] if done else None, "summary": f"named pair of {day} {text}"}
            continue
        if owner.early(day):
            return named_readiness(ctx, day, started)
        rows, short = [], []
        first = min((utc(f["kickoff_utc"]) for f in games), default=None)
        close = first is not None and first - ctx.now <= timedelta(hours=3)
        for game in found["games"]:
            name = f"{game['home_team']} v {game['away_team']}"
            f = next((x for x in games if owner._is(game, x)), None)
            if not f:
                rows.append({"match": name, "found": False})
                short.append("not in the fixture list yet")
                ctx.issue("named_match", name, f"{name} is not in the fixture list yet", "zz-data")
                continue
            fid, ko = str(f["fixture_id"]), utc(f["kickoff_utc"])
            books = v53_market.snapshots(V.load_quotes(ctx.root, fid), cutoff=ctx.now, kickoff=f["kickoff_utc"])["books"]
            last = V._last_capture(ctx.root / V.OUT_NAME, fid)
            xi = S.latest_part(ctx.root, fid, "lineups", ctx.now) or {}
            rows.append({"match": name, "found": True, "kickoff": ko.isoformat(), "bookmakers": len(books),
                         "price_minutes": round((ctx.now - last).total_seconds() / 60) if last else None,
                         "parts": [p for p in ("injuries", "players", "prediction")
                                   if S.latest_part(ctx.root, fid, p, ctx.now) is not None],
                         "lineups": bool(xi.get("teams"))})
            if len(books) < 3:
                short.append("fewer than three price lists")
                if close:
                    ctx.issue("named_prices", name, f"{name} has {len(books)} bookmaker price lists; three are needed", "zz-data")
        ready = sum(r["found"] and r.get("bookmakers", 0) >= 3 for r in rows)
        return {"day": day, "decided": False, "matches": rows, "first_kickoff": first.isoformat() if first else None,
                "summary": f"named pair of {day}: {ready} of 2 matches have three or more price lists"
                           + (f" ({'; '.join(sorted(set(short)))})" if short else "")}
    return last_word


# ------------------------------------------------------------------ did the agents run when it mattered

def window_gaps(ctx):
    """The longest time without a pick check inside each finished decision window of the last day.

    V57's window is 25 minutes long. A gap over 12 minutes means the wake-up did not work. V58's and
    V63's is five minutes and needs one check, but only while a pick was still possible: not after the
    day's decision, and not for a kickoff that no other match follows within 20 minutes."""
    import json
    import v57_big_five as big
    runs = []
    for d in (0, 1):
        path = ctx.o.base / "runs" / f"{(ctx.now - timedelta(days=d)).date().isoformat()}.jsonl"
        for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else ():
            try:
                row = json.loads(line)
                if row["task"] == "five_select" and row["outcome"] == "done":
                    runs.append(utc(row["at"]))
            except (ValueError, KeyError):
                continue
    out, seen, slates = [], set(), {}
    def needed(day, ko, start):
        if day not in slates:
            rec = read(big.folder(ctx.root) / "decisions" / f"{day}.json") or {}
            games = [(read(p) or {}).get("fixture") or {} for p in (ctx.base / "v52_game_sets" / day).glob("*.json")]
            slates[day] = (rec.get("issued") or rec.get("closed"),
                           [(utc(g["kickoff_utc"]), {g["home_team"], g["away_team"]}) for g in games
                            if g.get("kickoff_utc") and g.get("home_team") and g.get("away_team") and big.allowed(g, day)])
        done, games = slates[day]
        return not (done and utc(done) <= start) and any(
            k == ko and ko <= other <= ko + timedelta(minutes=20) and len(a | b) == 4 for k, a in games for other, b in games)
    for d in (0, 1):
        day = (ctx.now - timedelta(days=d)).date().isoformat()
        for path in (ctx.base / "v52_game_sets").glob("*/*.json"):
            if path.parent.name < day:
                continue
            f = (read(path) or {}).get("fixture") or {}
            try:
                ko = utc(f["kickoff_utc"])
                if ko in seen or big.owner.early(path.parent.name) or not big.allowed(f, path.parent.name):
                    continue
            except (KeyError, ValueError, TypeError):
                continue
            seen.add(ko)
            primary = routing.v58(path.parent.name)
            start, end = ko - timedelta(minutes=25 if primary else 45), ko - timedelta(minutes=20)
            if not end < ctx.now < end + timedelta(days=1):
                continue
            if primary and not needed(path.parent.name, ko, start):
                continue
            marks = [start, *sorted(r for r in runs if start <= r <= end), end]
            gap = max((b - a).total_seconds() / 60 for a, b in zip(marks, marks[1:]))
            out.append({"kickoff": ko.isoformat(), "checks": len(marks) - 2, "longest_gap": round(gap, 1)})
            if (primary and len(marks) == 2) or gap > 12:
                ctx.issue("slow_window", ko.isoformat(), f"The pick was not checked for {gap:.0f} minutes before the "
                          f"{ko:%H:%M} UTC kickoff", "zz-update")
    return sorted(out, key=lambda r: r["kickoff"])[-6:]


# ------------------------------------------------------------------ nightly forward tests

def ideas(ctx):
    report = read(ctx.o.base / REPORT)
    if not report:
        raise Unavailable("the nightly forward tests have not reported yet")
    age = (ctx.now - utc(report["made_at"])).total_seconds() / 3600
    if age > 50:
        ctx.issue("old_research", "forward tests", f"The forward tests last ran {age:.0f} hours ago", "zz-update")
    better = [r["name"] for r in report["ideas"] if (r.get("strict_low") or 0) > 0]
    ctx.ask("zz-audit", "ideas_check", "forward tests " + report["made_at"][:10], {"made_at": report["made_at"]})
    return {"summary": f"{len(report['ideas'])} ideas on {report['games']} settled matches, {plural_days(report['days'])}: "
                       + (", ".join(better) + " passed the forward test" if better else "none proven better than the live method"),
            "metrics": {**{k: report[k] for k in ("made_at", "games", "days", "ideas", "timing")},
                        "policies": [{k: v for k, v in p.items() if k != "picks"} for p in report["policies"]]}}


def ideas_check(ctx):
    """Grade every replayed double again from the raw files. The replay's own hit flags are not used."""
    from zz_agent_tasks import raw_finals
    report = read(ctx.o.base / REPORT) or {}
    if report.get("made_at") != ctx.payload.get("made_at"):
        raise Unavailable("a newer report has replaced the one to check")
    finals, _ = raw_finals(ctx.root, ctx.now)
    archive = {}
    for path in (ctx.base / "archive" / "results").glob("*.json"):
        archive.update((read(path) or {}).get("fixtures") or {})
    wrong, counted, unknown = [], {}, 0
    for policy in report["policies"]:
        wins = n = 0
        for pick in policy["picks"]:
            scores = []
            for fid in pick["fixtures"]:
                if fid in finals:
                    scores.append(f"{finals[fid][0]}-{finals[fid][1]}")
                elif (archive.get(fid) or {}).get("regulation_score"):
                    s = archive[fid]["regulation_score"]
                    scores.append(f"{s['home']}-{s['away']}")
            if len(scores) != 2:
                unknown += 1
                continue
            hit = scores in pick["lines"]
            n, wins = n + 1, wins + hit
            if hit != pick["hit"] or len({tuple(x) for x in pick["lines"]}) != 5:
                wrong.append(f"{policy['name']} {pick['day']}")
        counted[policy["name"]] = [wins, n]
    for name in wrong[:5]:
        ctx.issue("replay", name, f"Replayed double '{name}' was graded wrongly", "zz-scores", "fail")
    return {"summary": f"{sum(n for _, n in counted.values())} replayed doubles graded again, {len(wrong)} differences"
                       + (f", {unknown} without a stored final" if unknown else ""),
            "metrics": {"counted": counted, "wrong": len(wrong), "unknown": unknown, "live_change": False}}
