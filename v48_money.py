"""V48 money check: real bookmaker prices for a pick and what it pays back.

A professional bettor's first question is not "how often does it hit?" but
"for every 1 I stake, how much comes back?". Hit rate and profit are
different things: covering many outcomes raises the hit rate but every line
carries the bookmaker's margin, so a set can win most days and still lose
money.

Everything here uses only prices the bookmakers had published before the
pick locked (same filters as ``v47_pro_five.market_distribution``). A double
is one bet at one bookmaker, so a double's best price is the best product
that a single bookmaker offers for both legs.
"""
from collections import defaultdict
import json
import math
from pathlib import Path
import statistics

import v47_pro_five as V

# Median match-winner margin measured on 926 raw bookmaker quotes (6-7 Dec
# 2026, see value_research.json). Used only when a leg has no raw prices.
FALLBACK_1X2_MARGIN = 0.0864
OUTCOMES = ("H", "D", "A")


def _score(text):
    h, a = (int(x) for x in str(text).split("-"))
    return h, a


# ------------------------------------------------------------ exact scores

def book_prices(quotes, *, cutoff, kickoff, publication_only=False):
    """Strict received prices, or explicit retrospective publication-only diagnostics."""
    cutoff, kickoff = V.utc(cutoff), V.utc(kickoff)
    latest = defaultdict(dict)
    for q in quotes or []:
        try:
            if q.get("market") != "correct_score_90min":
                continue
            updated = V.utc(q["updated_at_utc"])
            observed = updated if publication_only else V.utc(q["observed_at_utc"])
            if abs((V.utc(q["kickoff_utc"]) - kickoff).total_seconds()) > 300:
                continue
            if not (updated <= observed <= cutoff < kickoff
                    and cutoff - observed <= V.MAX_QUOTE_AGE):
                continue
            price = float(q["decimal_odds"])
            if not math.isfinite(price) or price <= 1:
                continue
            key = V._score_key(q["score"])
            book = str(q["bookmaker"]).strip()
            prev = latest[book].get(key)
            if prev is None or observed > prev[0]:
                latest[book][key] = (observed, price)
        except V.BAD:
            continue
    out = {}
    for book, prices in latest.items():
        newest = max(o for o, _ in prices.values())
        snap = {k: x for k, x in prices.items() if x[0] == newest}
        if len(snap) >= V.MIN_SCORE_PRICES:
            prices = snap
        if len(prices) >= V.MIN_SCORE_PRICES:
            out[book] = {k: p for k, (_, p) in prices.items()}
    return out


def double_prices(books_a, books_b, score_a, score_b):
    """Median and best single-bookmaker price of one exact-score double."""
    products = {}
    for book in set(books_a) & set(books_b):
        pa, pb = books_a[book].get(score_a), books_b[book].get(score_b)
        if pa and pb:
            products[book] = pa * pb
    if not products:
        return None
    best_book = max(sorted(products), key=products.get)
    return {"median": statistics.median(products.values()), "best": products[best_book],
            "best_book": best_book, "books": len(products)}


def exact_money(root, legs, lines, cutoff):
    """Prices, payouts and expected return of exact-score doubles (1 unit each line)."""
    books = [book_prices(V.load_quotes(root, leg["fixture_id"]), cutoff=cutoff,
                         kickoff=leg["kickoff_utc"]) for leg in legs]
    priced = []
    for line in lines:
        price = double_prices(books[0], books[1], _score(line["score1"]), _score(line["score2"]))
        row = {"score1": line["score1"], "score2": line["score2"],
               "joint_probability": line["joint_probability"]}
        if price:
            row.update(median_price=round(price["median"], 2), best_price=round(price["best"], 2),
                       best_book=price["best_book"], books=price["books"])
        priced.append(row)
    have = [r for r in priced if "best_price" in r]
    if not have:
        return None
    n = len(have)
    return {"stake_per_line": 1, "priced_lines": n, "lines": priced,
            "prices_as_of_utc": V.utc(cutoff).isoformat(),
            "bookmakers": sorted(set().union(*(set(b) for b in books))),
            "payout_if_won_best_book": [min(r["best_price"] for r in have), max(r["best_price"] for r in have)],
            "expected_return_per_unit_best_book": round(
                sum(r["joint_probability"] * r["best_price"] for r in have) / n, 4),
            "expected_return_per_unit_median": round(
                sum(r["joint_probability"] * r["median_price"] for r in have) / n, 4)}


# ------------------------------------------------------------ match result

def one_x_two_books(root, fixture_id, *, cutoff, kickoff):
    """{bookmaker: {"H": price, "D": price, "A": price}} known at ``cutoff``.

    Raw match-winner prices are kept with every V47 odds capture since
    6 Dec 2026 (``other_markets``). The bookmaker's own update time and the
    capture time must both be before the lock.
    """
    cutoff, kickoff = V.utc(cutoff), V.utc(kickoff)
    latest = {}
    for path in sorted((Path(root) / V.OUT_NAME / "odds" / str(fixture_id)).glob("*.json")):
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
            observed = V.utc(rec["observed_at_utc"])
        except (OSError, ValueError, KeyError, *V.BAD):
            continue
        if not observed <= cutoff < kickoff:
            continue
        for book, kinds in (rec.get("other_markets") or {}).items():
            entry = (kinds or {}).get("1x2") or {}
            prices = {str(k).casefold(): v for k, v in (entry.get("prices") or {}).items()}
            try:
                updated = V.utc(entry["update_utc"])
                row = {"H": float(prices["home"]), "D": float(prices["draw"]), "A": float(prices["away"])}
            except (KeyError, *V.BAD):
                continue
            if updated > cutoff or min(row.values()) <= 1:
                continue
            if book not in latest or observed > latest[book][0]:
                latest[book] = (observed, row)
    return {book: row for book, (_, row) in latest.items()}


def result_money(root, legs, lines, cutoff, stake_total=5.0):
    """What the Result Five Double pays: flat stakes and dutching.

    Flat: 1 unit on each line (5 in total); a win returns that line's price.
    Dutching: stakes split so every line returns the same amount, which is
    ``stake_total / sum(1 / price)``; below ``stake_total`` it loses even
    when it wins. Real prices when both legs have them at one bookmaker,
    otherwise an estimate from the pick's own probabilities and the measured
    median margin (flagged ``estimated``).
    """
    books = [one_x_two_books(root, leg["fixture_id"], cutoff=cutoff, kickoff=leg["kickoff_utc"])
             for leg in legs]
    rows, estimated = [], False
    for line in lines:
        products = {b: books[0][b][line["result1"]] * books[1][b][line["result2"]]
                    for b in set(books[0]) & set(books[1])}
        if products:
            best_book = max(sorted(products), key=products.get)
            price = products[best_book]
        else:
            estimated = True
            best_book = None
            price = 1 / (line["joint_probability"] * (1 + FALLBACK_1X2_MARGIN) ** 2)
        rows.append({"result1": line["result1"], "result2": line["result2"],
                     "joint_probability": line["joint_probability"], "price": round(price, 3),
                     "book": best_book, "flat_return": round(price, 3)})
    per_line = stake_total / len(rows)
    dutched = stake_total / sum(1 / r["price"] for r in rows)
    likely = max(rows, key=lambda r: r["joint_probability"])
    return {"stake_total": stake_total, "estimated": estimated, "lines": rows,
            "prices_as_of_utc": V.utc(cutoff).isoformat(),
            "flat_most_likely_line_returns": round(likely["price"] * per_line, 2),
            "flat_expected_return_per_unit": round(
                sum(r["joint_probability"] * r["price"] for r in rows) / len(rows), 4),
            "dutched_win_returns": round(dutched, 2),
            "dutched_stakes": [round(stake_total * (1 / r["price"]) / sum(1 / x["price"] for x in rows), 2)
                               for r in rows],
            "dutched_expected_return_per_unit": round(
                sum(r["joint_probability"] for r in rows) * dutched / stake_total, 4)}
