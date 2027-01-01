"""V68's twenty-seven responsibilities. Each has its own duties, clock, retries, errors and report. None can stop another.

Four kinds, and the page says which one each is. Only ``outside AI`` means that a real AI model was asked:

* ``program``     fixed rules on stored records
* ``statistics``  a fitted or exact calculation
* ``outside AI``  a request to an outside AI service (``v68_ai``, ``v68_helper``)
* ``watch``       looks after the others

Only ``pair-selection`` writes V68's own forecast, and only ``named-pairs`` a five for a pair that others named (``v68_pairs``). Each worker writes one report, its own (``report``), and reads the others' records.
A worker that fails is tried again after 2, 5, 10 and then every 30 minutes. No duty that did not run is reported as done.
"""
from functools import cached_property
from itertools import combinations
import math
import os
from pathlib import Path

import v68_ai as ai
import v68_collect as collector
import v68_config as C
import v68_consensus as N
import v68_database as database
import v68_dossier as D
import v68_math as M
import v68_named as P
import v68_notify as notify
import v68_pairs as L
import v68_results as R
import v68_select as S
import v68_unofficial as U

BACKOFF = (2, 5, 10, 30)
STALE_AFTER, GONE_AFTER = 90, 360            # minutes without a finished run before the page says stale, and disconnected
PROGRAM, STATISTICS, OUTSIDE, WATCH = "program", "statistics", "outside AI", "watch"
# {id: (number, name, kind, minutes between runs, what it does, what it can change)}
AGENTS = {
    "data-collection": (1, "Data collection", PROGRAM, 0, "asks for the prices, absences and line-ups that V68's own pair and lock still need, within its allowance", "which matches have fresh prices at the lock"),
    "named-pairs": (27, "Named pairs", STATISTICS, 0, "gives V65's official pair and the owner's own pairs V68's five at the same midnight, with the later moments and a research file", "its own five for these pairs. V65's lines and V68's own pick stay as they are"),
    "pair-selection": (11, "Pair selection", STATISTICS, 0, "gives every match to all three engines at one moment, compares every pair, locks the one forecast and makes the later moments", "the forecast itself"),
    "result-settlement": (23, "Result settlement", PROGRAM, 8, "grades every sealed forecast from verified 90-minute scores", "nothing before a kickoff"),
    "team-performance": (2, "Team performance", STATISTICS, 10, "builds the research file of both matches and reads form, seasons, home and away", "nothing: research only"),
    "opponent-analysis": (3, "Opponent analysis", STATISTICS, 10, "strength of the opponents, stronger and weaker ones, meetings", "nothing: research only"),
    "player-intelligence": (4, "Player intelligence", STATISTICS, 10, "regular players, goals, assists, minutes, chance to start", "nothing: research only"),
    "injuries-and-lineups": (5, "Injuries and line-ups", PROGRAM, 10, "absences with their state, predicted and confirmed elevens", "nothing: research only"),
    "tactical-analysis": (6, "Tactical analysis", STATISTICS, 15, "formations and what happens after a first goal", "nothing: research only"),
    "expected-goals": (7, "Expected goals", STATISTICS, 15, "really measured shots and expected goals, apart from the goal rates of the models", "nothing: research only"),
    "bookmaker-intelligence": (8, "Bookmaker intelligence", STATISTICS, 10, "price movement, disagreement, outliers, artificial highest prices", "nothing: research only"),
    "mathematical-modelling": (9, "Mathematical modelling", STATISTICS, 20, "compares six score distributions and fits the shares again as a candidate", "nothing until a person reviews a candidate"),
    "match-simulation": (10, "Match simulation", STATISTICS, 20, "100,000 drawn courses of each match, checked against the exact calculation", "nothing: research only"),
    "exact-five": (12, "Exact five optimisation", STATISTICS, 10, "ten ways to write five lines and five thresholds for line five", "the reviewed way is used by the lock, the others are compared"),
    "match-a-risk": (13, "Match A risk", STATISTICS, 10, "what all lines need from match A and how often that goes wrong", "nothing: a warning"),
    "match-b-risk": (14, "Match B risk", STATISTICS, 10, "what all lines need from match B and how often that goes wrong", "nothing: a warning"),
    "contrarian": (15, "Contrarian research", PROGRAM, 15, "collects everything that speaks against the pair", "nothing: a warning"),
    "model-consensus": (16, "Model consensus", STATISTICS, 10, "how far V65, V66 and V67 agree on the pair, the lines and their confidence", "nothing: agreement has no weight"),
    "claude-research": (17, "Claude research", OUTSIDE, 15, "asks Claude for evidence-based research with web search", "nothing: weight zero, counted against real results"),
    "outside-ai": (18, "Other AI services", OUTSIDE, 15, "asks the other configured AI services the same question, each alone", "nothing: weight zero, counted against real results"),
    "backtesting": (19, "Historical backtesting", STATISTICS, 240, "reads the replay of finished matches and says how old it is", "nothing: a replay is never counted as a result"),
    "accuracy": (20, "Accuracy and calibration", STATISTICS, 15, "the running record of V68, the engines and the later moments", "nothing: it only counts"),
    "independent-auditor": (21, "Independent auditor", STATISTICS, 10, "works every forecast out again with separate code", "nothing: it raises an alarm"),
    "continuous-research": (24, "Continuous research", STATISTICS, 60, "turns the running record into questions for the next study", "nothing until a person reviews an idea"),
    "data-integrity": (25, "Data integrity", PROGRAM, 30, "seals, duplicates, identities, times and leaks in every saved record, and the state of the database copy", "nothing: it raises an alarm"),
    "claude-helper": (26, "Claude helper", OUTSIDE, 4, "asks Claude for line-ups, absences and prices that API-Football does not have yet, then RapidAPI for what is still open, and compares its finds with API-Football later", "nothing: it has its own unofficial pick and its own record"),
    "system-health": (22, "System health", WATCH, 10, "late or failing workers, missed moments, allowances, messages", "nothing: it raises an alarm"),
}


class Work:
    """What one pass knows."""

    def __init__(self, root, clock, env=None, request=None, post=None, get=None):
        self.root, self.clock, self.now = Path(root), clock, C.utc(clock())
        self.env, self.request, self.post = os.environ if env is None else env, request, post
        self.get = get
        self.s = C.settings(self.root)

    @cached_property
    def scores(self):
        return R.Scores(self.root, self.now)

    def days(self, ahead=2):
        today = C.sydney_day(self.now)
        return [d for d in (C.later(today, n) for n in range(ahead + 1)) if d >= C.FIRST_DAY]

    def current(self):
        """[(day, the sealed decision or the provisional forecast, is it locked)] of open pairs, the nearest first."""
        out = []
        for day in self.days():
            rec = S.decision(self.root, day)
            view = None if rec else C.read(C.path_of(self.root, "outlook", day)) or {}
            got = rec or view.get("forecast") and {**view["forecast"], "cutoff": view["at"], "sha256": None}
            if got and not rec:
                expires = S.preview_expires(got)
                if not expires or expires <= self.now or (C.read(S.waiting(self.root, day)) or {}).get("route") in ("midnight", "late"):
                    continue
            if got and (rec is None or self.now < max(C.utc(f["kickoff_utc"]) for f in rec["fixtures"]) + C.timedelta(hours=3)):
                out.append((day, got, bool(rec)))
        return out

    def researched(self):
        """The same for every pair that AI services are asked about: V65's official pair and the owner's own first, then V68's."""
        return [*L.researched(self.root, self.days(), self.now), *self.dossiers()]

    def dossiers(self):
        """[(day, research file, is the pair locked)] of the open pairs."""
        out = []
        for day, rec, locked in self.current():
            got = dossier_of(self.root, day, rec)
            if got:
                out.append((day, got, locked))
        return out


def dossier_path(root, day, rec):
    return C.path_of(root, "dossiers", day, "decision" if rec.get("sha256") else "provisional")


def dossier_of(root, day, rec):
    got = C.read(dossier_path(root, day, rec))
    return got if C.intact(got) and [m["fixture"]["fixture_id"] for m in got["matches"]] == [f["fixture_id"] for f in rec["fixtures"]] else None


def result(summary, *, findings=(), missing=(), sources=(), matches=0, advice=(), evidence=None, problems=(), after=None, requests=0, dollars=0.):
    return {"summary": summary, "findings": list(findings)[:40], "missing": list(missing)[:40], "sources": list(sources), "matches": matches, "recommendations": list(advice), "evidence": evidence or {}, "problems": list(problems), "next": after, "requests": requests, "dollars": dollars}


NOTHING = "no pair is open"
RESEARCH = "data/v68/dossiers"


# ------------------------------------------------------------------ 01, 11, 23

def data_collection(w):
    got = collector.collect(w.root, w.now, w.env, w.request)
    words = [f"{k}: {', '.join(v)}" for k, v in got["pair"].items()] + [f"{k}: {v['saved']} price snapshots saved with {v['requests']} requests" for k, v in got["sweeps"].items()]
    if got.get("why_not"):
        words.append(got["why_not"])
    return result("; ".join(words) or "nothing is needed now", findings=words, missing=[got["why_not"]] if got.get("why_not") and (got["due"]["pair"] or got["due"]["sweeps"]) else [], sources=["API-Football", "the shared archive", "V67's stored answers"], matches=len(got["pair"]),
                  problems=got["faults"], evidence=got, after=collector.next_sweep(w.root, w.now), requests=got["sent"])


def named_pairs(w):
    """V68's five for the pairs that V65 and the owner named. Goes before V68's own pick, and no fault here costs that one."""
    own = _timed(w.root, "pair-selection")
    got = L.step(w.root, w.days(), w.clock, w.s, w.env, own)
    rows = [(day, x) for day in w.days() for x in L.chosen(w.root, day, w.now)]
    found, wait = [], [f"{k}: {v}" for k, v in got["waiting"].items()]
    for day, x in rows:
        rec = x["name"] and C.read(L.path(w.root, day, x["name"]))
        if L.made(rec):
            found.append(f"{day}: {L.TRACKS[x['track']]}, {' and '.join(x['matches'])}: five lines {rec['coverage']:.1%}")
    return result("; ".join([f"{len(got['made'])} fives made", f"{len(rows)} named pairs open", *got["notes"], *wait]) if rows else "no pair is named", findings=found, missing=wait, sources=["V65, V66 and V67, each sealed by itself in data/v68/engines", "V65's named pair and the owner's own"], problems=got["faults"],
                  matches=2*len(rows), evidence={"made": got["made"], "waiting": got["waiting"], "timed": got["timed"] and got["timed"].isoformat()}, after=got["timed"])


def day_state(w, day):
    """What is due for one day now: (state, why, moment of the next step)."""
    root, now = w.root, C.utc(w.clock())
    rec = S.decision(root, day)
    if rec:
        return "locked", None, stages(w, day, rec)
    if C.path_of(root, "skips", day).exists():
        return "no qualified pick", None, None
    route, after = S.due(root, day, now)
    if route == "over":
        S.skip(root, day, now, "no pair passed every check by 4 am Sydney", w.s)
        return "no qualified pick", None, None
    if route:
        state, why = S.decide(root, day, route, w.clock, w.s)
        return ("locked" if state == "decided" else "looking again"), why, C.utc(w.clock()) + C.timedelta(minutes=1) if state == "decided" else after
    return "open", None, after


QUIET = C.timedelta(minutes=9)               # no long look at the open days when a lock or a moment is nearer than this


def look_ahead(w, out):
    """Work out the open days again that are old enough, all at one moment. Never when a lock or a later moment is near."""
    now, timed, due_ = C.utc(w.clock()), [C.utc(x["next"]) for x in out.values() if x["next"]], []
    named = _timed(w.root, "named-pairs")
    timed += [named] if named and named > now else []
    for day, x in out.items():
        if x["state"] != "open":
            continue
        old = C.read(C.path_of(w.root, "outlook", day)) or {}
        every = C.OUTLOOK_EVERY.get((C.date.fromisoformat(day) - C.date.fromisoformat(C.sydney_day(now))).days, C.OUTLOOK_FAR)
        again_at = C.utc(old["at"]) + every if old.get("at") else now
        if again_at <= now:
            if min(timed, default=now + 2*QUIET) - now >= QUIET:
                due_.append(day)
                again_at = now + every
            else:
                again_at = min(timed)                 # the lock goes first, the long look follows it
        x.update(state=old.get("state") or "researching", why=old.get("why"), next=min(filter(None, (x["next"], again_at.isoformat()))))
    for day, view in S.outlooks(w.root, due_, w.clock, w.s).items():
        out[day].update(state=view["state"], why=view.get("why"))
    return due_


def stages(w, day, rec):
    """Make the moment that is due. One that passed is written down as missed, one that came before the lock as unavailable."""
    first, issued, out = C.utc(rec["first_kickoff"]), C.utc(rec["issued"]), []
    for name, minutes in C.STAGES.items():
        now, at = C.utc(w.clock()), first - C.timedelta(minutes=minutes)
        if S.stage_path(w.root, day, name).exists():
            continue
        if at < issued:
            S.missed(w.root, day, name, now, "this moment came before the forecast was locked", w.s)
        elif now < at:
            out.append(at)
        elif now > at + C.STAGE_WAIT:
            S.missed(w.root, day, name, now, None, w.s)
        elif S.stage(w.root, day, name, w.clock, w.s, last=now > at + C.STAGE_WAIT - C.timedelta(minutes=3)) == "waiting":
            out.append(now + C.timedelta(minutes=1))
    return min(out, default=None)


def pair_selection(w):
    out, problems, found = {}, [], []
    today = C.sydney_day(w.now)
    for day in w.days(C.AHEAD):
        try:
            state, why, at = day_state(w, day)
        except Exception as exc:  # noqa: BLE001  one day's fault must not cost the next day
            state, why, at = "failed", f"{type(exc).__name__}: {exc}"[:200], C.utc(w.clock()) + C.timedelta(minutes=2)
            problems.append(f"{day}: {why}")
        out[day] = {"state": state, "why": why, "next": at and at.isoformat()}
        try:
            P.record(w.root, day, w.clock)
        except Exception as exc:  # noqa: BLE001  a comparison costs no lock
            problems.append(f"{day}: the pair of all matches: {type(exc).__name__}: {exc}"[:200])
        rec = S.decision(w.root, day) if state == "locked" else None
        if rec:
            found.append(f"{day}: {' and '.join(S.named(f) for f in rec['fixtures'])}, five lines {rec['coverage']:.1%}, chosen from {rec['selection']['pairs_compared']:,} pairs of {rec['selection']['worked_out']} matches")
            out[day]["moments"] = {k: (C.read(S.stage_path(w.root, day, k)) or {}).get("status") or "to come" for k in C.STAGES}
    timed = min((x["next"] for x in out.values() if x["next"]), key=C.utc, default=None)      # locks and later moments alone
    try:
        look_ahead(w, out)
    except Exception as exc:  # noqa: BLE001  a provisional look costs no lock
        problems.append(f"outlook: {type(exc).__name__}: {exc}"[:200])
    words, due = [f"{d}: {x['state']}" for d, x in out.items()], [C.utc(x["next"]) for x in out.values() if x["next"]]
    lost = [f"{d}: {k} was missed" for d, x in out.items() for k, v in x.get("moments", {}).items() if v == "missed"]
    return result("; ".join(words) or f"starts with the matches of {C.FIRST_DAY}", findings=found, missing=lost + [f"{d}: {x['why']}" for d, x in out.items() if x["why"] and d <= C.later(today, 1)], sources=["V65, V66 and V67, each sealed by itself in data/v68/engines"], problems=problems, evidence={"days": out, "timed": timed},
                  matches=sum((C.read(C.path_of(w.root, "outlook", d)) or {}).get("worked_out") or 0 for d in out), after=min(due, default=None))


def result_settlement(w):
    # Pair selection may have issued a lock since this pass started.
    now = C.utc(w.clock())
    changed, reviewed = R.settle(w.root, now, w.scores) + L.settle(w.root, now, w.scores), R.reviews(w.root, now, w.scores)
    open_ = [f"{d} {t}" for d, t, _ in R.forecasts(w.root) if (C.read(R.result_path(w.root, d, t)) or {}).get("state") not in R.CLOSED]
    return result(f"{len(changed)} grades changed, {len(reviewed)} reviews written, {len(open_)} forecasts open", findings=[" ".join(x) for x in changed], missing=[f"no verified result yet: {x}" for x in open_], sources=["API-Football fixture answers", "the project's verified result files"], evidence={"changed": changed, "reviewed": reviewed, "disputed": sorted(w.scores.results.conflicts)})


# ------------------------------------------------------------------ 02 to 08, 10: readers of the research file

def team_performance(w):
    built, faults = [], []
    for day, rec, locked in w.current():
        old = dossier_of(w.root, day, rec)
        if old and (locked or w.now - C.utc(old["cutoff"]) < C.timedelta(hours=2)):
            continue
        try:
            C.write(dossier_path(w.root, day, rec), D.build(w.root, day, rec, w.clock, "decision" if locked else "provisional"), once=locked)
            built.append(day)
        except Exception as exc:  # noqa: BLE001  tried again at the next run
            faults.append(f"{day}: {type(exc).__name__}: {exc}"[:200])
    rows = w.dossiers()
    found = [f"{t['team']}: last 5 {_form(t['last'].get('5'))}, last 20 {_form(t['last'].get('20'))}, {t['here']} {_form(t[t['here']])}" for _, d, _ in rows for m in d["matches"] for t in m["teams"]]
    return result(f"{len(built)} research files built, {len(rows)} open pairs" if rows else NOTHING, findings=found, missing=[f"{t['team']}: only {t['matches_known']} matches known" for _, d, _ in rows for m in d["matches"] for t in m["teams"] if t["matches_known"] < 20], sources=["verified results", RESEARCH], matches=2*len(rows), problems=faults, evidence={"built": built})


def _form(x):
    return "unknown" if not x or not x["matches"] else f"{x['won']}-{x['drawn']}-{x['lost']} (goals {x['scored']:.1f}:{x['conceded']:.1f})"


def _read(w, find, gap, sources):
    """One reader: ``find`` and ``gap`` give the words about one match of a research file."""
    rows = w.dossiers()
    found, missing = [], []
    for _, d, _ in rows:
        for m in d["matches"]:
            name = f"{m['fixture']['home_team']} v {m['fixture']['away_team']}"
            found += [f"{name}: {x}" for x in find(m)]
            missing += [f"{name}: {x}" for x in gap(m)]
    return result(f"{2*len(rows)} matches read" if rows else NOTHING, findings=found, missing=missing, sources=[RESEARCH, *sources], matches=2*len(rows), evidence={"files": [d["sha256"] for _, d, _ in rows]})


def opponent_analysis(w):
    def find(m):
        h = m["meetings"]["last_10"]
        yield f"{m['meetings']['known']} meetings known" + (f", the last {h['matches']}: {_form(h)} from the home side" if h["matches"] else "") + (f". {m['meetings']['older_than_two_years']} of the last ten are older than two years" if m["meetings"]["older_than_two_years"] else "")
        for t, s in zip(m["teams"], (m.get("strength") or {}).get("teams") or ()):
            yield f"{t['team']}: against stronger sides {s['against_stronger']['won']}-{s['against_stronger']['drawn']}-{s['against_stronger']['lost']}, against weaker ones {s['against_weaker']['won']}-{s['against_weaker']['drawn']}-{s['against_weaker']['lost']}, attack {s['attack']:.2f}, goals allowed {s['defence']:.2f} (1 is average)"
    return _read(w, find, lambda m: ["fewer than five meetings are known"] if m["meetings"]["known"] < 5 else [], ["verified results"])


def player_intelligence(w):
    def find(m):
        for side, t in zip(("home", "away"), m["teams"]):
            some = sorted(((m.get("players") or {}).get(side) or {}).get("players") or (), key=lambda p: (-(p.get("goals") or 0), str(p.get("name"))))[:3]
            if some:
                yield f"{t['team']}: " + ", ".join(f"{p.get('name') or p['id']} {p.get('goals') or 0} goals, {p.get('assists') or 0} assists, starts {p['start_chance']:.0%}" for p in some)
    return _read(w, find, lambda m: [f"no player statistics of the {s} side" for s in ("home", "away") if not (((m.get("players") or {}).get(s)) or {}).get("players")], ["team sheets and player statistics of finished matches"])


def injuries_and_lineups(w):
    def find(m):
        p = m.get("players") or {}
        yield f"absence list: {(p.get('absences') or {}).get('state') or 'not known'}"
        for side, t in zip(("home", "away"), m["teams"]):
            x = p.get(side) or {}
            yield f"{t['team']}: line-up {x.get('lineup') or 'not known'}" + (", without " + ", ".join(str(a.get("name") or a["id"]) for a in x["absent"][:6]) if x.get("absent") else "")
    return _read(w, find, lambda m: (["no usable absence list. An empty one does not mean that everybody is fit"] if ((m.get("players") or {}).get("absences") or {}).get("state") not in ("reported", "none listed") else []) + ([] if (m.get("players") or {}).get("lineups_received") else ["line-ups are not published yet"]), ["API-Football injuries and line-ups"])


def tactical_analysis(w):
    def find(m):
        for side, t in zip(("home", "away"), m["teams"]):
            some = ((m.get("players") or {}).get(side) or {}).get("usual_formations") or {}
            if some:
                yield f"{t['team']}: usual formation {max(some, key=some.get)}"
        c = m.get("courses") or {}
        if "what_if" in c:
            a = c["what_if"]["away scores first at 20'"]
            yield f"who scores first wins {c['scorer_of_first_goal_wins']:.0%}. After an early away goal the home side still wins {a['home']:.0%}"
    return _read(w, find, lambda m: ["pressing, defensive line, width and set pieces are not in the provider's answers"], ["team sheets", "goals before and after half-time"])


def expected_goals(w):
    def find(m):
        for t, x in zip(m["teams"], m["measured"]):
            if x["with_a_measurement"]:
                yield f"{t['team']}: measured in {x['with_a_measurement']} of the last {x['matches_asked']} matches: " + ", ".join(f"{k.replace('_', ' ')} {x[k]['mean']:.2f} (from {x[k]['matches']})" for k in ("xg", "xg_against", "shots_on_target", "shots_on_target_against") if k in x)
    return _read(w, find, lambda m: [f"{t['team']}: {x['with_a_measurement']} matches with a measurement" for t, x in zip(m["teams"], m["measured"]) if x["with_a_measurement"] < 5], ["measured match statistics. No estimate stands in for a missing one"])


def bookmaker_intelligence(w):
    def find(m):
        p = m.get("prices") or {}
        if "bookmakers" in p:
            yield f"{p['bookmakers'] if isinstance(p['bookmakers'], int) else len(p['bookmakers'])} different price lists. Without any one of them the grid moves by at most {p['largest_move_without_one']:.1%}"
            if p["outliers"]:
                yield "far from the middle: " + ", ".join(p["outliers"])
            for k, x in p["capped"].items():
                yield f"{k} has the same highest price {x['price']:g} on {x['scores']} scores: a limit, not an opinion"
        move = (m.get("movement") or {}).get("goal_rates_moved")
        if move:
            yield f"the goals that prices imply moved by {move[0]:+.2f} and {move[1]:+.2f}"
    return _read(w, find, lambda m: ([m["prices"]["why"]] if (m.get("prices") or {}).get("why") else []) + [f"no accepted prices {x['moment']} before kickoff" for x in (m.get("movement") or {}).get("moments") or () if x.get("why")], ["exact-score, win/draw/win, goal-line and both-teams-to-score prices"])


def match_simulation(w):
    def find(m):
        c = m.get("courses") or {}
        if "draws" in c:
            yield f"{c['draws']:,} drawn courses, seeds {c['seeds'][0]} to {c['seeds'][1]}, at most {c['largest_gap_to_exact']:.2%} from the exact calculation. No goal by half-time {c['no_goal_by_half_time']:.0%}, four goals or more {c['four_goals_or_more']:.0%}"
    out = _read(w, find, lambda m: [str((m.get("courses") or {}).get("error"))] if (m.get("courses") or {}).get("error") else [], ["goals before and after half-time"])
    out["problems"] = [f"{m['fixture']['home_team']}: the draws have not settled" for _, d, _ in w.dossiers() for m in d["matches"] if (m.get("courses") or {}).get("converged") is False]
    return out


# ------------------------------------------------------------------ 09, 12 to 16

def mathematical_modelling(w):
    found = []
    for _, d, _ in w.dossiers():
        for m in d["matches"]:
            for name, x in (m.get("score_models") or {}).items():
                if isinstance(x, dict) and "top" in x:
                    found.append(f"{m['fixture']['home_team']}: {name}: likeliest {x['top'][0][0]} ({x['top'][0][1]:.0%}), {x['distance_from_the_grid_in_use']:.1%} of the chance lies elsewhere than in the grid in use")
    rows, waiting = R.register(w.root, w.scores, w.s)
    got = R.candidate(w.root, rows, w.s, w.now)
    return result(f"{len(found)} score models compared. Shares: {got['state']}, {got['matches']} sealed matches with a result", findings=found, missing=[f"{got['needed'] - got['matches']} more finished matches before the shares are fitted again"] if got["state"] == "waiting" else [], sources=["V66's goal rates", "V68's own sealed forecasts"],
                  advice=["read the new candidate in data/v68/candidates"] if got["state"] == "candidate" else [], evidence={"candidate": got, "waiting_for_results": waiting}, matches=len(rows))


def exact_five(w):
    found, evidence = [], {}
    for day, rec, locked in w.current():
        rule, alt = rec["line_rule"], rec["alternative_five"]
        found.append(f"{day}: {'locked' if locked else 'provisional'} five {rec['coverage']:.2%}, the five likeliest {rule['five_likeliest_coverage']:.2%}")
        if rec["fifth_line"]:
            x = rec["fifth_line"]
            swaps = ", ".join(f"{' and '.join(y['in']['line'])} instead of {' and '.join(y['out']['line'])}" for y in x["swaps"])
            found.append(f"{day}: {swaps}. That costs {x['coverage_before'] - x['coverage_after']:.2%} and removes {len(x['risk_removed'])} shared {'requirement' if len(x['risk_removed']) == 1 else 'requirements'}")
        if alt["different"]:
            found.append(f"{day}: the alternative five would have {alt['coverage']:.2%}")
        grids = [m["grid"] for m in rec["matches"]]
        evidence[day] = {"all_pairs": M.every(*grids), "five_different": len({tuple(x) for x in rec["lines"]}) == 5, "ranks": [M.rank_of(*grids, x) for x in rec["lines"]]}
    return result(f"{len(evidence)} open pairs, all 10,000 score pairs ranked" if evidence else NOTHING, findings=found, sources=["the combined grids of both matches"], matches=2*len(evidence), evidence=evidence, problems=[f"{d}: not five different lines" for d, x in evidence.items() if not x["five_different"]])


def _risk(letter):
    def run(w):
        found, evidence = [], {}
        for day, rec, _ in w.current():
            some = [x for x in rec["weaknesses"] if x["match"] == letter]
            found += [f"{day}: {x['text']}. That fails with {x['ends_all']:.0%}" if not x["kind"].endswith("not covered") else f"{day}: {x['text']}, which has {x['ends_all']:.0%}" for x in some]
            evidence[day] = max((x["ends_all"] for x in some if S.shared_risk(rec, x)), default=0.)
        return result(f"largest shared risk of match {letter}: {max(evidence.values()):.0%}" if evidence else NOTHING, findings=found, sources=["the five lines and the combined grid"], matches=len(evidence), evidence={"largest_shared_risk": evidence})
    return run


def contrarian(w):
    found = []
    for day, rec, _ in w.current():
        found.append(f"{day}: all five lines miss with {rec['miss']:.0%}. That is the likeliest outcome")
        for m, i in zip(rec["matches"], (0, 1)):
            name, seen = S.named(m["fixture"]), {x[i] for x in rec["lines"]}
            near = [(s, p) for s, p in m["comparison"]["engines"]["V68"]["top"] if s not in seen][:2]
            found.append(f"{name}: not on a line: " + ", ".join(f"{s} ({p:.0%})" for s, p in near))
            far = max(m["comparison"]["distance"].values(), default=0.)
            if far > .15:
                found.append(f"{name}: two engines put {far:.0%} of the chance on different scores")
        for fid, some in ai.answers(w.root, day).items():
            for name, a in some.items():
                found += [f"{ai.NAMES[name]} on {a['match']}: {x}" for x in a["answer"]["reasons_against"][:2]]
    return result(f"{len(found)} arguments against" if found else NOTHING, findings=found, sources=["the grids", "the outside AI answers"], matches=2*len(w.current()))


def model_consensus(w):
    found, missing, evidence = [], [], {}
    for day, rec, locked in w.current():
        c = rec["consensus"]
        evidence[day] = {"level": c["classification"]["level"], "same_pair": c["same_pair"]["count"], "shared_lines": c["shared_lines"]["all_three"], "locked": locked}
        found += [f"{day}: {c['classification']['name']}. {c['classification']['why']}", f"{day}: {c['same_pair']['count']} of 3 engines chose this pair, {c['shared_lines']['all_three']} lines are shared by all three, {c['high_confidence']['count']} engines are in their own top tenth"]
        missing += [f"{day}: {k}: {why}" for k, why in c["not_answered"].items()]
        if c["high_confidence"]["known"] < 3:
            missing.append(f"{day}: insufficient history for a confidence percentile: {len(S.history(w.root, day, 'V67'))} of {N.LEAST_HISTORY} earlier days")
    return result("; ".join(f"{d}: {x['level']}" for d, x in evidence.items()) or NOTHING, findings=found, missing=missing, sources=["the three sealed answers in data/v68/engines"], matches=2*len(evidence), evidence=evidence)


# ------------------------------------------------------------------ 17, 18 and 26: the only three that ask an AI model

def _timed(root, agent):
    at = ((C.read(report_path(root, agent)) or {}).get("evidence") or {}).get("timed")
    return at and C.utc(at)


def timed(root, now):
    """The next lock, later moment or price look before a lock, the named pairs' included. A new look at an open day is none: it can wait."""
    found = [_timed(root, "pair-selection"), _timed(root, "named-pairs")]
    try:
        found.append(collector.next_sweep(root, now))
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return min(filter(None, found), default=None)


def _outside(w, names):
    """Ask about a locked pair, or about a provisional one in the last three hours before its lock. Nothing earlier costs money."""
    env = {k: v for k, v in w.env.items() if not any(k.startswith(p + "_") for n, p in ai.SERVICES.items() if n not in names)}
    state, asked, near = None, 0, timed(w.root, w.now)
    free = near is None or near - w.now > C.timedelta(seconds=U.QUIET)          # an answer may take three minutes: a lock never waits for one
    some = w.researched()
    for day, d, locked in some:
        lock = S.opens(w.root, day, w.now)[0]
        if free and (locked or lock - w.now < C.timedelta(hours=3)):
            before = C.read(ai.state_path(w.root)) or {}
            state = ai.run(w.root, day, d["matches"], env, w.clock, w.post, seconds=420. if near is None else min(420., (near - w.now).total_seconds() - 180.))
            asked += state["asked"]
            keep = {**(before.get("services") or {}), **{k: v for k, v in state["services"].items() if k in names}}       # the other worker's rows stay as they were
            C.write(ai.state_path(w.root), {**{k: v for k, v in state.items() if k != "asked"}, "services": keep})
    rows = {k: v for k, v in ((C.read(ai.state_path(w.root)) or {}).get("services") or {}).items() if k in names}
    conf = ai.configured(w.env)
    for k in names:
        if ai.disabled(w.env):
            rows[k] = {**rows.get(k, {}), "state": "switched off"}
        else:
            rows.setdefault(k, {"state": "not configured", "missing": conf[k]} if isinstance(conf[k], list) else {"state": "waiting for a pair"})
    found = [f"{ai.NAMES[n]} on {a['match']}: likely {', '.join(a['answer']['likely_scores'][:3])}. {a['answer']['how_the_favourite_could_fail']}" for day in dict.fromkeys(d for d, _, _ in some) for x in ai.answers(w.root, day).values() for n, a in x.items() if n in names]
    dollars = sum(a["dollars"] for day in dict.fromkeys(d for d, _, _ in some) for x in ai.answers(w.root, day).values() for n, a in x.items() if n in names)
    return result("; ".join(f"{ai.NAMES[k]}: {v['state']}" for k, v in rows.items()), findings=found, missing=[f"{ai.NAMES[k]}: {v['state']}" + (f" ({', '.join(v['missing'])})" if v.get("missing") else "") for k, v in rows.items() if v["state"] not in ("answered", "waiting for a pair")],
                  sources=["the research file of the pair", "Claude's own web search"] if "claude" in names else ["the research file of the pair"], matches=len(found), evidence={"services": rows, "weight_in_the_forecast": 0}, requests=asked, dollars=round(dollars, 4))


NO_CREDIT = "The key works, but its Console organisation has no credit. The monthly API credit of a Claude Max plan arrives only after that organisation is linked to the plan: claude.ai, Settings, Billing, API credits"


def claude_research(w):
    out = _outside(w, ("claude",))
    if ((out["evidence"]["services"].get("claude") or {}).get("state")) == "billing problem":
        out["recommendations"] = [NO_CREDIT]
    return out


def _many(n, what):
    return f"{n} {what}{'s'*(n != 1)}"


def claude_helper(w):
    """What API-Football does not have yet, looked up on the web. Unofficial, with a record of its own."""
    days = w.days()
    got = U.step(w.root, w.clock, w.env, w.post, w.request, days, timed(w.root, w.now), w.s, lambda: w.scores)
    r, found = got["record"], []
    for day in days:
        for path in sorted((U.H.folder(w.root)/"asks"/day).glob("*.json")):
            a = C.read(path) or {}
            x = a.get("found") or {}
            found.append(f"{a.get('match')}: " + (f"line-ups {x['state']}" if a.get("kind") == "line-ups" else f"{_many(len(x.get('lists') or ()), 'different price list')} on {_many(len(x.get('sites') or ()), 'site')}" if a.get("kind") == "prices" else ", ".join(f"{n['name']} {'out' if n['sure'] else 'doubtful'} ({n['why']}, {_many(len(n['sites']), 'site')})" for n in x.get("absent") or ()) or "no absence found, so who is out is not known"))
        pick = C.read(U.pick_path(w.root, day)) or {}
        if pick.get("state") == "made":
            found.append(f"{day}: unofficial pick {' and '.join(S.named(f) for f in pick['fixtures'])}, five lines {pick['coverage']:.1%}, {pick['web_matches_in_the_pair']} of its matches with web prices")
    return result(f"Claude: {got['service']}. {'; '.join(got['words']) or 'nothing is due'}. {r['prices']['compared']} of {U.NEEDED} price comparisons, unofficial", findings=found, missing=[] if got["service"] == "ready" else [f"Claude: {got['service']}"], sources=["web pages that Claude opened, each named in its answer", "API-Football for the comparison"], problems=got["faults"],
                  matches=len(found), evidence={k: got[k] for k in ("service", "words", "spent_today", "record", "last_option")}, after=U.next_look(w.root, w.now, days), requests=got["requests"], dollars=round(got["dollars"], 5), advice=[NO_CREDIT] if got["service"] == "billing problem" else ["the owner can now judge whether Claude may be a backup for prices"] if r["prices"]["ready_for_the_owner"] else [])


def outside_ai(w):
    return _outside(w, tuple(k for k in ai.SERVICES if k != "claude"))


# ------------------------------------------------------------------ 19 to 21, 24, 25, 22

STUDY = Path(__file__).resolve().parent/"research"/"v68"/"results.json"


def backtesting(w):
    r = C.read(STUDY)
    if not r:
        return result("no replay is stored", missing=["research/v68/results.json"])
    e, d = r["engines"], r["best_pairs"]["V68"]
    return result(f"replay of {r['matches']} finished matches, {r['from']} to {r['to']}", findings=[f"V68 against V65: {e['V68']['gain_on_v65']['mean']:+.4f} a match ({e['V68']['gain_on_v65']['low']:+.4f} to {e['V68']['gain_on_v65']['high']:+.4f})", f"best pair of a day: {d['the_days_pair']['hits']} of {d['the_days_pair']['doubles']}, expected {d['the_days_pair']['expected']}",
                  f"day's best pair from 14 matches says {r['pool_size']['14']['stated']:.1%}, from 48 matches {r['pool_size']['48']['stated']:.1%}"], sources=["research/v68/results.json"], matches=r["matches"], evidence={"made": r["made"], "kind": r["kind"]}, advice=["run research/v68/engines_study.py again"] if w.now - C.utc(r["made"]) > C.timedelta(days=21) else [])


def accuracy(w):
    b = R.board(w.root, w.now, w.s, w.scores)
    b["outside_ai"] = ai.record(w.root, w.scores)
    b["named_by_others"] = L.table(w.root, w.scores)
    path = C.folder(w.root)/"scoreboard.json"
    old = C.read(path) or {}
    if {k: v for k, v in old.items() if k != "at"} != C.json.loads(C.encode({k: v for k, v in b.items() if k != "at"})):
        C.write(path, b)
    m = b["main"]
    return result(f"{m['won']} of {m['settled']} finished doubles won, {m['expected']:.2f} expected. {b['matches']['matches']} matches compared", findings=[f"{k}: {x['won']} of {x['settled']}" for k, x in b["tracks"].items() if x["settled"]], missing=[f"{b['matches_waiting']} compared matches have no verified result yet"]*bool(b["matches_waiting"]), sources=["V68's sealed forecasts", "verified 90-minute results"], matches=b["matches"]["matches"], evidence={"promotion": b["promotion"], "days": b["days"]})


def _leans(lines, zero):
    """Plain reading of the balanced rule: does one result, or one team without a goal, stand behind all lines of a match?"""
    for i in (0, 1):
        goals = [tuple(map(int, x[i].split("-"))) for x in lines]
        if all(h > a for h, a in goals) or all(h == a for h, a in goals) or all(h < a for h, a in goals) or zero and (not any(h for h, _ in goals) or not any(a for _, a in goals)):
            return True
    return False


def _balance(rec, order, edge):
    """Does the issued five follow the balanced rule, and is there no likelier one? Every set is tried, without ``balanced_five``."""
    rule, out = rec["line_rule"], []
    first, later = order[:5], [r for r in order[rule["from_ranks"][0] - 1:rule["from_ranks"][1]] if -r[0] > edge]
    least, best = max(-rule["keep"]*math.fsum(r[0] for r in first), rule.get("floor", C.LEAST))*(1 - 1e-9), {}
    for step, zero in (("both teams", True), ("result only", False)):
        found = 0.
        for n in range(rule["replaces_at_most"] + 1):
            for kept in combinations(first, 5 - n):
                for new in combinations(later, n):
                    total = -math.fsum(r[0] for r in (*kept, *new))
                    if total > max(found, least) and not _leans([r[1:] for r in (*kept, *new)], zero):
                        found = total
        best[step] = found
    lines, said = [tuple(x) for x in rec["lines"]], rule["step"]
    right = "both teams" if best["both teams"] else "result only" if best["result only"] else "rule B"
    if said != right:
        out.append(f"the rule's step should be '{right}'")
    if said == "rule B":
        return out
    fresh = [x for x in lines if x not in {r[1:] for r in first}]
    if len(fresh) > rule["replaces_at_most"]:
        out.append("more than two of the five likeliest were replaced")
    if any(x not in {r[1:] for r in later} for x in fresh):
        out.append("a new line is not among the pairs ranked 6 to 40")
    if _leans(lines, said == "both teams"):
        out.append("in one match all lines need one result or leave one team without a goal")
    if rec["coverage"] < best.get(said, 0.) - 1e-7:
        out.append("there is a likelier five that follows the rule")
    return out


def again(rec):
    """[] when a forecast follows from what it stores. Written without ``v68_math``: plain numbers, all 10,000 pairs, one by one."""
    out, grids = [], []
    if C.digest({k: v for k, v in rec.items() if k != "sha256"}) != rec.get("sha256"):
        return ["the seal is broken"]
    used = rec["weights"]["used"] if "weights" in rec else None
    for m in rec["matches"]:
        q = [[float(x) for x in row] for row in m["grid"]]
        total = math.fsum(x for row in q for x in row)
        if len(q) != 11 or any(len(r) != 11 for r in q) or abs(total - 1) > 1e-6 or min(x for r in q for x in r) < 0:
            out.append("a grid is not a distribution")
        if used:
            there = {k: g for k, g in m["engines"].items() if g is not None}
            share, size = math.fsum(used[k] for k in there), {k: math.fsum(x for r in g for x in r) for k, g in there.items()}
            if max(abs(math.fsum(used[k]/share*g[h][a]/size[k] for k, g in there.items()) - q[h][a]/total) for h in range(11) for a in range(11)) > 1e-7:
                out.append(f"{m['fixture']['home_team']}: the three engines do not give the combined grid")
        grids.append([[x/total for x in r] for r in q])
    order = sorted(((-grids[0][a][b]*grids[1][c][d], f"{a}-{b}", f"{c}-{d}") for a in range(10) for b in range(10) for c in range(10) for d in range(10)))
    first = [[x, y] for _, x, y in order[:5]]
    if first != rec["line_rule"]["five_likeliest"]:
        out.append("the five likeliest pairs differ")
    chance = {(x, y): -p for p, x, y in order}
    edge = max(max(max(g[10]), max(r[10] for r in g))*max(max(r) for r in o) for g, o in (grids, grids[::-1]))
    fifth, old, rule = min(chance[tuple(x)] for x in rec["lines"]), -order[4][0], rec["line_rule"]
    if len({tuple(x) for x in rec["lines"]}) != 5:
        out.append("not five different lines")
    if rule["strategy"] == "J":
        out += _balance(rec, order, edge)
    if rule["strategy"] == "B" or rule["strategy"] == "J" and rule["step"] == "rule B":
        if rec["lines"][:4] != first[:4]:
            out.append("the first four lines differ")
        if rec["lines"][4] != first[4] and fifth < (rule["keep"] if rule["strategy"] == "B" else rule["keep_of_the_others"])*old*(1 - 1e-9):
            out.append("line five gives up more than its rule allows")
    if abs(math.fsum(chance[tuple(x)] for x in rec["lines"]) - rec["coverage"]) > 1e-7 or abs(1 - rec["coverage"] - rec["miss"]) > 1e-8:
        out.append("the stated chance differs")
    if fifth <= edge:
        out.append("ten or more goals could outrank line five")
    cutoff, first_ = C.utc(rec["cutoff"]), min(C.utc(f["kickoff_utc"]) for f in rec["fixtures"])
    if not cutoff <= C.utc(rec["issued"]) < first_ or any(max(C.utc(m["newest_receipt"]), C.utc(m["newest_update"])) > cutoff for m in rec["matches"]):
        out.append("a time is out of order")
    return out


def independent_auditor(w):
    faults, n = [], 0
    for day, track, rec in R.forecasts(w.root)[-60:]:
        n += 1
        faults += [f"{day} {track}: {x}" for x in again(rec)]
        if track == C.MAIN:
            for k in C.ENGINES:
                own = C.read(C.path_of(w.root, "engines", day, f"{C.MAIN}-{k}")) or {}
                if own.get("sha256") != rec["engines"][k]["sealed"] or not C.intact(own):
                    faults.append(f"{day}: the sealed answer of {k} is not the one that was combined")
    for day, name, rec in L.forecasts(w.root)[-40:]:
        if not L.made(rec):
            continue
        some = [(name, rec, name)] + [(f"{name} {x['track']}", x, f"{name}-{x['track']}") for x in L.moments(w.root, day, name, rec)]
        for words, x, files in some:
            n += 1
            faults += [f"{day} {words}: {y}" for y in again(x)]
            for k in C.ENGINES:
                own = C.read(C.path_of(w.root, "engines", day, f"{files}-{k}")) or {}
                if own.get("sha256") != x["engines"][k]["sealed"] or not C.intact(own):
                    faults.append(f"{day} {words}: the sealed answer of {k} is not the one that was combined")
    return result(f"{n} forecasts worked out again, {len(faults)} faults", findings=faults or [f"{n} of {n} forecasts follow from what they store"]*bool(n), sources=["data/v68/decisions", "data/v68/stages", "data/v68/pairs", "data/v68/engines"], matches=2*n, problems=faults, evidence={"checked": n})


def continuous_research(w):
    b = C.read(C.folder(w.root)/"scoreboard.json") or {}
    ask, m = [], (b.get("matches") or {})
    if m.get("matches", 0) >= 400:
        for k, x in m["arms"].items():
            g = x["gain_of_V68"]
            if k != "V68" and g and g.get("high") is not None and g["high"] < 0:
                ask.append(f"{k} alone was ahead of V68 by {-g['mean']:.4f} a match on {m['matches']} matches: test a larger share on later days")
    for k, x in (b.get("strategies") or {}).items():
        if x["pairs"] >= 60 and x["gained"] - x["lost"] >= 4:
            ask.append(f"{k} gained {x['gained']} and lost {x['lost']} of {x['pairs']}: test it on later days")
    need = 400 - m.get("matches", 0)
    return result(f"{len(ask)} questions from the record" if ask else "no question yet: the record is too short", findings=ask, missing=[f"{need} more finished matches before a difference is worth a question"] if need > 0 else [], sources=["data/v68/scoreboard.json"], advice=ask, matches=m.get("matches", 0), evidence={"rule": "a question becomes a change only after a test on later days, an independent check and a reviewed release"})


def data_integrity(w):
    base, faults, n = C.folder(w.root), [], 0
    for kind in ("decisions", "slates", "skips", "named"):
        for path in (base/kind).glob("????-??-??.json"):
            n += 1
            rec = C.read(path)
            if not C.intact(rec) or rec.get("day") != path.stem:
                faults.append(f"{kind}/{path.name} was changed after it was saved")
    for path in (base/"stages").glob("????-??-??/T-*.json"):
        n += 1
        rec = C.read(path)
        if not C.intact(rec) or rec.get("day") != path.parent.name or rec.get("track") != path.stem:
            faults.append(f"stages/{path.parent.name}/{path.name} was changed after it was saved")
    both = {p.stem for p in (base/"decisions").glob("*.json")} & {p.stem for p in (base/"skips").glob("*.json")}
    faults += [f"{d} has a forecast and a note that it has none" for d in sorted(both)]
    seen = {}
    for day, track, rec, valid in R.checked_forecasts(w.root):
        if not valid:
            faults.append(f"{day} {track} fails its own check")
            continue
        if R.result_path(w.root, day, track).exists() and not R.saved_grade(w.root, rec).get("forecast"):
            faults.append(f"{day} {track} has an inconsistent or unrelated grade")
        for f in rec["fixtures"] if track == C.MAIN else ():
            if f["fixture_id"] in seen and seen[f["fixture_id"]] != day:
                faults.append(f"{S.named(f)} stands in the forecasts of {seen[f['fixture_id']]} and {day}")
            seen[f["fixture_id"]] = day
    faults += U.faults(w.root)
    more, wrong = L.faults(w.root)
    n, faults = n + more, faults + wrong
    copy = database.check(w.root, w.now, w.env, w.get)
    return result(f"{n} records checked, {len(faults)} faults" + (f". Database copy: {copy['state']}" if copy else ""), findings=faults or ["every seal, day, identity and time is in order"], sources=["data/v68", *(["the database's own counts"] if copy else [])], problems=faults, evidence={"records": n, "database": copy},
                  missing=[f"database copy: {copy['why']}"] if copy and copy["why"] else [] if copy else ["the database copy was not asked"])


def system_health(w):
    base, faults = C.folder(w.root), []
    others = {k: C.read(report_path(w.root, k)) or {} for k in AGENTS if k != "system-health"}
    state = {k: liveness(r, w.now) for k, r in others.items()}
    faults += [f"{AGENTS[k][1]}: {s}" for k, s in state.items() if s in ("failed", "stale", "disconnected") and others[k]]
    sent = notify.run(w.root, w.now, w.env, w.post)
    used = C.read(base/"usage"/f"{w.now.date().isoformat()}.json") or {}
    newest = max((at for at, _, _ in S.S67.feeds(w.root, w.now)), default=None)
    size = sum(p.stat().st_size for p in base.rglob("*") if p.is_file())
    if size > 400_000_000:
        faults.append("data/v68 is larger than 400 MB")
    return result(f"{sum(s in ('running', 'successful') for s in state.values())} of {len(state)} workers alive. Messages: {sent['mode']}, {sent['new_messages']} new. {used.get('sent', 0)} of {collector.PER_DAY} own requests used", findings=[f"Telegram: {sent['mode']}"], problems=faults + [f"Telegram: {x}" for x in sent["faults"]], sources=["the workers' own reports"], missing=["no Telegram place is named: messages stay a dry run"] if sent["mode"] != "send" else [],
                  evidence={"workers": state, "telegram": sent, "bytes": size, "requests": used, "newest_fixture_list": newest and newest.isoformat(), "code": S.CODE, "revision": w.env.get("GITHUB_SHA"), "rollback": "repository variable V68_ENGINE=off, or data/v68/switch.json to off"})


JOBS = {"data-collection": data_collection, "named-pairs": named_pairs, "pair-selection": pair_selection, "result-settlement": result_settlement, "team-performance": team_performance, "opponent-analysis": opponent_analysis, "player-intelligence": player_intelligence, "injuries-and-lineups": injuries_and_lineups, "tactical-analysis": tactical_analysis,
        "expected-goals": expected_goals, "bookmaker-intelligence": bookmaker_intelligence, "mathematical-modelling": mathematical_modelling, "match-simulation": match_simulation, "exact-five": exact_five, "match-a-risk": _risk("A"), "match-b-risk": _risk("B"), "contrarian": contrarian, "model-consensus": model_consensus, "claude-research": claude_research,
        "outside-ai": outside_ai, "backtesting": backtesting, "accuracy": accuracy, "independent-auditor": independent_auditor, "claude-helper": claude_helper, "continuous-research": continuous_research, "data-integrity": data_integrity, "system-health": system_health}


# ------------------------------------------------------------------ running them

def report_path(root, agent):
    if agent not in AGENTS:
        raise ValueError("unknown worker")
    return C.folder(root)/"agents"/f"{agent}.json"


def due(root, agent, now):
    """May this worker run now? By its own interval, or after a failure by its own waiting time."""
    rec, every = C.read(report_path(root, agent)) or {}, AGENTS[agent][3]
    try:
        if rec.get("retry_at"):
            return now >= C.utc(rec["retry_at"])
        return not rec.get("finished") or now - C.utc(rec["finished"]) >= C.timedelta(minutes=every) - C.timedelta(seconds=30)
    except C.BAD:
        return True


def run_agent(w, agent):
    """One worker's run. Its report says what happened, also when it broke off. Returns (report, moment of its next step)."""
    number, name, kind, every, duty, influence = AGENTS[agent]
    path, started = report_path(w.root, agent), C.utc(w.clock())
    old = C.read(path) or {}
    rec = {"agent": agent, "number": number, "name": name, "kind": kind, "duty": duty, "influence": influence, "every_minutes": every, "version": C.VERSION, "revision": w.env.get("GITHUB_SHA"), "started": started.isoformat(), "runs": old.get("runs", 0) + 1}
    after = None
    try:
        got = JOBS[agent](w)
        after = got.pop("next")
        rec.update(got, status="successful", failures=0, error=None, retry_at=None)
    except Exception as exc:  # noqa: BLE001  written down, and tried again by this worker alone
        n = old.get("failures", 0) + 1
        rec.update({k: old.get(k) for k in ("summary", "findings", "sources", "matches", "recommendations", "evidence")}, status="failed", missing=["this run broke off: what it had to do was not done"], problems=[], requests=0, dollars=0., failures=n, error=f"{type(exc).__name__}: {exc}"[:300],
                   retry_at=(started + C.timedelta(minutes=BACKOFF[min(n, len(BACKOFF)) - 1])).isoformat())
    done = C.utc(w.clock())
    rec.update(finished=done.isoformat(), seconds=round((done - started).total_seconds(), 1), last_success=done.isoformat() if rec["status"] == "successful" else old.get("last_success"), next_run=rec["retry_at"] or (after or done + C.timedelta(minutes=max(every, 4))).isoformat())
    C.write(path, rec)
    return rec, after


def liveness(rec, now):
    """What may be said about a worker, from its own report alone."""
    if not rec or not rec.get("finished"):
        return "not started"
    age = (C.utc(now) - C.utc(rec["finished"])).total_seconds()/60
    if age > max(GONE_AFTER, 3*rec.get("every_minutes", 0)):
        return "disconnected"
    if rec["status"] == "failed":
        return "failed"
    return "stale" if age > max(STALE_AFTER, 2*rec.get("every_minutes", 0)) else "running" if age <= 20 else "successful"


__all__ = ["AGENTS", "JOBS", "Work", "again", "due", "liveness", "report_path", "run_agent"]
