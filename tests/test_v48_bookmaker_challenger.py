from datetime import datetime, timedelta, timezone

import pytest

import v47_pro_five as v47
import v48_bookmaker_challenger as challenger


CUTOFF = datetime(2026, 12, 7, 11, 10, tzinfo=timezone.utc)
KICKOFFS = CUTOFF + timedelta(minutes=20), CUTOFF + timedelta(hours=1)
BOOKS = "Book A", "Book B", "Book C"
FIRST = {(0, 0): .30, (1, 0): .27, (0, 1): .18, (1, 1): .12, (2, 0): .08, (0, 2): .05}
SECOND = {(0, 0): .30, (1, 0): .23, (0, 1): .18, (1, 1): .12, (2, 0): .10, (0, 2): .07}


def quotes(kickoff, book, *, omit=(), observed_at=None, updated_at=None):
    observed_at = observed_at or CUTOFF - timedelta(minutes=10)
    updated_at = updated_at or observed_at
    return [{"market": "correct_score_90min", "bookmaker": book, "score": [h, a], "decimal_odds": 8,
             "kickoff_utc": kickoff.isoformat(), "observed_at_utc": observed_at.isoformat(),
             "updated_at_utc": updated_at.isoformat()}
            for h in range(4) for a in range(4) if (h, a) not in omit]


def select(first, second):
    return challenger.select_lines(FIRST, SECOND, first_quotes=first, second_quotes=second,
                                   first_kickoff=KICKOFFS[0], second_kickoff=KICKOFFS[1], cutoff=CUTOFF)


def test_bookmaker_support_reranks_without_raising_probabilities():
    first = quotes(KICKOFFS[0], BOOKS[0]) + quotes(KICKOFFS[0], BOOKS[1])
    first += quotes(KICKOFFS[0], BOOKS[2], omit={(0, 0)})
    second = [offer for book in BOOKS for offer in quotes(KICKOFFS[1], book)]
    candidate = select(first, second)
    baseline, _ = v47.optimal_five(FIRST, SECOND)
    assert baseline[0]["score1"] == "0-0"
    assert candidate["lines"][0]["score1"] == "1-0"
    assert candidate["method"] == challenger.METHOD
    assert candidate["bookmaker_counts"] == [3, 3]
    assert len({(row["score1"], row["score2"]) for row in candidate["lines"]}) == 5
    for row in candidate["lines"]:
        a = FIRST[tuple(map(int, row["score1"].split("-")))]
        b = SECOND[tuple(map(int, row["score2"].split("-")))]
        assert (row["first_probability"], row["second_probability"], row["joint_probability"]) == (a, b, a * b)
    assert candidate["estimated_coverage"] == sum(row["joint_probability"] for row in candidate["lines"])


@pytest.mark.parametrize("late_field", ["observed_at", "updated_at"])
def test_challenger_requires_three_pre_cutoff_fair_books_on_both_legs(late_field):
    first = [offer for book in BOOKS for offer in quotes(KICKOFFS[0], book)]
    second = quotes(KICKOFFS[1], BOOKS[0]) + quotes(KICKOFFS[1], BOOKS[1])
    second += quotes(KICKOFFS[1], BOOKS[2], **{late_field: CUTOFF + timedelta(minutes=1)})
    assert select(first, second) is None


def test_scores_omitted_from_all_books_are_not_suggested():
    first = [offer for book in BOOKS for offer in quotes(KICKOFFS[0], book, omit={(0, 0)})]
    second = [offer for book in BOOKS for offer in quotes(KICKOFFS[1], book)]
    assert all(row["score1"] != "0-0" for row in select(first, second)["lines"])


def test_summary_reports_matched_gained_and_lost_hits():
    matched = iter([(False, True), (True, False), (False, False), (True, True), (False, True)])
    assert challenger.summarize(matched) == {"verified_sets": 5, "baseline_hits": 2, "challenger_hits": 3,
                                             "gained_hits": 2, "lost_hits": 1}
