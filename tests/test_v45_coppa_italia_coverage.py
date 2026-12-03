from pathlib import Path
from api_football import LEAGUES, NAMES, _convert
from capture_prematch import CODES, configured_capture_codes


def raw(status="NS", fulltime=None, goals=None):
    return {"fixture": {"id": 1638134, "date": "2026-12-03T20:00:00+00:00", "status": {"short": status}},
            "league": {"id": 137, "season": 2026, "name": "Coppa Italia"},
            "teams": {"home": {"id": 496, "name": "Juventus"}, "away": {"id": 488, "name": "Sassuolo"}},
            "score": {"fulltime": fulltime}, "goals": goals}


def test_cup_support_and_rollback():
    assert LEAGUES["CIT"] == 137
    assert NAMES["CIT"] == "Coppa Italia"
    assert configured_capture_codes({}) == CODES
    assert configured_capture_codes({"V45_COPPA_ITALIA_CAPTURE_ENABLED": "false"}) == CODES
    assert configured_capture_codes({"V45_COPPA_ITALIA_CAPTURE_ENABLED": "true"}) == CODES + ("CIT",)
    both = configured_capture_codes({"V45_COPPA_ITALIA_CAPTURE_ENABLED": "true", "V45_LEAGUE_ONE_CAPTURE_ENABLED": "true"})
    assert both == CODES + ("EL1", "CIT")
    assert len(both) == len(set(both))


def test_authentic_fixture_identity_and_regulation_time():
    fixture = _convert(raw(), "CIT")
    assert fixture["id"] == 1638134
    assert fixture["competition"]["id"] == 137
    assert fixture["competition"]["code"] == "CIT"
    assert fixture["homeTeam"]["id"] == 496
    assert fixture["awayTeam"]["id"] == 488
    assert fixture["score_basis"] == "regulation"
    for status in ("AET", "PEN"):
        settled = _convert(raw(status, {"home": 1, "away": 1}, {"home": 3, "away": 1}), "CIT")
        assert settled["score"]["fullTime"] == {"home": 1, "away": 1}
        unknown = _convert(raw(status, None, {"home": 3, "away": 1}), "CIT")
        assert unknown["score"]["fullTime"] == {"home": None, "away": None}


def test_existing_workflow_budget_unchanged():
    workflow = Path(".github/workflows/prematch-evidence.yml").read_text()
    assert "vars.V45_COPPA_ITALIA_CAPTURE_ENABLED != 'false'" in workflow
    source = Path("capture_prematch.py").read_text()
    assert "codes=configured_capture_codes(os.environ)" in source
    assert "max_api_calls=_positive_limit(os.environ.get('CAPTURE_MAX_API_CALLS'),120)" in source
