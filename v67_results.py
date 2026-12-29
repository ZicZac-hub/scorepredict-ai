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
import v67_math as X
import v67_select as S
from v66_scoreboard import Results, interval, ranges, wilson

CALLED_OFF = {"PST": "postponed", "CANC": "cancelled", "ABD": "abandoned", "AWD": "void", "WO": "void"}
DONE = ("won", "lost")
CLOSED = (*DONE, "postponed", "cancelled", "abandoned", "void", "invalid", "no pick")
WEIGHTS = (.4, .5, .6, .7, .8, .9)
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
        saved = C.read(self.results.root / "v47_pro_five" / "results" / f"{fid}.json") or {}
        if saved.get("verified_at_utc") and C.utc(saved["verified_at_utc"]) > self.now:
            return "pending", None                         # a replay of an earlier moment must not see it
        state, score = self.results.of(fid, ko, made, KICKOFF_MOVED)
        if fid in self.results.conflicts:
            return "disputed", None
        return ("void", None) if state == "void" else (state, score)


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
    rules = {}
    for name, x in ((private or {}).get("rules") or {}).items():
        rules[name] = grade["scores"] in x["lines"]
    return {"day": rec["day"], "decision": rec["sha256"], "state": grade["state"], "kind": kind, "rank": rank, "rank_band": "1 to 5" if rank <= 5 else "6 to 10" if rank <= 10 else "11 to 20" if rank <= 20 else "later",
            "matches": legs, "causes": causes, "notes": notes, "rules_that_hit": rules, "sources_that_hit": {n: grade["scores"] in x for n, x in ((private or {}).get("sources") or {}).items()},
            "says": "One pick proves nothing about the model. Changes need the running record and a reviewed release."}


def reviews(root, now, s):
    made = []
    for path in sorted((C.folder(root) / "results").glob("????-??-??.json")):
        grade, target = C.read(path), S.path_of(root, "reviews", path.stem)
        if grade.get("state") not in DONE or (C.read(target) or {}).get("scores") == grade["scores"]:
            continue
        rec = S.decision(root, path.stem)
        C.write(target, {**review(rec, grade, s, C.read(S.path_of(root, "comparisons", path.stem, "lock"))), "scores": grade["scores"], "at": C.utc(now).isoformat()})
        made.append(path.stem)
    return made


# ------------------------------------------------------------------ the running record

def register_rows(root, found, s):
    """Every settled match that was sealed before its kickoff, once, with the loss of each source and weight."""
    out, waiting, bad, seen = [], 0, 0, set()
    for path in sorted((C.folder(root) / "combined").glob("????-??-??.json")):
        rec = C.read(path)
        if not C.intact(rec):
            bad += 1
            continue
        same = rec["settings"].get("football") == s["football"]["sha256"]
        for row in (*rec["matches"], *rec["football_only"]):
            fid = row["fixture"]["fixture_id"]
            if fid in seen or C.utc(row["fixture"]["kickoff_utc"]) <= C.utc(rec["issued"]):
                continue
            seen.add(fid)
            state, score = found.of(row["fixture"], rec["issued"])
            if state != "finished":
                waiting += state == "pending"
                continue
            import v67_football as F
            shape = s["football"]["shape"] if same else rec.get("shape") or s["football"]["shape"]
            f = F.rebuilt(row["football"]["rates"], shape)
            r = {"day": path.stem, "id": fid, "league": row["fixture"]["league"], "score": score, "football": _measure(f, score), "goals": [row["football"]["rates"], score], "known": min(row["football"]["matches_known"])}
            if "market" in row:
                grids = {w: S.grids_of(row, s, w) for w in WEIGHTS}
                r.update(bookmakers=_measure(grids[.5][1], score), combined=_measure(S.grids_of(row, s)[2], score), weights={str(w): _loss(g[2], score) for w, g in grids.items()}, q=S.grids_of(row, s)[2])
            out.append(r)
    return out, waiting, bad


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
    for name in ("loss", "brier", "result_loss"):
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


def pair_table(root, now):
    """The decisions alone: won, lost, open, void and days without a pick."""
    base, states, done = C.folder(root), defaultdict(int), []
    days = sorted({p.stem for k in ("decisions", "skips") for p in (base / k).glob("????-??-??.json")})
    for day in days:
        rec = C.read(S.path_of(root, "decisions", day))
        state = (C.read(S.path_of(root, "results", day)) or {}).get("state") or "pending" if rec else "no pick"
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


def comparisons(root):
    """The private five-line rules, sources and research moments on the same finished pairs as the decision."""
    rows, table = 0, defaultdict(lambda: [0, 0, 0, 0])
    for path in sorted((C.folder(root) / "results").glob("????-??-??.json")):
        grade = C.read(path)
        if grade.get("state") not in DONE:
            continue
        rows, won = rows + 1, grade["state"] == "won"
        private = C.read(S.path_of(root, "comparisons", path.stem, "lock")) or {}
        sets = {f"rule {k}": x["lines"] for k, x in (private.get("rules") or {}).items()}
        sets.update({k: x for k, x in (private.get("sources") or {}).items() if "without" not in k})
        for stage in C.STAGES:
            snap = C.read(S.path_of(root, "comparisons", path.stem, stage)) or {}
            if snap.get("status") == "forecast":
                sets[stage] = snap["lines"]
        for name, lines in sets.items():
            hit, t = grade["scores"] in lines, table[name]
            t[0], t[1], t[2], t[3] = t[0] + 1, t[1] + hit, t[2] + (hit and not won), t[3] + (won and not hit)
    return {"finished_pairs": rows, "table": {k: dict(zip(("pairs", "hits", "gained", "lost"), v)) for k, v in sorted(table.items())}}


def other_engines(root):
    """What the older engines' own saved records say. Read for the comparison page only: no forecaster opens this."""
    out, base = {}, C.Path(root)
    v65 = C.read(base / "zz_agents" / "v65" / "scoreboard.json") or {}
    arms = ((v65.get("pairs") or {}).get("official") or {})
    for name, key in (("V63", "v63"), ("V64", "v64"), ("V65", "v65")):
        a, m = (arms.get("arms") or {}).get(key) or {}, ((v65.get("matches") or {}).get("arms") or {}).get(key) or {}
        out[name] = {"kind": "live, official" if name == "V65" else "reference on V65's official pair", "settled": arms.get("compared"), "won": a.get("hits"), "expected": a.get("expected"), "range": a.get("range"), "matches": (v65.get("matches") or {}).get("compared"), "log_loss": m.get("log_loss"), "at": v65.get("checked_at")}
    board = C.read(base / "v65_1" / "scoreboard.json") or {}
    row = next((r for r in board.get("engines") or () if r.get("engine") == "V65.1"), {})
    out["V65.1"] = {"kind": "shadow, its own pair", "settled": (row.get("wins") or 0) + (row.get("losses") or 0), "won": row.get("wins"), "expected": row.get("expected"), "range": row.get("range"), "matches": None, "log_loss": None, "at": board.get("updated_at")}
    v66 = C.read(base / "zz_agents" / "v66" / "scoreboard.json") or {}
    for name, key in (("V66", "V66"), ("V66 + Bookmakers", "V66-M")):
        p, m = (v66.get("pairs") or {}).get(key) or {}, (v66.get("matches") or {}).get(key) or {}
        out[name] = {"kind": "shadow, its own pair", "settled": p.get("settled"), "won": p.get("hits"), "expected": p.get("expected"), "range": p.get("range"), "matches": m.get("n"), "log_loss": (m.get("loss") or {}).get("mean"), "at": v66.get("at") or v66.get("checked_at")}
    return out


def board(root, now, s, found=None):
    """Everything the accuracy page shows, from sealed records and verified results only."""
    found = found or Scores(root, now)
    rows, waiting, bad = register_rows(root, found, s)
    priced = [r for r in rows if "weights" in r]
    weights = None
    if priced:
        days = [r["day"] for r in priced]
        weights = {w: {"log_loss": round(float(np.mean([r["weights"][w] for r in priced])), 5), "gain_on_half": interval([r["weights"]["0.5"] - r["weights"][w] for r in priced], days)} for w in map(str, WEIGHTS)}
    pairs = pair_table(root, now)
    n = len(rows)
    leagues = defaultdict(list)
    for r in priced:
        leagues[r["league"]].append(r["combined"]["loss"])
    return {"version": C.VERSION, "at": C.utc(now).isoformat(), "first_day": C.FIRST_DAY, "pairs": pairs, "matches": {k: _table(rows, k) for k in ("football", "bookmakers", "combined")},
            "same_matches": {k: _table(priced, k) for k in ("football", "bookmakers", "combined")}, "waiting": waiting, "damaged_records": bad, "weights": {"in_use": s["weights"]["bookmaker"], "table": weights}, "bias": bias_table(rows),
            "leagues": sorted(({"league": k, "matches": len(v), "log_loss": round(float(np.mean(v)), 4)} for k, v in leagues.items()), key=lambda r: -r["matches"])[:15], "private": comparisons(root), "others": other_engines(root),
            "milestones": {"first_review": {**FIRST_REVIEW, "reached": pairs["days"] >= FIRST_REVIEW["days"] and n >= FIRST_REVIEW["matches"]},
                           "later_review": {**LATER_REVIEW, "reached": pairs["days"] >= LATER_REVIEW["days"] and pairs["settled"] >= LATER_REVIEW["doubles"] and n >= LATER_REVIEW["matches"]},
                           "note": "Reaching a number is no proof of better accuracy. Promotion needs the owner's decision."}}
