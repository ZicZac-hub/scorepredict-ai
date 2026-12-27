"""The permanent archive: nothing lost, nothing doubled, nothing rewritten, engines apart, public site unaffected."""
import gzip
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import archive_admin_ui as page
from archive_tools import history, integrity, keep_fresh, status, versions

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 27, 3, tzinfo=timezone.utc)


def git(cwd, *args, date=None):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    if date:
        env.update(GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
    return subprocess.run(["git", *args], cwd=cwd, env=env, check=True, capture_output=True, text=True).stdout.strip()


def save(repo, name, value):
    path = Path(repo) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value if isinstance(value, str) else json.dumps(value))


def commit(repo, text, date=None):
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", text, date=date)
    return git(repo, "rev-parse", "HEAD")


def final(n, home=2, away=1, at="2026-12-20T18:00:00+00:00", **more):
    return {"provider": "API-Football", "score_basis": "regulation", "fixture_id": str(n), "kickoff_utc": "2026-12-20T15:00:00+00:00", "home_team": "A",
            "away_team": "B", "home_team_id": "1", "away_team_id": "2", "home_goals": home, "away_goals": away, "status": "FT", "verified_at_utc": at, **more}


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    save(root, "data/v47_pro_five/results/100.json", final(100))
    save(root, "data/v47_pro_five/v51/cache_live/team_1_2026.json", {
        "fetched_at_utc": "2026-12-21T00:00:00+00:00", "params": {"team": 1, "season": 2026}, "names": {"1": "A", "2": "B", "3": "C"},
        "games": [["100", "2026-12-20T15:00:00+00:00", "1", "2", 2, 1, 39], ["101", "2026-12-13T15:00:00+00:00", "3", "1", 0, 0, 39],
                  ["102", "2027-05-01T15:00:00+00:00", "1", "3", 1, 0, 39]], "halftime": {"100": [1, 0]}})
    save(root, "data/v47_pro_five/v51/evidence/100/lineups_20261220T140000Z.json",
         {"fixture_id": "100", "seen_at_utc": "2026-12-20T14:00:00+00:00", "teams": {"home": {"formation": "4-4-2", "ids": ["9"], "names": ["X"]}}})
    save(root, "data/v64/matched/official/2026-12-28.json", {"day": "2026-12-28", "made": "2026-12-27T01:00:00+00:00", "v64": [["1-0", "1-1"]]})
    save(root, "data/zz_agents/results.json", {"zz-audit.accuracy": {"at": "2026-12-27T01:00:00+00:00", "summary": "3 checked", "metrics": {"n": 3}}})
    commit(root, "first")
    return root


def run(repo, folder, now=NOW):
    return history.run(repo, folder, now, log=lambda *_: None)


def rows(folder, dataset):
    return list(history.Store(folder, NOW).rows(dataset))


# ------------------------------------------------------------------ data

def test_matches_are_joined_once_with_what_each_source_knew(repo, tmp_path):
    run(repo, tmp_path / "a")
    got = {r["k"]: r for r in rows(tmp_path / "a", "finished-matches/matches")}
    assert set(got) == {"100", "101"}
    assert got["100"]["verified"] and got["100"]["score"] == [2, 1] and got["100"]["half"] == [1, 0] and got["100"]["league"] == 39
    assert not got["101"]["verified"] and got["101"]["half"] is None                 # not reported, so left empty
    assert [r["k"] for r in rows(tmp_path / "a", "finished-matches/impossible")] == ["102"]       # scored before its kickoff
    assert {r["k"]: r["known_as"] for r in rows(tmp_path / "a", "team-history/teams")} == {"1": ["A"], "2": ["B"], "3": ["C"]}


def test_a_second_run_adds_nothing(repo, tmp_path):
    first, _ = run(repo, tmp_path / "a")
    before = (tmp_path / "a/checksums.json").read_text()
    again, _ = run(repo, tmp_path / "a")
    assert first["added"] and again["added"] == {} and again["files_looked_at"] == 0
    changed = {k for k, v in json.loads((tmp_path / "a/checksums.json").read_text())["files"].items() if json.loads(before)["files"].get(k) != v}
    assert changed == {"state.json"}


def test_only_new_files_are_read_and_a_lost_bookmark_stores_nothing_twice(repo, tmp_path):
    run(repo, tmp_path / "a")
    save(repo, "data/v47_pro_five/results/103.json", final(103, 0, 0))
    commit(repo, "one more")
    got, _ = run(repo, tmp_path / "a")
    assert got["files_looked_at"] == 1 and got["added"]["finished-matches/matches"] == 1
    (tmp_path / "a/state.json").unlink()                                            # as after a crash between two steps
    assert run(repo, tmp_path / "a")[0]["added"] == {}


def test_a_corrected_result_keeps_the_first_one(repo, tmp_path):
    run(repo, tmp_path / "a")
    path = next((tmp_path / "a/finished-matches/matches").rglob("*.jsonl"))
    first = path.read_text()
    save(repo, "data/v47_pro_five/results/100.json", final(100, 2, 2, at="2026-12-22T00:00:00+00:00"))
    commit(repo, "corrected")
    run(repo, tmp_path / "a")
    assert path.read_text().startswith(first)                                       # only new lines
    lines = [r for r in rows(tmp_path / "a", "finished-matches/matches") if r["k"] == "100"]
    assert [(r["rev"], r["score"]) for r in lines] == [(1, [2, 1]), (2, [2, 2])]


def test_an_unchecked_list_cannot_replace_a_checked_result(repo, tmp_path):
    run(repo, tmp_path / "a")
    save(repo, "data/v47_pro_five/v51/cache_live/team_2_2026.json", {"fetched_at_utc": "2026-12-26T00:00:00+00:00", "params": {"season": 2026}, "names": {},
         "games": [["100", "2026-12-20T15:00:00+00:00", "1", "2", 5, 5, 39]]})
    commit(repo, "a list that disagrees")
    _, store = run(repo, tmp_path / "a")
    assert store.latest("finished-matches/matches")["100"]["score"] == [2, 1]
    assert rows(tmp_path / "a", "finished-matches/disagreements")[0]["listed"] == [5, 5]


def test_other_providers_and_extra_time_scores_are_left_out(repo, tmp_path):
    save(repo, "data/v47_pro_five/results/200.json", final(200, provider="Another"))
    save(repo, "data/v47_pro_five/results/201.json", final(201, score_basis="after_extra_time"))
    commit(repo, "not ours")
    _, store = run(repo, tmp_path / "a")
    assert not {"200", "201"} & set(store.latest("finished-matches/matches"))


def test_a_file_that_cannot_be_read_is_reported_and_does_not_stop_the_run(repo, tmp_path):
    save(repo, "data/v47_pro_five/results/300.json", "{broken")
    commit(repo, "broken")
    got, store = run(repo, tmp_path / "a")
    assert got["could_not_read_total"] == 1 and "300" in got["could_not_read"][0]["path"] and "100" in store.latest("finished-matches/matches")


def test_rewritten_history_on_main_stops_the_run(repo, tmp_path):
    run(repo, tmp_path / "a")
    git(repo, "checkout", "-q", "--orphan", "other")
    commit(repo, "rewritten")
    with pytest.raises(RuntimeError, match="rewrote"):
        run(repo, tmp_path / "a")


def test_v64_has_its_own_folder_and_is_never_official(repo, tmp_path):
    run(repo, tmp_path / "a")
    kept = rows(tmp_path / "a", "prediction-history/shadow/V64")
    assert len(kept) == 1 and kept[0]["official"] is False
    assert not (tmp_path / "a/prediction-history/doubles/V64").exists()


def test_model_names_are_not_mistaken_for_versions():
    assert history.engine_of("v8", "ziczac-evidence-ensemble-v8") == "V8"
    assert history.engine_of(None, "venue-form-ensemble-v6-competition-history") == "V6"
    assert history.engine_of("always_1_1", "fixed-always-1-1-v1") == "other-always-1-1"
    assert history.doubles_engine({"method": "Professional study 4 · xg only", "series": "pro_study4", "version": "x-v4"}, {}) == "other-professional-study"
    assert history.doubles_engine({"method": "V63 Exact Five Double", "series": "v56_five"}, {"v56_five": "V56"}) == "V63"


def test_an_agents_earlier_findings_come_from_history(repo, tmp_path):
    for hour, text in ((2, "4 checked"), (3, "1 record was edited")):
        save(repo, "data/zz_agents/results.json", {"zz-audit.accuracy": {"at": f"2026-12-27T0{hour}:00:00+00:00", "summary": text, "metrics": {}}})
        commit(repo, text)
    run(repo, tmp_path / "a")
    assert [r["summary"] for r in rows(tmp_path / "a", "ai-agent-research/zz-audit/findings")] == ["3 checked", "1 record was edited"]


# ------------------------------------------------------------------ files

def test_full_and_old_months_are_compressed_without_losing_a_line(tmp_path, monkeypatch):
    monkeypatch.setattr(history, "OPEN_LIMIT", 2000)
    store = history.Store(tmp_path, NOW)
    for n in range(100):
        store.add("x/y", str(n), "2026-12-01", {"n": n, "text": "word " * 5})
    store.flush()
    parts = sorted(tmp_path.rglob("*.gz"))
    assert len(parts) > 1 and [r["n"] for r in store.rows("x/y")] == list(range(100))
    keep = [p.read_bytes() for p in parts]
    late = history.Store(tmp_path, NOW)
    assert not late.add("x/y", "5", "2026-12-01", {"n": 5, "text": "word " * 5}) and late.add("x/y", "5", "2026-12-01", {"n": 6})
    late.flush()
    assert [p.read_bytes() for p in parts] == keep and history.Store(tmp_path, NOW).latest("x/y")["5"]["rev"] == 2


def test_damage_is_found(repo, tmp_path):
    run(repo, tmp_path / "a")
    assert integrity.verify(tmp_path / "a") == []
    path = next((tmp_path / "a/finished-matches/matches").rglob("*.jsonl"))
    path.write_text(path.read_text().replace("[2,1]", "[9,1]"))
    (tmp_path / "a/extra.txt").write_text("x")
    assert {p.split(":")[0] for p in integrity.verify(tmp_path / "a")} == {"changed", "not listed"}


def test_an_edited_lock_raises_an_alarm(repo, tmp_path):
    run(repo, tmp_path / "a")
    save(repo, "data/v64/matched/official/2026-12-28.json", {"day": "2026-12-28", "made": "2026-12-27T01:00:00+00:00", "v64": [["3-3", "3-3"]]})
    commit(repo, "tampered")
    got, _ = run(repo, tmp_path / "a")
    assert got["integrity"]["locked_records_changed"] == 1
    assert rows(tmp_path / "a", integrity.ALERTS)[0]["what"] == "edited"


@pytest.mark.parametrize("path", ["data/zz_agents/exact_five_big/decisions/2026-12-27.json", "data/v64/locks/2026-12-28.json", "data/v47_pro_five/v52_sets/2026-12-20.json",
                                  "data/v47_pro_five/pair_sets/2026-12-20.json", "data/v47_pro_five/v52_game_sets/2026-12-20/1.json", "data/v47_pro_five/odds/1/a.json"])
def test_every_kind_of_lock_is_watched(path):
    assert integrity.LOCKED.match(path)


# ------------------------------------------------------------------ versions

@pytest.fixture
def released(tmp_path):
    root = tmp_path / "code"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    save(root, "engine.py", "A = 1\n")
    save(root, "requirements.txt", "numpy\n")
    one = commit(root, "V1: start", "2026-12-01T00:00:00+0000")
    save(root, "v2_model.py", "B = 2\n")
    save(root, "V2_NOTES.md", "# V2\n\nAdds a second model that looks at recent form only.\n\n## Limits that remain\n\n* It has only been tested on ten games.\n")
    save(root, "data/v2/weights.json", {"w": 1})
    two = commit(root, "V2: a second model (#7)", "2026-12-02T00:00:00+0000")
    known = (("V1", one, one, "inferred", None), ("V2", two, two, versions.LABEL, None))
    return root, known


def register(root, known, **more):
    return versions.write(root=root, cwd=root, checks=None, now=NOW, known=known, **more)


def test_versions_are_registered_with_code_limits_and_changes(released):
    root, known = released
    assert register(root, known)["added"] == ["V1", "V2"]
    m = json.loads((root / "archive/versions/V2/manifest.json").read_text())
    assert "v2_model.py" in [f["path"] for f in m["own_code"]] and m["pull_request"] == 7
    assert m["known_limits_from_its_notes"] == {"V2_NOTES.md": ["It has only been tested on ten games."]}
    assert m["changes"]["since"] == "V1" and m["changes"]["added"] == ["V2_NOTES.md", "v2_model.py"]
    assert [s["path"] for s in m["saved_settings"]] == ["data/v2/weights.json"] and m["dependencies"]["requirements.txt"] == ["numpy"]
    assert versions.check(root, root) == []


def test_a_new_version_registers_itself_and_older_manifests_stay(released):
    root, known = released
    register(root, known)
    commit(root, "register")
    before = {p: p.read_bytes() for p in root.rglob("manifest.json")}
    save(root, "v3_engine.py", "C = 3\n")
    three = commit(root, "V3", "2026-12-03T00:00:00+0000")
    save(root, "v2_model.py", "B = 22\n")
    commit(root, "Repair V2", "2026-12-04T00:00:00+0000")
    got = register(root, known)
    assert got["added"] == ["V3"] and got["revisions"] == 1
    assert {r["version"]: r["commit"] for r in versions.load(root)["versions"]}["V3"] == three
    assert all(p.read_bytes() == body for p, body in before.items())
    assert json.loads((root / "archive/versions/revisions.jsonl").read_text())["version"] == "V2"
    assert register(root, known) == {"added": [], "revisions": 0, "versions": 3}


def test_a_refused_tag_is_reported_and_a_moved_tag_stops_the_run(released, tmp_path):
    root, known = released
    register(root, known)
    shutil.copytree(ROOT / "archive_tools", root / "archive_tools", ignore=shutil.ignore_patterns("__pycache__"))
    commit(root, "register")
    github = tmp_path / "github.git"
    git(tmp_path, "clone", "-q", "--bare", str(root), str(github))
    git(root, "remote", "add", "origin", str(github))
    hook = github / "hooks/update"                                                  # GitHub refuses V1, as it does for old workflow files
    hook.write_text('#!/bin/sh\n[ "$1" != refs/tags/version/V1 ]\n')
    hook.chmod(0o755)
    env = dict(os.environ, GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t", PATH=str(tmp_path / "bin") + os.pathsep + os.environ["PATH"])
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin/python").symlink_to(sys.executable)
    tag = lambda: subprocess.run(["bash", "archive_tools/tag_versions.sh"], cwd=root, env=env, capture_output=True, text=True)      # noqa: E731
    done = tag()
    assert done.returncode == 0 and "1 new version tags" in done.stdout and "did not accept a tag for: V1." in done.stdout
    assert git(github, "tag") == "version/V2" and git(root, "tag") == "version/V2"
    git(root, "tag", "-f", "version/V2", known[0][2])
    assert tag().returncode == 1


def test_a_changed_manifest_is_noticed(released):
    root, known = released
    register(root, known)
    path = root / "archive/versions/V1/manifest.json"
    path.write_text(path.read_text().replace('"V1"', '"V9"', 1))
    assert versions.check(root, root) == ["V1: the manifest was changed after it was written"]


@pytest.mark.parametrize("path,label", [("v63_double.py", "V63"), ("V52_1_UPGRADE.md", "V52.1"), ("tests/test_v52_model.py", "V52"), ("research/v52_4/x.md", "V52.4"),
                                        ("v40_poisson_xg_ablation_v2.py", "V40"), (".github/workflows/v52-2-research.yml", "V52.2"), ("v52_2_model.py", "V52.2"),
                                        ("tests/test_zz_agent_v63.py", "V63"), ("engine.py", None), ("archive_tools/versions.py", None)])
def test_which_version_a_file_belongs_to(path, label):
    assert versions.label_of(path) == label


def test_the_projects_register_is_complete_and_unedited():
    register_ = versions.load(ROOT)
    have = [r["version"] for r in register_["versions"]]
    gone = {r["version"] for r in register_["missing"]}
    assert {f"V{n}" for n in range(1, 65)} <= set(have) and len(have) == len(set(have)) and not gone & set(have)
    for r in register_["versions"]:
        assert versions.sha256((ROOT / r["manifest"]).read_bytes()) == r["manifest_sha256"], r["version"]
        assert r["tag"] == "version/" + r["version"] and len(r["commit"]) == 40


# ------------------------------------------------------------------ the owner's page

class Stop(Exception):
    pass


class Screen:
    """Just enough of Streamlit to see what would be shown."""

    def __init__(self, secrets=None, typed=None):
        self.secrets, self.typed, self.session_state, self.seen = secrets or {}, typed, {}, []

    def __getattr__(self, name):
        def call(*args, **_):
            self.seen.append((name, args[0] if args else None))
        return call

    def form(self, *_, **__):
        return self

    __enter__ = lambda self: self                                                    # noqa: E731
    __exit__ = lambda self, *_: False                                                # noqa: E731

    def text_input(self, *_, **__):
        return self.typed

    def form_submit_button(self, *_, **__):
        return self.typed is not None

    def rerun(self):
        raise Stop

    def columns(self, n):
        return [self] * n


def test_the_storage_page_is_shut_without_a_password(monkeypatch, tmp_path):
    monkeypatch.delenv("ZICZAC_ADMIN_PASSWORD", raising=False)
    monkeypatch.delenv("ZICZAC_ACCESS_PASSWORD", raising=False)
    st = Screen()
    page.render(st, [tmp_path])
    assert not page.allowed(st) and not any(kind == "metric" for kind, _ in st.seen)


def test_the_storage_page_needs_the_right_password(monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(page.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(page, "_WRONG", {"count": 0, "until": 0.0})
    secret = {"ZICZAC_ADMIN_PASSWORD": "right"}
    for _ in range(page.TRIES):
        assert not page.allowed(Screen(secret, "wrong"))                             # a new visitor each time
    assert not page.allowed(Screen(secret, "right"))                                 # shut for everyone, a reload does not help
    clock[0] += page.WAIT + 1
    right = Screen(secret, "right")
    with pytest.raises(Stop):
        page.allowed(right)
    assert page.allowed(right)


def test_the_storage_page_shows_counted_numbers_and_raises_alarms(repo, tmp_path, monkeypatch):
    monkeypatch.setattr(status, "load", lambda root: {"versions": [{"version": "V63"}, {"version": "V64", "revisions": 2}], "missing": []})
    monkeypatch.setattr(status, "repository_size", lambda: (4_000_000_000, "public"))
    summary, store = run(repo, tmp_path / "a")
    got = json.loads(json.dumps(status.build(repo, tmp_path / "a", summary, store, NOW)))
    assert (got["versions"]["archived"], got["matches"]["finished"], got["matches"]["checked_results"], got["predictions"]["v64_records"]) == (2, 2, 1, 1)
    assert got["windows_backup"]["reported"] is False and got["storage"]["level"] == "warning"
    save(tmp_path, "data/archive/status.json", got)
    st = Screen()
    page.show(st, page.read([tmp_path / "data", tmp_path / "nowhere"]), NOW)
    assert ("metric", "Finished matches") in st.seen
    assert [level for level, _ in page.alarms(got, NOW)] == ["warning"]
    assert page.alarms(got, NOW + timedelta(hours=40))[0][0] == "error"


def test_the_public_website_never_carries_the_storage_numbers():
    for name in ("matchday_site.py", "website_build.py", "matchday_web/app.js"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert "archive/status" not in text and "archive_admin_ui" not in text


# ------------------------------------------------------------------ apart from the prediction system

def test_no_engine_uses_the_archive_and_the_archive_never_writes_to_data():
    for path in ROOT.glob("*.py"):
        if path.name not in ("app.py", "archive_admin_ui.py"):
            assert "archive_tools" not in path.read_text(encoding="utf-8"), path.name
    flow = (ROOT / ".github/workflows/history-archive.yml").read_text(encoding="utf-8")
    assert "git add -- archive/versions data/archive" in flow and "--force" not in flow and "cancel-in-progress: false" in flow


def past(hours, conclusion="success", status="completed"):
    return {"status": status, "conclusion": conclusion, "updated_at": (NOW - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")}


@pytest.mark.parametrize("runs,start", [
    ([past(2.9)], False), ([past(3.1)], True), ([past(9), past(3.5)], True),
    ([past(5), past(0, None, "in_progress")], False), ([past(5), past(0, None, "queued")], False),       # one is on its way
    ([past(5), past(0.5, "failure")], False), ([past(5), past(1.5, "failure")], True),                   # a failure is retried, but not at once
    ([], True)])
def test_the_agents_start_a_late_archive(runs, start):
    asked = []

    def gh(*args):
        asked.append(args)
        return json.dumps({"workflow_runs": runs})

    assert keep_fresh.look("o/r", NOW, gh) is start
    assert [a[:3] for a in asked[1:]] == ([("workflow", "run", "history-archive.yml")] if start else [])


def test_a_problem_with_the_archive_never_reaches_the_agents(monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_REPOSITORY", "o/r")
    monkeypatch.delenv("HISTORY_ARCHIVE_ENABLED", raising=False)
    monkeypatch.setattr(keep_fresh, "look", lambda *_: 1 / 0)
    assert keep_fresh.main([]) == 0 and "ZeroDivisionError" in capsys.readouterr().out
    monkeypatch.setenv("HISTORY_ARCHIVE_ENABLED", "false")
    assert keep_fresh.main([]) == 0 and "switched off" in capsys.readouterr().out


@pytest.mark.parametrize("code", [0, 1])
def test_the_agents_step_keeps_its_own_result_and_leaves_nothing_running(code, tmp_path):
    flow = (ROOT / ".github/workflows/zz-agents.yml").read_text(encoding="utf-8")
    step = flow[flow.index("          python -m archive_tools.keep_fresh"):flow.index("      # Only after a good run")]
    fake = tmp_path / "python"                                       # the watcher sleeps, the agents end with ``code``
    fake.write_text(f'#!/bin/sh\ncase "$*" in *keep_fresh*) echo $$ > {tmp_path}/pid; exec sleep 60;; esac\nsleep 0.5; exit {code}\n')
    fake.chmod(0o755)
    env = dict(os.environ, PATH=f"{tmp_path}{os.pathsep}{os.environ['PATH']}", MINUTES="1")
    done = subprocess.run(["bash", "-e", "-c", step], env=env, stdout=subprocess.DEVNULL, timeout=20)
    assert done.returncode == code
    assert subprocess.run(["kill", "-0", (tmp_path / "pid").read_text().strip()], capture_output=True).returncode != 0


def test_the_windows_backup_cannot_write_to_github():
    for path in (ROOT / "windows-backup").glob("*.ps1"):
        text = path.read_text(encoding="utf-8")
        assert "'push'" not in text and "--prune'" not in text.replace("--no-prune'", ""), path.name
    text = (ROOT / "windows-backup/Backup-ZicZac.ps1").read_text(encoding="utf-8")
    assert "disabled://" in text and "'gc.pruneExpire', 'never'" in text


@pytest.mark.skipif(not (shutil.which("pwsh") or os.environ.get("PWSH")), reason="PowerShell is not installed")
def test_the_windows_backup_end_to_end(repo, tmp_path):
    """Backup, damage, rewritten branch, missed days, lock and restore, against a small copy of GitHub."""
    shell = os.environ.get("PWSH") or shutil.which("pwsh")
    code = lambda name, *args: subprocess.run([shell, "-NoProfile", "-File", str(ROOT / "windows-backup" / name), "-Root", str(tmp_path / "pc"), *args],      # noqa: E731
                                              capture_output=True, text=True)
    save(repo, "v2_model.py", "B = 2\n")
    two = commit(repo, "V2")
    versions.write(root=repo, cwd=repo, checks=None, now=NOW, known=(("V2", two, two, versions.LABEL, None),))
    commit(repo, "register")
    git(repo, "tag", "-a", "version/V2", two, "-m", "V2")
    archive = tmp_path / "archive"

    def publish():
        run(repo, archive)
        if not (archive / ".git").exists():
            git(archive, "init", "-q", "-b", "history-archive")
        commit(archive, "archive")
        git(archive, "push", "-q", str(github), "history-archive")

    github = tmp_path / "github.git"
    git(tmp_path, "clone", "-q", "--bare", str(repo), str(github))
    publish()
    backup = lambda: code("Backup-ZicZac.ps1", "-Repository", str(github), "-Attempts", "1", "-StopBelowGB", "0", "-WarnBelowGB", "0")      # noqa: E731
    first = backup()
    assert first.returncode == 0, first.stdout + first.stderr
    pc = tmp_path / "pc"
    assert (pc / "Source-Code/V2/v2_model.py").read_text() == "B = 2\n" and not (pc / "Source-Code/V2/data").exists()
    assert list((pc / "Finished-Matches/matches").rglob("*.jsonl")) and list((pc / "Recovery").glob("full-*.bundle"))
    assert (checked := code("Test-ZicZacBackup.ps1")).returncode == 0, checked.stdout
    # Nothing new: nothing is downloaded or written again.
    assert backup().returncode == 0 and json.loads((pc / "Backup-Logs/last-success.json").read_text())["data_files_updated"] == 0
    # The PC was off: a branch is rewritten, one is deleted, and new data arrives.
    lost = git(repo, "rev-parse", "HEAD")
    git(repo, "push", "-q", str(github), "HEAD:refs/heads/old-work", "HEAD:refs/heads/rewritten")
    assert backup().returncode == 0
    git(github, "update-ref", "-d", "refs/heads/old-work")
    git(github, "update-ref", "refs/heads/rewritten", git(repo, "rev-parse", "HEAD~1"))
    save(repo, "data/v47_pro_five/results/104.json", final(104))
    commit(repo, "missed data")
    git(repo, "push", "-q", str(github), "main")
    publish()
    assert backup().returncode == 0
    mirror = pc / "GitHub-Mirror/scorepredict-ai.git"
    assert git(mirror, "rev-parse", "refs/heads/old-work") == lost                    # deleted on GitHub, still here
    assert lost in git(mirror, "for-each-ref", "refs/kept")                           # rewritten on GitHub, earlier history kept
    assert "104" in {r["k"] for r in history.Store(pc / "Finished-Matches", NOW).rows("matches")}
    # Damage is found, then repaired by the next backup.
    data = next((pc / "Finished-Matches/matches").rglob("*.jsonl"))
    data.write_text("damaged")
    assert code("Test-ZicZacBackup.ps1").returncode == 1
    assert backup().returncode == 0 and code("Test-ZicZacBackup.ps1").returncode == 0
    # GitHub out of reach: a clear code, and nothing already saved is touched.
    away = code("Backup-ZicZac.ps1", "-Repository", str(tmp_path / "nowhere.git"), "-Attempts", "1", "-StopBelowGB", "0")
    assert away.returncode == 3 and code("Test-ZicZacBackup.ps1").returncode == 0
    # Restores go to a new folder: one version, the whole project, and the whole project from the recovery files alone.
    assert code("Restore-ZicZac.ps1", "-Version", "V2", "-To", str(tmp_path / "r1")).returncode == 0
    assert (tmp_path / "r1/v2_model.py").read_text() == "B = 2\n"
    assert code("Restore-ZicZac.ps1", "-Version", "V2", "-To", str(tmp_path / "r1")).returncode != 0      # not over an existing folder
    for n, how in enumerate(([], ["-FromRecoveryFiles"])):
        done = code("Restore-ZicZac.ps1", "-Everything", *how, "-To", str(tmp_path / f"all{n}"))
        assert done.returncode == 0, done.stdout + done.stderr
        assert (tmp_path / f"all{n}/data/v47_pro_five/results/100.json").exists() and git(tmp_path / f"all{n}", "tag") == "version/V2"
