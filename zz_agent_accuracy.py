"""Score frozen home/draw/away probabilities on the independent auditor's settled matches.

The match forecast and the exact-five daily decision are separate products. Only the
match forecast is graded here. An unavailable benchmark never drops a forecast.
"""
from collections import Counter
from math import fsum, isfinite, log

from zz_agent_tools import utc, wilson
from v62_prices import MIN_BOOKS, PROVIDER_LIMIT, RECEIPT_LIMIT


def probabilities(values):
    if (len(values) != 3 or any(type(v) not in (int, float) or not isfinite(v) or not 0 <= v <= 1 for v in values)
            or abs(fsum(values) - 1.) > .0002):
        raise ValueError("invalid 1X2 distribution")
    return [x / fsum(values) for x in values]


def from_grid(grid):
    """Home goals run down rows. Retain all cells, including the model's tail buckets."""
    if (len(grid) != 11 or any(len(row) != 11 for row in grid)
            or any(type(q) not in (int, float) or not isfinite(q) or not 0 <= q <= 1 for row in grid for q in row)):
        raise ValueError("invalid match grid")
    sides = [0., 0., 0.]
    for i, row in enumerate(grid):
        for j, p in enumerate(row):
            sides[0 if i > j else 1 if i == j else 2] += p
    return probabilities(sides)


def summary(rows):
    """Multiclass Brier is the sum over all three classes. Calibration uses top-choice confidence."""
    n = len(rows)
    hits, losses, errors, bins = 0, [], [], {}
    for probs, actual in rows:
        p = probabilities(probs)
        guess = p.index(max(p))
        correct = int(actual == guess)
        hits += correct
        losses.append(-log(max(p[actual], 1e-12)))
        errors.append(fsum((value - (actual == k))**2 for k, value in enumerate(p)))
        band = min(9, int(p[guess]*10))
        bucket = bins.setdefault(band, {"n": 0, "hits": 0, "sum": 0.})
        bucket["n"] += 1
        bucket["hits"] += correct
        bucket["sum"] += p[guess]
    calibration = [{"from": k/10, "to": (k+1)/10, "n": b["n"], "hits": b["hits"],
                    "expected": round(b["sum"]/b["n"], 6), "observed": round(b["hits"]/b["n"], 6)}
                   for k, b in sorted(bins.items())]
    return {"hits": hits, "n": n, "accuracy": round(hits/n, 6) if n else None, "range": wilson(hits, n),
            "log_loss": round(fsum(losses)/n, 6) if n else None, "brier": round(fsum(errors)/n, 6) if n else None,
            "calibration": calibration}


def market_state(record):
    """Do not compare an entire frozen grid when even one contributing list expired."""
    try:
        f = record["fixture"]
        at = utc(record["cutoff_utc"])
        books = f["market_quality"]["books"]
        keys = {b["bookmaker"].strip().casefold() for b in books}
        if not at <= utc(record["predicted_at_utc"]) < utc(f["kickoff_utc"]):
            return "invalid_time"
        if "" in keys or len(keys) < MIN_BOOKS or len(keys) != len(books):
            return "insufficient_books"
        if keys != {b.strip().casefold() for b in f["bookmakers"]}:
            return "different_books"
        for b in books:
            update, receipt = utc(b["provider_update_utc"]), utc(b["receipt_utc"])
            if not update <= receipt <= at:
                return "invalid_time"
            if at - update > PROVIDER_LIMIT or at - receipt > RECEIPT_LIMIT:
                return "expired"
        return "fresh"
    except (AttributeError, KeyError, ValueError, TypeError, OverflowError):
        return "unknown"


def report(settled):
    """One (score, record) per physical match, supplied by zz-audit after settlement."""
    all_rows, compared, market = [], [], []
    prices, xg = Counter(), Counter()
    invalid = 0
    for score, rec in settled:
        try:
            home, away = map(int, score.split("-"))
            actual = 0 if home > away else 1 if home == away else 2
            pick = rec.get("v52_prediction") or rec["v51_prediction"]
            probs = probabilities([pick[k] for k in ("home_win", "draw", "away_win")])
        except (AttributeError, KeyError, ValueError, TypeError, OverflowError):
            invalid += 1
            continue
        all_rows.append((probs, actual))
        info = ((rec.get("input_states") or {}).get("inputs") or {}).get("measured_xg") or {}
        if info.get("receipts_verified") and info.get("received_at_utc"):
            xg["with_receipts"] += 1
        elif info.get("both_teams") or (rec.get("data_sources") or {}).get("provider_xg"):
            xg["reported_without_receipts"] += 1
        else:
            xg["unavailable_or_unknown"] += 1
        reason = market_state(rec)
        if reason == "fresh":
            try:
                baseline = from_grid(rec["market_grid"])
            except (KeyError, ValueError, TypeError, OverflowError):
                reason = "invalid_grid"
            else:
                market.append((baseline, actual))
                compared.append((probs, actual))
        prices[reason] += 1
    return {"production": summary(all_rows), "on_market_matches": summary(compared),
            "frozen_market_model": summary(market), "prices_at_cutoff": dict(prices),
            "measured_xg": dict(xg), "invalid_predictions": invalid}
