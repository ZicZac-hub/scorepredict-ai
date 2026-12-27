"""Provider and news checks use injected replies. No paid requests in tests."""
from datetime import timedelta
import json

import pytest
import requests

import llm_research_panel as panel
from test_llm_shared_evidence_capture import NOW, Response, VOTE, row, setup_capture
from test_zz_agent_news import ENV, F, Reply, openai
import zz_agent_news as news
import zz_agents as agents
from zz_agent_tools import read, write


def test_gemini_rate_limit_across_fixtures_respects_retry_after_and_still_uses_openai(tmp_path, monkeypatch):
    when = news.utc("2026-12-25T06:00:00Z")
    monkeypatch.setattr(news, "targets", lambda *a: [F, {**F, "fixture_id": "8"}])
    refused = Reply({}, 429)
    refused.headers = {"Retry-After": "7200"}
    sent = []

    def post(url, **kwargs):
        sent.append(url)
        return refused if "googleapis" in url else openai("NONE")

    def run(now):
        ctx = agents.Context(agents.Orchestrator(tmp_path, now=now, env=ENV), "zz-news", {"kind": "search"})
        return news.search(ctx, post)["metrics"]

    assert run(when)["retry_at"] == {"gemini": (when + timedelta(hours=2)).isoformat()}
    assert run(when + timedelta(minutes=5))["services"] == {"gemini": "quota_or_rate_limit", "openai": "working"}
    assert sum("googleapis" in url for url in sent) == 1 and len(sent) == 3
    assert run(when + timedelta(minutes=35))["searches_today"] == 3
    run(when + timedelta(hours=2))
    assert sum("googleapis" in url for url in sent) == 2


def test_after_grok_rejection_change_transport_on_next_slot_without_an_extra_request(tmp_path, monkeypatch):
    env = setup_capture(monkeypatch, row())
    write(tmp_path / "status.json", {"last_attempt_at_utc": (NOW - timedelta(hours=6)).isoformat(),
                                    "last_attempt_errors": {"grok": {"reason": "invalid_request_or_model"}}})
    sent = []
    def post(url, **kwargs):
        sent.append(url)
        if "api.x.ai" in url:
            assert url == "https://api.x.ai/v1/responses" and kwargs["allow_redirects"] is False
            assert kwargs["json"]["store"] is False and kwargs["json"]["max_output_tokens"] == 800
            return Response({"status": "completed", "output": [{"type": "message", "content": [
                {"type": "output_text", "text": json.dumps(VOTE)}]}]})
        return Response({"choices": [{"message": {"content": json.dumps(VOTE)}}]})
    status = panel.capture(now=NOW, clock=lambda: NOW, environ=env, root=tmp_path, request=post)
    assert status["actual_model_requests"] == status["actual_successful_ai_votes"] == len(sent) == 2
    assert status["last_attempt_errors"] == {}
    assert status["services"]["grok"]["transport"] == "responses"
    assert "private-grok-key" not in json.dumps(status)


def test_incomplete_responses_api_cannot_count_as_a_vote():
    with pytest.raises(ValueError):
        panel._extract(Response({"status": "incomplete", "output": [{"type": "message", "content": [
            {"type": "output_text", "text": json.dumps(VOTE)}]}]}), "grok")


def test_setup_failure_waits_for_next_probe_and_never_copies_credentials(tmp_path, monkeypatch):
    env = setup_capture(monkeypatch, row())
    calls = []
    def post(url, **kwargs):
        calls.append(url)
        return Reply({"error": {"message": "sensitive response"}}, 401)
    for at in (NOW, NOW + timedelta(minutes=10)):
        out = panel.capture(now=at, clock=lambda: at, environ=env, root=tmp_path, request=post)
    assert len(calls) == 2 and not out["actual_model_requests"]
    assert out["provider_coverage"]["grok"]["deferred"] == 1 and out["captured"] == 0
    assert set(out["last_attempt_errors"]) == {"grok", "openai"}
    saved = json.dumps(read(tmp_path / "status.json"))
    assert "sensitive response" not in saved and "private-openai-key" not in saved


def test_cohere_has_a_bounded_longer_timeout():
    def post(url, **kwargs):
        assert kwargs["timeout"] == 40 and not kwargs["allow_redirects"]
        raise requests.ReadTimeout()
    with pytest.raises(requests.ReadTimeout):
        panel.ask("cohere", "testing", "test", "prompt", request=post)


def test_prior_panel_receipts_distinguish_partial_coverage_from_a_missing_vote(tmp_path):
    from zz_agent_tasks import research_coverage
    root = tmp_path / "llm_research"
    ctx = agents.Context(agents.Orchestrator(tmp_path, now=NOW), "zz-data", {"kind": "freshness"})
    errors = {"cohere": {"reason": "provider_timeout"}, "claude": {"reason": "billing_required"}}
    write(root / "status.json", {"last_attempt_errors": errors, "provider_error_details": errors, "captured": 2,
          "configured_providers": list(errors), "selected_fixture_ids": ["5", "6"], "matched_original_forecast_ids": ["A", "B"],
          "checked_at_utc": (NOW - timedelta(minutes=10)).isoformat()})
    for fid, source, name in (("5", "A", "cohere"), ("6", "stale", "claude")):
        write(root / f"forecasts/API-Football_{fid}_x.json", {"fixture_id": fid, "source_forecast_id": source,
              "research_only": True, "provider": "API-Football", "votes": {name: VOTE}, "research_as_of_utc": NOW.isoformat(),
              "captured_at_utc": NOW.isoformat(), "kickoff_utc": (NOW + timedelta(minutes=30)).isoformat()})
    got = research_coverage(ctx)
    assert got["failed"] == 1 and got["partial"] == ["cohere"] and got["accepted"] == {"cohere": 1}
    assert {x["code"] for x in ctx.found} == {"research_ai", "research_partial"}


def test_worker_refresh_only_after_first_comparison_arrives(tmp_path):
    import zz_agent_watch as watch
    write(tmp_path / "zz_agents/results.json", {
        "zz-audit.five_results": {"metrics": {"engine_check": {"state": "checked"}}},
        "zz-scores.five_fit": {"metrics": {"engine_check": {"state": "waiting"}}}})
    assert not watch.initial_comparison(tmp_path)
    write(tmp_path / "v64/comparison.json", {})
    assert watch.initial_comparison(tmp_path) == (("zz-scores", "five_fit"),)
