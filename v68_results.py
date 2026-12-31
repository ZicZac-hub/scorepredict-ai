"""What happened: verified 90-minute scores, one grade for each sealed forecast, the review of a pair and the running record.

A win needs both real scores on the same issued line. Two right scores on different lines are a miss. Extra time and penalties
never count. A postponed, cancelled or disputed match is no loss. A forecast is never touched: a corrected score changes the
grade, and the earlier grade stays in the file. The scores come from the project's own settlement (``v67_results.Scores``):
API-Football's fixture answers and the verified result files. Two sources that disagree are a dispute and no result.

Decisions, later moments, single matches, other engines and replays are counted apart and never added up.
"""
from collections import defaultdict
from itertools import combinations
import math
import re

import numpy as np

import v67_results as R67
import v68_config as C
import v68_consensus as N
import v68_engines as E
import v68_math as M
import v68_named as P
import v68_select as S
from v66_scoreboard import interval, measure, ranges, wilson

DONE, CLOSED = R67.DONE, R67.CLOSED
Scores = R67.Scores
BANDS = (0, .06, .08, .1, .12, .15, 1)
ARMS = ("V68", "V65", "V66", "V67", "V63", "V64", "Bookmakers alone", "Football alone", "equal weights")


# ------------------------------------------------------------------ grading

def grade(rec, found):
    """The grade of one sealed forecast from its two verified scores."""
    states = [found.of(f, rec["issued"]) for f in rec["fixtures"]]
    kinds, scores = [s for s, _ in states], [s and M.text(s) for _, s in states]
    return _grade(rec, kinds, scores, S.valid(rec))


def _grade(rec, kinds, scores, valid):
    state = ("invalid" if not valid or "invalid" in kinds else next((k for k in kinds if k in CLOSED), None) or ("disputed" if "disputed" in kinds else "pending" if kinds != ["finished"]*2 else "won" if scores in rec["lines"] else "lost"))
    return {"day": rec["day"], "track": rec["track"], "forecast": rec["sha256"], "state": state, "scores": scores, "matches": [{"fixture_id": f["fixture_id"], "state": k, "score": s} for f, k, s in zip(rec["fixtures"], kinds, scores)],
            "line": rec["lines"].index(scores) + 1 if state == "won" else None, "coverage": rec["coverage"], "alternative_five_won": state in DONE and scores in rec["alternative_five"]["lines"], "beside_won": {k: state in DONE and scores in x["lines"] for k, x in (rec.get("beside") or {}).items()}, "level": rec["consensus"]["classification"]["level"]}


def result_path(root, day, track):
    return C.path_of(root, "results", day, track)


def saved_grade(root, rec, path=None):
    """Read a grade only for this validated forecast. Recompute it from the two ordered match records. ``path``: when it is not V68's own pick."""
    path = path or result_path(root, rec["day"], rec["track"])
    if not path.exists():
        return {}
    g = C.read(path)
    try:
        if g.get("forecast") != rec["sha256"]:
            return {}
        at = C.utc(g["at"])
        if at < C.utc(rec["issued"]) or len(g["matches"]) != 2:
            return {"state": "invalid"}
        kinds, scores = [], []
        for m, f in zip(g["matches"], rec["fixtures"]):
            kind, score = m["state"], m["score"]
            if kind == "finished":
                if at <= C.utc(f["kickoff_utc"]) or not re.fullmatch(r"(0|[1-9][0-9]*)-(0|[1-9][0-9]*)", score):
                    return {"state": "invalid"}
            elif score is not None or kind not in ("pending", "disputed", "postponed", "cancelled", "abandoned", "void", "invalid"):
                return {"state": "invalid"}
            kinds.append(kind)
            scores.append(score)
        expected = _grade(rec, kinds, scores, True)
        if C.encode(expected) == C.encode({k: g[k] for k in expected}):
            return g
    except C.BAD:
        pass
    return {"state": "invalid"}


def forecasts(root):
    """[(day, track, sealed forecast)] of every decision and every later moment that has one."""
    out = [(p.stem, C.MAIN, C.read(p)) for p in sorted((C.folder(root)/"decisions").glob("????-??-??.json"))]
    out += [(p.parent.name, p.stem, rec) for p in sorted((C.folder(root)/"stages").glob("????-??-??/T-*.json")) for rec in [C.read(p)] if rec and rec.get("status") == "forecast"]
    return out


def checked_forecasts(root):
    """Only a valid decision can have later forecasts. Keep invalid rows visible to the audit."""
    main = {}
    for day, track, rec in forecasts(root):
        if track == C.MAIN:
            valid = S.valid(rec) and rec["track"] == track and rec["day"] == day
            if valid:
                main[day] = rec
        else:
            valid = S.linked_stage(rec, track, main.get(day))
        yield day, track, rec, valid


def settle(root, now, found):
    """Grade what is open, and look again at finished ones of the last ten days for corrections."""
    changed = []
    for day, track, rec, valid in checked_forecasts(root):
        if not valid or C.utc(now) < C.utc(rec["issued"]):
            continue
        state = settle_one(root, now, found, rec, result_path(root, day, track))
        if state:
            changed.append([day, track, state])
    return changed


def settle_one(root, now, found, rec, path):
    """The new state of one valid forecast when its grade changed, else None."""
    old = saved_grade(root, rec, path)
    if path.exists() and "at" not in old:
        return None  # retain a damaged or unrelated grade for investigation
    if old.get("state") in CLOSED and C.midnight(rec["day"]) < C.utc(now) - C.timedelta(days=10):
        return None
    new = grade(rec, found)
    prior = old.get("state") in (*CLOSED, "disputed")
    if new == {k: v for k, v in old.items() if k not in ("at", "corrections")} or prior and new["state"] == "pending":
        return None  # silence preserves a grade, conflicting evidence suspends it
    before = [*old.get("corrections", ()), {k: old[k] for k in ("at", "state", "scores")}] if prior else old.get("corrections", [])
    C.write(path, {**new, "at": C.utc(now).isoformat(), "corrections": before})
    return new["state"]


# ------------------------------------------------------------------ the review of a finished pair

def review(rec, g, lines_file=None, stages=(), official=None):
    """Why a pair came in or not. Facts first. A loss is no fault by itself: the five lines said themselves how often they lose."""
    cells = [M.cell(x) for x in g["scores"]]
    grids = [M.grid(m["grid"]) for m in rec["matches"]]
    rank = M.X.joint_rank(*grids, *cells)[0]
    on = [g["scores"][i] in {x[i] for x in rec["lines"]} for i in (0, 1)]
    won = g["state"] == "won"
    kind = "won" if won else "both scores were right on different lines" if all(on) else f"only match {'A' if on[0] else 'B'} was on a line" if any(on) else "neither score was on a line"
    models = {k: g["scores"] in v["lines"] for k, v in rec["engines"].items() if v.get("lines")}
    likeliest = rec["line_rule"]["five_likeliest"]
    fifth = None if not rec["fifth_line"] else "helped" if won and g["scores"] not in likeliest else "harmed" if not won and g["scores"] in likeliest else "made no difference"
    legs, notes = [], []
    for m, q, cell, text in zip(rec["matches"], grids, cells, g["scores"]):
        real, v = tuple(map(int, text.split("-"))), M.X.view(q)
        name = S.named(m["fixture"])
        said = v["result"][M.result(real)]
        legs.append({"match": name, "score": text, "chance": round(float(q[cell]), 5), "rank": int((np.where(M.EXACT, q, 0) > q[cell]).sum()) + 1, "result_had": said, "expected_goals": v["expected_goals"], "chance_by_engine": {k: x and round(float(M.grid(x)[cell]), 5) for k, x in m["engines"].items()}, "missing_evidence": m["quality"]["missing"]})
        if said < max(v["result"].values()):
            notes.append(f"{name} ended with {M.WIN[M.result(real)]}, which had {said:.0%}")
        if sum(real) >= 4:
            notes.append(f"{name} had four goals or more, which had {float(q[M.H + M.A >= 4].sum()):.0%}")
    hit = [w["text"] for w in rec["weaknesses"] if _happened(w, [tuple(map(int, x.split("-"))) for x in g["scores"]])]
    why = [] if won else [f"normal uncertainty: the five lines gave themselves {rec['coverage']:.1%}, so they lose {rec['miss']:.0%} of the time"]
    if not won and 6 <= rank <= 10:
        why.append("the real pair stood 6th to 10th")
    if any(x["chance"] < .004 for x in legs):
        why.append("a score with less than 0.4% came in. One such score is no proof of a fault, many would be")
    later = {s["track"]: {"won": g["scores"] in s["lines"], "kept_lines": s["kept_lines"], "moved": s["moved"], "lineups": [("confirmed line-ups" in m["quality"]["known"]) for m in s["matches"]]} for s in stages}
    return {"day": rec["day"], "forecast": rec["sha256"], "state": g["state"], "scores": g["scores"], "kind": kind, "rank": rank, "winning_line": g["line"], "covered": {"A": on[0], "B": on[1]}, "both_on_different_lines": all(on) and not won, "each_model_would_have_won": models, "fifth_line_change": fifth, "alternative_five_won": g["alternative_five_won"],
            "strategies_that_hit": [k for k, x in ((lines_file or {}).get("strategies") or {}).items() if g["scores"] in x["lines"]], "matches": legs, "what_broke_the_lines": [] if won else hit, "notes": notes, "later_moments": later, "official_V65": official, "explanation": why,
            "says": "One pair proves nothing about a model. A change needs the running record, a test on matches of later days and a reviewed release"}


def _happened(w, scores):
    """Did this shared weakness come true?"""
    s = scores["AB".index(w["match"])]
    kind, total = w["kind"], sum(s)
    return {"needs home win": s[0] <= s[1], "needs away win": s[0] >= s[1], "needs draw": s[0] != s[1], "needs clean sheet": min(s) > 0, "home must stay at zero": s[0] > 0, "away must stay at zero": s[1] > 0, "home must score": s[0] == 0, "away must score": s[1] == 0,
            "needs under 2.5": total > 2, "needs over 2.5": total < 3, "home win not covered": s[0] > s[1], "away win not covered": s[0] < s[1], "draw not covered": s[0] == s[1]}.get(kind, False)


def official(root, day, track="official"):
    """V65's own official record of the day in plain values, read for the comparison only after V68 was sealed.

    ``track``: "unofficial" or "unofficial_2" is V65's five for the owner's own pair."""
    from zz_agent_tools import TRACKS
    rec = C.read(C.Path(root)/"zz_agents"/TRACKS[track]/"decisions"/f"{day}.json") or {}
    try:
        return {"pair": sorted((str(x["fixture"]["fixture_id"]) for x in rec["legs"]), key=int), "matches": [S.named(x["fixture"]) for x in rec["legs"]], "fixtures": [x["fixture"] for x in rec["legs"]], "lines": rec["lines"], "coverage": rec["coverage"], "cutoff": rec["cutoff"], "issued": rec["issued"], "engine": rec.get("prediction_engine")}
    except (KeyError, TypeError, ValueError):
        return None


def saved_review(root, rec, g):
    if g.get("state") in DONE:
        row = C.read(C.path_of(root, "reviews", rec["day"]))
        if isinstance(row, dict) and all(row.get(k) == g[k] for k in ("day", "forecast", "state", "scores")) and row.get("winning_line") == g["line"]:
            return row
    return None


def reviews(root, now, found):
    made = []
    for path in sorted((C.folder(root)/"decisions").glob("????-??-??.json")):
        day, rec = path.stem, C.read(path)
        if not S.valid(rec) or rec["day"] != day or rec["track"] != C.MAIN:
            continue
        g = saved_grade(root, rec)
        target = C.path_of(root, "reviews", day)
        if g.get("state") not in DONE or saved_review(root, rec, g):
            continue
        stages = [s for t in C.STAGES if S.linked_stage(s := C.read(S.stage_path(root, day, t)), t, rec)]
        v65 = official(root, day)
        if v65:
            v65 = {k: v65[k] for k in ("matches", "lines", "coverage", "engine")} | {"same_pair": v65["pair"] == sorted((f["fixture_id"] for f in rec["fixtures"]), key=int), "state": _official_state(v65, found)}
        comp = C.read(C.path_of(root, "comparisons", day, "lines"))
        if not C.intact(comp) or comp.get("decision") != rec["sha256"]:
            comp = None
        C.write(target, {**review(rec, g, comp, stages, v65), "at": C.utc(now).isoformat()})
        made.append(day)
    return made


def _official_state(v65, found):
    got = [found.of({**f, "fixture_id": str(f["fixture_id"])}, v65["issued"]) for f in v65["fixtures"]]
    if [k for k, _ in got] != ["finished"]*2:
        return next(k for k, _ in got if k != "finished")
    return "won" if [M.text(s) for _, s in got] in v65["lines"] else "lost"


# ------------------------------------------------------------------ the running record

def exact_test(gained, lost):
    """Two-sided exact test of paired wins and losses."""
    n = gained + lost
    return round(min(1., 2*sum(math.comb(n, i) for i in range(min(gained, lost) + 1))/2**n), 5) if n else None


def tally(rows):
    """``rows``: [(day, won, stated chance)]."""
    n, hits = len(rows), sum(w for _, w, _ in rows)
    out = {"settled": n, "won": hits, "lost": n - hits, "rate": round(hits/n, 4) if n else None, "range": wilson(hits, n), "expected": round(sum(c for *_, c in rows), 3)}
    if n:
        out["calibration"] = ranges([(c, int(w)) for _, w, c in rows], BANDS)
    return out


def register(root, found, s):
    """Every settled match that all three engines had forecast at one midnight, once, with each engine's chance of the real score."""
    out, seen, waiting = [], set(), 0
    for folder in sorted((C.folder(root)/"engines").glob("????-??-??")):
        rec = C.read(C.path_of(root, "decisions", folder.name))
        recs = {k: C.read(folder/f"{C.MAIN}-{k}.json") for k in C.ENGINES}
        slate = C.read(C.path_of(root, "slates", folder.name)) or {}
        if not S.valid(rec) or rec["day"] != folder.name or rec["track"] != C.MAIN:
            continue
        if not C.intact(slate) or slate["sha256"] != rec.get("slate_sha256") or slate.get("cutoff") != rec["cutoff"]:
            continue
        if not all(E.valid(r, k, folder.name, rec["cutoff"]) and rec["engines"][k]["sealed"] == r["sha256"]
                   and slate["engines"][k] == r["sha256"] for k, r in recs.items()):
            continue
        frozen = C.checked_weights(rec["weights"]["used"])
        for f in slate.get("matches") or ():
            fid = f["fixture_id"]
            got = {k: r["answers"].get(fid) for k, r in recs.items()}
            if fid in seen or not all(got.values()):
                continue
            state, score = found.of(f, rec["issued"])
            waiting += state == "pending"
            if state != "finished":
                continue
            seen.add(fid)
            parts = got["V65"]["parts"]
            grids = {**{k: x["grid"] for k, x in got.items()}, "V63": parts["V63"], "V64": parts["V64"], "Bookmakers alone": got["V67"]["parts"]["bookmakers"], "Football alone": got["V67"]["parts"]["football"], "V68": M.pool({k: x["grid"] for k, x in got.items()}, frozen), "equal weights": M.pool({k: x["grid"] for k, x in got.items()}, {k: 1/3 for k in C.ENGINES[:2]} | {"V67": 1 - 2/3})}
            out.append({"day": folder.name, "fixture_id": fid, "league": f["league"], "score": M.text(score), "bookmakers": f["bookmakers"], "absence_list": f["absence_list"], "kickoff_utc": f["kickoff_utc"], "arms": {k: None if q is None else measure(M.grid(q), score) for k, q in grids.items()}})
    return out, waiting


def match_table(rows):
    full = [r for r in rows if all(r["arms"][k] for k in ARMS)]
    if not full:
        return {"matches": 0, "days": 0}
    days, out = [r["day"] for r in full], {}
    for k in ARMS:
        x = [r["arms"][k] for r in full]
        out[k] = {"log_loss": round(float(np.mean([a["loss"] for a in x])), 5), "brier": round(float(np.mean([a["brier"] for a in x])), 5), "exact": sum(a["exact"] for a in x), "in_five": sum(a["five"] for a in x), "result": sum(a["result"] for a in x),
                  "gain_of_V68": interval([a["loss"] - r["arms"]["V68"]["loss"] for a, r in zip(x, full)], days)}
    groups = {"injury list known": lambda r: r["absence_list"], "no injury list": lambda r: not r["absence_list"], "3 or 4 bookmakers": lambda r: r["bookmakers"] < 5, "5 bookmakers or more": lambda r: r["bookmakers"] >= 5}
    split = {name: {"matches": len(some), "in_five": sum(r["arms"]["V68"]["five"] for r in some), "log_loss": round(float(np.mean([r["arms"]["V68"]["loss"] for r in some])), 4)} for name, test in groups.items() for some in [[r for r in full if test(r)]] if some}
    leagues = defaultdict(list)
    for r in full:
        leagues[r["league"]].append(r["arms"]["V68"])
    return {"matches": len(full), "days": len(set(days)), "arms": out, "groups": split, "leagues": sorted(({"league": k, "matches": len(v), "in_five": sum(a["five"] for a in v), "exact": sum(a["exact"] for a in v)} for k, v in leagues.items()), key=lambda r: -r["matches"])[:15],
            "related": N.related({k: [r["arms"][k]["loss"] for r in full] for k in C.ENGINES})}


def compared(root, found, main):
    """V68 beside V65's official double on the same days. The choice of the matches and the choice of the scores are kept apart."""
    rows = {"days": 0, "V68": 0, "V65": 0, "gained": 0, "lost": 0, "same_pair": 0}
    lines = {"pairs": 0, "V68": 0, "gained": 0, "lost": 0, "arm": "V65's own five likeliest on V68's pair"}
    daily = []
    for day, (rec, g) in main.items():
        if g.get("state") not in DONE:
            continue
        own = (rec["engines"].get("V65") or {}).get("lines")
        won = g["state"] == "won"
        if own:
            other = g["scores"] in own
            lines["pairs"], lines["V68"], lines["gained"], lines["lost"] = lines["pairs"] + 1, lines["V68"] + won, lines["gained"] + (won and not other), lines["lost"] + (other and not won)
        v65 = official(root, day)
        state = v65 and _official_state(v65, found)
        if state in DONE:
            theirs = state == "won"
            rows.update(days=rows["days"] + 1, V68=rows["V68"] + won, V65=rows["V65"] + theirs, gained=rows["gained"] + (won and not theirs), lost=rows["lost"] + (theirs and not won), same_pair=rows["same_pair"] + (v65["pair"] == sorted((f["fixture_id"] for f in rec["fixtures"]), key=int)))
            daily.append({"day": day, "V68": won, "V65": theirs})
    return {"daily_double": {**rows, "p": exact_test(rows["gained"], rows["lost"])}, "same_pair_other_lines": {**lines, "p": exact_test(lines["gained"], lines["lost"])}, "history": daily}


def board(root, now, s, found):
    """The running record. V68's own sealed forecasts only. No replay is ever added."""
    main, tracks = {}, defaultdict(list)
    states = defaultdict(lambda: defaultdict(int))
    for day, track, rec, valid in checked_forecasts(root):
        if not valid:
            states[track]["invalid"] += 1
            continue
        g = saved_grade(root, rec)
        states[track][g.get("state") or "pending"] += 1
        if track == C.MAIN:
            main[day] = rec, g
        if g.get("state") in DONE:
            tracks[track].append((day, g["state"] == "won", rec["coverage"]))
    for path in (C.folder(root)/"stages").glob("????-??-??/T-*.json"):
        status = (C.read(path) or {}).get("status")
        if status != "forecast":
            states[path.stem][status] += 1
    skipped = sorted(p.stem for p in (C.folder(root)/"skips").glob("????-??-??.json"))
    done = {d: x for d, x in main.items() if x[1].get("state") in DONE}
    levels, shared, ways, alternative = defaultdict(list), defaultdict(list), defaultdict(lambda: [0, 0, 0, 0]), [0, 0, 0, 0]
    seen, older = defaultdict(int), defaultdict(lambda: [0, 0, 0, 0, 0.])
    for day, (rec, g) in main.items():
        level = rec["consensus"]["classification"]["level"]
        seen[level] += 1
        if day not in done:
            continue
        won, row = g["state"] == "won", (day, g["state"] == "won", rec["coverage"])
        levels[level].append(row)
        shared[str(rec["consensus"]["shared_lines"]["all_three"])].append(row)
        alternative = [alternative[0] + 1, alternative[1] + g["alternative_five_won"], alternative[2] + (g["alternative_five_won"] and not won), alternative[3] + (won and not g["alternative_five_won"])]
        for k, hit in g["beside_won"].items():
            older[k] = [n + x for n, x in zip(older[k], (1, hit, hit and not won, won and not hit, rec["beside"][k]["coverage"]))]
        comparison = C.read(C.path_of(root, "comparisons", day, "lines"))
        if not C.intact(comparison) or comparison.get("decision") != rec["sha256"]:
            continue
        for k, x in comparison["strategies"].items():
            hit, w = g["scores"] in x["lines"], ways[k]
            w[0] += 1
            w[1] += hit
            w[2] += hit and not won
            w[3] += won and not hit
    rows, waiting = register(root, found, s)
    table = match_table(rows)
    ranks = [(saved_review(root, rec, g) or {}).get("rank") for rec, g in done.values()]
    protocol = C.read(C.folder(root)/"protocol.json") or {}
    against = compared(root, found, main)
    return {"at": C.utc(now).isoformat(), "version": C.VERSION, "kind": "prospective: every forecast was sealed before its first kickoff", "days": {"decided": len(main), "no_qualified_pick": len(skipped), "finished": len(done)}, "main": {**tally(tracks[C.MAIN]), "states": dict(states[C.MAIN]), "history": [{"day": d, "won": x[1]["state"] == "won", "coverage": x[0]["coverage"], "level": x[0]["consensus"]["classification"]["level"]} for d, x in sorted(done.items())]},
            "tracks": {k: {**tally(tracks[k]), "states": dict(states[k])} for k in (C.MAIN, *C.STAGES)}, "levels": {k: {"forecasts": seen[k], **tally(levels[k])} for k in N.LEVELS}, "shared_lines": {k: tally(v) for k, v in sorted(shared.items())},
            "alternative_five": dict(zip(("pairs", "hits", "gained", "lost"), alternative)), "beside": {k: {**dict(zip(("pairs", "hits", "gained", "lost"), v)), "expected": round(v[4], 6)} for k, v in sorted(older.items())}, "named_pair": P.table(root, found), "strategies": {k: {"pairs": n, "hits": h, "gained": a, "lost": lost} for k, (n, h, a, lost) in sorted(ways.items())},
            "ranks": {"1 to 5": sum(r is not None and r <= 5 for r in ranks), "6 to 10": sum(r is not None and 5 < r <= 10 for r in ranks), "11 to 20": sum(r is not None and 10 < r <= 20 for r in ranks), "later": sum(r is not None and r > 20 for r in ranks)},
            "matches": table, "matches_waiting": waiting, "against_V65": against, "promotion": promotion(protocol, len(done), table, against, C.utc(now))}


def promotion(protocol, doubles, table, against, now):
    """How far the frozen protocol is filled. Never a decision: reaching the numbers proves nothing by itself."""
    need, d = protocol.get("needed") or {}, against["daily_double"]
    days = d["days"]
    gain = ((table.get("arms") or {}).get("V65") or {}).get("gain_of_V68") or {}
    first, full = need.get("first_review") or {}, need.get("promotion") or {}
    checks = {"settled daily doubles beside V65": [days, full.get("doubles")], "Sydney days": [days, full.get("days")], "verified matches": [table["matches"], full.get("matches")], "more hits than V65": [d["V68"] - d["V65"], 1]}
    met = all(b is not None and a >= b for a, b in checks.values()) and d["p"] is not None and d["p"] <= full.get("p", 0)
    return {"first_review": {"ready": days >= first.get("days", 1e9) and table["matches"] >= first.get("matches", 1e9), "needs": first}, "checks": {k: {"now": a, "needed": b, "met": b is not None and a >= b} for k, (a, b) in checks.items()}, "exact_paired_test": {"p": d["p"], "needed": full.get("p")}, "log_loss_gain_on_V65": gain,
            "recommendation": "ready for the owner's review" if met else "keep V65 official", "note": "Nothing is promoted by a program. It needs an independent check and the owner's approval"}


# ------------------------------------------------------------------ weights as a candidate

def candidate(root, rows, s, now, least=400):
    """The shares fitted again on V68's own sealed matches. A file for a person to read. Nothing applies it."""
    full = [r for r in rows if all(r["arms"][k] for k in C.ENGINES)]
    if len(full) < least:
        return {"state": "waiting", "matches": len(full), "needed": least}
    p, prior = np.exp(-np.array([[r["arms"][k]["loss"] for k in C.ENGINES] for r in full])), np.array([s["weights"][k] for k in C.ENGINES])
    w = prior.copy()
    for _ in range(5000):
        r = p*w
        new = ((r/r.sum(1, keepdims=True)).sum(0) + 50*prior)/(len(p) + 50)
        if np.abs(new - w).max() < 1e-10:
            break
        w = new
    body = {"state": "candidate", "applied": False, "matches": len(full), "through_day": max(r["day"] for r in full), "weights": dict(zip(C.ENGINES, (round(float(x), 5) for x in w))), "in_use": s["weights"], "prior_strength": 50, "at": C.utc(now).isoformat(), "note": "Needs a test on later days and a reviewed pull request that replaces data/v68/weights.json"}
    C.write(C.path_of(root, "candidates", max(r["day"] for r in full)), body)
    return body


__all__ = ["ARMS", "Scores", "board", "candidate", "compared", "exact_test", "forecasts", "grade", "official", "register", "review", "reviews", "settle"]
_ = (E, combinations)
