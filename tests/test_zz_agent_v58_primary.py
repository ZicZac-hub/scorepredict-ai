"""Owner's V58 primary release, including the existing one-day reservation."""
from datetime import timedelta

import numpy as np
import pytest
import v56_double as world
import v56_official as site
import v57_big_five as daily
import v59_owner_pair as owner
import website_routing as routing
import zz_agent_tools as tools
from test_zz_agent_v57 import context, game, quotes, lineups, NOW, GRID


@pytest.mark.v56_site
@pytest.mark.parametrize("named", [True, False])
def test_v58_is_official_and_preserves_named_matches(tmp_path, monkeypatch, named):
    # The automatic case needs a day without a named pair, whatever the owner names later.
    monkeypatch.setattr(daily.owner, "PAIRS", {k: v for k, v in daily.owner.PAIRS.items() if k == "2026-12-23"})
    day = "2026-12-23" if named else "2026-12-24"
    ko = daily.V.utc("2026-12-22T19:45:00+00:00") + timedelta(days=int(not named))
    now = ko - 25*daily.MINUTE
    by_id = {}
    for i in range(1, 5):
        f = game(i, big=False, ko=ko)
        if named and i > 2:
            f.update(owner.pair(day)["games"][i-3])
        by_id[f["fixture_id"]] = f
        tools.write(tmp_path / "v47_pro_five" / "v52_game_sets" / day / f"{i}.json",
                    world.seal({"fixture": f, "sydney_date": day, "status": "frozen", "prospective": True,
                                "cutoff_utc": (ko-60*daily.MINUTE).isoformat(),
                                "predicted_at_utc": (ko-59*daily.MINUTE).isoformat(),
                                "v52_grid": GRID, "market_grid": GRID, "evidence": {"core_evidence": True},
                                "prediction_engine": "V58", "v58": {
                                    "engine": "V58", "cutoff_utc": (ko-60*daily.MINUTE).isoformat(), "adjusted": False}}))
    def prices(root, fid):
        shift = now - NOW
        return [{**q, **{key: (daily.V.utc(q[key])+shift).isoformat()
                        for key in ("updated_at_utc", "observed_at_utc")}, "kickoff_utc": ko.isoformat()}
                for q in [*quotes(), *quotes(ages=(40, 50, 100), seen=39)]]      # also a list from before the match forecast
    monkeypatch.setattr(world.V, "load_quotes", prices)
    lineups(monkeypatch, (), at=now-daily.MINUTE)
    assert tools.big_five_window_open(tmp_path, now)
    assert tools.big_five_pending(tmp_path, by_id["1"]) == (not named)
    daily.select(context(tmp_path, now-daily.MINUTE))
    assert not site.decisions(tmp_path)
    daily.select(context(tmp_path, now))
    rec = site.decisions(tmp_path)[day]
    assert rec["version"] == "v58-primary-1" and rec["research_only"] is False and rec["weight"] == 0
    assert len(set(map(tuple, rec["lines"]))) == 5
    assert rec["pool"] == ("owner_pair" if named else "every_league")
    if named:
        assert [i["fixture"]["fixture_id"] for i in rec["legs"]] == ["3", "4"]
    assert site.rows(tmp_path, now, {})[0]["status"] == "locked"
    assert not tools.big_five_window_open(tmp_path, now)
    daily.select(context(tmp_path, now + daily.MINUTE))
    assert site.decisions(tmp_path)[day] == rec
    assert daily.validate(tmp_path, rec, day, None, now)
    assert not daily.validate(tmp_path, {**rec, "weight": .3}, day, None, now)


def test_v58_adjusts_single_grid_and_does_not_adjust_twice(monkeypatch, tmp_path):
    import v52_live as live
    monkeypatch.setattr(live.XT, "totals", lambda *a: {"books": 5, "under_1_5": .6, "under_4_5": .97})
    model = dict(matrix=np.array(GRID), row={"forecast": game(1), "market": False}, info={}, used=[])
    live._apply_v58(tmp_path, model, NOW)
    assert model["v58"]["adjusted"]
    q = model["matrix"]
    assert np.isclose(q.sum(), 1) and not np.allclose(q, GRID)
    assert np.allclose(world.base_grid({"v52_grid": q, "v58": model["v58"]})[0], q)
    assert live.E._preview_entry({**model, "quality": {"label": "medium"}, "core_evidence": True,
                                  "score_neutral": True})["prediction_engine"] == "V58"


def test_worldwide_single_and_all_game_locks(tmp_path, monkeypatch):
    from test_v52 import _pair
    import v52_live as live
    import v51_full_evidence as old
    monkeypatch.setattr(routing, "V58_START_UTC", "2000-01-01T00:00:00+00:00")
    monkeypatch.setattr(routing, "V58_FROM_DAY", "2000-01-01")
    monkeypatch.setattr(routing, "V52_START_UTC", "2000-01-01T00:00:00+00:00")
    monkeypatch.setattr(routing, "V52_FROM_DAY", "2000-01-01")
    monkeypatch.setattr(old, "REGISTERED_FROM_DAY", "2000-01-01")
    monkeypatch.setattr(live.E, "REGISTERED_FROM_DAY", "2000-01-01")
    monkeypatch.setattr(live.E, "WEBSITE_FROM_DAY", "2000-01-01")
    ko, _, day = _pair(tmp_path)
    monkeypatch.setattr(live.XT, "totals", lambda *a: {"books": 5, "under_1_5": .6, "under_4_5": .97})
    live.freeze(root=tmp_path, now=ko - 58*daily.MINUTE)
    root = tmp_path / "v47_pro_five"
    rec = tools.read(root / "v52_game_sets" / day / "761.json")
    assert rec["prediction_engine"] == "V58" and rec["v58"]["adjusted"]
    assert "xg_totals" not in rec and world.slate.intact(rec)
    preview = tools.read(root / "v52" / "games_preview.json")
    assert preview["games"][0]["prediction_engine"] == "V58"
    single = tools.read(root / "v52_single_sets" / (day + ".json"))
    assert single["prediction_engine"] == "V58" and single["v58"]["adjusted"]
