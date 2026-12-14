from datetime import datetime, timedelta, timezone
from itertools import product

import numpy as np
import pytest
from scipy.stats import poisson

import v47_pro_five as archive
import v51_full_evidence
import v52_live
import v52_5_prematch
import v52_5_shadow as shadow
import v52_5_strength_shape
import v52_5_trial as trial
import website_routing


def grid(home, away, cap=12):
    goals = np.arange(cap)
    grid = [np.append(poisson.pmf(goals, rate), poisson.sf(cap - 1, rate)) for rate in (home, away)]
    return np.outer(*grid)


@pytest.mark.parametrize(("home", "away", "mode"),
                         [(0.2, 0.2, (0, 0)), (1.2, 1.3, (1, 1)), (2.2, 0.2, (2, 0)),
                          (3.2, 0.4, (3, 0)), (4.2, 0.5, (4, 0)), (0.6, 3.3, (0, 3)),
                          (2.9, 2.4, (2, 2)), (1.3, 0.2, (1, 0))])
def test_top_five_matches_full_search_for_attack_defence_and_venue(home, away, mode):
    a, b = shadow.explicit_grid(grid(home, away)), shadow.explicit_grid(grid(1.1, 1.4))
    assert np.unravel_index(a.argmax(), a.shape) == mode
    lines = shadow.top_five(a, b)
    expected = sorted(((x, y, a[x] * b[y]) for x, y in product(np.ndindex(a.shape), np.ndindex(b.shape))),
                      key=lambda r: (-r[2], r[0], r[1]))[:5]
    assert lines == tuple(expected)
    assert len({(x, y) for x, y, _ in lines}) == 5
    assert shadow.coverage(lines) == pytest.approx(sum(x[2] for x in expected))


def test_tail_is_not_a_score_and_extreme_rates_fail_closed_on_shallow_grid():
    with pytest.raises(ValueError, match="certify five"):
        shadow.top_five(shadow.explicit_grid(grid(35, 28)), shadow.explicit_grid(grid(1, 1)))
    extreme = shadow.explicit_grid(grid(35, 28, cap=100))
    lines = shadow.top_five(extreme, extreme.T)
    ((home, away), (opp_home, opp_away), _) = lines[0]
    assert home in (34, 35) and away in (27, 28) and opp_home in (27, 28) and opp_away in (34, 35)
    unresolved = shadow.actual_joint(extreme, extreme, (101, 2), (35, 28))
    assert unresolved["rank"] is None and unresolved["probability"] is None


def test_conditional_fit_preserves_outcomes_folded_tail_and_orientation():
    q = grid(2.6, 0.75)
    rows = [(q, x) for x in [(2, 0), (3, 1), (4, 0), (3, 2), (0, 0), (0, 1)] * 30]
    calibrated = shadow.apply_margin(q, shadow.fit_margin(rows))
    h, a = np.indices(q.shape)
    assert calibrated.sum() == pytest.approx(1)
    assert np.all(calibrated > 0)
    assert np.array_equal(calibrated[-1, :], q[-1, :])
    assert np.array_equal(calibrated[:, -1], q[:, -1])
    assert [calibrated[mask].sum() for mask in (h > a, h == a, h < a)] == pytest.approx(
        [q[mask].sum() for mask in (h > a, h == a, h < a)])
    assert shadow.margin_probabilities(calibrated, "home") == shadow.margin_probabilities(calibrated.T, "away")
    assert calibrated[4, 0] != pytest.approx(q[4, 0])


def test_failure_margin_diagnostics_keep_folded_mass_unallocated():
    q = grid(3, 2, cap=6)
    diagnostic = trial._summary(q)["margin_probabilities"]
    assert diagnostic["omitted_mass"] == pytest.approx(1 - q[:-1, :-1].sum())
    assert diagnostic["keep_clean_sheet"] + diagnostic["concede"] == pytest.approx(q[:-1, :-1].sum())


def test_scheduler_day_windows_respect_sydney_dst():
    start, end = v51_full_evidence.day_window("2026-10-04", 60)
    assert end - start == timedelta(hours=23)
    start, end = v51_full_evidence.day_window("2027-04-04", 60)
    assert end - start == timedelta(hours=25)


def test_sealed_v52_2_day_boundaries():
    assert not trial.sealed_day("2027-01-14")
    assert trial.sealed_day("2027-01-15")
    assert trial.sealed_day("2027-07-14")
    assert not trial.sealed_day("2027-07-15")


def test_eligible_strength_shape_cannot_replace_official_five(monkeypatch):
    incumbent = {"lines": ["v52"]}
    response = {"five": incumbent, "v52": {"selection_arms": {}, "selection_arm": "E"}}
    monkeypatch.setattr(v52_live, "_body", lambda *_: response)
    monkeypatch.setattr(v52_live, "_score_shape_shadow", lambda *_: {})
    challenger = {"status": "shadow_eligible", "five": [["3-0", "2-0"]]}
    monkeypatch.setattr(v52_live, "_strength_shape_shadow", lambda *_: challenger)
    at = datetime(2026, 12, 20, tzinfo=timezone.utc)
    leg = {"matrix": grid(2.1, 0.5, cap=10)}
    body = v52_live._freeze_pair_body(None, "2026-12-20", [(None, leg, leg, None)], at, {}, 60)
    assert body["five"] is incumbent
    assert body["v52"]["selection_arm"] == "E"
    assert body["v52"]["selection_arms"][v52_5_strength_shape.NAME] == challenger
    assert body["v525_primary"]["status"] == "fallback_v52"


def test_duplicate_and_cross_day_fixtures_fail_closed():
    at = datetime(2026, 12, 16, 12, 30, tzinfo=timezone.utc)
    q = shadow.explicit_grid(grid(2, 1))
    a = shadow.Fixture("1", at + timedelta(minutes=15), q, {})
    with pytest.raises(ValueError, match="duplicate"):
        shadow.select_pair([a, a], "2026-12-16", at, timedelta(0))
    later = shadow.Fixture("2", at + timedelta(hours=1), q, {})
    with pytest.raises(ValueError, match="Sydney day"):
        shadow.select_pair([a, later], "2026-12-16", at, timedelta(0))
    model_a = shadow.Fixture("1", a.kickoff, q, {}, frozenset({"team"}))
    model_b = shadow.Fixture("2", a.kickoff, q, {}, frozenset({"team"}))
    assert shadow.select_pair([model_a, model_b], "2026-12-16", at, timedelta(0)) == (None, [])
    with pytest.raises(ValueError, match="cutoff"):
        shadow.select_pair([a], "2026-12-16", at, timedelta(minutes=20))


def test_prospective_capture_is_immutable_and_uses_verified_regulation_results(tmp_path, monkeypatch):
    at = datetime(2026, 12, 16, 8, tzinfo=timezone.utc)
    day = "2026-12-16"
    observe = lambda: at + timedelta(minutes=1)
    folded = grid(2.1, 0.5)
    legs = [{"fixture_id": str(i), "league_id": 39, "home_team_id": str(i * 2),
             "away_team_id": str(i * 2 + 1), "home_team": str(i * 2), "away_team": str(i * 2 + 1),
             "kickoff_utc": (at + timedelta(hours=1, minutes=i)).isoformat()} for i in range(3)]
    lines = shadow.top_five(shadow.explicit_grid(folded), shadow.explicit_grid(folded))
    official = {"status": "frozen", "prospective": True, "sydney_date": day, "fixtures": legs[:2],
                "model_identity": {"series": website_routing.V52_BIG}, "decision_cutoff_utc": at.isoformat(),
                "predicted_at_utc": observe().isoformat(), "grace_minutes": 10,
                "five": {"lines": trial._five(lines), "estimated_coverage": shadow.coverage(lines)}}
    official["record_sha256"] = archive.digest(official)

    class Slates:
        def all_rows_at(self, cutoff):
            assert cutoff == at
            return [{"forecast": f, "market": {"bookmakers": list(range(5))}, "probs": {(2, 0): .2}, "exact_pool": True}
                    for f in legs]

        def model(self, row, cutoff):
            return {"row": row, "matrix": folded, "core_evidence": True}

        def weights(self, cutoff):
            return {}

    monkeypatch.setattr(v52_5_prematch, "load_settled", lambda *_a, **_k: ([], {}))
    monkeypatch.setattr(v52_5_prematch, "snapshot", lambda *_a: {"market_grid": folded.tolist(),
                                                               "feature_availability": {"xg": False, "lineups": False}})
    assert trial.capture(tmp_path / "late", Slates(), day, official, lambda: at + timedelta(minutes=20), 60) == (
        "outside_publication_window")
    assert trial.capture(tmp_path, Slates(), day, official, observe, 60) == "insufficient_authenticated_training"
    path = trial._path(tmp_path, day)
    original = path.read_bytes()
    assert trial.capture(tmp_path, Slates(), day, official, observe, 60) == "already_recorded"
    assert path.read_bytes() == original
    verified = at + timedelta(hours=3)
    finals = {("API-Football", leg["fixture_id"]): {**leg, "status": "AET", "provider": "API-Football",
              "score_basis": "regulation", "home_goals": 4, "away_goals": 1, "verified_at_utc": verified.isoformat()}
              for leg in legs}
    finals[("API-Football", "0")]["corrected_at_utc"] = (verified + timedelta(hours=1)).isoformat()
    pending = trial.evaluate(tmp_path, verified, finals)
    assert pending["arms"]["official_arm_e"]["pending"] == 1
    settled = trial.evaluate(tmp_path, verified + timedelta(hours=1), finals, publish=True)
    assert settled["arms"]["official_arm_e"]["verified"] == 1
    assert settled["arms"]["official_arm_e"]["hits"] == 0
    assert (path.parent.parent / "failures" / f"{day}_official_arm_e.json").is_file()
    assert path.read_bytes() == original
