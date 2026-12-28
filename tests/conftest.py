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



@pytest.fixture(autouse=True)
def _v52_switch(monkeypatch, request):
    """Tests written before V52 describe the V48/V51 website; V52 takes over only in tests
    marked ``v52_site`` (V52 in charge of every day and every game)."""
    import website_routing
    if "v52_site" in request.keywords:
        day, start = "0000", "2000-01-01T00:00:00+00:00"
    else:
        day, start = "9999-12-31", "9999-12-31T00:00:00+00:00"
    monkeypatch.setattr(website_routing, "V52_FROM_DAY", day)
    monkeypatch.setattr(website_routing, "V52_START_UTC", start)
    try:
        import v52_live
    except Exception:  # noqa: BLE001  modules that never import V52 still run
        return
    monkeypatch.setattr(v52_live.E, "REGISTERED_FROM_DAY", day)
    monkeypatch.setattr(v52_live.E, "WEBSITE_FROM_DAY", day)


@pytest.fixture(autouse=True)
def _v56_switch(monkeypatch, request):
    """Tests written before V56 describe the V48/V51/V52 website; V56's five lines are the
    daily double only in tests marked ``v56_site`` (V56 in charge of every day's double)."""
    import website_routing
    monkeypatch.setattr(website_routing, "V56_FROM_DAY", "0000" if "v56_site" in request.keywords else "9999-12-31")


@pytest.fixture(autouse=True)
def _no_real_nominations(monkeypatch, tmp_path_factory):
    """The pairs V65 really named (``data/zz_agents/v65/nominations``) must not reach a test's made-up days."""
    import v65_early
    monkeypatch.setattr(v65_early, "DATA", tmp_path_factory.getbasetemp() / "no-nominations")


def pytest_configure(config):
    config.addinivalue_line("markers", "v51_site: website test with V51 in charge of every day")
    config.addinivalue_line("markers", "v52_site: website test with V52 in charge of every day and game")
    config.addinivalue_line("markers", "v56_site: website test with V56 in charge of every day's double")
