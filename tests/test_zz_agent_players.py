"""Player facts counted from the provider's match records: right sums, few requests, never near a score."""
from datetime import timedelta
from pathlib import Path

import pytest

import v51_sources as S
import zz_agent_matches as M
import zz_agent_news as N
import zz_agent_players as P
import zz_agents as Z
from test_zz_agent_news import F, KO, LINE, NOW, URL
from zz_agent_tools import Unavailable, read, utc, write

GAME = {**F, "home_team_id": "1", "away_team_id": "2"}


def item(fid, day, status="FT", events=(), xi=((1, "One"), (2, "Two"))):
    return {"fixture": {"id": int(fid), "date": day, "status": {"short": status}},
            "lineups": [{"team": {"id": 1}, "startXI": [{"player": {"id": i, "name": n}} for i, n in xi]}] if xi else [],
            "events": [{"time": {"elapsed": 10}, "team": {"id": t}, "type": k, "detail": d, "player": {"id": i, "name": n},
                        "assist": {"id": a, "name": "Helper"} if a else {"id": None, "name": None}} for t, k, d, i, n, a in events]}


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setattr(M, "targets", lambda root, now: [("official", GAME), ("research", {**GAME, "home_team_id": "77"})])
    rows = [[str(100+n), (KO - timedelta(days=7*n)).isoformat(), "1", "9", 1, 0, 202] for n in (1, 2, 3)]
    write(S.base(tmp_path) / "cache_live" / "team_1_2026.json", {"key": "team_1_2026", "fetched_at_utc": NOW.isoformat(), "games": rows})
    asked = []
    answers = {r[0]: item(r[0], r[1]) for r in rows}

    def run(now=NOW, env=None):
        def request(key, endpoint, params, **_):
            asked.append(params["ids"].split("-"))
            return {"data": [answers[i] for i in asked[-1] if i in answers]}
        return P.collect(Z.Context(Z.Orchestrator(tmp_path, now=now, env=env or {}), "zz-data", {"kind": "players"}), request=request)
    return tmp_path, run, asked, answers


def test_one_request_brings_every_match_and_none_is_asked_twice(world):
    root, run, asked, _ = world
    assert run()["metrics"] == {"wanted": 3, "have": 3, "stored_now": 3, "requests_today": 1, "live_change": False}
    run(NOW + timedelta(minutes=15))
    assert len(asked) == 1 and sorted(asked[0]) == ["101", "102", "103"]


def test_scorers_starters_and_a_red_card_are_counted_right(world):
    root, run, _, answers = world
    day = {k: v["fixture"]["date"] for k, v in answers.items()}
    answers["101"] = item("101", day["101"], events=((1, "Goal", "Normal Goal", 1, "One", 2), (1, "Card", "Red Card", 2, "Two", None), (9, "Card", "Red Card", 7, "Rival", None)))
    answers["102"] = item("102", day["102"], events=((1, "Goal", "Penalty", 1, "One", None), (1, "Goal", "Own Goal", 7, "Rival", None),
                                                     (1, "Goal", "Missed Penalty", 2, "Two", None), (1, "Card", "Yellow Card", 1, "One", None)))
    run()
    got = P.team_facts(root, "1", KO)
    assert got["scorers"] == [["One", 2, 0]] and got["goals_named"] == 2 and got["goals"] == 3
    assert got["sent_off_last"] == ["Two"] and got["cards"][0] == ["Two", 0, 1]
    assert (got["matches"], got["of"], got["regulars"], got["players_started"]) == (3, 3, 2, 2)
    assert P.team_facts(root, "2", KO) is None


def test_an_unfinished_or_empty_match_is_not_taken_as_fact(world):
    root, run, asked, answers = world
    answers["101"] = item("101", answers["101"]["fixture"]["date"], status="2H")
    answers["102"] = item("102", answers["102"]["fixture"]["date"], xi=())
    assert run()["metrics"]["stored_now"] == 2
    got = P.team_facts(root, "1", KO)
    assert got["matches"] == 1 and got["sent_off_last"] == [] and got["last_known"] is False and got["regulars"] is None
    run(NOW + timedelta(minutes=15))
    assert asked[-1] == ["101"]                                    # the empty one waits a day
    run(NOW + timedelta(hours=25))
    assert sorted(asked[-1]) == ["101", "102"]


def test_the_daily_cap_and_a_missing_key(world):
    root, run, asked, _ = world
    write(P.folder(root) / "usage.json", {"day": NOW.date().isoformat(), "requests": P.DAY_LIMIT})
    run()
    assert asked == []
    write(P.folder(root) / "usage.json", {"day": NOW.date().isoformat(), "requests": 0})
    with pytest.raises(Unavailable):
        P.collect(Z.Context(Z.Orchestrator(root, now=NOW, env={}), "zz-data", {"kind": "players"}))


def test_other_facts_need_their_own_recent_page():
    note = "NOTE | CA Bizertin | New coach since 20 December | 2026-12-21"
    old = "NOTE | CA Bizertin | New coach since the summer | 2026-08-21"
    bare = "NOTE | Progrès Sakiet Eddaïer | The match moved to Tunis | 2026-12-24"
    answer = "\n".join((LINE, note, old, bare))
    cites = [(LINE, "a", URL), (note, "b", URL), (old, "c", URL)]
    assert N.notes(answer, cites, F, NOW) == [{"side": "home", "text": "New coach since 20 December", "said": "2026-12-21", "sources": [["b", URL]]}]
    assert [x["player"] for x in N.reports(answer, cites, F, NOW)] == ["Omar Faty"]


def test_no_model_price_or_lock_reads_player_facts():
    root = Path(P.__file__).parent
    readers = {p.name for p in root.glob("*.py") if "zz_agent_players" in p.read_text(encoding="utf-8")}
    assert readers == {"zz_agent_matches.py", "zz_agent_tasks.py"}
    assert read(P.folder(root / "data") / "none.json") is None and utc(NOW) == NOW
