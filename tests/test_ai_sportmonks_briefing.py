"""New AI briefing evidence is source-qualified, shared and quota-neutral."""
from datetime import datetime, timezone
from pathlib import Path
import json
import requests
import llm_research_panel as panel
import v45_sportmonks_evidence as sportmonks

def test_independent_xg_missing_is_explicit(monkeypatch, tmp_path):
    monkeypatch.setattr(sportmonks, "sportmonks_component", lambda *a, **k: None)
    result = panel.independent_xg_evidence({}, data_root=tmp_path,
                                          cutoff=datetime.now(timezone.utc))
    assert result == {"status": "missing_or_unqualified"}

def test_qualified_source_passes_exact_cutoff_and_digest(monkeypatch, tmp_path):
    now = datetime.now(timezone.utc)
    row = {"forecast_id": "original"}
    reference = {"provider": "Sportmonks", "snapshot_sha256": "digest"}
    value = {"ready": True, "counts": {"home": {"overall": 6, "venue": 3}}}
    def qualified(model, *, root, cutoff, allow_near):
        assert model is row and root == tmp_path and cutoff == now and allow_near
        return {"reference": reference, "value": value}
    monkeypatch.setattr(sportmonks, "sportmonks_component", qualified)
    result = panel.independent_xg_evidence(row, data_root=tmp_path, cutoff=now)
    assert result["status"] == "qualified"
    assert result["reference"] == reference
    assert result["historical_xg_indicators"] == value
    prompt = panel._briefing_text({"independent_sportmonks_xg": result})
    assert "digest" in prompt and "do not double count" in prompt

def test_missing_configuration_is_redacted(tmp_path):
    status = panel.capture(environ={"LLM_RESEARCH_ENABLED": "true",
                                    "OPENAI_API_KEY": "never-persist-this"},
                           root=tmp_path)
    assert status["missing_provider_configuration"]["openai"] == ["MODEL"]
    assert "never-persist-this" not in json.dumps(status)
    assert status["attempted"] == 0

def test_http_413_has_actionable_classification():
    response = requests.Response()
    response.status_code = 413
    error = requests.HTTPError(response=response)
    assert panel.classify_provider_error(error)["reason"] == "request_payload_or_context_too_large"

def test_sportmonks_collection_precedes_ai_briefing():
    workflow = Path(".github/workflows/prematch-evidence.yml").read_text()
    assert workflow.index("run: python sportmonks_xg_research.py") < workflow.index("run: python llm_research_panel.py")


def test_compact_transport_preserves_verified_features_and_full_archive():
    info = {"ai_prompt_format": "compact_v1",
            "professional_match_evidence": {
                "features": {"goal_form": {"status": "verified", "value": [1, 2]}},
                "historical_results": [{"details": "x" * 18000}],
                "dossier_sha256": "source-digest"},
            "available_schedule_and_form_context": {"large": "x" * 18000},
            "independent_sportmonks_xg": {"status": "qualified"}}
    sent = json.loads(panel._transport_json(info))
    assert len(panel._transport_json(info)) < 16000
    assert sent["professional_match_evidence"]["features"] == info["professional_match_evidence"]["features"]
    assert sent["professional_match_evidence"]["historical_results_omitted_from_transport"] == 1
    assert sent["independent_sportmonks_xg"]["status"] == "qualified"
    assert "historical_results" in info["professional_match_evidence"]
    assert sent["professional_match_evidence"]["dossier_sha256"] == "source-digest"

def test_legacy_transport_is_byte_compatible():
    info = {"b": [1, 2], "a": "test"}
    assert panel._transport_json(info) == json.dumps(info, ensure_ascii=True, sort_keys=True, default=str)

def test_provider_error_classification_does_not_expose_message():
    response = requests.Response()
    response.status_code = 400
    response._content = b'{"error":{"message":"model not found private-example-key"}}'
    result = panel.classify_provider_error(requests.HTTPError(response=response))
    assert result["reason"] == "configured_model_unavailable"
    assert "private-example-key" not in json.dumps(result)

def test_cohere_uses_schema_and_still_validates_response():
    expected = {"home_win": 0.5, "draw": 0.3, "away_win": 0.2,
                "exact_home": 1, "exact_away": 0,
                "factors": ["form"], "uncertainty": "limited sample"}
    class Reply:
        def raise_for_status(self): pass
        def json(self):
            return {"message": {"content": [{"type": "text", "text": json.dumps(expected)}]}}
    def post(url, **kwargs):
        schema = kwargs["json"]["response_format"]["json_schema"]
        assert set(schema["required"]) == set(expected)
        assert kwargs["allow_redirects"] is False
        return Reply()
    vote = panel.ask("cohere", "synthetic-key", "test-model", "JSON please", request=post)
    assert vote["score"] == [1, 0]
