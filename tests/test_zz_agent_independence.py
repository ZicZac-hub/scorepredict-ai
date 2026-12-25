"""End-to-end checks for process isolation, independent review and future-only research."""
from datetime import timedelta
import json
from threading import Barrier
from unittest.mock import patch

import pytest

from test_zz_agents import NOW, final, grid, leg, orch, pick, record, save
import zz_agents as Z
import zz_agent_learning as learning
import zz_agent_research as R
import zz_agent_worker as worker
from zz_agent_tools import Permanent


def test_all_seven_start_before_any_finish_and_survive_a_dead_worker(tmp_path):
    barrier = Barrier(7, timeout=8)
    def invoke(packet, env, limit):
        barrier.wait()
        if packet["task"]["agent"] == "zz-scores":
            raise TimeoutError("stalled")
        return {"out": {"summary": "done"}, "issues": []}
    tasks = {a: (a,k,m,o,t) for a,k,m,o,t in Z.SCHEDULE}
    with patch.object(worker, "invoke", invoke):
        o = orch(tmp_path, schedule=tuple(tasks.values()))
        report = o.tick(independent=True)
    assert report["ran"] == 7 and len(o.results) == 6
    assert len(o.queue["open"]) == 1 and o.queue["open"][0]["agent"] == "zz-scores"
    assert o.queue["open"][0]["attempts"] == 1
    assert Z.status_of("zz-scores", o.state, o.queue, NOW) == "failed"
    assert o.state["orchestrator"]["independent"]


def test_one_real_worker_and_manual_scope(tmp_path):
    plan = (("zz-data", "freshness", 15, 0, 45), ("zz-audit", "settlement", 5, 0, 45))
    o = orch(tmp_path, schedule=plan)
    assert o.tick(independent=True, only="zz-audit")["tasks"] == [("zz-audit", "settlement", "done")]
    assert set(o.state["slots"]) == {"zz-audit.settlement"} and not o.queue["open"]
    assert not o.tick(independent=True, only="zz-audit")["ran"]
    assert o.tick(independent=True, only="zz-audit", force=True)["ran"] == 1


def test_worker_access_is_task_specific():
    keys = {"GH_TOKEN": "a", "API_FOOTBALL_KEY": "b", "OPENAI_API_KEY": "c", "DATABASE_URL": "d"}
    for agent, kind in Z.HANDLERS:
        passed = set(worker.worker_env(agent, kind, keys)) & set(keys)
        assert passed == ({"API_FOOTBALL_KEY"} if (agent, kind) in (("zz-data", "fetch_finals"), ("zz-data", "players")) else
                          {"GH_TOKEN"} if kind in ("restart_job", "workflows") else
                          {"OPENAI_API_KEY"} if (agent, kind) == ("zz-news", "search") else set())


def test_old_live_loop_only_signals_late_scheduler(tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    with patch.object(Z.subprocess, "run") as run:
        run.return_value.returncode = 0
        assert Z.main(["--root", str(tmp_path), "--tick", "--executor", "live-loop"]) == 0
        assert run.call_args.args[0] == ["gh", "workflow", "run", "zz-agents.yml", "--ref", "main"]
    assert not (tmp_path / "zz_agents").exists()


def test_unavailable_is_visible_even_when_another_task_passes(tmp_path):
    o = orch(tmp_path, {("zz-data", "x"): lambda c: (_ for _ in ()).throw(Z.Unavailable("missing key")),
                        ("zz-data", "y"): lambda c: {"summary": "done"}})
    o.add("zz-data", "x", key="a")
    o.add("zz-data", "y", key="b")
    o.save()
    o.tick()
    assert Z.status_of("zz-data", o.state, o.queue, NOW) == "unavailable"
    assert Z.control_centre(tmp_path, NOW)["agents"][0]["problem"].endswith("missing key")


def test_recovery_requests_share_a_budget(tmp_path):
    o = orch(tmp_path)
    for sender in ("zz-data", "zz-audit"):
        o.ask(sender, "zz-data", "fetch_finals", "overdue finals")
    assert len(o.queue["open"]) == 1


def test_each_role_learns_and_only_requests_bounded_diagnostics(tmp_path):
    o = orch(tmp_path)
    assert {name.split(".")[0] for name in learning.SIGNALS} == set(Z.AGENTS)
    for name, (path, direction, floor, other, kind, _) in learning.SIGNALS.items():
        for n in range(9):
            m = 1.0 if n < 8 else 1.0 + direction*floor*2
            for part in reversed(path.split(".")):
                m = {part: m}
            learning.observe(name, m, o.state, NOW.isoformat(), o.ask)
        mem = o.state["agents"][name.split(".")[0]]["learning"]
        assert mem["baseline"] == 1.0 and mem["follow_up"] == other
        assert o.queue["open"][-1]["kind"] == kind
        assert kind not in ("fetch_finals", "restart_job")


def examples():
    rows = []
    for i in range(6):
        at = NOW - timedelta(days=6-i)
        for j in range(50):
            rows.append((str(at.date()), at, at+timedelta(hours=3), [.1,.3,.2], f"{i}-{j}"))
    return rows


def test_walk_forward_never_leaks_future_results_or_late_corrections():
    rows = examples()
    report = R.estimate(rows)
    assert report["status"] == "trial_ready" and report["validation_games"] == 200
    assert report["folds"][0]["weights"] == (0, 1, 0)
    date, at, _, p, key = rows[0]
    rows[0] = date, at, NOW, p, key
    assert R.estimate(rows)["folds"][0]["train"] == 149
    assert R.estimate(rows[:199])["status"] == "collecting"
    assert R.estimate([(d,t,r,[.5,.1,.2],k) for d,t,r,_,k in rows])["status"] == "keep_baseline"


def test_reviewer_recomputes_and_rejects_a_tampered_fit(tmp_path):
    proposal = dict(R.estimate(examples()), as_of=NOW.isoformat())
    ctx = Z.Context(orch(tmp_path), "zz-audit", {"from": "zz-scores", "payload": {"report": proposal}})
    with patch.object(R, "sample", return_value=examples()):
        assert R.replicate(ctx)["metrics"]["eligible"]
        proposal["gain"] += .5
        assert not R.replicate(ctx)["metrics"]["eligible"]
        ctx.task["from"] = "zz-audit"
        with pytest.raises(Permanent):
            R.replicate(ctx)


def trial_context(root, now=NOW):
    day = "2026-12-20"
    ko = (NOW + timedelta(hours=1)).isoformat()
    q = grid(1,0)
    for i in range(2,7):
        q[i][0] += .02
        q[1][0] -= .02
    legs = [dict(leg(fid, ko=ko), **{key: q for key in R.GRIDS}) for fid in ("10","11")]
    body = pick(legs=legs, at=(NOW-timedelta(minutes=4)).isoformat())
    body.pop("record_sha256")
    body.update(status="frozen", prospective=True, decision_cutoff_utc=(NOW-timedelta(minutes=5)).isoformat())
    save(root, f"v52_sets/{day}.json", record(body))
    o = orch(root, now=now)
    fit = {"status":"trial_ready", "through":"2026-12-19", "weights":[0,1,0], "sample_id":"fitted",
           "last_receipt": (NOW-timedelta(hours=2)).isoformat(), "as_of": (NOW-timedelta(hours=1)).isoformat()}
    o.results["zz-scores.fit"] = {"metrics": fit}
    o.results["zz-audit.replicate"] = {"at": (NOW-timedelta(minutes=55)).isoformat(), "metrics": dict(fit, eligible=True)}
    return Z.Context(o, "zz-pairs", {})


def test_trial_is_write_once_and_needs_two_verified_finals(tmp_path):
    ctx = trial_context(tmp_path)
    original = ctx.base / "v52_sets/2026-12-20.json"
    src = original.read_bytes()
    assert "locked" in R.issue_trial(ctx)
    path = ctx.o.base / "trials/2026-12-20.json"
    first = path.read_bytes()
    assert len({tuple(x) for x in json.loads(first)["lines"]}) == 5
    assert "waiting" in R.issue_trial(ctx) and path.read_bytes() == first and original.read_bytes() == src
    assert R.inspect_trials(ctx)["metrics"]["pending"] == 1
    ctx.now = NOW+timedelta(hours=4)
    for fid in ("10", "11"):
        item = final(fid,1,0,ko=(NOW+timedelta(hours=1)).isoformat())
        item["verified_at_utc"] = (NOW+timedelta(hours=3)).isoformat()
        save(tmp_path, f"results/{fid}.json", item)
    result = R.inspect_trials(ctx)["metrics"]
    assert result["verified"] == result["wins"] == result["official_wins"] == 1
    path.write_text(json.dumps({**json.loads(first), "lines": []}))
    assert R.inspect_trials(ctx)["metrics"]["invalid"] == 1


def test_no_retroactive_trial_or_unapproved_fit(tmp_path):
    ctx = trial_context(tmp_path, NOW+timedelta(hours=1))
    assert "waiting" in R.issue_trial(ctx)
    ctx.now = NOW
    ctx.o.results["zz-audit.replicate"]["metrics"]["sample_id"] = "other"
    assert "awaiting" in R.issue_trial(ctx)
    assert not (ctx.o.base / "trials").exists()


def test_an_early_miss_is_pending_until_the_other_match_finishes(tmp_path):
    import v49_dc_challenger as v49
    import website_prediction_archive as archive
    r = pick(legs=[dict(leg(fid), provider="API-Football") for fid in ("10","11")])
    save(tmp_path, "v50_big_sets/2026-12-20.json", r)
    finals = {("API-Football", "10"): final("10", 0, 2)}
    rows, invalid = v49._grade_dir(tmp_path, "v50_big_sets", NOW, finals)
    assert not invalid and rows[0]["actual_scores"] == ["0-2", None]
    assert rows[0]["status"] == "pending" and rows[0]["five"]["hit"] is False
    rows[0]["status"] = "verified"  # simulate cached output from the old grader
    save(tmp_path, "status.json", {"v50_record": {"big": {"rows": rows}}})
    view = archive.archive(tmp_path, now=NOW, finals=finals)
    assert len(view["rows"]) == 2
    assert all(row["status"] == "pending" and row["hit"] is None for row in view["rows"])
    assert all(t["losses"] == 0 and t["pending"] == 1 for t in view["summaries"])
    finals["API-Football","11"] = final("11", 0, 2)
    rows, _ = v49._grade_dir(tmp_path, "v50_big_sets", NOW, finals)
    assert rows[0]["status"] == "verified" and rows[0]["five"]["hit"] is False
