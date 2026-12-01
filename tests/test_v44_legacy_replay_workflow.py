"""The V1 replay must use original code and current evidence without issuance."""
from pathlib import Path


def test_legacy_replay_is_read_only_and_pinned():
    workflow = Path(".github/workflows/v44-legacy-replay.yml").read_text()
    assert "ref: 9ac338b52f84be6127eaf0e130142843478d89cb" in workflow
    assert "contents: read" in workflow
    assert workflow.count("persist-credentials: false") == 2
    assert "cmp data/v44_fresh_history_study/protocol.json" in workflow
    assert 'protocol["implementation_sha256"]' in workflow
    assert "study.protocol(root," in workflow
    assert "report = study.evaluate()" in workflow
    assert 'not report["counts"].get("rejected")' in workflow
    assert "git status --porcelain" in workflow
    assert "study.freeze(" not in workflow
    assert "git push" not in workflow
    assert "secrets." not in workflow
