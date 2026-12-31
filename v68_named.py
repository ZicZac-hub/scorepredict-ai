"""Each midnight: the best pair of all matches by V65's own ranking, beside the pair V65 had named one or two days before.

Owner, 31 December 2026. V65 names its two matches early, from the few that have prices by then (six for 1 January 2027). V68 asks V65's
own code about every match of the day at midnight anyway, so the question "would a choice from all matches win more often?" costs
nothing extra. V65's official pick is not touched: it is only read, after this record was sealed, to count both on the same days.

One sealed record a day in ``data/v68/named``, made before the first kickoff of its pair and never afterwards. The lines are written with
V65's own rule (B), so that only the choice of the two matches differs.
"""
import v68_config as C
import v68_engines as E
import v68_math as M
import v68_select as S

VERSION = "v68-named-1"


def path(root, day):
    return C.path_of(root, "named", day)


def record(root, day, clock):
    """Seal the day's record from V65's answers of the midnight look. True when it was written now."""
    if path(root, day).exists():
        return False
    rec = C.read(C.path_of(root, "engines", day, f"{C.MAIN}-V65"))
    cutoff = (rec or {}).get("cutoff")
    if not cutoff or not E.valid(rec, "V65", day, cutoff) or C.utc(cutoff) < C.midnight(day) and S.decision(root, day) is None:
        return False
    matches = S.S67.open_matches(root, C.utc(cutoff), day)
    own = E.own_choice("V65", rec, matches)
    if own is None:
        return False
    rows = {str(f["id"]): {"fixture": S.fixture(f), "grid": rec["answers"][str(f["id"])]["grid"]} for f in matches if str(f["id"]) in own["pair"]}
    a, b = S.ordered(*rows.values())
    five, made = M.write(a["grid"], b["grid"], "B", keep=M.OLD_KEEP, floor=C.LEAST), C.utc(clock())
    if not five or made >= min(C.utc(r["fixture"]["kickoff_utc"]) for r in (a, b)):
        return False
    return C.write(path(root, day), C.seal({"id": f"v68-{day}-named", "day": str(day), "what": "V65's best pair of all matches at midnight, for comparison with the pair V65 had named", "official": False, "cutoff": cutoff, "made": made.isoformat(), "source": rec["sha256"],
                                            "fixtures": [r["fixture"] for r in (a, b)], "grids": [r["grid"] for r in (a, b)], "lines": M.D.text(five), "coverage": round(sum(r[0] for r in five), 9), "matches_compared": len(rec["answers"]), "pairs_compared": own["compared"], "version": VERSION, "code": S.CODE}), once=True)


def sound(x, day):
    """Is this a genuine record of that day, made before its matches began?"""
    try:
        return C.intact(x) and x["day"] == str(day) and x["official"] is False and C.utc(x["cutoff"]) <= C.utc(x["made"]) < min(C.utc(f["kickoff_utc"]) for f in x["fixtures"]) and abs(M.coverage(*x["grids"], x["lines"]) - x["coverage"]) < 1e-6
    except C.BAD:
        return False


def table(root, found):
    """Both pairs on the days on which both have two verified scores. Gained and lost: all matches against the named pair."""
    from v68_results import _official_state, official
    out = {"days": 0, "waiting": 0, "same_pair": 0, "named": {"hits": 0, "expected": 0.}, "all_matches": {"hits": 0, "expected": 0., "gained": 0, "lost": 0}}
    for p in sorted((C.folder(root)/"named").glob("????-??-??.json")):
        x, v65 = C.read(p), official(root, p.stem)
        if not sound(x, p.stem) or v65 is None:
            continue
        got, named = [found.of(f, x["made"]) for f in x["fixtures"]], _official_state(v65, found)
        states = [k for k, _ in got]
        if states != ["finished"]*2 or named not in ("won", "lost"):
            out["waiting"] += "pending" in (*states, named)
            continue
        won, theirs = [M.text(s) for _, s in got] in x["lines"], named == "won"
        out["days"] += 1
        out["same_pair"] += v65["pair"] == sorted((f["fixture_id"] for f in x["fixtures"]), key=int)
        out["named"] = {"hits": out["named"]["hits"] + theirs, "expected": round(out["named"]["expected"] + v65["coverage"], 6)}
        t = out["all_matches"]
        out["all_matches"] = {"hits": t["hits"] + won, "expected": round(t["expected"] + x["coverage"], 6), "gained": t["gained"] + (won and not theirs), "lost": t["lost"] + (theirs and not won)}
    return out


__all__ = ["path", "record", "sound", "table"]
