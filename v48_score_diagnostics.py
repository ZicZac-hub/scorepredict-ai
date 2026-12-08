"""Coverage and result diagnostics for the V48 exact-score lines."""

from itertools import accumulate


def coverage_frontier(first_probs, second_probs):
    """Line counts under independence and a five-line bound allowing dependence."""
    first = sorted((p for p in first_probs.values() if p > 0), reverse=True)
    second = sorted((p for p in second_probs.values() if p > 0), reverse=True)
    masses = sorted((p * q for p in first for q in second), reverse=True)
    # Five exact joint lines can use at most five distinct scores from each leg.
    frontier = {"lines_for_50_pct": None, "lines_for_70_pct": None,
                "five_line_dependence_bound": min(sum(first[:5]), sum(second[:5]))}
    for count, coverage in enumerate(accumulate(masses), 1):
        if coverage >= 0.50 and frontier["lines_for_50_pct"] is None:
            frontier["lines_for_50_pct"] = count
        if coverage >= 0.70:
            frontier["lines_for_70_pct"] = count
            break
    return frontier


def score_attribution(lines, scores):
    """Check how the two verified score labels were represented in the issued lines."""
    first, second = scores
    covered = [any(line["score1"] == first for line in lines),
               any(line["score2"] == second for line in lines)]
    if any(line["score1"] == first and line["score2"] == second for line in lines):
        classification = "hit"
    elif all(covered):
        classification = "leg_scores_present_but_not_in_same_combination"
    elif any(covered):
        classification = "one_leg_score_outside_selected_options"
    else:
        classification = "both_leg_scores_outside_selected_options"
    return {"leg_scores_covered": covered, "classification": classification}
