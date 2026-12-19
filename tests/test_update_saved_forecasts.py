"""The saved-forecast re-scoring pass shares the API-Football account with the live job."""
import json

import pytest

import update_saved_forecasts as U


def status_request(used, limit=7500, calls=None):
    def request(key, endpoint, params, **_):
        if calls is not None:
            calls.append(endpoint)
        return {"data": {"requests": {"current": used, "limit_day": limit}, "subscription": {}},
                "metadata": {"stale": False}}
    return request


@pytest.mark.parametrize("used, room", [(0, True), (4499, True), (4500, False), (7440, False)])
def test_account_share_decides_whether_the_pass_may_run(used, room):
    calls = []
    assert U.account_has_room("key", status_request(used, calls=calls))[0] is room
    assert calls == ["/status"]


def test_unknown_usage_and_missing_key_keep_the_old_behaviour():
    def broken(*_, **__):
        raise OSError("offline")
    assert U.account_has_room("key", broken)[0] is True
    assert U.account_has_room("", broken) == (True, None)


def run_main(monkeypatch, used):
    started = []
    monkeypatch.setenv("API_FOOTBALL_KEY", "key")
    monkeypatch.delenv("FOOTBALL_DATA_API_KEY", raising=False)
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    monkeypatch.setattr("sys.argv", ["update_saved_forecasts.py"])
    monkeypatch.setattr("api_football._request", status_request(used))
    monkeypatch.setattr(U, "_read_archive", lambda path: [])
    monkeypatch.setattr(U, "start_or_resume_revision_job",
                        lambda **kwargs: started.append(kwargs) or {"state": "complete"})
    U.main()
    return started


def test_pass_is_deferred_before_any_match_request(monkeypatch, capsys):
    assert run_main(monkeypatch, 5576) == []
    assert json.loads(capsys.readouterr().out)["state"] == "deferred"


def test_pass_still_runs_with_room(monkeypatch):
    assert len(run_main(monkeypatch, 2000)) == 1
