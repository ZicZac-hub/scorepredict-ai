from datetime import datetime, timedelta, timezone
import json

import numpy as np
import pytest

import v47_pro_five as V
from v52_5_market import reconstruct


CUTOFF = datetime(2026, 12, 13, 15, tzinfo=timezone.utc)
KICKOFF = CUTOFF + timedelta(hours=1)
FIXTURE = {"fixture_id": "123", "kickoff_utc": KICKOFF.isoformat()}


def write_odds(root, stem, *, observed=CUTOFF, updated=None, corrupt=False, over_35=.35):
    updated = updated or observed
    books = {}
    quotes = []
    for i in range(4):
        book = f"Book {i}"
        groups = {
            "1x2": {"home": .62, "draw": .22, "away": .16},
            "btts": {"yes": .54, "no": .46},
            "over_under": {"over 2.5": .56, "under 2.5": .44, "over 3.5": over_35,
                           "under 3.5": 1 - over_35},
        }
        books[book] = {kind: {"prices": {key: 1 / (value * 1.06) for key, value in group.items()},
                             "update_utc": updated.isoformat()} for kind, group in groups.items()}
        for h, a in np.ndindex((4, 3)):
            quotes.append({"bookmaker": book, "provider": "API-Football", "market": "correct_score_90min",
                           "fixture_id": "123", "kickoff_utc": KICKOFF.isoformat(), "score": [h, a],
                           "decimal_odds": 6 + h * 5 + a * 3, "observed_at_utc": observed.isoformat(),
                           "updated_at_utc": updated.isoformat()})
    record = {"fixture_id": "123", "observed_at_utc": observed.isoformat(),
              "other_markets": books, "correct_score_market_quotes": quotes}
    record["record_sha256"] = "bad" if corrupt else V.digest(record)
    path = root / V.OUT_NAME / "odds" / "123" / f"{stem}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record), encoding="utf-8")
    return record["record_sha256"]


def test_unquoted_scores_retain_support_and_broad_markets_are_reproduced(tmp_path):
    source = write_odds(tmp_path, "valid")
    baseline = np.zeros((11, 11))
    baseline[:4, :3] = 1 / 12
    grid, meta = reconstruct(tmp_path, FIXTURE, CUTOFF, baseline)
    assert meta["status"] == "reconstructed"
    assert grid.sum() == pytest.approx(1)
    assert (grid > 0).all()
    assert grid[4, 0] > 0 and grid[0, 4] > 0 and grid[4, 1] > 0
    assert meta["model_margins"]["1x2"] == pytest.approx({"home": .62, "draw": .22, "away": .16})
    assert meta["model_margins"]["over_2_5"]["yes"] == pytest.approx(.56)
    assert meta["model_margins"]["over_3_5"]["yes"] == pytest.approx(.35)
    assert meta["model_margins"]["btts_yes"]["yes"] == pytest.approx(.54)
    assert meta["sources"][0]["record_sha256"] == source
    assert meta["sources"][0]["raw_sha256"]
    assert baseline[4, 0] == 0


def test_rejects_late_stale_and_corrupt_market_packets(tmp_path):
    write_odds(tmp_path, "late", observed=CUTOFF + timedelta(seconds=1))
    write_odds(tmp_path, "stale", updated=CUTOFF - timedelta(hours=49))
    write_odds(tmp_path, "future_update", updated=CUTOFF + timedelta(seconds=1))
    write_odds(tmp_path, "corrupt", corrupt=True)
    q = np.full((11, 11), 1 / 121)
    grid, meta = reconstruct(tmp_path, FIXTURE, CUTOFF, q)
    assert meta["status"] == "insufficient_timestamped_markets"
    assert not meta["sources"]
    np.testing.assert_allclose(grid, q)


def test_inconsistent_optional_market_is_explicitly_excluded(tmp_path):
    write_odds(tmp_path, "conflict", over_35=.63)
    q = np.full((11, 11), 1 / 121)
    grid, meta = reconstruct(tmp_path, FIXTURE, CUTOFF, q)
    assert grid.sum() == pytest.approx(1)
    assert meta["status"] == "reconstructed"
    assert meta["inconsistent_optional_markets"] == ["over_3_5"]
    assert meta["model_margins"]["over_2_5"]["yes"] == pytest.approx(.56)
    assert meta["model_margins"]["over_3_5"]["yes"] <= .56


def test_reconstruction_requires_a_cutoff_before_kickoff(tmp_path):
    with pytest.raises(ValueError, match="precede kickoff"):
        reconstruct(tmp_path, FIXTURE, KICKOFF, np.full((11, 11), 1 / 121))
