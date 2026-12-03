from datetime import datetime, timezone
from pathlib import Path
from api_football import LEAGUES, NAMES, _convert, _season
from capture_prematch import CODES, configured_capture_codes


def test_liga_mx_opt_out_and_season():
    assert LEAGUES["LMX"] == 262
    assert NAMES["LMX"] == "Liga MX"
    assert configured_capture_codes({}) == CODES
    assert configured_capture_codes({"V45_LIGA_MX_CAPTURE_ENABLED": "false"}) == CODES
    assert configured_capture_codes({"V45_LIGA_MX_CAPTURE_ENABLED": "true"}) == CODES + ("LMX",)
    both = configured_capture_codes({"V45_LIGA_MX_CAPTURE_ENABLED": "true",
                                     "V45_COPPA_ITALIA_CAPTURE_ENABLED": "true",
                                     "V45_LEAGUE_ONE_CAPTURE_ENABLED": "true"})
    assert both == CODES + ("EL1", "CIT", "LMX")
    assert len(set(both)) == len(both)
    assert _season("LMX", datetime(2026, 12, 4, tzinfo=timezone.utc)) == 2026
    assert _season("LMX", datetime(2027, 2, 4, tzinfo=timezone.utc)) == 2026


def test_discovered_fixture_identity():
    raw = {"fixture": {"id": 1653453, "date": "2026-12-04T03:00:00+00:00", "status": {"short": "NS"}},
           "league": {"id": 262, "name": "Liga MX", "season": 2026},
           "teams": {"home": {"id": 2282, "name": "Monterrey"},
                     "away": {"id": 2278, "name": "Guadalajara Chivas"}}}
    row = _convert(raw, "LMX")
    assert row["id"] == 1653453
    assert row["competition"]["id"] == 262
    assert row["competition"]["code"] == "LMX"
    assert row["homeTeam"]["id"] == 2282
    assert row["awayTeam"]["id"] == 2278
    assert row["score_basis"] == "regulation"


def test_existing_budget_and_qualification_unchanged():
    workflow = Path(".github/workflows/prematch-evidence.yml").read_text()
    assert "vars.V45_LIGA_MX_CAPTURE_ENABLED != 'false'" in workflow
    assert "max_api_calls=_positive_limit(os.environ.get('CAPTURE_MAX_API_CALLS'),120)" in Path("capture_prematch.py").read_text()
    from v45_daily_selection import MIN_QUALITY
    assert MIN_QUALITY == 55
