"""The owner's 12am Sydney lock for the daily picks (official pair, V49 double, V49 Seven)."""
from datetime import datetime, time, timedelta, timezone

import pytest

import v47_pro_five as v47
import v48_daily_pair as pair
import v49_dc_challenger as v49
import v49_single_seven as seven
from test_v47_pro_five import NOW, write_forecast
from test_v48 import market
from test_v49 import FOUR

DAY = "2032-07-04"                                                  # Sydney day of the matches
MIDNIGHT = datetime(2032, 7, 3, 14, tzinfo=timezone.utc)           # 12am Sydney (AEST, UTC+10)
KO1, KO2 = datetime(2032, 7, 3, 16, tzinfo=timezone.utc), datetime(2032, 7, 3, 19, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def midnight_lock(monkeypatch):
    monkeypatch.setattr(v47, "DAILY_LOCK_SYDNEY", time(0, 0))


def slate(root):
    games = {801: (0.8, 0.6, KO1), 802: (0.9, 0.6, KO2), 803: (1.9, 1.6, KO2), 804: (1.1, 0.9, KO2)}
    for fid, (lh, la, ko) in games.items():
        write_forecast(root, fid, f"H{fid}", f"A{fid}", fid * 10, fid * 10 + 1, ko, NOW - timedelta(hours=3), lh, la)
        market(root, fid, ko, lh, la, books=FOUR, boost=("Book B", 1.1))


def test_lock_time_is_12am_sydney_unless_the_first_match_is_earlier():
    assert v47.lock_at(DAY, KO1) == MIDNIGHT
    early = MIDNIGHT + timedelta(minutes=10)                        # 00:10 Sydney kickoff
    assert v47.lock_at(DAY, early) == early - v47.DECISION_LEAD
    # Sydney summer time (UTC+11): 12am on 9 Dec 2026 is 13:00 UTC on 8 Dec.
    assert v47.lock_at("2026-12-09", "2026-12-08T15:00:00+00:00") == datetime(2026, 12, 8, 13, tzinfo=timezone.utc)


@pytest.mark.parametrize("module,folder", [(pair, "pair_sets"), (v49, "v49_sets"), (seven, "v49_seven_sets")])
def test_daily_picks_preview_before_12am_and_lock_just_after(tmp_path, monkeypatch, module, folder):
    if module is v49:
        monkeypatch.setattr(v49, "REGISTERED_FROM_DAY", DAY)
    if module is seven:
        monkeypatch.setattr(seven, "REGISTERED_FROM_DAY", DAY)
    slate(tmp_path)
    before = module.freeze(root=tmp_path, now=MIDNIGHT - timedelta(hours=1))["days"][DAY]
    assert before["status"] == "preview"
    assert v47.utc(before["preview"]["freezes_at_utc"]) == MIDNIGHT
    assert not (tmp_path / v47.OUT_NAME / folder).exists()
    after = module.freeze(root=tmp_path, now=MIDNIGHT + timedelta(minutes=5))["days"][DAY]
    assert after["status"] == "frozen"
    assert after["frozen"]["locked_by"] == "sydney_daily_lock"
    assert v47.utc(after["frozen"]["predicted_at_utc"]) < KO1
    assert (tmp_path / v47.OUT_NAME / folder / f"{DAY}.json").exists()


def test_switching_the_12am_lock_off_restores_the_20_minute_rule(tmp_path, monkeypatch):
    monkeypatch.setattr(v47, "DAILY_LOCK_SYDNEY", None)
    slate(tmp_path)
    scan = pair.freeze(root=tmp_path, now=MIDNIGHT + timedelta(minutes=5))["days"][DAY]
    assert scan["status"] == "preview"
    assert v47.utc(scan["preview"]["freezes_at_utc"]) == KO1 - v47.DECISION_LEAD
