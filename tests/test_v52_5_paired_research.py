"""Regression for V52.5 research denominator and comparison wiring."""
from v52_4_research import _paired_replay_metrics
from v52_4_validation import replay_metric_row


def decision(day, status="ideal_clock_choice", complete=True):
    return {"day": day, "status": status,
            "completeness": "verified_eligible_slate" if complete else "archive_coverage_unverified",
            "coverage": .2}


def test_paired_replay_excludes_unverified_days_and_keeps_abstentions():
    days = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"]
    baseline = [decision(d) for d in days]
    challenger = [decision(days[0]), decision(days[1], complete=False),
                  decision(days[2], status="indeterminate_folded_tail"),
                  decision(days[3], status="no_eligible_pair")]
    grades = [{"status": "verified", "hit": True}] * 4
    challenger_grades = [{"status": "verified", "hit": False},
                         {"status": "verified", "hit": True},
                         {"status": "not_issued"}, {"status": "not_issued"}]
    report = _paired_replay_metrics(baseline, grades, challenger, challenger_grades)
    assert report["matched_days"] == [days[0], days[2]]
    assert report["excluded_days"] == {"unverified_slate_or_decision": 1, "different_eligibility": 1}
    assert report["baseline"]["hits"] == 2
    assert report["challenger"]["abstentions"] == 1
    assert report["paired"]["primary_daily_hit_difference"]["challenger_minus_baseline"] == -1


def test_tail_abstention_requires_verified_slate():
    d = decision("2026-12-01", status="indeterminate_folded_tail", complete=False)
    assert replay_metric_row(d, {})["status"] == "unavailable"
    d["completeness"] = "verified_eligible_slate"
    assert replay_metric_row(d, {})["status"] == "abstained"


def test_empty_matched_cohort_never_claims_accuracy():
    d = decision("2026-12-01", complete=False)
    report = _paired_replay_metrics([d], [{}], [d], [{}])
    assert report["matched_days"] == []
    assert report["baseline"]["hit_rate_among_verified_issued"] is None
    assert report["challenger"]["hit_rate_among_verified_issued"] is None
