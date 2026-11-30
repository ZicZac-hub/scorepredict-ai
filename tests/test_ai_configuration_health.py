"""Configuration health is not a provider request or a successful live test."""
import json
from datetime import datetime, timezone
from pathlib import Path
import requests
import llm_research_panel as panel


def test_configuration_health_trims_outer_whitespace_and_never_discloses_values(tmp_path):
    env = {"DEEPSEEK_API_KEY": " synthetic-secret-value \n",
           "DEEPSEEK_MODEL": " example-model ",
           "MISTRAL_API_KEY": " ",
           "MISTRAL_MODEL": "another-model"}
    now = datetime(2026, 11, 30, tzinfo=timezone.utc)
    assert panel.settings(env) == {"deepseek": ("synthetic-secret-value", "example-model")}
    report = panel.configuration_health(environ=env, root=tmp_path, now=now)
    assert report["external_requests"] == 0
    assert report["providers"]["deepseek"]["status"] == "configured_not_verified"
    assert report["providers"]["deepseek"]["surrounding_whitespace_normalized"]
    assert report["providers"]["mistral"]["status"] == "missing_configuration"
    saved = (tmp_path / "configuration_health.json").read_text()
    assert "synthetic-secret-value" not in saved
    assert "example-model" not in saved
    assert "another-model" not in saved


def test_configuration_only_main_never_calls_capture_or_evaluate(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_RESEARCH_CONFIGURATION_ONLY", "true")
    monkeypatch.setattr(panel, "configuration_health", lambda: {"external_requests": 0})
    def forbidden():
        raise AssertionError("Paid research must not run on a light pass")
    monkeypatch.setattr(panel, "capture", forbidden)
    monkeypatch.setattr(panel, "evaluate", forbidden)
    panel.main()


def test_claude_http_400_billing_error_is_actionable_without_disclosure():
    response = requests.Response()
    response.status_code = 400
    response._content = b'{"error":{"message":"Your credit balance is too low; synthetic-private-value"}}'
    result = panel.classify_provider_error(requests.HTTPError(response=response))
    assert result["reason"] == "billing_or_credit_required"
    assert "synthetic-private-value" not in json.dumps(result)


def test_light_pass_has_explicit_configuration_only_guard():
    workflow = Path(".github/workflows/prematch-evidence.yml").read_text()
    step = workflow.split("Optional independent ten-AI research panel", 1)[1].split("- name:", 1)[0]
    assert "LLM_RESEARCH_CONFIGURATION_ONLY:" in step
    assert "steps.cadence.outputs.heavy != 'true'" in step
    assert "success() &&" in step
    assert "run: python llm_research_panel.py" in step
