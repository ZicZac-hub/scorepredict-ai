"""Regression for Sydney civil-day lock windows shared by V51 and V52."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

import v51_full_evidence as engine


@pytest.mark.parametrize("day,hours", [
    ("2026-04-05", 25),
    ("2026-10-04", 23),
    ("2026-12-14", 24),
])
@pytest.mark.parametrize("lead", [0, 60, 90])
def test_day_window_uses_both_local_midnights(day, hours, lead):
    tz = ZoneInfo("Australia/Sydney")
    local_start = datetime.fromisoformat(day).replace(tzinfo=tz)
    local_end = local_start + timedelta(days=1)
    first, end = engine.day_window(day, lead)
    delta = timedelta(minutes=lead)
    assert first + delta == local_start.astimezone(timezone.utc)
    assert end + delta == local_end.astimezone(timezone.utc)
    assert end - first == timedelta(hours=hours)
    assert engine.day_window(local_end.date().isoformat(), lead)[0] == end
