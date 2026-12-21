"""Regression coverage for the opt-in pre-match five-AI comparison."""
import json
from datetime import datetime, timezone

import pytest

from llm_research_panel import (
    _extract, capture, consensus, eligible, settings, validate_vote
)


def test_panel_requires_both_model_and_key():
    env = {"OPENAI_API_KEY": "secret", "OPENAI_MODEL": "test-model",
           "ANTHROPIC_API_KEY": "another-key"}
    assert list(settings(env)) == ["openai"]


def test_strict_score_and_probability_validation():
    good = {"home_win": .5, "draw": .3, "away_win": .2,
            "exact_home": 1, "exact_away": 0, "factors": ["Home strength"]}
    assert validate_vote(good)["score"] == [1, 0]
    with pytest.raises(ValueError):
        validate_vote(dict(good, away_win=.8))
    with pytest.raises(ValueError):
        validate_vote(dict(good, exact_home=True))
    with pytest.raises(ValueError):
        validate_vote(dict(good, exact_home=12))


def test_json_fences_and_incompatible_model_formats():
    class Fake:
        def json(self):
            return {"choices": [{"message": {"content": "'''json"}}]}
    # A markdown-fenced answer must be parsed, without trusting explanatory prose.
    payload = {"home_win": .5, "draw": .3, "away_win": .2,
               "exact_home": 1, "exact_away": 0}
    class Response:
        def json(self):
            return {"choices": [{"message": {"content": "```json\n" +
                         json.dumps(payload) + "\n```"}}]}
    assert _extract(Response(), "openai") == payload


def test_consensus_is_outcome_only_not_an_exact_score_probability():
    votes = {name: {"home": .5, "draw": .3, "away": .2, "score": [1, 0]}
             for name in ("openai", "claude", "gemini", "grok", "deepseek")}
    result = consensus(votes)
    assert result["provider_count"] == 5
    assert result["complete_five_provider_panel"] is True
    assert result["suggested_score"] == [1, 0]
    assert result["outcome_probabilities"]["home"] == .5
    assert "exact_score_probability" not in result


def test_no_after_kickoff_predictions():
    row = {"model_key": "v8", "provider": "API-Football",
           "fixture_id": "123", "input_digest": "0"*64, "forecast_id": "a",
           "kickoff_utc": "2026-11-15T12:00:00Z",
           "captured_at_utc": "2026-11-14T01:00:00Z",
           "expected_goals": {"home": 1.4, "away": 1.1},
           "top10_scores": [[1, 1, .12]]}
    assert eligible(row, datetime(2026, 11, 15, 1, tzinfo=timezone.utc))
    assert not eligible(row, datetime(2026, 11, 15, 13, tzinfo=timezone.utc))


def test_missing_keys_make_no_paid_api_calls(tmp_path):
    result = capture(environ={"LLM_RESEARCH_ENABLED": "true"}, root=tmp_path)
    assert result["attempted"] == 0
    assert result["reason"] == "provider_keys_or_models_missing"
    assert json.loads((tmp_path/"status.json").read_text())["captured"] == 0


def test_compact_v2_preserves_archived_facts_and_bounds_shared_prompt():
    from llm_research_panel import _transport_json, MAX_COMPACT_JSON_BYTES
    from copy import deepcopy
    dossier={"ai_prompt_format":"compact_v2",
             "home_team":"Home","away_team":"Away",
             "independent_sportmonks_xg":{"status":"qualified","historical_xg_indicators":{"ready":True}},
             "professional_match_evidence":{"features":{
                 "goal_form":{"status":"available","value":{"matches":10}},
                 "injuries_absences":{"status":"available","value":["long injury detail"*3000]}},
                 "historical_results":[{"detail":"x"*20000}]}}
    original=deepcopy(dossier)
    text=_transport_json(dossier)
    result=json.loads(text)
    assert len(text.encode())<=MAX_COMPACT_JSON_BYTES
    assert dossier==original
    assert result["professional_match_evidence"]["features"]["goal_form"]["value"]=={"matches":10}
    assert result["professional_match_evidence"]["features"]["injuries_absences"]["detail_omitted_from_transport"]
    assert result["independent_sportmonks_xg"]["status"]=="qualified"
    assert text==_transport_json(dossier)


def test_413_with_paid_plan_hint_is_still_payload_rejection():
    import requests
    from llm_research_panel import classify_provider_error
    class Response:
        status_code=413
        def json(self):
            return {"error":{"message":"Request too large; see billing for paid limits"}}
    error=requests.HTTPError(response=Response())
    assert classify_provider_error(error)["reason"]=="request_payload_or_context_too_large"


def test_compact_v3_preserves_core_summary_values_under_large_source_detail():
    from copy import deepcopy
    from llm_research_panel import _transport_json, MAX_COMPACT_JSON_BYTES
    feature=lambda value: {"status":"available","value":value,"source_observed_at_utc":"2026-11-30T00:00:00Z"}
    window={"matches":10,"goals_for_per_match":1.2,"source_fixture_ids":["id"*1000]*10,
            "last_scores_for_against":[[1,0]]*10}
    market={"probabilities":{"home":.5,"draw":.3,"away":.2},"n_bookmakers":9,
            "last_source_update_utc":"2026-11-30T00:00:00Z","quotes":["raw"*2000]*9}
    info={"ai_prompt_format":"compact_v3","professional_match_evidence":{
        "historical_results":[{"detail":"x"*20000}],
        "features":{"goal_form":feature({"home":{"last10":window}}),
                    "venue_form":feature({"away":{"last10":window}}),
                    "shot_xg_xga":feature({"home":{"last10":{"matches":6,"xg_for_per_match":1.4}}}),
                    "markets_1x2":feature(market),
                    "markets_totals_btts":feature({"over_2_5":market})}},
        "independent_sportmonks_xg":{"status":"qualified"}}
    original=deepcopy(info)
    payload=_transport_json(info)
    assert len(payload.encode())<=MAX_COMPACT_JSON_BYTES
    assert info==original
    result=json.loads(payload)
    f=result["professional_match_evidence"]["features"]
    assert f["goal_form"]["value"]["home"]["last10"]["goals_for_per_match"]==1.2
    assert f["venue_form"]["value"]["away"]["last10"]["matches"]==10
    assert f["shot_xg_xga"]["value"]["home"]["last10"]["xg_for_per_match"]==1.4
    assert f["markets_1x2"]["value"]["probabilities"]==market["probabilities"]
    assert f["markets_totals_btts"]["value"]["over_2_5"]["n_bookmakers"]==9
    assert "quotes" not in f["markets_1x2"]["value"]
    assert result["independent_sportmonks_xg"]["status"]=="qualified"
    assert payload==_transport_json(info)


def test_prefer_staged_sources_only_accepts_fresh_exact_parent_for_existing_candidate():
    from datetime import timedelta
    from llm_research_panel import prefer_staged_sources
    now=datetime(2026,11,30,12,tzinfo=timezone.utc)
    common={"provider":"API-Football","fixture_id":"123","home_team_id":"10",
            "away_team_id":"20","home_team":"Home","away_team":"Away","competition":"PL",
            "kickoff_utc":(now+timedelta(hours=4)).isoformat(),"score_basis":"regulation",
            "expected_goals":{"home":1.4,"away":1.1},"top10_scores":[[1,1,.12]],
            "input_digest":"a"*64}
    parent=dict(common,model_key="v8",forecast_id="early",
                captured_at_utc=(now-timedelta(days=2)).isoformat())
    old=dict(common,model_key="v8_near",forecast_id="near",
             captured_at_utc=(now-timedelta(hours=12)).isoformat())
    stage=dict(common,model_key="v8_near",forecast_id="stage",
               early_original_forecast_id="early",refresh_policy="v45-staged-freshness-v1",
               captured_at_utc=(now-timedelta(minutes=5)).isoformat(),
               evidence_as_of_utc=(now-timedelta(minutes=6)).isoformat())
    identity=("API-Football","123")
    candidates={identity:old}
    originals={(*identity,"v8"):parent}
    assert prefer_staged_sources(candidates,originals,[stage],cutoff=now)[identity]==stage
    assert candidates[identity]==old
    for field,value in [
        ("early_original_forecast_id","other"),
        ("home_team_id","99"),
        ("home_team","Different"),
        ("competition","SA"),
        ("score_basis","extra_time"),
        ("captured_at_utc",(now+timedelta(minutes=1)).isoformat()),
        ("captured_at_utc",(now-timedelta(hours=8)).isoformat()),
        ("evidence_as_of_utc",now.isoformat()),
        ("refresh_policy","unknown")]:
        assert prefer_staged_sources(candidates,originals,[dict(stage,**{field:value})],cutoff=now)==candidates
    assert prefer_staged_sources({},originals,[stage],cutoff=now)=={}


@pytest.mark.parametrize("error, expected", [
    ("Your team doesn't have any credits yet.", "billing_or_credit_required"),
    ("The model sample does not exist or your team does not have access to it.",
     "model_unavailable_or_access_denied"),
    ("Unsupported parameter: response_format", "unsupported_request_parameter_or_model_feature"),
    ("Unknown failure", None),
    (["billing"], None),
    ({"message": "Invalid API key"}, "invalid_or_expired_key"),
])
def test_safe_provider_error_formats(error, expected):
    from llm_research_panel import _safe_request_error_detail

    class Reply:
        def json(self):
            return {"error": error, "code": "private-value"}

    assert _safe_request_error_detail(Reply()) == expected
