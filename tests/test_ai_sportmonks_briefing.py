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
