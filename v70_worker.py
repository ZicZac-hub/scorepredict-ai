"""V70's own worker: a testing engine beside the official one. See ``V70_TESTING.md``.

    python v70_worker.py                     one pass: what is due now
    python v70_worker.py --watch 290         pass after pass, for the workflow
    python v70_worker.py --check             verify every saved record; an error code when one fails
    python v70_worker.py --status            what is saved and what comes next, without writing
    python v70_worker.py --bookmakers "Bet365, Unibet"     change the owner's list of bookmakers, from the next look on
    python v70_worker.py --leagues "39, 40"  change the leagues a card may come from: the whole new list, by the provider's numbers

The first pass seals the settings and the comparison rules. It sends no request to a provider, an AI service or Telegram, and needs no key
for one. It writes only below ``data/v70``, publishes only that folder, and opens no forecast of V65 to V69. ``v70_results`` opens the
other engines' card of a day after V70's own is sealed and settled.

What counts as evidence is decided by ``v70_validation`` (version 2), for every record from the moment ``data/v70/validation.json`` names.
"""
import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import time

import numpy as np

import v69_model as N
import v70_compare as Q
import v70_config as C
import v70_data as D
import v70_model as M
import v70_risk as K
import v70_validation as V

ROOT = Path(__file__).resolve().parent/"data"
PLACE = f"data/{C.DIR}"
CODE = C.code_mark()                         # of the code this process runs, also when newer files arrive beside it
PAUSE = 300                                  # seconds between passes. A step that comes sooner wakes the loop by itself
TRIES = 5                                    # passes in a row that may fail before the job gives up
CLOSE, EXTRA = 1200, 1500                    # no hand-over within 20 minutes of a seal, for at most 25 minutes more
ONCE = ("decisions", "skips")
SEALED = ("settings", "protocol", "switch", "validation")
AGAIN = None                                 # in the workflow: fetches main once more right before a seal, so that the check sees the newest prices
OPEN = ("NS",)                               # the provider's word for "not started". A match without a fixed kickoff time is not enough for a seal


def _now():
    return datetime.now(timezone.utc)


# ------------------------------------------------------------------ one look at a day


def stale(root, day, at):
    """What is too old or missing at ``at``, in words. A Sydney day lies in two of the provider's dates, and both lists count."""
    import v67_select as S
    at, out = C.utc(at), []
    have = {date: seen for seen, date, _ in S.feeds(root, at)}
    for date in sorted({C.midnight(day).date().isoformat(), (C.midnight(C.later(day, 1)) - timedelta(seconds=1)).date().isoformat()}):
        if date not in have:
            out.append(f"there is no stored fixture list of {date}")
        elif at - have[date] > C.LIST_AGE:
            out.append(f"the fixture list of {date} is {(at - have[date]).total_seconds()/3600:.1f} hours old, more than 16")
    return out


def stale_results(root, at):
    newest = max((r[0] for r in D.history(root, at)), default=None)
    if newest is None:
        return ["there is no stored result"]
    age = C.utc(at) - C.stamp(newest)
    return [f"the newest stored result is {age.total_seconds()/3600:.1f} hours old, more than 24"] if age > C.RESULT_AGE else []


def fixture(f):
    return {"fixture_id": str(f["id"]), "kickoff_utc": C.stamp(f["ko"]).isoformat(), "home_team_id": str(f["h"]), "away_team_id": str(f["a"]), "home_team": f["home"], "away_team": f["away"],
            "league_id": f["l"], "league": f["league"], "country": f.get("country")}


def text(score):
    return f"{score[0]}-{score[1]}"


def plain(pair, use):
    """A pair of ``v69_model.choose`` in plain values."""
    return {"fixtures": [fixture(use[i]) for i in pair["matches"]], "lines": [[text(a), text(b)] for a, b, _ in pair["lines"]], "chances": [c for *_, c in pair["lines"]], "coverage": sum(c for *_, c in pair["lines"])}


def priced(pair, lists):
    """What the bookmaker offers for the five lines: the odds of each score, of each line, and when both lists arrived."""
    i, j = pair["matches"]
    book = pair["offer"]["bookmaker"]
    legs = [[lists[i][book][1][a], lists[j][book][1][b]] for a, b, _ in pair["lines"]]
    odds = [x*y for x, y in legs]
    return {"bookmaker": book, "odds": odds, "odds_of_each_score": legs, "odds_received": [lists[k][book][0].isoformat() for k in (i, j)], **money(pair_chances(pair), odds)}


def pair_chances(pair):
    return [c for *_, c in pair["lines"]]


def money(chances, odds):
    """Break-even win rate as the kit works it out (stakes set so that every line pays the same), and what $100 in five equal stakes is expected to return."""
    return {"needed_to_break_even": sum(1/o for o in odds), "expected_back_per_100": 100*sum(c*o for c, o in zip(chances, odds))/len(odds)}


def sources(use, q, pair):
    """Where the two forecasts of a pair come from, so that both score tables can be worked out again from the card alone."""
    return {"sources": [{k: use[i][k] for k in ("source", "main", "rates", "x")} for i in pair["matches"]], "grids": [q[i].tolist() for i in pair["matches"]]}


def table_of(source, shape=None, atlas=None):
    """The score table of one saved source."""
    return M.tables([source["main"]["prices"]], shape or M.shape())[0][0] if source["source"] == "prices" else N.score_tables([source["x"]], atlas or N.settings())[0][0]


def look(root, day, at, s):
    """One complete look at a day with what had been received by ``at``. Nothing is written.

    {"state": "card", "no card" or "failed", "why", "counts", "card", "forecasts"}. Only the state "card" may be sealed. When the stored
    results are older than 24 hours there is no football forecast that day, and the prices go on alone."""
    at, books, mine = C.utc(at), s["bookmakers"], {x["id"] for x in s["leagues"]}
    why, old = stale(root, day, at), stale_results(root, at)
    got = V.day(root, day, at, books, football=not old, mine=mine)
    here = [n for n, m in enumerate(got["matches"]) if m["f"]["l"] in mine]
    use, q = [got["matches"][n] for n in here], got["tables"][here]
    f = [m["f"] for m in use]
    lists = [m["seen"]["lists"] for m in use]
    counts = {**got["counts"], "usable_in_my_leagues": len(use), "with_my_bookmakers": sum(any(b in x for b in books) for x in lists)}
    found, passed = M.pairs(q, [x["h"] for x in f], [x["a"] for x in f], [x["ko"] for x in f], lists, books, at.timestamp(), 1 + C.NEXT_PAIRS)
    card = found[0] if found and sum(pair_chances(found[0])) >= C.LEAST_CHANCE else None       # it is the likeliest pair that can be bet on, so no other one reaches the limit either
    out = {"day": str(day), "cutoff": at.isoformat(), "bookmakers": books, "counts": counts, "refused": got["refused"], "history": V.received_late(root, at), "card": None, "forecasts": None if why or old else [logged(m) for m in got["matches"] if m["main"]]}
    try:                                         # other ways to choose, from the very same inputs. They are logged and change nothing here
        out["compare"], out["compare_pool"] = Q.cards(use, q, lists, books, at, fixture, text), [{"fixture_id": str(m["f"]["id"]), "league_id": m["f"]["l"], "source": m["source"], "main": m["main"], "x": None if m["main"] else m["x"]} for m in use]
    except Exception as exc:  # noqa: BLE001  a fault in a comparison must never cost the card
        out["compare_stopped"] = f"{type(exc).__name__}: {str(exc)[:200]}"
    if card:
        more = [{"matches": [f"{f[k]['home']} v {f[k]['away']}" for k in p["matches"]], "fixture_ids": [str(f[k]["id"]) for k in p["matches"]], "coverage": p["chance"], "bookmaker": p["offer"]["bookmaker"],
                 "lines": plain(p, f)["lines"], "similar": [(K.similar(use[k]["rates"], f[k]["l"]) or {}).get("all") for k in p["matches"]]} for p in found[1:]]
        body = {**plain(card, f), **priced(card, lists), **sources(use, q, card), "fixed_goals": M.fixed_goals(plain(card, f)["lines"]), "likelier_pairs_without_my_bookmakers": passed, "next_pairs": more}
        out["card"] = {**body, "validation": V.proof([use[i] for i in card["matches"]], body["lines"], body["bookmaker"]), "risk": K.report(body), "team_news": [K.news(root, x, at) for x in body["fixtures"]]}
        return {**out, "state": "failed" if why else "card", "why": why}
    failed = bool(why)
    if found:
        why.append("the likeliest pair with all five lines at " + " or ".join(books) + ", " + " and ".join(f"{f[i]['home']} v {f[i]['away']}" for i in found[0]["matches"])
                   + f", has a stated chance of {int(10000*sum(pair_chances(found[0])))/100:.2f}%. At least {100*C.LEAST_CHANCE:g}% is needed")
    elif len(use) < C.LEAST_MATCHES:
        why.append(f"only {len(use)} usable matches in the chosen leagues, at least {C.LEAST_MATCHES} are needed")
    else:
        why.append("no pair of two matches that start at least an hour later has all five lines at " + " or ".join(books) + " in the chosen leagues")
    if got["refused"] and len(use) < C.LEAST_MATCHES:
        why.append(f"{len(got['refused'])} matches in the chosen leagues were left out because their prices failed a check, for example {got['refused'][0]['match']}: {got['refused'][0]['why']}")
    return {**out, "state": "failed" if failed else "no card", "why": [*why, *old]}


# ------------------------------------------------------------------ sealing


def changed(root, card, at, books):
    """What no longer holds for both matches of this card at ``at``, in words. Its prices: ``v70_validation.moved``."""
    import v67_select as S
    at, out, found = C.utc(at), [], S.slate(root, at)[0]
    for f in card["fixtures"]:
        name, new = f"{f['home_team']} v {f['away_team']}", found.get(f["fixture_id"])
        if new is None:
            out.append(f"{name} is not in the newest fixture list")
        elif new["status"] == "TBD":
            out.append(f"{name} has no fixed kickoff time yet")
        elif new["status"] not in OPEN:
            out.append(f"{name} is no longer marked as not started ({new['status']})")
        elif any(fixture(new)[k] != f[k] for k in ("kickoff_utc", "home_team_id", "away_team_id")):
            out.append(f"{name} has another kickoff or other teams now")
    if card["bookmaker"] not in books:
        out.append(f"{card['bookmaker']} is no longer in the list of bookmakers")
    return out


def score(x):
    h, a = x.split("-")
    return int(h), int(a)


def first_kickoff(fixtures):
    return min(C.utc(f["kickoff_utc"]) for f in fixtures)


def closed(root, day):
    """Is there a sealed card or a sealed "no card" for this day? A damaged one counts too: it is never replaced."""
    return any(C.path_of(root, kind, day).exists() for kind in ONCE)


def seal_card(root, day, found, s, clock, route):
    """Write the day's one card. (True, None) or (False, why not). A second writer finds the file and changes nothing."""
    if closed(root, day):
        return False, "this day is sealed already"
    card, at = found["card"], C.utc(clock())
    moved = V.moved(root, card, at)
    found["moved"] = moved
    why = [*stale(root, day, at), *changed(root, card, at, s["bookmakers"]), *(f"{x['match']}: {w}" for x in moved for w in x["why"])]
    first = first_kickoff(card["fixtures"])
    if at > first - C.LAST_SEAL:
        why.append("the first kickoff is too close")
    if at >= C.ends(day):
        why.append("it is past 4 am")
    if why:
        return False, "; ".join(why)
    rec = C.seal({"day": str(day), "engine": "V70", "version": C.VERSION, "testing": True, "official": False, "route": route, "cutoff": found["cutoff"], "issued": at.isoformat(), "first_kickoff": first.isoformat(),
                  "counts": found["counts"], **card, "my_bookmakers": s["bookmakers"], "my_leagues": [x["id"] for x in s["leagues"]], "least_chance": C.LEAST_CHANCE, "settings_sha256": s["sha256"], "code": CODE, "revision": os.environ.get("GITHUB_SHA")})
    wrong = faults(rec)
    if wrong:
        return False, "the card failed its own check: " + "; ".join(wrong)
    return (True, None) if C.write(root, C.path_of(root, "decisions", day), rec, once=True) else (False, "another writer was first")


def faults(rec):
    """Everything that is wrong with a sealed card, worked out again from the card alone. An empty list: it is genuine."""
    out = []
    try:
        if not C.intact(rec):
            return ["its checksum is wrong"]
        day, fixtures, lines = rec["day"], rec["fixtures"], rec["lines"]
        cutoff, issued, first = C.utc(rec["cutoff"]), C.utc(rec["issued"]), first_kickoff(fixtures)
        if rec["engine"] != "V70" or rec["official"] is not False or rec["testing"] is not True:
            out.append("it is not marked as V70's test")
        if len(fixtures) != 2 or len({f["fixture_id"] for f in fixtures}) != 2 or len({f[k] for f in fixtures for k in ("home_team_id", "away_team_id")}) != 4:
            out.append("it needs two matches and four different teams")
        if any(C.sydney_day(f["kickoff_utc"]) != day for f in fixtures):
            out.append("a match is not on this Sydney day")
        if any(f["league_id"] not in rec["my_leagues"] for f in fixtures):
            out.append("a match is not from the owner's leagues")
        if rec["coverage"] < rec["least_chance"] or rec["version"] == C.VERSION and rec["least_chance"] != C.LEAST_CHANCE:
            out.append("its stated chance is below the limit, or its limit is not the sealed one")
        if len(lines) != C.LINES or len({tuple(x) for x in lines}) != C.LINES:
            out.append("it needs five different lines")
        if not cutoff <= issued <= first - C.LAST_SEAL or first < cutoff + C.LEAD or C.utc(rec["first_kickoff"]) != first:
            out.append("its times do not fit")
        if not (C.midnight(day) <= cutoff and issued < C.ends(day) if rec["route"] != "early" else C.early(day) <= cutoff < C.midnight(day) and first < C.one_am(day)):
            out.append("it was not sealed in its time")
        grids = [np.array(g, float) for g in rec["grids"]]
        if len(grids) != 2 or len(rec["sources"]) != 2 or any(g.shape != (N.CELLS, N.CELLS) or not np.isfinite(g).all() or abs(g.sum() - 1) > 1e-6 for g in grids):
            return [*out, "a score table cannot be used"]
        again = N.five_lines(*grids)
        if [[text(a), text(b)] for a, b, _ in again] != lines or max(abs(c - x) for (*_, c), x in zip(again, rec["chances"])) > 1e-12 or abs(sum(rec["chances"]) - rec["coverage"]) > 1e-12:
            out.append("its lines are not the five likeliest of its own score tables")
        if any(np.abs(table_of(x) - g).max() > 1e-9 for x, g in zip(rec["sources"], grids)):
            out.append("a score table does not follow from its prices or from V69's numbers")
        if any(main_faults(x["main"], cutoff) for x in rec["sources"] if x["source"] == "prices"):
            out.append("its match-result and goal prices are not Bet365's from the right time")
        if rec["bookmaker"] not in rec["my_bookmakers"] or any(not cutoff - C.ODDS_AGE <= C.utc(x) <= cutoff for x in rec["odds_received"]) or any(issued - C.utc(x) > C.ODDS_AGE for x in rec["odds_received"]):
            out.append("its odds are not from the owner's bookmaker and the right time")
        if any(not x > 1 for leg in rec["odds_of_each_score"] for x in leg) or any(abs(x*y - o) > 1e-9 for (x, y), o in zip(rec["odds_of_each_score"], rec["odds"])) or len(rec["odds"]) != C.LINES:
            out.append("its odds do not fit together")
        if any(abs(v - rec[k]) > 1e-9 for k, v in money(rec["chances"], rec["odds"]).items()):
            out.append("its break-even rate or return is wrong")
        if rec["counts"]["usable_in_my_leagues"] < C.LEAST_MATCHES:
            out.append("the day had too few usable matches")
    except (*C.BAD, StopIteration) as exc:
        out.append(f"it cannot be read ({type(exc).__name__})")
    return out + V.faults(rec)


def main_faults(main, cutoff):
    """Are these not Bet365's two markets, received in the 12 hours before the look?"""
    return main["bookmaker"] != D.PRICE_BOOK or M.chances(main["prices"]) is None or not cutoff - C.ODDS_AGE <= C.utc(main["received"]) <= cutoff or C.utc(main["updated"]) > C.utc(main["received"])


def skip_faults(rec):
    try:
        if not C.intact(rec):
            return ["its checksum is wrong"]
        out = [] if rec["engine"] == "V70" and rec["state"] == "no card" and rec["why"] else ["it does not say why there is no card"]
        return out + ([] if C.utc(rec["issued"]) >= C.ends(rec["day"]) else ["it was written before 4 am"])
    except C.BAD as exc:
        return [f"it cannot be read ({type(exc).__name__})"]


def saved(root, day):
    """("card", record), ("no card", record), ("damaged", None) or (None, None). A damaged record is never shown, graded or replaced."""
    for kind, name, test in (("decisions", "card", faults), ("skips", "no card", skip_faults)):
        path = C.path_of(root, kind, day)
        if path.exists():
            rec = C.read(path)
            return ("damaged", None) if test(rec) or rec["day"] != str(day) or V.unmarked(root, rec) else (name, rec)
    return None, None


# ------------------------------------------------------------------ the forecasts of single matches, V70 beside V69


def logged(m):
    """One match of the night's list: what both engines need to work out their whole score table again."""
    return {**fixture(m["f"]), "main": m["main"], "x": m["x"]}


def seal_forecasts(root, day, found, s, clock):
    """Write the night's list once: every priced senior match that has not started. True when it was written."""
    at = C.utc(clock())
    if found["forecasts"] is None or not C.midnight(day) <= C.utc(found["cutoff"]) or at >= C.ends(day):
        return False
    rows = [m for m in found["forecasts"] if C.utc(m["kickoff_utc"]) > at]
    rec = C.seal({"day": str(day), "engine": "V70", "version": C.VERSION, "testing": True, "official": False, "cutoff": found["cutoff"], "issued": at.isoformat(), "matches": rows, "validation": {"version": V.VERSION, "manifest": V.MARK}, "settings_sha256": s["sha256"], "code": CODE,
                  "revision": os.environ.get("GITHUB_SHA")})
    return not forecast_faults(rec) and C.write(root, C.path_of(root, "forecasts", day), rec, once=True)


def forecast_faults(rec):
    """Everything that is wrong with a night's list of forecasts."""
    out = []
    try:
        if not C.intact(rec):
            return ["its checksum is wrong"]
        day, cutoff, issued = rec["day"], C.utc(rec["cutoff"]), C.utc(rec["issued"])
        if rec["engine"] != "V70" or rec["official"] is not False:
            out.append("it is not marked as V70's test")
        if not C.midnight(day) <= cutoff <= issued < C.ends(day):
            out.append("it was not sealed in its time")
        if len({m["fixture_id"] for m in rec["matches"]}) != len(rec["matches"]):
            out.append("a match is in it twice")
        for m in rec["matches"]:
            if C.sydney_day(m["kickoff_utc"]) != day or C.utc(m["kickoff_utc"]) <= issued:
                out.append(f"match {m['fixture_id']} is not on this day or had started")
            if main_faults(m["main"], cutoff) or rec.get("validation") and V.timing(C.utc(m["main"]["updated"]), C.utc(m["main"]["received"]), cutoff):
                out.append(f"match {m['fixture_id']} has no Bet365 prices from the right time")
            if m["x"] is not None and (len(m["x"]) != 18 or not np.isfinite(m["x"]).all()):
                out.append(f"match {m['fixture_id']} has V69 numbers that cannot be used")
    except C.BAD as exc:
        out.append(f"it cannot be read ({type(exc).__name__})")
    return out


def forecasts(root, day):
    """The genuine list of a night, or None."""
    rec = C.read(C.path_of(root, "forecasts", day))
    return rec if rec is not None and not forecast_faults(rec) and rec["day"] == str(day) and not V.unmarked(root, rec) else None


# ------------------------------------------------------------------ the evening and the night


def notes(root, day):
    """The day's open file: the newest preview and every look so far. It is no card, and a damaged one is started again."""
    rec = C.read(C.path_of(root, "previews", day))
    return rec if C.intact(rec) and rec.get("day") == str(day) else {"day": str(day), "looks": []}


def phase(day, now):
    return "preview" if now < C.early(day) else "early" if now < C.midnight(day) else "night"


def next_look(day, now, looks):
    """When the next look at this open day is due. At or before ``now``: now."""
    now = C.utc(now)
    last = C.utc(looks[-1]["at"]) if looks else None
    failed = bool(looks) and looks[-1]["state"] == "failed"
    what = phase(day, now)
    start = C.opens(day) + timedelta(hours=int((now - C.opens(day))/timedelta(hours=1))) if what == "preview" else C.early(day) if what == "early" else C.midnight(day)
    if last is None or last < start:
        return start
    soon = last + C.RETRY if failed or what == "night" else None
    after = start + timedelta(hours=1) if what in ("preview", "early") else C.ends(day)
    return min(soon, after) if soon else after


def cutoff(day, now):
    """The moment a look stands for. At 11 pm and at midnight it is the full hour itself, so that nothing that arrived a few seconds
    later can count and a match that starts exactly an hour after it can. A later look stands for its own moment."""
    now = C.utc(now)
    start = {"early": C.early(day), "night": C.midnight(day)}.get(phase(day, now))
    return start if start and now - start < C.RETRY else now


def waiting_for(root, day, now):
    """(is the day's card still open?, is the night's list of match forecasts still to be made?)"""
    return not closed(root, day), phase(day, C.utc(now)) == "night" and not C.path_of(root, "forecasts", day).exists()


def work(root, day, s, clock):
    """The look that is due at the open day, and the seals when it is time. Returns what happened, in words, or None."""
    now = C.utc(clock())
    rec = notes(root, day)
    what, at = phase(day, now), cutoff(day, now)
    card_open, list_open = waiting_for(root, day, now)
    changed_rules = what == "preview" and bool(rec["looks"]) and rec["looks"][-1].get("settings") != s["sha256"]         # a preview of the old list would mislead him for up to an hour
    other_code = what == "preview" and bool(rec["looks"]) and rec.get("code") != CODE                                 # a preview of older code is made again once, and the looks say so
    if not (card_open or list_open) or next_look(day, now, rec["looks"]) > now and not (changed_rules or other_code):
        return None
    found, sealed, listed = {"day": str(day), "cutoff": at.isoformat(), "bookmakers": s["bookmakers"], "counts": {}, "card": None, "forecasts": None}, False, False
    try:
        found = look(root, day, at, s)
        early = what == "early" and found["card"] and first_kickoff(found["card"]["fixtures"]) < C.one_am(day)
        if card_open and found["state"] == "card" and (what == "night" or early):
            found["card"]["prices_fetched_again"] = fetched_again()
            sealed, why = seal_card(root, day, found, s, clock, "early" if early else "midnight" if at == C.midnight(day) else "retry")
            if not sealed and not closed(root, day):
                found = {**found, "state": "failed", "why": [why], **({"card": None, "dropped": {k: v for k, v in found["card"].items() if k not in ("grids", "sources")}} if found.get("moved") else {})}
        listed = list_open and seal_forecasts(root, day, found, s, clock)
        if card_open and found.get("compare") and (sealed or what == "night"):        # once: with the card, or with the first look of a night that has none yet
            kept = Q.record(day, {**found, "card": found["card"] or found.get("dropped")}, C.utc(clock()), CODE, os.environ.get("GITHUB_SHA"))
            if kept and not Q.faults(kept, day):
                C.write(root, C.path_of(root, "comparisons", day), kept, once=True)
    except Exception as exc:  # noqa: BLE001  whatever went wrong: it is written down, and tried again in ten minutes
        found = {**found, "state": "failed", "why": [f"the look stopped with an error: {type(exc).__name__}: {str(exc)[:200]}"]}
    row = {"at": now.isoformat(), "cutoff": at.isoformat(), "phase": what, "state": found["state"], "why": found["why"], "settings": s["sha256"], "code": CODE, "validation": V.VERSION,
           **({"pair": [x["fixture_id"] for x in (found["card"] or found.get("dropped"))["fixtures"]], "coverage": (found["card"] or found.get("dropped"))["coverage"]} if found["card"] or found.get("dropped") else {}), **({"moved": found["moved"]} if found.get("moved") else {}), **({} if card_open else {"only": "match forecasts"})}
    shown = {k: v for k, v in found.items() if k not in ("forecasts", "compare", "compare_pool")} if card_open else {k: v for k, v in rec.items() if k not in ("looks", "sha256")}          # a locked card's preview stays as it was
    C.write(root, C.path_of(root, "previews", day), C.seal({**shown, "locked": False, "label": "not locked, can change", "made": C.utc(clock()).isoformat(), "code": CODE, "sealed": sealed or not card_open, "looks": [*rec["looks"], row]}))
    did = "card sealed" if sealed else found["state"] + (" (" + "; ".join(found["why"]) + ")" if found["why"] else "") if card_open else "the card was sealed before"
    return f"{day}: {did}" + (", match forecasts sealed" if listed else "")


def fetched_again():
    """Were main's newest prices fetched between the look and the seal? When GitHub does not answer, the stored ones are compared and their ages still count."""
    if AGAIN is None:
        return None
    try:
        AGAIN()
        return True
    except RuntimeError as exc:
        print(f"::warning::right before the seal: {exc}", flush=True)
        return False


def close(root, s, now):
    """Seal "no card" for every day since the first one whose night is over without a card. It is never filled in later."""
    now, out, day = C.utc(now), [], s["first_day"]
    while C.ends(day) <= now:
        if not closed(root, day):
            rec = notes(root, day)
            night = [x for x in rec["looks"] if x["phase"] == "night"]
            first = {}
            for x in night:
                for w in x["why"]:
                    first.setdefault(w, f"{C.utc(x['cutoff']).astimezone(C.SYDNEY):%H:%M}")
            why = [w if len(first) == 1 else f"at {at}: {w}" for w, at in first.items()]                   # several reasons: each with the first look that gave it
            why = [*why[:1], *why[1:][-3:]] or ["V70 made no look between midnight and 4 am: it was off, or its job did not run"]
            made = C.write(root, C.path_of(root, "skips", day), C.seal({"day": day, "engine": "V70", "version": C.VERSION, "testing": True, "official": False, "state": "no card", "issued": now.isoformat(), "why": why, "validation": {"version": V.VERSION, "manifest": V.MARK},
                                                                       "looks": rec["looks"], "counts": rec.get("counts") or {},
                                                                       "my_bookmakers": s["bookmakers"], "settings_sha256": s["sha256"], "code": CODE, "revision": os.environ.get("GITHUB_SHA")}), once=True)
            if made:
                out.append(f"{day}: no card")
        day = C.later(day, 1)
    return out


def next_step(root, s, now):
    """The next look or the end of the night, or None when nothing is open. Grading has no moment of its own."""
    now = C.utc(now)
    day = C.open_day(now)
    if day and day >= s["first_day"]:
        card_open, list_open = waiting_for(root, day, now)
        if card_open or list_open:
            return next_look(day, now, notes(root, day)["looks"])
        if now < C.midnight(day):                # the card was sealed at 11 pm. The night's list is made at midnight
            return C.midnight(day)
    day = max(C.later(C.sydney_day(now), 1), s["first_day"])
    return C.opens(day) if C.opens(day) > now else C.opens(C.later(day, 1))


def run(root=ROOT, clock=_now, env=None):
    """One pass. (what happened, the next timed step), or (None, None) when V70 is switched off."""
    root, env = Path(root), os.environ if env is None else env
    if C.mode(root, env) == "off":
        return None, None
    import v70_results as R
    out = {}
    if not C.begun(root):                        # the first pass after the release. Later a missing file is a fault, never a new start
        out["started"] = f"the first card can be for {start(root, [D.PRICE_BOOK], clock())['first_day']}"
    s = C.settings(root)
    C.protocol(root)
    wrong = C.kit_problems()
    if wrong:
        raise ValueError("; ".join(wrong))
    if V.since(root) is None and V.begin(root, clock()):
        out["validation"] = f"{V.VERSION} is in force"
    day = C.open_day(clock())
    if day and day >= s["first_day"]:
        out["look"] = work(root, day, s, clock)
    out["closed"] = close(root, s, clock())
    try:
        out["graded"] = R.update(root, clock(), s)
    except Exception as exc:  # noqa: BLE001  a fault in the counting must never keep a sealed card from being published
        out["grading_stopped"] = f"{type(exc).__name__}: {exc}"
    return {k: v for k, v in out.items() if v}, next_step(root, s, clock())


# ------------------------------------------------------------------ GitHub


def git(*args):
    """A command that hangs counts as one that failed: it is tried again, and the job goes on."""
    try:
        return subprocess.run(("git", *args), text=True, capture_output=True, timeout=240, check=False)
    except subprocess.TimeoutExpired:
        Path(".git/index.lock").unlink(missing_ok=True)      # a command that was cut off cannot tidy up, and every later one would be refused
        return subprocess.CompletedProcess(args, 124, "", "timeout")


def theirs(path):
    """Does main's version of this record win? ``path`` is the working tree's, which holds main's files here. A day that main has
    sealed stays as it is, whether with a card or without one, and so does a night's list of forecasts."""
    parts = Path(path).parts
    if len(parts) > 3 and parts[2] in ("forecasts", "comparisons"):
        return Path(path).exists()
    return len(parts) > 3 and parts[2] in ONCE and any(Path(PLACE, kind, parts[3]).exists() for kind in ONCE)


def ahead():
    """Our commits that main does not have: "" for none, None when git cannot say."""
    got = git("log", "--format=%H", "origin/main..HEAD")
    return None if got.returncode else got.stdout.strip()


def publish(tries=6):
    """Send ``data/v70`` alone on top of whatever main is now. True only after main holds it."""
    if not Path(PLACE).exists():
        return True
    if git("add", "--", PLACE).returncode:
        return False
    if git("diff", "--cached", "--quiet", "--", PLACE).returncode and git("commit", "-q", "-m", "data: V70 testing engine [skip ci]", "--", PLACE).returncode:
        return False
    if ahead() == "":
        return True                              # nothing new
    for attempt in range(1, tries + 1):
        if git("fetch", "-q", "origin", "main").returncode == 0:
            if ahead() == "":
                return True                      # nothing of ours is missing on main
            if not _on_top():
                return False
            if ahead() == "" or git("push", "-q", "origin", "HEAD:main").returncode == 0:
                return True
        time.sleep(3*attempt)
    return False


def _on_top():
    """Our records as one commit on top of main. Main's files win for every sealed day, ours for the rest. When main has another card of a
    day, our grade and our looks of that day belong to a card that does not exist, so they are dropped with it."""
    ours = git("rev-parse", "HEAD").stdout.strip()
    base = git("merge-base", "HEAD", "origin/main").stdout.strip()
    if not base:                                 # a clone without the common commit: what our own commits changed
        paths = git("log", "--format=", "--name-only", "--diff-filter=AM", "origin/main..HEAD", "--", PLACE).stdout
        paths = "\n".join(x for x in paths.splitlines() if x not in [f"{PLACE}/{name}.json" for name in SEALED] or git("cat-file", "-e", f"origin/main:{x}").returncode)
    else:
        paths = git("diff", "--name-only", "--diff-filter=AM", base, "HEAD", "--", PLACE).stdout
    mine = sorted({x for x in paths.splitlines() if x})
    if not ours or not mine:                     # git could not say what is ours: nothing is moved, and the next pass tries again
        return False
    if git("reset", "-q", "--hard", "origin/main").returncode:
        git("reset", "-q", "--hard", ours)
        return False
    lost = [Path(x) for x in mine if theirs(x)]               # decided before the first of ours arrives
    days, nights = ({p.name for p in lost if (p.parts[2] == "forecasts") == x} for x in (False, True))
    for path in [x for x in mine if not theirs(x) and not (Path(x).name in days and Path(x).parts[2] in ("results", "previews")) and not (Path(x).name in nights and Path(x).parts[2] == "scores")]:
        if git("checkout", "-q", ours, "--", path).returncode:
            git("reset", "-q", "--hard", ours)   # our records stay in this clone
            return False
    git("add", "--", PLACE)
    if git("diff", "--cached", "--quiet").returncode == 0:
        return True
    if git("commit", "-q", "-m", "data: V70 testing engine [skip ci]").returncode:
        git("reset", "-q", "--hard", ours)
        return False
    return True


def refresh(tries=4):
    for attempt in range(1, tries + 1):
        if git("pull", "-q", "--rebase", "origin", "main").returncode == 0:
            return
        git("rebase", "--abort")
        time.sleep(4*attempt)
    raise RuntimeError("main could not be refreshed before the pass")


def pause(left):
    """Seconds until the next pass. ``left``: seconds until the next step, or None."""
    return PAUSE if left is None else 15 if left <= 0 else min(PAUSE, max(left + 2, 10))


def may_stop(left, over):
    """May this run hand over now? A new run needs a few minutes to start, so not just before a look. ``left``: seconds until it."""
    return left is None or left > CLOSE or over > EXTRA


def watch(minutes):
    """``passes``, and whatever ends them: what is sealed is sent before this machine goes."""
    global AGAIN
    AGAIN = lambda: refresh(2)               # noqa: E731
    try:
        return passes(minutes)
    finally:
        AGAIN = None
        publish()


def passes(minutes):
    """Pass after pass. True when the time is over, or newer code is on main, and the next run should go on."""
    end, left, after, failed, broken = time.monotonic() + 60*minutes, None, None, 0, 0
    while True:
        try:
            refresh()
            failed = 0
        except RuntimeError as exc:              # the stored data is a few minutes older then. The age checks still hold
            failed += 1
            if failed > TRIES:
                raise
            print(f"::warning::{exc}", flush=True)
        if C.code_mark() != CODE and may_stop(left, time.monotonic() - end):
            print("a newer version is on main: the next run takes over", flush=True)
            return True
        try:
            did, after = run()
            broken = 0
        except Exception as exc:  # noqa: BLE001  one bad pass must not end the night: GitHub's timer can be hours late here
            broken += 1
            did = {"stopped_by": f"{type(exc).__name__}: {exc}"}                # the next step is still the one that the last good pass named
            print(f"::error::this pass stopped: {type(exc).__name__}: {exc}", flush=True)
            if broken > TRIES:
                raise
        if did is None:
            print("V70 is switched off", flush=True)
            return False
        print(json.dumps({"at": _now().isoformat(timespec="seconds"), "next": after and after.isoformat(), **did}, ensure_ascii=False), flush=True)
        if not publish():
            print("::warning::the records could not be published now, they stay for the next pass", flush=True)
        left = (after - _now()).total_seconds() if after else None
        wait = max(pause(left), 120) if broken else pause(left)
        if time.monotonic() + wait >= end and may_stop(left, time.monotonic() - end):
            return True
        time.sleep(wait)


# ------------------------------------------------------------------ checks, and what the owner may change


def days_of(root):
    """Every day with a sealed record, whatever state it is in."""
    return sorted({p.stem for kind in ONCE for p in (C.folder(root)/kind).glob("*.json")})


def check(root=ROOT, now=None):
    """Everything that is wrong with the saved records, in plain words. Reads only."""
    import v70_results as R
    root, now, out = Path(root), C.utc(now or _now()), C.kit_problems()
    if not C.begun(root):
        return out                               # not started yet
    for name, get in (("settings.json", C.settings), ("protocol.json", C.protocol), ("validation.json", V.since)):
        try:
            get(root)
        except (*C.BAD, OSError) as exc:
            out.append(str(exc) or f"{name} cannot be read")
    for day in days_of(root):
        try:
            there = [kind for kind in ONCE if C.path_of(root, kind, day).exists()]
        except ValueError:
            there = []
        if len(there) != 1:
            out.append(f"{day} needs exactly one sealed record")
            continue
        rec = C.read(C.path_of(root, there[0], day))
        wrong = (faults if there[0] == "decisions" else skip_faults)(rec)
        out += [f"{there[0]}/{day}: {x}" for x in wrong]
        if not wrong and V.unmarked(root, rec):
            out.append(f"{there[0]}/{day} does not say that it was checked with {V.VERSION}")
        if not wrong and rec["day"] != day:
            out.append(f"{there[0]}/{day} belongs to another day")
        if not wrong and C.utc(rec["issued"]) > now:
            out.append(f"{there[0]}/{day} comes from the future")
    for path in sorted((C.folder(root)/"forecasts").glob("*.json")):
        rec = C.read(path)
        wrong = forecast_faults(rec)
        out += [f"forecasts/{path.stem}: {x}" for x in wrong]
        if not wrong and V.unmarked(root, rec):
            out.append(f"forecasts/{path.stem} does not say that it was checked with {V.VERSION}")
        if not wrong and (rec["day"] != path.stem or C.utc(rec["issued"]) > now):
            out.append(f"forecasts/{path.stem} belongs to another day or comes from the future")
    for path in sorted((C.folder(root)/"comparisons").glob("*.json")):
        out += [f"comparisons/{path.stem}: {x}" for x in Q.faults(C.read(path), path.stem)]
    out += R.faults(root)
    if not out:
        s, day = C.settings(root), C.settings(root)["first_day"]
        while C.mode(root, {}) != "off" and C.ends(day) + timedelta(hours=8) <= now:          # a job that did not run has eight hours to say so
            if not closed(root, day):
                out.append(f"{day} has neither a card nor a \"no card\"")
            day = C.later(day, 1)
        if any(d < s["first_day"] for d in days_of(root)):
            out.append("there is a record of a day before V70's first day")
    return sorted(set(out))


def status(root=ROOT, now=None):
    root, now = Path(root), C.utc(now or _now())
    out = {"mode": C.mode(root), "check": check(root, now), "sealed": {d: saved(root, d)[0] for d in days_of(root)[-7:]}}
    try:
        s = C.settings(root)
        start = V.since(root)
        out["validation"] = {"version": V.VERSION, "in_force_since": start and start.isoformat(), "manifest": V.MARK, "code": CODE}
        out.update(bookmakers=s["bookmakers"], leagues=[f"{x['country']}: {x['league']}" for x in s["leagues"]], first_day=s["first_day"], next_step=next_step(root, s, now).isoformat())
    except ValueError as exc:
        out["settings"] = str(exc)
    return out


def known_books(root, now):
    """{name in small letters: the provider's spelling} of every bookmaker in the stored exact-score odds of today, tomorrow and the day after."""
    import v67_select as S
    want = {C.later(C.sydney_day(now), n) for n in range(3)}
    return {q["bookmaker"].casefold(): q["bookmaker"] for f in S.slate(root, now)[0].values() if f["day"] in want for q in D.quotes(root, f["id"]) if isinstance(q.get("bookmaker"), str)}


def change_books(root, names, now):
    """The owner's new list, checked against the names the provider uses. It counts from the next look on. A sealed card keeps its own."""
    s, known, asked = C.settings(root), known_books(root, now), C.clean_books(names)
    lost = [n for n in asked if n.casefold() not in known]
    if lost:
        raise ValueError(f"no stored exact-score odds of: {', '.join(lost)}. Names that can be used: {', '.join(sorted(known.values())) or 'none at the moment'}")
    books = C.clean_books(known[n.casefold()] for n in asked)
    if books != s["bookmakers"]:
        C.write(root, C.folder(root)/"settings.json", C.make_settings(books, s["first_day"], now, [*s["changes"], {"at": C.utc(now).isoformat(), "from": s["bookmakers"], "to": books}], s["leagues"]))
    return books


def change_leagues(root, numbers, now):
    """The whole new list of leagues, by the provider's numbers. A number that no stored fixture list and no known list names is refused."""
    import v67_select as S
    s = C.settings(root)
    known = {f["l"]: {"id": f["l"], "country": f.get("country") or "World", "league": f["league"]} for f in S.slate(root, now)[0].values() if N.senior(f.get("country"), f["league"], f["l"])}
    known.update({x["id"]: x for x in (*C.LEAGUES, *s["leagues"])})
    asked = [int(n) for n in numbers if str(n).strip()]
    lost = [str(n) for n in asked if n not in known]
    if lost:
        raise ValueError("unknown league numbers: " + ", ".join(lost))
    leagues, old = C.clean_leagues([known[n] for n in dict.fromkeys(asked)]), [x["id"] for x in s["leagues"]]
    new = [x["id"] for x in leagues]
    if new != old:
        C.write(root, C.folder(root)/"settings.json", C.make_settings(s["bookmakers"], s["first_day"], now, [*s["changes"], {"at": C.utc(now).isoformat(), "leagues_added": sorted({*new} - {*old}), "leagues_removed": sorted({*old} - {*new})}], leagues))
    return leagues


def start(root, books, now):
    """Once, by the first pass: the settings, the comparison rules and the switch. The first day is the first whose 6 pm preview is still ahead."""
    day = C.later(C.sydney_day(now), 1)
    day = day if C.opens(day) > C.utc(now) else C.later(day, 1)
    s = C.make_settings(books, day, now)
    if not C.write(root, C.folder(root)/"settings.json", s, once=True):
        raise ValueError("V70 was started before. Its settings stay as they are")
    C.write(root, C.folder(root)/"protocol.json", C.make_protocol(day, now, s["sha256"]), once=True)
    C.write(root, C.folder(root)/"switch.json", {"mode": "shadow", "note": "testing engine beside V65. off stops it"}, once=True)
    return s


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--root", type=Path, default=ROOT)
    p.add_argument("--watch", type=int, metavar="MINUTES")
    p.add_argument("--status", action="store_true")
    p.add_argument("--check", action="store_true")
    p.add_argument("--bookmakers", metavar="NAMES", help="the owner's bookmakers, separated by commas")
    p.add_argument("--leagues", metavar="NUMBERS", help="the leagues a card may come from, the whole list by the provider's numbers, separated by commas")
    p.add_argument("--publish", action="store_true", help="with --bookmakers or --leagues: send the change to main")
    args = p.parse_args(argv)
    if args.bookmakers is not None and args.leagues is not None:
        p.error("one change at a time: --bookmakers or --leagues")
    if args.check:
        wrong = check(args.root)
        print("\n".join(f"::error::{x}" for x in wrong) or "Every saved V70 record passed its check")
        latest = days_of(args.root)[-1:]
        if latest:
            kind, rec = saved(args.root, latest[0])
            print(f"Newest day {latest[0]}: {kind}" + (f", sealed {C.utc(rec['issued']).astimezone(C.SYDNEY):%d %b %Y %H:%M:%S} Sydney" if rec else ""))
        raise SystemExit(bool(wrong))
    if args.status:
        print(json.dumps(status(args.root), indent=1, ensure_ascii=False))
    elif args.bookmakers is not None or args.leagues is not None:
        try:
            if args.bookmakers is not None:
                print("V70's bookmakers are now: " + ", ".join(change_books(args.root, args.bookmakers.split(","), _now())))
            if args.leagues is not None:
                print("V70's leagues are now: " + ", ".join(f"{x['country']} {x['league']}" for x in change_leagues(args.root, args.leagues.split(","), _now())))
        except ValueError as exc:
            raise SystemExit(f"::error::Nothing was changed. {exc}") from None
        if args.publish and not publish():
            raise SystemExit("::error::The new list could not be sent to main. Please try again")
    elif args.watch is not None:
        again = watch(args.watch)
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
                f.write(f"again={'true' if again else 'false'}\n")
    else:
        did, after = run(args.root)
        print(json.dumps({"off": True} if did is None else {"next": after and after.isoformat(), **did}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
