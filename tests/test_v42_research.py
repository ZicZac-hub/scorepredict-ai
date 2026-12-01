import numpy as np
import pytest
from v42_research_engine import hypotheses, ensemble
from v42_research_trial import PROTOCOL, _arms

def grid():
    return np.outer([.30,.35,.20,.10,.04,.01],[.40,.30,.17,.08,.04,.01])

def test_normalized_deterministic_and_immutable():
    p=grid()
    before=p.copy()
    for q in [*hypotheses(p).values(),ensemble(p)]:
        assert np.isclose(q.sum(),1) and np.all(q>=0) and q.shape==p.shape
    assert np.array_equal(p,before)
    assert np.array_equal(ensemble(p),ensemble(p))

def test_directional_hypotheses():
    p=grid()
    h,a=np.indices(p.shape)
    arms=hypotheses(p)
    assert arms["high_goal"][h+a>=4].sum()>p[h+a>=4].sum()
    assert arms["low_goal"][h+a<=1].sum()>p[h+a<=1].sum()
    assert arms["wide_margin"][abs(h-a)>=3].sum()>p[abs(h-a)>=3].sum()

def test_invalid_and_missing_evidence():
    p=grid()
    with pytest.raises(ValueError):
        ensemble(p*2)
    arms=_arms([{"score_matrix":p.tolist()}]*2,[{},{}])
    final=arms["unified_final"]
    assert final["status"]=="issued"
    assert final["paired_xg_used"] is False and final["paired_market_used"] is False
    assert len({(x["score1"],x["score2"]) for x in final["five_doubles"]})==5
    assert PROTOCOL["automatic_model_promotion"] is False


def test_watchdog_evidence_coverage_distinguishes_missing_and_unknown():
    from v42_research_bot import evidence_coverage
    performance = {
        "valid_opportunities": 3,
        "rows": [
            {"unified_final_evidence": {"paired_xg_used": True, "paired_market_used": False}},
            {"unified_final_evidence": {"paired_xg_used": False, "paired_market_used": True}},
            {"unified_final_evidence": {"paired_xg_used": None}},
        ],
        "lineup_coverage": {"both_matches_confirmed_at_decision": 1},
    }
    summary = evidence_coverage(performance)
    assert summary["valid_pairs"] == 3
    assert summary["xg"] == {"used": 1, "not_used": 1, "unknown": 1}
    assert summary["market"] == {"used": 1, "not_used": 1, "unknown": 1}
    assert summary["confirmed_lineups_both_matches"] == 1
    with pytest.raises(ValueError, match="inconsistent_evidence_row_count"):
        evidence_coverage({**performance, "valid_opportunities": 4})


def test_watchdog_empty_archive_is_not_a_failed_or_missing_pair():
    from v42_research_bot import evidence_coverage
    summary = evidence_coverage({"valid_opportunities": 0, "rows": [],
        "lineup_coverage": {"both_matches_confirmed_at_decision": 0}})
    assert summary["xg"] == summary["market"] == {"used": 0, "not_used": 0, "unknown": 0}


@pytest.mark.parametrize("enabled,key,use_ai,reason,allowed",[
    ("true","synthetic",False,"no_ai_trigger",False),
    ("false","synthetic",True,"disabled_by_configuration",False),
    ("true","   ",True,"missing_key",False),
    (" TRUE ","synthetic",True,"eligible_for_daily_attempt",True),
])
def test_advisory_configuration_is_sanitized_and_distinguishes_skip(
        monkeypatch,enabled,key,use_ai,reason,allowed):
    import json
    from v42_research_bot import advisory_configuration
    monkeypatch.setenv("V42_AI_RESEARCH_ENABLED",enabled)
    monkeypatch.setenv("OPENAI_API_KEY",key)
    state=advisory_configuration(use_ai=use_ai)
    assert state["reason"]==reason
    assert state["attempt_allowed"] is allowed
    assert state["key_present"] is bool(key.strip())
    assert "synthetic" not in json.dumps(state)


def test_advisory_missing_or_disabled_does_not_request(monkeypatch,tmp_path):
    import v42_research_bot as bot
    def forbidden(*a,**k):
        pytest.fail("unexpected paid request")
    monkeypatch.setattr(bot.requests,"post",forbidden)
    monkeypatch.setenv("V42_AI_RESEARCH_ENABLED","true")
    monkeypatch.setenv("OPENAI_API_KEY"," ")
    assert bot.advisory({},root=tmp_path)=="missing_key"
    monkeypatch.setenv("V42_AI_RESEARCH_ENABLED","false")
    monkeypatch.setenv("OPENAI_API_KEY","synthetic")
    assert bot.advisory({},root=tmp_path)=="disabled"
    assert list(tmp_path.iterdir())==[]


def test_watchdog_reports_safe_failure_reason_without_advisory(tmp_path, monkeypatch):
    import json
    import v42_research_bot as bot
    monkeypatch.setattr(bot, "ROOT", tmp_path)
    def fail(**kwargs):
        raise ValueError("fixed_protocol_or_implementation_changed_use_new_study_version")
    monkeypatch.setattr(bot, "main", fail)
    monkeypatch.setattr(bot, "advisory", lambda *args: pytest.fail("paid advisory on failure"))
    result = bot.tick()
    assert result["status"] == "failed"
    assert result["failure_stage"] == "refresh_registered_trial"
    assert result["failure_code"] == "fixed_protocol_or_implementation_changed_use_new_study_version"
    assert json.loads((tmp_path / "watchdog.json").read_text()) == result
    assert bot.failure_code(ValueError("private-token")) == "unclassified_error"


def test_independent_research_continues_after_v42_failure():
    from pathlib import Path
    workflow = Path(".github/workflows/v42-research-watchdog.yml").read_text()
    refresh = workflow.split("id: refresh", 1)[1].split("- name:", 1)[0]
    assert "continue-on-error: true" in refresh
    assert "REFRESH_OUTCOME:" in workflow
    assert 'git add -- data/v42_research_v2/watchdog.json' in workflow
    assert "Report a failed V42 refresh after independent publication" in workflow
    assert "always() && steps.refresh.outcome == 'failure'" in workflow


def test_v42_v2_protocol_is_separate_and_enforces_registered_fingerprint(tmp_path):
    import v42_research_trial as old
    import v42_research_trial_v2 as new
    assert old.ROOT != new.ROOT and old.VERSION != new.VERSION
    assert new.PROTOCOL["automatic_model_promotion"] is False
    assert new.PROTOCOL["numerical_ai_weight"] == 0
    assert "v42_research_trial_v2.py" in new._implementation()
    old.register_protocol(root=tmp_path/"old")
    before = (tmp_path/"old"/"protocol.json").read_bytes()
    new.register_protocol(root=tmp_path/"new")
    with pytest.raises(ValueError, match="fixed_protocol_or_implementation_changed"):
        new.register_protocol(root=tmp_path/"old")
    assert (tmp_path/"old"/"protocol.json").read_bytes() == before


def test_watchdog_new_protocol_keeps_original_advisory_quota(tmp_path, monkeypatch):
    import v42_research_trial_v2 as study
    import v42_research_bot as bot
    monkeypatch.setattr(study, "ROOT", tmp_path/"new")
    (tmp_path/"new").mkdir()
    def failed(**kwargs):
        raise ValueError("fixed_protocol_or_implementation_changed_use_new_study_version")
    monkeypatch.setattr(study, "main", failed)
    monkeypatch.setattr(bot, "advisory", lambda *a: pytest.fail("unexpected AI"))
    result = bot.tick(new_protocol=True)
    assert result["research_protocol"] == "v2"
    assert result["status"] == "failed"
    assert (tmp_path/"new"/"watchdog.json").exists()
