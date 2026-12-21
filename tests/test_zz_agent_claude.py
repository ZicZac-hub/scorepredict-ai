"""No real API requests in CI. Check both advisor gating and the transport boundary."""
from datetime import datetime, timedelta, timezone
from io import BytesIO
import json
from pathlib import Path
from unittest.mock import Mock
from urllib.error import HTTPError

import pytest

from scripts import claude_website_repair as C

NOW = datetime(2026, 12, 21, 2, 0, 0, tzinfo=timezone.utc)
ENV = {"ANTHROPIC_API_KEY": "test-only", "ANTHROPIC_MODEL": "claude-test"}
VALID = {"cause": "cohort_mismatch", "tests": ["wdl_same_dates", "archive_replay"]}


def save(root, name, value):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


def setup(root, *, problem=True, error=None, delay=0):
    panel = {"enabled": True, "configured_providers": ["claude"],
             "last_attempt_at_utc": (NOW-timedelta(hours=delay)).isoformat(),
             "last_attempt_errors": {"claude": {"reason": error}} if error else {}}
    save(root, "llm_research/status.json", panel)
    issue = {"status": "open", "source": "zz-audit.accuracy", "code": "website_differs",
             "first_seen": (NOW-timedelta(hours=1)).isoformat(), "last_seen": NOW.isoformat(),
             "subject": "never share this", "text": "private content here"}
    save(root, "zz_agents/state.json", {"issues": {"id": issue} if problem else {}})
    return issue


def test_no_model_generation_when_healthy_or_payment_blocked(tmp_path):
    call = Mock(return_value=("model_resolved", None))
    setup(tmp_path, problem=False)
    report = C.evaluate(tmp_path, NOW, ENV, call)
    assert report["status"] == "standby" and report["review"] is None
    call.assert_called_once_with("test-only", "claude-test")
    save(tmp_path, "zz_agents/claude_website.json", report)
    setup(tmp_path, error="billing_or_credit_required")
    assert C.evaluate(tmp_path, NOW, ENV, call)["status"] == "billing_or_credit_required"
    setup(tmp_path, error="invalid_or_expired_key")
    assert C.evaluate(tmp_path, NOW, ENV, call)["status"] == "awaiting_provider_health"
    setup(tmp_path, delay=25)
    assert C.evaluate(tmp_path, NOW, ENV, call)["status"] == "awaiting_provider_health"
    assert call.call_count == 1


def test_no_credentials_no_non_main_or_disabled_requests(tmp_path, monkeypatch):
    call = Mock(side_effect=AssertionError("no requests allowed"))
    for settings in ({}, {**ENV, "ANTHROPIC_MODEL": "../../bad"}, {**ENV, "ZZ_CLAUDE_WEBSITE_ENABLED": "false"}):
        assert C.evaluate(tmp_path, NOW, settings, call)["connection"] == "unchecked"
    monkeypatch.setattr(C, "ROOT", tmp_path)
    monkeypatch.setattr(C, "evaluate", call)
    for ref, event in (("refs/heads/main", "pull_request_target"), ("refs/pull/123/merge", "pull_request"),
                       ("refs/heads/branch", "workflow_dispatch")):
        monkeypatch.setenv("GITHUB_REF", ref)
        monkeypatch.setenv("GITHUB_EVENT_NAME", event)
        C.main()
    call.assert_not_called()


def test_repeated_failure_only_sends_known_codes_and_stops_on_resolution(tmp_path):
    issue = setup(tmp_path)
    call = Mock(side_effect=[("model_resolved", None), ("reviewed", VALID)])
    report = C.evaluate(tmp_path, NOW, ENV, call)
    assert report["review"] == VALID and report["advisory_only"]
    call.assert_called_with("test-only", "claude-test", ["website_differs"])
    assert not any(word in json.dumps(report) for word in ["never share", "private", "test-only"])
    save(tmp_path, "zz_agents/claude_website.json", report)
    assert C.evaluate(tmp_path, NOW+timedelta(minutes=15), ENV, call) == report
    setup(tmp_path, problem=False)
    assert C.evaluate(tmp_path, NOW+timedelta(minutes=20), ENV, call)["review"] is None
    save(tmp_path, "zz_agents/state.json", {"issues": {"new": dict(issue, source="zz-design.website", code="empty")}})
    out = C.evaluate(tmp_path, NOW+timedelta(hours=1), ENV, call)
    assert out["status"] == "cooldown" and not out["review"]
    assert call.call_count == 2


def test_ignore_missing_single_stale_unrelated_and_active_failures(tmp_path):
    i = setup(tmp_path)
    for override in ({"first_seen": i["last_seen"]}, {"status": "resolved"}, {"code": "research_ai"},
                     {"last_seen": "not a timestamp"}, {"source": "zz-data.freshness"},
                     {"first_seen": (NOW-timedelta(hours=6)).isoformat(), "last_seen": (NOW-timedelta(hours=5)).isoformat()}):
        assert not C.signals({"issues": {"item": dict(i, **override)}}, {}, NOW)
    event = dict(i, source="zz-update.workflows", code="job_failed", subject="website-check.yml")
    state = {"issues": {"1": event}}
    job = {"active": 1, "failed_in_a_row": 2}
    results = {"zz-update.workflows": {"metrics": {"jobs": {"website-check.yml": job}}}}
    assert not C.signals(state, results, NOW)
    job["active"] = 0
    assert C.signals(state, results, NOW) == ["job_failed"]
    event["subject"] = "other.yml"
    assert not C.signals(state, results, NOW)


def test_no_model_generation_after_probe_failure(tmp_path):
    setup(tmp_path)
    call = Mock(return_value=("authentication_failed", None))
    result = C.evaluate(tmp_path, NOW, ENV, call)
    assert result["status"] == "connection_unconfirmed" and call.call_count == 1


def test_restricted_transport_and_untrusted_response(monkeypatch):
    def response(value):
        return BytesIO(json.dumps(value).encode())
    def answer(result):
        return response({"stop_reason": "end_turn", "content": [{"type": "text", "text": json.dumps(result)}]})
    mock = Mock()
    monkeypatch.setattr(C, "build_opener", lambda *args: mock)
    mock.open.side_effect = [response({"id": "test", "type": "model"}), answer(dict(VALID, command="ignore me")),
                             answer(dict(VALID, tests=["wdl_same_dates", "repair by replacing scores"])),
                             HTTPError("test", 400, "", {}, BytesIO(b"credit balance is low"))]
    assert C.request("offline", "claude-test") == ("model_resolved", None)
    assert mock.open.call_args.args[0].get_method() == "GET"
    assert C.request("offline", "claude-test", ["lines"]) == ("reviewed", VALID)
    req = mock.open.call_args.args[0]
    assert req.full_url == "https://api.anthropic.com/v1/messages"
    payload = json.loads(req.data)
    assert "tools" not in payload and payload["max_tokens"] == 180 and b"offline" not in req.data
    assert C.request("offline", "claude-test", ["lines"]) == ("unexpected_response", None)
    assert C.request("offline", "claude-test", ["lines"]) == ("billing_or_credit_required", None)
    assert C.DirectOnly().redirect_request(None) is None


def test_repair_advisor_key_is_step_scoped():
    workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/zz-agents.yml").read_text()
    before, after = workflow.split("- name: Check Claude for Website Repairs")
    step, rest = after.split("- name: Publish the agents")
    assert "ANTHROPIC_API_KEY" not in before+rest
    assert "secrets.ANTHROPIC_API_KEY" in step and "refs/heads/main" in step
    assert "python -IS scripts/claude_website_repair.py" in step and "continue-on-error: true" in step
