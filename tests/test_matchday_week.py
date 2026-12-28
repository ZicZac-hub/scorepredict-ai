"""The ordinary week panel needs the prices-only warning, not internal engine names."""
from datetime import datetime, timezone

import matchday_site
import v65_week


def test_week_hides_engine_basis_but_keeps_prices_warning(tmp_path, monkeypatch):
    plans = [
        {"state": "favourite", "basis": "V65", "estimate": 7.2},
        {"state": "favourite", "basis": "prices", "estimate": 5.1},
        {"state": "named", "basis": None, "estimate": 6.3},
    ]
    monkeypatch.setattr(v65_week, "view", lambda root, now: plans)
    rows = matchday_site._week(tmp_path, datetime.now(timezone.utc))
    assert rows == [{**plans[0], "basis": None}, plans[1], plans[2]]
    assert plans[0]["basis"] == "V65"
