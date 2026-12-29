from types import SimpleNamespace

import pytest
import v62_prices as prices
import v65_1_trials as trials
from test_v65_1_worker import (root, fixture, whole_day, finish, W, R, S, DAY, KO, MIN,
                               HOUR, CHOSEN, MIDNIGHT, collector, answer, V, saved)


def test_team_arm_replays_and_is_graded(root, monkeypatch):
    class Past:
        model = SimpleNamespace(rates=lambda *args: (.3, .05, .1, .02, 9, 8))
    monkeypatch.setattr(W.Football, "past", Past(), raising=False)
    monkeypatch.setattr(W.Football, "__init__", lambda self, *args: setattr(self, "why", "trial"))
    whole_day(root)
    rec = saved(root, "forecasts", DAY, "own_3.json")
    assert W.valid(rec)
    for name in ("football_only", "football_25"):
        assert len(rec["arms"][name]["lines"]) == 5
    finish(root, {"1": "5-0", "2": "0-1"})
    b = R.board(root["root"], KO + 4*HOUR)
    assert b["tracks"]["own"]["stages"]["3"]["football_only"]["doubles"] == 1
    assert all(t["actual 5+"] == 1 for t in b["tails"])
    assert trials.football_grid(Past.model, fixture(1, prices=[9])) == trials.football_grid(Past.model, fixture(1))
    assert trials.football_grid(SimpleNamespace(rates=lambda *a: (0, 0, 0, 0, 1, 6)), fixture(1)) is None


def test_after_lock_refresh_uses_provider_age_and_deduplicates(root, monkeypatch):
    root["go"](CHOSEN + 5*MIN)
    root["official"] = [fixture(1), fixture(2)]
    at = MIDNIGHT - 10*MIN
    monkeypatch.setattr(V, "_last_capture", lambda *a: at - 11*MIN)
    monkeypatch.setattr(prices, "for_fixture", lambda *a: {"ok": False})
    assert not collector.due(root["root"], at)
    p = root["root"] / "zz_agents/exact_five_big/decisions" / (DAY + ".json")
    p.parent.mkdir(parents=True)
    p.write_text("{}")
    due = collector.due(root["root"], at)
    assert len(due) == 2 and all("prices" in what for _, what in due)
    monkeypatch.setattr(prices, "for_fixture", lambda *a: {"ok": True, "state": prices.READY, "expires": at + HOUR})
    assert all("prices" not in what for _, what in collector.due(root["root"], at))


def test_close_kickoffs_filter():
    rows = [answer(fixture(i, KO + i*31*MIN), CHOSEN, (1, 1)) for i in range(1, 4)]
    assert S.rank(rows)["wide"] and not S.rank(rows)["close_kickoffs"]


def test_service_scoring_deduplicates():
    q = answer(fixture(1), KO, (1, 1))["v63"]
    pick = dict(engine="V65", day=DAY, state="verified", scores=["2-0"], cutoff=KO,
                legs=[dict(fixture=fixture(1), grid=q)])
    service = SimpleNamespace(panel=lambda *a: {"votes": {"x": dict(home=.6, draw=.3, away=.1),
                                                        "bad": dict(home=2, draw=0, away=0)}})
    rows = trials.agents(None, [pick, pick], service)
    assert len(rows) == rows[0]["matches"] == 1 and rows[0]["log loss"] == pytest.approx(.51083)


def test_watch_retries_pull(monkeypatch):
    events = []
    def git(*args):
        events.append(args[0])
        return SimpleNamespace(returncode=int(len(events) == 1))
    monkeypatch.setattr(W, "_git", git)
    monkeypatch.setattr(W.time, "sleep", lambda t: None)
    monkeypatch.setattr(W, "run", lambda: None)
    assert not W.watch(1) and events == ["pull", "rebase", "pull"]
