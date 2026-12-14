"""Market reconstruction challenger for the V52.5 research archive.

An incomplete exact-score list identifies relative prices within that list.
Its reciprocal-price sum cannot distinguish quoted probability mass from the
bookmaker's overround, so the list is used conditionally. A separate coherent
projection enforces margins from complete 1X2 and goals markets.
"""

from collections import defaultdict
import hashlib
import json
from pathlib import Path
from statistics import median

import numpy as np

import v47_pro_five as V
from v22_evidence_models import _normalize


VERSION = "v52.5-market-projection-v1"
MIN_BOOKS = 3
TOLERANCE = 1e-9
MARKET_KEYS = {
    "1x2": ("home", "draw", "away"),
    "over_2_5": ("yes", "no"),
    "over_3_5": ("yes", "no"),
    "btts_yes": ("yes", "no"),
}
REQUIRED_MARKETS = ("1x2", "over_2_5")


def _same_kickoff(value, kickoff):
    return abs((V.utc(value) - kickoff).total_seconds()) <= 300


def _raw_broad(markets, observed):
    """Use complete price groups with a credible overround, before aggregation."""
    for book, kinds in markets.items():
        for kind, entry in kinds.items():
            prices = {key.casefold(): value for key, value in entry["prices"].items()}
            if kind == "1x2":
                groups = {"1x2": {key: prices.get(key) for key in MARKET_KEYS["1x2"]}}
            elif kind == "over_under":
                groups = {f"over_{line.replace('.', '_')}": {
                    "yes": prices.get(f"over {line}"), "no": prices.get(f"under {line}")
                } for line in ("2.5", "3.5")}
            elif kind == "btts":
                groups = {"btts_yes": {key: prices.get(key) for key in MARKET_KEYS["btts_yes"]}}
            else:
                continue
            for market, overround in groups.items():
                fair = _normalize(overround)
                if fair:
                    yield {"bookmaker": book, "market": market, "fair": fair,
                           "observed_at_utc": observed, "updated_at_utc": entry["update_utc"],
                           "timestamp_basis": "bookmaker_quote_updated_at"}


def _read_inputs(root, fid, kickoff, cutoff):
    """Only use hashed pre-match packets for the same provider fixture/kickoff."""
    inputs, refs = {"exact": [], "broad": []}, {}
    folders = ((root / V.OUT_NAME / "odds" / fid, "record_sha256", "observed_at_utc"),
               (root / "v24_market_catalog" / "fixtures" / fid, "snapshot_sha256", "captured_at_utc"))
    for folder, hash_key, observed_key in folders:
        for path in sorted(folder.glob("*.json")):
            try:
                blob = path.read_bytes()
                rec = json.loads(blob)
                stamp = V.utc(rec[observed_key])
                digest = rec.pop(hash_key)
                if (str(rec.get("fixture_id")) != fid or V.digest(rec) != digest
                        or not cutoff - V.MAX_QUOTE_AGE <= stamp <= cutoff < kickoff):
                    continue
                exact = [row for row in rec.get("correct_score_market_quotes", ())
                         if row.get("provider") == "API-Football" and str(row.get("fixture_id")) == fid
                         and _same_kickoff(row.get("kickoff_utc"), kickoff)]
                if hash_key == "record_sha256":
                    # The signed packet has no kickoff field. Bind it through
                    # its provider-labelled, fixture-matched exact-score rows.
                    if not exact:
                        continue
                    broad = list(_raw_broad(rec.get("other_markets") or {}, rec[observed_key]))
                else:
                    if (rec.get("provider") != "API-Football"
                            or not _same_kickoff(rec.get("source_fixture_kickoff_utc"), kickoff)):
                        continue
                    broad = [dict(row, market=kind) for kind, part in rec.get("market_types", {}).items()
                             if kind in MARKET_KEYS for row in part.get("quotes", ())]
                if not (exact or broad):
                    continue
                refs[digest] = {"id": str(path.relative_to(root)), "record_sha256": digest,
                                "raw_sha256": hashlib.sha256(blob).hexdigest(),
                                "received_at_utc": stamp.isoformat()}
                for kind, records in (("exact", exact), ("broad", broad)):
                    inputs[kind].extend((row, stamp, digest) for row in records)
            except V.BAD:
                continue
    return inputs, refs


def _quote_clock(quote, received, cutoff):
    observed, updated = V.utc(quote["observed_at_utc"]), V.utc(quote["updated_at_utc"])
    if not cutoff - V.MAX_QUOTE_AGE <= updated <= observed == received <= cutoff:
        raise ValueError("stale or future quote")
    return observed, updated


def _latest_broad(rows, cutoff):
    by_book = {}
    for quote, receipt, ref in rows:
        try:
            stamp = _quote_clock(quote, receipt, cutoff)
            kind = quote["market"]
            fair = {key: float(quote["fair"][key]) for key in MARKET_KEYS[kind]}
            values = np.array(list(fair.values()))
            if (values <= 0).any() or abs(values.sum() - 1) > 1e-6:
                continue
            book = quote["bookmaker"].strip().casefold()
            key = (kind, book)
            if book and (key not in by_book or stamp > by_book[key][0]):
                by_book[key] = stamp, fair, ref, quote.get("timestamp_basis")
        except V.BAD:
            continue
    consensus, metadata, used = {}, {}, set()
    for kind, keys in MARKET_KEYS.items():
        books = [row for (market, _), row in by_book.items() if market == kind]
        if len(books) < MIN_BOOKS:
            continue
        target = {key: median(row[1][key] for row in books) for key in keys}
        norm = sum(target.values())
        consensus[kind] = {key: value / norm for key, value in target.items()}
        metadata[kind] = {"bookmakers": len(books), "target": consensus[kind],
                          "range_by_outcome": {key: [min(row[1][key] for row in books),
                                                     max(row[1][key] for row in books)] for key in keys},
                          "newest_update_utc": max(row[0][1] for row in books).isoformat(),
                          "timestamp_bases": sorted({row[3] or "unknown" for row in books})}
        used.update(row[2] for row in books)
    return consensus, metadata, used


def _latest_exact(rows, cutoff, shape):
    by_book = defaultdict(dict)
    for quote, receipt, ref in rows:
        try:
            stamp = _quote_clock(quote, receipt, cutoff)
            if quote["market"] != "correct_score_90min":
                continue
            book = quote["bookmaker"].strip().casefold()
            score = V._score_key(quote["score"])
            odds = float(quote["decimal_odds"])
            if book and np.isfinite(odds) and odds > 1:
                by_book[book].setdefault(stamp, []).append((score, 1 / odds, ref))
        except V.BAD:
            continue
    out, refs = {}, set()
    for book, packets in by_book.items():
        newest = packets[max(packets)]
        inverse = {}
        for score, price, ref in newest:
            if all(value < ceiling - 1 for value, ceiling in zip(score, shape, strict=True)):
                if score in inverse and inverse[score] != price:
                    inverse.clear()
                    break
                inverse[score] = price
        if len(inverse) >= V.MIN_SCORE_PRICES:
            out[book] = inverse
            refs.update(ref for _, _, ref in newest)
    return out, refs


def _validated_grid(baseline):
    q = np.asarray(baseline, dtype=float)
    if q.ndim != 2 or min(q.shape) < 5 or not np.isfinite(q).all() or (q < 0).any() or q.sum() <= 0:
        raise ValueError("invalid baseline score grid")
    if abs(q.sum() - 1) > q.size * 5e-7 + TOLERANCE:
        raise ValueError("baseline is not a probability distribution")
    return q / q.sum()


def _mask_groups(shape):
    home, away = np.indices(shape)
    total = home + away
    return {"1x2": {"home": home > away, "draw": home == away, "away": home < away},
            "over_2_5": {"yes": total > 2, "no": total <= 2},
            "over_3_5": {"yes": total > 3, "no": total <= 3},
            "btts_yes": {"yes": (home > 0) & (away > 0), "no": (home == 0) | (away == 0)}}


def _project(prior, targets, masks):
    """Information projection with iterative proportional fitting."""
    fit = prior.copy()
    constraints = [(masks[kind][key], target) for kind, row in targets.items() for key, target in row.items()]
    for _ in range(400):
        for mask, target in constraints:
            current = fit[mask].sum()
            if current <= 0:
                return None
            fit[mask] *= target / current
        if max(abs(fit[mask].sum() - target) for mask, target in constraints) < TOLERANCE:
            return fit / fit.sum()
    return None


def _complete_grid(q, consensus):
    """Restore zero-cell support from an anchor-fitted independent Poisson grid."""
    if (q > 0).all():
        return q
    backing = np.zeros_like(q)
    for (h, a), p in V.poisson_fit(consensus).items():
        backing[min(h, q.shape[0] - 1), min(a, q.shape[1] - 1)] += p
    # The legacy 0–10 goal fit is the only supported folded grid size.
    if (backing <= 0).any():
        raise ValueError("unsupported folded baseline shape")
    backing /= backing.sum()
    missing = q == 0
    return np.where(missing, backing, q * (1 - backing[missing].sum()))


def _condition_on_book(q, inverse):
    result = q.copy()
    scores = tuple(zip(*inverse))
    quoted_mass = q[scores].sum()
    prices = np.asarray(list(inverse.values()))
    result[scores] = quoted_mass * prices / prices.sum()
    return result


def reconstruct(root, forecast, cutoff, baseline_grid):
    """Return reconstructed V52-sized grid and provenance from archived odds.

    Supports complete 1X2, O/U 2.5 and 3.5, and BTTS. The last row and column
    of the input are folded totals; only the double-folded corner's W/D/L
    classification is ambiguous. Its mass is reported as a W/D/L error bound.
    """
    q = _validated_grid(baseline_grid)
    fid = str(forecast["fixture_id"])
    if not fid.isdecimal():
        raise ValueError("invalid API-Football fixture id")
    cutoff, kickoff = V.utc(cutoff), V.utc(forecast["kickoff_utc"])
    if not cutoff < kickoff:
        raise ValueError("market cutoff must precede kickoff")
    inputs, refs = _read_inputs(Path(root), fid, kickoff, cutoff)
    consensus, market_note, used_refs = _latest_broad(inputs["broad"], cutoff)
    exact, exact_refs = _latest_exact(inputs["exact"], cutoff, q.shape)
    notes = {"version": VERSION, "cutoff_utc": cutoff.isoformat(), "markets": market_note,
             "exact_score_bookmakers": len(exact), "exact_score_labels_by_book": sorted(map(len, exact.values())),
             "sources": sorted((refs[ref] for ref in used_refs | exact_refs), key=lambda ref: ref["id"]),
             "unsupported_markets": ["other_correct_score", "asian_handicap", "team_totals"]}
    if not all(market in consensus for market in REQUIRED_MARKETS) or len(exact) < MIN_BOOKS:
        return q, {**notes, "status": "insufficient_timestamped_markets"}
    masks = _mask_groups(q.shape)
    initial = _complete_grid(q, consensus)
    required = {key: consensus[key] for key in REQUIRED_MARKETS}
    anchors = _project(initial, required, masks)
    if anchors is None:
        return q, {**notes, "status": "inconsistent_required_markets"}
    pooled = np.mean([_condition_on_book(anchors, inverse) for inverse in exact.values()], axis=0)
    applied = required
    fit = _project(pooled, required, masks)
    if fit is None:
        return q, {**notes, "status": "inconsistent_required_markets"}
    for market in ("over_3_5", "btts_yes"):
        if market in consensus:
            optional = {**applied, market: consensus[market]}
            trial = _project(pooled, optional, masks)
            if trial is not None:
                applied, fit = optional, trial
    model_margins = {kind: {key: float(fit[mask].sum()) for key, mask in masks[kind].items()} for kind in masks}
    return fit, {**notes, "status": "reconstructed", "applied_markets": list(applied),
                 "inconsistent_optional_markets": sorted(consensus.keys() - applied.keys()),
                 "model_margins": model_margins, "folded_wdl_ambiguity_bound": float(fit[-1, -1])}
