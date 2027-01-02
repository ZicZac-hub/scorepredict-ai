"""What happened: the grade of each sealed card, the running record, the comparison with the other engines, and the forecasts of single
matches, V70 beside V69.

A card is won only when both real 90-minute scores stand on the same one of its five lines. Otherwise it is lost, pending or void.
Extra time and penalties never count. The scores come from the repository's own settlement (``v67_results.Scores``), read only. So
does the shared archive's note that a match was called off. A sealed card or forecast is never touched: a corrected score changes the
grade, and the earlier grade stays in the file.

V65's, V68's and V69's card of a day is opened here, and only after V70's own card of that day is sealed and settled. Nothing here is
read by the code that makes a card.
"""
import hashlib
import json
import math
from pathlib import Path

import numpy as np

import v69_model as N
import v70_compare as Q
import v70_config as C
import v70_model as M
import v70_worker as W

DONE, STATES = ("won", "lost"), ("won", "lost", "pending", "void")
OTHERS = {"V69": ("v69/decisions", "sha256"), "V65": ("zz_agents/exact_five_big/decisions", "record_sha256"), "V68": ("v68/decisions", "sha256")}    # V69's card, the official card, and V68's own pick of the day
Z = 1.959964


# ------------------------------------------------------------------ grading

class Found:
    """The verified scores, and for a match without one the shared archive's note that it was called off at this kickoff.

    V69's rule. The project's own rule decides which note counts (``v51_settle``): this provider, this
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
    """The new grade of one sealed day."""
    card = None
    if kind == "card":
        card = grade(rec["fixtures"], rec["lines"], rec["issued"], found)
        card["paper"] = paper(card["state"], card["line"], rec["odds"])
        card["missed"] = missed(rec, card)
    return {"day": str(day), "kind": kind, "record": rec["sha256"], "card": card}


def missed(rec, card):
    """For the page alone: why a lost card lost."""
    return M.missed(rec["lines"], rec["grids"], card["scores"]) if card["state"] == "lost" else None


def saved_grade(root, day, kind, rec):
    """The saved grade of this very record, worked out again from its two matches. {} when there is none, None when it is damaged."""
    path = C.path_of(root, "results", day)
    if not path.exists():
        return {}
    g = C.read(path)
    try:
        at, x = C.utc(g["at"]), g["card"]
        if g["day"] != str(day) or g["kind"] != kind or g["record"] != rec["sha256"] or at < C.utc(rec["issued"]) or (x is None) != (kind != "card"):
            return None
        if x:
            kinds, scores = [m["state"] for m in x["matches"]], [m["score"] for m in x["matches"]]
            again = judge(rec["fixtures"], rec["lines"], kinds, scores)
            again["paper"] = paper(again["state"], again["line"], rec["odds"])
            again["missed"] = missed(rec, again)
            if C.encode(again) != C.encode(x) or any((k == "finished") != (s is not None) for k, s in zip(kinds, scores)):
                return None
            if any(k == "finished" and at <= C.utc(f["kickoff_utc"]) for k, f in zip(kinds, rec["fixtures"])):
                return None
        return g
    except (*C.BAD, StopIteration):
        return None


def keep(old, new):
    """A source that has gone quiet takes no verified result back. Two sources that disagree do."""
    return old if old and old["state"] in (*DONE, "void") and new["state"] == "pending" and "disputed" not in [m["state"] for m in new["matches"]] else new



def settle(root, now, found):
    """Grade what is open, and look again at what was finished in the last ten days."""
    out = []
    for day in W.days_of(root):
        kind, rec = W.saved(root, day)
        if kind != "card" or C.utc(rec["issued"]) > C.utc(now):
            continue
        old = saved_grade(root, day, kind, rec)
        if old is None:                          # a damaged grade stays for a person to look at
            continue
        if old and old["card"]["state"] != "pending" and C.midnight(day) < C.utc(now) - C.RECHECK:
            continue
        new = graded(root, day, kind, rec, found)
        new["card"] = keep(old.get("card"), new["card"])
        if new == {k: v for k, v in old.items() if k not in ("at", "corrections")}:
            continue
        was = old.get("card")
        before = [*old.get("corrections", ()), {"at": old["at"], "state": was["state"], "scores": was["scores"]}] if was and was["state"] in (*DONE, "void") and was != new["card"] else old.get("corrections", [])
        C.write(root, C.path_of(root, "results", day), {**new, "at": C.utc(now).isoformat(), "corrections": before})
        out.append(f"{day}: {new['card']['state']}")
    return out


# ------------------------------------------------------------------ single matches, V70 beside V69

def score_nights(root, now, found):
    """Write down the verified score of every match in a sealed night's list. The chances given to it are worked out from the list itself."""
    out = []
    for path in sorted((C.folder(root)/"forecasts").glob("*.json")):
        day, rec = path.stem, W.forecasts(root, path.stem)
        if rec is None or C.utc(rec["issued"]) > C.utc(now):
            continue
        old = night_scores(root, day, rec)
        if old is None:
            continue
        have = old.get("scores", {})
        if len(have) == len(rec["matches"]) and C.midnight(day) < C.utc(now) - C.RECHECK:
            continue
        new = dict(have)
        for m in rec["matches"]:
            state, score = found.of(m, rec["issued"])
            if state == "finished":
                new[m["fixture_id"]] = W.text(score)
            elif state == "disputed":            # two sources that disagree take a score back. One that has gone quiet does not
                new.pop(m["fixture_id"], None)
            elif state != "pending":
                new[m["fixture_id"]] = None      # no result that counts
        if new != have:
            C.write(root, C.path_of(root, "scores", day), {"day": day, "record": rec["sha256"], "scores": new, "at": C.utc(now).isoformat()})
            out.append(f"{day}: {sum(v is not None for v in new.values())} of {len(rec['matches'])} match scores")
    return out


def night_scores(root, day, rec):
    """The saved scores of this very list. {} when there are none yet, None when the file is damaged."""
    path = C.path_of(root, "scores", day)
    if not path.exists():
        return {}
    got = C.read(path)
    try:
        ids, at = {m["fixture_id"]: C.utc(m["kickoff_utc"]) for m in rec["matches"]}, C.utc(got["at"])
        good = got["day"] == str(day) and got["record"] == rec["sha256"] and all(k in ids and (v is None or W.score(v) and at > ids[k]) for k, v in got["scores"].items())
        return got if good else None
    except C.BAD:
        return None


def losses(rec, scores, shape, atlas):
    """(V70's log loss, V69's) of every match of a list that both engines forecast and that has a score."""
    some = [m for m in rec["matches"] if m["x"] is not None and scores.get(m["fixture_id"]) is not None]
    if not some:
        return np.zeros((0, 2))
    both = M.tables([m["main"]["prices"] for m in some], shape)[0], N.score_tables([m["x"] for m in some], atlas)[0]
    top = N.CELLS - 1
    cells = [tuple(min(v, top) for v in W.score(scores[m["fixture_id"]])) for m in some]
    return np.array([[-math.log(max(float(q[n][c]), 1e-12)) for q in both] for n, c in enumerate(cells)])


def forecast_gain(days):
    """The average gain of V70 on V69 in log loss, with whole days as the units. ``days``: (matches, V70's sum, V69's sum) of each day."""
    days = [d for d in days if d[0]]
    n, new, old = (sum(d[k] for d in days) for k in range(3))
    if not n:
        return {"matches": 0, "V70": None, "V69": None, "gain": None, "gain_95": None}
    gain, m = (old - new)/n, len(days)
    spread = math.sqrt(sum((d[2] - d[1] - gain*d[0])**2 for d in days)*m/(m - 1))/n if m > 1 else None
    return {"matches": n, "V70": new/n, "V69": old/n, "gain": gain, "gain_95": None if spread is None else [gain - Z*spread, gain + Z*spread]}


def review(root, now, s):
    """Where the 28 days and 1,000 matches stand, and what they say so far."""
    shape, atlas, days, waiting, damaged = M.shape(), N.settings(), [], 0, []
    for path in sorted((C.folder(root)/"forecasts").glob("*.json")):
        rec = W.forecasts(root, path.stem)
        got = night_scores(root, path.stem, rec) if rec else None
        if got is None:
            damaged.append(path.stem)
            continue
        scores = got.get("scores", {})
        waiting += sum(m["x"] is not None and m["fixture_id"] not in scores for m in rec["matches"])
        x = losses(rec, scores, shape, atlas)
        days.append((len(x), float(x[:, 0].sum()), float(x[:, 1].sum())))
    gain = forecast_gain(days)
    gone = min(max((C.utc(now) - C.midnight(s["first_day"])).days, 0), C.REVIEW_DAYS)
    ready = gone >= C.REVIEW_DAYS and gain["matches"] >= C.REVIEW_MATCHES
    return {**gain, "nights": len(days), "waiting": waiting, "damaged": damaged, "days_gone": gone, "needed": {"days": C.REVIEW_DAYS, "matches": C.REVIEW_MATCHES}, "open": ready,
            "better_than_V69": ready and gain["gain_95"] is not None and gain["gain_95"][0] > 0, "note": "nothing is changed by a program. V65 stays official until the owner decides"}


# ------------------------------------------------------------------ the other engines' cards, after V70's own is settled

def checksum(x, engine):
    """V65's records are sealed with every letter beyond ASCII written as a code, V68's and V69's with the letter itself."""
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=engine == "V65").encode("utf-8")).hexdigest()



def other(root, engine, day):
    """The sealed card of another engine for a day, or None. One that fails its checksum does not count."""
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
    """V70 beside the other engines on the same settled days. ``done``: {day: V70 won}."""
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
        out[engine] = {"days": len(days), "V70": sum(done[d] for d in days), engine: sum(theirs[d] for d in days), "only_V70": gained, "only_" + engine: lost, "p": exact_test(gained, lost), "gain": (gained - lost)/len(days) if days else None,
                       "gain_95": gain_interval(gained, lost, len(days)), "V70_days_without_a_settled_card_of_it": len(done) - len(days)}
    return out


# ------------------------------------------------------------------ the running record

def longest_loss(wins):
    best = run = 0
    for w in wins:
        run = 0 if w else run + 1
        best = max(best, run)
    return best



def calibration(rows):
    """Stated chance against real wins, in bands. With few cards the two differ by chance alone."""
    out = []
    for low, high in ((0., .12), (.12, .14), (.14, .16), (.16, 1.01)):
        some = [r for r in rows if r["state"] in DONE and low <= r["stated"] < high]
        if some:
            out.append({"from": low, "to": high, "cards": len(some), "won": sum(r["state"] == "won" for r in some), "expected": sum(r["stated"] for r in some)})
    return out



def board(root, now, found, s):
    """V70's own sealed days only. No replay is ever added."""
    rows, damaged = [], []
    for day in W.days_of(root):
        kind, rec = W.saved(root, day)
        g = saved_grade(root, day, kind, rec) if rec else None
        if kind == "damaged" or g is None:
            damaged.append(day)
            continue
        card = g.get("card") or {}
        state = "no card" if kind == "no card" else card.get("state") or "pending"
        rows.append({"day": day, "state": state, "cutoff": rec.get("cutoff"), "disputed": state == "pending" and any(m["state"] == "disputed" for m in card.get("matches", ())), "matches": [f"{f['home_team']} v {f['away_team']}" for f in rec["fixtures"]] if kind == "card" else [], "stated": rec["coverage"] if kind == "card" else None, "bookmaker": rec.get("bookmaker"),
                     "scores": card.get("scores") if state in DONE else None, "line": card.get("line"), "returned": (card.get("paper") or {}).get("returned"), "missed": (card.get("missed") or {}).get("kind"),
                     "why": rec["why"] if kind == "no card" else [card["why"]] if card.get("why") else []})
    count = {k: sum(r["state"] == k for r in rows) for k in (*STATES, "no card")}
    done = {r["day"]: r["state"] == "won" for r in rows if r["state"] in DONE}
    n, over = len(done), len(done) + count["void"] + count["no card"]
    back = sum(r["returned"] for r in rows if r["state"] in DONE)
    return {"version": C.VERSION, "kind": "live: every card was sealed before its first kickoff. No replay is counted", "first_day": s["first_day"], "bookmakers": s["bookmakers"], "days": {"sealed": len(rows), **count, "disputed": sum(r["disputed"] for r in rows)}, "damaged": damaged,
            "settled": n, "won": count["won"], "won_per_100_cards": 100*count["won"]/n if n else None, "range_per_100_cards": n and [100*x for x in wilson(count["won"], n)] or None, "expected_wins": sum(r["stated"] for r in rows if r["state"] in DONE),
            "calibration": calibration(rows), "scheduled_days": over, "won_per_100_scheduled_days": 100*count["won"]/over if over else None,
            "missed": {k: sum(r["missed"] == k for r in rows) for k in ("one score", "both scores", "not together")},
            "paper": {"staked": 100*n, "returned": back, "return_per_100": back/n if n else None, "longest_losing_run": longest_loss(done.values())},
            "against": compared(root, done, found), "comparisons": Q.tally(root, rows, lambda f, lines, issued: grade(f, lines, issued, found)["state"]), "forecasts": review(root, now, s), "history": rows[::-1]}


def update(root, now, s):
    """Grade and count. The record is written only when something in it changed."""
    if not W.days_of(root) and not any((C.folder(root)/"forecasts").glob("*.json")):
        return []
    found = Found(root, now)
    out, path = [*settle(root, now, found), *score_nights(root, now, found)], C.folder(root)/"scoreboard.json"
    new = board(root, now, found, s)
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
    for path in sorted((C.folder(root)/"scores").glob("*.json")):
        rec = W.forecasts(root, path.stem)
        if rec is None or night_scores(root, path.stem, rec) is None:
            out.append(f"scores/{path.stem} does not follow from its list of forecasts")
    return out
