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


def test_only_games_in_their_live_window_cost_a_request_and_one_request_serves_every_visitor():
    calls = []

    def fetch(key):
        calls.append(key)
        return [_match(11, "1H", 20, 1, 0), _match(99, "2H", 70, 0, 0)]
    t = [1000.0]
    games = [{"id": "11", "ko": (NOW - timedelta(minutes=20)).isoformat()},
             {"id": "12", "ko": (NOW + timedelta(hours=5)).isoformat()}]
    out = L.scores(games, NOW, key="k", fetch=fetch, clock=lambda: t[0])
    assert out == {"11": {"score": "1-0", "status": "1H", "minute": 20, "label": "20'", "finished": False}}
    t[0] += 14
    L.scores(games, NOW, key="k", fetch=fetch, clock=lambda: t[0])
    assert len(calls) == 1                                   # kept 15 seconds, shared by every visitor
    assert L.scores([games[1]], NOW, key="k", fetch=fetch, clock=lambda: t[0] + 1) == {}
    assert len(calls) == 1
    assert L.scores([games[1]], NOW, key="k", fetch=fetch, clock=lambda: t[0] + 999) == {}
    assert len(calls) == 1                                   # nothing live to show: no request
    assert L.scores(games, NOW, key=None, fetch=fetch, clock=lambda: t[0] + 99) == out   # no key: last known only
    assert L.scores(games, NOW, key=None, fetch=fetch, clock=lambda: t[0] + 999) == {}   # and never an old minute as live
    assert len(calls) == 1
    L.scores(games, NOW, key="k", fetch=fetch, clock=lambda: t[0] + 2)
    assert len(calls) == 2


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


def test_a_finished_game_shows_the_providers_own_final_at_once():
    lists, asked = [[_match(11, "2H", 90, 2, 1)], [], []], []
    game = [{"id": "11", "ko": (NOW - timedelta(minutes=110)).isoformat()}]

    def one(key, ids):
        asked.append(ids)
        if len(asked) == 1:
            raise RuntimeError("busy")
        return [_match(11, "FT", 90, 3, 1)]
    run = lambda t: L.scores(game, NOW, key="k", fetch=lambda k: lists.pop(0), fetch_ids=one, clock=lambda: t)["11"]
    run(0.0)
    assert run(16.0)["finished"] is False                    # no answer: not called finished on a guess
    assert (run(32.0)["score"], run(33.0)["label"]) == ("3-1", "FT") and asked == [["11"], ["11"]]


def test_live_requests_slow_down_and_leave_the_allowance_for_the_picks(monkeypatch):
    game, calls = [{"id": "11", "ko": NOW.isoformat()}], []
    monkeypatch.setattr(L, "FAST_REQUESTS", 2)
    ask = lambda t: L.scores(game, NOW, key="k", fetch=lambda k: (calls.append(t), [])[1], clock=lambda: t)
    for t in (100.0, 115.0, 130.0, 160.0, 175.0):
        ask(t)
    assert calls == [100.0, 115.0, 175.0]                    # every 15 seconds, then once a minute
    assert L.status(game, NOW, key="k") is None
    L._STATE["left"] = L.KEEP_FOR_PICKS - 1
    ask(900.0)
    assert len(calls) == 3 and L.status(game, NOW, key="k") == "allowance"


def test_the_page_says_why_no_live_score_is_shown(monkeypatch):
    monkeypatch.delenv("API_FOOTBALL_KEY", raising=False)
    monkeypatch.setitem(L._KEY, "value", None)
    assert L.status([{"id": "1", "ko": NOW.isoformat()}], NOW) == "no_key"
    assert L.status([{"id": "1", "ko": (NOW + timedelta(hours=2)).isoformat()}], NOW) is None


def test_live_scores_are_laid_over_the_page_and_never_stored_in_it(monkeypatch):
    now = datetime.now(timezone.utc)
    ko = (now - timedelta(minutes=30)).isoformat()
    entry = {"score": "1-0", "status": "1H", "minute": 30, "label": "30'", "finished": False}
    monkeypatch.setattr(L, "scores", lambda games, at: {"1": entry})
    monkeypatch.setattr(L, "status", lambda games, at: None)
    row = {"id": "1", "ko": ko, "state": "live", "top": [["1-0", 10]], "final": None}
    data = {"games": [row], "highlight_games": [row], "picks": [], "pick": None,
            "doubles": [{"day": "d", "games": [{"id": "1", "ko": ko}, {"id": "2", "ko": ko}], "finals": [None, None],
                         "lines": [["1-0", 1, "0-0", 1, 1], ["0-0", 1, "0-0", 1, 1]]}]}
    shown, live = matchday_site._with_live(data, now)
    assert shown["games"][0]["live"]["score"] == "1-0" == shown["doubles"][0]["games"][0]["live"]["score"]
    assert live["games"] == {"1": entry} and live["doubles"] == {"d": {"five": 1, "ten": 1}}
    assert "live" not in row and "live" not in data["doubles"][0]["games"][0] and "live_lines_possible" not in data["doubles"][0]


def test_an_unanswered_question_never_keeps_an_old_minute_live():
    game, lists = [{"id": "11", "ko": (NOW - timedelta(minutes=75)).isoformat()}], [[_match(11, "2H", 75, 1, 0)]]

    def down(key, ids):
        raise RuntimeError("down")
    run = lambda t: L.scores(game, NOW, key="k", fetch=lambda k: lists.pop(0) if lists else [], fetch_ids=down, clock=lambda: t)["11"]
    run(0.0)
    assert [run(16.0 * i)["finished"] for i in range(1, 18)] == [False] * 17      # up to 272 seconds
    late = run(304.0)
    assert late["finished"] is True and late["last_seen"] is True and late["score"] == "1-0"   # shown as unverified full time
