"""V52.5 uses known-at-lock full-evidence grids and verified labels."""
from datetime import timedelta
import json

import numpy as np
import pytest

import v47_pro_five as V
import v51_model as M
import v52_5_prematch as P
import v52_live

CUTOFF = V.utc("2026-12-13T15:00:00Z")
KICKOFF = CUTOFF + timedelta(hours=1)
AS_OF = KICKOFF + timedelta(hours=3)


def _fixture():
    return {"fixture_id": "12", "home_team_id": "21", "away_team_id": "22", "provider": "API-Football",
            "kickoff_utc": KICKOFF.isoformat(), "model_key": "captured",
            "forecast_id": "f12", "input_digest": "d12", "forecast_captured_at_utc": CUTOFF.isoformat()}


def _inputs():
    return {"cutoff_utc": CUTOFF.isoformat(), "reconstructed": False, "odds": {},
            "forecast": {"forecast_id": "f12", "input_digest": "d12", "captured_at_utc": CUTOFF.isoformat()}}


def _model():
    market = M.dc_matrix(1.7, 0.8)
    history = M.dc_matrix(1.8, 0.6)
    features = {flag: False for flag in M.GROUP_FLAGS.values()}
    weights = {"params": {"w_history": 0.2}, "fitted_at_utc": CUTOFF.isoformat()}
    q51 = M.combine(market, {"history": history}, weights["params"], features, weights["params"])
    raw = M.to_probs(market)
    q52, layer = v52_live.apply_layer(q51, raw, {"params": {"w_dc": 0.3}, "fitted_at_utc": CUTOFF.isoformat()})
    model = {"row": {"forecast": _fixture(), "probs": raw}, "market": market,
             "v51_matrix": q51, "matrix": q52, "feats": features, "v52_layer": layer,
             "comps": {"history": history, "xg": None}, "quality": {}, "info": {}}
    return model, weights


def _record(tmp_path, **changes):
    model, weights = _model()
    fixture = _fixture()
    day = V.sydney_day(KICKOFF)
    record = {"fixture": fixture, "sydney_date": day, "version": v52_live.VERSION, "status": "frozen",
              "prospective": True, "cutoff_utc": CUTOFF.isoformat(), "predicted_at_utc": CUTOFF.isoformat(),
              "v51_inputs": _inputs(), "weights": weights, "v52_layer": model["v52_layer"],
              **{key: v52_live._round(model[grid]) for key, grid in (
                  ("market_grid", "market"), ("v51_grid", "v51_matrix"), ("v52_grid", "matrix"))},
              **changes}
    record["record_sha256"] = V.digest(record)
    path = tmp_path / V.OUT_NAME / v52_live.GAME_DIR / day / "12.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record), encoding="utf-8")
    return model, weights, path


def _finals(**changes):
    return {("API-Football", "12"): {**_fixture(), "home_goals": 2, "away_goals": 0,
                                   "verified_at_utc": (KICKOFF + timedelta(hours=2)).isoformat(),
                                   "status": "AET", "score_basis": "regulation", **changes}}


def test_snapshot_replays_identical_live_market_and_full_evidence_grids(tmp_path):
    model, weights = _model()
    snap = P.snapshot(tmp_path, model, CUTOFF, weights, inputs=_inputs())
    got = P.replay(snap)
    assert got["v51"] == pytest.approx(model["v51_matrix"])
    assert got["v52"] == pytest.approx(model["matrix"])
    assert not np.allclose(got["v51"], got["market"])
    assert snap["component_pool_weights"]["market"] == pytest.approx(0.8)
    assert snap["component_availability"]["xg"] is False
    _record(tmp_path, v52_5_prematch=snap)
    rows, audit = P.load_settled(tmp_path, AS_OF, finals=_finals())
    assert len(rows) == 1
    assert rows[0]["grids"]["v52"] == pytest.approx(model["matrix"])
    assert audit["provenance"] == {"original_v52_reproducible_lock": 1}
    snap["fixture_id"] = "99"
    with pytest.raises(ValueError, match="snapshot_integrity"):
        P.replay(snap)


def test_archive_accepts_only_original_pre_kickoff_regulation_locks(tmp_path):
    _, _, path = _record(tmp_path)
    rows, audit = P.load_settled(tmp_path, AS_OF, finals=_finals())
    assert rows[0]["actual"] == (2, 0)
    assert rows[0]["provenance"] == "original_v52_rounded_lock"
    assert audit["days"] == 1
    assert rows[0]["grids"]["v52"].sum() == pytest.approx(1.0)
    rows, audit = P.load_settled(tmp_path, AS_OF, before_day=V.sydney_day(KICKOFF), finals=_finals())
    assert not rows and audit["excluded"] == {"lock_outside_requested_window": 1}
    record = json.loads(path.read_text())
    record["v52_grid"][0][0] = 0.9
    path.write_text(json.dumps(record))
    rows, audit = P.load_settled(tmp_path, AS_OF, finals=_finals())
    assert not rows and audit["excluded"] == {"record_integrity": 1}


@pytest.mark.parametrize("result_changes,reason", [
    ({"score_basis": "extra_time"}, "settlement_no_regulation_final"),
    ({"verified_at_utc": None}, "missing_result_receipt"),
    ({"corrected_at_utc": (AS_OF + timedelta(seconds=1)).isoformat()}, "correction_not_available"),
    ({"home_team_id": "22", "away_team_id": "21"}, "settlement_identity_mismatch"),
])
def test_archive_excludes_unverified_or_not_yet_available_labels(tmp_path, result_changes, reason):
    _record(tmp_path)
    rows, audit = P.load_settled(tmp_path, AS_OF, finals=_finals(**result_changes))
    assert not rows and audit["excluded"] == {reason: 1}


def test_cache_receipt_after_cutoff_is_not_valid_point_in_time_evidence(tmp_path):
    model, weights = _model()
    inputs = _inputs()
    inputs["statistics"] = {"10": {"received_at_utc": KICKOFF.isoformat(), "record_sha256": "10"}}
    with pytest.raises(ValueError, match="source_after_cutoff"):
        P.snapshot(tmp_path, model, CUTOFF, weights, inputs=inputs)
    _record(tmp_path, v51_inputs=inputs)
    rows, audit = P.load_settled(tmp_path, AS_OF, finals=_finals())
    assert not rows and audit["excluded"] == {"source_after_cutoff": 1}
