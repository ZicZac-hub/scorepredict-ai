"""What V70 accepts as evidence, version 2. In force from the moment that ``data/v70/validation.json`` names.

The first version looked at the time a price was downloaded and not at the time the bookmaker had set it, read old lists back when a newer
one was bad, ignored a suspension or another kickoff in the exact-score list, and sealed a card when its prices had moved after the look.
The model, its frozen kit, the settings and every record from before stay as they are: this file stands in front of them.

* one answer of the provider counts for a match and a bookmaker: the newest that had been received. A bad one is never replaced by an older one;
* 12 hours before the look <= the bookmaker's own update <= our receipt <= the look, for every market and every exact score. Again at the seal;
* the same match: number, kickoff to the second, and where the answer says so its teams, league and season;
* a match without Bet365's main markets may have V69's football forecast. One whose markets are stale, suspended or faulty may not;
* at the seal the prices behind the card must be the ones it was made from. Otherwise there is another look at a later moment.

Reads only, and sends no request.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import re

import numpy as np

import v69_data as old
import v69_model as N
import v70_config as C
import v70_data as D
import v70_model as M
from v66_data import digest

VERSION = "v70-validation-2"
AGE = C.ODDS_AGE
BOOK = D.PRICE_BOOK
KINDS = {"1x2": M.RESULT, "over_under": M.GOALS}
GAPS = tuple(p + "_gaps" for p in D.PLACES)    # answers in which the exact scores were gone. Only this file reads them
STAMP = re.compile(r"^(\d{8}T\d{6})Z")
SHUT = ("suspended", "closed", "withdrawn", "blocked", "stopped", "in_play", "live")       # any of these in a market or a price: it cannot be used
BAD = (*C.BAD, OverflowError)
FILES = ("v70_validation.py", "v70_risk.py", "v70_worker.py", "v70_config.py", *sorted(C.KIT))
RULES = {"times": "12 hours before the look <= the bookmaker's update <= the receipt <= the look, for home/draw/away, over/under 2.5 and every exact score of the five lines. Both ages again at the seal",
         "newest": "the newest stored answer of a match decides. When it is damaged, stale, suspended, partial or about another match, no older one is read",
         "identity": "the match's number, its kickoff to the second, the bookmaker, the 90-minute market and the exact score. Teams, league and season where the answer names them",
         "fallback": "V69's football forecast only when Bet365 has no main markets for the match. Never when they failed a check",
         "seal": "the prices behind the card are compared with the newest ones. When they moved the card is dropped, and the whole day is looked at again at a later moment",
         "hours": 12}


def manifest(here=None):
    """{file: its checksum} of everything that decides a card. ``python v70_validation.py`` prints it."""
    here = Path(here or Path(__file__).parent)
    return {name: hashlib.sha256((here/name).read_bytes()).hexdigest() for name in FILES}


MANIFEST = manifest()                        # of the code this process runs
MARK = C.digest(MANIFEST)


# ------------------------------------------------------------------ since when

def path(root):
    return C.folder(root)/"validation.json"


def begin(root, now):
    """Once: from when on these rules are in force. Records from before keep the rules they were made with."""
    return C.write(root, path(root), C.seal({"version": VERSION, "engine": C.VERSION, "effective_from": C.utc(now).isoformat(), "rules": RULES, "manifest": MANIFEST,
                                             "before": "records from before this moment are read and checked with the rules they were made with"}), once=True)


def since(root):
    """The moment the rules came into force, None before it. A damaged file is an error and never a new start."""
    if not path(root).exists():
        return None
    rec = C.read(path(root))
    if not C.intact(rec) or rec.get("version") != VERSION:
        raise ValueError("data/v70/validation.json was changed by hand or belongs to other rules")
    return C.utc(rec["effective_from"])


def unmarked(root, rec):
    """Is this a new record that does not say it was checked with these rules?"""
    try:
        start = since(root)
        return start is not None and C.utc(rec["issued"]) >= start and (rec.get("validation") or {}).get("version") != VERSION
    except BAD:
        return True


# ------------------------------------------------------------------ one stored answer

def moment(value):
    """A stored time. One without its own offset is ambiguous, and refused."""
    if not isinstance(value, str) or len(value) < 16:
        raise ValueError("no time")
    return C.utc(value)


def timing(updated, received, at):
    """Why these two times cannot count at ``at``, or None."""
    if updated > received:
        return "its update is later than its receipt"
    if received > at:
        return "it was received after the look"
    if at - updated > AGE:
        return f"the bookmaker's update is {(at - updated).total_seconds()/3600:.1f} hours old, more than 12"
    return None


def shut(x):
    """The word for a market or a price that is not open, or None."""
    for word in SHUT:
        if x.get(word) not in (None, False, 0, "", "false", "False"):
            return word
    if x.get("active") in (False, 0, "false", "False"):
        return "not active"
    return None


def number(x):
    """A decimal price above 1, or None."""
    try:
        v = None if isinstance(x, (bool, str)) else float(x)
    except (TypeError, ValueError, OverflowError):
        return None
    return v if v is not None and math.isfinite(v) and v > 1 else None


class Answers:
    """The provider's stored answers about one match that had been received by ``at``, newest first. Files are opened only as far as needed."""

    def __init__(self, root, fid, at):
        self.at, self.fid, self.root, self.got, self.names = C.utc(at), str(fid), Path(root), [], []
        for place in (*D.PLACES, *GAPS):
            for p in (self.root/place/self.fid).glob("*.json"):
                named = STAMP.match(p.name)
                when = datetime.strptime(named[1], "%Y%m%dT%H%M%S").replace(tzinfo=timezone.utc) if named else None
                if when is None:
                    self._open(p, None)
                elif when <= self.at:
                    self.names.append((when, p))
        self.names.sort(key=lambda x: (x[0], str(x[1])))

    def _open(self, p, named):
        """(received, file, answer or None, why not)."""
        where = p.relative_to(self.root).as_posix()
        try:
            rec = json.loads(p.read_text(encoding="utf-8"))
            received = moment(rec["observed_at_utc"])
        except (OSError, *BAD):
            if named:
                self.got.append((named, where, None, "the newest stored answer cannot be read"))
            return
        if received > self.at:
            return
        why = None
        if named and abs(received - named) > timedelta(seconds=2):
            received, why = max(received, named), "the newest stored answer has another receipt time than its name"
        elif digest({k: v for k, v in rec.items() if k != "record_sha256"}) != rec.get("record_sha256"):
            why = "the newest stored answer was changed after it was saved"
        elif str(rec.get("fixture_id")) != self.fid:
            why = "the newest stored answer is about another match"
        self.got.append((received, where, None if why else rec, why))

    def newest(self, book):
        """(received, file, answer, why not) of the newest answer that can speak for this bookmaker, or None. Two different ones of the same moment are a conflict."""
        while True:
            known = sorted((g for g in self.got if g[2] is None or self._speaks(g[2], book)), key=lambda g: g[0], reverse=True)
            if self.names and (not known or self.names[-1][0] >= known[0][0] - timedelta(seconds=2)):      # one that is not opened yet may be newer
                when, p = self.names.pop()
                self._open(p, when)
                continue
            if not known:
                return None
            same = [g for g in known if g[0] == known[0][0]]
            if any(g[2] is None for g in same):
                return next(g for g in same if g[2] is None)
            if len({self._part(g[2], book) for g in same}) > 1:
                return same[0][0], same[0][1], None, "two stored answers of the same moment disagree"
            return same[0]

    @staticmethod
    def _speaks(rec, book):
        """An answer that was asked for other bookmakers only says nothing about this one."""
        return not (rec.get("query") or {}).get("bookmaker") or book in (rec.get("other_markets") or {}) or any(q.get("bookmaker") == book for q in rec.get("correct_score_market_quotes") or () if isinstance(q, dict))

    @staticmethod
    def _part(rec, book):
        """What it says about this bookmaker, as one text."""
        return json.dumps([(rec.get("other_markets") or {}).get(book), sorted((json.dumps([q.get("score"), q.get("decimal_odds"), q.get("updated_at_utc"), q.get("kickoff_utc"), q.get("suspended")], default=str) for q in rec.get("correct_score_market_quotes") or () if isinstance(q, dict) and q.get("bookmaker") == book))], sort_keys=True, default=str)


def other_match(rec, f):
    """Why this answer is not about the match in the fixture list, or None. ``match_identity`` is what the collector knew and what the provider said."""
    try:
        said = rec.get("match_identity") or {}
        for key, want in (("home_team_id", f["h"]), ("away_team_id", f["a"]), ("league_id", f["l"]), ("provider_league_id", f["l"]), ("season", f.get("season")), ("provider_season", f.get("season"))):
            if said.get(key) is not None and want is not None and str(said[key]) != str(want):
                return "the answer has other teams, or has them the other way round" if "team" in key else "the answer is about another competition or season"
        kickoff = C.stamp(f["ko"])
        times = {said[k] for k in ("kickoff_utc", "provider_kickoff_utc") if said.get(k)} | {q.get("kickoff_utc") for q in rec.get("correct_score_market_quotes") or () if isinstance(q, dict)}
        if any(moment(t) != kickoff for t in times):
            return "the answer has another kickoff than the fixture list"
        if moment(rec["observed_at_utc"]) >= kickoff:
            return "the answer was received after the kickoff"
    except BAD:
        return "the answer does not say clearly which match it is about"
    return None


# ------------------------------------------------------------------ the two kinds of prices

def main_of(rec, received, at):
    """("ok", main), ("missing", why) when Bet365 has no such markets, or ("failed", why) when it has them and they cannot be used."""
    offered = (rec.get("other_markets") or {}).get(BOOK)
    status = (rec.get("market_status") or {}).get(BOOK) or {}
    for kind in KINDS:
        if isinstance(status.get(kind), dict) and (shut(status[kind]) or set(KINDS[kind]) & set(status[kind].get("values") or ())):
            return "failed", f"{BOOK}'s {kind} market is {shut(status[kind]) or 'suspended'}"
    if not isinstance(offered, dict) or any(kind not in offered for kind in KINDS):
        return "missing", f"{BOOK} has no match-result and over/under prices in its newest answer"
    try:
        prices, updated = {}, []
        for kind, names in KINDS.items():
            x = offered[kind]
            if shut(x):
                return "failed", f"{BOOK}'s {kind} market is {shut(x)}"
            have = x["prices"]
            if kind == "over_under" and not any(n in have for n in names):
                return "missing", f"{BOOK} has no over/under 2.5 prices in its newest answer"
            prices[kind] = {n: number(have.get(n)) for n in names}
            if None in prices[kind].values():
                return "failed", f"{BOOK}'s {kind} market is incomplete or has a price that cannot be right"
            updated.append(moment(x["update_utc"]))
            why = timing(updated[-1], received, at)
            if why:
                return "failed", f"{BOOK}'s {kind} prices: {why}"
    except BAD:
        return "failed", f"{BOOK}'s main markets cannot be read"
    if M.chances(prices) is None:
        return "failed", f"{BOOK}'s main prices cannot be right together"
    return "ok", {"bookmaker": BOOK, "prices": prices, "received": received.isoformat(), "updated": min(updated).isoformat()}


def scores_of(rec, received, at, book):
    """({score: (odds, update)}, {why: how many}) of one bookmaker's exact scores in one answer. Every price is checked alone."""
    good, bad, twice = {}, {}, set()

    def no(why):
        bad[why] = bad.get(why, 0) + 1

    status = ((rec.get("market_status") or {}).get(book) or {}).get("correct_score") or {}
    for q in rec.get("correct_score_market_quotes") or ():
        if not isinstance(q, dict) or q.get("bookmaker") != book:
            continue
        try:
            s, price, word = tuple(q["score"]), number(q["decimal_odds"]), shut(q) or shut(status)
            if len(s) != 2 or any(type(v) is not int or v < 0 for v in s) or q.get("market") != "correct_score_90min" or str(q.get("fixture_id")) != str(rec["fixture_id"]) or q.get("provider") != "API-Football":
                no("another market, match or provider")
            elif word:
                no(f"{word}")
            elif price is None:
                no("a price that cannot be right")
            elif q.get("timestamp_basis") != "bookmaker_quote_updated_at":
                no("without the bookmaker's own time")
            elif moment(q["observed_at_utc"]) != received:
                no("with another receipt time than its answer")
            else:
                updated = moment(q["updated_at_utc"])
                why = timing(updated, received, at)
                if why:
                    no("the bookmaker's update is more than 12 hours old" if "hours old" in why else why)
                elif s in good and good[s] != (price, updated):
                    twice.add(s)
                else:
                    good[s] = price, updated
        except BAD:
            no("a price without a clear score or time")
    for s in twice:
        del good[s]
        no("two prices for one score")
    return good, bad


def loose(root, fid, at, book, after):
    """{score: odds or None} of a newer list in the two older archives. They keep no sealed answer, so they can stop a price and never give one."""
    root, found, newest = Path(root), [], {}
    for p in (*(root/"v24_market_catalog/fixtures"/str(fid)).glob("*.json"), *(root/"v21_sources").glob(f"API-Football_{fid}_*.json"), *(root/"v21_sources/versions").glob(f"API-Football_{fid}_*.json")):
        try:
            N._walk_quotes(json.loads(p.read_text(encoding="utf-8")), found)
        except (OSError, ValueError):
            continue
    for q in found:
        try:
            if q.get("bookmaker") == book and str(q.get("fixture_id")) == str(fid):
                when = moment(q["observed_at_utc"])
                if after < when <= at:
                    newest.setdefault(when, {})[tuple(q["score"])] = None if shut(q) else number(q["decimal_odds"])
        except BAD:
            continue
    return newest[max(newest)] if newest else None


def evidence(root, f, at, books=()):
    """``_evidence``, where one answer in an unknown form costs its own match and not the whole look."""
    try:
        return _evidence(root, f, at, books)
    except BAD as exc:
        return {"state": "failed", "main": None, "why": f"its stored prices cannot be read ({type(exc).__name__})", "lists": {}, "offers": {}, "answer": None}


def _evidence(root, f, at, books):
    """Everything V70 may use about one match at ``at``.

    {"state": of the main markets, "main", "why", "lists": {bookmaker: (received, {score: odds})} as the kit wants it, "offers": {bookmaker: what
    was accepted and why the rest was not}, "answer": which stored answer}"""
    at, saved = C.utc(at), Answers(root, f["id"], at)
    out = {"state": "missing", "main": None, "why": "no stored price answer", "lists": {}, "offers": {}, "answer": None}
    for book in dict.fromkeys((BOOK, *books)):
        got = saved.newest(book)
        if got is None:
            continue
        received, where, rec, why = got
        why = why or other_match(rec, f)
        about = {"file": where, "sha256": rec and rec.get("record_sha256"), "received": received.isoformat()}
        if book == BOOK:
            out["answer"] = about
            out["state"], x = ("failed", why) if why else main_of(rec, received, at)
            out["main"], out["why"] = (x, None) if out["state"] == "ok" else (None, x)
        good, bad = ({}, {why: 1}) if why else scores_of(rec, received, at, book)
        if good:
            newer = loose(root, f["id"], at, book, received)
            if newer is not None:
                moved = [s for s in good if newer.get(s) != good[s][0]]
                for s in moved:
                    del good[s]
                if moved:
                    bad["a newer list has another price or none"] = len(moved)
        if good:
            out["lists"][book] = received, {s: p for s, (p, _) in good.items()}
        out["offers"][book] = {**about, "updates": {f"{h}-{a}": u.isoformat() for (h, a), (_, u) in good.items()}, "refused": bad}
    return out


# ------------------------------------------------------------------ a whole day

def received_late(root, at):
    """How many of the results were downloaded more than two days after the match. The walk places them three hours after kickoff: reconstructed history, never news."""
    import v67_football as F
    rows = F.results(root, at)[0]
    return {"results": len(rows), "reconstructed": sum(r[0] - r[1] > old.BULK for r in rows), "newest_receipt": C.stamp(max(r[0] for r in rows)).isoformat() if rows else None}


def day(root, day, at, books=(), football=True, mine=None):
    """``v70_data.day`` with this file's rules. A match also has "seen": its evidence. Sorted by kickoff and number, so that equal chances always give the same pair."""
    dated, counts = old.matches(root, day, at)
    fixed = sorted((f for f in dated if f["status"] == "NS"), key=lambda f: (f["ko"], f["id"]))
    counts.update(without_a_fixed_kickoff=len(dated) - len(fixed), from_prices=0, from_football=0)
    lock = min(N.midnight(day), at.timestamp())
    walked = N.walk([r for r in D.history(root, at) if r[1] < at.timestamp()], [(f["ko"], f["id"], f["h"], f["a"], f["l"]) for f in fixed], lock)
    found, tables, shape, atlas, refused = [], [], M.shape(), N.settings(), []
    for f in fixed:
        seen, x = evidence(root, f, at, books), [float(v) for v in walked[f["id"]]]
        x = x if football and N.enough_history(x) else None
        if seen["state"] == "failed":                      # its prices are there and cannot be trusted. Football does not repair that
            refused.append((f, seen["why"]))
            continue
        if seen["main"] is None and x is None:
            continue
        rates = None
        if seen["main"]:
            q, (rates,) = M.tables([seen["main"]["prices"]], shape)
        else:
            q, _ = N.score_tables([x], atlas)
        source = "prices" if seen["main"] else "football"
        counts["from_" + source] += 1
        found.append({"f": f, "source": source, "main": seen["main"], "rates": rates, "x": x, "seen": seen})
        tables.append(q[0])
    counts["refused"] = len(refused)
    near = [(f, why) for f, why in refused if mine is None or f["l"] in mine]
    return {"matches": found, "tables": np.array(tables).reshape(-1, N.CELLS, N.CELLS), "counts": counts,
            "refused": [{"match": f"{f['home']} v {f['away']}", "fixture_id": str(f["id"]), "league": f"{f.get('country')}: {f['league']}", "why": why} for f, why in near]}


# ------------------------------------------------------------------ the evidence inside a card

def legs_of(lines):
    """The scores that each match needs, in the order of the lines."""
    return [list(dict.fromkeys(line[n] for line in lines)) for n in (0, 1)]


def proof(pair_matches, lines, book):
    """What a card keeps of its evidence: which answers, and both times of every price that it needs."""
    out = []
    for m, need in zip(pair_matches, legs_of(lines)):
        offer, odds = m["seen"]["offers"][book], m["seen"]["lists"][book][1]
        out.append({"fixture_id": str(m["f"]["id"]), "season": m["f"].get("season"), "main_answer": m["seen"]["answer"] if m["main"] else None,
                    "main": {"received": m["main"]["received"], "updated": m["main"]["updated"]} if m["main"] else None, "main_missing": None if m["main"] else m["seen"]["why"],
                    "exact_answer": {k: offer[k] for k in ("file", "sha256", "received")}, "exact": {s: {"odds": odds[tuple(map(int, s.split("-")))], "updated": offer["updates"][s]} for s in need}})
    return {"version": VERSION, "manifest": MARK, "files": MANIFEST, "evidence": out}


def moved(root, card, at):
    """What changed between the look and ``at``: [{"match", "why", "before", "now"}]. An empty list: the newest prices are the card's own, and young enough."""
    out = []
    for n, (f, x, kept) in enumerate(zip(card["fixtures"], card["sources"], card["validation"]["evidence"])):
        row = {"id": int(f["fixture_id"]), "ko": C.utc(f["kickoff_utc"]).timestamp(), "h": int(f["home_team_id"]), "a": int(f["away_team_id"]), "l": f["league_id"], "season": kept.get("season")}
        now, why = evidence(root, row, at, [card["bookmaker"]]), []
        if x["source"] == "prices":
            if now["state"] != "ok":
                why.append(f"{BOOK}'s match-result and over/under prices do not stand any more: {now['why']}")
            elif now["main"]["prices"] != x["main"]["prices"]:
                why.append(f"{BOOK}'s match-result or over/under prices moved after the look")
        elif now["state"] != "missing":
            why.append(f"{BOOK} has match-result and over/under prices now, and the card was made without them")
        have = now["lists"].get(card["bookmaker"], (None, {}))[1]
        refused = "; ".join(now["offers"].get(card["bookmaker"], {}).get("refused", {}))
        lost = [s for s in kept["exact"] if tuple(map(int, s.split("-"))) not in have]
        other = [s for s in kept["exact"] if s not in lost and have[tuple(map(int, s.split("-")))] != kept["exact"][s]["odds"]]
        if lost:
            why.append(f"{card['bookmaker']}'s exact-score prices of {', '.join(lost)} do not stand any more" + (f" ({refused})" if refused else ""))
        if other:
            why.append(f"{card['bookmaker']}'s exact-score prices of {', '.join(other)} moved after the look")
        if why:
            out.append({"match": f"{f['home_team']} v {f['away_team']}", "fixture_id": f["fixture_id"], "why": why,
                        "before": {"main": x["main"], "exact": kept["exact"], "answers": [kept["main_answer"], kept["exact_answer"]]},
                        "now": {"main": now["main"], "answer": now["answer"], "exact": {s: {"odds": have.get(tuple(map(int, s.split("-")))), "updated": now["offers"].get(card["bookmaker"], {}).get("updates", {}).get(s)} for s in kept["exact"]}}})
    return out


def faults(rec):
    """What is wrong with the evidence of a sealed card that names these rules. A card from before them has none to check."""
    v = rec.get("validation")
    if v is None:
        return []
    out = []
    try:
        cutoff, issued = C.utc(rec["cutoff"]), C.utc(rec["issued"])
        if v["version"] != VERSION or v["manifest"] != C.digest(v["files"]) or any(v["files"].get(k) != h for k, h in C.KIT.items()):
            return ["its validation is not one of V70's"]
        if [e["fixture_id"] for e in v["evidence"]] != [f["fixture_id"] for f in rec["fixtures"]]:
            return ["its evidence is about other matches"]
        for n, (e, x, need) in enumerate(zip(v["evidence"], rec["sources"], legs_of(rec["lines"]))):
            if (x["source"] == "prices") != (e["main"] is not None) or x["source"] == "football" and not e["main_missing"]:
                out.append("a football forecast stands where prices were, or the other way round")
            if e["main"] and ({k: x["main"][k] for k in ("received", "updated")} != e["main"] or not e["main_answer"]["sha256"]):
                out.append("the times of its main prices do not fit together")
            times = [(C.utc(e["main"]["updated"]), C.utc(e["main"]["received"]))] if e["main"] else []
            got = C.utc(e["exact_answer"]["received"])
            times += [(C.utc(p["updated"]), got) for p in e["exact"].values()]
            if any(timing(u, r, cutoff) or timing(u, r, issued) for u, r in times):
                out.append("one of its prices was too old or came too late")
            if set(e["exact"]) != set(need) or C.utc(rec["odds_received"][n]) != got or not e["exact_answer"]["sha256"]:
                out.append("it does not have the exact-score evidence of its own lines")
            elif any(e["exact"][line[n]]["odds"] != leg[n] for line, leg in zip(rec["lines"], rec["odds_of_each_score"])):
                out.append("its exact-score prices are not the ones of its evidence")
    except BAD as exc:
        out.append(f"its evidence cannot be read ({type(exc).__name__})")
    return out


if __name__ == "__main__":
    print(json.dumps({"version": VERSION, "manifest": MARK, "files": MANIFEST}, indent=1))
