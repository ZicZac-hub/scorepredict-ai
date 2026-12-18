"""V51 data checks: request reserve, regulation scores, line-up completeness,
percentage units, GOAL identity and endpoint failures."""
from datetime import timedelta

import v51_model as M
import v51_sources as S
from test_v47_pro_five import NOW


def test_background_work_cannot_spend_the_late_refresh_reserve(tmp_path):
    ledger = S.Ledger(tmp_path, NOW, "live", {"api_football": 10, "goal_api": 0})
    calls = []
    api = S.ApiFootball("k", ledger, request=lambda *a, **k: calls.append(a[1]) or {"data": []},
                        max_calls=6, reserve=4, cycle_reserve=2)
    while api.get("/fixtures", {}) is not None:
        pass
    assert len(calls) == 4                     # this run: 6 - 2 kept back
    api.priority = True
    while api.get("/odds", {}) is not None:
        pass
    assert len(calls) == 6 and calls[-1] == "/odds"
    # Across the day: background stops 4 short of the limit, priority may finish it.
    api2 = S.ApiFootball("k", ledger, request=lambda *a, **k: calls.append(a[1]) or {"data": []},
                         max_calls=None, reserve=4)
    assert api2.get("/fixtures", {}) is None   # 6 used, limit 10 - reserve 4
    api2.priority = True
    assert api2.get("/odds", {}) == [] and ledger.used("api_football") == 7


def test_endpoint_failures_and_headroom_are_reported(tmp_path):
    ledger = S.Ledger(tmp_path, NOW, "live", {"api_football": 10, "goal_api": 0})

    def boom(*a, **k):
        raise RuntimeError("down")
    api = S.ApiFootball("k", ledger, request=boom)
    assert api.get("/fixtures/lineups", {"fixture": 1}) is None
    summary = ledger.summary()
    assert summary["endpoint_errors"]["api_football"]["/fixtures/lineups"] == {"RuntimeError": 1}
    assert summary["headroom"]["api_football"] == 9


def _fx(status, full, goals):
    return {"fixture": {"id": 1, "date": NOW.isoformat(), "status": {"short": status}},
            "teams": {"home": {"id": 10}, "away": {"id": 11}}, "league": {"id": 39},
            "score": {"fulltime": {"home": full[0], "away": full[1]}} if full else {},
            "goals": {"home": goals[0], "away": goals[1]}}


def test_history_keeps_only_verified_regulation_scores():
    assert S.compact_fixture(_fx("AET", (1, 1), (2, 1)))[4:6] == [1, 1]     # extra-time goal left out
    assert S.compact_fixture(_fx("PEN", (0, 0), (0, 0)))[4:6] == [0, 0]
    assert S.compact_fixture(_fx("AET", None, (2, 1))) is None              # no regulation score: unused
    assert S.compact_fixture(_fx("FT", (2, 0), (2, 1))) is None             # inconsistent: unused
    assert S.compact_fixture(_fx("FT", None, (2, 1)))[4:6] == [2, 1]        # 90 minutes only: goals are the score
    assert S.compact_fixture(_fx("1H", (0, 0), (0, 0))) is None


def test_lineups_need_eleven_identified_starters_per_side():
    def side(team, n, ids=True):
        return {"team": {"id": team}, "formation": "4-3-3",
                "startXI": [{"player": {"id": (team * 100 + i) if ids else None, "name": f"P{team}{i}"}}
                            for i in range(n)]}
    assert S.parse_lineups([side(10, 11), side(11, 11)], 10, 11)["home"]["ids"][0] == "1000"
    assert S.parse_lineups([side(10, 10), side(11, 11)], 10, 11) == {}
    assert S.parse_lineups([side(10, 11, ids=False), side(11, 11)], 10, 11) == {}
    assert S.parse_lineups([side(10, 12), side(11, 11)], 10, 11) == {}


def test_percent_units_are_decided_for_the_whole_set():
    assert M.percent("0.5%") == 0.005 and M.percent("45%") == 0.45 and M.percent(45) == 0.45
    assert M.percent_triplet(["45%", "30%", "25%"]) == [0.45, 0.30, 0.25]
    assert M.percent_triplet([45, 30, 25]) == [0.45, 0.30, 0.25]
    assert M.percent_triplet([0.45, 0.30, 0.25]) == [0.45, 0.30, 0.25]
    assert M.percent_triplet(["45%", 0.3, 25]) is None          # mixed units
    assert M.percent_triplet([0.9, 0.5, 0.5]) is None           # neither 1 nor 100
    assert M.percent_triplet(["60%", "60%", "60%"]) is None


def test_goal_fixture_must_be_unambiguous_and_on_time():
    fixture = {"home_team": "Arsenal", "away_team": "Chelsea", "kickoff_utc": NOW.isoformat()}
    one = {"id": "g1", "home": "Arsenal FC", "away": "Chelsea FC", "kickoff_utc": NOW.isoformat()}
    reserve = {"id": "g2", "home": "Arsenal U21", "away": "Chelsea U21", "kickoff_utc": NOW.isoformat()}
    late = {**one, "id": "g3", "kickoff_utc": (NOW + timedelta(hours=2)).isoformat()}
    nokick = {**one, "id": "g4", "kickoff_utc": None}
    assert S.goal_match([one], fixture)["id"] == "g1"
    assert S.goal_match([one, reserve], fixture)["id"] == "g1"      # the U21 side is a different team
    twin = {**one, "id": "g6"}
    assert S.goal_match([one, twin], fixture, explain=True) == (None, "ambiguous")
    assert S.goal_match([late, nokick], fixture, explain=True) == (None, "not_found")
    swapped = {"id": "g5", "home": "Chelsea", "away": "Arsenal", "kickoff_utc": NOW.isoformat()}
    assert S.goal_match([swapped], fixture) is None


def test_goal_outcome_rejects_mixed_units():
    assert S.goal_outcome({"data": {"home": "50%", "draw": "25%", "away": "25%"}})["home"] == 0.5
    assert S.goal_outcome({"data": {"home": 50, "draw": 0.25, "away": 25}}) is None
