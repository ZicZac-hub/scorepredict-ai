"""Shared source collection: report provider failures without leaking credentials."""
from datetime import datetime, timedelta, timezone
import json

import pytest
import requests

import v21_capture_sources_v2 as collector
from api_football import ProviderQuotaError, ProviderAccessError, ProviderRejectedError

NOW = datetime(2030, 12, 1, 12, tzinfo=timezone.utc)


def setup_legs(monkeypatch, now=NOW):
    legs = [{"provider":"API-Football", "fixture_id":str(i),
             "forecast_id":str(i), "input_digest":"test",
             "kickoff_utc":(now+timedelta(hours=2)).isoformat(),
             "home_team_id":"10", "away_team_id":"20", "competition":"PL"}
            for i in (1,2)]
    monkeypatch.setattr(collector,"current_pair",lambda *a: legs)
    monkeypatch.setattr(collector,"targeted_pair_models",lambda **kw: [])
    monkeypatch.setattr(collector,"best_packet",lambda *a,**kw: None)
    monkeypatch.setattr(collector,"source_availability",lambda *a,**kw: {"refresh_reasons":[]})
    monkeypatch.setenv("V21_DAILY_CAPTURE_ATTEMPTS","6")
    return legs


@pytest.mark.parametrize("error,reason",[
    (ProviderQuotaError,"provider_quota"),
    (ProviderAccessError,"provider_credentials_or_plan"),
    (requests.ConnectionError,"provider_request_or_runtime_error"),
    (RuntimeError,"provider_request_or_runtime_error")])
def test_provider_block_persists_status_and_reservation(tmp_path,monkeypatch,error,reason):
    setup_legs(monkeypatch)
    called=[]
    def fail(fixture,**kw):
        called.append(fixture["id"])
        raise error("secret-do-not-publish")
    monkeypatch.setattr(collector,"load_evidence",fail)
    report=collector.capture_pair(root=tmp_path,now=NOW,clock=lambda:NOW,
                                 api_key="test-secret",enabled=True)
    assert called==[1]
    assert report["provider_blocker"]=={"fixture_id":"1","reason":reason}
    assert report["reason"]==reason
    assert report["attempted_legs"]==report["daily_attempts_used"]==1
    saved=(tmp_path/"status.json").read_text()
    assert "secret" not in saved
    assert json.loads(saved)==report
    assert json.loads((tmp_path/"usage"/"2030-12-01.json").read_text())["attempts"]==1


def test_endpoint_rejection_keeps_other_leg_eligible(tmp_path,monkeypatch):
    setup_legs(monkeypatch)
    called=[]
    def fail(fixture,**kw):
        called.append(fixture["id"])
        raise ProviderRejectedError("private provider text")
    monkeypatch.setattr(collector,"load_evidence",fail)
    report=collector.capture_pair(root=tmp_path,now=NOW,clock=lambda:NOW,
                                 api_key="test-secret",enabled=True)
    assert called==[1,2]
    assert report["daily_attempts_used"]==2
    assert report["skipped"]==["1:provider_endpoint_rejected","2:provider_endpoint_rejected"]
    assert report["provider_blocker"] is None


def test_no_new_attempt_reserved_against_previous_utc_day(tmp_path,monkeypatch):
    now=NOW.replace(hour=23,minute=59,second=59)
    setup_legs(monkeypatch,now)
    def forbidden(*a,**kw):
        pytest.fail("No API call should be made against yesterday's allowance")
    monkeypatch.setattr(collector,"load_evidence",forbidden)
    report=collector.capture_pair(root=tmp_path,now=now,clock=lambda:now+timedelta(seconds=2),
                                 api_key="test-secret",enabled=True)
    assert report["reason"]=="utc_budget_day_changed"
    assert report["attempt_budget_date_utc"]=="2030-12-01"
    assert report["attempted_legs"]==0
    assert not (tmp_path/"usage").exists()
