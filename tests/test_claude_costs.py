"""What Claude costs: the price of the exact model, one limit a UTC day for V65 and V68 together."""
from datetime import datetime, timedelta, timezone
import json

import pytest

import claude_costs as money
import llm_research_panel as panel
import v68_ai as ai
from test_llm_claude_answers import VOTE, Answer

OLD = "claude-haiku-4-5-20251001"
NOW = datetime(2026, 12, 31, 1, tzinfo=timezone.utc)
MILLION = {"input_tokens": 1_000_000, "output_tokens": 1_000_000}


# ------------------------------------------------------------------ the price

@pytest.mark.parametrize("model, dollars", [("claude-opus-5-6", 24.), ("claude-sonnet-5-6", 12.), ("claude-fable-5-2", 48.), (OLD, 6.)])
def test_every_known_model_has_its_own_price(model, dollars):
    assert money.dollars(model, MILLION) == pytest.approx(dollars)


def test_haiku_4_5_is_not_counted_as_haiku_5_5():
    small = {"input_tokens": 50_000, "output_tokens": 2_000}
    assert money.dollars("claude-haiku-5-5", small) == pytest.approx(.006) and money.dollars(OLD, small) == pytest.approx(.06)


@pytest.mark.parametrize("model", ["claude-haiku-9", "claude-haiku-5-5-preview", "claude-opus", "", None, "gpt"])
def test_an_unknown_model_counts_as_the_dearest(model):
    assert money.dollars(model, MILLION) == max(money.dollars(m, MILLION) for m in (*money.PRICES, "an unknown one")) >= 90.


def test_the_small_model_is_dearer_with_a_long_question_and_the_cache_and_searches_count():
    long = {"input_tokens": 60_000, "cache_creation_input_tokens": 30_000, "cache_read_input_tokens": 20_000, "output_tokens": 1000}
    assert money.dollars("claude-haiku-5-5", long) == pytest.approx((60_000*.5 + 30_000*.625 + 20_000*.05 + 1000*2.5)/1e6)
    assert money.dollars("claude-sonnet-5-6", {"server_tool_use": {"web_search_requests": 3}}) == pytest.approx(.03)


def test_the_most_a_question_can_cost_is_known_before_it_is_asked():
    assert money.most("claude-sonnet-5-6", 11_000, 4_000) >= money.dollars("claude-sonnet-5-6", {"input_tokens": 5_500, "output_tokens": 4_000})


# ------------------------------------------------------------------ the model

def test_the_old_model_is_replaced_by_a_current_one_and_any_other_choice_stays():
    assert money.current(OLD) == money.MODEL == "claude-sonnet-5-6" and money.current("claude-opus-5-6") == "claude-opus-5-6" and money.current("") == money.MODEL
    assert panel.settings({"ANTHROPIC_API_KEY": "k", "ANTHROPIC_MODEL": OLD})["claude"] == ("k", money.MODEL)
    assert ai.configured({"ANTHROPIC_API_KEY": "k", "ANTHROPIC_MODEL": OLD})["claude"] == ("k", money.MODEL) == ai.configured({"ANTHROPIC_API_KEY": "k"})["claude"]


# ------------------------------------------------------------------ one limit for both

def test_the_two_shares_can_never_pass_the_one_limit():
    assert sum(money.SHARES.values()) == pytest.approx(money.DAILY_USD) == 2. and set(money.SHARES) == {"V65", "V68"} and ai.DAILY_USD == money.SHARES["V68"]


def world(monkeypatch):
    row = {"provider": "API-Football", "fixture_id": "7", "home_team": "A", "away_team": "B", "home_team_id": "1", "away_team_id": "2", "competition": "X", "kickoff_utc": (NOW + timedelta(hours=5)).isoformat(),
           "captured_at_utc": (NOW - timedelta(hours=1)).isoformat(), "model_key": "v8", "input_digest": "a"*64, "forecast_id": "f", "expected_goals": {"home": 1.2, "away": 1.}, "top10_scores": [{"score": "1-0", "probability": .1}], "predicted_score": [1, 0],
           "outcome_probabilities": {"home": .4, "draw": .3, "away": .3}}
    monkeypatch.setattr(panel, "read_latest", lambda source: {"f": row})
    monkeypatch.setattr(panel, "independent_xg_evidence", lambda *a, **k: {"status": "missing_or_unqualified"})


def capture(root, request, env=None):
    env = {"LLM_RESEARCH_ENABLED": "true", "ANTHROPIC_API_KEY": "k", "ANTHROPIC_MODEL": "claude-sonnet-5-6", **(env or {})}
    return panel.capture(NOW, environ=env, root=root, source=root/"v10", request=request, clock=lambda: NOW, provider_root=root/"p", history_cache_root=root/"h")


def test_the_panel_writes_down_what_claude_cost_and_adds_to_the_day(tmp_path, monkeypatch):
    world(monkeypatch)
    (tmp_path/"status.json").write_text(json.dumps({"claude_spend": {"2026-12-30": .2, "2026-12-31": .01}}))
    got = capture(tmp_path, lambda url, **kw: Answer(json.dumps(VOTE), usage={"input_tokens": 5000, "output_tokens": 1000}))
    assert got["claude_spend"] == {"2026-12-30": .2, "2026-12-31": pytest.approx(.03)} and got["claude_limit"] == money.SHARES["V65"]
    rec = json.loads(next((tmp_path/"forecasts").glob("*.json")).read_text())
    assert rec["requests"]["claude"]["dollars"] == pytest.approx(.02)
    assert money.of_panel(tmp_path, "2026-12-31") == pytest.approx(.03)


def test_a_pass_without_a_question_keeps_the_day(tmp_path, monkeypatch):
    monkeypatch.setattr(panel, "read_latest", lambda source: {})
    (tmp_path/"status.json").write_text(json.dumps({"claude_spend": {"2026-12-31": .11}}))
    assert capture(tmp_path, None)["claude_spend"] == {"2026-12-31": .11}
    assert capture(tmp_path, None, {"LLM_RESEARCH_ENABLED": "false"})["claude_spend"] == {"2026-12-31": .11}


def test_nothing_is_asked_when_the_dearest_answer_would_not_fit(tmp_path, monkeypatch):
    world(monkeypatch)
    (tmp_path/"status.json").write_text(json.dumps({"claude_spend": {"2026-12-31": money.SHARES["V65"] - .01}}))

    def never(url, **kw):
        raise AssertionError("no question may leave")
    got = capture(tmp_path, never)
    assert got["fixture_outcomes"]["7"]["claude"] == {"state": "deferred", "reason": "daily_budget_used"} and got["claude_spend"]["2026-12-31"] == pytest.approx(money.SHARES["V65"] - .01)


def test_a_question_that_ran_out_of_time_counts_as_the_most(tmp_path, monkeypatch):
    import requests
    world(monkeypatch)

    def slow(url, **kw):
        raise requests.ReadTimeout()
    got = capture(tmp_path, slow)
    assert got["claude_spend"]["2026-12-31"] > .04


def test_v68_leaves_out_what_the_panel_has_spent_beyond_its_share(tmp_path, monkeypatch):
    monkeypatch.setattr(money, "OUTSIDE", {})
    (tmp_path/"llm_research").mkdir()
    (tmp_path/"llm_research/status.json").write_text(json.dumps({"claude_spend": {"2026-12-31": .5}}))
    assert ai.limit(tmp_path, "2026-12-31") == pytest.approx(1.5) and ai.limit(tmp_path, "2026-12-30") == pytest.approx(1.7)
    ai.pay(tmp_path, "2026-12-31", .25)
    both = ai.day_record(tmp_path, "2026-12-31")
    assert both == {"day": "2026-12-31", "V65": .5, "V68": .25, "tests": 0., "total": .75, "limit": 2., "left": 1.25}


# ------------------------------------------------------------------ one real check on GitHub

def facts_of(root):
    from v56_double import seal
    fixtures = [{"fixture_id": str(n), "home_team_id": str(n + 1), "away_team_id": str(n + 2), "kickoff_utc": (NOW + timedelta(hours=9)).isoformat()} for n in (10, 20)]
    folder = root/"zz_agents"
    (folder/"exact_five_big").mkdir(parents=True)
    (folder/"matches").mkdir()
    view = seal({"prediction_engine": "V65", "preview_only": True, "expires": (NOW + timedelta(hours=1)).isoformat(), "as_of": NOW.isoformat(), "day": "2027-01-01", "fixtures": fixtures})
    (folder/"exact_five_big/v65_preview.json").write_text(json.dumps(view))
    for f in fixtures:
        (folder/"matches"/f"{f['fixture_id']}.json").write_text(json.dumps({"fixture_id": f["fixture_id"], "kickoff": f["kickoff_utc"], "made_at": (NOW - timedelta(hours=1)).isoformat(), "home": "Alpha", "away": "Beta", "home_view": {"all": {"n": 5}}, "away_view": {"all": {"n": 5}}}))


def test_the_check_saves_the_accepted_answer_with_its_end_and_price_and_no_text(tmp_path):
    from scripts import claude_answer_check as check
    facts_of(tmp_path)
    sent = []

    def post(url, **kw):
        sent.append(kw["json"])
        return Answer("words that stay private", json.dumps(VOTE), usage={"input_tokens": 3000, "output_tokens": 500})
    env = {"ANTHROPIC_API_KEY": "sk-secret", "ANTHROPIC_MODEL": OLD}
    got = check.run(tmp_path, NOW, env, post)
    path = tmp_path/"llm_research/claude_check.json"
    assert got == json.loads(path.read_text()) and got["accepted"] and got["match"] == "Alpha v Beta" and got["model"] == "claude-sonnet-5-6"
    assert got["vote"]["score"] == [1, 0] and got["answer"]["stop_reason"] == "end_turn" and got["answer"]["dollars"] == pytest.approx(.011) and got["weight_in_any_forecast"] == 0
    assert "secret" not in path.read_text() and "private" not in path.read_text() and money.of_panel(tmp_path/"llm_research", "2026-12-31") == pytest.approx(.011)
    assert check.run(tmp_path, NOW, env, post) is None and len(sent) == 1                       # once a UTC day


def test_the_check_says_why_an_answer_was_refused_and_asks_nothing_without_money_or_key(tmp_path):
    from scripts import claude_answer_check as check
    facts_of(tmp_path)
    (tmp_path/"llm_research").mkdir()
    (tmp_path/"llm_research/status.json").write_text(json.dumps({"claude_spend": {"2026-12-31": .29}}))
    env = {"ANTHROPIC_API_KEY": "k", "ANTHROPIC_MODEL": "claude-sonnet-5-6"}
    assert check.run(tmp_path, NOW, env, None) is None and check.run(tmp_path, NOW, {}, None) is None
    (tmp_path/"llm_research/status.json").write_text("{}")
    got = check.run(tmp_path, NOW, env, lambda url, **kw: Answer("no object here"))
    assert got["accepted"] is False and got["reason"] == "invalid_json_response" and "vote" not in got


def test_the_panel_counts_the_check_as_well(tmp_path, monkeypatch):
    world(monkeypatch)
    (tmp_path/"claude_check.json").write_text(json.dumps({"day": "2026-12-31", "answer": {"dollars": .28}}))
    got = capture(tmp_path, None)
    assert got["fixture_outcomes"]["7"]["claude"]["reason"] == "daily_budget_used"
