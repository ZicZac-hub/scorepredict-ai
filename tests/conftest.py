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


@pytest.fixture(autouse=True)
def _classic_official_pick(monkeypatch):
    """Older tests describe the original official rule; the big-games rule has its own tests."""
    import v50_big_games
    monkeypatch.setattr(v50_big_games, "BIG_OFFICIAL_FROM_DAY", "2999-01-01")



def pytest_configure(config):
    config.addinivalue_line("markers", "v51_site: website test with V51 in charge of every day")
