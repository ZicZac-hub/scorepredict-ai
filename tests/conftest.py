"""Shared test settings."""
import pytest


@pytest.fixture(autouse=True)
def _first_kickoff_lock_only(monkeypatch):
    """Most tests check the 20-minutes-before-kickoff rule on its own.

    The owner's 12am Sydney daily lock (v47_pro_five.DAILY_LOCK_SYDNEY) is
    switched back on and tested in tests/test_daily_lock.py.
    """
    import v47_pro_five
    monkeypatch.setattr(v47_pro_five, "DAILY_LOCK_SYDNEY", None)
