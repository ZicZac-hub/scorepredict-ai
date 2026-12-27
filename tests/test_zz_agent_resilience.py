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
        if url != "https://api.openai.com/v1/chat/completions":
            assert url == "https://api.grok.com/v1/responses" and kwargs["allow_redirects"] is False
            assert kwargs["json"]["store"] is False and kwargs["json"]["max_output_tokens"] == 800
            fmt = kwargs["json"]["text"]["format"]
            assert fmt["type"] == "json_schema" and fmt["strict"] is True
            assert fmt["schema"]["additionalProperties"] is False
            assert set(fmt["schema"]["required"]) == set(VOTE) | {"factors", "uncertainty"}
            assert kwargs["json"]["input"][0]["role"] == "user"
            return Response({"status": "completed", "output": [{"type": "message", "content": [
                {"type": "output_text", "text": json.dumps({**VOTE, "factors": [], "uncertainty": "limited"})}]}]})
        return Response({"choices": [{"message": {"content": json.dumps(VOTE)}}]})
    status = panel.capture(now=NOW, clock=lambda: NOW, environ=env, root=tmp_path, request=post)
    assert status["actual_model_requests"] == status["actual_successful_ai_votes"] == len(sent) == 2
    assert status["last_attempt_errors"] == {}
    assert status["services"]["grok"]["transport"] == "responses"
    assert "private-grok-key" not in json.dumps(status)
    assert status["fixture_outcomes"]["900"]["grok"] == {"state": "accepted"}


def test_grok_43_uses_responses_from_first_slot_and_keeps_each_failure(tmp_path, monkeypatch):
    import sys
    from types import SimpleNamespace
    env = setup_capture(monkeypatch, row())
    env.update(XAI_MODEL="grok-4.3", LLM_RESEARCH_MAX_MATCHES="2")
    other = {**row(200), "forecast_id": "other", "fixture_id": "901", "home_team": "Third",
             "away_team": "Fourth", "home_team_id": "33", "away_team_id": "44"}
    monkeypatch.setattr(panel, "read_latest", lambda source: {"first": row(), "second": other})
    # Fix both selected legs regardless of any other day's production records on disk.
    monkeypatch.setitem(sys.modules, "v45_daily_selection", SimpleNamespace(
        _scan=lambda *args: ({"2034-11-20": [row(), other]}, None, None),
        rank_pairs=lambda rows: [(0, rows)], PREVIEW_LEAD=timedelta(hours=5)))
    calls = []

    def post(url, **kwargs):
        calls.append(url)
        if "api.openai.com" in url:
            return Response({"choices": [{"message": {"content": json.dumps(VOTE)}}]})
        assert url == "https://api.grok.com/v1/responses"
        assert kwargs["json"]["model"] == "grok-4.3"
        if calls.count(url) == 1:
            return Response({"status": "incomplete", "incomplete_details": {"reason": "max_output_tokens"},
                             "output": []})
        return Reply({"error": {"message": "sensitive reply"}}, 400)

    status = panel.capture(now=NOW, clock=lambda: NOW, environ=env, root=tmp_path,
                           source=tmp_path / "ledger", request=post)
    assert len(calls) == status["actual_model_requests"] == status["planned_model_requests"] == 4
    assert status["actual_successful_ai_votes"] == status["captured"] == 2
    saved = read(tmp_path / "status.json")
    outcomes = saved["fixture_outcomes"]
    assert outcomes["900"]["grok"]["reason"] == "provider_output_limit"
    assert outcomes["901"]["grok"]["http_status"] == 400
    assert all(o["grok"]["state"] == "rejected" and o["openai"]["state"] == "accepted"
               for o in outcomes.values())
    assert "sensitive reply" not in json.dumps(saved) and "private-grok-key" not in json.dumps(saved)
    idle = panel.capture(now=NOW, clock=lambda: NOW, environ=env, root=tmp_path,
                         source=tmp_path / "ledger", request=post)
    assert len(calls) == 4 and not idle["actual_model_requests"]
    assert not idle["fixture_outcomes"] and idle["last_attempt_fixture_outcomes"] == outcomes


def test_incomplete_responses_api_cannot_count_as_a_vote():
    with pytest.raises(ValueError):
        panel._extract(Response({"status": "incomplete", "output": [{"type": "message", "content": [
            {"type": "output_text", "text": json.dumps(VOTE)}]}]}), "grok")


def shared_preview(root):
    from v64_worker import seal
    other = {**row(195), "forecast_id": "other", "fixture_id": "901", "home_team": "Home B",
             "away_team": "Away B", "home_team_id": "33", "away_team_id": "44"}
    at = (NOW - timedelta(minutes=10)).isoformat()
    pair = {"day": "2034-11-20", "expires": (NOW + timedelta(minutes=20)).isoformat(), "preview_only": True}
    write(root / "v64/switch.json", {"mode": "shadow"})
    write(root / "v64/status.json", {"mode": "shadow", "official_engine": "V63", "checked_at": at})
    write(root / "v64/comparison.json", seal({"checked_at": at, "primary": "V63", "shadow": "V64",
          "research_only": True, "promotion": "manual review only", "preview": {**pair, "cutoff": at,
          "made": at, "state": "forecast", "ids": ["900", "901"], "v64": ["PRIVATE-SHADOW-LINE"]}}))
    write(root / "zz_agents/exact_five_big/v63_preview.json", seal({
        **pair, "prediction_engine": "V63", "state": "preview only", "as_of": NOW.isoformat(),
        "fixtures": [row(), other], "lines": ["PRIVATE-PRIMARY-LINE"]}))
    return {("API-Football", f["fixture_id"]): f for f in (row(), other)}


def test_shared_pair_can_reorder_two_existing_slots_without_sending_either_preview(tmp_path, monkeypatch):
    import sys
    from types import SimpleNamespace
    import zz_agent_shadow as monitor
    env = setup_capture(monkeypatch, row())
    env["LLM_RESEARCH_MAX_MATCHES"] = "2"
    sources = shared_preview(tmp_path)
    prior = [{**row(125), "fixture_id": "30"}, {**row(140), "fixture_id": "31"}]
    monkeypatch.setattr(panel, "read_latest", lambda source: sources)
    monkeypatch.setitem(sys.modules, "v45_daily_selection", SimpleNamespace(
        _scan=lambda *args: ({"2034-11-20": prior}, None, None),
        rank_pairs=lambda rows: [(0, rows)], PREVIEW_LEAD=timedelta(hours=5)))
    sent = []

    def post(url, **kwargs):
        sent.append(kwargs["json"])
        return Response({"choices": [{"message": {"content": json.dumps(VOTE)}}]})

    status = panel.capture(now=NOW, clock=lambda: NOW, environ=env, root=tmp_path / "llm_research",
                           source=tmp_path / "ledger", request=post)
    assert status["shared_preview"]["state"] == "selected" and not status["v45_pair_priority"]
    assert status["selected_fixture_ids"] == ["900", "901"] and status["captured"] == 2
    assert len(sent) == status["model_request_budget"] == 4 and "PRIVATE-" not in json.dumps(sent)
    assert monitor.panel_overlap(tmp_path, ["900", "901"]) == 2
    assert monitor.panel_overlap(tmp_path, ["30", "31"]) == 0


def test_shared_preview_never_expands_slots_or_overrides_evidence_checks(tmp_path):
    candidates = shared_preview(tmp_path)
    key = ("API-Football", "901")
    select = lambda: panel.shared_pair(tmp_path, NOW, candidates, set(), 2)
    assert len(select()[0]) == 2
    assert not panel.shared_pair(tmp_path, NOW, candidates, set(), 1)[0]
    assert not panel.shared_pair(tmp_path, NOW, candidates, {key}, 2)[0]
    assert not panel.shared_pair(tmp_path, NOW, {}, set(), 2)[0]
    assert not panel.shared_pair(tmp_path, NOW + timedelta(minutes=20), candidates, set(), 2)[0]
    for change in ({"home_team_id": "77"}, {"kickoff_utc": row(196)["kickoff_utc"]}, {"model_key": "v63"}):
        bad = {**candidates, key: {**candidates[key], **change}}
        assert not panel.shared_pair(tmp_path, NOW, bad, set(), 2)[0]
    path = tmp_path / "v64/comparison.json"
    write(path, {**read(path), "shadow": "edited"})
    assert not select()[0]
    shared_preview(tmp_path)
    write(tmp_path / "v64/switch.json", {"mode": "off"})
    assert not select()[0]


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
    assert out["fixture_outcomes"]["900"]["grok"]["state"] == "deferred"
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
