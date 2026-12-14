from collections import defaultdict
from datetime import date, timedelta
import json

import v52_5_research as research
from v52_5_strength import CONFIGS, LEAGUE_ONLY, StrengthResult


def target(fid, kickoff, actual=(0, 0), receipt_hours=4):
    kickoff = research.utc(kickoff)
    fixture = research.make_fixture(fid, kickoff, 10 + fid, 30 + fid, 1)
    received = kickoff + timedelta(hours=receipt_hours)
    return research.Target(fixture, actual, received, "test")


def test_reference_pair_is_invariant_to_score_and_uses_first_fixture_cutoff():
    low = [target(i, f"2026-12-01T0{i}:00:00Z") for i in range(1, 4)]
    high = [target(i, f"2026-12-01T0{i}:00:00Z", (4, 1)) for i in range(1, 4)]
    pair_low = dict(research.matched_pairs({low[0].day: low}))[low[0].day]
    pair_high = dict(research.matched_pairs({high[0].day: high}))[high[0].day]
    assert [t.fixture.fixture_id for t in pair_low] == [t.fixture.fixture_id for t in pair_high]
    assert research.cutoff(pair_low) == min(t.fixture.kickoff for t in pair_low) - research.LEAD


def test_outer_model_uses_only_inner_results_received_before_day_cutoff(monkeypatch):
    monkeypatch.setattr(research, "MIN_INNER_DAYS", 1)
    monkeypatch.setattr(research, "MIN_INNER_GAMES", 2)
    rows = defaultdict(list)
    for day in range(1, 4):
        rows[day].append(target(2 * day, f"2026-12-0{day}T02:00:00Z", receipt_hours=27 if day == 1 else 4))
        rows[day].append(target(2 * day + 1, f"2026-12-0{day}T03:00:00Z"))
    all_rows = {r.fixture.fixture_id: r for fixtures in rows.values() for r in fixtures}
    history = [StrengthResult(r.fixture, *r.actual) for r in all_rows.values()]
    report = research.evaluate(all_rows, history, LEAGUE_ONLY, {"slow": CONFIGS["slow"]})
    assert list(report["per_reference_pair"]) == ["2026-12-03"]
    assert report["per_reference_pair"]["2026-12-03"]["inner_completed_reference_pairs"] == 2
    assert report["full_daily_pair_selection_evaluable_days"] == 0
    assert report["daily_hit_gain_interval_95"] is None


def test_archive_excludes_sealed_date_and_grades_ninety_minute_score(tmp_path):
    path = tmp_path / "v47_pro_five" / "archive" / "results" / "2027-01-14.json"
    path.parent.mkdir(parents=True)
    base = {"home_team_id": 4, "away_team_id": 5, "league_id": 1, "status": "AET",
            "country": "A", "league": "First League", "home_team": "Home", "away_team": "Away",
            "regulation_score": {"home": 1, "away": 1}, "goals": {"home": 4, "away": 2}}
    path.write_text(json.dumps({"fetched_at_utc": "2027-01-15T18:00:00Z", "fixtures": {
        "1": dict(base, kickoff_utc="2027-01-14T12:00:00Z"),
        "2": dict(base, kickoff_utc="2027-01-14T13:00:00Z"),
    }}))
    targets, outcomes, _ = research.archive_targets(tmp_path, research.utc("2027-01-17T00:00:00Z"))
    assert set(targets) == set(outcomes) == {"1"}
    assert targets["1"].actual == (1, 1)
    assert targets["1"].day == date(2027, 1, 14)


def test_cmp_compares_over_and_underdispersion_without_shifting_the_mean():
    variances = []
    for nu in (1.25, 1.00, 0.80):
        probs = research.cmp_marginal(3.3, nu)
        assert abs(probs.sum() - 1) < 1e-12
        assert abs(probs @ research.CMP_SUPPORT - 3.3) < 1e-10
        variances.append(probs @ (research.CMP_SUPPORT - 3.3) ** 2)
    assert variances[0] < variances[1] < variances[2]
