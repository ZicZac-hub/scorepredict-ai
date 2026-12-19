from datetime import timedelta
from types import SimpleNamespace

import numpy as np
import pytest

import v51_sources as S
import v51_full_evidence as F
import v52_live as L

NOW = L.V.utc("2026-12-15T13:50:00+00:00")
DAY = "2026-12-16"
LEAD = timedelta(hours=1)


def api(*pages):
    data = iter(pages)
    return SimpleNamespace(ready=True, get=lambda *args, **kwargs: next(data))


def player(n):
    return {"player": {"id": n}, "statistics": [{"team": {"id": 12}, "games": {"minutes": 90}}]}


def test_interrupted_page_retries(tmp_path):
    page = [player(i) for i in range(20)]
    assert S.team_players(tmp_path, api(page, None), 12, NOW, NOW) is None
    assert S.cached(tmp_path, "players_12_2026") is None
    recovered = S.team_players(tmp_path, api(page, [player(21)]), 12, NOW, NOW)
    assert len(recovered["players"]) == 21


def test_stale_cache_survives_failed_refresh(tmp_path):
    previous = S.team_players(tmp_path, api([player(1)]), 12, NOW, NOW-timedelta(days=2))
    assert S.team_players(tmp_path, api(None), 12, NOW, NOW) is None
    assert S.cached(tmp_path, "players_12_2026") == previous


def test_valid_empty_current_season_uses_previous(tmp_path):
    assert S.team_players(tmp_path, api([], [player(3)]), 12, NOW, NOW)["season"] == 2025


def prep(root):
    legs = [dict(fixture_id=str(i), kickoff_utc=(NOW+timedelta(minutes=m)).isoformat())
            for i, m in [(1, 70), (2, 300), (3, 72)]]
    item = dict(status="preview", locks_at_utc=(NOW+timedelta(minutes=10)).isoformat(),
                preview={"fixtures": legs[:2]})
    S._write(root/L.V.OUT_NAME/"v52/status.json",
             {"scan": dict(checked_at_utc=NOW.isoformat(), days={DAY: item})})
    return {"big": {}, "world": {DAY: [{"forecast": f} for f in legs]}}


def test_official_reserve_before_competing_pair(tmp_path, monkeypatch):
    monkeypatch.delenv("V52_ENABLED", raising=False)
    monkeypatch.setattr(F, "lock_minutes", lambda: 60)
    pools = prep(tmp_path)
    calls = []
    monkeypatch.setattr(F, "leg_model", lambda root, r, *a: {"row": r})
    monkeypatch.setattr(F, "rank_pairs", lambda ms, **kw: [(1, ms[2], ms[0], [])])
    monkeypatch.setattr(F, "_collect_one", lambda *args: None)
    monkeypatch.setattr(S, "refresh_odds", lambda root, api, f, now: calls.append(f["fixture_id"]) or True)
    report = dict(odds_refreshed=0, errors=[])
    client = SimpleNamespace(ready=False)
    F.collect(tmp_path, NOW, pools, {}, client, None, report)
    assert calls == ["1", "2", "3"]
    assert report["v52_priority_fixtures"] == ["1","2"]
    assert not client.priority


@pytest.mark.parametrize("case", ["closed", "changed", "stale", "late", "future", "off", "missing"])
def test_no_invalid_priority(tmp_path, case, monkeypatch):
    pools = prep(tmp_path)
    now = NOW
    if case == "closed":
        S._write(tmp_path/L.V.OUT_NAME/L.SET_DIR/(DAY+".json"), {})
    elif case == "changed":
        pools["world"][DAY][1]["forecast"]["kickoff_utc"] = NOW.isoformat()
    elif case == "stale":
        now += timedelta(hours=3)
    elif case == "late":
        now += timedelta(minutes=10)
    elif case == "future":
        now -= timedelta(minutes=1)
    elif case == "off":
        monkeypatch.setenv("V52_ENABLED", "false")
    else:
        pools["world"].clear()
    assert not F._official_refresh(tmp_path, now, pools, LEAD)


def test_a_leg_of_the_second_fixture_list_is_refreshed_before_the_lock(tmp_path, monkeypatch):
    import v52_coverage
    pools = prep(tmp_path)
    moved = pools["world"][DAY].pop(0)
    fid, asked = str(moved["forecast"]["fixture_id"]), []
    monkeypatch.setattr(v52_coverage, "rows", lambda root, at, seen, only=None: asked.append(only) or [moved])
    found = F._official_refresh(tmp_path, NOW, pools, LEAD)
    assert asked == [{fid}] and fid in {str(m["row"]["forecast"]["fixture_id"]) for m in found[0][1:]}


@pytest.mark.parametrize("score", [(2,0), (0,2)])
def test_single_score_neutral_with_market_checks(score):
    row = dict(forecast={"fixture_id": "12", "league_id": 39}, probs={score: 1.0},
               market={"bookmakers": list("abcd")})
    model = dict(row=row, score_neutral=True, core_evidence=True, matrix=np.ones((11,11))/121)
    assert not F.rank_single([model])
    assert L.E.rank_single([model])
    row["market"]["bookmakers"].pop()
    assert not L.E.rank_single([model])
