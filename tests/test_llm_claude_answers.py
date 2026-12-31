"""Claude's answer to the outside panel: asked for as structured JSON, read from the last text block, its end written down."""
from datetime import datetime, timedelta, timezone
import json

import pytest

import llm_research_panel as panel
from provider_response_diagnostics import ProviderResponseError, check_completion

VOTE = {"home_win": .5, "draw": .3, "away_win": .2, "exact_home": 1, "exact_away": 0, "factors": ["form"], "uncertainty": "medium"}


class Answer:
    def __init__(self, *texts, stop="end_turn", usage=None):
        self.payload = {"stop_reason": stop, "content": [b if isinstance(b, dict) else {"type": "text", "text": b} for b in texts], "usage": usage or {"input_tokens": 1200, "output_tokens": 180}}

    def raise_for_status(self):
        pass

    def json(self):
        return self.payload


def ask(answer, note=None):
    seen = {}

    def post(url, **kw):
        seen.update(url=url, **kw)
        return answer
    return panel.ask("claude", "key", "claude-sonnet-5-6", "facts", request=post, note=note), seen


def test_the_request_asks_for_the_schema_and_leaves_room_to_think():
    _, seen = ask(Answer(json.dumps(VOTE)))
    body = seen["json"]
    form = body["output_config"]["format"]
    assert form["type"] == "json_schema" and form["schema"]["additionalProperties"] is False and set(form["schema"]["required"]) == set(VOTE) == set(form["schema"]["properties"])
    assert body["max_tokens"] >= 4000 and seen["timeout"] >= 60 and seen["allow_redirects"] is False


@pytest.mark.parametrize("texts", [
    [json.dumps(VOTE)],
    ["I weigh the form first.", json.dumps(VOTE)],
    [{"type": "thinking", "thinking": "{not json}"}, "Here is my view:", json.dumps(VOTE)],
    ["Here is the forecast: " + json.dumps(VOTE)],
    [json.dumps(VOTE) + "\n\nThe home side is favoured."],
    ["```json\n" + json.dumps(VOTE) + "\n```\nGood luck."],
])
def test_a_sentence_before_or_after_the_answer_does_not_lose_it(texts):
    vote, _ = ask(Answer(*texts))
    assert vote["score"] == [1, 0] and vote["home"] == pytest.approx(.5)


def test_an_answer_without_json_is_still_refused():
    with pytest.raises(json.JSONDecodeError):
        ask(Answer("The home side should win one nil."))


def test_the_end_of_the_answer_is_noted_and_its_text_never():
    note = {}
    ask(Answer("secret words", json.dumps(VOTE)), note)
    assert note == {"stop_reason": "end_turn", "input_tokens": 1200, "output_tokens": 180, "dollars": .0042}
    note = {}
    with pytest.raises(ProviderResponseError):
        ask(Answer('{"home_win": .5', stop="max_tokens"), note)
    assert note["stop_reason"] == "max_tokens"
    note = {}
    ask(Answer(json.dumps(VOTE), stop="words from the provider with a key"), note)
    assert note["stop_reason"] == "other"


@pytest.mark.parametrize("stop, reason", [("schema_enforcement_failed", "provider_generation_failed"), ("server_timeout", "provider_timeout")])
def test_the_newer_ways_to_end_early_are_no_answer(stop, reason):
    with pytest.raises(ProviderResponseError) as e:
        check_completion({"stop_reason": stop}, "claude")
    assert e.value.reason == reason


def test_the_saved_record_and_the_status_hold_the_end_and_no_text(tmp_path, monkeypatch):
    now = datetime(2026, 12, 31, 1, tzinfo=timezone.utc)
    row = {"provider": "API-Football", "fixture_id": "7", "home_team": "A", "away_team": "B", "home_team_id": "1", "away_team_id": "2", "competition": "X", "kickoff_utc": (now + timedelta(hours=5)).isoformat(),
           "captured_at_utc": (now - timedelta(hours=1)).isoformat(), "model_key": "v8", "input_digest": "a"*64, "forecast_id": "f", "expected_goals": {"home": 1.2, "away": 1.}, "top10_scores": [{"score": "1-0", "probability": .1}], "predicted_score": [1, 0],
           "outcome_probabilities": {"home": .4, "draw": .3, "away": .3}}
    monkeypatch.setattr(panel, "read_latest", lambda source: {"f": row})
    monkeypatch.setattr(panel, "independent_xg_evidence", lambda *a, **k: {"status": "missing_or_unqualified"})
    env = {"LLM_RESEARCH_ENABLED": "true", "ANTHROPIC_API_KEY": "k", "ANTHROPIC_MODEL": "claude-sonnet-5-6"}
    got = panel.capture(now, environ=env, root=tmp_path, source=tmp_path/"v10", request=lambda url, **kw: Answer("private words", json.dumps(VOTE)), clock=lambda: now, provider_root=tmp_path/"p", history_cache_root=tmp_path/"h")
    assert got["captured"] == 1 and got["fixture_outcomes"]["7"]["claude"] == {"state": "accepted", "stop_reason": "end_turn"}
    text = "".join(p.read_text() for p in tmp_path.rglob("*.json"))
    rec = json.loads(next((tmp_path/"forecasts").glob("*.json")).read_text())
    assert rec["requests"]["claude"]["stop_reason"] == "end_turn" and rec["votes"]["claude"]["score"] == [1, 0] and "private words" not in text
