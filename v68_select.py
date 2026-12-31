"""Which two matches and which five lines. Only the worker ``pairs`` calls the functions that write a decision.

* **Every match counts.** All senior matches of the raw fixture list are given to all three engines at one cutoff. No
  shortlist. Each match has its answers or the reason why it has none, and every pair of four different teams is compared.
* **Sealed first.** The three answers are on disk with their own seals before this module reads and combines them.
* **The pair** is the one with the highest chance of five lines, and nothing else. V65 and V67 take something off for a missing
  injury list, older prices or disagreement. On 3,372 finished matches forecasts with less of these came in as often as they
  said (``research/v68``), so V68 takes nothing off. A discounted value is kept beside it for comparison and is no chance.
* **What a match must have**: V67's answer (three fresh price lists, eight earlier matches of each team) and one more engine.
* **When.** At midnight Sydney of the match day, V65's own time. A pair with a kickoff before 1 am locks an hour before it.
* **Once.** A decision is written once. Later moments are separate tracks in ``stages`` and never touch it.
* No pair that passes: the day has none, with the reasons. Nothing is made up to fill it.
"""
from itertools import combinations
import os

import numpy as np

import claude_first
import v67_market as K
import v67_select as S67
import v68_config as C
import v68_consensus as N
import v68_engines as E
import v68_math as M
from v68_view import View

VERSION = "v68-select-1"
CODE = C.code_mark()
KEEP = ("fixture_id", "kickoff_utc", "home_team_id", "away_team_id", "home_team", "away_team", "league_id", "league", "country")
RULE = "highest chance of five lines among all pairs, nothing taken off"
WHY_NOT = "every engine's refusal stands beside the match"
AGAIN = C.timedelta(minutes=10)              # a day without a pair at midnight is tried again
UNTIL = C.timedelta(hours=4)                 # after midnight. Then the day has no pick
CLAUDE_AGAIN = C.timedelta(minutes=4)        # a pair that waits for Claude's check (``claude_first``) is worked out again after this
WIDE = 300                                   # pairs that are compared under the other rules as well


def about_code(s):
    return {"version": C.VERSION, "code": CODE, "revision": os.environ.get("GITHUB_SHA"), "weights_sha256": s["sha256"]}


def named(f):
    return f"{f['home_team']} v {f['away_team']}"


def shared_risk(rec, warning):
    """An uncovered result ends all five. A score repeated on just four leaves a fifth."""
    side = "AB".index(warning["match"])
    return warning["kind"] != "one score on four or more lines" or len({pair[side] for pair in rec["lines"]}) == 1


def fixture(f):
    w = S67.wide(f)
    return {k: w.get(k) for k in KEEP}


# ------------------------------------------------------------------ the slate

def rows_of(matches, recs, s):
    """([{fixture, engines, grid, shares, ...}], [each match without a forecast and why]). ``recs``: the sealed answers."""
    rows, out = [], []
    for f in matches:
        fid = str(f["id"])
        got = {k: r["answers"].get(fid) for k, r in recs.items()}
        why = {k: recs[k]["refused"].get(fid) or "no answer" for k in recs if got[k] is None}
        there = [k for k in got if got[k] is not None]
        if got["V67"] is None or len(there) < 2:
            out.append({**fixture(f), "why": "V67: " + why["V67"] if got["V67"] is None else "only V67 has an answer", "engines": {k: "answered" if got[k] else why[k] for k in recs}})
            continue
        grids = {k: x and x["grid"] for k, x in got.items()}
        rows.append({"fixture": fixture(f), "engines": got, "why_not": why, "shares": M.shares(grids, s["weights"]), "grid": M.pool(grids, s["weights"]).round(10)})
    return rows, out


def quality(row):
    """What stood behind one match, counted and without weight."""
    a, b = row["engines"]["V67"], row["engines"]["V65"] or {}
    known = {"three fresh price lists": len(a["bookmakers"]) >= C.MIN_BOOKS, "five bookmakers": len(a["bookmakers"]) >= 5, "20 earlier matches of both teams": min(a["matches_known"]) >= 20,
             "absence list": bool(a["absences_known"]), "confirmed line-ups": bool(a["lineup"]), "V64 inside V65": bool((b.get("parts") or {}).get("V64"))}
    return {"known": [k for k, ok in known.items() if ok], "missing": [k for k, ok in known.items() if not ok], "bookmakers": len(a["bookmakers"]), "price_age_minutes": a["price_age_minutes"], "matches_known": a["matches_known"]}


MANDATORY = ("three fresh price lists", "20 earlier matches of both teams", "absence list")      # for exceptional alignment


def card(row):
    """One line of the day's candidate table."""
    q, q3 = M.grid(row["grid"]), quality(row)
    top = np.sort(np.where(M.EXACT, q, 0).ravel())[-5:].sum()
    grids = [x["grid"] for x in row["engines"].values() if x]
    return {**row["fixture"], "engines": {k: "answered" if x else row["why_not"][k] for k, x in row["engines"].items()}, "bookmakers": q3["bookmakers"], "price_age_minutes": q3["price_age_minutes"], "matches_known": q3["matches_known"], "absence_list": "absence list" in q3["known"],
            "lineup": "confirmed line-ups" in q3["known"], "largest_disagreement": round(max((M.X.X.moved(a, b) for a, b in combinations(grids, 2)), default=0.), 4), "five_scores": round(float(top), 5), "likeliest": M.X.view(q)["top"][0], "discount_of_V67": row["engines"]["V67"]["reliability"], "in_V65s_own_list": bool((row["engines"]["V65"] or {}).get("in_its_own_list"))}


# ------------------------------------------------------------------ the pair

def teams(row):
    return row["fixture"]["home_team_id"], row["fixture"]["away_team_id"]


def ordered(a, b):
    return sorted((a, b), key=lambda r: (r["fixture"]["kickoff_utc"], int(r["fixture"]["fixture_id"])))


def keep_of(s, strategy):
    """What a way to write the lines must keep: the issued one has its own limit, the older ones share theirs."""
    own = s["lines"]
    return own["keep"] if strategy == own["strategy"] else own.get("keep_of_the_others", M.OLD_KEEP)


def lines_for(a, b, s, strategy=None, floor=None):
    """The five lines of the setting's strategy with everything the strategies may read."""
    floor = C.LEAST if floor is None else floor
    strategy = strategy or s["lines"]["strategy"]
    return M.write(a["grid"], b["grid"], strategy, keep=keep_of(s, strategy), floor=floor, **inputs(a, b))


def beside(a, b, s, rows, floor=None):
    """The older ways on the same pair, each with its own record. Never the pick."""
    out = {}
    for k in s["lines"].get("beside", ()):
        other = lines_for(a, b, s, k, floor)
        out[k] = {"lines": M.D.text(other), "coverage": round(sum(r[0] for r in other), 9), "rule": M.STRATEGIES[k], "different": {r[1:] for r in other} != {r[1:] for r in rows}, "is_the_pick": False}
    second = M.ranked(a["grid"], b["grid"], 10)[5:]
    out["6 to 10"] = {"lines": M.D.text(second), "coverage": round(sum(r[0] for r in second), 9), "rule": "the second five: the pairs ranked 6 to 10", "different": True, "is_the_pick": False}
    return out


def inputs(a, b):
    views = [(a["engines"][k]["grid"], b["engines"][k]["grid"]) for k in C.ENGINES if a["engines"][k] and b["engines"][k]]
    prices = tuple(((r["engines"]["V65"] or {}).get("parts") or {}).get("exact-score prices") for r in (a, b))
    return {"views": views, "prices": prices if all(prices) else None, "football": tuple(r["engines"]["V67"]["parts"]["football"] for r in (a, b))}


def engine_five(a, b, name):
    """An engine's own five likeliest lines for two matches, or None."""
    if not (a["engines"][name] and b["engines"][name]):
        return None
    return M.write(a["engines"][name]["grid"], b["engines"][name]["grid"])


def pairs_of(rows):
    """(every eligible pair best first as (coverage, i, j), pairs compared)."""
    found, compared = M.best_pairs([r["grid"] for r in rows], [teams(r) for r in rows])
    return [(c, i, j) for _, c, i, j in found], compared


def under_each_rule(rows, pairs):
    """{rule: its favourite pair}: what other ways of choosing would have taken. Research, never the pick."""
    table = []
    for c, i, j in pairs[:WIDE]:
        a, b = rows[i], rows[j]
        five = M.write(a["grid"], b["grid"])
        want = {r[1:] for r in five}
        own = {k: engine_five(a, b, k) for k in C.ENGINES}
        said = [M.coverage(a["engines"][k]["grid"], b["engines"][k]["grid"], M.D.text(five)) for k in C.ENGINES if own[k]]
        shared = len(set.intersection(*({r[1:] for r in x} for x in own.values()))) if all(own.values()) else -1
        table.append({"i": i, "j": j, "coverage": c, "discounted": c*a["engines"]["V67"]["reliability"]*b["engines"]["V67"]["reliability"], "shared": shared, "lowest": min(said), "spread": max(said) - min(said), "kept": len(want)})
    rules = {"highest chance (in use)": lambda t: t["coverage"], "chance times V67's discounts": lambda t: t["discounted"], "most lines shared by all three engines, then chance": lambda t: (t["shared"], t["coverage"]), "highest chance that every engine still sees": lambda t: t["lowest"],
             "smallest difference between the engines among the 20 best": lambda t: -t["spread"] if t["coverage"] >= table[min(19, len(table) - 1)]["coverage"] else -9.}
    out = {}
    for name, key in rules.items():
        t = max(table, key=key)
        out[name] = {"matches": [named(rows[k]["fixture"]) for k in (t["i"], t["j"])], "pair": sorted((rows[t["i"]]["fixture"]["fixture_id"], rows[t["j"]]["fixture"]["fixture_id"]), key=int), "coverage": round(t["coverage"], 6), "lowest_engine": round(t["lowest"], 6), "shared_lines": max(t["shared"], 0)}
    return out


def alternatives(rows, pairs, most=8):
    """The next best pairs and why each stood behind the chosen one."""
    out, first = [], pairs[0]
    chosen = {first[1], first[2]}
    for c, i, j in pairs[1:]:
        if len(out) == most:
            break
        if len({i, j} & chosen) and sum(len(set(x["ids"]) & chosen) for x in out) >= 4:
            continue                             # not only variations of one match
        why = f"its five lines have {c:.2%}, the chosen pair has {first[0]:.2%}"
        out.append({"ids": [i, j], "matches": [named(rows[k]["fixture"]) for k in (i, j)], "kickoffs": [rows[k]["fixture"]["kickoff_utc"] for k in (i, j)], "leagues": [rows[k]["fixture"]["league"] for k in (i, j)], "coverage": round(c, 6), "why_not": why})
    return [{k: v for k, v in x.items() if k != "ids"} for x in out]


# ------------------------------------------------------------------ agreement

def history(root, day, name):
    """An engine's chance of its own best five on every earlier V68 day: what its confidence is compared with."""
    out = []
    for path in sorted((C.folder(root)/"decisions").glob("????-??-??.json")):
        if path.stem < str(day):
            rec = C.read(path) or {}
            out.append(((rec.get("engines") or {}).get(name) or {}).get("own_best_coverage"))
    return [x for x in out if x is not None]


def voices(root, day, recs, matches, a, b):
    """{engine: what it says about this pair and what it would have chosen itself}."""
    out, names = {}, {str(f["id"]): f"{f['home']} v {f['away']}" for f in matches}
    for k, rec in recs.items():
        five = engine_five(a, b, k)
        own = E.own_choice(k, rec, matches) if rec["answers"] else None
        why = rec.get("error") or next((r["why_not"].get(k) for r in (a, b) if not r["engines"][k]), None) or (None if five else "ten or more goals could outrank a line")
        row = {"state": N.ANSWERED if five else "unavailable", "why": None if five else why, "answered_matches": len(rec["answers"]), "cutoff": rec["cutoff"], "made": rec["made"], "sealed": rec["sha256"],
               "own_pair": own and own["pair"], "own_matches": own and [names[i] for i in own["pair"]], "own_best_coverage": own and own["coverage"]}
        if five:
            q = [r["engines"][k]["grid"] for r in (a, b)]
            row.update(lines=M.D.text(five), coverage=round(sum(r[0] for r in five), 6), results=[max(v, key=v.get) for v in (M.X.view(x)["result"] for x in q)], expected_goals=[M.X.view(x)["expected_goals"] for x in q])
            row["percentile"] = N.percentile(row["coverage"], history(root, day, k))
        out[k] = row
    return out


def agreement(voice, a, b):
    pair = [r["fixture"]["fixture_id"] for r in (a, b)]
    missing = [f"{named(r['fixture'])}: {x}" for r in (a, b) for x in quality(r)["missing"] if x in MANDATORY]
    apart = [f"{named(r['fixture'])}: football and prices differ by {r['engines']['V67']['gap']:.0%} about the result" for r in (a, b) if r["engines"]["V67"]["gap"] > .15]
    m = N.measure(voice, pair)
    books = {k: sorted({x for r in (a, b) for x in ((r["engines"][k] or {}).get("bookmakers") or ())}) for k in C.ENGINES}
    return {**m, "classification": N.classify(m, {"complete": not missing, "missing": missing, "conflicts": apart}), "evidence_missing": missing, "conflicts": apart, "shared_bookmakers": N.shared_bookmakers(books)}


# ------------------------------------------------------------------ asking all three

def ask_all(root, day, clock, *, only=None, track=None, moment=None):
    """(the moment, the matches, {engine: sealed answers}, counts). ``track``: write the three answers to disk first.

    ``only``: fixture ids. ``moment``: one that is already open, for several days at once."""
    if moment is None:
        with View(root) as view:
            now = C.utc(clock())
            return ask_all(root, day, clock, only=only, track=track, moment=E.Moment(view.root, now, until=now))
    now, m = moment.cutoff, moment
    matches, refused, newest = m.matches(day)
    if only is not None:
        matches = [f for f in matches if str(f["id"]) in only]
    recs = {}
    for name in C.ENGINES:
        recs[name] = E.ask(name, m, day, matches, clock)
        if track:
            C.write(C.path_of(root, "engines", day, f"{track}-{name}"), recs[name])
    extra = {}
    try:
        extra = E.assisted(m, matches, day)
    except Exception:  # noqa: BLE001  a benchmark is never missed
        pass
    if track:                                    # what is combined is what stands on the disk
        recs = {k: C.read(C.path_of(root, "engines", day, f"{track}-{k}")) for k in C.ENGINES}
    recs = {k: r if E.valid(r, k, day, now) else {"engine": k, "answers": {}, "refused": {}, "error": "its sealed answer failed the check", "cutoff": now.isoformat(), "made": now.isoformat(), "sha256": None} for k, r in recs.items()}
    return now, matches, recs, {"refused": refused, "newest_list": newest and newest.isoformat(), "assisted": extra}


# ------------------------------------------------------------------ a forecast for one pair

def forecast(root, day, a, b, recs, matches, s, extra, *, floor=None, by_others=False):
    """Everything V68 says about two matches, in values. Nothing is written here. None when no five lines can be written.

    ``by_others``: others chose the two matches (``v68_pairs``), so no engine was asked whether it would choose them. ``floor``: the
    least chance of five lines. V68's own choice needs 5%, a named pair none."""
    floor = C.LEAST if floor is None else floor
    base, rows = M.write(a["grid"], b["grid"]), None
    if base is None or sum(r[0] for r in base) < floor:
        return None
    rows = lines_for(a, b, s, floor=floor)
    grids, lines = (a["grid"], b["grid"]), M.D.text(rows)
    engines = {k: (a["engines"][k]["grid"], b["engines"][k]["grid"]) if a["engines"][k] and b["engines"][k] else None for k in C.ENGINES}
    voice = voices(root, day, recs, matches, a, b)
    if by_others:
        voice = {k: {**v, "own_pair": None, "own_matches": None, "own_best_coverage": None} for k, v in voice.items()}
    agreed = agreement(voice, a, b)
    if by_others:
        agreed["classification"] = {"level": "named", "name": "Matches named by others", "why": f"{agreed['shared_lines']['all_three']} of 5 lines are shared by all three engines"}
    other = lines_for(a, b, s, s["lines"]["alternative"], floor)
    names = [named(r["fixture"]) for r in (a, b)]
    step = M.balanced(*grids, s["lines"]["keep"], floor)[1] if s["lines"]["strategy"] == "J" else None
    q = [M.grid(x) for x in grids]
    detail = [{"line": n, "scores": [M.text(x), M.text(y)], "chance_a": round(float(q[0][x]), 9), "chance_b": round(float(q[1][y]), 9), "chance": round(p, 9), "models": [k for k, v in voice.items() if v.get("lines") and [M.text(x), M.text(y)] in v["lines"]]} for n, (p, x, y) in enumerate(rows, 1)]
    cover = float(sum(r[0] for r in rows))
    changed = {r[1:] for r in other} != {r[1:] for r in rows}
    matches_ = []
    for r in (a, b):
        fid = r["fixture"]["fixture_id"]
        parts = {**{k: v for k, v in ((r["engines"]["V65"] or {}).get("parts") or {}).items() if k in ("V63", "V64")}, "Bookmakers alone": r["engines"]["V67"]["parts"]["bookmakers"], "Football alone": r["engines"]["V67"]["parts"]["football"], "V66 + Bookmakers": extra["assisted"].get(fid)}
        matches_.append({"fixture": r["fixture"], "grid": np.asarray(r["grid"]).tolist(), "shares": r["shares"], "engines": {k: x and x["grid"] for k, x in r["engines"].items()}, "why_not": r["why_not"], "benchmarks": parts, "quality": quality(r), "expires": r["engines"]["V67"]["expires"],
                         "newest_receipt": r["engines"]["V67"]["newest_receipt"], "newest_update": r["engines"]["V67"]["newest_update"], "price_ages": r["engines"]["V67"]["ages"], "gap": r["engines"]["V67"]["gap"], "rates": r["engines"]["V67"]["rates"], "range_80": r["engines"]["V67"]["range_80"], "comparison": N.compare({**{k: x and x["grid"] for k, x in r["engines"].items()}, "V68": r["grid"]})})
    return {"fixtures": [r["fixture"] for r in (a, b)], "identity": S67.identity([r["fixture"] for r in (a, b)]), "first_kickoff": min(C.utc(r["fixture"]["kickoff_utc"]) for r in (a, b)).isoformat(), "matches": matches_, "lines": lines, "detail": detail, "coverage": round(cover, 9), "miss": round(1 - cover, 9),
            "line_rule": {**s["lines"], **({"floor": floor} if by_others else {}), "step": step, "five_likeliest": M.D.text(base), "five_likeliest_coverage": round(sum(r[0] for r in base), 9)}, "fifth_line": M.replacement(grids, base, rows, engines), "beside": beside(a, b, s, rows, floor),
            "alternative_five": {"lines": M.D.text(other), "coverage": round(sum(r[0] for r in other), 9), "rule": M.STRATEGIES[s["lines"]["alternative"]], "different": changed, "is_the_pick": False, "swap": M.replacement(grids, rows, other, engines) if changed else None},
            "all_pairs": M.every(*grids), "weaknesses": M.weaknesses(grids, lines, names), "engines": voice, "consensus": agreed, "assumption": "the two matches are independent"}


def research_file(day, rec, a, b, s):
    """What goes beside a decision and is never a pick: every way to write the lines and everything that was left out."""
    five = M.rows_of(a["grid"], b["grid"], rec["lines"])
    return {"day": str(day), "decision": rec["sha256"], "published_as_pick": False, "strategies": M.strategies(a["grid"], b["grid"], keep=keep_of(s, "B"), balance=keep_of(s, "J") if s["lines"]["strategy"] == "J" else M.BALANCED_KEEP, **inputs(a, b)), "left_out": M.left_out(a["grid"], b["grid"], five)}


# ------------------------------------------------------------------ the day's one decision

def decision(root, day):
    """The day's sealed decision, or None. A damaged one raises: it must never be taken for a missing one."""
    path = C.path_of(root, "decisions", day)
    if not path.exists():
        return None
    rec = C.read(path)
    if not C.intact(rec) or rec.get("day") != str(day):
        raise ValueError(f"the decision of {day} was changed after it was saved")
    return rec


def opens(root, day, now):
    """(when all matches of the day are looked at first, midnight Sydney). The first is an hour before a kickoff before 1 am."""
    first = min((f["ko"] for f in S67.open_matches(root, now, day)), default=None)
    midnight = C.midnight(day)
    return (midnight if first is None else C.lock_opens(day, C.stamp(first))), midnight


def due(root, day, now):
    """"early", "midnight", "late" or None: which look at the day is due now, and the moment of the next one."""
    early, midnight = opens(root, day, now)
    if now < early:
        return None, early
    if now < midnight:
        done = C.read(waiting(root, day)) or {}
        if done.get("route") == "early" and done.get("claude"):      # this pair starts too soon to wait for midnight
            again = C.utc(done["at"]) + CLAUDE_AGAIN
            return (None, again) if now < again else ("early", midnight)
        return (None, midnight) if done.get("route") == "early" else ("early", midnight)
    if now >= midnight + UNTIL:
        return "over", None
    last = C.read(waiting(root, day)) or {}
    pause = CLAUDE_AGAIN if last.get("claude") else AGAIN
    if last.get("route") in ("midnight", "late") and now - C.utc(last["at"]) < pause:
        return None, C.utc(last["at"]) + pause
    return ("midnight" if last.get("route") not in ("midnight", "late") else "late"), now + AGAIN


def waiting(root, day):
    return C.folder(root)/"usage"/f"{day}-lock.json"


def held(root, day):
    """The two fixtures whose lock waits for Claude's check, or []."""
    return ((C.read(waiting(root, day)) or {}).get("claude") or {}).get("fixtures") or []


def claude_look(root, day, body, now, env=None):
    """(what Claude has found for this pair (``claude_first``), since when the lock waits for him). (None, None) when it does not wait. A fault costs no lock."""
    try:
        if not claude_first.on(root, day, env):
            return None, None
        since = (C.read(waiting(root, day)) or {}).get("claude_since") or C.utc(now).isoformat()      # from the first pair that waited: another pair starts no new wait
        last = claude_first.until(since, (C.utc(body["first_kickoff"]) - C.LAST_LOCK, claude_first.LEAVE), *((m["expires"], claude_first.PRICES) for m in body["matches"]))
        return claude_first.look(root, day, body["fixtures"], now, last), since
    except (*C.BAD, OSError, AttributeError):
        return None, None


def decide(root, day, route, clock, s):
    """(state, why). Writes the day's one decision, or the note why there is none yet. A second writer finds the file and stops."""
    if decision(root, day):
        return "decided", None
    now, matches, recs, extra = ask_all(root, day, clock, track=C.MAIN)
    rows, out = rows_of(matches, recs, s)
    enough = [r for r in rows if C.utc(r["fixture"]["kickoff_utc"]) - now >= C.LAST_LOCK + C.PRICE_LEAD]
    pairs, compared = pairs_of(enough)
    note = {"day": str(day), "route": route, "at": now.isoformat(), "matches": len(matches), "worked_out": len(rows), "pairs": len(pairs)}

    began = (C.read(waiting(root, day)) or {}).get("claude_since")

    def not_yet(why, **more):
        C.write(waiting(root, day), {**note, **({"claude_since": began} if began else {}), **more, "why": why, "open_senior_matches": len(matches),
                                     "listed": len(matches) + sum(extra["refused"].values()),
                                     "pairs_compared": compared, "pairs_eligible": len(pairs),
                                     "candidates": sorted((card(r) for r in rows), key=lambda c: -c["five_scores"])[:40],
                                     "refused": _count([x["why"] for x in out], extra["refused"])})
        return "not yet", why
    if not pairs:
        return not_yet(f"{len(rows)} of {len(matches)} matches have V67's and one more forecast, and no pair of four different teams reaches {C.LEAST:.0%}")
    if route == "early":
        # An early look only locks a pair that would be too late at midnight. Every other day is decided at midnight.
        first = min(C.utc(enough[k]["fixture"]["kickoff_utc"]) for k in pairs[0][1:])
        if first >= C.midnight(day) + C.FIRST_AFTER_MIDNIGHT:
            return not_yet("the best pair starts after 1 am, so it is chosen and locked at midnight")
    a, b = ordered(*(enough[k] for k in pairs[0][1:]))
    body = forecast(root, day, a, b, recs, matches, s, extra)
    if body is None:
        return not_yet("ten or more goals could outrank a line")
    issued = C.utc(clock())
    if C.utc(body["first_kickoff"]) - issued < C.LAST_LOCK:
        return not_yet("the deadline has passed")
    if any(C.utc(m["expires"]) < issued for m in body["matches"]):
        return not_yet("a price list expired during the calculation")
    found = S67.slate(root, issued)[0]
    for f in body["fixtures"]:
        new = found.get(f["fixture_id"])
        if new is None or new["status"] != "NS" or not S67.same_match(f, new):
            return not_yet(f"{named(f)} is not the same open match in the newest list")
    checked, since = claude_look(root, day, body, issued)
    if checked and checked["state"] == "waiting":
        return not_yet(claude_first.why(checked), claude={"until": checked["until"], "fixtures": body["fixtures"]}, claude_since=since)
    slate = C.seal({"day": str(day), "track": C.MAIN, "cutoff": now.isoformat(), "matches": [card(r) for r in rows], "without_a_forecast": out, "refused_before": extra["refused"], "newest_list": extra["newest_list"], "engines": {k: r["sha256"] for k, r in recs.items()}, **about_code(s)})
    rec = C.seal({"id": f"v68-{day}-{C.MAIN}", "day": str(day), "engine": "V68", "track": C.MAIN, "route": route, "testing": True, "official": False, "cutoff": now.isoformat(), "issued": issued.isoformat(), **body, **({"claude_check": {**checked, "said": claude_first.said(checked)}} if checked else {}),
                  "selection": {"rule": RULE, "listed": len(matches) + sum(extra["refused"].values()), "open_senior_matches": len(matches), "with_every_engine": sum(all(r["engines"].values()) for r in rows), "worked_out": len(rows), "without_a_forecast": len(out), "pairs_possible": len(matches)*(len(matches) - 1)//2, "pairs_compared": compared, "pairs_eligible": len(pairs),
                                "refused": _count([x["why"] for x in out], extra["refused"]), "alternatives": alternatives(enough, pairs), "other_rules": under_each_rule(enough, pairs)},
                  "weights": {"used": s["weights"], "training_cutoff": s["training_cutoff"], "matches": s["matches"], "why": s["why"]}, "slate_sha256": slate["sha256"], **about_code(s)})
    if not valid(rec, s):
        raise ValueError("the decision failed its own check")
    C.write(C.path_of(root, "slates", day), slate)
    if not C.write(C.path_of(root, "decisions", day), rec, once=True):
        return "decided", "another writer was first"
    C.write(C.path_of(root, "comparisons", day, "lines"), C.seal(research_file(day, rec, a, b, s)), once=True)
    waiting(root, day).unlink(missing_ok=True)
    return "decided", None


def _count(whys, before):
    out = dict(before)
    for w in whys:
        out[w] = out.get(w, 0) + 1
    return dict(sorted(out.items(), key=lambda r: (-r[1], r[0])))


def skip(root, day, now, why, s):
    """The sealed note that a day has no qualified pick."""
    last = C.read(waiting(root, day)) or {}
    return C.write(C.path_of(root, "skips", day), C.seal({"day": str(day), "at": C.utc(now).isoformat(), "state": "no qualified pick", "why": [x for x in (why, last.get("why")) if x], "last_look": {k: last.get(k) for k in ("at", "matches", "worked_out", "pairs", "refused", "open_senior_matches", "listed", "pairs_compared", "pairs_eligible", "candidates")}, **about_code(s)}), once=True)


def valid(rec, s=None):
    """Is this a genuine V68 forecast? Seal, times, four teams, ten grids, the pool, the five lines and their chances again."""
    try:
        if not C.intact(rec) or rec["official"] is not False or rec["engine"] != "V68" or len(rec["lines"]) != 5 or len({tuple(x) for x in rec["lines"]}) != 5 or len(rec["matches"]) != 2:
            return False
        cutoff, issued, first = (C.utc(rec[k]) for k in ("cutoff", "issued", "first_kickoff"))
        fixtures = rec["fixtures"]
        if not cutoff <= issued <= first - (C.LAST_LOCK if rec["track"] == C.MAIN else C.timedelta(0)) or first != min(C.utc(f["kickoff_utc"]) for f in fixtures):
            return False
        if len({t for f in fixtures for t in (f["home_team_id"], f["away_team_id"])}) != 4 or any(C.sydney_day(f["kickoff_utc"]) != rec["day"] for f in fixtures) or rec["identity"] != S67.identity(fixtures):
            return False
        for m, f in zip(rec["matches"], fixtures):
            if m["fixture"] != f or max(C.utc(m["newest_receipt"]), C.utc(m["newest_update"])) > cutoff or C.utc(m["expires"]) < issued:
                return False
            if s and rec["weights_sha256"] == s["sha256"] and np.abs(M.pool(m["engines"], s["weights"]) - M.grid(m["grid"])).max() > 1e-7:
                return False
        a, b = (M.grid(m["grid"]) for m in rec["matches"])
        if any(C.utc(v["cutoff"]) != cutoff for v in rec["engines"].values()) or rec["coverage"] < C.LEAST and rec["track"] == C.MAIN:
            return False
        rows = M.rows_of(a, b, rec["lines"])
        return abs(sum(r[0] for r in rows) - rec["coverage"]) < 1e-6 and all(abs(r[0] - d["chance"]) < 1e-7 for r, d in zip(rows, rec["detail"])) and rows[4][0] > M.tail(a, b) and rec["line_rule"]["five_likeliest"] == M.D.text(M.write(a, b))
    except (*C.BAD, OSError):
        return False


# ------------------------------------------------------------------ the later moments, each a track of its own

def stage_path(root, day, stage):
    return C.path_of(root, "stages", day, stage)


def linked_stage(x, name, rec):
    """A later forecast must belong to this decision, in the same A/B order and time window."""
    if (not rec or name not in C.STAGES or not valid(x) or x.get("status") != "forecast"
            or x["track"] != name or x["day"] != rec["day"] or x.get("decision") != rec["sha256"]):
        return False
    at = C.utc(rec["first_kickoff"]) - C.timedelta(minutes=C.STAGES[name])
    return (C.utc(rec["issued"]) <= at <= C.utc(x["cutoff"]) <= C.utc(x["issued"]) <= at + C.STAGE_WAIT
            and all(S67.same_fixture(f, g) for f, g in zip(rec["fixtures"], x["fixtures"])))


def stage(root, day, name, clock, s, last=False, of=None):
    """The same calculation again for the locked pair at a named moment. It never changes the decision and has its own number.

    ``of``: (the sealed five of a pair that others named, where its moment is written, the name of its engines' files). See ``v68_pairs``."""
    rec, path, track = of or (decision(root, day), stage_path(root, day, name), name)
    if rec is None or path.exists():
        return "no decision" if rec is None else "saved"
    now, matches, recs, extra = ask_all(root, day, clock, only={f["fixture_id"] for f in rec["fixtures"]}, track=track)
    rows, out = rows_of(matches, recs, s)
    body = None
    if len(rows) == 2:
        by_id = {r["fixture"]["fixture_id"]: r for r in rows}
        same = [by_id.get(f["fixture_id"]) for f in rec["fixtures"]]
        if all(r and S67.same_fixture(f, r["fixture"]) for f, r in zip(rec["fixtures"], same)):
            body = forecast(root, day, *same, recs, matches, s, extra, **({"floor": rec["line_rule"].get("floor", C.LEAST), "by_others": True} if of else {}))
        else:
            out = [{**f, "why": "fixture identity or kickoff changed"} for f, r in zip(rec["fixtures"], same)
                   if not r or not S67.same_fixture(f, r["fixture"])]
    issued = C.utc(clock())
    first = C.utc(rec["first_kickoff"])
    if issued >= first:
        return "missed"
    if issued > first - C.timedelta(minutes=C.STAGES[name]) + C.STAGE_WAIT:
        missed(root, day, name, issued, None, s, of)
        return "missed"
    head = {"id": f"{rec['id']}-{name}" if of else f"v68-{day}-{name}", "day": str(day), "engine": "V68", "track": name, "testing": True, "official": False, "decision": rec["sha256"], "cutoff": now.isoformat(), "issued": issued.isoformat()}
    if body is None or any(C.utc(m["expires"]) < issued for m in body["matches"]):
        if not last:
            return "waiting"
        fallback = ("a match is no longer open" if len(rows) < 2 else
                    "no valid five lines meet the coverage threshold" if body is None else
                    "a price list expired during the calculation")
        why = [f"{named(x)}: {x['why']}" for x in out] or [fallback]
        C.write(path, C.seal({**head, "status": "no forecast", "why": why, **about_code(s)}), once=True)
        return "no forecast"
    old = {tuple(x) for x in rec["lines"]}
    done = C.seal({**head, "status": "forecast", **body, "kept_lines": len(old & {tuple(x) for x in body["lines"]}), "moved": [round(M.X.X.moved(x["grid"], y["grid"]), 6) for x, y in zip(rec["matches"], body["matches"])], **about_code(s)})
    C.write(path, done, once=True)
    return "forecast"


def missed(root, day, name, now, why, s, of=None):
    """A moment that passed without a forecast is written down and never made up afterwards."""
    return C.write(of[1] if of else stage_path(root, day, name), C.seal({"id": f"{of[0]['id']}-{name}" if of else f"v68-{day}-{name}", "day": str(day), "track": name, "status": "missed" if why is None else "unavailable", "why": [why or "no pass ran in time"], "noted": C.utc(now).isoformat(), **about_code(s)}), once=True)


# ------------------------------------------------------------------ the days that are still open

def preview_expires(forecast):
    """A preview can outlive a price between two passes. A sealed decision never expires."""
    try:
        a, b = forecast["matches"]
        return min(C.utc(a["expires"]), C.utc(b["expires"]), C.utc(forecast["first_kickoff"]))
    except C.BAD:
        return None


def outlooks(root, days, clock, s):
    """{day: its outlook}, all from one moment, so the football of both price-free calculations is learned once."""
    out = {}
    if days:
        with View(root) as view:
            now = C.utc(clock())
            moment = E.Moment(view.root, now, until=now)
            for day in days:
                out[day] = outlook(root, day, clock, s, moment)
    return out


def outlook(root, day, clock, s, moment=None):
    """What V68 would choose now. Provisional, replaced by the next one, never graded. Changes are kept in ``timeline``."""
    now, matches, recs, extra = ask_all(root, day, clock, moment=moment)
    rows, out = rows_of(matches, recs, s)
    rows = [r for r in rows if C.utc(r["fixture"]["kickoff_utc"]) > now]
    pairs, compared = pairs_of(rows)
    body = {"day": str(day), "at": now.isoformat(), "provisional": True, "graded": False, "listed": len(matches) + sum(extra["refused"].values()), "open_senior_matches": len(matches), "worked_out": len(rows), "pairs_compared": compared, "pairs_eligible": len(pairs), "refused": _count([x["why"] for x in out], extra["refused"]),
            "engines": {k: {"state": r.get("state"), "answered": len(r["answers"]), "error": r.get("error")} for k, r in recs.items()}, "candidates": sorted((card(r) for r in rows), key=lambda c: -c["five_scores"])[:40]}
    if pairs:
        a, b = ordered(*(rows[k] for k in pairs[0][1:]))
        got = forecast(root, day, a, b, recs, matches, s, extra)
        if got:
            body.update(state="provisional", forecast=got, alternatives=alternatives(rows, pairs))
    if "forecast" not in body:
        body.update(state="researching", why="no pair has fresh prices and forecasts yet. Prices usually count from the last hours before a kickoff" if matches else "no senior match is listed yet", football=football_view(recs["V66"], matches))
    old = C.read(C.path_of(root, "outlook", day)) or {}
    C.write(C.path_of(root, "outlook", day), body)
    change(root, day, old, body)
    return body


def football_view(rec, matches, most=6):
    """The pairs that football results alone would favour, while no price counts yet. Said as what it is."""
    rows = [f for f in matches if str(f["id"]) in rec["answers"]]
    pairs, _ = M.best_pairs([rec["answers"][str(f["id"])]["grid"] for f in rows], [(f["h"], f["a"]) for f in rows])
    return [{"matches": [f"{rows[k]['home']} v {rows[k]['away']}" for k in (i, j)], "coverage": round(c, 5)} for _, c, i, j in pairs[:most]]


def change(root, day, old, new):
    """One line in the day's history when the provisional pair or its lines changed."""
    say = lambda x: x and {"pair": [f["fixture_id"] for f in x["fixtures"]], "matches": [named(f) for f in x["fixtures"]], "lines": x["lines"], "coverage": x["coverage"], "level": x["consensus"]["classification"]["level"]}      # noqa: E731
    a, b = say(old.get("forecast")), say(new.get("forecast"))
    if b is None or a and a["pair"] == b["pair"] and a["lines"] == b["lines"]:
        return
    path = C.folder(root)/"timeline"/f"{day}.json"
    rows = (C.read(path) or {}).get("changes") or []
    what = "first provisional pair" if a is None else "another pair" if a["pair"] != b["pair"] else f"{len({tuple(x) for x in a['lines']} & {tuple(x) for x in b['lines']})} of 5 lines stayed"
    C.write(path, {"day": str(day), "changes": [*rows, {"at": new["at"], "what": what, **b}][-60:]})


__all__ = ["RULE", "K", "ask_all", "decide", "decision", "due", "forecast", "history", "missed", "named", "opens", "outlook", "outlooks", "rows_of", "skip", "stage", "stage_path", "valid", "waiting"]
