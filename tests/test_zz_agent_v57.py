"""V57: the official exact five from big leagues only (owner, 21 Dec 2026)."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

import v56_double as base
import v57_big_five as D
import zz_agent_tasks as T
import zz_agent_tools as tools
import zz_agents as Z
from zz_agent_tools import FIVE_TASKS, read, write

NOW = datetime(2026, 12, 20, 16, 25, tzinfo=timezone.utc)
DAY = "2026-12-21"
KO = NOW + 35*D.MINUTE
PATH = "v47_pro_five/v52_game_sets/" + DAY
PROBS = {(h, a): (4-h)*(4-a)/100 for h in range(4) for a in range(4)}
GRID = base.model.to_matrix(PROBS).tolist()
LEAGUES = {1: 39, 2: 140, 3: 39, 4: 135}       # Premier League, La Liga, Premier League, Serie A


def game(i, big=True, ko=KO):
    return {"fixture_id": str(i), "home_team_id": str(2*i), "away_team_id": str(2*i+1),
            "home_team": "Team " + str(2*i), "away_team": "Team " + str(2*i+1),
            "kickoff_utc": ko.isoformat(), "provider": "API-Football",
            "league_id": LEAGUES.get(i, 39) if big else 50, "big": big}


def save(root, i, big=True, ko=KO):
    write(root / PATH / f"{i}.json", base.seal({"fixture": game(i, big, ko), "sydney_date": DAY, "status": "frozen",
          "prospective": True, "cutoff_utc": (NOW - 25*D.MINUTE).isoformat(), "v52_grid": GRID,
          "predicted_at_utc": (NOW-24*D.MINUTE).isoformat(), "market_grid": GRID,
          "evidence": {"core_evidence": True}}))


def quotes(ages=(35, 45, 95), seen=2):
    return [{"market": "correct_score_90min", "kickoff_utc": KO.isoformat(), "bookmaker": "book "+str(i),
             "observed_at_utc": (NOW - seen*D.MINUTE).isoformat(), "updated_at_utc": (NOW-age*D.MINUTE).isoformat(),
             "score": score, "decimal_odds": .9/prob} for i, age in enumerate(ages) for score, prob in PROBS.items()]


def context(root, now=NOW, agent="zz-pairs"):
    o = Z.Orchestrator(root, now=now, env={})
    o.load()
    return Z.Context(o, agent, {"kind": FIVE_TASKS[agent][0]})


def lineups(monkeypatch, confirmed=(1, 2, 3, 4), at=NOW-D.MINUTE):
    def evidence(root, f, now, **kw):
        found = int(f["fixture_id"]) in confirmed
        return {"lineups": {"found": found, "seen_at_utc": at.isoformat() if found else None,
                            "source": "api_football"},
                "injuries": {"found": True, "status": "reported"}}
    monkeypatch.setattr(base.sources, "evidence", evidence)


@pytest.fixture
def pool(tmp_path, monkeypatch):
    for i in (1, 2):
        save(tmp_path, i)
    monkeypatch.setattr(base.V, "load_quotes", lambda *_: quotes())
    lineups(monkeypatch)
    return tmp_path


def decision(root, day=DAY):
    return read(D.folder(root) / "decisions" / (day + ".json"))


def test_big_league_pair_is_locked_sealed_and_validated(pool):
    out = D.select(context(pool))
    assert out["metrics"]["slates"][0]["status"] == "saved" and out["metrics"]["pool"] == "big_leagues"
    rec = decision(pool)
    assert rec["version"] == D.VERSION and rec["pool"] == "big_leagues" and len(rec["lines"]) == 5
    assert all(leg["fixture"]["big"] for leg in rec["legs"]) and all(leg["injury_feed"] for leg in rec["legs"])
    registration = read(D.folder(pool) / "registration.json")
    assert registration["pool"] == "big_leagues" and registration["leagues"] == sorted(D.BIG_IDS)
    assert D.validate(pool, rec, DAY, registration, NOW)
    assert D.audit(context(pool, agent="zz-audit"))["metrics"]["pending"] == 1
    # V56's every-league study folder is not written to.
    assert not (base.folder(pool) / "decisions").exists()


def test_other_leagues_are_never_paired(tmp_path, monkeypatch):
    monkeypatch.setattr(base.V, "load_quotes", lambda *_: quotes())
    lineups(monkeypatch)
    save(tmp_path, 1)
    save(tmp_path, 5, big=False)
    save(tmp_path, 6, big=False)
    out = D.select(context(tmp_path))["metrics"]["slates"][0]
    assert out["status"] == "waiting" and out["checked"] == 1 and not decision(tmp_path)
    # A league id outside UEFA and the top five is not big, whatever the stored flag says.
    write(tmp_path / PATH / "7.json", base.seal({**read(tmp_path / PATH / "5.json"),
                                                 "fixture": {**game(7), "league_id": 50}}))
    assert [rec["fixture"]["fixture_id"] for _, rec in D.candidates(tmp_path, NOW, DAY)] == ["1"]


def test_line_up_rule_and_last_call(pool, monkeypatch):
    lineups(monkeypatch, confirmed=())
    assert "lineups" in D.select(context(pool))["summary"]            # 35 minutes: waits for line-ups
    lineups(monkeypatch, confirmed=(1,))
    assert "lineups" in D.select(context(pool))["summary"]            # one line-up, still > 30 minutes
    lineups(monkeypatch, confirmed=())
    late = KO - (D.LAST_CALL - 1)*D.MINUTE                               # last call: decide with what is known
    assert D.select(context(pool, late))["metrics"]["slates"][0]["status"] == "saved"
    rec = decision(pool)
    assert not any(leg["lineup"] for leg in rec["legs"])
    assert D.validate(pool, rec, DAY, read(D.folder(pool) / "registration.json"), late)


def test_one_line_up_from_thirty_minutes(pool, monkeypatch):
    lineups(monkeypatch, confirmed=(2,))
    at = KO - 29*D.MINUTE
    assert D.select(context(pool, at))["metrics"]["slates"][0]["status"] == "saved"
    assert [leg["lineup"] for leg in decision(pool)["legs"]] == [False, True]


def test_no_decision_after_the_deadline_and_skips_are_closed(pool):
    D.select(context(pool, KO - 19*D.MINUTE))
    assert not decision(pool)
    D.select(context(pool, NOW + timedelta(days=1)))
    assert decision(pool)["status"] == "skipped"


def test_late_line_ups_are_asked_for_big_league_candidates_only(pool, monkeypatch):
    save(pool, 5, big=False)
    save(pool, 6, big=False)
    api = SimpleNamespace(calls=0, ready=True)
    asked = []
    def capture(root, f, *args, **kw):
        api.calls += 1
        asked.append(f["fixture_id"])
        return {"new_parts": ["lineups"]}
    monkeypatch.setattr(base.sources, "capture_lineups", capture)
    for account in (None, {}, {"used_today": 7350, "limit_day": 7500}):   # last 200 kept for results
        assert D.collect(pool, NOW, api, None, account)["asked"] == 0
    # Past the 85% share the official pick's line-ups are still asked for, with priority.
    flags = []
    def capture(root, f, *args, **kw):
        api.calls += 1
        asked.append(f["fixture_id"])
        flags.append(api.priority)
        return {"new_parts": ["lineups"]}
    monkeypatch.setattr(base.sources, "capture_lineups", capture)
    assert D.collect(pool, NOW, api, None, {"used_today": 6800, "limit_day": 7500}) == {"asked": 2, "saved": 2}
    assert asked == ["1", "2"] and flags == [True, True] and api.priority is False


def test_live_loop_wakes_agents_often_only_while_a_pick_is_due(tmp_path):
    def preview(*games):
        write(tmp_path / "v47_pro_five/v52/games_preview.json", {"games": list(games)})
    big = {"big": True, "league_id": 39, "kickoff_utc": (NOW + 30*D.MINUTE).isoformat()}
    preview(big)
    assert tools.big_five_window_open(tmp_path, NOW) and D.window_open(tmp_path, NOW)
    assert not tools.big_five_window_open(tmp_path, NOW - 40*D.MINUTE)        # 70 minutes away
    assert not tools.big_five_window_open(tmp_path, NOW + 15*D.MINUTE)        # past the deadline
    preview({**big, "big": False, "league_id": 50})
    assert not tools.big_five_window_open(tmp_path, NOW)
    preview(big)
    write(D.folder(tmp_path) / "decisions" / "2026-12-21.json", {"status": "frozen"})
    assert not tools.big_five_window_open(tmp_path, NOW)                      # already decided
    assert tools.BIG_LEAGUE_IDS == D.BIG_IDS and tools.BIG_FIVE_DIR == D.FOLDER


def test_agent_tasks_run_v57(pool):
    c = context(pool)
    out = T.five_task(c)
    assert out["metrics"]["pool"] == "big_leagues" and decision(pool)
    assert out["metrics"]["research_only"] and not out["metrics"]["live_change"]


def test_price_checks_past_the_share_only_for_pending_big_league_games(tmp_path, monkeypatch):
    import v54_prices as P
    big_game = {**game(1), "league_id": None, "competition": "PL"}       # forecasts carry codes
    other = game(5, big=False)
    lock = NOW + 10*D.MINUTE
    monkeypatch.setattr(P, "locking_soon", lambda *a, **kw: [(lock, big_game, 60*D.MINUTE),
                                                            (lock, other, 60*D.MINUTE)])
    made, refreshed = [], []
    def client(root, now, env, account, spent=0, *, priority=False):
        made.append(priority)
        if not priority:
            return None, None                                            # the 85% share is used up
        return SimpleNamespace(calls=0, ready=True), None
    def refresh_odds(root, api, f, now):
        api.calls += 1
        refreshed.append(f["fixture_id"])
        return True
    monkeypatch.setattr(P, "_client", client)
    monkeypatch.setattr(P.S, "refresh_odds", refresh_odds)
    monkeypatch.setattr(P.V, "_last_capture", lambda *a: None)
    report = P.run(tmp_path, NOW, 60*D.MINUTE, account={"used_today": 6800, "limit_day": 7500}, environ={})
    assert made == [False, True] and refreshed == ["1"] and report["priority_only"]
    assert tools.big_five_pending(tmp_path, big_game) and not tools.big_five_pending(tmp_path, other)
    write(D.folder(tmp_path) / "decisions" / (DAY + ".json"), {"status": "frozen"})
    assert not tools.big_five_pending(tmp_path, big_game)                 # decided: no more priority
    assert tools.priority_room({"used_today": 7300, "limit_day": 7500}) == 0


def test_worldwide_last_call_stays_separate(pool, monkeypatch):
    for i in (1, 2):
        save(pool, i, big=False)
    lineups(monkeypatch, confirmed=())
    path = base.shadow_folder(pool) / "decisions" / (DAY + ".json")
    T.five_task(context(pool))
    assert not path.exists()
    now = KO - 25*D.MINUTE
    result = T.five_task(context(pool, now))
    record = read(path)
    assert record["research_only"] and len(record["lines"]) == 5
    assert result["metrics"]["world_shadow"]["slates"][0]["status"] == "saved"
    assert not decision(pool) and not (base.folder(pool) / "decisions").exists()
    assert T.five_task(context(pool, now, "zz-audit"))["metrics"]["world_shadow"]["pending"] == 1
    T.five_task(context(pool, now+D.MINUTE))
    assert record == read(path)
    assert not base.validate(pool, record, DAY, read(path.parents[1] / "registration.json"), now)
    import v58_replay
    replay = v58_replay.picks(pool, DAY)
    assert list(replay) == ["world_last_call"]
    assert replay["world_last_call"][1]["lines"] == record["lines"]


def test_official_audit_switch_and_no_fallback(pool, monkeypatch):
    import website_routing as routing
    monkeypatch.setattr(routing, "V56_FROM_DAY", DAY)
    for path in (pool / PATH).glob("*.json"):
        rec = read(path)
        rec.pop("record_sha256")
        rec["v52_prediction"] = {"home_win": .4, "draw": .3, "away_win": .3, "top_scores": [{"score": "0-0"}]}
        write(path, base.seal(rec))
    c = context(pool)
    D.select(c)
    lock = decision(pool)
    # A V52 record on the switch day must never be graded, even if V57 is missing.
    write(c.base / "v52_sets" / (DAY + ".json"), {"wrong_series": True})
    check = context(pool, KO+150*D.MINUTE, "zz-audit")
    assert T.audit_accuracy(check)["metrics"]["rates"]["five"]["settled"] == 0
    monkeypatch.setattr(T, "leg_final", lambda root, f, finals, now=None, *, issued=None: ("verified", lock["lines"][0][int(f["fixture_id"])-1]))
    rates = T.audit_accuracy(check)["metrics"]["rates"]
    assert rates["five"]["wins"] == rates["five"]["settled"] == 1
    assert rates["ten"]["settled"] == 0
    write(D.folder(pool) / "decisions" / (DAY + ".json"), {**lock, "lines": []})
    assert T.audit_accuracy(check)["metrics"]["rates"]["five"]["settled"] == 0
