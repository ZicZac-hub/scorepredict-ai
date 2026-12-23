"""One coherent correct-score price list per bookmaker, as of a decision instant.

Used by the live market (``v47_pro_five.market_distribution``), by every historical
replay of it and by the audit reference frozen with each pick, so the three can never
select different prices.

What was wrong (audited 18 Dec 2026)
====================================

* **Mixed lists.** When a bookmaker's newest capture held fewer than
  ``MIN_SCORE_PRICES`` scorelines, the old selector kept the newest price *per
  scoreline*, so one fresh price was blended into an older list. No settled fixture in
  the archive was affected (0 of 14,464 bookmaker lists at the 60-minute lock), but
  nothing prevented it.
* **Bookmakers that had left the feed.** From about 12:00 UTC on 16 Dec 2026
  API-Football stopped returning Betano, Betfair and SBO for every fixture. Their last
  prices stayed eligible for 48 hours, so three of the eight bookmakers behind each leg
  of the 18 Dec double were 29 hours old while the pick reported a newest price
  12.6 minutes old.

Rules
=====

1. Prices are grouped by fixture, bookmaker and capture (one provider reply). A list is
   only ever read from one capture; lists from different captures are never merged.
2. Bookmaker names are compared without case or surrounding spaces.
3. A list needs ``MIN_SCORE_PRICES`` scorelines and a real margin (implied
   probabilities above 1). A capture with two different prices for one scoreline at the
   same provider update is contradictory and is not used.
4. A bookmaker missing from (or incomplete in) the fixture's newest full capture has
   withdrawn its prices: its earlier list no longer exists at the lock and is left out.
   A newest reply with fewer than ``FULL_CAPTURE_BOOKS`` complete lists is itself
   partial and withdraws nobody.
5. Every list keeps its own receipt time, provider update time and margin.

The rules change which prices enter new locks only (``COHERENT_FROM_UTC``); a replay of
an earlier lock still selects exactly what that lock selected.
"""
from collections import defaultdict
from datetime import datetime, timedelta
import math

# Start of the lock window of the first Sydney day under these rules (20 Dec 2026).
COHERENT_FROM_UTC = "2026-12-19T12:00:00+00:00"
FULL_CAPTURE_BOOKS = 3


def _v():
    import v47_pro_five
    return v47_pro_five


def active(cutoff):
    return _v().utc(cutoff) >= datetime.fromisoformat(COHERENT_FROM_UTC)


def book_key(name):
    """Comparison key of a bookmaker name; None when there is no usable name."""
    text = " ".join(str(name).split()).casefold() if isinstance(name, (str, int)) and not isinstance(name, bool) else ""
    return text or None


def eligible_quotes(quotes, *, cutoff, kickoff=None, publication_only=False):
    """Yield (book key, name, score, price, receipt, provider update) usable at ``cutoff``."""
    V = _v()
    cutoff = V.utc(cutoff)
    ko_want = V.utc(kickoff) if kickoff is not None else None
    for q in quotes or ():
        try:
            if q.get("market") != "correct_score_90min" or q.get("suspended"):
                continue
            updated = V.utc(q["updated_at_utc"])
            observed = updated if publication_only else V.utc(q["observed_at_utc"])
            ko = V.utc(q["kickoff_utc"])
            if ko_want is not None and abs((ko - ko_want).total_seconds()) > 300:
                continue
            if not (updated <= observed <= cutoff < ko and cutoff - observed <= V.MAX_QUOTE_AGE):
                continue
            price = float(q["decimal_odds"])
            key = book_key(q["bookmaker"])
            if key is None or not math.isfinite(price) or price <= 1:
                continue
            yield key, str(q["bookmaker"]).strip(), V._score_key(q["score"]), price, observed, updated
        except V.BAD:
            continue


def _capture_list(rows):
    """One bookmaker's list in one capture: (prices, newest update) or a reason it is unusable."""
    prices, clash = {}, False
    for score, price, updated in rows:
        old = prices.get(score)
        if old is None or updated > old[1]:
            prices[score] = (price, updated)
        elif updated == old[1] and price != old[0]:
            clash = True
    if clash:
        return None, "contradictory_prices"
    if len(prices) < _v().MIN_SCORE_PRICES:
        return None, "incomplete_list"
    if sum(1 / p for p, _ in prices.values()) < 1:
        return None, "no_margin"
    return prices, None


def snapshots(quotes, *, cutoff, kickoff=None, publication_only=False):
    """Coherent lists at ``cutoff``: ``{"books": {key: list}, "left_out": [...]}``."""
    V = _v()
    cutoff = V.utc(cutoff)
    raw, names = defaultdict(lambda: defaultdict(list)), {}
    for key, name, score, price, observed, updated in eligible_quotes(
            quotes, cutoff=cutoff, kickoff=kickoff, publication_only=publication_only):
        raw[key][observed].append((score, price, updated))
        names.setdefault(key, name)
    lists, left_out = {}, []
    complete_at = defaultdict(set)
    for key, captures in raw.items():
        for at in sorted(captures, reverse=True):
            prices, why = _capture_list(captures[at])
            if prices is None:
                if at == max(captures):
                    left_out.append({"bookmaker": names[key], "reason": why, "receipt_utc": at.isoformat()})
                continue
            complete_at[at].add(key)
            lists.setdefault(key, (at, prices))
    # Publication times differ per bookmaker, so "missing from the newest capture" only means
    # something for genuinely received captures.
    full = [] if publication_only else [at for at, keys in complete_at.items() if len(keys) >= FULL_CAPTURE_BOOKS]
    newest_full = max(full) if full else None
    books = {}
    for key, (at, prices) in sorted(lists.items()):
        if newest_full is not None and at < newest_full:
            left_out.append({"bookmaker": names[key], "reason": "withdrawn", "receipt_utc": at.isoformat(),
                             "missing_from_capture_utc": newest_full.isoformat()})
            continue
        updated = max(u for _, u in prices.values())
        books[key] = {"bookmaker": names[key], "prices": {k: p for k, (p, _) in prices.items()},
                      "receipt": at, "provider_update": updated,
                      "margin": sum(1 / p for p, _ in prices.values()) - 1}
    return {"books": books, "left_out": sorted(left_out, key=lambda x: (x["bookmaker"], x["reason"]))}


def _minutes(later, earlier):
    return round((later - earlier).total_seconds() / 60.0, 1)


def quality(snap, cutoff):
    """Receipt and provider-update age of every list used, and what was left out."""
    cutoff = _v().utc(cutoff)
    books = [{"bookmaker": b["bookmaker"], "prices": len(b["prices"]), "margin": round(b["margin"], 4),
              "receipt_utc": b["receipt"].isoformat(), "receipt_age_minutes": _minutes(cutoff, b["receipt"]),
              "provider_update_utc": b["provider_update"].isoformat(),
              "provider_update_age_minutes": _minutes(cutoff, b["provider_update"])}
             for b in snap["books"].values()]
    return {"selector": "coherent_snapshot_v1", "books": books, "left_out": snap["left_out"],
            "oldest_receipt_age_minutes": max((b["receipt_age_minutes"] for b in books), default=None),
            "newest_receipt_age_minutes": min((b["receipt_age_minutes"] for b in books), default=None),
            "oldest_provider_update_age_minutes": max((b["provider_update_age_minutes"] for b in books), default=None)}


def distribution(quotes, *, cutoff, kickoff=None, publication_only=False, combine=None):
    """Same result shape as the original ``market_distribution`` plus ``quality``.

    ``combine`` (research only) replaces the median-with-zero combination."""
    import statistics
    V = _v()
    snap = snapshots(quotes, cutoff=cutoff, kickoff=kickoff, publication_only=publication_only)
    fair = {}
    for key, b in snap["books"].items():
        probs = V.devig_power({k: 1 / p for k, p in b["prices"].items()})
        if probs is not None:
            fair[key] = probs
    snap["books"] = {k: b for k, b in snap["books"].items() if k in fair}
    if not fair:
        return None
    if combine is not None:
        med = combine(fair, snap, V.utc(cutoff))
    else:
        med = {k: statistics.median([d.get(k, 0.0) for d in fair.values()]) for k in set().union(*fair.values())}
    total = sum(med.values())
    if not total > 0:            # lists with no scoreline in common say nothing together
        return None
    newest = max(b["receipt"] for b in snap["books"].values())
    return {"probs": {k: v / total for k, v in med.items() if v > 0},
            "bookmakers": [b["bookmaker"] for b in snap["books"].values()],
            ("newest_publication_utc" if publication_only else "newest_observed_utc"): newest.isoformat(),
            "quality": quality(snap, cutoff)}


# ------------------------------------------------------------- research combinations
# Compared on settled fixtures by ``v53_research``. None of them is used by a live pick.

def listed_median(fair, snap, cutoff):
    """Unlisted is missing, not impossible: the median of the bookmakers that price a score,
    when at least half of them do; otherwise the zero-filled median as before."""
    import statistics
    n, out = len(fair), {}
    for k in set().union(*fair.values()):
        have = [d[k] for d in fair.values() if k in d]
        out[k] = statistics.median(have) if 2 * len(have) >= n else statistics.median(
            have + [0.0] * (n - len(have)))
    return out


def tail_model(fair, snap, cutoff):
    """Each bookmaker's unlisted scores share a small unlisted mass, spread like a Dixon-Coles
    fit to the scores it does list; then the plain median."""
    import statistics
    import v49_dc_challenger as C
    keys = set().union(*fair.values())
    filled = []
    for d in fair.values():
        missing = keys - set(d)
        if missing:
            fit = C.dc_grid(*C.fit_dc(d))
            listed = sum(fit.get(k, 0.0) for k in d)
            # The fit's own ratio of unlisted to listed chance sizes the missing mass.
            scale = 1 / listed if listed > 0 else 0.0
            d = {**d, **{k: fit.get(k, 0.0) * scale for k in missing}}
            total = sum(d.values())
            d = {k: v / total for k, v in d.items()}
        filled.append(d)
    return {k: statistics.median([d[k] for d in filled]) for k in keys}


def freshness_weighted(fair, snap, cutoff, half_life=timedelta(hours=6)):
    """Mean of the lists weighted by provider-update age (half weight every six hours)."""
    weights = {k: 0.5 ** ((cutoff - snap["books"][k]["provider_update"]) / half_life) for k in fair}
    total = sum(weights.values())
    return {s: sum(weights[k] * d.get(s, 0.0) for k, d in fair.items()) / total
            for s in set().union(*fair.values())}


def margin_weighted(fair, snap, cutoff):
    """Mean of the lists weighted by the inverse of each bookmaker's margin."""
    weights = {k: 1 / max(snap["books"][k]["margin"], 0.02) for k in fair}
    total = sum(weights.values())
    return {s: sum(weights[k] * d.get(s, 0.0) for k, d in fair.items()) / total
            for s in set().union(*fair.values())}


COMBINATIONS = {"median_zero_fill": None, "listed_median": listed_median, "tail_model": tail_model,
                "freshness_weighted": freshness_weighted, "margin_weighted": margin_weighted}
