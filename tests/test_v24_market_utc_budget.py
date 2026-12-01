from datetime import datetime, timedelta, timezone

import v24_bulk_market_capture as market


def test_broad_collector_does_not_charge_next_utc_day_to_old_budget(tmp_path):
    start = datetime(2032, 7, 3, 23, 59, 59, tzinfo=timezone.utc)
    current = [start]
    calls = []
    def request(key, endpoint, params):
        calls.append(params)
        current[0] = start + timedelta(seconds=2)
        return {"metadata":{"fetched_at_utc":current[0].isoformat(),"stale":False},
                "data":[]}
    result = market._request_dates(tmp_path, start, 2, 2, request, "synthetic",
                                   observation_time=lambda:current[0])
    assert len(calls) == result["queries"] == 1
    assert result["stopped_for_utc_day_rollover"] is True
    assert market._day_count(tmp_path, start) == 1
    assert market._day_count(tmp_path, current[0]) == 0


def test_no_request_when_observed_clock_already_crossed_midnight(tmp_path):
    start = datetime(2032, 7, 3, 23, 59, 59, tzinfo=timezone.utc)
    def forbidden(*args, **kwargs):
        raise AssertionError("Must not issue provider request on the wrong UTC day")
    result = market._request_dates(tmp_path, start, 2, 2, forbidden, "synthetic",
                   observation_time=lambda:start+timedelta(seconds=2))
    assert result["queries"] == 0
    assert result["stopped_for_utc_day_rollover"] is True
    assert market._day_count(tmp_path, start) == 0
