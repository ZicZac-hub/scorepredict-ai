"""Regression checks for complete verified match settlement and accuracy."""
from datetime import datetime, timedelta, timezone
import json

import matchday_site as site
import v47_worldwide as world
import v47_pro_five as v


def test_older_frozen_game_not_hidden_by_newer_locks(tmp_path):
    now = datetime(2026, 12, 12, 1, tzinfo=timezone.utc)
    base = tmp_path / v.OUT_NAME / "v51_game_sets"
    old = base / "2026-12-11"
    new = base / "2026-12-12"
    old.mkdir(parents=True)
    new.mkdir()
    def record(folder, fid, ko):
        (folder / f"{fid}.json").write_text(json.dumps({"fixture": {
            "fixture_id": str(fid), "kickoff_utc": ko.isoformat()
        }}))
    record(old, 1, now - timedelta(hours=8))
    for fid in range(100, 171):
        record(new, fid, now + timedelta(hours=1))
    due, _ = world.due_results(tmp_path, now, {})
    assert [fid for fid, _ in due] == ["1"]


def test_accuracy_counts_only_verified_unique_locked_games():
    rows = [
        {"id": "1", "ko": "2026-12-12T00:00:00+00:00", "locked": True,
         "state": "done", "final": "1-3", "outcome_pick": "win"},
        {"id": "2", "ko": "2026-12-12T00:00:00+00:00", "locked": True,
         "state": "done", "final": "1-1", "outcome_pick": "draw"},
        {"id": "3", "ko": "2026-12-12T00:00:00+00:00", "locked": True,
         "state": "live", "final": None, "outcome_pick": "loss"},
    ]
    settled = site._outcome_results(rows + [rows[0]])
    summary = site._outcome_summary(settled)
    assert summary["total"] == 2
    assert summary["correct"] == summary["incorrect"] == 1
    assert summary["accuracy"] == summary["loss_rate"] == 50.0
    assert site._outcome_summary([])["loss_rate"] is None
