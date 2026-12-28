"""The ten agents: queue, recovery, limits, checks on frozen picks, and how they are wired in."""
from datetime import datetime, timedelta, timezone
import fcntl
import hashlib
import json
from pathlib import Path
import re
import tempfile
import time
from unittest.mock import patch

import pytest

import zz_agent_tasks as T
import zz_agent_tools as tools
import zz_agents as Z

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 20, 9, 0, tzinfo=timezone.utc)


def orch(root, handlers=None, now=NOW, schedule=(), **kw):
    return Z.Orchestrator(root, now=now, env=kw.pop("env", {}), handlers=handlers or Z.HANDLERS, schedule=schedule, **kw)


def rows(root):
    return [json.loads(x) for p in sorted((Path(root) / "zz_agents" / "runs").glob("*.jsonl")) for x in p.read_text().splitlines()]


def record(body):
    return {**body, "record_sha256": T.digest(body)}


def leg(fid, home="1", away="2", ko="2026-12-19T13:00:00+00:00"):
    return {"fixture_id": fid, "home_team_id": home, "away_team_id": away, "home_team": "H" + fid, "away_team": "A" + fid, "kickoff_utc": ko}


def pick(day="2026-12-20", lines=None, at="2026-12-19T12:00:00+00:00", legs=None):
    lines = lines or [("1-0", "0-0"), ("1-1", "0-0"), ("0-0", "0-0"), ("1-0", "1-0"), ("1-1", "1-0")]
    five = [{"score1": a, "score2": b} for a, b in lines]
    return record({"sydney_date": day, "predicted_at_utc": at, "fixtures": legs or [leg("10"), leg("11")],
                   "five": {"lines": five, "estimated_coverage": .1}, "ten": {"lines": five, "estimated_coverage": .2}})


def final(fid, h, a, status="FT", basis="regulation", ko="2026-12-19T13:00:00+00:00"):
    return {"provider": "API-Football", "fixture_id": fid, "home_team_id": "1", "away_team_id": "2", "home_goals": h,
            "away_goals": a, "status": status, "score_basis": basis, "evidence_version": 2, "kickoff_utc": ko,
            "verified_at_utc": "2026-12-19T15:00:00+00:00"}


def save(root, name, obj):
    path = Path(root) / "v47_pro_five" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj))
    return path


# ------------------------------------------------------------------ queue

def test_every_agent_has_a_schedule_and_a_handler():
    assert {a for a, *_ in Z.SCHEDULE} == set(Z.AGENTS) and len(Z.AGENTS) == 10
    assert all((a, k) in Z.HANDLERS for a, k, *_ in Z.SCHEDULE)


def test_one_run_per_period_even_when_ticks_overlap(tmp_path):
    ran = []
    H = {("zz-data", "x"): lambda c: ran.append(c.now) or {"summary": "ok"}}
    plan = (("zz-data", "x", 15, 0, 5),)
    for minute in (0, 4, 8, 12, 16):
        orch(tmp_path, H, NOW + timedelta(minutes=minute), plan).tick()
    assert len(ran) == 2                                    # 09:00 and 09:15 periods
    orch(tmp_path, H, NOW + timedelta(hours=5), plan).tick()
    assert len(ran) == 3                                    # a long gap is one run, not twenty


def test_failure_is_retried_later_then_given_up(tmp_path):
    def broken(ctx):
        raise RuntimeError("provider said no")
    H = {("zz-data", "x"): broken}
    o = orch(tmp_path, H); o.add("zz-data", "x", key="k"); o.save(); o.tick()
    assert orch(tmp_path, H).tick()["ran"] == 0              # not before its waiting time
    orch(tmp_path, H, NOW + timedelta(minutes=5)).tick()
    last = orch(tmp_path, H, NOW + timedelta(minutes=30)); last.tick()
    assert [r["outcome"] for r in rows(tmp_path)] == ["retry", "retry", "failed"]
    assert last.state["agents"]["zz-data"]["failed"] == 1 and not last.queue["open"]
    assert Z.status_of("zz-data", last.state, last.queue, NOW + timedelta(minutes=31)) == "failed"


def test_recovery_after_a_failure_clears_the_status(tmp_path):
    calls = []

    def flaky(ctx):
        calls.append(1)
        if len(calls) == 1:
            raise ConnectionError("reset")
        return {"summary": "fine"}
    H = {("zz-data", "x"): flaky}
    o = orch(tmp_path, H); o.add("zz-data", "x", key="k"); o.save(); o.tick()
    o = orch(tmp_path, H, NOW + timedelta(minutes=5)); o.tick()
    assert Z.status_of("zz-data", o.state, o.queue, NOW + timedelta(minutes=6)) == "completed"


def test_one_agent_failing_does_not_stop_the_others(tmp_path):
    def broken(ctx):
        raise ValueError("bad")
    H = {("zz-data", "x"): broken, ("zz-audit", "y"): lambda c: {"summary": "ok"}}
    o = orch(tmp_path, H); o.add("zz-data", "x", key="1"); o.add("zz-audit", "y", key="2"); o.save()
    assert o.tick()["ran"] == 2 and o.state["agents"]["zz-audit"]["completed"] == 1


def test_permanent_and_unavailable_are_not_retried(tmp_path):
    def permanent(ctx):
        raise tools.Permanent("never")

    def unavailable(ctx):
        raise tools.Unavailable("no key")
    H = {("zz-data", "p"): permanent, ("zz-data", "u"): unavailable}
    o = orch(tmp_path, H); o.add("zz-data", "p", key="1"); o.add("zz-data", "u", key="2"); o.save(); o.tick()
    assert [r["outcome"] for r in rows(tmp_path)] == ["failed", "unavailable"]
    assert o.state["agents"]["zz-data"]["completed"] == 0     # "could not run" is never counted as done


def test_a_task_that_hangs_is_stopped(tmp_path):
    H = {("zz-data", "x"): lambda c: time.sleep(5)}
    with patch.dict(Z.TIMEOUTS, {("zz-data", "x"): 1}):
        o = orch(tmp_path, H); o.add("zz-data", "x", key="k"); o.save()
        t0 = time.monotonic(); o.tick()
    assert time.monotonic() - t0 < 3 and "TaskTimeout" in rows(tmp_path)[0]["error"]


def test_a_task_whose_job_died_runs_again(tmp_path):
    H = {("zz-data", "x"): lambda c: {"summary": "ok"}}
    o = orch(tmp_path, H); task = o.add("zz-data", "x", key="k")
    task.update(status="running", attempts=1, lease_until=(NOW + timedelta(minutes=2)).isoformat()); o.save()
    assert orch(tmp_path, H).tick()["ran"] == 0              # still leased to the other job
    orch(tmp_path, H, NOW + timedelta(minutes=3)).tick()
    o = orch(tmp_path, H, NOW + timedelta(minutes=10)); o.tick()
    assert o.state["agents"]["zz-data"]["completed"] == 1


def test_two_ticks_at_once_never_both_run(tmp_path):
    o = orch(tmp_path, {("zz-data", "x"): lambda c: {}}); o.add("zz-data", "x", key="k"); o.save()
    name = hashlib.sha256(str(o.base.resolve()).encode()).hexdigest()[:16]
    with (Path(tempfile.gettempdir()) / f"zz_agents_{name}.lock").open("w") as held:
        fcntl.flock(held, fcntl.LOCK_EX)
        assert o.tick() == {"ran": 0, "skipped": "another tick is running"}


def test_agents_ask_each_other_and_do_not_repeat(tmp_path):
    H = {("zz-audit", "a"): lambda c: c.ask("zz-data", "b", "match 7", {"id": 7}) and {"summary": "asked"},
         ("zz-data", "b"): lambda c: {"summary": f"looked at {c.payload['id']}"}}
    o = orch(tmp_path, H); o.add("zz-audit", "a", key="1"); o.save(); o.tick()
    assert o.state["messages"][0] | {"at": 0} == {"at": 0, "from": "zz-audit", "to": "zz-data", "about": "match 7", "task": "b",
                                                  "outcome": "done", "answer": "looked at 7"}
    o = orch(tmp_path, H, NOW + timedelta(hours=1)); o.add("zz-audit", "a", key="2"); o.save(); o.tick()
    assert len(o.state["messages"]) == 1


def test_an_issue_closes_when_the_check_no_longer_finds_it(tmp_path):
    bad = [True]
    H = {("zz-data", "x"): lambda c: bad[0] and c.issue("late", "a", "late", "zz-data") or {}}
    o = orch(tmp_path, H); o.add("zz-data", "x", key="1"); o.save(); o.tick()
    assert Z.control_centre(tmp_path, NOW)["issues"][0]["text"] == "late"
    bad[0] = False
    o.add("zz-data", "x", key="2"); o.save(); o.tick()
    assert Z.control_centre(tmp_path, NOW)["issues"] == []


def test_agents_page_translates_internal_roles_without_editing_saved_messages(tmp_path):
    o = orch(tmp_path)
    answers = ["V52 series (includes challenger days) won 2 of 13", "V52 challenger is locked"]
    o.state["messages"] = [{"answer": answer, "outcome": "done"} for answer in answers]
    o.save()
    path = tmp_path / "zz_agents" / "state.json"
    before = path.read_bytes()

    view = Z.control_centre(tmp_path, NOW)
    assert [m["answer"] for m in view["messages"]] == [
        "Comparison model is locked", "engine series (includes days tested for comparison) won 2 of 13"
    ]
    assert path.read_bytes() == before


def test_agents_translate_legacy_shadow_cards_and_replies(tmp_path):
    o = orch(tmp_path)
    o.state["agents"]["zz-update"]["last_result"] = "V66 shadow · {'locked': True, 'errors': None}"
    o.state["agents"]["zz-data"]["last_result"] = "V66 shadow · {'raw_dates': 6, 'fixtures': 587, 'errors': {}, 'collector': {"
    o.state["messages"] = [{"answer": "V66 shadow · {'state': 'scanned', 'written': [", "outcome": "done"}]
    o.save()
    before = (tmp_path / "zz_agents" / "state.json").read_bytes()
    view = Z.control_centre(tmp_path, NOW)
    cards = {a["id"]: a["last_result"] for a in view["agents"]}
    assert cards["zz-update"] == "Shadow research · Daily lock saved"
    assert cards["zz-data"] == "Shadow research · 587 fixtures across 6 dates"
    assert view["messages"][0]["answer"] == "Shadow research · Scan recorded"
    assert (tmp_path / "zz_agents" / "state.json").read_bytes() == before
    assert "needs review" in Z.plain("V66 shadow · {'locked': False, 'errors': 'TimeoutError'}")
    assert Z.plain("V66 shadow · Daily lock pending") == "engine shadow · Daily lock pending"


def test_refresh_from_older_builder_translates_shadow_reports(tmp_path, monkeypatch):
    import matchday_site as site

    (tmp_path / "website_build.py").touch()
    # A previous builder replaced the version with "engine" but left the raw report.
    agents = {"agents": [{"last_result": "engine shadow · {'locked': True, 'errors': None}"}],
              "messages": [{"answer": "engine shadow · {'state': 'scanned', 'written': ["}]}
    monkeypatch.setattr(site, "_build_beside", lambda code, what: {"agents": agents, "prediction_archive": {}})
    monkeypatch.setattr(site, "_HISTORY", {"busy": True, "view": None})
    view = site._build_from(tmp_path / "data")["agents"]
    assert view["agents"][0]["last_result"] == "Shadow research · Daily lock saved"
    assert view["messages"][0]["answer"] == "Shadow research · Scan recorded"


def test_the_website_shows_no_engine_names(tmp_path):
    assert set(T.JOB_NAMES) == set(T.JOBS) and set(T.SERIES) == set(T.FROZEN_DIRS)

    def broken(ctx):
        raise tools.Permanent("V52.5 failed on v52_sets/2026-12-20.json")
    o = orch(tmp_path, {("zz-data", "x"): broken}); o.add("zz-data", "x", key="k"); o.save(); o.tick()
    shown = json.dumps(Z.control_centre(tmp_path, NOW))
    assert "engine failed" in shown and not re.search(r"\bv\d", shown, re.I)


def test_keys_never_reach_the_records(tmp_path):
    def leak(ctx):
        raise RuntimeError("url?key=SECRETVALUE123")
    o = orch(tmp_path, {("zz-data", "x"): leak}, env={"API_FOOTBALL_KEY": "SECRETVALUE123"})
    o.add("zz-data", "x", key="k"); o.save(); o.tick()
    assert all("SECRETVALUE123" not in p.read_text() for p in (tmp_path / "zz_agents").rglob("*.json*"))


# ------------------------------------------------------------------ status

def test_no_records_means_offline_for_all(tmp_path):
    view = Z.control_centre(tmp_path, NOW)
    assert not view["available"] and {a["status"] for a in view["agents"]} == {"offline"}


def test_a_planned_run_is_not_evidence_of_work(tmp_path):
    o = orch(tmp_path, schedule=Z.SCHEDULE); o.schedule_due(); o.save()
    assert {a["status"] for a in Z.control_centre(tmp_path, NOW)["agents"]} == {"offline"}


def test_status_goes_from_finished_to_waiting_to_offline(tmp_path):
    H = {("zz-data", "x"): lambda c: {"summary": "ok"}}
    o = orch(tmp_path, H); o.add("zz-data", "x", key="k"); o.save(); o.tick()
    at = lambda m: Z.status_of("zz-data", o.state, o.queue, NOW + timedelta(minutes=m))  # noqa: E731
    assert (at(5), at(40), at(200)) == ("completed", "idle", "offline")


# ------------------------------------------------------------------ frozen picks and results

def settle(root, now=NOW):
    o = orch(root, now=now); o.add("zz-audit", "settlement", key="k"); o.save(); o.tick()
    return o, {i["code"]: i for i in o.state["issues"].values() if i["status"] == "open"}


def test_a_changed_frozen_pick_is_caught_even_with_a_new_fingerprint(tmp_path):
    path = save(tmp_path, "v52_sets/2026-12-20.json", pick())
    assert settle(tmp_path)[1] == {}
    path.write_text(json.dumps(pick(lines=[("2-1", "0-0"), ("1-1", "0-0"), ("0-0", "0-0"), ("1-0", "1-0"), ("1-1", "1-0")])))
    assert "changed" in settle(tmp_path)[1]
    assert "changed" in settle(tmp_path, NOW + timedelta(hours=1))[1]      # the first fingerprint stays
    path.unlink()
    assert "missing" in settle(tmp_path)[1]


def test_unreadable_fingerprints_are_never_replaced(tmp_path):
    save(tmp_path, "v52_sets/2026-12-20.json", pick()); settle(tmp_path)
    (tmp_path / "zz_agents" / "frozen.json").write_text("<<<<<<<")
    o, _ = settle(tmp_path)
    assert o.state["agents"]["zz-audit"]["failed"] == 1
    assert (tmp_path / "zz_agents" / "frozen.json").read_text() == "<<<<<<<"


def test_settlement_uses_the_ninety_minute_score(tmp_path):
    save(tmp_path, "v52_sets/2026-12-20.json", pick())
    save(tmp_path, "results/10.json", final("10", 1, 1, "PEN")); save(tmp_path, "results/11.json", final("11", 0, 0, "AET"))
    o, issues = settle(tmp_path)
    assert not issues and o.results["zz-audit.settlement"]["metrics"]["official"] == {"wins": 1, "settled": 1}
    save(tmp_path, "results/11.json", final("11", 0, 1, "AET", "after_extra_time"))
    o, issues = settle(tmp_path)
    assert "result_basis" in issues and o.results["zz-audit.settlement"]["metrics"]["pending"] == 1


def test_wrong_teams_moved_match_and_published_difference(tmp_path):
    save(tmp_path, "v52_sets/2026-12-20.json", pick())
    save(tmp_path, "results/10.json", final("10", 1, 0))
    save(tmp_path, "results/11.json", {**final("11", 0, 0), "home_team_id": "99"})
    assert "teams" in settle(tmp_path)[1]
    save(tmp_path, "results/11.json", {**final("11", 0, 0, ko="2026-12-19T16:00:00+00:00"), "verified_at_utc": "2026-12-19T18:00:00+00:00"})
    assert settle(tmp_path)[0].results["zz-audit.settlement"]["metrics"]["void"] == 1
    save(tmp_path, "results/11.json", final("11", 0, 0))
    save(tmp_path, "v52/status.json", {"record": {"official_five": [{"day": "2026-12-20", "hit": False}]}})
    assert "settlement" in settle(tmp_path)[1]


def test_a_final_later_called_void_no_longer_counts(tmp_path):
    save(tmp_path, "v52_sets/2026-12-20.json", pick())
    save(tmp_path, "results/10.json", final("10", 1, 0)); save(tmp_path, "results/11.json", final("11", 0, 0))
    save(tmp_path, "void/11.json", {"provider": "API-Football", "fixture_id": "11", "status": "AWD", "original_kickoff_utc": "2026-12-19T13:00:00+00:00",
                                    "recorded_at_utc": "2026-12-19T18:00:00+00:00"})
    assert settle(tmp_path)[0].results["zz-audit.settlement"]["metrics"]["void"] == 1
    save(tmp_path, "result_corrections/10.json", {"fixture_id": "10", "history": [
        {"from": "1-0", "to": "void", "confirmed_at_utc": "2026-12-19T20:00:00+00:00"}]})
    assert "10" not in T.raw_finals(tmp_path, NOW)[0]


def test_official_pick_rules():
    assert T.pick_faults(pick(), "2026-12-20") == []
    assert T.pick_faults(pick(lines=[("1-0", "0-0")] * 5), "2026-12-20")
    assert T.pick_faults(pick(lines=[(f"{i}-0", "0-0") for i in range(10)]), "2026-12-20")
    assert T.pick_faults(pick(at="2026-12-19T13:00:00+00:00"), "2026-12-20")
    assert T.pick_faults(pick(legs=[leg("10"), leg("10")]), "2026-12-20")


def test_a_missed_lock_is_reported(tmp_path):
    save(tmp_path, "v52/status.json", {"scan": {"days": {"2026-12-21": {"status": "preview", "locks_at_utc": "2026-12-20T08:00:00+00:00"}}}})
    H = {**Z.HANDLERS, ("zz-data", "freshness"): lambda c: {}}
    o = orch(tmp_path, H); o.add("zz-pairs", "daily_pick", key="k"); o.save(); o.tick()
    assert any(i["code"] == "missed_lock" for i in o.state["issues"].values()) and o.state["messages"][0]["to"] == "zz-data"


# ------------------------------------------------------------------ model research

def grid(h, a, p=.5):
    rest = (1 - p) / 120
    return [[p if (i, j) == (h, a) else rest for j in range(11)] for i in range(11)]


def games(n_days, per_day, good):
    out = []
    for d in range(n_days):
        for _ in range(per_day):
            out.append((f"2026-{1 + d // 28:02d}-{1 + d % 28:02d}", "L", (1, 0), {"prices": grid(1, 0, .3), "earlier": grid(1, 0, .3), "live": grid(1, 0, good)}))
    return out


def review(tmp_path, sample, sender="zz-scores"):
    o = orch(tmp_path); o.add("zz-audit", "review", key=f"r{sender}", sender=sender, subject="live over prices",
                              payload={"better": "live", "worse": "prices"}); o.save()
    with patch.object(T, "frozen_games", return_value=sample):
        o.tick()
    return o


def test_a_small_sample_is_never_a_proven_improvement(tmp_path):
    o = review(tmp_path, games(8, 80, .5))
    assert o.state["reviews"][-1]["decision"] == "more_data" and Z.control_centre(tmp_path, NOW)["improvements"] == []


def test_enough_unseen_games_can_be_supported_but_change_nothing(tmp_path):
    row = review(tmp_path, games(30, 40, .5)).state["reviews"][-1]
    assert row["decision"] == "supported" and row["by"] != row["from"] and row["changes_the_live_model"] is False
    assert review(tmp_path / "b", games(30, 40, .2)).state["reviews"][-1]["decision"] == "rejected"


def test_nobody_reviews_their_own_claim(tmp_path):
    o = review(tmp_path, games(30, 40, .5), sender="zz-audit")
    assert o.state["reviews"] == [] and o.state["agents"]["zz-audit"]["failed"] == 1


def test_scores_are_measured_against_what_happened():
    m = T.measure([("d", "L", (0, 0), {"live": grid(0, 0)}), ("d", "L", (2, 1), {"live": grid(0, 0)})], "live")
    assert (m["top_score_hits"], m["win_draw_lose_hits"], m["kinds"]["0-0"]["happened"]) == (1, 1, 1)
    assert T.at_most(0, [.1, .1]) == pytest.approx(.81) and T.wilson(0, 13)[0] == 0


# ------------------------------------------------------------------ allowance and jobs

def test_a_used_up_allowance_keeps_finals_already_received(tmp_path):
    import website_fast_results as W
    from api_football import ProviderQuotaError
    due = [(str(i), leg(str(i))) for i in range(40)]
    exc = ProviderQuotaError("no"); exc.quota_kind = "daily"
    answer = {"data": [{"fixture": {"id": 3}, "teams": {"home": {"id": 1}, "away": {"id": 2}}}]}
    replies = iter([answer, exc])

    def request(*a, **k):
        reply = next(replies)
        if isinstance(reply, Exception):
            raise reply
        return reply
    with patch.object(W.V, "_results", return_value={}), patch.object(W.W, "due_results", return_value=(due, [])), \
            patch.object(W.W, "accept_result", return_value=True) as kept:
        out = W.collect(tmp_path, now=NOW, key="k", request=request)
    assert out == {"checked": 40, "stored": 1, "voided": 0, "paused": "daily"} and kept.call_count == 1


def test_fetching_finals_without_key_or_allowance_is_not_a_success(tmp_path):
    o = orch(tmp_path); o.add("zz-data", "fetch_finals", key="1"); o.save(); o.tick()
    with patch("website_fast_results.collect", return_value={"checked": 3, "stored": 0, "voided": 0, "paused": "daily"}):
        o.env["API_FOOTBALL_KEY"] = "abcdefgh"; o.add("zz-data", "fetch_finals", key="2"); o.save(); o.tick()
    assert o.state["agents"]["zz-data"]["unavailable"] == 2 and o.state["agents"]["zz-data"]["completed"] == 0


def run(result, hours=0, status="completed"):
    return {"status": status, "conclusion": result, "created_at": (NOW - timedelta(hours=hours)).isoformat(), "html_url": "u", "name": "Job"}


def test_a_failed_collector_is_restarted_once(tmp_path):
    sent = []

    def api(ctx, path, body=None):
        if body:
            sent.append((path, body)); return {}
        return {"workflow_runs": [run("failure"), run("success", 1)] if path.startswith("prematch") else [run("success")]}
    with patch.object(T, "github", api):
        for i, minutes in enumerate((0, 10)):
            o = orch(tmp_path, now=NOW + timedelta(minutes=minutes)); o.add("zz-update", "workflows", key=str(i)); o.save(); o.tick()
    assert sent == [("prematch-evidence.yml/dispatches", {"ref": "main", "inputs": {"recovery_light": "true"}})]
    assert any(i["code"] == "job_failed" for i in o.state["issues"].values())


def test_a_job_that_keeps_failing_is_reported_not_hammered(tmp_path):
    with patch.object(T, "github", lambda c, p, b=None: {"workflow_runs": [run("failure")] * 4}):
        o = orch(tmp_path); o.add("zz-update", "workflows", key="1"); o.save(); o.tick()
    assert o.state["dispatches"] == [] and any(i["level"] == "fail" for i in o.state["issues"].values())


def test_only_listed_jobs_can_be_started(tmp_path):
    with patch.object(T, "github", side_effect=AssertionError("must not be called")):
        for job in ("deploy-pwa.yml", "v47-pro-five.yml", None):
            o = orch(tmp_path); o.add("zz-update", "restart_job", key=str(job), payload={"job": job}); o.save(); o.tick()
    assert o.state["agents"]["zz-update"]["failed"] == 3


# ------------------------------------------------------------------ wiring

def test_the_agents_have_their_own_scheduler_and_publisher():
    loop = (ROOT / "scripts/v47_live_loop.sh").read_text()
    assert "zz_agents.py --tick --executor live-loop" in loop
    assert "git add data/zz_agents/" not in loop and "git checkout -q -- data/zz_agents" not in loop
    assert loop.index("v52_live.py") < loop.index("zz_agents.py --tick")
    flow = (ROOT / ".github/workflows/zz-agents.yml").read_text()
    assert "--if-stale" not in flow and "*/5 * * * *" in flow
    assert "--start-all" in flow and "cancel-in-progress: false" in flow
    assert flow.index("python -m pytest") < flow.index("--start-all")


def publish_backup(tmp_path, loop_first, *, release=False):
    """Run the backup job's own publish step against real repositories."""
    import subprocess
    text = (ROOT / ".github/workflows/zz-agents.yml").read_text()
    step = text[text.index("- name: Publish the agents"):]
    script = "\n".join(x[10:] for x in step[step.index("run: |") + 7:].splitlines())

    def sh(code, cwd):
        return subprocess.run(["bash", "-e", "-c", code], cwd=cwd, capture_output=True, text=True, timeout=60,
                              env={"PATH": "/usr/bin:/bin:/usr/local/bin", "HOME": str(tmp_path), "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                                   "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})
    made = sh("""git init -q --bare -b main o.git; git clone -q o.git a; cd a
        mkdir -p data/zz_agents data/v47_pro_five/{results,result_waits,odds}
        echo 1 > data/zz_agents/state.json; echo 1 > data/v47_pro_five/results/1.json
        echo 1 > data/v47_pro_five/result_waits/9.json; echo 1 > data/v47_pro_five/odds/5.json
        git checkout -q -B main; git add .; git commit -qm first; git push -q origin main; git clone -q ../o.git ../b""", tmp_path)
    assert made.returncode == 0, made.stderr
    if loop_first:
        queue = "" if loop_first == "finals" else "echo loop > data/zz_agents/state.json;"
        assert sh(queue + """echo loop > data/v47_pro_five/results/2.json; echo loop > data/v47_pro_five/odds/7.json
            git add .; git commit -qm loop; git push -q origin HEAD:main""", tmp_path / "b").returncode == 0
    sh("""echo backup > data/zz_agents/state.json; echo backup > data/v47_pro_five/results/2.json
        echo backup > data/v47_pro_five/results/3.json; echo backup > data/v47_pro_five/result_waits/9.json
        echo touched > data/v47_pro_five/odds/5.json; echo created > data/v47_pro_five/odds/7.json""", tmp_path / "a")
    out = sh(("export GITHUB_EVENT_NAME=push\n" if release else "") + script, tmp_path / "a")
    show = lambda f: sh(f"git show main:data/{f}", tmp_path / "o.git").stdout.strip()  # noqa: E731
    return out, {f: show(f) for f in ("zz_agents/state.json", "v47_pro_five/results/2.json", "v47_pro_five/results/3.json",
                                      "v47_pro_five/result_waits/9.json", "v47_pro_five/odds/5.json", "v47_pro_five/odds/7.json")}


def test_the_backup_job_publishes_its_records(tmp_path):
    out, main = publish_backup(tmp_path, loop_first=False)
    assert out.returncode == 0, out.stderr
    assert list(main.values()) == ["backup", "backup", "backup", "backup", "1", ""]   # unrelated files are left alone


def test_the_backup_job_gives_way_but_keeps_new_finals(tmp_path):
    out, main = publish_backup(tmp_path, loop_first=True)
    assert out.returncode == 0, out.stderr
    assert list(main.values()) == ["loop", "loop", "backup", "1", "1", "loop"]


def test_result_collision_retains_all_agent_reports(tmp_path):
    out, main = publish_backup(tmp_path, loop_first="finals", release=True)
    assert out.returncode == 0, out.stderr
    assert list(main.values()) == ["backup", "loop", "backup", "1", "1", "loop"]


def test_concurrent_agent_writer_cannot_claim_a_successful_release(tmp_path):
    out, main = publish_backup(tmp_path, loop_first=True, release=True)
    assert out.returncode != 0 and "Another writer" in out.stdout
    assert list(main.values()) == ["loop", "loop", "backup", "1", "1", "loop"]


def test_both_publishers_keep_the_same_summary_reports():
    import reconcile_capture_conflicts as R
    text = re.search(r"reports='(.+)'", (ROOT / "scripts/rebase_keep_reports.sh").read_text()).group(1)
    pattern = re.compile(text)
    names = {n.split("/")[-2] if n.endswith("status.json") else n for n in R.REPORT_EXACT if pattern.match(n)}
    wanted = {"data/prospective_ledger/comparison.json", "data/benchmark/summary.json", "data/diagnostics/result_backfill.json",
              *(f"data/accuracy_diagnosis/{n}.json" for n in ("scoreline_calibration", "v8_v25_matched", "v25_freeze_monitor", "v25_five_double_frontier")),
              *re.findall(r"v\d\d_\w+", text.split("|(")[1])}
    assert names == wanted


def test_no_workflow_pushes_without_a_retry():
    for path in (ROOT / ".github/workflows").glob("*.yml"):
        text = path.read_text()
        if re.search(r"^\s+(if )?git push", text, re.M):
            assert "for attempt in" in text, path.name


def test_the_site_sends_each_match_once_and_gets_it_back():
    import matchday_site as M
    a, b = {"id": "1", "won": True}, {"id": "2", "won": False}
    odd = {"id": "2", "won": None}
    data = {"highlight_games": [a, b], "games": [a, odd], "outcome_results": [{**a, "outcome": "win", "correct": True}]}
    out = M._compact(data)
    assert out["games"] == ["1", odd] and out["outcome_results"] == [["1", "win", True]]
    assert data["games"][0] is a and M._compact({"error": True}) == {"error": True}
