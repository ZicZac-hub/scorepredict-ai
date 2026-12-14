"""Measure the genuine, original V52 per-game archive without backfilling evidence."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path

import numpy as np

import v47_pro_five as V
import v51_full_evidence as F51
import v51_model as M
import v52_5_prematch as P
import v52_live

FAVOURITE_SCORES = ((2, 0), (3, 0), (4, 0), (2, 1), (3, 1), (4, 1), (3, 2))
LOW_SCORES = ((0, 0), (1, 0), (0, 1), (1, 1))
STRONG_FAVOURITE = 0.60
HOME, AWAY = np.indices((M.G, M.G))


def _key(score):
    return f"{score[0]}-{score[1]}"


def _scores(grid, actual):
    scores = grid[:-1, :-1]
    valid_actual = max(actual) < M.G - 1
    p = float(scores[actual]) if valid_actual else None
    mode = np.unravel_index(np.argmax(scores), scores.shape)
    return {"mode": _key(mode), "mode_probability": float(scores[mode]), "actual_probability": p,
            "actual_rank": 1 + int((scores > p).sum()) if valid_actual else None,
            "hit": mode == actual, "expected_goals_censored_at_ten": list(M.expected_goals(grid)),
            "win_draw_loss": list(M.outcome(grid)), "folded_tail_probability": float(1 - scores.sum())}


def _calibration(rows, model):
    pairs = [(row["grids"][model], row["actual"]) for row in rows]
    n = len(rows)
    if not n:
        return {"games": 0}
    evaluated = [_scores(grid, actual) for grid, actual in pairs]
    freq = Counter(result["mode"] for result in evaluated)
    probabilities = [result["actual_probability"] for result in evaluated if result["actual_probability"] is not None]
    briers = [(grid * grid).sum() + 1 - 2 * grid[actual] for grid, actual in pairs if max(actual) < M.G - 1]
    return {"games": n, "exact_hits": sum(result["hit"] for result in evaluated),
            "wdl_hits": sum(int(np.argmax(M.outcome(grid))) == (0 if a > b else 1 if a == b else 2)
                            for grid, (a, b) in pairs),
            "exact_log_loss_excludes_folded_tail": float(np.mean([-math.log(max(p, 1e-15)) for p in probabilities]))
            if probabilities else None,
            "exact_brier_excludes_folded_tail": float(np.mean(briers)) if briers else None,
            "folded_tail_results": n - len(probabilities),
            "mode_frequency_by_score": dict(freq),
            "modal_expected_hits": sum(result["mode_probability"] for result in evaluated),
            "low_score_mode_count": sum(freq[_key(score)] for score in LOW_SCORES),
            "high_total_mode_count": sum(int(sum(map(int, result["mode"].split("-"))) >= 4) for result in evaluated),
            "high_total_observed_count": sum(sum(actual) >= 4 for _, actual in pairs),
            "high_total_expected_count": float(sum(grid[HOME + AWAY >= 4].sum() for grid, _ in pairs)),
            "low_scores": {_key(score): {"expected_count": sum(float(grid[score]) for grid, _ in pairs),
                                        "observed_count": sum(actual == score for _, actual in pairs)}
                           for score in LOW_SCORES}}


def _favourites(rows, model):
    def orient(row):
        home, _, away = M.outcome(row["grids"]["market"])
        if max(home, away) < STRONG_FAVOURITE:
            return None
        grid, (h, a) = row["grids"][model], row["actual"]
        return (grid, (h, a), "home") if home > away else (grid.T, (a, h), "away")

    choices = [item for row in rows if (item := orient(row)) is not None]
    margin = HOME - AWAY
    events = {"win_by_1": (margin == 1, lambda h, a: h - a == 1),
              "win_by_2": (margin == 2, lambda h, a: h - a == 2),
              "win_by_3": (margin == 3, lambda h, a: h - a == 3),
              "win_by_4_plus": (margin >= 4, lambda h, a: h - a >= 4),
              "clean_sheet": (AWAY == 0, lambda h, a: a == 0),
              "concedes": (AWAY > 0, lambda h, a: a > 0),
              "fails_to_win": (margin <= 0, lambda h, a: h <= a)}
    for h, a in FAVOURITE_SCORES:
        target = h, a
        events[_key(target)] = ((HOME == h) & (AWAY == a), lambda x, y, score=target: (x, y) == score)
    return {"games": len(choices), "home": sum(side == "home" for _, _, side in choices),
            "away": sum(side == "away" for _, _, side in choices),
            "exact_hits": sum(_scores(grid, actual)["hit"] for grid, actual, _ in choices),
            "event_counts": {name: {"expected": float(sum(grid[mask].sum() for grid, _, _ in choices)),
                                    "observed": sum(predicate(*actual) for _, actual, _ in choices)}
                             for name, (mask, predicate) in events.items()}}


def _quote_audit(root, lock, row):
    cutoff, kickoff = V.utc(row["cutoff_utc"]), V.utc(row["kickoff_utc"])
    fixture, actual = lock["fixture"], row["actual"]
    quotes = V.load_quotes(root, row["fixture_id"])
    reference = F51.odds_reference(root, fixture, cutoff, quotes=quotes)
    matches = bool(reference["quotes_sha256"] and reference["quotes_sha256"] == lock["v51_inputs"]["odds"]["quotes_sha256"])
    if not matches:
        return {"quote_hash_matches_lock": False}
    market = V.market_distribution(quotes, cutoff=cutoff, kickoff=kickoff)
    if not market:
        return {"quote_hash_matches_lock": True, "book_median_available": False}
    actual_books = set()
    for quote in quotes:
        try:
            if quote.get("market") != "correct_score_90min" or V._score_key(quote["score"]) != actual:
                continue
            observed = V.utc(quote["observed_at_utc"])
            updated = V.utc(quote.get("updated_at_utc") or quote["observed_at_utc"])
            price = float(quote["decimal_odds"])
            if (observed <= cutoff < kickoff and updated <= cutoff and cutoff - observed <= V.MAX_QUOTE_AGE
                    and abs((V.utc(quote["kickoff_utc"]) - kickoff).total_seconds()) <= 300
                    and math.isfinite(price) and price > 1):
                actual_books.add(str(quote["bookmaker"]).strip())
        except V.BAD:
            continue
    return {"quote_hash_matches_lock": True, "book_median_available": True,
            "book_median_supported_scores": len(market["probs"]),
            "book_median_actual_probability": market["probs"].get(actual),
            "timely_books_quoting_actual_score": len(actual_books)}


def _quote_summary(games):
    markets = [game for game in games if game["bookmaker_scores"].get("book_median_available")]
    support = [game["bookmaker_scores"]["book_median_supported_scores"] for game in markets]
    missing = [game for game in markets if game["bookmaker_scores"]["book_median_actual_probability"] is None]
    return {"hash_matches": sum(game["bookmaker_scores"]["quote_hash_matches_lock"] for game in games),
            "book_medians_available": len(markets),
            "supported_scores_minimum": min(support) if support else None,
            "supported_scores_mean": float(np.mean(support)) if support else None,
            "supported_scores_maximum": max(support) if support else None,
            "actual_score_absent_from_median": len(missing),
            "missing_actual_score_quoted_by_a_timely_book": sum(
                game["bookmaker_scores"]["timely_books_quoting_actual_score"] > 0 for game in missing),
            "missing_actual_scores": [{"fixture_id": game["fixture_id"], "actual": game["actual"],
                                       "final_v52_probability": game["grid_scores"]["v52"]["actual_probability"]}
                                      for game in missing]}


def _game_record(root, row, weight_files):
    path = root / V.OUT_NAME / v52_live.GAME_DIR / row["day"] / f"{row['fixture_id']}.json"
    lock = json.loads(path.read_text(encoding="utf-8"))
    weight_id = lock["weights"]["file_sha256"]
    weight_file = weight_files.get(weight_id)
    used = row["evidence"].get("sources_with_weight", [])
    values = weight_file["params"] if weight_file else None
    weights = {component: values.get("w_" + component, 0.0) for component in M.COMPONENTS if component in used} if values else {}
    evidence = row["evidence"].get("win_draw_win", {})
    return {**{name: value for name, value in row.items() if name not in ("grids", "evidence")},
            "archive_path": str(path), "fixture": lock["fixture"],
            "grid_scores": {name: _scores(grid, row["actual"]) for name, grid in row["grids"].items()},
            "evidence": row["evidence"], "sources": lock.get("data_sources"), "v52_layer": lock["v52_layer"],
            "bookmaker_scores": _quote_audit(root, lock, row),
            "v51_weight_file_sha256": weight_id, "v51_parameters": values,
            "v51_component_pool_weights": {"market": 1.0 - min(sum(weights.values()), 0.95), **weights} if values else None,
            "v51_components": {name: {"wdl": evidence.get(name), "actual_score_probability": None}
                               for name in M.COMPONENTS},
            "v51_source_receipts": lock["v51_inputs"]}


def run(root, as_of):
    root = Path(root)
    rows, screening = P.load_settled(root, as_of)
    files = {V.digest(body): body for body in F51._weights_candidates(root)}
    games = [_game_record(root, row, files) for row in rows]
    return {"as_of_utc": V.utc(as_of).isoformat(), "archive_screening": screening,
            "population": "Original frozen V52 per-game forecasts with authenticated regulation settlements",
            "notes": ["There are only two Sydney days. Metrics are descriptive and do not establish an improvement.",
                      "Modal frequency measures selection behavior. Expected versus realized counts measure calibration.",
                      "The archived market grid includes V49 smoothing. It is not a raw bookmaker distribution.",
                      "Older game locks did not preserve individual component grids. Their actual-score probabilities are unavailable.",
                      "The 10+ rows and columns are buckets, so they are excluded from exact-score ranking.",
                      "Per-game locks do not reconstruct the complete slate present at each daily pair cutoff."],
            "strong_favourite_rule": {"market_win_probability_at_least": STRONG_FAVOURITE,
                                      "score_orientation": "favourite goals first"},
            "model_comparison": {model: {"all_games": _calibration(rows, model),
                                         "strong_favourites": _favourites(rows, model)}
                                 for model in ("market", "v51", "v52")},
            "bookmaker_score_quote_audit": _quote_summary(games),
            "observed_score_frequency": dict(Counter(_key(row["actual"]) for row in rows)),
            "v51_weight_files_resolved": sum(game["v51_parameters"] is not None for game in games),
            "missing_evidence_counts": dict(Counter(k for row in rows for k in row["evidence"].get("evidence_quality", {}).get("missing", []))),
            "evidence_sources_with_weight": dict(Counter(k for row in rows for k in row["evidence"].get("sources_with_weight", []))),
            "games": games}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=V.ROOT)
    parser.add_argument("--as-of", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    body = run(args.root, args.as_of)
    args.output.write_text(json.dumps(body, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(body["archive_screening"], sort_keys=True))


if __name__ == "__main__":
    main()
