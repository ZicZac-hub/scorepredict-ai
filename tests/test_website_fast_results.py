from datetime import datetime, timezone
from unittest.mock import Mock, patch

import website_fast_results as F


def test_result_only_collector_batches_and_checks_identity(tmp_path):
    now = datetime(2026, 12, 13, 0, 0, tzinfo=timezone.utc)
    leg = {"fixture_id": "10", "home_team_id": "1", "away_team_id": "2",
           "kickoff_utc": "2026-12-12T21:00:00+00:00"}
    good = {"fixture": {"id": 10}, "teams": {"home": {"id": 1}, "away": {"id": 2}}}
    wrong = {"fixture": {"id": 10}, "teams": {"home": {"id": 9}, "away": {"id": 2}}}
    unrelated = {"fixture": {"id": 11}}
    request = Mock(return_value={"data": [wrong, unrelated, good]})
    with patch.object(F.V, "_results", return_value={}), \
         patch.object(F.W, "due_results", return_value=([("10", leg)], [])), \
         patch.object(F.W, "accept_result", return_value=True) as accept, \
         patch.object(F.W, "accept_void") as void:
        assert F.collect(tmp_path, now=now, key="test", request=request) == {
            "checked": 1, "stored": 1, "voided": 0}
        request.assert_called_once_with("test", "/fixtures", {"ids": "10"},
                                        with_metadata=True, max_cache_age_seconds=0)
        accept.assert_called_once_with(tmp_path, good, leg, now)
        void.assert_not_called()


def test_result_only_collector_bounded_and_oldest_not_starved(tmp_path):
    now = datetime(2026, 12, 13, tzinfo=timezone.utc)
    due = [(str(i), {}) for i in range(100)]
    request = Mock(return_value={"data": []})
    with patch.object(F.V, "_results", return_value={}), \
         patch.object(F.W, "due_results", return_value=(due, [])):
        assert F.collect(tmp_path, now=now, key="test", request=request)["checked"] == 60
    assert request.call_count == 3
    assert request.call_args.args[2]["ids"].split("-") == [str(i) for i in range(80, 100)]


def test_no_due_games_no_provider_call(tmp_path):
    request = Mock()
    with patch.object(F.V, "_results", return_value={}), \
         patch.object(F.W, "due_results", return_value=([], [])):
        assert F.collect(tmp_path, key="test", request=request)["stored"] == 0
    request.assert_not_called()
