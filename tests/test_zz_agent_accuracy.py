from datetime import datetime, timezone, timedelta
import math

import pytest

import zz_agent_tasks as tasks
import v28_independent_pair_trial as slates
from test_v28_independent_pair_trial import SELECT, match
from continuous_accuracy_bot import assemble


def test_closed_fixtures_are_not_bad_clocks():
    rec = match(1, age_hours=1)
    past = {**rec, "kickoff_utc": (SELECT - timedelta(minutes=15)).isoformat()}
    late = {**rec, "kickoff_utc": rec["captured_at_utc"]}
    assert slates.eligible_slate([past, late], SELECT)[1] == {"fixture_already_started": 1, "invalid_source_time": 1}


def test_missed_lines_have_verified_scores():
    observed = {"frozen_ticket_failure_attribution": {"v8_optimal_original": {"both_leg_scores_absent": 254}}}
    d = assemble(None, None, None, observed, None, now=datetime.now(timezone.utc))
    assert d["v34_diagnosis"]["verified_pairs_neither_score_selected"] == 254
    assert "both_actual_leg_scores_missing" not in d["v34_diagnosis"]


def test_probabilities_and_brier_are_for_three_outcomes():
    from zz_agent_accuracy import summary
    rows = [([.65, .20, .15], 0), ([.05, .40, .55], 1)]
    r = summary(rows)
    assert r["hits"] == 1 and r["n"] == 2 and r["accuracy"] == .5
    assert r["brier"] == pytest.approx((.35**2+.2**2+.15**2+.05**2+.6**2+.55**2)/2)
    assert r["log_loss"] == pytest.approx(-math.log(.65*.4)/2, abs=1e-6)
    assert sum(b["n"] for b in r["calibration"]) == 2
    assert summary([])["accuracy"] is None


def test_prediction_after_real_start_is_excluded(tmp_path):
    f = {"fixture_id": "8", "home_team_id": "4", "away_team_id": "6", "kickoff_utc": SELECT.isoformat()}
    early = (SELECT - timedelta(minutes=15)).isoformat()
    finals = {"8": (2, 0, early, "FT", "4", "6")}
    assert tasks.leg_final(tmp_path, f, finals, SELECT + timedelta(hours=4), issued=early) == ("void", None)


def test_one_expired_list_or_late_update_keeps_the_pick_out_of_the_benchmark_only():
    from zz_agent_accuracy import report
    stamp = SELECT.isoformat()
    pred = {"home_win": .6, "draw": .2, "away_win": .2}
    books = [{"bookmaker": name, "provider_update_utc": (SELECT-timedelta(hours=6)).isoformat(),
              "receipt_utc": (SELECT-timedelta(minutes=90)).isoformat()} for name in "ABCD"]
    grid = [[0.] * 11 for _ in range(11)]
    grid[0][0], grid[0][1], grid[1][0] = .3, .5, .2
    def game(rows):
        return {"cutoff_utc": stamp, "predicted_at_utc": stamp, "v52_prediction": pred, "market_grid": grid,
                "fixture": {"kickoff_utc": (SELECT+timedelta(hours=1)).isoformat(),
                            "market_quality": {"books": rows}, "bookmakers": list("ABCD")}}
    older = [*books[:3], {**books[3], "provider_update_utc": (SELECT-timedelta(hours=6, seconds=1)).isoformat()}]
    late = [*books[:3], {**books[3], "receipt_utc": (SELECT+timedelta(seconds=1)).isoformat()}]
    data = report([("1-0", game(books)), ("0-1", game(older)), ("1-1", game(late))])
    assert data["production"]["n"] == 3 and data["production"]["hits"] == 1
    assert data["on_market_matches"]["n"] == data["frozen_market_model"]["n"] == 1
    assert data["frozen_market_model"]["hits"] == 0
    assert data["prices_at_cutoff"] == {"fresh": 1, "expired": 1, "invalid_time": 1}


def test_settlement_report_cannot_call_an_api_or_surface_saved_memo(tmp_path, monkeypatch):
    import json
    import continuous_accuracy_bot as bot
    from v65_1_page import latest_audit
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("OPENAI_API_KEY", "unused")
    monkeypatch.setattr(bot, "api_research_memo", lambda *a, **kw: pytest.fail("unexpected research request"))
    note = tmp_path / ("openai_research_" + SELECT.date().isoformat() + ".json")
    note.write_text(json.dumps({"memo": "Model extra-time and penalty shootouts"}))
    assert not bot.in_scope_memo("Predict extra time")
    assert not bot.in_scope_memo("Include penalty shootouts")
    assert bot.in_scope_memo("Study regulation goals")
    results = tmp_path / "data/zz_agents/results.json"
    results.parent.mkdir(parents=True)
    def publish(at):
        record = {"at": at.isoformat(), "metrics": {"wdl": {"production": {"n": 3, "hits": 2}}}}
        results.write_text(json.dumps({"zz-audit.accuracy": record}))
    publish(SELECT + timedelta(seconds=1))
    assert latest_audit([tmp_path/"data"], SELECT) is None
    assert bot.settlement_health(SELECT)["match_audit"]["recent"] is False
    publish(SELECT-timedelta(hours=4))
    assert "n" not in bot.settlement_health(SELECT)["match_audit"]
    publish(SELECT)
    assert latest_audit([tmp_path/"data"], SELECT)[0] == SELECT
    status = bot.run(root=tmp_path, now=SELECT, manual_retry=True, settlement_report=True)
    assert status["settlement_health"]["match_audit"]["hits"] == 2
    assert status["ai_connection"] == "offline_settlement_only" and "ai_memo" not in status
    assert "extra-time" in note.read_text()
    assert not list(tmp_path.glob("openai_attempt*"))
    assert bot.run(root=tmp_path, now=SELECT)["ai_connection"] == "saved_memo_invalid"
