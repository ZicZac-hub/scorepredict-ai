"""Same-pair five-line challenger using pre-kickoff bookmaker support."""

from statistics import median, quantiles

import v47_pro_five as V
from v47_worldwide import MIN_BOOKS_WORLD
from v48_money import book_prices

METHOD = "bookmaker_lower_quartile"
LINE_COUNT = 5
CANDIDATE_SCORES = 10


def _supported_scores(probs, quotes, *, kickoff, cutoff):
    books = book_prices(quotes, cutoff=cutoff, kickoff=kickoff)
    fair_books = []
    for prices in books.values():
        fair = V.devig_power({score: 1 / price for score, price in prices.items()})
        if fair:
            fair_books.append(fair)
    if len(fair_books) < MIN_BOOKS_WORLD:
        return {}, len(fair_books)

    leading_scores = sorted(probs.items(), key=lambda item: (-item[1], item[0]))[:CANDIDATE_SCORES]
    supported = {}
    for score, probability in leading_scores:
        # Omitted scores contribute no support. These values guide ranking only.
        support = [book.get(score, 0.0) for book in fair_books]
        middle = median(support)
        lower_quartile = quantiles(support, n=4, method="inclusive")[0]
        if middle and lower_quartile > 0:
            supported[score] = probability * lower_quartile / middle
    return supported, len(fair_books)


def select_lines(first_probs, second_probs, *, first_quotes, second_quotes, first_kickoff, second_kickoff, cutoff):
    """Pick five supported lines on fixed fixtures; report the original probabilities."""
    first, first_books = _supported_scores(first_probs, first_quotes, kickoff=first_kickoff, cutoff=cutoff)
    second, second_books = _supported_scores(second_probs, second_quotes, kickoff=second_kickoff, cutoff=cutoff)
    if len(first) * len(second) < LINE_COUNT:
        return None

    ranking, _ = V.optimal_five(first, second, k=LINE_COUNT)
    lines = []
    for row in ranking:
        a = first_probs[tuple(int(goal) for goal in row["score1"].split("-"))]
        b = second_probs[tuple(int(goal) for goal in row["score2"].split("-"))]
        lines.append({"score1": row["score1"], "score2": row["score2"],
                      "first_probability": a, "second_probability": b, "joint_probability": a * b})
    return {"method": METHOD, "lines": lines, "estimated_coverage": sum(line["joint_probability"] for line in lines),
            "bookmaker_counts": [first_books, second_books]}


def summarize(results):
    """Count verified matched sets from (baseline hit, challenger hit) pairs."""
    pairs = list(results)
    return {"verified_sets": len(pairs),
            "baseline_hits": sum(baseline for baseline, _ in pairs),
            "challenger_hits": sum(challenger for _, challenger in pairs),
            "gained_hits": sum(challenger and not baseline for baseline, challenger in pairs),
            "lost_hits": sum(baseline and not challenger for baseline, challenger in pairs)}
