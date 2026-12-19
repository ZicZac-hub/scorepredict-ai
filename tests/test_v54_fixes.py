"""Repairs of 19 Dec 2026: prices before every lock, moved matches, the second list, job clashes."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
from types import SimpleNamespace

import pytest

import v47_pro_five as V
import v47_worldwide as W
import v51_settle
import v51_sources as S
import v52_coverage as C
import v54_prices as P

NOW = datetime(2026, 12, 19, 11, tzinfo=timezone.utc)
LEAD = timedelta(minutes=60)
SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "rebase_keep_reports.sh"


# --------------------------------------------------------------- a price check before every lock

def board(root, monkeypatch, games):
    """games: {id: (minutes to lock, minutes since the last capture or None)}"""
    pool = {}
    for fid, (lock, age) in games.items():
        pool[fid] = {"fixture_id": fid, "kickoff_utc": (NOW + LEAD + timedelta(minutes=lock)).isoformat()}
        if age is not None:
            folder = root / V.OUT_NAME / "odds" / fid
            folder.mkdir(parents=True)
            (folder / "a.json").write_text(json.dumps({"observed_at_utc": (NOW - timedelta(minutes=age)).isoformat()}))
    monkeypatch.setattr(V, "latest_forecasts", lambda *a, **k: {})
    monkeypatch.setattr(W, "world_fixture_index", lambda root: dict(list(pool.items())[:2]))
    monkeypatch.setattr(C, "_dates", lambda now: ["x"])
    monkeypatch.setattr(C, "_as_of", lambda root, date, at: dict(list(pool.items())[2:]))
    monkeypatch.setattr(W, "exact_score_pool", lambda f: f["fixture_id"] != "8")


def client(monkeypatch, root, limit=99):
    asked = []
    api = SimpleNamespace(ready=True, calls=0, clock=None)

    def refresh(root_, api_, fixture, now):
        asked.append(fixture["fixture_id"])
        api.calls += 1
        api.ready = api.calls < limit
        folder = root / V.OUT_NAME / "odds" / fixture["fixture_id"]
        (folder / "b.json").write_text(json.dumps({"observed_at_utc": NOW.isoformat()}))
        return True

    monkeypatch.setattr(S, "refresh_odds", refresh)
    monkeypatch.setattr(S, "receipt_time", lambda api_, now: now)
    return api, asked


def test_every_match_near_its_lock_is_checked_once_nearest_first(tmp_path, monkeypatch):
    board(tmp_path, monkeypatch, {"1": (40, 400), "2": (10, 1200), "3": (30, 20), "4": (61, 900), "5": (-1, 900),
                                  "6": (20, None), "7": (60, 46), "8": (5, 900)})
    api, asked = client(monkeypatch, tmp_path)
    report = P.run(tmp_path, NOW, LEAD, api=api, environ={})
    # 3 is fresh, 4 locks later, 5 has locked, 6 was never priced, 8 is outside the competition rules.
    assert asked == ["2", "1", "7"]
    assert (report["locking_soon"], report["priced_within_the_hour"], report["saved"]) == (4, 4, 3)
    assert P.run(tmp_path, NOW, LEAD, api=api, environ={})["asked"] == 0


def test_checks_stop_at_the_allowance_and_can_be_switched_off(tmp_path, monkeypatch):
    board(tmp_path, monkeypatch, {"1": (40, 400), "2": (10, 1200), "3": (30, 900)})
    api, asked = client(monkeypatch, tmp_path, limit=1)
    report = P.run(tmp_path, NOW, LEAD, api=api, environ={})
    assert asked == ["2"] and (report["locking_soon"], report["priced_within_the_hour"]) == (3, 1)
    assert P.run(tmp_path, NOW, LEAD, api=api, environ={"V54_PRICE_CHECKS": "false"}) == {"status": "disabled"}
    assert P.run(tmp_path, NOW, LEAD, environ={})["status"] == "no_client_or_allowance"


def test_the_allowance_never_passes_the_shared_accounts_room(tmp_path):
    env = {"API_FOOTBALL_KEY": "test"}
    _, ledger = P._client(tmp_path, NOW, env, {"limit_day": 7500, "used_today": 6300})
    assert ledger.limit["api_football"] == 75
    _, ledger = P._client(tmp_path, NOW, env, {"limit_day": 7500, "used_today": 6300}, spent=60)     # this cycle's own calls
    assert ledger.limit["api_football"] == 15
    _, ledger = P._client(tmp_path, NOW, env, {"limit_day": 7500, "used_today": 100})
    assert ledger.limit["api_football"] == P.DAILY_REQUESTS
    assert P._client(tmp_path, NOW, env, {"limit_day": 7500, "used_today": 6400}) == (None, None)
    paused = S.Ledger(tmp_path, NOW, "live", {"api_football": 800})
    paused.paused["api_football"] = (NOW + timedelta(minutes=20)).isoformat()
    paused.save()
    assert P._client(tmp_path, NOW, env, {"limit_day": 7500, "used_today": 100}) == (None, None)


# --------------------------------------------------------------- matches moved to another day

KICK = datetime(2026, 12, 18, 13, tzinfo=timezone.utc)
LEG = {"fixture_id": "9", "kickoff_utc": KICK.isoformat(), "home_team_id": "1", "away_team_id": "2", "store_moved_kickoff": True}


def answer(status="NS", date="2027-03-22T19:00:00+00:00"):
    return {"fixture": {"id": 9, "date": date, "status": {"short": status}}, "teams": {"home": {"id": 1}, "away": {"id": 2}}, "score": {}}


def test_a_match_moved_to_another_day_is_void_after_two_equal_answers(tmp_path):
    first = KICK + timedelta(hours=2)
    assert W.accept_void(tmp_path, answer(), LEG, first) is None
    W.note_wait(tmp_path, answer(), first)
    W.note_wait(tmp_path, answer(), first + timedelta(minutes=20))
    assert W.accept_void(tmp_path, answer(), LEG, first + timedelta(minutes=20)) is None          # too soon
    later = first + timedelta(minutes=31)
    assert W.accept_void(tmp_path, answer(date="2027-03-23T19:00:00+00:00"), LEG, later) is None   # another date
    got = W.accept_void(tmp_path, answer(), LEG, later)
    assert (got["status"], got["provider_status"], got["reason"]) == ("PST", "NS", "moved_to_another_day")
    state = v51_settle.leg_state(tmp_path, LEG, KICK - timedelta(hours=1), {}, later)
    assert state["state"] == "void"


@pytest.mark.parametrize("item, leg", [
    (answer("1H"), LEG), (answer(date=(KICK + timedelta(minutes=20)).isoformat()), LEG),
    (answer(), {k: v for k, v in LEG.items() if k != "store_moved_kickoff"}), (answer(), dict(LEG, home_team_id="5")),
    (answer(), dict(LEG, reconfirm_final={}))])
def test_nothing_else_becomes_void(tmp_path, item, leg):
    W.note_wait(tmp_path, item, KICK + timedelta(hours=2))
    assert W.accept_void(tmp_path, item, leg, KICK + timedelta(hours=5)) is None


def test_a_wait_recorded_before_the_first_seen_time_existed_still_counts(tmp_path):
    path = tmp_path / V.OUT_NAME / "result_waits" / "9.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"fixture_id": "9", "provider_status": "NS", "provider_kickoff_utc": "2027-03-22T19:00:00+00:00",
                                "checked_at_utc": (KICK + timedelta(hours=3)).isoformat()}))
    assert W.accept_void(tmp_path, answer(), LEG, KICK + timedelta(hours=4))


# --------------------------------------------------------------- the second list's leading matches

def test_its_most_predictable_matches_get_full_match_data_once(tmp_path, monkeypatch):
    import v51_full_evidence as F
    rows = [{"forecast": {"fixture_id": str(i), "kickoff_utc": (NOW + timedelta(hours=3)).isoformat()}, "c": i} for i in range(9)]
    monkeypatch.setattr(F, "score_neutral_leg", lambda r: r["c"] != 8)
    monkeypatch.setattr(F, "_concentration", lambda r: r["c"])
    monkeypatch.setattr(F.v50, "league_id", lambda f: None)
    asked = []
    monkeypatch.setattr(S, "collect_leg", lambda root, f, at, **k: asked.append(f["fixture_id"]))
    api = SimpleNamespace(ready=True)
    for _ in range(5):
        C.cover_leading(tmp_path, api, NOW, rows)
    assert asked == ["7", "6", "5", "4", "3", "2"] and len(asked) == C.LEADING


# --------------------------------------------------------------- two jobs publishing at once

def git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True).stdout.strip()


def clash(tmp_path, files):
    """``files``: {path: (published first, published second)}; returns (second checkout, script result)."""
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "--initial-branch=main", str(remote)], check=True)
    copies = []
    for name in ("first", "second"):
        subprocess.run(["git", "clone", "-q", str(remote), str(tmp_path / name)], check=True, capture_output=True)
        git(tmp_path / name, "config", "user.email", "t@example.invalid")
        git(tmp_path / name, "config", "user.name", "T")
        copies.append(tmp_path / name)
        if name == "first":
            for path in files:
                (tmp_path / name / path).parent.mkdir(parents=True, exist_ok=True)
                (tmp_path / name / path).write_text("base")
            git(tmp_path / name, "add", "."), git(tmp_path / name, "commit", "-qm", "base"), git(tmp_path / name, "push", "-q", "origin", "HEAD:main")
    for i, copy in enumerate(copies):
        for path, texts in files.items():
            (copy / path).write_text(texts[i])
        git(copy, "commit", "-qam", f"job {i}")
        if i == 0:
            git(copy, "push", "-q", "origin", "HEAD:main")
    git(copies[1], "fetch", "-q", "origin", "main")
    return copies[1], subprocess.run(["bash", str(SCRIPT), "."], cwd=copies[1], capture_output=True, text=True, env=dict(os.environ))


def test_a_clash_in_a_rebuilt_report_keeps_mains_copy_and_publishes_the_rest(tmp_path):
    report, results = "data/v27_pair_selection/status.json", "data/prematch/verified_results.json"
    repo, done = clash(tmp_path, {report: ("main", "mine"), results: ("base", "new finals")})
    assert done.returncode == 0, done.stdout + done.stderr
    assert (repo / report).read_text() == "main" and (repo / results).read_text() == "new finals"
    assert git(repo, "status", "--porcelain") == "" and git(repo, "rev-list", "--count", "origin/main..HEAD") == "1"


def test_only_reports_clashing_leaves_nothing_to_publish(tmp_path):
    repo, done = clash(tmp_path, {"data/prospective_ledger/comparison.json": ("main", "mine")})
    assert done.returncode == 0, done.stdout + done.stderr
    assert git(repo, "rev-list", "--count", "origin/main..HEAD") == "0" and (repo / "data/prospective_ledger/comparison.json").read_text() == "main"


def test_a_clash_in_evidence_still_stops(tmp_path):
    results = "data/prematch/verified_results.json"
    repo, done = clash(tmp_path, {results: ("main", "mine"), "data/v27_pair_selection/status.json": ("main", "mine")})
    assert done.returncode == 1 and "needs review" in done.stdout
    assert (repo / results).read_text() == "mine" and git(repo, "status", "--porcelain") == ""


def test_a_rebase_that_cannot_start_is_not_reported_as_done(tmp_path):
    repo, _ = clash(tmp_path, {"data/prematch/verified_results.json": ("main", "mine")})
    (repo / "data/prematch/verified_results.json").write_text("unsaved change")
    done = subprocess.run(["bash", str(SCRIPT), "."], cwd=repo, capture_output=True, text=True)
    assert done.returncode == 1 and "did not complete" in done.stdout
