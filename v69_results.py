"""What happened: the grade of each sealed card, the running record, and the comparison with V65 and V68.

A card is won only when both real 90-minute scores stand on the same one of its five lines. Otherwise it is lost, pending or void.
Extra time and penalties never count. The scores come from the repository's own settlement (``v67_results.Scores``), read only. So
does the shared archive's note that a match was called off, which can be there hours before a fixture list says it. A sealed card is never touched: a corrected score changes the grade, and the earlier grade stays in the file.

V65's and V68's card of a day is opened here, and only after V69's own card of that day is sealed and settled. Nothing here is read by
the code that makes a card.
"""
import hashlib
import json
import math
from pathlib import Path

import v69_config as C
import v69_worker as W

DONE, STATES = ("won", "lost"), ("won", "lost", "pending", "void")
OTHERS = {"V65": ("zz_agents/exact_five_big/decisions", "record_sha256"), "V68": ("v68/decisions", "sha256")}    # the official card, and V68's own pick of the day
Z = 1.959964


# ------------------------------------------------------------------ grading

class Found:
    """The verified scores, and for a match without one the shared archive's note that it was called off at this kickoff.

    The fixture lists are not asked for again until the next morning, so on 2 January 2027 a postponed match stayed "pending" although
    ``data/v47_pro_five/void`` already had it. The project's own rule decides which note counts (``v51_settle``): this provider, this
    match, this kickoff, and received by now. A note from before the card was sealed does not count. A finished or disputed match never
    becomes void here."""

    def __init__(self, root, now):
        from v67_results import Scores
        self.root, self.now, self.scores = root, now, Scores(root, now)

    def of(self, fixture, issued):
        state, score = self.scores.of(fixture, issued)
        if state != "pending":
            return state, score
        from v51_settle import _void_record
        from v67_results import CALLED_OFF
        note = _void_record(self.root, str(fixture["fixture_id"]), fixture["kickoff_utc"], self.now)
        return (CALLED_OFF[note["status"]], None) if note and C.utc(note["recorded_at_utc"]) > C.utc(issued) else (state, score)


def grade(fixtures, lines, issued, found):
    """The state of five lines from the two verified scores."""
    got = [found.of({**f, "fixture_id": str(f["fixture_id"])}, issued) for f in fixtures]
    return judge(fixtures, lines, [k for k, _ in got], [s and W.text(s) for _, s in got])


def judge(fixtures, lines, kinds, scores):
    """``kinds``: finished, pending, disputed, or the word for a match that gives no result (postponed, cancelled, abandoned, void, invalid)."""
    off = [k for k in kinds if k not in ("finished", "pending", "disputed")]
    state = "void" if off else "pending" if kinds != ["finished"]*2 else "won" if scores in [list(x) for x in lines] else "lost"
    return {"state": state, "scores": scores, "line": [list(x) for x in lines].index(scores) + 1 if state == "won" else None,
            "why": f"a match was {off[0]}" if off and off[0] not in ("void", "invalid") else "a match gives no result that counts" if off else "two sources disagree about a score" if "disputed" in kinds else None,
            "matches": [{"fixture_id": str(f["fixture_id"]), "state": k, "score": s} for f, k, s in zip(fixtures, kinds, scores)]}


def paper(state, line, odds):
    """$100 in five equal stakes, on paper. A void card gives its stake back and is not counted."""
    return None if state not in DONE else {"staked": 100., "returned": 100*odds[line - 1]/len(odds) if state == "won" else 0.}


def graded(root, day, kind, rec, found):
    """The new grade of one sealed day: its card, and apart from it the research-only pair."""
    card = None
    if kind == "card":
        card = grade(rec["fixtures"], rec["lines"], rec["issued"], found)
        card["paper"] = paper(card["state"], card["line"], rec["odds"])
    r = rec.get("research_only")
    return {"day": str(day), "kind": kind, "record": rec["sha256"], "card": card, "research_only": r and grade(r["fixtures"], r["lines"], rec["cutoff"] if kind == "card" else rec["research_cutoff"], found)}


def saved_grade(root, day, kind, rec):
    """The saved grade of this very record, worked out again from its two matches. {} when there is none, None when it is damaged."""
    path = C.path_of(root, "results", day)
    if not path.exists():
        return {}
    g = C.read(path)
    try:
        at = C.utc(g["at"])
        if g["day"] != str(day) or g["kind"] != kind or g["record"] != rec["sha256"] or at < C.utc(rec["issued"]):
            return None
        for part, own in (("card", rec if kind == "card" else None), ("research_only", rec.get("research_only"))):
            x = g[part]
            if (x is None) != (own is None):
                return None
            if x is None:
                continue
            kinds, scores = [m["state"] for m in x["matches"]], [m["score"] for m in x["matches"]]
            again = judge(own["fixtures"], own["lines"], kinds, scores)
            if part == "card":
                again["paper"] = paper(again["state"], again["line"], rec["odds"])
            if C.encode(again) != C.encode(x) or any((k == "finished") != (s is not None) for k, s in zip(kinds, scores)):
                return None
            if any(k == "finished" and at <= C.utc(f["kickoff_utc"]) for k, f in zip(kinds, own["fixtures"])):
                return None
        return g
    except (*C.BAD, StopIteration):
        return None


def states(g):
    return [x["state"] for x in (g.get("card"), g.get("research_only")) if x]


def keep(old, new):
    """A source that has gone quiet takes no verified result back. Two sources that disagree do."""
    return old if old and old["state"] in (*DONE, "void") and new["state"] == "pending" and "disputed" not in [m["state"] for m in new["matches"]] else new


def settle(root, now, found):
    """Grade what is open, and look again at what was finished in the last ten days."""
    out = []
    for day in W.days_of(root):
        kind, rec = W.saved(root, day)
        if kind not in ("card", "no card") or kind == "no card" and not rec.get("research_only") or C.utc(rec["issued"]) > C.utc(now):
            continue
        old = saved_grade(root, day, kind, rec)
        if old is None:                          # a damaged grade stays for a person to look at
            continue
        if old and "pending" not in states(old) and C.midnight(day) < C.utc(now) - C.RECHECK:
            continue
        new = graded(root, day, kind, rec, found)
        new["card"] = new["card"] and keep(old.get("card"), new["card"])
        new["research_only"] = new["research_only"] and keep(old.get("research_only"), new["research_only"])
        if new == {k: v for k, v in old.items() if k not in ("at", "corrections")}:
            continue
        was = old.get("card")
        before = [*old.get("corrections", ()), {"at": old["at"], "state": was["state"], "scores": was["scores"]}] if was and was["state"] in (*DONE, "void") and was != new["card"] else old.get("corrections", [])
        C.write(root, C.path_of(root, "results", day), {**new, "at": C.utc(now).isoformat(), "corrections": before})
        out.append(f"{day}: {new['card']['state'] if new['card'] else 'no card'}")
    return out


# ------------------------------------------------------------------ the other engines' cards, after V69's own is settled

def checksum(x, engine):
    """V65's records are sealed with every letter beyond ASCII written as a code, V68's with the letter itself."""
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=engine == "V65").encode("utf-8")).hexdigest()


def other(root, engine, day):
    """The sealed card of V65 or V68 for a day, or None. One that fails its checksum does not count."""
    place, mark = OTHERS[engine]
    rec = C.read(Path(root)/place/f"{day}.json")
    try:
        if rec[mark] != checksum({k: v for k, v in rec.items() if k != mark}, engine) or rec["day"] != str(day):
            return None
        fixtures = [x["fixture"] for x in rec["legs"]] if engine == "V65" else rec["fixtures"]
        return {"fixtures": fixtures, "lines": rec["lines"], "issued": rec["issued"]} if len(fixtures) == 2 and len(rec["lines"]) == 5 else None
    except C.BAD:
        return None


def exact_test(gained, lost):
    """Two-sided exact test of paired wins and losses."""
    n = gained + lost
    return min(1., 2*sum(math.comb(n, i) for i in range(min(gained, lost) + 1))/2**n) if n else None


def gain_interval(gained, lost, days):
    """95% interval of the difference of two paired win rates (Agresti and Min): half a day is added to each of the four cells."""
    if not days:
        return None
    n, b, c = days + 2, gained + .5, lost + .5
    middle, half = (b - c)/n, Z*math.sqrt(max(b + c - (b - c)**2/n, 0))/n
    return [max(middle - half, -1.), min(middle + half, 1.)]


def wilson(hits, n):
    if not n:
        return None
    p, d = hits/n, 1 + Z*Z/n
    half, mid = Z*math.sqrt(p*(1 - p)/n + Z*Z/(4*n*n))/d, (p + Z*Z/(2*n))/d
    return [max(0., mid - half), min(1., mid + half)]


def compared(root, done, found):
    """V69 beside V65 and V68 on the same settled days. ``done``: {day: V69 won}."""
    won, out = {k: {} for k in OTHERS}, {}
    for day in done:
        for engine in OTHERS:
            rec = other(root, engine, day)
            state = rec and grade(rec["fixtures"], rec["lines"], rec["issued"], found)["state"]
            if state in DONE:
                won[engine][day] = state == "won"
    for engine, theirs in won.items():
        days = [d for d in done if d in theirs]
        gained, lost = sum(done[d] and not theirs[d] for d in days), sum(theirs[d] and not done[d] for d in days)
        out[engine] = {"days": len(days), "V69": sum(done[d] for d in days), engine: sum(theirs[d] for d in days), "only_V69": gained, "only_" + engine: lost, "p": exact_test(gained, lost), "gain": (gained - lost)/len(days) if days else None,
                       "gain_95": gain_interval(gained, lost, len(days)), "V69_days_without_a_settled_card_of_it": len(done) - len(days)}
    three = [d for d in done if all(d in x for x in won.values())]
    return out, {"days": len(three), "V69": sum(done[d] for d in three), **{k: sum(x[d] for d in three) for k, x in won.items()}}


# ------------------------------------------------------------------ the running record

def longest_loss(wins):
    best = run = 0
    for w in wins:
        run = 0 if w else run + 1
        best = max(best, run)
    return best


def board(root, found, s):
    """V69's own sealed days only. No replay is ever added."""
    rows, damaged, research = [], [], []
    for day in W.days_of(root):
        kind, rec = W.saved(root, day)
        g = saved_grade(root, day, kind, rec) if rec else None
        if kind == "damaged" or g is None:
            damaged.append(day)
            continue
        card, r = g.get("card") or {}, g.get("research_only") or {}
        state = "no card" if kind == "no card" else card.get("state") or "pending"
        rows.append({"day": day, "state": state, "matches": [f"{f['home_team']} v {f['away_team']}" for f in rec["fixtures"]] if kind == "card" else [], "stated": rec["coverage"] if kind == "card" else None, "bookmaker": rec.get("bookmaker"),
                     "scores": card.get("scores") if state in DONE else None, "line": card.get("line"), "returned": (card.get("paper") or {}).get("returned"), "why": rec["why"] if kind == "no card" else [card["why"]] if card.get("why") else []})
        if r.get("state") in DONE:
            research.append((r["state"] == "won", rec["research_only"]["coverage"]))
    count = {k: sum(r["state"] == k for r in rows) for k in (*STATES, "no card")}
    done = {r["day"]: r["state"] == "won" for r in rows if r["state"] in DONE}
    n, over = len(done), len(done) + count["void"] + count["no card"]
    back = sum(r["returned"] for r in rows if r["state"] in DONE)
    against, three = compared(root, done, found)
    low = (against["V65"]["gain_95"] or [None])[0]
    return {"version": C.VERSION, "kind": "live: every card was sealed before its first kickoff. No replay is counted", "first_day": s["first_day"], "bookmakers": s["bookmakers"], "days": {"sealed": len(rows), **count}, "damaged": damaged,
            "settled": n, "won": count["won"], "won_per_100_cards": 100*count["won"]/n if n else None, "range_per_100_cards": n and [100*x for x in wilson(count["won"], n)] or None, "expected_wins": sum(r["stated"] for r in rows if r["state"] in DONE),
            "scheduled_days": over, "won_per_100_scheduled_days": 100*count["won"]/over if over else None,
            "paper": {"staked": 100*n, "returned": back, "return_per_100": back/n if n else None, "longest_losing_run": longest_loss(done.values())},
            "research_only": {"label": W.RESEARCH, "settled": len(research), "won": sum(w for w, _ in research), "expected": sum(c for _, c in research)},
            "against": against, "same_days_all_three": three,
            "review": {"needed": C.FIRST_REVIEW, "settled": n, "open": n >= C.FIRST_REVIEW, "gain_on_V65_lies_above_zero": n >= C.FIRST_REVIEW and low is not None and low > 0, "note": "nothing is changed by a program. V65 stays official until the owner decides"},
            "history": rows[::-1]}


def update(root, now, s):
    """Grade and count. The record is written only when something in it changed."""
    if not W.days_of(root):
        return []
    found = Found(root, now)
    out, path = settle(root, now, found), C.folder(root)/"scoreboard.json"
    new = board(root, found, s)
    old = C.read(path)
    if not C.intact(old) or C.encode(new) != C.encode({k: v for k, v in old.items() if k not in ("at", "sha256")}):
        C.write(root, path, C.seal({**new, "at": C.utc(now).isoformat()}))
    return out


def faults(root):
    """What is wrong with the saved grades and the record, in plain words."""
    board_file = C.folder(root)/"scoreboard.json"
    out = ["scoreboard.json was changed after it was written. The next pass writes it again"] if board_file.exists() and not C.intact(C.read(board_file)) else []
    for path in sorted((C.folder(root)/"results").glob("*.json")):
        kind, rec = W.saved(root, path.stem) if path.stem in W.days_of(root) else (None, None)
        if rec is None:
            out.append(f"results/{path.stem} belongs to no sealed record" if kind is None else f"results/{path.stem} belongs to a damaged record")
        elif saved_grade(root, path.stem, kind, rec) is None:
            out.append(f"results/{path.stem} does not follow from its record")
    return out
