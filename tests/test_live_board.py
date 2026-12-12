"""Live, unofficial scores on the website (owner, 12 Dec 2026)."""
from datetime import datetime, timedelta, timezone

import pytest

import live_board as L
import matchday_site

NOW = datetime(2026, 12, 12, 20, 30, tzinfo=timezone.utc)


def _match(fid, short, elapsed, home, away, extra=None):
    return {"fixture": {"id": int(fid), "status": {"short": short, "elapsed": elapsed, "extra": extra}},
            "goals": {"home": home, "away": away}}


@pytest.fixture(autouse=True)
def fresh():
    L.reset()
    yield
    L.reset()


def test_parse_labels_and_skips_unusable_rows():
    got = L.parse([_match(1, "2H", 63, 1, 0), _match(2, "HT", 45, 0, 0), _match(3, "2H", 90, 2, 2, extra=4),
                   _match(4, "NS", None, None, None), _match(5, "FT", 90, 3, 1)])
    assert got["1"] == {"score": "1-0", "status": "2H", "minute": 63, "label": "63'", "finished": False}
    assert got["2"]["label"] == "HT" and got["3"]["label"] == "90+4'"
    assert "4" not in got and got["5"]["finished"] is True and got["5"]["label"] == "FT"


def test_only_games_in_their_live_window_cost_a_request_and_one_request_serves_a_minute():
    calls = []

    def fetch(key):
        calls.append(key)
        return [_match(11, "1H", 20, 1, 0), _match(99, "2H", 70, 0, 0)]
    t = [1000.0]
    games = [{"id": "11", "ko": (NOW - timedelta(minutes=20)).isoformat()},
             {"id": "12", "ko": (NOW + timedelta(hours=5)).isoformat()}]
    out = L.scores(games, NOW, key="k", fetch=fetch, clock=lambda: t[0])
    assert out == {"11": {"score": "1-0", "status": "1H", "minute": 20, "label": "20'", "finished": False}}
    t[0] += 30
    L.scores(games, NOW, key="k", fetch=fetch, clock=lambda: t[0])
    assert len(calls) == 1                                   # cached for a minute, shared by every visitor
    assert L.scores([games[1]], NOW, key="k", fetch=fetch, clock=lambda: t[0] + 999) == {}
    assert len(calls) == 1                                   # nothing live to show: no request
    assert L.scores(games, NOW, key=None, fetch=fetch, clock=lambda: t[0] + 999) == out   # no key: last known only
    assert len(calls) == 1


def test_a_game_that_left_the_live_list_keeps_its_last_score_as_unverified_full_time():
    answers = [[_match(11, "2H", 88, 2, 1)], []]
    t = [0.0]

    def fetch(key):
        return answers.pop(0)
    game = [{"id": "11", "ko": (NOW - timedelta(minutes=100)).isoformat()}]
    L.scores(game, NOW, key="k", fetch=fetch, clock=lambda: t[0])
    t[0] += 61
    out = L.scores(game, NOW + timedelta(minutes=5), key="k", fetch=fetch, clock=lambda: t[0])
    assert out["11"]["score"] == "2-1" and out["11"]["finished"] is True and out["11"]["last_seen"] is True


def test_errors_back_off_and_the_daily_cap_holds(monkeypatch):
    calls = []

    def broken(key):
        calls.append(1)
        raise RuntimeError("down")
    game = [{"id": "11", "ko": NOW.isoformat()}]
    for t in (0.0, 30.0, 61.0):                  # first failure: wait 60 s, then try again
        L.scores(game, NOW, key="k", fetch=broken, clock=lambda t=t: t)
    assert len(calls) == 2
    for t in (125.0, 170.0):                     # second failure: the wait doubles to 120 s
        L.scores(game, NOW, key="k", fetch=broken, clock=lambda t=t: t)
    assert len(calls) == 2
    L.scores(game, NOW, key="k", fetch=broken, clock=lambda: 190.0)
    assert len(calls) == 3
    L.reset()
    monkeypatch.setattr(L, "DAILY_CAP", 2)
    ok = []
    for i in range(5):
        L.scores(game, NOW, key="k", fetch=lambda k: (ok.append(1), [])[1], clock=lambda i=i: 1000.0 + 61 * i)
    assert len(ok) == 2                          # never more than the day's cap


def test_still_possible():
    assert L.still_possible("2-1", "1-0") and L.still_possible("1-0", "1-0")
    assert not L.still_possible("0-0", "1-0") and L.still_possible("x", "1-0") is None


def test_website_marks_live_games_picks_and_doubles_without_touching_verified_ones(monkeypatch):
    live = {"1": {"score": "1-0", "status": "2H", "minute": 60, "label": "60'", "finished": False},
            "2": {"score": "0-0", "status": "1H", "minute": 10, "label": "10'", "finished": False},
            "3": {"score": "4-0", "status": "2H", "minute": 80, "label": "80'", "finished": False}}
    monkeypatch.setattr(L, "scores", lambda games, now: {g["id"]: live[g["id"]] for g in games if g["id"] in live})
    ko = (datetime.now(timezone.utc) - timedelta(minutes=60)).isoformat()
    games = [{"id": "1", "ko": ko, "state": "live", "top": [["2-1", 10]], "final": None},
             {"id": "3", "ko": ko, "state": "done", "top": [["1-1", 10]], "final": "4-0"}]
    picks = [{"id": "1", "ko": ko, "top": [["1-0", 12], ["0-0", 9], ["2-0", 8]], "final": None}]
    doubles = [{"games": [{"id": "1", "ko": ko}, {"id": "2", "ko": ko}], "finals": [None, None],
                "lines": [["1-0", 10, "0-0", 9, 1.0], ["0-0", 9, "1-1", 9, 0.9], ["2-1", 8, "0-1", 8, 0.8]]}]
    real_now = datetime.now(timezone.utc)
    assert matchday_site._attach_live(games, [], picks, doubles, NOW - timedelta(days=400)) == {}   # never for replays
    assert "live" not in games[0]
    matchday_site._attach_live(games, [], picks, doubles, real_now)
    assert games[0]["live"]["score"] == "1-0" and games[0]["live"]["pick_possible"] is True
    assert "live" not in games[1] and games[1]["state"] == "done"         # verified final wins
    assert picks[0]["live"]["lines_possible"] == 2                         # 1-0 and 2-0, not 0-0
    assert doubles[0]["live_lines_possible"] == {"five": 2, "ten": 2}
    assert doubles[0]["games"][1]["live"]["label"] == "10'"
