"""The five-minute decision window must always be checked, and only the agents' files published."""
from datetime import timedelta
import subprocess

import pytest

import v59_owner_pair as owner
import website_routing as routing
import zz_agent_watch as W
from test_zz_agent_v57 import D, DAY, KO, NOW, PATH, base, lineups, pool, quotes, save, write  # noqa: F401
from zz_agent_tools import read


@pytest.fixture
def v58(monkeypatch):
    monkeypatch.setattr(routing, "V58_FROM_DAY", DAY)
    monkeypatch.setattr(routing, "V58_START_UTC", (NOW - timedelta(days=1)).isoformat())


class Clock:
    """Time moves only when the watch sleeps, or by ``cost`` for each check."""

    def __init__(self, now):
        self.now, self.slept = now, []

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.slept.append(seconds)
        self.now += timedelta(seconds=max(seconds, 1))


def run(root, start, *, lock_at=None, cost=20, fail=0):
    clock, seen = Clock(start), {"asked": [], "published": 0, "confirmed": 0, "refreshed": 0}
    def ask(_):
        seen["asked"].append(clock.now)
        clock.now += timedelta(seconds=cost)
        if len(seen["asked"]) <= fail:
            raise RuntimeError("no answer")
        if lock_at and clock.now >= lock_at:
            write(D.folder(root) / "decisions" / (DAY + ".json"), {"status": "frozen"})
        return True
    def count(name):
        def go(*_):
            seen[name] += 1
            return True
        return go
    out = W.watch(root, clock=clock, sleep=clock.sleep, ask=ask, refresh=count("refreshed"),
                  confirm=count("confirmed"), publish=count("published"),
                  state=lambda *_: "OFFICIALLY_LOCKED")          # the stub file stands for a valid lock
    return out, seen


def test_the_window_follows_the_days_own_rule(pool, v58, monkeypatch):
    opens, closes, first, day = W.next_window(pool, NOW)
    assert (KO - opens, KO - closes, first, day) == (25*D.MINUTE, 20*D.MINUTE, KO, DAY)
    monkeypatch.setattr(routing, "V58_FROM_DAY", "2027-01-01")
    assert KO - W.next_window(pool, NOW)[0] == 45*D.MINUTE


def test_a_run_before_the_window_stays_and_locks(pool, v58):
    start = KO - 40*D.MINUTE
    out, seen = run(pool, start, lock_at=KO - 24*D.MINUTE)
    assert out["watched"] and out["locked"] and out["published"] and seen["confirmed"] == 1
    assert seen["asked"][0] >= KO - 25*D.MINUTE and out["checks"] <= 3


def test_a_lock_is_published_even_when_other_steps_fail(pool, v58):
    clock, sent = Clock(KO - 24*D.MINUTE), []
    def ask(_):
        write(D.folder(pool) / "decisions" / (DAY + ".json"), {"status": "frozen"})
        raise RuntimeError("the worker died after writing")
    def confirm(_):
        assert sent == [1]                                    # the lock is already on its way
        raise RuntimeError("the audit is busy")
    out = W.watch(pool, clock=clock, sleep=clock.sleep, refresh=lambda: None, ask=ask, confirm=confirm,
                  publish=lambda _: sent.append(1) or True, state=lambda *_: "LOCALLY_SAVED")
    assert out["locked"] and out["published"] and sent == [1] and out["failed"] == 2 and out["checks"] == 0


def test_every_part_of_the_window_is_checked_until_the_deadline(pool, v58):
    out, seen = run(pool, KO - 26*D.MINUTE, fail=1)
    gaps = [b - a for a, b in zip(seen["asked"], seen["asked"][1:])]
    assert max(gaps) <= timedelta(seconds=70) and len(seen["asked"]) >= 4 and out["failed"] == 1
    assert max(seen["asked"]) < KO - 20*D.MINUTE and not out["locked"] and seen["published"] == 1


def test_nothing_happens_far_away_decided_or_too_late(pool, v58):
    assert not run(pool, KO - 50*D.MINUTE)[0]["watched"]
    assert W.next_window(pool, KO - 20*D.MINUTE) is None
    write(D.folder(pool) / "decisions" / (DAY + ".json"), {"status": "frozen"})
    assert W.next_window(pool, KO - 30*D.MINUTE) is None


def test_a_named_day_waits_for_the_named_matches_only(pool, v58, monkeypatch):
    names = [{"home_team_id": str(2*i), "away_team_id": str(2*i+1), "home_team": f"Team {2*i}", "away_team": f"Team {2*i+1}"}
             for i in (5, 6)]
    monkeypatch.setattr(owner, "PAIRS", {DAY: {"asked": NOW.isoformat(), "games": tuple(names)}})
    assert W.next_window(pool, NOW) is None                       # matches 1 and 2 are not the named ones
    later = KO + timedelta(hours=1)
    save(pool, 5, big=False, ko=later)
    save(pool, 6, big=False, ko=later + 15*D.MINUTE)
    assert W.next_window(pool, NOW)[2] == later


def test_one_real_check_locks_through_the_queue(pool, v58, monkeypatch):
    """The window's own request goes to zz-pairs and leaves a run record for the window monitor."""
    import zz_agents as Z
    asked = []
    def workers(self, only, deadline):
        done = [t for t in self.ready(only)]
        for t in done:
            asked.append((t["agent"], t["kind"]))
            self.queue["open"].remove(t)
        return [(t["agent"], t["kind"], "done") for t in done]
    monkeypatch.setattr(Z.Orchestrator, "run_workers", workers)
    assert W.ask(pool) and asked == [("zz-pairs", "five_select")]
    assert read(pool / "zz_agents" / "queue.json")["open"] == []


def sh(cwd, *args):
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True).stdout


def test_publish_keeps_the_live_loops_work_and_sends_only_agent_files(tmp_path, monkeypatch):
    hub, mine, loop = tmp_path / "hub.git", tmp_path / "mine", tmp_path / "loop"
    sh(tmp_path, "git", "init", "-q", "--bare", "-b", "main", str(hub))
    for place in (mine, loop):
        sh(tmp_path, "git", "clone", "-q", str(hub), str(place))
        sh(place, "git", "config", "user.name", "t")
        sh(place, "git", "config", "user.email", "t@example.com")
    write(loop / "data/v47_pro_five/a.json", {"v": 1})
    write(loop / "data/zz_agents/state.json", {"v": 1})
    sh(loop, "git", "checkout", "-q", "-B", "main"); sh(loop, "git", "add", "-A"); sh(loop, "git", "commit", "-qm", "one")
    sh(loop, "git", "push", "-q", "origin", "main")
    sh(mine, "git", "fetch", "-q"); sh(mine, "git", "checkout", "-q", "-B", "main", "origin/main")
    write(loop / "data/v47_pro_five/a.json", {"v": 2})
    sh(loop, "git", "commit", "-qam", "two"); sh(loop, "git", "push", "-q", "origin", "main")
    monkeypatch.setattr(W, "HERE", mine)
    write(mine / "data/zz_agents/exact_five_big/decisions/x.json", {"locked": True})
    W.refresh()
    assert read(mine / "data/v47_pro_five/a.json") == {"v": 2}
    assert read(mine / "data/zz_agents/exact_five_big/decisions/x.json") == {"locked": True}
    write(mine / "data/v47_pro_five/b.json", {"stray": True})
    write(mine / "data/v47_pro_five/results/9.json", {"final": "fetched here"})
    before = W.code_of("HEAD")
    assert W.publish(mine / "data")
    names = sh(hub, "git", "ls-tree", "-r", "--name-only", "main").split()
    assert "data/zz_agents/exact_five_big/decisions/x.json" in names and "data/v47_pro_five/b.json" not in names
    assert '"v": 2' in sh(hub, "git", "show", "main:data/v47_pro_five/a.json")
    assert "data/v47_pro_five/results/9.json" in names                    # a final cost a request: it is kept
    assert W.code_of("HEAD") == before                                    # data alone is never a release
    sh(loop, "git", "pull", "-q", "--rebase", "origin", "main")
    (loop / "engine.py").write_text("x = 1\n")
    sh(loop, "git", "add", "-A"); sh(loop, "git", "commit", "-qm", "code"); sh(loop, "git", "push", "-q", "origin", "main")
    W.refresh()
    assert W.code_of("FETCH_HEAD") != before


# ------------------------------------------------------------------ pass after pass (owner, 23 Dec 2026)

def keep(root, clock, minutes, *, cost=12, newer_after=None, arrive=None, fail_pass=None, **extra):
    seen = {"work": [], "published": [], "refreshed": 0}
    def refresh():
        seen["refreshed"] += 1
        if arrive == seen["refreshed"]:
            write(root / "v47_pro_five/results/77.json", {})
    def code(ref):
        return ["new"] if ref != "HEAD" and newer_after and seen["refreshed"] > newer_after else ["old"]
    def work(_, also):
        seen["work"].append((clock.now, also))
        clock.now += timedelta(seconds=cost)
        if fail_pass == len(seen["work"]):
            raise RuntimeError("a worker died")
    def publish(_):
        seen["published"].append(clock.now)
        return True
    calls = {"publish": publish, "watch": lambda _: pytest.fail("no window is near"), **extra}
    out = W.keep_working(root, clock.now + timedelta(minutes=minutes), clock=clock, sleep=clock.sleep, refresh=refresh,
                         code=code, work=work, **calls)
    return out, seen


def test_one_pass_follows_the_other_without_a_gap(tmp_path):
    out, seen = keep(tmp_path, Clock(NOW), 30, fail_pass=3)
    starts = [at for at, _ in seen["work"]]
    assert max(b - a for a, b in zip(starts, starts[1:])) <= timedelta(seconds=W.PASS + 1) and out["passes"] >= 55
    assert out["failed"] == 1 and out["ended"] == "time"                  # one failed pass does not end the run
    sent = seen["published"]
    assert max(b - a for a, b in zip([NOW, *sent], sent)) <= timedelta(minutes=5)      # well inside the live loop's 12
    assert all(also == W.PICK for _, also in seen["work"])


def test_a_slow_pass_is_followed_at_once(tmp_path):
    clock = Clock(NOW)
    keep(tmp_path, clock, 10, cost=95)
    assert max(clock.slept) == 0


def test_a_new_final_starts_the_research_in_the_same_pass(tmp_path):
    _, seen = keep(tmp_path, Clock(NOW), 5, arrive=4)
    assert [i for i, (_, also) in enumerate(seen["work"], 1) if also == W.PICK + W.LEARN] == [4]
    from zz_agent_tasks import HANDLERS
    assert set(W.PICK + W.LEARN) <= set(HANDLERS)


def test_newer_code_ends_the_run_so_the_release_can_start(tmp_path):
    out, seen = keep(tmp_path, Clock(NOW), 290, newer_after=2)
    assert out["ended"] == "newer code" and len(seen["work"]) == 2 and len(seen["published"]) == 1


def test_a_decision_window_goes_to_the_watch(pool, v58):
    clock, windows = Clock(KO - 27*D.MINUTE), []
    def watch(_):
        windows.append(clock.now)
        clock.now = KO - 20*D.MINUTE
        return {"state": "OFFICIALLY_LOCKED", "day": DAY}
    out, seen = keep(pool, clock, 12, watch=watch)
    assert out["windows"] == 1 and abs(windows[0] - (KO - 25*D.MINUTE)) <= timedelta(seconds=W.PASS + 1)
    assert any(at > windows[0] for at, _ in seen["work"])                 # and the work goes on afterwards


def test_scheduled_checks_do_not_push_out_the_answers_agents_look_up(tmp_path):
    import zz_agents as Z
    handlers = {("zz-data", "five_inputs"): lambda c: {"summary": "ok"}, ("zz-audit", "five_results"): lambda c: {"summary": "ok"}}
    o = Z.Orchestrator(tmp_path, now=NOW, env={}, handlers=handlers, schedule=())
    o.ask("zz-pairs", "zz-audit", "five_results", "once")
    o.save()
    for _ in range(3*Z.KEEP_CLOSED):
        o.tick(also=[("zz-data", "five_inputs")])
    assert o.ask("zz-pairs", "zz-audit", "five_results", "once") is None and len(o.queue["closed"]) == Z.KEEP_CLOSED + 1


def test_the_workflow_hands_over_and_never_overlaps():
    from pathlib import Path
    text = (Path(W.__file__).parent / ".github/workflows/zz-agents.yml").read_text(encoding="utf-8")
    assert "cancel-in-progress: false" in text and "group: zz-agents" in text
    after = text.split("- name: Start the next run")[1]
    assert "success()" in after and "waiting" in after and "vars.ZZ_CONTINUOUS != 'false'" in after
    limit = int(text.split("timeout-minutes: ")[1].split()[0])
    assert "'290'" in text and 290 + 25 < limit <= 360


def test_a_named_pairs_prices_are_asked_for_often_from_eight_hours_before_the_lock():
    lock = owner.midnight("2026-12-24")
    assert owner._price_wait(lock, lock - timedelta(hours=7)) == owner.PRICES_LATE == timedelta(minutes=12)
    assert owner._price_wait(lock, lock - timedelta(hours=9)) == owner.PRICES_EARLY


def test_the_agents_never_put_an_old_nightly_report_back(tmp_path, monkeypatch):
    """24 and 25 Dec 2026: the nightly tests were replaced by the agents' older copy minutes after they were saved."""
    hub, mine, night = tmp_path / "hub.git", tmp_path / "mine", tmp_path / "night"
    sh(tmp_path, "git", "init", "-q", "--bare", "-b", "main", str(hub))
    for place in (mine, night):
        sh(tmp_path, "git", "clone", "-q", str(hub), str(place))
        sh(place, "git", "config", "user.name", "t")
        sh(place, "git", "config", "user.email", "t@example.com")
    report = "data/zz_agents/research/v59.json"
    write(night / report, {"night": 1})
    write(night / "data/zz_agents/state.json", {"v": 1})
    sh(night, "git", "checkout", "-q", "-B", "main"); sh(night, "git", "add", "-A"); sh(night, "git", "commit", "-qm", "one")
    sh(night, "git", "push", "-q", "origin", "main")
    sh(mine, "git", "fetch", "-q"); sh(mine, "git", "checkout", "-q", "-B", "main", "origin/main")
    write(night / report, {"night": 2})
    sh(night, "git", "commit", "-qam", "two"); sh(night, "git", "push", "-q", "origin", "main")
    monkeypatch.setattr(W, "HERE", mine)
    write(mine / "data/zz_agents/state.json", {"v": 2})
    assert W.publish(mine / "data")
    assert '"night": 2' in sh(hub, "git", "show", "main:" + report)
    assert '"v": 2' in sh(hub, "git", "show", "main:data/zz_agents/state.json")
    write(night / report, {"night": 3})
    sh(night, "git", "pull", "-q", "--rebase", "--autostash", "origin", "main")
    sh(night, "git", "commit", "-qam", "three"); sh(night, "git", "push", "-q", "origin", "main")
    W.refresh()
    assert read(mine / report) == {"night": 3}                            # the agents read the newest one
