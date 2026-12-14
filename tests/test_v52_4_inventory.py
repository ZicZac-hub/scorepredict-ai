from datetime import timedelta

import pytest

import v44_early_history as Early
from history_pipeline import build_evidence
from v52_4_inventory import HistoryArchive, _archive_markets, utc


def _receipt(root, score, captured):
    fixture = {
        "provider": "API-Football", "id": 101, "utcDate": "2026-12-13T12:00:00Z",
        "homeTeam": {"id": 10}, "awayTeam": {"id": 20},
        "competition": {"id": 5, "season": 2026},
    }
    observation = {
        **fixture, "id": 102, "utcDate": "2026-08-10T12:00:00Z", "status": "FINISHED",
        "score_basis": "regulation", "season": 2026,
        "score": {"fullTime": {"home": score, "away": 1}, "duration": "REGULAR"},
    }
    source = build_evidence(fixture, [observation], captured - timedelta(minutes=1))
    assert Early.freeze(fixture, source, root=root, clock=lambda: captured) == "written"


def test_history_uses_capture_time_and_only_conflicts_already_visible(tmp_path):
    first = utc("2026-12-11T12:00:00Z")
    correction = first + timedelta(days=1)
    root = tmp_path / "v44_early_history"
    _receipt(root, 2, first)
    _receipt(root, 3, correction)
    archive = HistoryArchive(tmp_path, correction + timedelta(minutes=1))

    assert list(archive.rows_at(first)) == []
    original, = archive.rows_at(first + timedelta(minutes=1))
    assert original["home_goals"] == 2
    assert original["verified_at"] == first
    assert original["status"] == "FINISHED"
    assert original["score_basis"] == "regulation"
    assert not list(archive.rows_at(correction + timedelta(seconds=1)))
    assert archive.summary()["conflicting_fixtures"] == 1


def test_history_rejects_tampered_blob_and_sealed_cutoff(tmp_path):
    captured = utc("2026-12-11T12:00:00Z")
    root = tmp_path / "v44_early_history"
    _receipt(root, 2, captured)
    blob, = (root / "blobs").glob("*.json")
    blob.write_text("[]")
    archive = HistoryArchive(tmp_path, captured + timedelta(minutes=1))

    assert archive.summary()["distinct_fixtures"] == 0
    assert archive.receipts["unverified_local_receipt"] == 1
    with pytest.raises(ValueError, match="sealed"):
        HistoryArchive(tmp_path, "2027-01-15T00:00:00Z")


def test_backfilled_bookmaker_timestamp_does_not_replace_local_receipt(tmp_path):
    folder = tmp_path / "v47_pro_five" / "archive" / "odds"
    folder.mkdir(parents=True)
    (folder / "2026-12-11.json").write_text(
        '{"fixtures":{"1":{"kickoff_utc":"2026-12-11T10:00:00Z",'
        '"observed_at_utc":"2026-12-12T02:00:00Z",'
        '"books":{"Book":{"update_utc":"2026-12-11T07:00:00Z"}}}}}'
    )
    stocks = _archive_markets(tmp_path, utc("2026-12-12T03:00:00Z"))
    assert stocks["timing"] == {"prelock_source_but_late_receipt": 1}
