"""Exercise the real queue and its keyless follow-only recovery without contacting GitHub."""
from datetime import timedelta

import pytest

from test_zz_agents import NOW, orch, run
import zz_agent_tasks as jobs
from zz_agent_tools import write


def setup(tmp_path, monkeypatch, runs, mode="shadow", checked=None):
    dispatches = []
    write(tmp_path / "v64/switch.json", {"mode": mode})
    if checked is not None:
        write(tmp_path / "v64/status.json", {"checked_at": checked.isoformat()})

    def api(ctx, path, body=None):
        if body is not None:
            dispatches.append((path, body))
            return {}
        return {"workflow_runs": runs if path.startswith(jobs.SHADOW_JOB) else [dict(run("success"), created_at=ctx.now.isoformat())]}

    monkeypatch.setattr(jobs, "github", api)
    return dispatches


def check(root, at=NOW, direct=False):
    o = orch(root, now=at)
    if direct:
        o.add("zz-update", "restart_job", key=str(at), payload={"job": jobs.SHADOW_JOB})
    else:
        o.add("zz-update", "workflows", key=str(at))
    o.save()
    o.tick()
    assert not o.state["agents"]["zz-update"]["failed"]
    return o


def test_missing_cron_follow_only_with_recheck_and_cooldown(tmp_path, monkeypatch):
    runs = [run("success", 2)]
    sent = setup(tmp_path, monkeypatch, runs)
    check(tmp_path)
    check(tmp_path, NOW + timedelta(minutes=15))
    assert sent == [(jobs.SHADOW_JOB + "/dispatches", {"ref": "main", "inputs": {"task": "follow"}})]
    # A second silent slot is eligible even before the normal six-hour duplicate timeout.
    check(tmp_path, NOW + timedelta(minutes=60))
    assert len(sent) == 2
    runs.insert(0, run(None, 0, "in_progress"))
    check(tmp_path, NOW + timedelta(minutes=120), direct=True)
    assert len(sent) == 2


@pytest.mark.parametrize("mode,runs,last", [
    ("off", [run("success", 3)], None),
    ("bad", [run("success", 3)], None),
    ("shadow", [run("success", 3)], NOW - timedelta(minutes=32)),
    ("shadow", [dict(run("success", 3), run_started_at=NOW.isoformat())], None),
    ("shadow", [run("success", .5)], None),
    ("shadow", [run("failure", 2)]*3, None),
    ("shadow", [run("skipped", 3), run("success", 4)], None),
    ("shadow", [run("cancelled", 3), run("success", 4)], None),
    ("shadow", [run(None, 2, "queued"), run("success", 4)], None),
    ("shadow", [], None),
])
def test_recovery_does_not_wake_disabled_busy_or_current_worker(tmp_path, monkeypatch, mode, runs, last):
    sent = setup(tmp_path, monkeypatch, runs, mode, last)
    check(tmp_path)
    check(tmp_path, NOW+timedelta(seconds=3), direct=True)
    assert sent == []


def test_failed_job_still_has_six_restart_limit(tmp_path, monkeypatch):
    requests = setup(tmp_path, monkeypatch, [run("failure", 1), run("success", 2)])
    for i in range(7):
        check(tmp_path, NOW+timedelta(hours=i), direct=True)
    assert len(requests) == 6


def test_new_report_rechecks_stale_agents_once_mid_run(tmp_path):
    import zz_agent_watch as watch
    from test_zz_agent_watch import Clock

    clock = Clock(NOW)
    seen, publications = [], []
    old = (NOW - timedelta(hours=3)).isoformat()
    write(tmp_path / "zz_agents/results.json", {
        "zz-scores.five_fit": {"metrics": {"engine_check": {"state": "unavailable", "as_of": old}}},
        "zz-design.five_display": {"metrics": {"engine_check": {"state": "checked", "as_of": old}}}})
    write(tmp_path / "v64/comparison.json", {"checked_at": old})

    def refresh():
        if len(seen) == 1:
            write(tmp_path / "v64/comparison.json", {"checked_at": clock.now.isoformat()})

    out = watch.keep_working(tmp_path, NOW + timedelta(minutes=2), clock=clock, sleep=clock.sleep,
                             refresh=refresh, code=lambda ref: "same", work=lambda root, jobs: seen.append(jobs),
                             publish=lambda root: publications.append(len(seen)) or True)
    assert out["failed"] == 0 and publications[0] == 2
    assert [i for i, tasks in enumerate(seen) if ("zz-scores", "five_fit") in tasks] == [1]
    assert all(("zz-design", "five_display") not in tasks for tasks in seen)


def test_owner_window_keeps_worker_ready_despite_a_delayed_schedule(tmp_path, monkeypatch):
    import v64_comparison as pair
    from test_v64_worker import DAY, KO, MIN, PAIR, fixture, listing
    monkeypatch.setattr("v65_early.nomination", lambda day, root=None: PAIR if day == DAY else None)
    listing(tmp_path, fixture("5"), fixture("6"))
    opens = pair.owner.lock_opens(DAY, KO)
    assert not pair.near_decision(tmp_path, opens - 91*MIN)
    assert pair.near_decision(tmp_path, opens - 90*MIN)
    assert pair.near_decision(tmp_path, opens + MIN)
    assert not pair.near_decision(tmp_path, KO)
