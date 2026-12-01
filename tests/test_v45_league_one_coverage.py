from pathlib import Path
from api_football import LEAGUES, _convert
from capture_prematch import CODES, configured_capture_codes


def test_extra_league_is_bounded_and_has_rollback():
    assert configured_capture_codes({}) == CODES
    assert configured_capture_codes({"V45_LEAGUE_ONE_CAPTURE_ENABLED": "false"}) == CODES
    assert configured_capture_codes({"V45_LEAGUE_ONE_CAPTURE_ENABLED": "true"}) == CODES + ("EL1",)
    assert len(set(configured_capture_codes({"V45_LEAGUE_ONE_CAPTURE_ENABLED": "true"}))) == len(CODES) + 1
    assert LEAGUES["EL1"] == 41


def test_provider_fixture_identity_preserved():
    raw = {"fixture": {"id": 1564448, "date": "2026-12-01T19:45:00+00:00", "status": {"short": "NS"}},
           "league": {"id": 41, "season": 2026, "name": "League One"},
           "teams": {"home": {"id": 1338, "name": "Oxford United"}, "away": {"id": 74, "name": "Sheffield Wednesday"}}}
    result = _convert(raw, "EL1")
    assert result["id"] == 1564448
    assert result["competition"]["code"] == "EL1"
    assert result["competition"]["id"] == 41
    assert result["homeTeam"]["id"] == 1338
    assert result["awayTeam"]["id"] == 74
    assert result["score_basis"] == "regulation"


def test_workflow_uses_existing_collection_budget_and_opt_out():
    workflow = Path(".github/workflows/prematch-evidence.yml").read_text()
    assert "vars.V45_LEAGUE_ONE_CAPTURE_ENABLED != 'false'" in workflow
    source = Path("capture_prematch.py").read_text()
    assert "codes=configured_capture_codes(os.environ)" in source
    assert "max_api_calls=_positive_limit(os.environ.get('CAPTURE_MAX_API_CALLS'),120)" in source
