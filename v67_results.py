"""What happened: verified 90-minute scores, the one grade of each decision, the review and the running record.

A win needs both real scores on the same issued line. Both scores on different lines are a miss. Extra time and penalties
never count. A decision is never touched: a corrected score changes the grade, and the earlier grade stays in the file.
Decisions, register matches, private comparisons, replays and other engines' records are counted apart and never added up.
"""
from collections import defaultdict
import math

import numpy as np

import v66_data as raw
import v67_config as C
import v67_diversification as diversification
import v67_math as X
import v67_matched as matched
import v67_select as S
import v67_tracks as T
from v66_scoreboard import Results, interval, ranges, wilson

CALLED_OFF = {"PST": "postponed", "CANC": "cancelled", "ABD": "abandoned", "AWD": "void", "WO": "void"}
DONE = ("won", "lost")
CLOSED = (*DONE, "postponed", "cancelled", "abandoned", "void", "invalid", "no pick")
WEIGHTS = (.4, .5, .6, .7, .8, .9, .95)
WORTH_A_TEST = 400                            # settled matches before a difference may be called an idea at all
FIRST_REVIEW, LATER_REVIEW = {"days": 28, "matches": 400}, {"days": 60, "doubles": 60, "matches": 1000}
BANDS = (0, .05, .1, .15, .2, 1)
KICKOFF_MOVED = 1800                                        # seconds: the project's own rule for a corrected kickoff


class Scores:
    """The verified score of a match for a forecast made at one time. Two sources that disagree are a dispute."""

    def __init__(self, root, now):
        self.now = C.utc(now)
        self.current = {}
        for at, _, rows in S.feeds(root, self.now, (-40, 9)):
            for row in rows:
                try:
                    f = raw.fixture(row, at)
                except raw.BAD:
                    continue
                if f["id"] not in self.current or f["seen"] >= self.current[f["id"]]["seen"]:
                    self.current[f["id"]] = f
        self.results = Results(C.Path(root), self.current)

    def of(self, fixture, issued):
        """(state, [home, away] or None) with state finished, pending, disputed, invalid or why it was called off."""
        fid, ko, made = int(fixture["fixture_id"]), C.utc(fixture["kickoff_utc"]).timestamp(), C.utc(issued).timestamp()
        new = self.current.get(fid)
        if new and new["seen"] > made:
            if any(str(new[k]) != str(fixture[name]) for k, name in (("h", "home_team_id"), ("a", "away_team_id"))):
                return "invalid", None
            if new["status"] in CALLED_OFF:
                return CALLED_OFF[new["status"]], None
            if abs(new["ko"] - ko) > KICKOFF_MOVED:
                return "postponed", None
            if made >= new["ko"]:
                return "void", None
        if made >= ko:
            return "void", None
        saved = C.read(self.results.root / "v47_pro_five" / "results" / f"{fid}.json") or {}
        # A later receipt is invisible at this cutoff, including its identity and status.
        # Judge the same bytes that were checked, even if a collector updates the file.
        try:
            if saved and C.utc(saved["verified_at_utc"]) <= self.now:
                if (any(str(saved[k]) != str(fixture[k]) for k in ("home_team_id", "away_team_id"))
                        or "fixture_id" in saved and str(saved["fixture_id"]) != str(fid)):
                    return "invalid", None
                if C.utc(saved["kickoff_utc"]).timestamp() <= made:
                    return "void", None
            else:
                saved = {}
        except C.BAD:
            return "invalid", None
        state, score = self.results.of(fid, ko, made, KICKOFF_MOVED, saved=saved)
        if fid in self.results.conflicts:
            return "disputed", None
        # An old row without a fixture number can flag disagreement, never supply a final alone.
        if saved and "fixture_id" not in saved:
            state, score = self.results.of(fid, ko, made, KICKOFF_MOVED, saved={})
        return state, score


# ------------------------------------------------------------------ the decision's grade

def outcome(rec, found):
    """The grade of one decision from its two scores."""
    states = [found.of(f, rec["issued"]) for f in rec["fixtures"]]
    kinds, scores = [s for s, _ in states], [s and X.text(s) for _, s in states]
    if not S.valid(rec):
        state = "invalid"
    elif "invalid" in kinds:
        state = "invalid"
    elif any(k in CLOSED for k in kinds):
        state = next(k for k in kinds if k in CLOSED)
    elif "disputed" in kinds:
        state = "disputed"
    elif kinds != ["finished", "finished"]:
        state = "pending"
    else:
        state = "won" if scores in rec["lines"] else "lost"
    return {"day": rec["day"], "decision": rec["sha256"], "state": state, "scores": scores, "matches": [{"fixture_id": f["fixture_id"], "state": k, "score": s} for f, k, s in zip(rec["fixtures"], kinds, scores)],
            "line": rec["lines"].index(scores) + 1 if state == "won" else None, "coverage": rec["coverage"]}


def settle(root, now, found=None):
    """Grade every decision that is not finished, and look again at finished ones of the last ten days for corrections."""
    found, changed = found or Scores(root, now), []
    for path in sorted((C.folder(root) / "decisions").glob("????-??-??.json")):
        rec, target = C.read(path), S.path_of(root, "results", path.stem)
        old = C.read(target) or {}
        if old.get("state") in CLOSED and C.midnight(path.stem) < C.utc(now) - C.timedelta(days=10):
            continue
        new = outcome(rec, found)
        body = {k: v for k, v in old.items() if k not in ("at", "corrections")}
        if new == body or old.get("state") in CLOSED and new["state"] in ("pending", "disputed"):
            continue                                       # a source that has gone quiet takes no verified result back
        before = [*old.get("corrections", ()), {k: old[k] for k in ("at", "state", "scores")}] if old.get("state") in CLOSED else old.get("corrections", [])
        C.write(target, {**new, "at": C.utc(now).isoformat(), "corrections": before})
        changed.append((path.stem, new["state"]))
    return changed


# ------------------------------------------------------------------ the review of a finished pair

def _loss(q, score):
    return -math.log(max(float(X.grid(q)[X.cell(X.text(score))]), 1e-12))


def _rank(q, cell):
    flat = np.where(X.EXACT, X.grid(q), 0)
    return int((flat > flat[cell]).sum()) + 1


def _near(lines, scores):
    """Lines that only one goal count of one team kept from winning: [[line, team that scored differently, said, real]]."""
    real, out = [int(x) for s in scores for x in s.split("-")], []
    for n, line in enumerate(lines, 1):
        said = [int(x) for s in line for x in s.split("-")]
        wrong = [i for i in range(4) if said[i] != real[i]]
        if len(wrong) == 1:
            i = wrong[0]
            out.append([n, f"match {'AB'[i//2]}, {'home' if i % 2 == 0 else 'away'}", said[i], real[i]])
    return out


def review(rec, grade, s, private=None):
    """Why the pick came in or not. Facts only: a loss is no fault by itself, and most days lose."""
    scores = [tuple(map(int, x.split("-"))) for x in grade["scores"]]
    cells = [X.cell(x) for x in grade["scores"]]
    legs, notes = [], []
    for i, (m, real, cell) in enumerate(zip(rec["matches"], scores, cells)):
        f, k, q = S.grids_of(m, s) if rec["settings"] == {n: v["sha256"] for n, v in s.items()} else (None, X.grid(m["market"]["grid"]), X.grid(m["grid"]))
        flat = np.where(X.EXACT, q, 0)
        rate = [float((q*side).sum()) for side in (X.H, X.A)]
        said = {n: round(float(q[mask].sum()), 4) for n, mask in X.SIDES.items()}
        won = X.result(real)
        leg = {"match": S.named(m), "score": grade["scores"][i], "chance": round(float(q[cell]), 5), "rank": int((flat > q[cell]).sum()) + 1, "on_a_line": grade["scores"][i] in {x[i] for x in rec["lines"]},
               "real_score_ranked": {n: None if g is None else _rank(g, cell) for n, g in (("football", f), ("bookmakers", k), ("combined", q))}, "real_score_chance": {n: None if g is None else round(float(X.grid(g)[cell]), 5) for n, g in (("football", f), ("bookmakers", k), ("combined", q))},
               "weights": None if f is None else {str(w): round(_loss(S.grids_of(m, s, w)[2], real), 4) for w in WEIGHTS}, "completeness": m.get("completeness"),
               "log_loss": {n: None if g is None else round(_loss(g, real), 4) for n, g in (("football", f), ("bookmakers", k), ("combined", q))},
               "attack_underestimated": [side for side, goals, r in zip(("home", "away"), real, rate) if goals >= r + 1.5], "attack_overestimated": [side for side, goals, r in zip(("home", "away"), real, rate) if goals <= r - 1.25],
               "unexpected_result": won if said[won] < max(said.values()) else None, "high_scoring": sum(real) >= 4, "gap_between_engines": m["gap"], "bookmakers": len(m["market"]["bookmakers"]),
               "lineups": [((m.get("players") or {}).get(x) or {}).get("lineup") for x in ("home", "away")], "absences": ((m.get("players") or {}).get("absences") or {}).get("state")}
        legs.append(leg)
        if leg["high_scoring"]:
            notes.append(f"{leg['match']} had four or more goals. The grid gave that {float(q[X.H + X.A >= 4].sum()):.0%}")
        if leg["unexpected_result"]:
            notes.append(f"{leg['match']} ended with {'a draw' if won == 'draw' else 'a ' + won + ' win'}, which had {said[won]:.0%}")
    rank = X.joint_rank(*(X.grid(m["grid"]) for m in rec["matches"]), *cells)[0]
    on = [x["on_a_line"] for x in legs]
    if grade["state"] == "won":
        kind = "won"
    elif not any(on):
        kind = "neither correct score was on a line"
    elif all(on):
        kind = "both correct scores were on different lines"
    else:
        kind = f"only match {'A' if on[0] else 'B'} was on a line"
    causes = []
    if grade["state"] == "lost":
        if 6 <= rank <= 10:
            causes.append("the correct combination was ranked 6 to 10")
        if any(None in x["lineups"] or x["absences"] in (None, "unknown") for x in legs):
            causes.append("possible gap in the data: line-ups or absences were not known")
        if any(x["log_loss"]["combined"] > 5.5 for x in legs):
            causes.append("open question about the model: a score with less than 0.4% came in")
        causes.append("normal football uncertainty: five lines covered " + f"{rec['coverage']:.1%}")
    rules, near = {}, [] if grade["state"] == "won" else _near(rec["lines"], grade["scores"])
    for name, x in ((private or {}).get("rules") or {}).items():
        rules[name] = grade["scores"] in x["lines"]
    if near:
        notes.append(f"One team's goals kept {len(near)} of the five lines from winning")
    return {"day": rec["day"], "decision": rec["sha256"], "state": grade["state"], "kind": kind, "rank": rank, "rank_band": "1 to 5" if rank <= 5 else "6 to 10" if rank <= 10 else "11 to 20" if rank <= 20 else "later",
            "matches": legs, "causes": causes, "notes": notes, "one_goal_count_away": near, "one_team_broke_all_five": len({x[1] for x in near}) == 1 and len(near) == len(rec["lines"]), "rules_that_hit": rules, "sources_that_hit": {n: grade["scores"] in x for n, x in ((private or {}).get("sources") or {}).items()},
            "says": "One pick proves nothing about the model. Changes need the running record and a reviewed release."}


def reviews(root, now, s):
    made = []
    for path in sorted((C.folder(root) / "results").glob("????-??-??.json")):
        grade, target = C.read(path), S.path_of(root, "reviews", path.stem)
        rec = S.decision(root, path.stem)
        if grade_state(path.stem, rec, grade, now) not in DONE or (C.read(target) or {}).get("scores") == grade["scores"]:
            continue
        C.write(target, {**review(rec, grade, s, lock_file(root, rec)), "scores": grade["scores"], "at": C.utc(now).isoformat()})
        made.append(path.stem)
    return made


# ------------------------------------------------------------------ the running record

def register_rows(root, found, s):
    """Every settled match that was sealed before its kickoff, once, with the loss of each source and weight."""
    out, waiting, bad, seen = [], 0, 0, set()
    for path in sorted((C.folder(root) / "combined").glob("????-??-??.json")):
        rec = C.read(path)
        try:
            if (not C.intact(rec) or rec["day"] != path.stem or rec.get("published") is not False
                    or not C.utc(rec["cutoff"]) <= C.utc(rec["issued"]) <= found.now
                    or any(C.sydney_day(r["fixture"]["kickoff_utc"]) != path.stem
                           for r in (*rec["matches"], *rec["football_only"]))):
                raise ValueError("register seal, date or clock")
            same = rec["settings"].get("football") == s["football"]["sha256"]
            shape = s["football"]["shape"] if same else rec["shape"]
            frozen = {**s, "football": {**s["football"], "shape": shape}}
        except C.BAD:
            bad += 1
            continue
        for row in (*rec["matches"], *rec["football_only"]):
            fid = row["fixture"]["fixture_id"]
            if fid in seen or C.utc(row["fixture"]["kickoff_utc"]) <= C.utc(rec["issued"]):
                continue
            state, score = found.of(row["fixture"], rec["issued"])
            if state != "finished":                     # a match that was moved to another day is counted there, not lost here
                waiting += state == "pending"
                continue
            seen.add(fid)
            import v67_football as F
            f = F.rebuilt(row["football"]["rates"], shape)
            r = {"day": path.stem, "id": fid, "league": row["fixture"]["league"], "score": score, "football": _measure(f, score), "goals": [row["football"]["rates"], score], "known": min(row["football"]["matches_known"])}
            if "market" in row:
                market = row["market"]
                if (max(C.utc(market["newest_update"]), C.utc(market["newest_receipt"])) > C.utc(rec["cutoff"])
                        or len(set(market["bookmakers"])) < C.MIN_BOOKS
                        or C.utc(market.get("first_expiry", market["expires"])) < C.utc(rec["issued"])):
                    bad += 1
                    out.append(r)
                    continue
                r.update(fixture=row["fixture"], cutoff=C.utc(rec["cutoff"]), expiry_recorded="first_expiry" in market)
                grids = {w: S.grids_of(row, frozen, w) for w in WEIGHTS}
                trial = (row.get("trial") or {}).get("weight")
                r.update(books=len(row["market"]["bookmakers"]), price_age=row["market"]["age_minutes"], trial=None if trial is None else _loss(S.grids_of(row, frozen, trial)[2], score))
                own = S.grids_of(row, frozen)
                r.update(bookmakers=_measure(own[1], score), combined=_measure(own[2], score), weights={str(w): _loss(g[2], score) for w, g in grids.items()}, q=own[2], grids=own, quoted=_quoted(row))
            out.append(r)
    return out, waiting, bad


def _quoted(row):
    out = np.zeros((X.G, X.G), dtype=bool)
    for score in row["market"]["quoted"]:
        out[X.cell(score)] = True
    return out


def _measure(q, score):
    from v66_scoreboard import measure
    return measure(q, score)


def _table(rows, key):
    some = [r for r in rows if key in r]
    if not some:
        return {"matches": 0}
    days, n = [r["day"] for r in some], len(some)
    out = {"matches": n, "days": len(set(days))}
    for name in ("exact", "five", "result"):
        hits = sum(r[key][name] for r in some)
        out[name] = {"hits": hits, "rate": round(hits/n, 4), "range": wilson(hits, n)}
    for name in ("loss", "brier", "result_loss", "result_brier"):
        out[name] = interval([r[key][name] for r in some], days)
    out["calibration"] = ranges([(r[key]["top"], r[key]["exact"]) for r in some], (0, .08, .1, .12, .15, .2, 1))
    return out


def bias_table(rows):
    """Said against seen on the settled register matches. A gap below two standard errors is no finding."""
    some = [r for r in rows if "q" in r]
    if not some:
        return None
    q, goals = np.array([X.grid(r["q"]) for r in some]), np.array([r["score"] for r in some])
    masks = {X.text(c): (X.H == c[0]) & (X.A == c[1]) for c in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 0), (0, 2), (2, 1), (1, 2), (2, 2))}
    masks.update({"home win": X.H > X.A, "draw": X.H == X.A, "away win": X.H < X.A, "home clean sheet": X.A == 0, "away clean sheet": X.H == 0, "away team scores two or more": X.A >= 2, "four or more goals": X.H + X.A >= 4})
    n, hit = len(some), np.minimum(goals, 10)
    out = {}
    for name, mask in masks.items():
        said, seen = float(q[:, mask].sum()), int(mask[hit[:, 0], hit[:, 1]].sum())
        out[name] = {"said": round(said/n, 4), "seen": round(seen/n, 4), "standard_errors": round((seen - said)/math.sqrt(max(said*(1 - said/n), 1e-9)), 1)}
    return {"matches": n, "table": out, "findings": [k for k, v in out.items() if n >= 400 and abs(v["standard_errors"]) >= 3]}


def grade_state(day, rec, grade, now=None, found=None):
    """Check the link to a daily decision before using a saved grade in any comparison."""
    try:
        if rec.get("day") != day or not S.valid(rec):
            return "invalid"
        if not grade:
            return "pending"
        if grade["day"] != day or grade["decision"] != rec["sha256"]:
            return "invalid"
        if now is not None and C.utc(grade["at"]) > C.utc(now):
            return "pending"
        if grade["state"] not in DONE:
            return grade["state"]
        scores = grade["scores"]
        if len(scores) != 2 or len(grade["matches"]) != 2:
            return "invalid"
        for f, m, score in zip(rec["fixtures"], grade["matches"], scores):
            if (m["fixture_id"] != f["fixture_id"] or m["state"] != "finished" or m["score"] != score
                    or len(score.split("-")) != 2 or not all(n.isdecimal() for n in score.split("-"))
                    or C.utc(grade["at"]) < C.utc(f["kickoff_utc"])):
                return "invalid"
            if found:
                state, actual = found.of(f, rec["issued"])
                if state != "finished":
                    return state
                if X.text(actual) != score:
                    return "disputed"
        won = scores in rec["lines"]
        if (grade["state"] == "won") != won or grade.get("line") != (rec["lines"].index(scores) + 1 if won else None):
            return "invalid"
        return grade["state"]
    except C.BAD:
        return "invalid"


def pair_table(root, now, found=None):
    """The decisions alone: won, lost, open, void and days without a pick."""
    base, states, done = C.folder(root), defaultdict(int), []
    days = sorted({p.stem for k in ("decisions", "skips") for p in (base / k).glob("????-??-??.json")})
    for day in days:
        rec = C.read(S.path_of(root, "decisions", day))
        state = (grade_state(day, rec, C.read(S.path_of(root, "results", day)), now, found)
                 if S.path_of(root, "decisions", day).exists() else "no pick")
        states[state] += 1
        if state in DONE:
            done.append((day, rec["coverage"], state == "won", rec["route"]))
    hits, n = sum(h for *_, h, _ in done), len(done)
    out = {"days": len(days), "states": dict(states), "settled": n, "won": hits, "lost": n - hits, "rate": round(hits/n, 4) if n else None, "range": wilson(hits, n), "expected": round(sum(c for _, c, *_ in done), 3),
           "rate_per_scheduled_day": round(hits/len(days), 4) if days else None, "lock_success": S.lock_record(root), "history": [{"day": d, "coverage": round(c, 5), "won": h, "route": r} for d, c, h, r in done]}
    if n:
        p, h = np.clip([c for _, c, *_ in done], 1e-9, 1 - 1e-9), np.array([x for *_, x, _ in done], float)
        out.update(brier=round(float(((p - h)**2).mean()), 5), log_loss=round(float(-(h*np.log(p) + (1 - h)*np.log(1 - p)).mean()), 5), calibration=ranges(list(zip(p.tolist(), h.astype(int).tolist())), BANDS))
    return out


def lock_file(root, rec):
    """The private comparison made with this very decision, or None. One of another writer's decision is not this one's."""
    private = C.read(S.path_of(root, "comparisons", rec["day"], "lock"))
    return private if private and private.get("decision") == rec["sha256"] else None


def snapshots(root, day):
    """[(file name, record)] of every saved research moment of a day, also of a pair that was withdrawn."""
    out = []
    for path in sorted((C.folder(root) / "comparisons" / str(day)).glob("T-*.json")):
        rec = C.read(path)
        if rec:
            out.append((path.stem, rec))
    return out


def snapshot_fixtures(snap):
    """The two matches a snapshot was made for, in the order of its scores. Before 30 December 2026 only its rows name them."""
    return snap.get("identity") or S.identity(m["fixture"] for m in snap.get("matches") or ())


def not_comparable(snap, rec, grade):
    """Why a snapshot says nothing about this decision, or None. Day and hour alone never tie two forecasts together."""
    pair = snapshot_fixtures(snap)
    if snap.get("sha256") and not C.intact(snap):
        return "the snapshot was changed after it was saved"
    if snap.get("status") != "forecast" or len(snap.get("lines") or ()) != 5:
        return "no forecast at that moment"
    if len(pair) != 2:
        return "the snapshot does not say which matches it was made for"
    if rec is None:
        return "the day has no decision"
    if not S.belongs(snap, rec):
        return "made for another naming or decision"
    if sorted(f["fixture_id"] for f in pair) != sorted(f["fixture_id"] for f in rec["fixtures"]):
        return "made for other matches"
    mine = {f["fixture_id"]: f for f in rec["fixtures"]}
    if not all(S.same_fixture(f, mine[f["fixture_id"]]) for f in pair):
        return "a team or the kickoff changed after the snapshot"
    if C.utc(snap["issued"]) >= S.first_kickoff(rec["fixtures"]):
        return "saved after the first kickoff"
    if grade.get("decision") != rec["sha256"]:
        return "the grade belongs to another decision"
    return None


def same_pair(rec, s):
    """The five lines of football alone and of the bookmakers alone on the locked pair, from the grids of the sealed decision
    itself: the same two matches, the same cutoff and the same line rule, so only the chances of the scores differ."""
    if rec["settings"] != {k: v["sha256"] for k, v in s.items()}:
        return {}
    grids = [S.grids_of(m, s) for m in rec["matches"]]
    return {name: X.D.text(X.five(*(g[i] for g in grids), rec["line_rule"], floor=C.LEAST) or []) for i, name in enumerate(("football only", "bookmakers only"))}


NEEDED = {"doubles": 60, "days": 28}         # finished V67 doubles before the stated chance may be corrected at all
PRIOR = 10.                                  # expected hits that count as if they had come exactly as stated


def calibration(pairs):
    """How far V67's own stated chance of five lines may be corrected, from its own finished doubles alone. Until there are
    enough it says why not. A sealed decision keeps its raw figure either way."""
    n, days = pairs["settled"], len({r["day"] for r in pairs["history"]})
    if n < NEEDED["doubles"] or days < NEEDED["days"]:
        return {"available": False, "why": f"{n} of {NEEDED['doubles']} finished doubles on {days} of {NEEDED['days']} days. With fewer the correction would be a guess", "factor": None}
    return {"available": True, "why": f"from {n} finished doubles on {days} days", "factor": round((pairs["won"] + PRIOR)/(pairs["expected"] + PRIOR), 4), "stated": round(pairs["expected"]/n, 4), "seen": round(pairs["won"]/n, 4), "range": pairs["range"]}


def comparisons(root, found=None, s=None):
    """The private five-line rules, sources and research moments on the same finished pairs as the decision.

    A forecast counts here only when it was made for the ordered pair that was locked, by its own seals (``not_comparable``).
    Until 30 December 2026 the day alone tied them together, so the snapshot of a withdrawn pair could be paid with the scores
    of the pair that replaced it. Every snapshot left out is listed with its reason and graded on its own matches."""
    rows, table, apart = 0, defaultdict(lambda: [0, 0, 0, 0]), []

    def count(name, hit, won):
        t = table[name]
        t[0], t[1], t[2], t[3] = t[0] + 1, t[1] + hit, t[2] + (hit and not won), t[3] + (won and not hit)
    days = {p.stem for p in (C.folder(root) / "results").glob("????-??-??.json")} | {p.name for p in (C.folder(root) / "comparisons").glob("????-??-??")}
    for day in sorted(days):
        grade, rec = C.read(S.path_of(root, "results", day)) or {}, C.read(S.path_of(root, "decisions", day))
        rec = rec if C.intact(rec) else None
        done = bool(rec) and grade_state(day, rec, grade, getattr(found, "now", None), found) in DONE
        won = done and grade["state"] == "won"
        rows += done
        if done:
            private = lock_file(root, rec) or {}
            for k, x in (private.get("rules") or {}).items():
                count(f"rule {k}", grade["scores"] in x["lines"], won)
            other = private.get("sources") or {} if private.get("source_rule") == rec["line_rule"] else {}      # another line rule is no fair comparison
            for k, lines in {**other, **(same_pair(rec, s) if s else {})}.items():
                if "without" not in k and len(lines) == 5:
                    count(k, grade["scores"] in lines, won)
        for name, snap in snapshots(root, day):
            why = not_comparable(snap, rec, grade if done else {"decision": rec and rec["sha256"]})
            if why is None:
                if done:
                    real = dict(zip((f["fixture_id"] for f in rec["fixtures"]), grade["scores"]))
                    count(snap["stage"], [real[f["fixture_id"]] for f in snapshot_fixtures(snap)] in snap["lines"], won)
            elif why != "no forecast at that moment" and (rec or S.path_of(root, "skips", day).exists()):
                apart.append({"day": day, "moment": name, "why": why, **own_grade(snap, found)})
    return {"finished_pairs": rows, "table": {k: dict(zip(("pairs", "hits", "gained", "lost"), v)) for k, v in sorted(table.items())}, "left_out": apart}


def own_grade(snap, found):
    """A snapshot on its own matches, whatever was locked in the end. Research only, never added to the table above."""
    pair = snapshot_fixtures(snap)
    out = {"snapshot": snap.get("sha256"), "fixtures": [f["fixture_id"] for f in pair], "state": "not graded", "scores": None}
    if found is None or len(pair) != 2 or len(snap.get("lines") or ()) != 5:
        return out
    got = [found.of(f, snap["issued"]) for f in pair]
    if [k for k, _ in got] != ["finished", "finished"]:
        return {**out, "state": next(k for k, _ in got if k != "finished")}
    scores = [X.text(s) for _, s in got]
    return {**out, "state": "won" if scores in snap["lines"] else "lost", "scores": scores}


def choices(root):
    """The private ways to choose a pair (``v67_trials.WAYS``) on finished matches: each named its pair before the engine's
    own lock, and its five lines come from the grids of the day's sealed register. A pair the register does not hold in full
    counts as one that could not lock."""
    import v67_trials as V
    table = {way: {"rule": V.WAYS[way], "days": 0, "could_not_lock": 0, "settled": 0, "hits": 0, "expected": 0., "same_as_in_use": 0} for way in V.WAYS}
    for path in sorted((C.folder(root) / "selections").glob("????-??-??.json")):
        saved, register = C.read(path) or {}, C.read(S.path_of(root, "combined", path.stem))
        some = saved.get("choices")
        if not some or not C.intact(saved) or register is None or not C.intact(register):
            continue
        named = {m["fixture"]["fixture_id"]: m["fixture"] for m in saved["matches"]}
        rows, live = {m["fixture"]["fixture_id"]: m for m in register["matches"] if m["fixture"]["fixture_id"] in named and S.same_fixture(m["fixture"], named[m["fixture"]["fixture_id"]])}, set((some.get(V.LIVE) or {}).get("fixtures") or ())
        for way, x in some.items():
            t = table[way]
            t["days"] += 1
            t["same_as_in_use"] += set(x["fixtures"]) == live
            if any(f not in rows for f in x["fixtures"]):
                t["could_not_lock"] += 1
                continue
            t.setdefault("_pairs", []).append((register["issued"], [rows[f] for f in x["fixtures"]]))
    return table


def grade_choices(root, found, s):
    table = choices(root)
    for t in table.values():
        for issued, pair in t.pop("_pairs", []):
            got = [found.of(m["fixture"], issued) for m in pair]
            if any(state != "finished" for state, _ in got):
                continue
            lines = X.five(*(S.grids_of(m, s)[2] for m in pair), X.MAIN, floor=C.LEAST)
            if lines is None:
                continue
            t["settled"] += 1
            t["expected"] = round(t["expected"] + sum(r[0] for r in lines), 4)
            t["hits"] += [X.text(score) for _, score in got] in X.D.text(lines)
        t["range"] = wilson(t["hits"], t["settled"]) if t["settled"] else None
    return table


# ------------------------------------------------------------------ the three research tracks

def settle_tracks(root, now, found):
    """Grade each track on its own two matches. The combined one takes the grade of the decision it names, never its own."""
    changed = []
    for folder in sorted((C.folder(root) / "tracks").glob("????-??-??")):
        day, target = folder.name, S.path_of(root, "track_results", folder.name)
        old, new = C.read(target) or {}, {}
        for track in T.TRACKS:
            rec = T.saved(root, day, track)
            if rec is None:
                continue
            if rec["status"] == "no pick":
                new[track] = {"record": rec["sha256"], "state": "no pick"}
            elif track == "combined":
                grade = C.read(S.path_of(root, "results", day)) or {}
                new[track] = {"record": rec["sha256"], "state": grade["state"], "scores": grade["scores"], "coverage": grade["coverage"]} if grade.get("decision") == rec["decision"] else {"record": rec["sha256"], "state": "pending"}
            else:
                got = [found.of(f, rec["issued"]) for f in rec["fixtures"]]
                kinds, scores = [k for k, _ in got], [x and X.text(x) for _, x in got]
                state = next((k for k in kinds if k in CLOSED), None) or ("disputed" if "disputed" in kinds else "pending" if kinds != ["finished", "finished"] else "won" if scores in rec["lines"] else "lost")
                new[track] = {"record": rec["sha256"], "state": state, "scores": scores, "coverage": rec["coverage"], "line": rec["lines"].index(scores) + 1 if state == "won" else None}
            was = (old.get("tracks") or {}).get(track) or {}
            if was.get("state") in CLOSED and new[track]["state"] in ("pending", "disputed"):
                new[track] = {k: v for k, v in was.items() if k != "corrections"}          # a silent source takes nothing back
            before = was.get("corrections", [])
            if was.get("state") in CLOSED and any(was.get(k) != new[track].get(k) for k in ("state", "scores")):
                before = [*before, {k: was.get(k) for k in ("state", "scores")}]
            new[track]["corrections"] = before
        if new and new != old.get("tracks"):
            C.write(target, {"day": day, "at": C.utc(now).isoformat(), "published": False, "tracks": new})
            changed.append(day)
    return changed


def track_table(root):
    """The three tracks side by side: days, days without a pick, settled doubles and hits of each, and how often two chose the
    same pair. No pick is named here."""
    table, same, days = {t: {"source": T.TRACKS[t], "days": 0, "no_pick": 0, "open": 0, "not_played": 0, "settled": 0, "hits": 0, "expected": 0., "matches_to_choose_from": []} for t in T.TRACKS}, defaultdict(int), 0
    pools = defaultdict(int)
    for folder in sorted((C.folder(root) / "tracks").glob("????-??-??")):
        recs = {t: T.saved(root, folder.name, t) for t in T.TRACKS}
        graded = (C.read(S.path_of(root, "track_results", folder.name)) or {}).get("tracks") or {}
        if not any(recs.values()):
            continue
        days += 1
        for t, rec in recs.items():
            if rec is None:
                continue
            row, got = table[t], graded.get(t) or {}
            state = got.get("state") if got.get("record") == rec["sha256"] else None
            row["days"] += 1
            if "pool" in rec:
                row["matches_to_choose_from"].append(rec["pool"]["worked_out"])
            if rec["status"] == "no pick":
                row["no_pick"] += 1
            elif state in DONE:
                row["settled"] += 1
                row["hits"] += state == "won"
                row["expected"] = round(row["expected"] + got["coverage"], 4)
            elif state in CLOSED:
                row["not_played"] += 1
            else:
                row["open"] += 1
        pairs = {t: frozenset(f["fixture_id"] for f in rec["identity"]) for t, rec in recs.items() if rec and rec["status"] == "pick"}
        for a, b in (("football", "bookmakers"), ("football", "combined"), ("bookmakers", "combined")):
            if a in pairs and b in pairs:
                same[f"{a} and {b}"] += pairs[a] == pairs[b]
                same[f"{a} and {b}, days compared"] += 1
        same["all three"] += len(pairs) == 3 and len(set(pairs.values())) == 1
        sets = [set(recs[t]["pool"]["fixtures"]) if recs[t] else None for t in T.PRIVATE]
        if None not in sets:
            pools["both sources"] += len(sets[0] & sets[1])
            pools["football alone"] += len(sets[0] - sets[1])
            pools["bookmakers alone"] += len(sets[1] - sets[0])
    for row in table.values():
        pool = row.pop("matches_to_choose_from")
        row.update(range=wilson(row["hits"], row["settled"]) if row["settled"] else None, hits_per_day=round(row["hits"]/row["days"], 4) if row["days"] else None, middle_pool=float(np.median(pool)) if pool else None)
    return {"days": days, "table": table, "same_pair": dict(same), "matches_known_to": dict(pools)}


def misses(root):
    """How the finished doubles were missed, from their reviews."""
    kinds, bands, near, broke, n = defaultdict(int), defaultdict(int), 0, 0, 0
    for path in sorted((C.folder(root) / "reviews").glob("????-??-??.json")):
        rec = C.read(path) or {}
        if rec.get("state") not in DONE:
            continue
        n += 1
        kinds["both correct" if rec["state"] == "won" else rec["kind"]] += 1
        bands[rec["rank_band"]] += 1
        near += bool(rec.get("one_goal_count_away"))
        broke += bool(rec.get("one_team_broke_all_five"))
    return {"doubles": n, "kinds": dict(kinds), "real_pair_ranked": dict(bands), "one_goal_count_away": near, "one_team_broke_all_five": broke}


def groups(rows):
    """The same losses by how much was known: bookmakers, age of the prices, football history."""
    some = [r for r in rows if "weights" in r]
    tests = {"fewer than 5 bookmakers": lambda r: r["books"] < 5, "5 to 7 bookmakers": lambda r: 5 <= r["books"] < 8, "8 bookmakers or more": lambda r: r["books"] >= 8, "prices up to 3 hours old": lambda r: r["price_age"] <= 180,
             "prices older than 3 hours": lambda r: r["price_age"] > 180, "a team with under 20 known matches": lambda r: r["known"] < 20, "both teams with 20 or more": lambda r: r["known"] >= 20}
    out = {}
    for name, test in tests.items():
        kept = [r for r in some if test(r)]
        out[name] = {"matches": len(kept), **{k: round(float(np.mean([r[k]["loss"] for r in kept])), 4) for k in ("football", "bookmakers", "combined") if kept}}
    return out


def ideas(rows, weights, trial, bias, private, ways):
    """Research ideas that the verified results themselves suggest. A list to test, never a change: ``applied`` is always False."""
    out, n = [], len([r for r in rows if "weights" in r])
    say = lambda what, evidence, matches: out.append({"idea": what, "evidence": evidence, "sample": matches, "applied": False, "needs": "a separate test on later matches and the owner's decision"})      # noqa: E731
    if n >= WORTH_A_TEST:
        for w, x in (weights or {}).items():
            if (x["gain_on_the_weight_in_use"].get("low") or 0) > 0:
                say(f"{float(w):.0%} bookmakers instead of the weight in use", x["gain_on_the_weight_in_use"], n)
        if trial and (trial["gain_on_the_weight_in_use"].get("low") or 0) > 0:
            say("a weight for each match", trial["gain_on_the_weight_in_use"], trial["matches"])
        for k in (bias or {}).get("findings") or ():
            say(f"{k} is forecast too {'often' if bias['table'][k]['said'] > bias['table'][k]['seen'] else 'rarely'}", bias["table"][k], bias["matches"])
    for name, x in (private.get("table") or {}).items():
        if x["pairs"] >= 60 and x["gained"] - x["lost"] >= 4:
            say(f"{name}: more finished doubles than the lines in use", x, x["pairs"])
    live = ways.get("B") or {}
    for way, x in ways.items():
        if x["settled"] >= 60 and x["hits"] - live.get("hits", 0) >= 4:
            say(f"pairs by {x['rule']}", {k: x[k] for k in ("hits", "settled", "expected")}, x["settled"])
    return out


def other_engines(root):
    """What the older engines' own saved records say. Read for the comparison page only: no forecaster opens this."""
    out, base = {}, C.Path(root)
    v65 = C.read(base / "zz_agents" / "v65" / "scoreboard.json") or {}
    arms = ((v65.get("pairs") or {}).get("official") or {})
    for name, key in (("V63", "v63"), ("V64", "v64"), ("V65", "v65")):
        a, m = (arms.get("arms") or {}).get(key) or {}, ((v65.get("matches") or {}).get("arms") or {}).get(key) or {}
        out[name] = {"kind": "live, official" if name == "V65" else "reference on V65's official pair", "settled": arms.get("compared"), "won": a.get("hits"), "expected": a.get("expected"), "range": a.get("range"), "matches": (v65.get("matches") or {}).get("compared"), "log_loss": m.get("log_loss"), "at": v65.get("checked_at")}
    # The four-arm comparison excludes degraded picks. The official line must include them.
    issued, matches = arms.get("issued"), (v65.get("matches") or {}).get("issued") or {}
    if isinstance(issued, dict):
        out["V65"].update(settled=issued.get("picks"), won=issued.get("hits"), expected=issued.get("expected"),
                          range=issued.get("range"), matches=matches.get("matches"), log_loss=matches.get("log_loss"))
    board = C.read(base / "v65_1" / "scoreboard.json") or {}
    row = next((r for r in board.get("engines") or () if r.get("engine") == "V65.1"), {})
    out["V65.1"] = {"kind": "shadow, its own pair", "settled": (row.get("wins") or 0) + (row.get("losses") or 0), "won": row.get("wins"), "expected": row.get("expected"), "range": row.get("range"), "matches": None, "log_loss": None, "at": board.get("updated_at")}
    v66 = C.read(base / "zz_agents" / "v66" / "scoreboard.json") or {}
    for name, key in (("V66", "V66"), ("V66 + Bookmakers", "V66-M")):
        p, m = (v66.get("pairs") or {}).get(key) or {}, (v66.get("matches") or {}).get(key) or {}
        out[name] = {"kind": "shadow, its own pair", "settled": p.get("settled"), "won": p.get("hits"), "expected": p.get("expected"), "range": p.get("range"), "matches": m.get("n"), "log_loss": (m.get("loss") or {}).get("mean"), "at": v66.get("at") or v66.get("checked_at")}
    return out


def board(root, now, s, found=None, register=None):
    """Everything the accuracy page shows, from sealed records and verified results only. ``register``: ``register_rows``."""
    import v67_learning as L
    found = found or Scores(root, now)
    rows, waiting, bad = register or register_rows(root, found, s)
    priced = [r for r in rows if "weights" in r]
    weights = trial = None
    if priced:
        days, own = [r["day"] for r in priced], [r["combined"]["loss"] for r in priced]
        weights = {w: {"log_loss": round(float(np.mean([r["weights"][w] for r in priced])), 5), "gain_on_half": interval([r["weights"]["0.5"] - r["weights"][w] for r in priced], days),
                       "gain_on_the_weight_in_use": interval([o - r["weights"][w] for o, r in zip(own, priced)], days)} for w in map(str, WEIGHTS)}
        tried = [r for r in priced if r["trial"] is not None]
        if tried:
            trial = {"matches": len(tried), "log_loss": round(float(np.mean([r["trial"] for r in tried])), 5), "gain_on_the_weight_in_use": interval([r["combined"]["loss"] - r["trial"] for r in tried], [r["day"] for r in tried])}
    pairs = pair_table(root, now, found)
    try:
        head_to_head = {"matches": matched.matches(root, C.utc(now), priced, found),
                        "pairs": matched.pairs(root, C.utc(now), pairs, found)}
    except (OSError, *C.BAD):
        head_to_head = None   # a missing comparison cannot stop an independent worker
    n = len(rows)
    leagues = defaultdict(list)
    for r in priced:
        leagues[r["league"]].append(r)
    bias, private, ways = bias_table(rows), comparisons(root, found, s), grade_choices(root, found, s)
    return {"version": C.VERSION, "at": C.utc(now).isoformat(), "first_day": C.FIRST_DAY, "pairs": pairs, "calibration": calibration(pairs), "matches": {k: _table(rows, k) for k in ("football", "bookmakers", "combined")},
            "same_matches": {k: _table(priced, k) for k in ("football", "bookmakers", "combined")}, "waiting": waiting, "damaged_records": bad, "weights": {"in_use": s["weights"]["bookmaker"], "table": weights, "for_each_match": trial}, "bias": bias, "groups": groups(rows), "misses": misses(root), "choices": ways, "tracks": track_table(root), "candidates": L.listed(root), "ideas": ideas(rows, weights, trial, bias, private, ways),
            "leagues": sorted(({"league": k, "matches": len(v), "log_loss": round(float(np.mean([r["combined"]["loss"] for r in v])), 4), "football": round(float(np.mean([r["football"]["loss"] for r in v])), 4), "bookmakers": round(float(np.mean([r["bookmakers"]["loss"] for r in v])), 4),
                                "exact": sum(r["combined"]["exact"] for r in v), "in_five": sum(r["combined"]["five"] for r in v)} for k, v in leagues.items()), key=lambda r: (-r["matches"], r["league"]))[:25], "private": private, "adaptive": adaptive_table(root, found), "others": other_engines(root),
            "against_official": head_to_head,
            "milestones": {"first_review": {**FIRST_REVIEW, "reached": pairs["days"] >= FIRST_REVIEW["days"] and n >= FIRST_REVIEW["matches"]},
                           "later_review": {**LATER_REVIEW, "reached": pairs["days"] >= LATER_REVIEW["days"] and pairs["settled"] >= LATER_REVIEW["doubles"] and n >= LATER_REVIEW["matches"]},
                           "note": "Reaching a number is no proof of better accuracy. Promotion needs the owner's decision."}}


def adaptive_record(rec, private):
    """Only the candidate in the original, pre-kickoff comparison can enter the paired record."""
    if not private or "adaptive" not in private:
        return None
    try:
        t = private["adaptive"]
        at = C.utc(private["last_look"]["at"])
        if (not C.intact(private) or not S.valid(rec) or rec["line_rule"] != "B"
                or private["decision"] != rec["sha256"] or private["day"] != rec["day"]
                or private["identity"] != S.identity(rec["fixtures"]) or private["published"] is not False
                or not C.utc(rec["issued"]) <= at <= C.utc(rec["first_kickoff"]) - C.LAST_LOCK
                or t["version"] != diversification.VERSION or t["baseline"] != rec["lines"]
                or t != diversification.trial(*(m["grid"] for m in rec["matches"]))):
            return None
        return t
    except C.BAD:
        return None


def adaptive_table(root, found=None):
    """Count one paired outcome per Sydney day. Results may be corrected without changing either forecast."""
    rows, pending, excluded = [], 0, 0
    for path in sorted((C.folder(root) / "comparisons").glob("????-??-??/lock.json")):
        private = C.read(path) or {}
        if "adaptive" not in private and "adaptive_error" not in private:
            continue
        day = path.parent.name
        rec = C.read(S.path_of(root, "decisions", day))
        t = adaptive_record(rec, private)
        if not t or rec["day"] != day:
            excluded += 1
            continue
        g = C.read(S.path_of(root, "results", day)) or {}
        if not g or (g.get("decision") == rec["sha256"] and g.get("state") == "pending"):
            pending += 1
            continue
        scores = g.get("scores")
        # A saved win can survive a subsequent dispute in the main ledger.
        # Omit that day from both arms while the disagreement is open.
        if found and any(int(f["fixture_id"]) in found.results.conflicts for f in rec["fixtures"]):
            excluded += 1
            continue
        if (g.get("day") != day or g.get("decision") != rec["sha256"] or g.get("state") not in DONE
                or not isinstance(scores, list) or len(scores) != 2 or not all(isinstance(x, str) for x in scores)
                or (scores in rec["lines"]) != (g["state"] == "won")
                or g.get("matches") != [{"fixture_id": f["fixture_id"], "state": "finished", "score": s}
                                       for f, s in zip(rec["fixtures"], scores)]):
            excluded += 1
            continue
        if any(not (len(x.split("-")) == 2 and all(n.isdecimal() for n in x.split("-"))) for x in scores):
            excluded += 1
            continue
        rows.append((t, scores))
    return {**diversification.summary(rows), "pending": pending, "excluded": excluded,
            "version": diversification.VERSION, "review": diversification.review(rows)}
