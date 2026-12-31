"""The twenty-seven workers: own reports, own faults, own clocks. And collector, messages, research file and publishing."""
from datetime import timedelta
import json
import re

import numpy as np
import pytest

import v68_agents as A
import v68_collect as Q
import v68_config as C
import v68_dossier as D
import v68_notify as T
import v68_select as S
import v68_worker as W
from test_v67_publish import git
from v67_world import NAMING, answer, price_lists, put, true_rates
from v68_world import DAY, LOCK, MIDNIGHT, decided, feed, finish, first_day, prices, reseal, ticking, world68  # noqa: F401

FIELDS = {"agent", "name", "version", "status", "last_success", "next_run", "sources", "matches", "findings", "missing", "error", "recommendations", "influence", "seconds", "requests", "dollars", "evidence", "kind", "duty", "summary", "started", "finished"}


# ------------------------------------------------------------------ the workers

def test_there_are_twenty_seven_with_a_function_each():
    assert sorted(n for n, *_ in A.AGENTS.values()) == list(range(1, 28)) and set(A.JOBS) == set(A.AGENTS)
    assert [k for k, v in A.AGENTS.items() if v[2] == A.OUTSIDE] == ["claude-research", "outside-ai", "claude-helper"]      # only these three ask an AI model


def test_a_whole_pass_locks_the_day_and_every_worker_reports(tmp_path):
    world68(tmp_path)
    states, after = W.run(tmp_path, ticking(LOCK), {})
    assert set(states) == set(A.AGENTS) and {v["status"] for v in states.values()} == {"successful"}, {k: v for k, v in states.items() if v["status"] != "successful"}
    assert S.decision(tmp_path, DAY) and after and W.check(tmp_path) == []
    for k in A.AGENTS:
        rec = C.read(A.report_path(tmp_path, k))
        assert FIELDS <= set(rec) and rec["summary"] and rec["runs"] == 1 and rec["requests"] == 0 and rec["dollars"] == 0, k
    found = C.read(A.report_path(tmp_path, "claude-research"))
    assert found["evidence"]["services"]["claude"]["state"] == "not configured" and found["findings"] == []


def test_a_worker_that_breaks_off_says_so_and_costs_no_other(tmp_path, monkeypatch):
    world68(tmp_path)
    monkeypatch.setitem(A.JOBS, "team-performance", lambda w: 1/0)
    clock = ticking(LOCK, .01)
    states, _ = W.run(tmp_path, clock, {})
    assert states["team-performance"]["status"] == "failed" and S.decision(tmp_path, DAY) and sum(v["status"] == "failed" for v in states.values()) == 1
    rec = C.read(A.report_path(tmp_path, "team-performance"))
    assert rec["failures"] == 1 and "ZeroDivisionError" in rec["error"] and rec["last_success"] is None and "not done" in rec["missing"][0]
    start = C.utc(rec["started"])
    assert not A.due(tmp_path, "team-performance", start + timedelta(minutes=1)) and A.due(tmp_path, "team-performance", start + timedelta(minutes=2, seconds=1))
    for n, minutes in ((2, 5), (3, 10), (4, 30), (5, 30)):
        rec, _ = A.run_agent(A.Work(tmp_path, clock, {}), "team-performance")
        assert rec["failures"] == n and C.utc(rec["retry_at"]) - C.utc(rec["started"]) == timedelta(minutes=minutes)
    monkeypatch.undo()
    monkeypatch.setattr(C, "FIRST_DAY", DAY)
    rec, _ = A.run_agent(A.Work(tmp_path, clock, {}), "team-performance")
    assert rec["status"] == "successful" and rec["failures"] == 0 and rec["error"] is None


def test_what_may_be_said_about_a_worker():
    now = LOCK
    rec = lambda minutes, **kw: {"finished": (now - timedelta(minutes=minutes)).isoformat(), "status": "successful", "every_minutes": 10, **kw}             # noqa: E731
    assert [A.liveness(x, now) for x in (None, {}, rec(5), rec(60), rec(120), rec(500), rec(5, status="failed"), rec(400, every_minutes=240), rec(900, every_minutes=240))] == ["not started", "not started", "running", "successful", "stale", "disconnected", "failed", "successful", "disconnected"]


def test_switched_off_nothing_runs(tmp_path):
    world68(tmp_path)
    assert W.run(tmp_path, ticking(LOCK), {"V68_ENGINE": "off"}) == (None, None) and not (tmp_path/"v68/agents").exists()


def test_a_restart_goes_on_where_the_files_stand(tmp_path):
    world68(tmp_path)
    W.run(tmp_path, ticking(LOCK, .01), {})
    before = (tmp_path/"v68/decisions"/f"{DAY}.json").read_bytes()
    states, _ = W.run(tmp_path, ticking(LOCK + timedelta(minutes=3), .01), {})
    assert set(states) == {"data-collection", "named-pairs", "pair-selection"} and (tmp_path/"v68/decisions"/f"{DAY}.json").read_bytes() == before
    states, _ = W.run(tmp_path, ticking(LOCK + timedelta(minutes=12), .01), {})
    assert "result-settlement" in states and "independent-auditor" in states and "backtesting" not in states


def test_one_days_fault_does_not_cost_the_next_day(tmp_path, monkeypatch):
    decided(tmp_path)
    real = A.day_state
    monkeypatch.setattr(A, "day_state", lambda w, d: 1/0 if d == DAY else real(w, d))
    rec, _ = A.run_agent(A.Work(tmp_path, ticking(LOCK, .01), {}), "pair-selection")
    assert rec["status"] == "successful" and rec["evidence"]["days"][DAY]["state"] == "failed" and len(rec["evidence"]["days"]) == C.AHEAD + 1 and rec["problems"]


def test_the_long_look_waits_when_a_lock_is_near(tmp_path):
    world68(tmp_path, at=MIDNIGHT - timedelta(minutes=30))
    seen = []
    real = S.outlooks
    try:
        S.outlooks = lambda root, days, clock, s: seen.append(list(days)) or real(root, days, clock, s)
        rec, after = A.run_agent(A.Work(tmp_path, ticking(MIDNIGHT - timedelta(minutes=5), .01), {}), "pair-selection")
        assert seen == [[]] and after == MIDNIGHT and rec["evidence"]["days"][DAY]["state"] == "researching"
        _, after = A.run_agent(A.Work(tmp_path, ticking(MIDNIGHT - timedelta(minutes=25), .01), {}), "pair-selection")
        assert DAY in seen[1] and MIDNIGHT - timedelta(minutes=25) < after <= MIDNIGHT
    finally:
        S.outlooks = real


# ------------------------------------------------------------------ the independent check

def test_the_auditor_finds_what_was_changed(tmp_path):
    _, rec = decided(tmp_path)
    assert A.again(rec) == [] and A.again({**rec, "coverage": .2}) == ["the seal is broken"]
    import copy
    for what, change in {"line five gives up more": lambda x: x["lines"].__setitem__(4, ["7-7", "7-7"]), "the stated chance differs": lambda x: x.update(coverage=x["coverage"] + .001), "the first four lines differ": lambda x: x["lines"].__setitem__(0, ["4-4", "3-3"]),
                         "do not give the combined grid": lambda x: x["matches"][0]["engines"]["V67"][1].__setitem__(1, .3), "a time is out of order": lambda x: x["matches"][0].update(newest_receipt=x["first_kickoff"])}.items():
        x = copy.deepcopy(rec)
        change(x)
        assert any(what in f for f in A.again(reseal(x))), (what, A.again(reseal(x)))


def test_the_check_names_every_kind_of_damage(tmp_path):
    _, rec = decided(tmp_path)
    assert W.check(tmp_path) == []
    own = tmp_path/"v68/engines"/DAY/"midnight-V66.json"
    kept = own.read_bytes()
    own.write_text("{}")
    assert any("V66" in x for x in W.check(tmp_path))
    own.write_bytes(kept)
    C.write(tmp_path/"v68/skips"/f"{DAY}.json", C.seal({"day": DAY}))
    assert any("a forecast and a note" in x for x in W.check(tmp_path))
    (tmp_path/"v68/skips"/f"{DAY}.json").unlink()
    C.write(tmp_path/"v68/decisions"/f"{C.later(DAY, 1)}.json", rec)
    assert any("was changed" in x for x in W.check(tmp_path))
    with pytest.raises(SystemExit) as end:
        W.main(["--root", str(tmp_path), "--check"])
    assert end.value.code == 1


# ------------------------------------------------------------------ the collector

class Provider:
    def __init__(self, rows, at, used=1000, limit=75000, fail=()):
        self.rows, self.at, self.used, self.limit, self.fail, self.asked = {r["fixture_id"]: r for r in rows}, at, used, limit, fail, []

    def __call__(self, key, endpoint, params, **_):
        if endpoint == "/status":
            return {"data": {"requests": {"current": self.used, "limit_day": self.limit}, "subscription": {"active": True, "plan": "Ultra"}}, "metadata": {}}
        self.asked.append((endpoint, dict(params)))
        if endpoint in self.fail:
            raise OSError("down")
        meta = {"retrieved_at_utc": self.at.isoformat(), "fetched_at_utc": self.at.isoformat()}
        if endpoint != "/odds":
            return {"data": [], "metadata": meta}
        ids = [str(params["fixture"])] if "fixture" in params else list(self.rows)
        return {"data": [self.price(self.rows[i]) for i in ids], "metadata": meta}

    def price(self, r):
        books = []
        for n, (name, (scores, _)) in enumerate(price_lists(true_rates(int(r["home_team_id"]), int(r["away_team_id"])), seed=7).items()):
            books.append({"id": n, "name": name, "bets": [{"id": 10, "name": "Exact Score", "values": [{"value": f"{h}:{a}", "odd": str(p)} for (h, a), p in scores.items()]}]})
        return {"fixture": {"id": int(r["fixture_id"]), "date": r["kickoff_utc"], "timezone": "UTC"}, "update": (self.at - timedelta(minutes=5)).isoformat(), "league": {"id": 1, "name": r["league"], "season": 2026, "country": "Testland"}, "bookmakers": books}


def test_the_sweep_before_the_lock_asks_only_for_old_prices_and_keeps_them_to_itself(tmp_path):
    rows = world68(tmp_path, at=MIDNIGHT - timedelta(hours=4))
    for r in rows[:3]:
        prices(tmp_path, r, MIDNIGHT - timedelta(minutes=30))
    at = MIDNIGHT - timedelta(minutes=12)
    before = {p.name for p in (tmp_path/"v47_pro_five/odds/104").iterdir()}
    p = Provider(rows, at)
    got = Q.collect(tmp_path, at, {"API_FOOTBALL_KEY": "k"}, p)
    assert [e for e, _ in p.asked] == ["/odds"]*5 and got["sweeps"][f"{DAY} early"]["saved"] == 5 and got["sweeps"][f"{DAY} early"]["done"], got
    assert {x.name for x in (tmp_path/"v68/bookmakers/odds").iterdir()} == {r["fixture_id"] for r in rows[3:]} and {x.name for x in (tmp_path/"v47_pro_five/odds/104").iterdir()} == before
    assert Q.collect(tmp_path, at + timedelta(minutes=2), {"API_FOOTBALL_KEY": "k"}, p)["sent"] == 0 and len(p.asked) == 5
    assert S.decide(tmp_path, DAY, "midnight", ticking(LOCK), C.settings(tmp_path))[0] == "decided"
    ages = [m["quality"]["price_age_minutes"] for m in S.decision(tmp_path, DAY)["matches"]]
    assert max(ages) < 90


@pytest.mark.parametrize("env, provider, why", [({}, {}, "no provider key"), ({"API_FOOTBALL_KEY": "k"}, {"used": 74900}, "kept for official work"), ({"API_FOOTBALL_KEY": "k"}, {"used": 50000}, "kept for official work"), ({"API_FOOTBALL_KEY": "k"}, {"limit": None}, "not known")])
def test_without_a_key_or_room_nothing_is_asked(tmp_path, env, provider, why):
    rows = world68(tmp_path, at=MIDNIGHT - timedelta(hours=4))
    at = MIDNIGHT - timedelta(minutes=12)
    p = Provider(rows, at, **provider)
    got = Q.collect(tmp_path, at, env, p)
    assert p.asked == [] and got["sent"] == 0
    said = json.dumps(got)
    assert why in said, said


def test_v68s_own_allowance_ends(tmp_path):
    rows = world68(tmp_path, at=MIDNIGHT - timedelta(hours=4))
    at = MIDNIGHT - timedelta(minutes=12)
    C.write(tmp_path/"v68/usage"/f"{at.date().isoformat()}.json", {"day": at.date().isoformat(), "sent": Q.PER_DAY - 2, "by": {}})
    p = Provider(rows, at)
    got = Q.collect(tmp_path, at, {"API_FOOTBALL_KEY": "k"}, p)
    assert len(p.asked) == 2 and got["sent_today"] == Q.PER_DAY and not got["sweeps"][f"{DAY} early"]["done"]


def test_a_provider_that_is_down_stops_no_pass(tmp_path):
    rows = world68(tmp_path, at=MIDNIGHT - timedelta(minutes=14))
    at = MIDNIGHT - timedelta(minutes=12)
    for r in rows:
        prices(tmp_path, r, MIDNIGHT - timedelta(hours=2))
    rec, _ = A.run_agent(A.Work(tmp_path, ticking(at, .01), {"API_FOOTBALL_KEY": "secret-key"}, Provider(rows, at, fail=("/odds",))), "data-collection")
    assert rec["status"] == "successful" and (rec["problems"] or rec["requests"] == 0) and "secret-key" not in json.dumps(rec)


def test_before_a_moment_the_pair_gets_fresh_prices_absences_and_lineups(tmp_path):
    rows, rec = decided(tmp_path)
    at = C.utc(rec["first_kickoff"]) - timedelta(minutes=66)
    p = Provider(rows, at)
    got = Q.collect(tmp_path, at, {"API_FOOTBALL_KEY": "k"}, p)
    assert {e for e, _ in p.asked} == {"/odds", "/injuries", "/fixtures/lineups"} and got["sent"] == len(p.asked) <= 6 and {str(x["fixture"]) for _, x in p.asked} == {f["fixture_id"] for f in rec["fixtures"]}
    assert Q.needs(tmp_path, at + timedelta(minutes=1)) == [] and Q.next_sweep(tmp_path, at) is None or Q.next_sweep(tmp_path, at) > at


# ------------------------------------------------------------------ the database copy

HEALTH = {"last_copy": "2026-12-30T13:00:00+00:00", "delayed": False, "records": 40, "versions": 50, "missing": 0, "forecasts": 1, "without_rows": 0, "damaged": 0, "size": "146 MB"}


@pytest.mark.parametrize("change, state", [({}, "healthy"), ({"missing": 3}, "behind"), ({"delayed": True}, "behind"), ({"damaged": 1}, "damaged"), ({"last_copy": None}, "empty")])
def test_the_database_copy_is_shown_as_it_says(tmp_path, change, state):
    decided(tmp_path)
    get = lambda url, **_: type("R", (), {"raise_for_status": lambda self: None, "json": lambda self: {**HEALTH, **change}})()      # noqa: E731
    rec, _ = A.run_agent(A.Work(tmp_path, ticking(LOCK, .01), {"V68_DATABASE_HEALTH": "https://x.example/health"}, get=get), "data-integrity")
    note = C.read(tmp_path/"v68/database.json")
    assert rec["status"] == "successful" and note["state"] == state and note["records"] == 40 and state in rec["summary"]


def test_the_job_shows_githubs_identity_and_writes_it_nowhere(tmp_path):
    decided(tmp_path)
    asked = []

    def get(url, headers=None, **_):
        asked.append((url, headers))
        body = {"value": "SIGNED-IDENTITY"} if "actions" in url else HEALTH
        return type("R", (), {"raise_for_status": lambda self: None, "json": lambda self: body})()
    env = {"V68_DATABASE_HEALTH": "https://x.example/health", "ACTIONS_ID_TOKEN_REQUEST_URL": "https://actions.example/token?v=1", "ACTIONS_ID_TOKEN_REQUEST_TOKEN": "REQUEST-SECRET"}
    A.run_agent(A.Work(tmp_path, ticking(LOCK, .01), env, get=get), "data-integrity")
    assert asked == [("https://actions.example/token?v=1&audience=v68-health", {"Authorization": "Bearer REQUEST-SECRET"}), ("https://x.example/health", {"Authorization": "Bearer SIGNED-IDENTITY"})]
    for p in (tmp_path/"v68").rglob("*.json"):
        assert "SIGNED-IDENTITY" not in p.read_text() and "REQUEST-SECRET" not in p.read_text()


def test_a_database_that_is_away_stops_nothing_and_is_said(tmp_path):
    decided(tmp_path)
    tries = []

    def get(url, **_):
        tries.append(url)
        raise OSError("down")
    rec, _ = A.run_agent(A.Work(tmp_path, ticking(LOCK, .01), {"V68_DATABASE_HEALTH": "https://x.example/health"}, get=get), "data-integrity")
    note = C.read(tmp_path/"v68/database.json")
    assert rec["status"] == "successful" and len(tries) == 2 and note["state"] == "unreachable" and "GitHub still holds" in note["why"] and S.decision(tmp_path, DAY)
    A.run_agent(A.Work(tmp_path, ticking(LOCK, .01), {}, get=get), "data-integrity")
    assert len(tries) == 2


# ------------------------------------------------------------------ messages

def test_every_message_stays_a_dry_run_until_the_owner_names_a_place(tmp_path):
    decided(tmp_path)
    sent = []
    post = lambda url, json, timeout: sent.append((url, json)) or type("R", (), {"raise_for_status": lambda self: None})()       # noqa: E731
    for env in ({}, {"TELEGRAM_BOT_TOKEN": "TOKEN", "TELEGRAM_CHAT_ID": "1"}, {"V68_TELEGRAM": "send"}, {"V68_TELEGRAM": "send", "TELEGRAM_BOT_TOKEN": "TOKEN"}):
        got = T.run(tmp_path, LOCK + timedelta(minutes=5), env, post)
        assert sent == [] and got["sent"] == 0 and got["mode"] in ("dry run", "no destination")
    log = T.log(tmp_path)
    assert [r["kind"] for r in log if "lock" in r["id"]] == ["Testing prediction locked"] and T.LABEL in log[0]["text"] and all(r["state"] == "dry run" for r in log)
    # Named by the owner later: what was written as a dry run is not sent afterwards.
    T.run(tmp_path, LOCK + timedelta(minutes=9), {"V68_TELEGRAM": "send", "TELEGRAM_BOT_TOKEN": "TOKEN", "TELEGRAM_CHAT_ID": "1"}, post)
    assert sent == []


def test_a_message_is_sent_once_and_its_token_stands_nowhere(tmp_path):
    decided(tmp_path)
    env, sent = {"V68_TELEGRAM": "send", "TELEGRAM_BOT_TOKEN": "TOKEN-9", "TELEGRAM_CHAT_ID": "42"}, []

    def post(url, json, timeout):
        sent.append(json)
        if len(sent) == 1:
            raise OSError(url)
        return type("R", (), {"raise_for_status": lambda self: None})()
    T.run(tmp_path, LOCK + timedelta(minutes=5), env, post)
    T.run(tmp_path, LOCK + timedelta(minutes=5, seconds=30), env, post)
    assert len(sent) == 1
    for n in range(3):
        T.run(tmp_path, LOCK + timedelta(minutes=10 + n), env, post)
    assert len(sent) == 2 and sent[0]["text"] == sent[1]["text"] and all("TOKEN-9" not in p.read_text() for p in (tmp_path/"v68").rglob("*.json"))


# ------------------------------------------------------------------ the research file

def test_the_research_file_counts_only_what_was_known(tmp_path):
    rows, rec = decided(tmp_path)
    clock = ticking(LOCK + timedelta(minutes=1), .01)
    d = D.build(tmp_path, DAY, rec, clock)
    assert C.intact(d) and d["for"] == rec["sha256"] and d["influence_on_the_forecast"] == 0 and len(d["matches"]) == 2
    for m in d["matches"]:
        assert [k for k, x in m.items() if isinstance(x, dict) and "error" in x] == []
        for t in m["teams"]:
            assert set(t["last"]) == {"5", "10", "15", "20", "30", "50"} and t["last"]["5"]["matches"] == 5 and t["home"]["matches"] + t["away"]["matches"] <= 60
            assert t["last"]["20"]["won"] + t["last"]["20"]["drawn"] + t["last"]["20"]["lost"] == 20
        assert m["courses"]["draws"] >= 100_000 and m["courses"]["converged"] and len(m["score_models"]) == 6 and all(x["with_a_measurement"] == 0 and "xg" not in x for x in m["measured"])
        assert "weather, temperature, rain, wind, pitch" in m["not_collected"]
    known = [t["matches_known"] for m in d["matches"] for t in m["teams"]]
    finish(tmp_path, rows, {r["fixture_id"]: (5, 5) for r in rows}, MIDNIGHT + timedelta(hours=14))       # what comes later is not in it
    later = D.build(tmp_path, DAY, rec, clock)
    assert [t["matches_known"] for m in later["matches"] for t in m["teams"]] == known and later["matches"][0]["teams"] == d["matches"][0]["teams"]


def test_capped_prices_are_named():
    lists = {"Real": {(h, a): 5. + h + a/10 for h in range(5) for a in range(5)}, "Capped": {(h, a): min(5. + 40*h*a, 100.) for h in range(6) for a in range(6)}}
    got = D.capped(lists)
    assert set(got) == {"Capped"} and got["Capped"]["price"] == 100. and got["Capped"]["scores"] >= 5


# ------------------------------------------------------------------ publishing

@pytest.fixture
def clones(tmp_path):
    main, seed = tmp_path/"main.git", tmp_path/"seed"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(main))
    git(tmp_path, "clone", "-q", str(main), str(seed))
    put(seed/"data/v68/switch.json", {"mode": "shadow"})
    put(seed/"official.json", 1)
    git(seed, "checkout", "-q", "-B", "main")
    git(seed, "add", ".")
    git(seed, "commit", "-q", "-m", "start")
    git(seed, "push", "-q", "origin", "main")
    out = []
    for name in ("one", "two"):
        git(tmp_path, "clone", "-q", "file://" + str(main), str(tmp_path/name))
        for k, v in (("user.name", "t"), ("user.email", "t@example.com")):
            git(tmp_path/name, "config", k, v)
        out.append(tmp_path/name)
    return main, out


def show(main, path):
    return json.loads(git(main, "show", f"main:{path}"))


def test_the_first_forecast_on_main_stays_with_its_own_engines(clones, monkeypatch):
    main, places = clones
    monkeypatch.setattr(W.time, "sleep", lambda s: None)
    for at, who in zip(places, ("first", "second")):
        for name in ("decisions/2027-01-01", "slates/2027-01-01", "engines/2027-01-01/midnight-V65", "agents/pair-selection", f"reviews/{who}", "stages/2027-01-01/T-60", "engines/2027-01-01/T-60-V65", "helper/picks/2027-01-01", "helper/asks/2027-01-01/7-news-1", "helper/results/2027-01-01"):
            put(at/f"data/v68/{name}.json", {"by": who})
        put(at/"official.json", who)
        monkeypatch.chdir(at)
        assert W.publish()
    for name in ("decisions/2027-01-01", "slates/2027-01-01", "engines/2027-01-01/midnight-V65", "stages/2027-01-01/T-60", "engines/2027-01-01/T-60-V65", "reviews/first", "helper/picks/2027-01-01", "helper/asks/2027-01-01/7-news-1"):
        assert show(main, f"data/v68/{name}.json") == {"by": "first"}, name
    assert show(main, "data/v68/agents/pair-selection.json") == {"by": "second"} and show(main, "data/v68/reviews/second.json") == {"by": "second"} == show(main, "data/v68/helper/results/2027-01-01.json") and show(main, "official.json") == 1


def test_engine_answers_of_a_look_without_a_forecast_are_replaced(clones, monkeypatch):
    main, places = clones
    monkeypatch.setattr(W.time, "sleep", lambda s: None)
    for at, who in zip(places, ("first", "second")):
        put(at/"data/v68/engines/2027-01-01/midnight-V65.json", {"by": who})
        if who == "second":
            put(at/"data/v68/decisions/2027-01-01.json", {"by": who})
        monkeypatch.chdir(at)
        assert W.publish()
    assert show(main, "data/v68/engines/2027-01-01/midnight-V65.json") == {"by": "second"} == show(main, "data/v68/decisions/2027-01-01.json")


def test_a_dead_connection_loses_nothing(clones, monkeypatch):
    main, (one, _) = clones
    monkeypatch.setattr(W.time, "sleep", lambda s: None)
    monkeypatch.chdir(one)
    git(one, "remote", "set-url", "origin", "file:///nowhere")
    put(one/"data/v68/decisions/2027-01-01.json", {"by": "first"})
    assert not W.publish(tries=2) and (one/"data/v68/decisions/2027-01-01.json").exists()
    git(one, "remote", "set-url", "origin", "file://" + str(main))
    W.refresh()
    assert W.publish() and show(main, "data/v68/decisions/2027-01-01.json") == {"by": "first"}


def test_a_pass_that_changed_nothing_but_its_clock_is_published_only_now_and_then(clones, monkeypatch):
    main, (one, _) = clones
    monkeypatch.setattr(W.time, "sleep", lambda s: None)
    monkeypatch.chdir(one)
    report = {"agent": "pair-selection", "status": "successful", "summary": "researching", "started": "a", "finished": "b", "last_success": "b", "next_run": "c", "seconds": 1., "runs": 1}
    put(one/"data/v68/agents/pair-selection.json", report)
    assert W.publish() and W.worth_publishing(10_000) is False
    put(one/"data/v68/agents/pair-selection.json", {**report, "finished": "d", "started": "c", "last_success": "d", "next_run": "e", "runs": 2, "seconds": 2.})
    assert W.worth_publishing(60) is False and W.worth_publishing(W.HEARTBEAT + 1) is True
    put(one/"data/v68/agents/pair-selection.json", {**report, "summary": "locked", "runs": 3})
    assert W.worth_publishing(60) is True
    put(one/"data/v68/agents/pair-selection.json", report)
    put(one/"data/v68/decisions/2027-01-01.json", {"by": "first"})
    assert W.worth_publishing(0) is True


def test_no_hand_over_just_before_a_timed_step():
    assert W.may_stop(None, 0) and W.may_stop(3600, 0) and not W.may_stop(600, 0) and not W.may_stop(600, 1400) and W.may_stop(600, 1600)
    assert W.pause(None) == W.PAUSE and W.pause(7200) == W.PAUSE and W.pause(900) == W.PAUSE and W.pause(20) == 22 and W.pause(-5) == 15


def test_only_a_lock_holds_a_run_back_not_the_next_look_at_an_open_day(tmp_path):
    """Seen live on 30 December: a look at an open day is always near, so every run stayed 25 minutes too long and passed every minute."""
    world68(tmp_path, at=MIDNIGHT - timedelta(minutes=30))
    at = MIDNIGHT - timedelta(hours=3)
    _, after = W.run(tmp_path, ticking(at, .01), {}, only=["data-collection", "pair-selection"])
    assert after < MIDNIGHT - timedelta(hours=2) and W.next_lock(tmp_path, at) == MIDNIGHT - Q.BEFORE
    S.decide(tmp_path, DAY, "midnight", ticking(LOCK), C.settings(tmp_path))
    first, late = C.utc(S.decision(tmp_path, DAY)["first_kickoff"]), LOCK + timedelta(minutes=5)
    A.run_agent(A.Work(tmp_path, ticking(late, .01), {}), "pair-selection")
    assert W.next_lock(tmp_path, late) == first - timedelta(minutes=120)
    assert W.next_lock(tmp_path/"nothing", late) == C.midnight(C.later(DAY, 1)) - Q.BEFORE        # without any record: the next midnight


def test_the_words_never_promise_a_win():
    from pathlib import Path
    text = " ".join(re.findall(r'"([^"\n]*)"', "\n".join(p.read_text(encoding="utf-8") for p in Path(W.__file__).parent.glob("v68_*.py")))).casefold()
    for word in ("guaranteed", "sure win", "100% certain", "can't lose", "cannot lose"):
        assert word not in text
    assert np.isfinite(1) and NAMING and answer
