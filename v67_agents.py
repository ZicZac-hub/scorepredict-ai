"""V67's ten workers. Each has its own duties, clock, retries, errors and saved report. None can stop another.

Only ``zz-pairs`` writes a naming or a decision. ``zz-audit`` works every decision out again with its own code, written in
this file without ``v67_math``. ``zz-critic`` can ask once for missing data before the lock and cannot change a number.
Each report holds the state of its last run, the last good run, the error and the time of the next try, what is missing, and
the evidence of the work. ``missing`` is said also when nothing went wrong.
A worker that fails is tried again after 2, 5, 10 and then every 30 minutes, and says so. A scheduled duty that did not run is
never reported as done.
"""
from functools import cached_property
import math
import os
from pathlib import Path

import numpy as np

import v65_state as states
import v67_collect as collector
import v67_config as C
import v67_football as F
import v67_learning as learning
import v67_market as K
import v67_math as X
import v67_players as P
import v67_results as results
import v67_select as S
import v67_sources as sources
import v67_tracks as T

BACKOFF = (2, 5, 10, 30)
DUTIES = {
    "zz-pairs": (0, "compares every pair of the day, names two matches, locks the one decision, research moments"),
    "zz-data": (0, "fixture lists, results, prices for the open pair, gaps, duplicates, requests"),
    "zz-scores": (0, "every match of the day by both engines before the first kickoff, and the three research tracks"),
    "zz-news": (20, "absences, suspensions, returns, line-ups and sourced news of both teams"),
    "zz-market": (15, "prices at fixed moments, disagreement, margins, unusual moves"),
    "zz-tactics": (30, "formations, match courses, high and low scoring scenarios"),
    "zz-critic": (10, "why all five lines could fail, and what is not covered"),
    "zz-audit": (10, "works decisions out again, verified results, reviews, the running record"),
    "zz-design": (20, "checks what the V67 page would show"),
    "zz-update": (15, "versions, workers, freshness, outside services, switch")}
AGENTS = tuple(DUTIES)
STALE_AFTER = 90                             # minutes without a finished run before the page calls a worker stale
GONE_AFTER = 360                             # and disconnected


class Work:
    """What one pass knows. The football engine is learned at most once a pass, and only when something needs it."""

    def __init__(self, root, clock, env=None, request=None):
        self.root, self.clock, self.now = Path(root), clock, C.utc(clock())
        self.env, self.request = os.environ if env is None else env, request
        self.s, self._foot, self.notes = C.settings(self.root), None, {}

    def football(self, newest=C.timedelta(minutes=3)):
        """Both engines' common cutoff is the moment this is built."""
        now = C.utc(self.clock())
        if self._foot is None or now - self._foot[0].cutoff > newest:
            squads = P.Squads(self.root, now)
            self._foot = F.Football(self.root, now, self.s["football"], squads), squads
        return self._foot

    @cached_property
    def scores(self):
        return results.Scores(self.root, self.now)

    def days(self):
        today = C.sydney_day(self.now)
        return [d for d in (C.later(today, n) for n in range(3)) if d >= C.FIRST_DAY]

    def open_rows(self):
        """[(day, fixtures, decision or None, naming or None)] of the days that have a pair and are not over."""
        out = []
        for day in self.days():
            rec = S.decision(self.root, day)
            named = None if rec or S.withdrawn(self.root, day) else S.nomination(self.root, day)
            if rec or named:
                out.append((day, (rec or {}).get("fixtures") or named["pair"], rec, named))
        return out


# ------------------------------------------------------------------ zz-pairs: the only writer of namings and decisions

def day_state(w, day):
    """What is due for one day now: (state in a word, why, the moment of the next step)."""
    root, now = w.root, C.utc(w.clock())
    rec = S.decision(root, day)
    if rec:
        return "locked", None, min(stages(w, day, C.utc(rec["first_kickoff"])), default=None)
    named, gone = S.nomination(root, day), S.withdrawn(root, day)
    if S.path_of(root, "nominations", day).exists() and not gone:
        why = S.problem(root, day, now)
        if why:
            S.withdraw(root, day, now, why, w.s)
            gone = S.withdrawn(root, day)
        else:
            first = S.first_kickoff(named["pair"])
            opens = S.lock_opens(day, first)
            if now < opens:
                return "named", None, min([opens, *stages(w, day, first)])
            # Prices are looked at first: without them there is nothing to work out yet.
            whys = [f"{f['home_team']} v {f['away_team']}: {no}" for f in named["pair"] for got, no in [K.answer(root, f, now, w.s["market"])] if got is None]
            if whys:
                stages(w, day, first)
                return "waiting to lock", "; ".join(whys), now + C.timedelta(minutes=2)
            foot, squads = w.football()
            state, why = S.decide(root, day, named["pair"], foot, squads, w.s, w.clock, "named", named["sha256"])
            return ("locked" if state == "decided" else "waiting to lock"), why, now + C.timedelta(minutes=2)
    if not gone and now < C.midnight(day):
        if now < C.opens(day):
            return "too early", None, C.opens(day)
        last = ((C.read(report_path(root, "zz-pairs")) or {}).get("evidence") or {}).get("days", {}).get(day, {})
        if last.get("state") == "no pair yet" and last.get("next") and now < C.utc(last["next"]):
            return last["state"], last["why"], C.utc(last["next"])       # tried again every ten minutes
        if not S.prices_in(root, day, now):
            return "no pair yet", "the day's prices are still arriving", min(now + C.timedelta(minutes=10), C.opens(day) + C.TARGET)
        old = collector.waiting(root, now, day)          # zz-data asks for them in this same pass
        if old:
            return "no pair yet", f"the prices of {old} matches ran out and are asked for again", now + C.timedelta(minutes=1)
        foot, _ = w.football()
        made, why = S.name_pair(root, day, foot, w.s, w.clock)
        if made is None:
            return "no pair yet", why, now + C.timedelta(minutes=10)
        # The grids are saved first: a naming always has the numbers it was made from.
        S.path_of(root, "selections", day).unlink(missing_ok=True)
        C.write(S.path_of(root, "selections", day), made[1], once=True)
        C.write(S.path_of(root, "nominations", day), made[0], once=True)
        return "named", None, S.lock_opens(day, S.first_kickoff(made[0]["pair"]))
    why = "the pair was withdrawn: " + gone["why"] if gone else "no pair was named before midnight"
    slot, after = next_slot(w, day, now)
    if slot and slot - C.FALLBACK_OPENS <= now <= slot - C.LAST_LOCK:
        foot, squads = w.football(C.timedelta(minutes=1))
        fixtures, no = S.automatic(root, day, foot, w.s)
        if fixtures:
            state, no = S.decide(root, day, fixtures, foot, squads, w.s, w.clock, "automatic")
            if state == "decided":
                return "locked", None, now
        return "automatic route", no, now + C.timedelta(minutes=1)
    if slot or after:
        return "automatic route", why, (slot or after) - C.FALLBACK_OPENS
    return "no pick", why, None


def next_slot(w, day, now):
    """(the kickoff whose window is open or next, None) or (None, the next one after it)."""
    ahead = sorted({f["ko"] for f in S.day_list(w.root, now, day)[0] if f["status"] == "NS" and S.senior(f) and C.stamp(f["ko"]) - C.LAST_LOCK >= now})
    return (C.stamp(ahead[0]), None) if ahead else (None, None)


def stages(w, day, first):
    """Make the research snapshot that is due, before the lock as after it. Returns the moments that are still to come.

    A fault here is written down and never reaches the lock."""
    now, after, source = C.utc(w.clock()), [], S.open_source(w.root, day)
    for name, minutes in C.STAGES.items():
        at = first - C.timedelta(minutes=minutes)
        if source is None or S.snapshot_path(w.root, day, name, source).exists() or now > at + C.STAGE_WAIT or now >= first:
            continue
        if now < at:
            after.append(at)
            continue
        try:
            foot, squads = w.football(C.timedelta(minutes=2))
            state = S.snapshot(w.root, day, name, foot, squads, w.s, w.clock, last=now > at + C.STAGE_WAIT - C.timedelta(minutes=3))
        except C.BAD as exc:
            w.notes.setdefault("snapshots", []).append(f"{day} {name}: {type(exc).__name__}: {exc}"[:200])
            continue
        if state == "waiting":
            after.append(now + C.timedelta(minutes=1))
    return after


def moments(w, day):
    """{moment: saved, not made, to come} of a day's pair. A moment that passed without a snapshot is said to be missed."""
    source = S.open_source(w.root, day)
    if not source:
        return {}
    out, first, now = {}, S.first_kickoff(source.get("fixtures") or source["pair"]), C.utc(w.clock())
    for name, minutes in C.STAGES.items():
        got = C.read(S.snapshot_path(w.root, day, name, source))
        at = first - C.timedelta(minutes=minutes)
        out[name] = {"at": at.isoformat(), "state": got["status"] if got else "to come" if now <= at + C.STAGE_WAIT else "missed"}
    return out


def close_days(w):
    """Write down each day that ended without a decision, with its reasons."""
    today, day, done = C.sydney_day(w.now), C.FIRST_DAY, []
    while day < today:
        if not S.path_of(w.root, "decisions", day).exists() and not S.path_of(w.root, "skips", day).exists():
            gone, named = S.withdrawn(w.root, day), S.nomination(w.root, day)
            last = ((C.read(C.folder(w.root) / "agents" / "zz-pairs.json") or {}).get("evidence") or {}).get("days", {}).get(day, {})
            whys = [x for x in ("the pair was withdrawn: " + gone["why"] if gone else None if named else "no pair was named", last.get("why"), "no automatic pair passed every check in time") if x]
            S.skip(w.root, day, w.now, list(dict.fromkeys(whys)), w.s)
            done.append(day)
        day = C.later(day, 1)
    return done


def pairs(w):
    out, words, due, problems = {}, [], [], []
    skipped = close_days(w)
    for day in w.days():
        try:
            state, why, at = day_state(w, day)
        except C.BAD as exc:                                # one day's fault must not cost the next day
            state, why, at = "failed", f"{type(exc).__name__}: {exc}"[:200], C.utc(w.clock()) + C.timedelta(minutes=2)
            problems.append(f"{day}: {why}")
        out[day] = {"state": state, "why": why, "next": at and at.isoformat(), "moments": moments(w, day) if state != "failed" else {}}
        words.append(f"{day}: {state}")
        if at:
            due.append(at)
    problems += w.notes.pop("snapshots", [])
    if not w.days():
        due.append(C.opens(C.FIRST_DAY))
    lost = [f"{d}: the moment {k} was missed" for d, x in out.items() for k, m in x["moments"].items() if m["state"] == "missed"]
    lost += [f"{d}: {x['why']}" for d, x in out.items() if x["why"] and x["state"] in ("no pair yet", "waiting to lock", "automatic route", "no pick")]
    return {"summary": "; ".join(words) or "nothing is due", "evidence": {"days": out, "skipped": skipped}, "problems": problems, "missing": lost, "next": min(due, default=None)}


# ------------------------------------------------------------------ zz-data

def data(w):
    got = collector.collect(w.root, w.now, w.env, w.request)
    found, about = S.slate(w.root, w.now)
    overdue = [f for f in found.values() if f["status"] in ("NS", "TBD") and 3*3600 < w.now.timestamp() - f["ko"] < 3*86400]
    finished = sum(f["status"] in ("FT", "AET", "PEN") for f in found.values())
    problems = [f"requests: {x}" for x in got["faults"]]
    if about["newest"] is None or w.now - about["newest"] > C.timedelta(hours=8):
        problems.append("no fixture list of the last eight hours")
    open_needs = got["due"]["pair"] and got.get("why_not")
    if open_needs:
        problems.append("the open pair needs fresh data: " + got["why_not"])
    sent = f"{got['sent']} requests now, {got['sent_today']} today"
    return {"summary": f"{about['matches']} matches on {about['dates']} dates, {finished} finished, {len(overdue)} results outstanding. {sent}",
            "evidence": {**{k: (v.isoformat() if hasattr(v, 'isoformat') else v) for k, v in about.items()}, "finished": finished, "results_outstanding": len(overdue), "requests": got}, "problems": problems,
            "missing": [f"no 90-minute result yet: {f['home']} v {f['away']}" for f in overdue[:12]] + [f"no fresh {k} answer because {x['why_not']}" for k, x in got["day_prices"].items() if x.get("why_not")]}


# ------------------------------------------------------------------ zz-scores

def scores(w):
    """At the start of each match day, or an hour before a match at midnight: every match by both engines, before its kickoff."""
    out, after = {}, []
    for day in w.days():
        if S.path_of(w.root, "combined", day).exists() or w.now >= C.midnight(day) + C.REGISTER_UNTIL:
            continue
        opens = S.register_opens(w.root, day, w.now)
        if w.now < opens:
            after.append(opens)
        else:
            out[day] = S.register(w.root, day, w.football()[0], w.s, w.clock)
    tracks, faults, again_ = T.run(w, [C.later(C.sydney_day(w.now), -1), *w.days()])
    after += [again_] if again_ else []
    done = sorted(p.stem for p in (C.folder(w.root) / "combined").glob("????-??-??.json"))
    last, about = (C.read(S.path_of(w.root, "combined", done[-1])) if done else None), {}
    if last:
        grids = [S.grids_of(r, w.s) for r in last["matches"]]
        about = {"day": last["day"], "both": len(last["matches"]), "football_only": len(last["football_only"]), "refused": last["refused"],
                 "every_grid_sums_to_one": all(abs(float(q.sum()) - 1) < 1e-9 and np.isfinite(q).all() and (q >= 0).all() for g in grids for q in g),
                 "likeliest_scores": _count(X.view(g[2])["top"][0][0] for g in grids), "away_favourites": sum(X.view(g[2])["favourite"] == "away" for g in grids)}
    return {"summary": f"{sum(out.values() != {} for _ in out)} days registered now, {len(done)} in all" + (f". {about['day']}: {about['both']} matches by both engines" if about else ""),
            "next": min(after, default=None), "evidence": {"registered_now": out, "days": len(done), "newest": about, "tracks": tracks}, "problems": faults + ([] if about.get("every_grid_sums_to_one", True) else ["a saved grid is not a distribution"]),
            "missing": [f"{d}: research track {t}, {x}" for d, some in tracks.items() for t, x in some.items() if x.startswith("waiting") or x == "failed"] + [f"{about['day']}: {n} matches without a full forecast, {why}" for why, n in (about.get("refused") or {}).items()]}


def _count(items):
    out = {}
    for x in items:
        out[x] = out.get(x, 0) + 1
    return dict(sorted(out.items(), key=lambda r: -r[1]))


# ------------------------------------------------------------------ zz-news

def news(w):
    """What was published about both teams, each fact with its state, source and time. A web search is never a fact by itself."""
    out, words = {}, []
    for day, fixtures, *_ in w.open_rows():
        for f in fixtures:
            sheet, at = P.published(w.root, f, w.now)
            gone = P.absences(w.root, f, w.now)
            web = C.read(w.root / "zz_agents" / "news" / f"{f['fixture_id']}.json") or {}
            sourced = [{k: r.get(k) for k in ("team", "player", "name", "status", "reason", "url", "source", "date") if r.get(k)} for r in web.get("found") or () if r.get("url") or r.get("source")]
            out[f["fixture_id"]] = {"day": day, "match": f"{f['home_team']} v {f['away_team']}", "lineups": "confirmed" if sheet else "not published", "lineups_received": at,
                                    "absences": gone, "web": {"entries": sourced[:12], "state": "reported by a search with a source, not checked, no weight" if sourced else "nothing with a source"}}
            words.append(f"{out[f['fixture_id']]['match']}: absences {gone['state']}, line-ups {out[f['fixture_id']]['lineups']}")
    return {"summary": "; ".join(words) or "no open pair", "evidence": {"matches": out, "weight_in_forecast": 0, "searches_by_v67": 0}, "problems": [],
            "missing": [f"{x['match']}: " + what for x in out.values() for what, gone in (("no usable absence list", x["absences"]["state"] not in ("reported", "none listed")), ("line-ups not published", x["lineups"] != "confirmed"), ("no news with a source", not x["web"]["entries"])) if gone]}


# ------------------------------------------------------------------ zz-market

def market(w):
    out, words, problems, gaps = {}, [], [], []
    for day, fixtures, *_ in w.open_rows():
        moves = {}
        for f in fixtures:
            got, why = K.answer(w.root, f, w.now, w.s["market"])
            if got is None and C.utc(f["kickoff_utc"]) <= w.now:
                continue
            move = K.movement(w.root, f, w.now, w.s["market"])
            moves[f["fixture_id"]] = {"match": f"{f['home_team']} v {f['away_team']}", "now": {"why": why} if got is None else {"bookmakers": len(got["lists"]), "rates": [round(x, 4) for x in got["rates"]], "expires": got["expires"], **K.doubts(got, w.s["market"])[0]}, **move}
            name = f"{f['home_team']} v {f['away_team']}"
            if got:
                moves[f["fixture_id"]]["now"]["handicaps"] = K.handicaps(K.answers(w.root, f["fixture_id"]), f, w.now, got["grid"])
            words.append(f"{name}: " + (why if got is None else f"{len(got['lists'])} bookmakers"))
            gaps += [f"{name}: no accepted prices {m['moment']} before kickoff" for m in move["moments"] if m.get("why")] + ([f"{name}: {why}"] if got is None else [])
            if move["abnormal"]:
                problems.append(f"{f['home_team']} v {f['away_team']}: the implied goals moved by more than a third of a goal")
        if moves:
            C.write(S.path_of(w.root, "comparisons", day, "market"), {"day": day, "at": w.now.isoformat(), "research_only": True, "matches": moves})
            out[day] = {k: {"moments": len(v["moments"]), "moved": v["goal_rates_moved"]} for k, v in moves.items()}
    return {"summary": "; ".join(words) or "no open pair", "evidence": out, "problems": problems, "missing": gaps}


# ------------------------------------------------------------------ zz-tactics

def tactics(w):
    """Match courses from the combined goal rates. Drawn matches are checked against the exact calculation. Weight zero."""
    model, out, words, problems = C.read(C.folder(w.root) / "state_model.json"), {}, [], []
    if not C.intact(model):
        raise ValueError("data/v67/state_model.json is missing or was changed")
    for day, _, rec, _ in w.open_rows():
        target = S.path_of(w.root, "comparisons", day, "tactics")
        if rec is None or target.exists():
            continue
        rows = []
        for m in rec["matches"]:
            rates, fitted, shape = m["views"]["combined"]["expected_goals"], model["fitted"], model["minute_shape"]
            exact, (drawn, about) = states.chain(rates, fitted, shape), states.simulate(rates, fitted, shape)
            gap = round(float(np.abs(exact - drawn).max()), 5)
            if gap > .01:
                problems.append(f"{S.named(m)}: the draws differ from the exact calculation by {gap}")
            q = X.grid(m["grid"])
            total = X.H + X.A
            rows.append({"match": S.named(m), "expected_goals": rates, "exact_against_drawn": gap, "draws": about, "what_if": states.scenarios(rates, fitted, shape),
                         "low_scoring": {"at most one goal": round(float(q[total <= 1].sum()), 4), "likeliest": _best(q, total <= 2)}, "high_scoring": {"four or more goals": round(float(q[total >= 4].sum()), 4), "likeliest": _best(q, total >= 4)},
                         "formations": {x: {k: ((m.get("players") or {}).get(x) or {}).get(k) for k in ("formation", "usual_formations")} for x in ("home", "away")}})
        C.write(target, {"day": day, "at": w.now.isoformat(), "research_only": True, "weight_in_forecast": 0, "matches": rows, "not_collected": ["pressing", "defensive line", "width", "tempo", "counterattacks", "set pieces"]}, once=True)
        out[day] = [{k: r[k] for k in ("match", "exact_against_drawn")} for r in rows]
        words.append(f"{day}: both matches worked out")
    return {"summary": "; ".join(words) or "nothing new", "evidence": out, "problems": problems, "missing": ["not in the provider's answers: pressing, defensive line, width, tempo, counterattacks, set pieces"]}


def _best(q, mask):
    c = max((c for c in X.CELLS if mask[c]), key=lambda c: float(q[c]))
    return {"score": X.text(c), "chance": round(float(q[c]), 5)}


# ------------------------------------------------------------------ zz-critic

def critic(w):
    """Argues against the pick. It names what is missing and may ask once for data before the lock. It changes nothing."""
    out, words = {}, []
    for day, fixtures, rec, named in w.open_rows():
        if named:
            asks = [f["fixture_id"] for f in fixtures if P.absences(w.root, f, w.now)["state"] == "unknown"]
            target = S.path_of(w.root, "comparisons", day, "recheck")
            if asks and not target.exists():
                C.write(target, {"day": day, "at": w.now.isoformat(), "asks": "absences", "fixtures": asks}, once=True)
            words.append(f"{day}: {'asked for absences' if asks else 'nothing to ask'} before the lock")
            continue
        target = S.path_of(w.root, "comparisons", day, "critic")
        if target.exists():
            continue
        grids, points = [X.grid(m["grid"]) for m in rec["matches"]], []
        for i, (m, q) in enumerate(zip(rec["matches"], grids)):
            name, lines = S.named(m), [tuple(map(int, x[i].split("-"))) for x in rec["lines"]]
            kinds, said = {X.result(s) for s in lines}, {k: float(q[mask].sum()) for k, mask in X.SIDES.items()}
            for kind, words_ in (("home", f"{m['fixture']['home_team']} winning"), ("draw", "a draw"), ("away", f"{m['fixture']['away_team']} winning")):
                if kind not in kinds and said[kind] >= .15:
                    points.append(f"{name}: no line has {words_}, which has {said[kind]:.0%}")
            if len(kinds) == 1:
                points.append(f"{name}: every line needs the same result. It fails with {1 - said[next(iter(kinds))]:.0%}")
            if all(sum(s) <= 2 for s in lines):
                points.append(f"{name}: every line has at most two goals. Three or more has {float(q[X.H + X.A >= 3].sum()):.0%}")
            for side, axis in (("home", 0), ("away", 1)):
                goals = {s[axis] for s in lines}
                if len(goals) == 1:
                    n = goals.pop()
                    points.append(f"{name}: every line has the {side} team on exactly {n}, which has {float(q.sum(1 - axis)[n]):.0%}")
            if m["gap"] > .1:
                points.append(f"{name}: football and prices differ by {m['gap']:.0%} about the result")
            if len(m["market"]["bookmakers"]) < 5:
                points.append(f"{name}: only {len(m['market']['bookmakers'])} bookmakers")
            points += [f"{name}: {x}" for x in m["missing"][:3]]
        if rec["coverage"] > .15:
            points.append(f"The stated {rec['coverage']:.1%} is high. In past replays the day's most confident pair hit less often than it said")
        order = X.ranked(*grids, 12)
        kept = {tuple(x) for x in rec["lines"]}
        near = [[X.text(r[1]), X.text(r[2]), round(r[0], 6)] for r in order if (X.text(r[1]), X.text(r[2])) not in kept][:5]
        C.write(target, {"day": day, "at": w.now.isoformat(), "decision": rec["sha256"], "chance_that_all_fail": round(1 - rec["coverage"], 6), "points": points, "strongest_left_out": near, "changed_anything": False}, once=True)
        out[day] = {"points": len(points)}
        words.append(f"{day}: {len(points)} objections")
    return {"summary": "; ".join(words) or "nothing new", "evidence": out, "problems": []}


# ------------------------------------------------------------------ zz-audit, with its own arithmetic

def _goals(rate, size):
    """Negative binomial chances of 0 to 9 goals and of ten or more, one by one."""
    out, p = [], (size/(size + rate))**size
    for k in range(10):
        out.append(p)
        p *= (size + k)/(k + 1)*rate/(size + rate)
    return [*out, max(1 - math.fsum(out), 0.)]


def again(match, football, w):
    """One combined grid worked out a second time from the saved rates and prices, with none of the engines' code."""
    (lh, la), size, rho = match["football"]["rates"], football["shape"]["size"], football["shape"]["rho"]
    ph, pa = _goals(lh, size), _goals(la, size)
    f = [[x*y for y in pa] for x in ph]
    for (h, a), k in (((0, 0), 1 - lh*la*rho), ((0, 1), 1 + lh*rho), ((1, 0), 1 + la*rho), ((1, 1), 1 - rho)):
        f[h][a] *= max(k, 1e-3)
    total = math.fsum(x for r in f for x in r)
    f = [[x/total for x in r] for r in f]
    m, quoted = match["market"]["grid"], {tuple(map(int, s.split("-"))) for s in match["market"]["quoted"]}
    held, inside = math.fsum(f[h][a] for h, a in quoted), math.fsum(m[h][a] for h, a in quoted)
    if len(quoted) == 100:
        return [[(1 - w)*f[h][a] + w*m[h][a] for a in range(11)] for h in range(11)]
    return [[(1 - w)*f[h][a] + w*held*m[h][a]/inside if (h, a) in quoted else f[h][a] for a in range(11)] for h in range(11)]


def reproduce(rec, s):
    """[] when a decision follows from what it stores: prices, grids, all 10,000 pairs, the fifth line, times and teams."""
    out = []
    if not C.intact(rec):
        return ["the seal is broken"]
    if rec["settings"] != {k: v["sha256"] for k, v in s.items()}:
        return ["made with other settings"]
    cutoff, first = C.utc(rec["cutoff"]), min(C.utc(f["kickoff_utc"]) for f in rec["fixtures"])
    if not cutoff <= C.utc(rec["issued"]) <= first - C.LAST_LOCK:
        out.append("issued outside its time")
    grids = []
    for m in rec["matches"]:
        lists, books = K.from_plain(m["prices"])
        if C.digest(m["prices"]) != m["market"]["prices_sha256"] or len(lists) < C.MIN_BOOKS:
            out.append(f"{S.named(m)}: the price fingerprint differs")
        q, quoted = K.rebuilt(lists, books, s["market"])
        if np.abs(q - np.array(m["market"]["grid"])).max() > 1e-6 or [X.text(c) for c in X.CELLS if quoted[c]] != m["market"]["quoted"]:
            out.append(f"{S.named(m)}: the prices do not give the saved grid")
        g = again(m, s["football"], m["weight"]["bookmakers"])
        if max(abs(g[h][a] - m["grid"][h][a]) for h in range(11) for a in range(11)) > 1e-7:
            out.append(f"{S.named(m)}: the combined grid differs")
        if max(C.utc(m["market"]["newest_update"]), C.utc(m["market"]["newest_receipt"])) > cutoff or any((m.get("players") or {}).get(k) and C.utc(m["players"][k]) > cutoff for k in ("lineups_received",)):
            out.append(f"{S.named(m)}: information from after the cutoff")
        grids.append([[float(x) for x in r] for r in m["grid"]])
    pairs_ = sorted(((-grids[0][a][b]*grids[1][c][d], (a, b), (c, d)) for a in range(10) for b in range(10) for c in range(10) for d in range(10)))
    five, rest = pairs_[:5], pairs_[5:]
    kind = lambda x: (x[0] > x[1]) - (x[0] < x[1])                                                         # noqa: E731
    needs = [kinds.pop() if len(kinds) == 1 else None for kinds in ({kind(r[i]) for r in five} for i in (1, 2))]
    top = [max(max(r) for r in g) for g in grids]
    edge = [max(max(g[10]), max(r[10] for r in g)) for g in grids]
    bound, first_four = max(edge[0]*top[1], edge[1]*top[0]), -math.fsum(r[0] for r in five[:4])
    if any(n is not None for n in needs):
        for r in rest:
            if -r[0] < X.RATIO*-five[4][0]:
                break
            if -r[0] > bound and first_four - r[0] >= C.LEAST and any(n is not None and kind(r[i + 1]) != n for i, n in enumerate(needs)):
                five = [*five[:4], r]
                break
    if [[f"{a[0]}-{a[1]}", f"{b[0]}-{b[1]}"] for _, a, b in five] != rec["lines"]:
        out.append("the five lines differ")
    if abs(-math.fsum(r[0] for r in five) - rec["coverage"]) > 1e-6:
        out.append("the coverage differs")
    return out


def audit(w):
    problems, checked, old = [], 0, 0
    for path in sorted((C.folder(w.root) / "decisions").glob("????-??-??.json"))[-30:]:
        rec = C.read(path)
        found = reproduce(rec, w.s)
        if found == ["made with other settings"]:
            old += 1
            found = [] if S.valid(rec) else ["fails its own check"]
        checked += 1
        problems += [f"{path.stem}: {x}" for x in found]
    for kind in ("combined", "selections", "nominations"):
        for path in (C.folder(w.root) / kind).glob("????-??-??.json"):
            if not C.intact(C.read(path)):
                problems.append(f"{kind}/{path.name} was changed after it was saved")
    changed = results.settle(w.root, w.now, w.scores)
    reviewed, tracked = results.reviews(w.root, w.now, w.s), results.settle_tracks(w.root, w.now, w.scores)
    problems += T.wrong(w.root)
    register, learned = results.register_rows(w.root, w.scores, w.s), []
    try:
        learned = learning.run(w.root, w.now, register[0], w.s)
    except Exception as exc:  # noqa: BLE001  research must not cost the grades
        problems.append(f"learning: {type(exc).__name__}: {exc}"[:200])
    board = results.board(w.root, w.now, w.s, w.scores, register)
    path = C.folder(w.root) / "scoreboard" / "board.json"
    before = C.read(path) or {}
    if {k: v for k, v in before.items() if k != "at"} != C.json.loads(C.encode({k: v for k, v in board.items() if k != "at"})):
        C.write(path, board)
    p = board["pairs"]
    return {"summary": f"{checked} decisions worked out again, {len(problems)} faults. {p['won']} won, {p['lost']} lost, {board['matches']['combined'].get('matches', 0)} matches compared",
            "evidence": {"decisions_reproduced": checked, "with_earlier_settings": old, "graded": changed, "reviewed": reviewed, "tracks_graded": tracked, "ideas_tested": [list(x) for x in learned], "disputed_results": sorted(w.scores.results.conflicts), "ideas": len(board["ideas"])}, "problems": problems,
            "missing": [f"{board['waiting']} compared matches have no verified result yet"]*bool(board["waiting"]) + [f"match {f}: two sources give different scores" for f in sorted(w.scores.results.conflicts)][:10]}


# ------------------------------------------------------------------ zz-design

def design(w):
    import v67_site
    today = C.sydney_day(w.now)
    shown, problems = {}, []
    for n in (-1, 0, 1, 2):
        day = C.later(today, n)
        got = v67_site.card(w.root, day, w.now)
        size = len(C.encode(got))
        shown[day] = {"state": got["state"], "bytes": size}
        if got.get("lines") is not None and (len(got["lines"]) != 5 or len({tuple(x["scores"]) for x in got["lines"]}) != 5):
            problems.append(f"{day}: the card does not hold exactly five lines")
        if got["state"] == "named" and got.get("lines"):
            problems.append(f"{day}: a naming must not show scores")
        if size > 400_000:
            problems.append(f"{day}: the card is too large for a phone")
    return {"summary": ", ".join(f"{d}: {x['state']}" for d, x in shown.items()), "evidence": {"cards": shown, "cards_per_day": 1}, "problems": problems, "missing": [f"{d}: no scores to show ({x['state']})" for d, x in shown.items() if x["state"] in ("no pick", "looking", "invalid")]}


# ------------------------------------------------------------------ zz-update

SERVICE = (("billing problem", ("billing", "credit", "payment")), ("invalid credentials", ("invalid", "expired_key", "unauthor", "forbidden")), ("rate-limited", ("rate", "quota", "too_many", "429")), ("not configured", ("missing", "not configured")))
VERIFIED = C.timedelta(hours=24)


def service_state(row, now):
    """What may be said about one outside AI service: ``working`` only with an answer of the last 24 hours as evidence."""
    state, why, last = str(row.get("state") or ""), str(row.get("why") or "").casefold(), row.get("last_answer")
    if state == "working":
        return "working" if last and C.utc(now) - C.utc(last) <= VERIFIED else "configured, not verified"
    if state == "not configured":
        return "not configured"
    return next((name for name, words in SERVICE if any(x in why for x in words)), "unavailable")


def second_sources(w):
    """The daily look at the sources beside API-Football. Research only: the forecast knows nothing of it."""
    path = C.folder(w.root) / "usage" / "sources.json"
    old = C.read(path) or {}
    if old.get("at") and w.now - C.utc(old["at"]) < C.timedelta(hours=24):
        return old
    body = {"at": w.now.isoformat(), **sources.report(w.root, w.now, F.results(w.root, w.now)[0], F.statistics(w.root, w.now))}
    C.write(path, body)
    return body


def update(w):
    problems, base = [], C.folder(w.root)
    try:
        second = second_sources(w)
    except Exception as exc:  # noqa: BLE001  a second source must not cost the other checks
        second = {"error": f"{type(exc).__name__}: {exc}"[:200]}
        problems.append("second sources: " + second["error"])
    others = {a: C.read(base / "agents" / f"{a}.json") or {} for a in AGENTS if a != "zz-update"}
    late = [a for a, r in others.items() if r.get("last_success") and w.now - C.utc(r["last_success"]) > C.timedelta(minutes=STALE_AFTER)]
    failing = [a for a, r in others.items() if r.get("failures", 0) >= 3]
    problems += [f"{a} has not finished a run for {STALE_AFTER} minutes" for a in late] + [f"{a} failed three times in a row" for a in failing]
    size = sum(p.stat().st_size for p in base.rglob("*") if p.is_file())
    legacy = C.read(w.root / "zz_agents" / "state.json") or {}
    beat = max((r.get("last_heartbeat") or "" for r in (legacy.get("agents") or {}).values()), default="") or None
    release = (C.read(w.root / "zz_agents" / "results.json") or {}).get("zz-update.release") or {}
    services = {k: {"state": v.get("state"), "why": v.get("reason") or ("missing " + ", ".join(v["missing"]) if v.get("missing") else None), "last_answer": v.get("last_answer")} for k, v in (((release.get("metrics") or {}).get("services") or {}).get("forecasts") or {}).items()}
    for x in services.values():
        x["verified"] = service_state(x, w.now)
    if size > 400_000_000:
        problems.append("data/v67 is larger than 400 MB")
    return {"summary": f"mode {C.mode(w.root, w.env)}, {C.VERSION}, {size/1e6:.1f} MB. {sum(v['verified'] == 'working' for v in services.values())} of {len(services)} outside AI services answer",
            "evidence": {**S.about_code(w.s), "bytes": size, "older_workers_last_seen": beat, "needs_older_workers": False, "second_sources": second, "outside_ai": {"checked": release.get("at"), "weight_in_forecast": 0, "asked_by_v67": 0, "services": services},
                         "rollback": "set the repository variable V67_ENGINE to off, or data/v67/switch.json to off"}, "problems": problems,
            "missing": [f"{k}: {v['verified']}" for k, v in sorted(services.items()) if v["verified"] != "working"] + [f"{who}, {what}: {x['state']}" for who, some in (second.get("access") or {}).items() for what, x in some.items() if not x["state"].startswith(("supported", "on"))]}


JOBS = {"zz-pairs": pairs, "zz-data": data, "zz-scores": scores, "zz-news": news, "zz-market": market, "zz-tactics": tactics, "zz-critic": critic, "zz-audit": audit, "zz-design": design, "zz-update": update}


# ------------------------------------------------------------------ running them

def report_path(root, agent):
    return C.folder(root) / "agents" / f"{agent}.json"


def due(root, agent, now):
    """May this worker run now? By its own interval, or after a failure by its own waiting time."""
    rec, every = C.read(report_path(root, agent)) or {}, DUTIES[agent][0]
    try:
        if rec.get("retry_at"):
            return now >= C.utc(rec["retry_at"])
        return not rec.get("finished") or now - C.utc(rec["finished"]) >= C.timedelta(minutes=every) - C.timedelta(seconds=30)
    except C.BAD:
        return True


def adaptive_check(w, agent):
    """Each worker checks its aspect of a locked trial. An older lock is a dry run only."""
    import v67_diversification as D
    reports = {}
    for day in w.days():
        rec = S.decision(w.root, day)
        if not rec or rec["line_rule"] != "B":
            continue
        private = results.lock_file(w.root, rec) or {}
        if "adaptive_error" in private:
            raise ValueError(private["adaptive_error"])
        frozen = "adaptive" in private
        matches = rec["matches"]
        t = results.adaptive_record(rec, private) if frozen else D.trial(*(m["grid"] for m in matches))
        if not t or t["baseline"] != rec["lines"]:
            raise ValueError(f"{day} cannot reproduce paired trial")
        lines = t["lines"]
        check = {"decision": rec["sha256"], "version": t["version"], "at_lock": frozen}
        if agent == "zz-pairs":
            check["first_four_kept"] = lines[:4] == rec["lines"][:4] and len(set(map(tuple, lines))) == 5
        elif agent == "zz-data":
            check["same_fixtures"] = S.identity(rec["fixtures"]) == S.identity([m["fixture"] for m in matches])
        elif agent == "zz-scores":
            q = [X.grid(m["grid"]) for m in matches]
            mass = sum(float(q[0][X.cell(a)] * q[1][X.cell(b)]) for a, b in lines)
            check["coverage_verified"] = abs(mass-t["coverage"]) < 1e-8 and mass >= max(C.LEAST, .94*rec["coverage"]) - 1e-9
        elif agent == "zz-news":
            check["lineups_received_at_lock"] = [bool(m["players"].get("lineups_received")) for m in matches]
        elif agent == "zz-market":
            check["bookmakers_at_lock"] = [len(m["market"]["bookmakers"]) for m in matches]
        elif agent == "zz-tactics":
            check["shared_requirements_removed"] = len(t["before"]) - len(t["after"])
        elif agent == "zz-critic":
            check["remaining_single_points_of_failure"] = t["after"]
        elif agent == "zz-audit":
            check["independent_match"] = independent_fifth(rec) == lines[-1]
        elif agent == "zz-design":
            import v67_site
            card = v67_site.card(w.root, day, w.now)
            check["only_original_shown"] = [r["scores"] for r in card["lines"]] == rec["lines"]
        elif agent == "zz-update":
            check["settings_current"] = rec["settings"] == {k: v["sha256"] for k, v in w.s.items()}
        if any(x is False for k, x in check.items() if k not in ("at_lock", "settings_current")):
            raise ValueError(f"{day} {agent} trial check failed")
        reports[day] = check
    return reports


def independent_fifth(rec):
    """Recalculate the replacement with scalar enumeration, using the issued first four lines."""
    q = []
    for m in rec["matches"]:
        total = math.fsum(map(sum, m["grid"]))
        q.append({(h, a): v/total for h, row in enumerate(m["grid"]) for a, v in enumerate(row)})
    base = [tuple(tuple(map(int, s.split("-"))) for s in pair) for pair in rec["lines"]]
    mass = [q[0][a]*q[1][b] for a, b in base]
    edge = max(max(p for s, p in q[i].items() if 10 in s)*max(q[1-i].values()) for i in (0, 1))
    tests = (lambda h, a: h > a, lambda h, a: h == a, lambda h, a: h < a,
             lambda h, a: h == 0, lambda h, a: a == 0)
    shared = [(i, j) for i in (0, 1) for j, test in enumerate(tests) if all(test(*pair[i]) for pair in base[:4])]
    needed = lambda pair: {(i, j) for i, j in shared if tests[j](*pair[i])}  # noqa: E731
    before = needed(base[4])
    failure = {(i, j): math.fsum(p for s, p in q[i].items() if not tests[j](*s)) for i, j in before}
    if not before:
        return rec["lines"][4]
    best, pick = None, rec["lines"][4]
    for a, pa in q[0].items():
        for b, pb in q[1].items():
            p = pa*pb
            if p <= edge or p < .70*mass[4] or 10 in a or 10 in b or (a, b) in base:
                continue
            if sum(mass[:4]) + p < max(C.LEAST, .94*sum(mass)):
                continue
            after = needed((a, b))
            if after < before:
                risk = max(failure[key] for key in before - after)
                key = len(before - after), p, risk
                if p >= (1 - .70*risk)*mass[4] and (best is None or key > best):
                    best, pick = key, [f"{h}-{v}" for h, v in (a, b)]
    return pick


def run_agent(w, agent):
    """One worker's run. Its report says what happened, also when it broke off. Returns (report, moment of its next step)."""
    path, started = report_path(w.root, agent), C.utc(w.clock())
    old = C.read(path) or {}
    rec = {"agent": agent, "duties": DUTIES[agent][1], "every_minutes": DUTIES[agent][0], "started": started.isoformat(), "version": C.VERSION, "revision": os.environ.get("GITHUB_SHA"), "runs": old.get("runs", 0) + 1}
    after = None
    try:
        got = JOBS[agent](w)
        after = got.get("next")
        try:
            trial = adaptive_check(w, agent)
            if trial:
                rec["adaptive"] = trial
        except Exception as exc:  # noqa: BLE001  a trial fault never blocks a worker's normal job
            got["problems"].append(f"adaptive trial: {type(exc).__name__}: {exc}"[:200])
        rec.update(status="successful", summary=got["summary"], evidence=got["evidence"], problems=got["problems"], missing=got.get("missing", []), failures=0, retry_at=None, error=None)
    except Exception as exc:  # noqa: BLE001  written down, and tried again by this worker alone
        n = old.get("failures", 0) + 1
        rec.update(status="failed", summary=old.get("summary"), evidence=old.get("evidence"), problems=old.get("problems", []), missing=["this run broke off: what it had to do was not done"], failures=n, error=f"{type(exc).__name__}: {exc}"[:300],
                   retry_at=(started + C.timedelta(minutes=BACKOFF[min(n, len(BACKOFF)) - 1])).isoformat())
    done = C.utc(w.clock()).isoformat()
    rec.update(finished=done, last_success=done if rec["status"] == "successful" else old.get("last_success"), last_task=rec["summary"] if rec["status"] == "successful" else old.get("last_task"))
    C.write(path, rec)
    return rec, after


def liveness(rec, now):
    """What the page may say about a worker, from its own report alone."""
    if not rec or not rec.get("finished"):
        return "disconnected"
    age = (C.utc(now) - C.utc(rec["finished"])).total_seconds()/60
    if age > GONE_AFTER:
        return "disconnected"
    if rec["status"] == "failed":
        return "failed"
    return "stale" if age > max(STALE_AFTER, 3*rec.get("every_minutes", 0)) else "running" if age <= 20 else "successful"
