"""Would V65 win more often if it chose its two matches at midnight? One private answer a day, beside the official pick.

V65 names its pair 30 to 54 hours ahead, when many matches have no prices yet, and locks the five lines at midnight. This
test waits. At Sydney midnight it looks at every match whose prices a lock would accept at that moment, takes the pair with
the highest chance for five lines, and writes it down once. V65's grid, V65's checks and V65's line rule are used unchanged,
so the two picks differ in one thing only: when the matches were chosen. **The official pick is never changed.**

Two rules, written down on 2 January 2027 before the first record:

* ``midnight``: always the best pair of midnight;
* ``switch``: V65's own pair, unless the best pair of midnight is at least ``MARGIN`` better, both worked out from the same
  midnight prices. When V65's own pair cannot be worked out then, this rule has no answer for the day.

Both are compared with V65's official card on the days on which both cards are won or lost. A record that missed its time is
never made later, and no replay is counted. Files: ``data/v65_1/midnight/<day>.json``. Off: ``"midnight": "off"`` under
``"parts"`` in ``data/v65_1/switch.json``.
"""
from pathlib import Path

import v47_pro_five as V
import v59_owner_pair as owner
import v65_1_config as config
import v65_1_select as select
import v65_double as v65
from v64_worker import intact, once, read, seal

VERSION = "v65.1-midnight-1"
FIRST = "2027-01-03"                      # the first Sydney day of the record
MARGIN = .01                              # one percentage point: what "clearly better" means for the ``switch`` rule
REVIEW = 60                               # settled days on which the two picks differ, before anything is said about the difference
DONE, WAITING, MISSED, DUE = "done", "waiting", "missed", "due"
BAD = (*V.BAD, IndexError, StopIteration)


def path(root, day):
    return config.folder(root) / "midnight" / f"{day}.json"


def state(root, day, now):
    """``done``, ``waiting`` for midnight, ``due``, or ``missed`` for good."""
    start = owner.midnight(day)
    if path(root, day).exists():
        return DONE
    if str(day) < FIRST or now > start + config.LATEST:
        return MISSED
    return DUE if now >= start + config.STORE_WAIT else WAITING


def due_at(root, day, now):
    """When the day's record can be made, or None."""
    got = state(root, day, now)
    return owner.midnight(day) + config.STORE_WAIT if got == WAITING else now + config.AGAIN if got == DUE else None


def _ids(fixtures):
    return {str(f["fixture_id"]) for f in fixtures or ()}


def _card(rows, day):
    """{fixtures, lines, coverage} of two worked-out matches, with the line rule the official lock uses. None: no five lines."""
    a, b = select.ordered(*rows)
    found = v65.published_five([{"grid": q.tolist()} for q in select.grids([a, b])], str(day))
    return found and {"fixtures": [a["fixture"], b["fixture"]], "lines": [list(x) for x in found[1]], "coverage": round(float(found[0]), 9)}


def _switch(card, early):
    """Does the ``switch`` rule leave V65's pair? None when the two cannot be compared."""
    if not card or not early or early["coverage"] is None:
        return None
    return _ids(card["fixtures"]) != _ids(early["fixtures"]) and card["coverage"] >= early["coverage"] + MARGIN


def make(root, day, early_pair, clock):
    """(the sealed record, was there time for every match) from what had been received by midnight. Writes nothing."""
    cutoff = owner.midnight(day)
    rows, report = select.evaluate(root, cutoff, day, after=cutoff + config.FIRST_AFTER_MIDNIGHT)
    found, by_id = select.choose(rows, report), {str(r["fixture"]["fixture_id"]): r for r in rows}
    chosen = [by_id[i] for i in _ids(found["pair"])]
    card = _card(chosen, day) if len(chosen) == 2 else None
    early = None
    if early_pair:
        mine = [by_id[i] for i in sorted(_ids(early_pair)) if i in by_id]
        same = _card(mine, day) if len(mine) == 2 else None
        early = {"fixtures": [{k: f.get(k) for k in select.KEEP} for f in early_pair], "coverage": same and same["coverage"]}
    keep = sorted(_ids(found["pair"]) | (_ids(early_pair) & set(by_id)))
    return seal({"version": VERSION, "day": str(day), "cutoff": cutoff.isoformat(), "official": False, "research_only": True, "margin": MARGIN,
                 "card": card, "why": None if card else found["why"] or "no five proper lines", "early": early, "same_pair": bool(card and early) and _ids(card["fixtures"]) == _ids(early["fixtures"]),
                 "switch": _switch(card, early), "matches": [by_id[i] for i in keep], "next": ((found["rules"].get(config.CHOICE) or {}).get("next")),
                 "counts": {k: report[k] for k in ("listed", "worked_out", "without_v64", "pairs_possible", "reasons")}, "made": clock().isoformat()}), report["complete"]


def step(root, day, clock, early_pair):
    """Make the day's record when it is due. Returns its state in a word."""
    got = state(root, day, clock())
    if got != DUE:
        return got
    if not early_pair and clock() < owner.midnight(day) + 3*config.AGAIN:
        return "waiting for V65's own pair"
    rec, complete = make(root, day, early_pair, clock)
    if not complete:
        return "not finished in time, tried again"
    if not rec["card"] and clock() + config.AGAIN <= owner.midnight(day) + config.LATEST:
        return f"waiting for stored data: {rec['why']}"      # an answer received before midnight can reach the archive minutes later
    if clock() > owner.midnight(day) + config.LATEST or rec["card"] and V.utc(rec["made"]) >= _first(rec["card"]["fixtures"]):
        return MISSED
    once(path(root, day), rec)
    return DONE


def _first(fixtures):
    return min(V.utc(f["kickoff_utc"]) for f in fixtures)


def valid(rec, day=None):
    """Times, prices, lines, chances and the switch worked out again from the record's own grids."""
    try:
        if not (intact(rec) and rec["version"] == VERSION and rec["official"] is False and rec["margin"] == MARGIN and (day is None or rec["day"] == str(day)) and rec["day"] >= FIRST):
            return False
        cutoff, card, early = V.utc(rec["cutoff"]), rec["card"], rec["early"]
        by_id = {str(r["fixture"]["fixture_id"]): r for r in rec["matches"]}
        if cutoff != owner.midnight(rec["day"]) or not cutoff <= V.utc(rec["made"]) <= cutoff + config.LATEST:
            return False
        if any(V.utc(r["cutoff"]) != cutoff or max(V.utc(r["newest_update"]), V.utc(r["newest_receipt"])) > cutoff or r["bookmakers"] < config.MIN_BOOKS for r in by_id.values()):
            return False
        if card and (V.utc(rec["made"]) >= _first(card["fixtures"]) or not select.distinct(*card["fixtures"]) or _card([by_id[i] for i in _ids(card["fixtures"])], rec["day"]) != card):
            return False
        if early and early["coverage"] is not None and _card([by_id[i] for i in _ids(early["fixtures"])], rec["day"])["coverage"] != early["coverage"]:
            return False
        return rec["switch"] == _switch(card, early) and rec["same_pair"] == (bool(card and early) and _ids(card["fixtures"]) == _ids(early["fixtures"])) and (card is None) == bool(rec["why"])
    except (*BAD, TypeError):
        return False


def faults(root):
    return [f"midnight/{p.name} fails its own check" for p in sorted((config.folder(root) / "midnight").glob("????-??-??.json")) if not valid(read(p), p.stem)]


# ------------------------------------------------------------------ the record

def board(root, now, finals, picks, graded, sign):
    """The running record. ``picks``: the official cards as ``v65_1_record.decisions`` grades them. ``graded`` and ``sign``: its own functions."""
    official = {p["day"]: p for p in picks if p["track"] == "official" and p["engine"] == "V65"}
    days, out = [], {"version": VERSION, "first_day": FIRST, "margin": MARGIN, "research_only": True, "review_after": REVIEW, "damaged": 0}
    for file in sorted((config.folder(Path(root)) / "midnight").glob("????-??-??.json")):
        rec = read(file)
        if not valid(rec, file.stem):
            out["damaged"] += 1
            continue
        card, theirs = rec["card"], official.get(file.stem) or {}
        row = {"day": file.stem, "state": "no pair", "why": rec["why"], "matches": [], "chance": card and card["coverage"], "lines": card and card["lines"], "scores": [], "hit": None, "same_pair": rec["same_pair"],
               "switch": rec["switch"], "early_chance_at_midnight": rec["early"] and rec["early"]["coverage"], "official": {k: theirs.get(k) for k in ("state", "matches", "chance", "hit")}}
        if card:
            got, scores = graded(root, card["fixtures"], rec["made"], finals, now)
            row.update(state=got, scores=scores, matches=[f"{f['home_team']} v {f['away_team']}" for f in card["fixtures"]], hit=scores in card["lines"] if got == "verified" else None)
        days.append(row)
    both = [r for r in days if r["state"] == r["official"]["state"] == "verified"]
    rules = {}
    for name in ("midnight", "switch"):
        # The rule that stays with V65's pair has V65's own card on that day, so nothing can be gained or lost there.
        use = [(r, name == "midnight" or r["switch"]) for r in both if name == "midnight" or r["switch"] is not None]
        mine = [(r["hit"] if moved else r["official"]["hit"], r["official"]["hit"], r["chance"] if moved else r["official"]["chance"], r["official"]["chance"]) for r, moved in use]
        gained, lost = sum(a and not b for a, b, *_ in mine), sum(b and not a for a, b, *_ in mine)
        rules[name] = {"days": len(mine), "left_V65s_pair": sum(bool(moved) and not r["same_pair"] for r, moved in use), "hits": sum(a for a, *_ in mine), "official_hits": sum(b for _, b, *_ in mine),
                       "expected": round(sum(x[2] for x in mine), 4), "official_expected": round(sum(x[3] for x in mine), 4), "gained": gained, "lost": lost, "p": sign(gained, lost)}
    return {**out, "records": len(days), **{k.replace(" ", "_"): sum(r["state"] == k for r in days) for k in ("verified", "pending", "void", "no pair")}, "rules": rules,
            "says": "Not proven. V65 keeps naming its pair early." if rules["midnight"]["left_V65s_pair"] < REVIEW else "Enough days for a first look. Only the owner decides.", "days": days[::-1]}


def report(b, table):
    """The part of the shadow report. ``table``: the report's own table writer."""
    out = ["## V65's pair chosen at midnight instead of two days ahead", "",
           f"A private test from {b['first_day']}. The official pick never changes. `switch` leaves V65's pair only for one that is at least {100*b['margin']:.0f} percentage point better at midnight. {b['says']}", "",
           f"{b['records']} records: {b['verified']} finished, {b['pending']} pending, {b['void']} void, {b['no_pair']} without a pair.", ""]
    out += table(("Rule", "Days beside V65", "Other pair", "Hits", "V65 hits", "Expected", "V65 expected", "Gained", "Lost"),
                 [(k, r["days"], r["left_V65s_pair"], r["hits"], r["official_hits"], r["expected"], r["official_expected"], r["gained"], r["lost"]) for k, r in b["rules"].items()])
    if b["days"]:
        pct = lambda x: "" if x is None else f"{100*x:.1f}%"                                          # noqa: E731
        out += table(("Day", "Midnight pair", "Chance", "V65's pair at midnight", "Same pair", "Switch", "Result"),
                     [(r["day"], " and ".join(r["matches"]) or r["why"], pct(r["chance"]), pct(r["early_chance_at_midnight"]), "yes" if r["same_pair"] else "no", {True: "yes", False: "no", None: "cannot say"}[r["switch"]],
                       {True: "hit", False: "miss"}.get(r["hit"], r["state"])) for r in b["days"][:30]])
    return out
