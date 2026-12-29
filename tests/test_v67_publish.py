"""Two overlapping passes and one repository: main never gets a second decision, and nothing but data/v67 is sent."""
import json
import subprocess

import pytest

import v67_worker as W


def git(at, *args):
    return subprocess.run(("git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args), cwd=at, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def clones(tmp_path):
    main = tmp_path / "main.git"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(main))
    seed = tmp_path / "seed"
    git(tmp_path, "clone", "-q", str(main), str(seed))
    (seed / "data/v67").mkdir(parents=True)
    (seed / "data/v67/switch.json").write_text('{"mode": "shadow"}')
    (seed / "official.json").write_text("1")
    git(seed, "checkout", "-q", "-B", "main")
    git(seed, "add", ".")
    git(seed, "commit", "-q", "-m", "start")
    git(seed, "push", "-q", "origin", "main")
    out = []
    for name in ("one", "two"):
        git(tmp_path, "clone", "-q", "--depth", "1", "file://" + str(main), str(tmp_path / name))
        for k, v in (("user.name", "t"), ("user.email", "t@example.com")):
            git(tmp_path / name, "config", k, v)
        out.append(tmp_path / name)
    return main, out


def put(at, name, value):
    path = at / "data/v67" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


def show(main, path):
    return json.loads(git(main, "show", f"main:{path}"))


def test_the_first_decision_on_main_stays(clones, monkeypatch):
    main, (one, two) = clones
    monkeypatch.setattr(W.time, "sleep", lambda s: None)
    for at, who in ((one, "first"), (two, "second")):
        put(at, "decisions/2026-12-31.json", {"by": who})
        put(at, "agents/zz-pairs.json", {"by": who})
        put(at, f"reviews/{who}.json", {"by": who})
        (at / "official.json").write_text(who)
        monkeypatch.chdir(at)
        assert W.publish()
    assert show(main, "data/v67/decisions/2026-12-31.json") == {"by": "first"}
    assert show(main, "data/v67/agents/zz-pairs.json") == {"by": "second"} and show(main, "data/v67/reviews/first.json") and show(main, "data/v67/reviews/second.json")
    assert git(main, "show", "main:official.json") == "1"                       # nothing outside its folder was sent
    assert json.loads((two / "data/v67/decisions/2026-12-31.json").read_text()) == {"by": "first"}


def test_nothing_new_is_no_commit(clones, monkeypatch):
    main, (one, _) = clones
    before = git(main, "rev-parse", "main")
    monkeypatch.chdir(one)
    assert W.publish() and git(main, "rev-parse", "main") == before


def test_a_dead_connection_loses_nothing(clones, monkeypatch):
    main, (one, _) = clones
    monkeypatch.setattr(W.time, "sleep", lambda s: None)
    monkeypatch.chdir(one)
    git(one, "remote", "set-url", "origin", "file:///nowhere")
    put(one, "decisions/2026-12-31.json", {"by": "first"})
    assert not W.publish(tries=2) and (one / "data/v67/decisions/2026-12-31.json").exists()
    git(one, "remote", "set-url", "origin", "file://" + str(main))
    W.refresh()
    put(one, "agents/a.json", {})
    assert W.publish() and show(main, "data/v67/decisions/2026-12-31.json") == {"by": "first"}


def test_a_run_does_not_hand_over_just_before_a_lock():
    assert W.may_stop(None, 0) and W.may_stop(3600, 0) and not W.may_stop(600, 0) and not W.may_stop(600, 1400) and W.may_stop(600, 1600)
    assert W.pause(None) == W.PAUSE and W.pause(7200) == W.PAUSE and W.pause(900) == W.NEAR and W.pause(20) == 22 and W.pause(-5) == 20
