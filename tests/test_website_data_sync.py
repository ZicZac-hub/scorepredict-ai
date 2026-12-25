import subprocess
import sys
from pathlib import Path

import matchday_site as site
import website_data_sync as sync


def test_remote_snapshot_is_used_for_rebuild(monkeypatch, tmp_path):
    monkeypatch.setattr(site, "_STATE", {"payload": {"games": []}, "built": 0,
                                         "busy": True, "sync_enabled": True})
    root = tmp_path / "data"
    checked = "2026-12-13T00:30:00+00:00"
    monkeypatch.setattr(sync, "snapshot", lambda: (root, checked))

    def build(*, root):
        assert root == tmp_path / "data"
        return {"games": [{"id": "123", "final": "2-0"}]}

    monkeypatch.setattr(site, "build", build)
    site._refresh()
    result = site.payload()
    assert result["games"][0]["final"] == "2-0"
    assert result["source_checked_at"] == checked
    assert result["source_stale"] is False


def test_failed_remote_sync_keeps_good_payload_and_marks_stale(monkeypatch):
    old = {"games": [{"id": "123", "final": "2-0"}],
           "source_checked_at": "2026-12-13T00:30:00+00:00"}
    monkeypatch.setattr(site, "_STATE", {"payload": old, "built": 0,
                                         "busy": True, "sync_enabled": True})

    def fail():
        raise RuntimeError("remote unavailable")

    monkeypatch.setattr(sync, "snapshot", fail)
    site._refresh()
    result = site.payload()
    assert result["games"] == old["games"]
    assert result["source_checked_at"] == old["source_checked_at"]
    assert result["source_stale"] is True


def test_first_render_can_use_bundled_data_without_blocking_on_git(monkeypatch):
    monkeypatch.setattr(site, "_STATE", {"payload": None, "built": 0,
                                         "busy": False, "sync_enabled": True})
    monkeypatch.setattr(site, "build", lambda: {"games": []})

    def forbidden():
        raise AssertionError("first render must not block on git")

    monkeypatch.setattr(sync, "snapshot", forbidden)
    result = site.payload()
    assert result["refreshing"] is True
    assert site._STATE["built"] == 0


def test_snapshot_fetches_new_data_only_into_mirror(monkeypatch, tmp_path):
    mirror = tmp_path / "mirror"
    (mirror / "data" / "v47_pro_five").mkdir(parents=True)
    (mirror / "website_build.py").write_text("")
    monkeypatch.setattr(sync, "_MIRROR", mirror)
    calls = []

    def git(*args, cwd=None, timeout=45):
        assert cwd == mirror
        calls.append(args)
        if args[0] == "ls-remote":
            return "b" * 40 + "\trefs/heads/main"
        if args[0] == "rev-parse":
            return "a" * 40
        return ""

    monkeypatch.setattr(sync, "_git", git)
    root, checked = sync.snapshot()
    assert root == mirror / "data"
    assert checked
    assert ("fetch", "--depth=1", "origin", "main") in calls
    assert ("reset", "--hard", "FETCH_HEAD") in calls


def test_the_copy_leaves_out_only_archives_no_page_opens(monkeypatch, tmp_path):
    """Opens every file the real page opens and compares it with the list left out of the copy."""
    calls = []
    monkeypatch.setattr(sync, "_MIRROR", None)
    monkeypatch.setattr(sync.tempfile, "mkdtemp", lambda prefix: str(tmp_path))

    def git(*args, cwd=None, timeout=45):
        calls.append(args)
        (tmp_path / "data" / "v47_pro_five").mkdir(parents=True, exist_ok=True)
        return ""
    monkeypatch.setattr(sync, "_git", git)
    sync.snapshot()
    assert ("sparse-checkout", "set", "--no-cone", *sync.CODE, "/data/", *(f"!/{x}/" for x in sync.UNUSED)) in calls

    code = """
import os, sys
seen, root = [], os.path.abspath("data") + os.sep
def hook(event, args):
    if event in ("open", "os.listdir", "os.scandir") and args and isinstance(args[0], (str, os.PathLike)):
        path = os.path.abspath(args[0])
        if path.startswith(root):
            seen.append(path[len(root) - 5:].replace(os.sep, "/"))
sys.addaudithook(hook)
import datetime, matchday_site, website_data_sync
matchday_site.build(now=datetime.datetime.now(datetime.timezone.utc))
assert len(seen) > 100, len(seen)
print(sorted({p for p in seen for x in website_data_sync.UNUSED if p == x or p.startswith(x + "/")})[:5])
"""
    done = subprocess.run([sys.executable, "-c", code], cwd=Path(sync.__file__).parent, capture_output=True, text=True, timeout=600)
    assert done.returncode == 0, done.stderr[-800:]
    assert done.stdout.strip().splitlines()[-1] == "[]"


def test_a_new_save_rebuilds_at_once_and_an_old_one_only_moves_the_check_time(monkeypatch):
    now = site.datetime.now(site.timezone.utc).timestamp()
    monkeypatch.setattr(site, "_STATE", {"payload": {"games": []}, "built": now, "busy": True, "sync_enabled": True})
    builds = []
    monkeypatch.setattr(sync, "snapshot", lambda: (Path("/nowhere/data"), "later"))
    monkeypatch.setattr(site, "build", lambda root: builds.append(1) or {"games": [1]})
    monkeypatch.setattr(sync, "changed", lambda: False)
    site._refresh(only_if_changed=True)
    assert not builds and site._STATE["source_checked_at"] and site._STATE["busy"] is False
    monkeypatch.setattr(sync, "changed", lambda: True)
    site._refresh(only_if_changed=True)
    assert builds and site._STATE["payload"]["games"] == [1] and site._STATE["version"]


def test_the_page_is_built_by_the_code_saved_with_the_data(monkeypatch, tmp_path):
    """26 Dec 2026: the site still held yesterday's pair in memory and refused today's sound lock."""
    (tmp_path / "data").mkdir()
    (tmp_path / "website_build.py").write_text(
        "import json, os, sys\nassert not os.environ.get('API_FOOTBALL_KEY')\n"
        "json.dump({'games': ['newest code'], 'prediction_archive': {}, 'latest_verified_at': None}, open(sys.argv[2], 'w'))\n")
    monkeypatch.setenv("API_FOOTBALL_KEY", "private")
    monkeypatch.setattr(site, "build", lambda root: {"games": ["old code"]})
    monkeypatch.setattr(site, "_HISTORY", {"view": "last good", "busy": True})
    got = site._build_from(tmp_path / "data")
    assert got["games"] == ["newest code"] and got["prediction_archive"]["exact_five"] == "last good"
    (tmp_path / "website_build.py").write_text("raise SystemExit(1)")
    assert site._build_from(tmp_path / "data")["games"] == ["old code"]       # a broken build never empties the page


def test_an_open_page_gets_only_what_changed(monkeypatch):
    from streamlit.testing.v1 import AppTest
    sent = []
    monkeypatch.delenv("ZICZAC_STUDIO", raising=False)
    monkeypatch.delenv("ZICZAC_ACCESS_PASSWORD", raising=False)
    monkeypatch.setattr(site, "payload", lambda: {"games": [], "version": "v-now", "source_checked_at": "t"})
    monkeypatch.setattr(site, "_component", lambda: lambda **kw: sent.append(kw["data"]))
    app = AppTest.from_file(str(Path(site.__file__).with_name("app.py")), default_timeout=60)
    for have in (None, "older", "v-now"):
        app.session_state["ziczac_matchday"] = {"at": 1, "have": have}
        app.run()
        assert not app.exception
    assert [("games" in x, x.get("same")) for x in sent] == [(True, None), (True, None), (False, True)]
    assert all("live" in x for x in sent)
