"""One price check per match and UTC instant, shared by the page, the agents and the official lock.

Until 23 Dec 2026 three places judged the same stored prices by different rules. The page looked only
at the provider's update time, so with lists received 91 minutes ago it said "ready" while the lock
refused all of them. The candidate grid read every list of the last 48 hours, so a bookmaker the lock
had refused could still move the five scores.

``evaluate`` reads no clock, file or network and writes nothing. For one instant it says which
bookmaker lists the official rules accept, why every other list is refused, and when that changes.

A list is accepted when all of this holds (compared on the real timestamps, never on rounded ages):

* right match and kickoff, 90-minute correct scores, one provider reply, a complete list with a margin;
* ``provider update <= received <= cutoff``;
* the provider updated it at most ``PROVIDER_LIMIT`` ago and it was received at most ``RECEIPT_LIMIT`` ago.

The list's update time is that of its OLDEST price: one refreshed score cannot make stale scores
eligible. (None of the 2,673 lists behind the match forecasts of 20-23 Dec 2026 had mixed times.)
Withdrawn bookmakers are removed before any age is looked at (``v53_market.snapshots``), so an older
list can never stand in for one that has left the feed. Quotes received after the cutoff are invisible:
they change nothing in the answer, whatever is stored later.

A list expires at ``min(update + 360 min, received + 90 min)``; a match stays usable until its third
latest expiry. The 48-hour archive horizon and every earlier replay rule are unchanged.
"""
from datetime import timedelta
import math
from statistics import median

import v53_market as market

VERSION = "v62-prices-1"
PROVIDER_LIMIT = timedelta(minutes=360)
RECEIPT_LIMIT = timedelta(minutes=90)
WARNING = timedelta(minutes=270)
MIN_BOOKS = 3

READY, AGEING = "READY", "AGEING"
PROVIDER_EXPIRED, RECEIPT_EXPIRED = "PROVIDER_EXPIRED", "RECEIPT_EXPIRED"
INSUFFICIENT, MISSING = "INSUFFICIENT_BOOKMAKERS", "MISSING"
INVALID, SUSPENDED, WITHDRAWN = "INVALID", "SUSPENDED", "WITHDRAWN"
USABLE = (READY, AGEING)


def _v():
    import v47_pro_five
    return v47_pro_five


def _belongs(q, fid):
    return fid is None or q.get("fixture_id") is None or str(q["fixture_id"]) == fid


def _faults(quotes, cutoff, kickoff, fid):
    """{(book key, receipt): why} for replies holding a price that cannot be real, plus the names seen
    and the suspended ones. Quotes received after the cutoff are not looked at."""
    V = _v()
    faults, names, suspended = {}, {}, {}
    unnamed = 0
    for q in quotes or ():
        try:
            if q.get("market") != "correct_score_90min" or not _belongs(q, fid):
                continue
            seen = V.utc(q["observed_at_utc"])
            if seen > cutoff or cutoff - seen > V.MAX_QUOTE_AGE:
                continue
            key = market.book_key(q.get("bookmaker"))
            if key is None:
                unnamed += 1
                continue
        except V.BAD:
            continue
        names.setdefault(key, str(q["bookmaker"]).strip())
        at = (key, seen)
        try:
            if q.get("suspended"):
                if abs((V.utc(q["kickoff_utc"]) - kickoff).total_seconds()) > 300:
                    continue
                suspended[at] = True
                continue
            price = q["decimal_odds"]
            if isinstance(price, bool) or not math.isfinite(float(price)) or float(price) <= 1:
                faults[at] = "invalid_price"
            V._score_key(q["score"])
            if q.get("timestamp_basis") == "api_response_fetched_at":
                faults[at] = "no_provider_time"          # our download time says nothing about the price's age
            if V.utc(q["updated_at_utc"]) > seen:
                faults[at] = "updated_after_receipt"
            if abs((V.utc(q["kickoff_utc"]) - kickoff).total_seconds()) > 300:
                faults.setdefault(at, "other_kickoff")
        except V.BAD:
            faults[at] = "malformed"
    return faults, names, suspended, unnamed


def _oldest_updates(quotes, books, cutoff, kickoff, fid):
    """Oldest provider update inside each chosen list."""
    out = {}
    for key, _, score, price, seen, updated in market.eligible_quotes(quotes, cutoff=cutoff, kickoff=kickoff):
        b = books.get(key)
        if b and seen == b["receipt"] and b["prices"].get(score) == price:
            at = out.setdefault(key, {})
            at[score] = max(updated, at.get(score, updated))
    return {key: min(scores.values()) for key, scores in out.items()}


def evaluate(quotes, *, cutoff, kickoff, fixture_id=None):
    """Every stored bookmaker list of one match judged at ``cutoff``. Same input, same answer."""
    V = _v()
    cutoff, kickoff = V.utc(cutoff), V.utc(kickoff)
    fid = None if fixture_id is None else str(fixture_id)
    quotes = [q for q in quotes or () if isinstance(q, dict) and _belongs(q, fid)]
    faults, names, suspended, unnamed = _faults(quotes, cutoff, kickoff, fid)
    # A reply with an impossible price is refused as a whole, not repaired by leaving that price out.
    clean = []
    for q in quotes:
        try:
            at = (market.book_key(q.get("bookmaker")), V.utc(q["observed_at_utc"]))
        except V.BAD:
            continue
        if at not in faults and at not in suspended:
            clean.append(q)
    snap = market.snapshots(clean, cutoff=cutoff, kickoff=kickoff)
    oldest = _oldest_updates(clean, snap["books"], cutoff, kickoff, fid)
    # A later explicit suspension supersedes a valid capture, even when
    # the update contains fewer than FULL_CAPTURE_BOOKS complete lists.
    stopped = {}
    for key, at in suspended:
        if key not in stopped or at > stopped[key]:
            stopped[key] = at
    lists, accepted, fair = [], {}, {}
    for key, b in snap["books"].items():
        if key in stopped and b["receipt"] <= stopped[key]:
            continue
        row = {"key": key, "bookmaker": b["bookmaker"], "prices": len(b["prices"]), "margin": round(b["margin"], 4),
               "provider_update": oldest[key], "receipt": b["receipt"]}
        by_provider, by_receipt = row["provider_update"] + PROVIDER_LIMIT, row["receipt"] + RECEIPT_LIMIT
        row["expires"] = min(by_provider, by_receipt)
        probs = V.devig_power({k: 1 / p for k, p in b["prices"].items()})
        if probs is None:
            row.update(state=INVALID, reason="no_margin", expires=None)
        elif cutoff > row["expires"]:
            row["state"] = PROVIDER_EXPIRED if cutoff > by_provider else RECEIPT_EXPIRED
            row["reason"] = ("provider_and_receipt_expired" if cutoff > by_provider and cutoff > by_receipt
                             else row["state"].lower())
        else:
            row["state"] = AGEING if cutoff - row["provider_update"] >= WARNING else READY
            row["reason"] = None
            accepted[key], fair[key] = {**b, "provider_update": row["provider_update"]}, probs
        lists.append(row)
    known = {r["key"] for r in lists}
    newest = {}
    for (key, at), why in [*faults.items(), *((k, "suspended") for k in suspended)]:
        if key not in newest or at > newest[key][0]:
            newest[key] = (at, why)
    for left in snap["left_out"]:
        key = market.book_key(left["bookmaker"])
        if key not in known and key not in newest:
            newest[key] = (V.utc(left["receipt_utc"]), left["reason"])
    for key, (at, why) in newest.items():
        if key in known:
            continue                       # an earlier complete list of the same bookmaker is still judged
        state = SUSPENDED if why == "suspended" else WITHDRAWN if why == "withdrawn" else INVALID
        lists.append({"key": key, "bookmaker": names.get(key, key), "prices": 0, "margin": None,
                      "provider_update": None, "receipt": at, "expires": None, "state": state, "reason": why})
    lists.sort(key=lambda r: r["key"])
    expiries = sorted((r["expires"] for r in lists if r["key"] in accepted), reverse=True)
    ok = len(accepted) >= MIN_BOOKS
    return {"version": VERSION, "fixture_id": fid, "cutoff": cutoff, "kickoff": kickoff, "ok": ok,
            "state": _state(lists, accepted, cutoff, ok), "stored": len(lists), "accepted": len(accepted),
            "unnamed_quotes": unnamed, "lists": lists, "books": accepted, "fair": fair,
            "expires": expiries[MIN_BOOKS - 1] if ok else None}


def _state(lists, accepted, cutoff, ok):
    if ok:
        third = sorted((r["provider_update"] for r in lists if r["key"] in accepted), reverse=True)[MIN_BOOKS - 1]
        return AGEING if cutoff - third >= WARNING else READY
    if not lists:
        return MISSING
    count = {s: sum(r["state"] == s for r in lists) for s in (PROVIDER_EXPIRED, RECEIPT_EXPIRED, SUSPENDED, WITHDRAWN, INVALID)}
    have = len(accepted)
    # Named by the smallest thing that would have to change for three lists to count.
    for state in (RECEIPT_EXPIRED, PROVIDER_EXPIRED, SUSPENDED, WITHDRAWN, INVALID):
        have += count[state]
        if count[state] and have >= MIN_BOOKS:
            return state
    return INSUFFICIENT


def recorded(root, fixture, cutoff, books):
    """``evaluate`` on exactly the captures a record names. The live loop can publish a price file minutes
    after its receipt: one that reached the archive after a lock was no part of it."""
    V = _v()
    fid, want = str(fixture["fixture_id"]), {(market.book_key(b["bookmaker"]), V.utc(b["receipt_utc"])) for b in books}
    quotes = []
    for q in V.load_quotes(root, fid):
        try:
            if (market.book_key(q.get("bookmaker")), V.utc(q["observed_at_utc"])) in want:
                quotes.append(q)
        except V.BAD:
            continue
    return evaluate(quotes, cutoff=cutoff, kickoff=fixture["kickoff_utc"], fixture_id=fid)


def for_fixture(root, fixture, cutoff):
    """``evaluate`` on the stored quotes of one fixture. Reads files, writes nothing."""
    fid = str(fixture["fixture_id"])
    return evaluate(_v().load_quotes(root, fid), cutoff=cutoff, kickoff=fixture["kickoff_utc"], fixture_id=fid)


def _stamp(value):
    return None if value is None else value.isoformat()


def digest(ev):
    """Fingerprint of exactly the prices that were accepted, for a later replay from the archive."""
    rows = sorted([key, f"{h}-{a}", p, _stamp(b["receipt"]), _stamp(b["provider_update"])]
                  for key, b in ev["books"].items() for (h, a), p in b["prices"].items())
    return _v().digest({"version": VERSION, "quotes": rows})


def consensus(ev):
    """The accepted lists as the engine's market input (median, unlisted scores as zero), or None when
    fewer than three are accepted. Refused lists cannot reach it. Shape of ``v53_market.distribution``."""
    if not ev["ok"]:
        return None
    fair = ev["fair"]
    med = {k: median([d.get(k, 0.0) for d in fair.values()]) for k in set().union(*fair.values())}
    total = sum(med.values())
    if not total > 0:
        return None
    snap = {"books": ev["books"], "left_out": [
        {"bookmaker": r["bookmaker"], "reason": r["reason"], "receipt_utc": _stamp(r["receipt"])}
        for r in ev["lists"] if r["key"] not in ev["books"]]}
    return {"probs": {k: v / total for k, v in med.items() if v > 0},
            "bookmakers": [b["bookmaker"] for b in ev["books"].values()],
            "newest_observed_utc": max(b["receipt"] for b in ev["books"].values()).isoformat(),
            "quality": {**market.quality(snap, ev["cutoff"]), "selector": VERSION}}


def view(ev):
    """The same answer in plain JSON types, for records, agents and the page."""
    def age(at):
        return None if at is None else round((ev["cutoff"] - at).total_seconds() / 60, 1)
    return {"version": VERSION, "state": ev["state"], "stored": ev["stored"], "accepted": ev["accepted"],
            "rejected": ev["stored"] - ev["accepted"], "checked_at": _stamp(ev["cutoff"]), "expires": _stamp(ev["expires"]),
            "books": [{"bookmaker": r["bookmaker"], "state": r["state"], "reason": r["reason"],
                       "provider_update": _stamp(r["provider_update"]), "provider_minutes": age(r["provider_update"]),
                       "receipt": _stamp(r["receipt"]), "receipt_minutes": age(r["receipt"]),
                       "expires": _stamp(r["expires"])} for r in ev["lists"]]}


def frozen_grid_problem(root, game):
    """Why a match forecast frozen earlier cannot carry a new official five, or None.

    Judged at the forecast's OWN cutoff: it must have had three acceptable lists then, and no refused
    list may have been among those its market input was made from. The forecast itself is not touched,
    re-dated or recomputed.

    Every forecast since 20 Dec 2026 names the lists it used, so its own sealed record is the evidence. A
    price file that reached the archive after the forecast, with an earlier receipt, cannot change the
    answer. Only a record without that list is compared with the archive."""
    V = _v()
    try:
        f, cutoff = game["fixture"], V.utc(game["cutoff_utc"])
        used = (((game.get("v51_inputs") or {}).get("odds") or {}).get("used") or {}).get("books")
        if used:
            fine = {market.book_key(b["bookmaker"]) for b in used
                    if cutoff - PROVIDER_LIMIT <= V.utc(b["provider_update_utc"]) <= V.utc(b["receipt_utc"]) <= cutoff
                    and V.utc(b["receipt_utc"]) >= cutoff - RECEIPT_LIMIT} - {None}
            if len(fine) < MIN_BOOKS:
                return "the saved match forecast was made without three recent price lists"
            return None if len(fine) == len(used) else "the saved match forecast also used prices outside the limits"
        quotes = V.load_quotes(root, str(f["fixture_id"]))
        ev = evaluate(quotes, cutoff=cutoff, kickoff=f["kickoff_utc"], fixture_id=f["fixture_id"])
        if not ev["ok"]:
            return "the saved match forecast was made without three recent price lists"
        used = market.distribution(quotes, cutoff=cutoff, kickoff=f["kickoff_utc"])
        if used is None or {market.book_key(b) for b in used["bookmakers"]} != set(ev["books"]):
            return "the saved match forecast also used prices outside the limits"
    except V.BAD:
        return "the saved match forecast's prices cannot be checked"
    return None
