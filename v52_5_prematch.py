"""Capture and replay the full-evidence V52 inputs used by V52.5 research.

The training population consists of original hash-checked V52 locks. The
archive loader never rebuilds evidence from today's caches. Older locks supply
stored six-decimal score grids. New snapshots also preserve the inputs needed
to verify the V51 pool and V52 layer at full precision.
"""
from collections import Counter
import json
from pathlib import Path

import numpy as np

import v47_pro_five as V
import v51_model as M
import v51_settle

SCHEMA = "v52-5-prematch-v1"
V52_VERSION = "v52-calibrated-ensemble-v1"


def _grid(values, *, rounded=False):
    grid = np.asarray(values, dtype=float)
    tolerance = M.G * M.G * 0.5e-6 + 1e-10 if rounded else 1e-9
    if (grid.shape != (M.G, M.G) or not np.isfinite(grid).all()
            or (grid < 0).any() or abs(float(grid.sum()) - 1.0) > tolerance):
        raise ValueError("invalid_score_grid")
    return grid / grid.sum() if rounded else grid


def _before_cutoff(stamp, cutoff):
    if stamp and V.utc(stamp) > cutoff:
        raise ValueError("source_after_cutoff")


def _verify_inputs(inputs, cutoff, *, market_only=False):
    if V.utc(inputs["cutoff_utc"]) != cutoff or inputs.get("reconstructed") is not False:
        raise ValueError("unverified_input_cutoff")
    forecast = inputs["forecast"]
    odds = inputs["odds"]
    if market_only:
        if not odds.get("quotes_sha256") or not odds.get("newest_receipt_utc"):
            raise ValueError("missing_market_only_quote_reference")
    elif not forecast.get("forecast_id") or not forecast.get("input_digest"):
        raise ValueError("missing_forecast_reference")
    if not forecast.get("captured_at_utc"):
        raise ValueError("missing_forecast_receipt")
    _before_cutoff(forecast["captured_at_utc"], cutoff)
    for field in ("oldest_receipt_utc", "newest_receipt_utc", "newest_provider_update_utc"):
        _before_cutoff(odds.get(field), cutoff)
    for item in (inputs.get("parts") or {}).values():
        if item:
            if item.get("reconstructed"):
                raise ValueError("reconstructed_part")
            _before_cutoff(item["received_at_utc"], cutoff)
    for item in inputs.get("history_lists") or ():
        # The current cache file can have been refreshed later. Only the
        # first receipt of the specific games in this input matters.
        _before_cutoff(item["newest_receipt_utc"], cutoff)
    for field in ("statistics", "previous_lineups"):
        for item in (inputs.get(field) or {}).values():
            _before_cutoff(item["received_at_utc"], cutoff)


def snapshot(root, model, cutoff, weights, *, inputs=None):
    """Freeze exactly the leg inputs seen by the live full-evidence model."""
    import v51_full_evidence as F51
    import v52_live

    cutoff = V.utc(cutoff)
    row = model["row"]
    fixture = row["forecast"]
    if not cutoff < V.utc(fixture["kickoff_utc"]):
        raise ValueError("not_pre_kickoff")
    inputs = inputs if inputs is not None else F51.leg_inputs(root, model, cutoff)
    _verify_inputs(inputs, cutoff, market_only=fixture.get("model_key") == "market_only")
    features = model["feats"]
    layer = model["v52_layer"]
    _before_cutoff(weights.get("fitted_at_utc"), cutoff)
    _before_cutoff(layer.get("fitted_at_utc"), cutoff)
    comps = model["comps"]
    present = {name: grid is not None for name, grid in comps.items()}
    pool = {name: float(weights["params"].get("w_" + name, 0.0)) for name in comps if present[name]}
    raw = row.get("v48_probs") or row.get("probs") or {}
    payload = {
        "schema": SCHEMA,
        "fixture_id": str(fixture["fixture_id"]),
        "home_team_id": str(fixture["home_team_id"]),
        "away_team_id": str(fixture["away_team_id"]),
        "kickoff_utc": V.utc(fixture["kickoff_utc"]).isoformat(),
        "cutoff_utc": cutoff.isoformat(),
        "model_versions": {"base": F51.VERSION, "calibrated": v52_live.VERSION},
        "forecast_model_key": fixture.get("model_key"),
        "source_references": inputs,
        "features": features,
        "feature_availability": {name: features[flag] for name, flag in M.GROUP_FLAGS.items()},
        "component_availability": present,
        "component_expected_goals": {name: list(M.expected_goals(grid)) for name, grid in comps.items()
                                     if present[name]},
        "component_grids": {name: _grid(grid).tolist() for name, grid in comps.items() if pool.get(name)},
        "component_pool_weights": {"market": 1.0 - min(sum(pool.values()), 0.95), **pool},
        "evidence_quality": model["quality"],
        "v51_weights": weights,
        "v51_market_fallback": model["info"].get("grid_check_failed"),
        "v52_layer": layer,
        "raw_score_probabilities": {f"{h}-{a}": float(prob) for (h, a), prob in raw.items()},
        "market_grid": _grid(model["market"]).tolist(),
        "v51_grid": _grid(model["v51_matrix"]).tolist(),
        "v52_grid": _grid(model["matrix"]).tolist(),
    }
    payload = json.loads(json.dumps(payload, allow_nan=False))
    payload["snapshot_sha256"] = V.digest(payload)
    return payload


def replay(snapshot_data):
    """Replay new snapshots using the two production probability combiners."""
    import v51_full_evidence as F51
    import v52_live

    body = {k: v for k, v in snapshot_data.items() if k != "snapshot_sha256"}
    if body["schema"] != SCHEMA or V.digest(body) != snapshot_data["snapshot_sha256"]:
        raise ValueError("snapshot_integrity")
    if body["model_versions"] != {"base": F51.VERSION, "calibrated": v52_live.VERSION}:
        raise ValueError("snapshot_model_version")
    cutoff = V.utc(body["cutoff_utc"])
    if not cutoff < V.utc(body["kickoff_utc"]):
        raise ValueError("not_pre_kickoff")
    _verify_inputs(body["source_references"], cutoff, market_only=body["forecast_model_key"] == "market_only")
    weights, layer = body["v51_weights"], body["v52_layer"]
    _before_cutoff(weights.get("fitted_at_utc"), cutoff)
    _before_cutoff(layer.get("fitted_at_utc"), cutoff)
    market = _grid(body["market_grid"])
    comps = {name: _grid(grid) for name, grid in body["component_grids"].items()}
    params = weights["params"]
    v51 = market if body["v51_market_fallback"] else M.combine(market, comps, params, body["features"], params)
    raw = {V._score_key(score.split("-")): value for score, value in body["raw_score_probabilities"].items()}
    v52, info = v52_live.apply_layer(v51, raw, layer)
    if (info["status"] != layer["status"] or not np.allclose(v51, _grid(body["v51_grid"]), atol=1e-12, rtol=0)
            or not np.allclose(v52, _grid(body["v52_grid"]), atol=1e-12, rtol=0)):
        raise ValueError("snapshot_replay_mismatch")
    return {"market": market, "v51": v51, "v52": v52}


def _original_lock(path, record):
    if record["version"] != V52_VERSION or record.get("status") != "frozen" or record.get("prospective") is not True:
        raise ValueError("not_original_v52_lock")
    leg, = v51_settle._intact(record, path.parent.name)
    kickoff, cutoff = V.utc(leg["kickoff_utc"]), V.utc(record["cutoff_utc"])
    predicted = V.utc(record["predicted_at_utc"])
    if (str(leg["fixture_id"]) != path.stem or leg.get("provider") != "API-Football"
            or V.sydney_day(kickoff) != path.parent.name or not cutoff <= predicted < kickoff):
        raise ValueError("invalid_lock_identity_or_time")
    inputs = record["v51_inputs"]
    _verify_inputs(inputs, cutoff, market_only=leg.get("model_key") == "market_only")
    forecast = inputs["forecast"]
    if any(str(forecast.get(field)) != str(leg.get(leg_field)) for field, leg_field in (
            ("forecast_id", "forecast_id"), ("input_digest", "input_digest"),
            ("captured_at_utc", "forecast_captured_at_utc"))):
        raise ValueError("forecast_reference_mismatch")
    _before_cutoff(record["weights"].get("fitted_at_utc"), cutoff)
    _before_cutoff(record["v52_layer"].get("fitted_at_utc"), cutoff)
    return leg, kickoff, cutoff, predicted


def _archived_grids(record, leg, cutoff):
    snap = record.get("v52_5_prematch")
    frozen = {name: _grid(record[name + "_grid"], rounded=True) for name in ("market", "v51", "v52")}
    if not snap:
        return frozen, "original_v52_rounded_lock"
    if (any(str(snap[field]) != str(leg[field]) for field in ("fixture_id", "home_team_id", "away_team_id"))
            or V.utc(snap["kickoff_utc"]) != V.utc(leg["kickoff_utc"])
            or V.utc(snap["cutoff_utc"]) != cutoff):
        raise ValueError("snapshot_identity_mismatch")
    grids = replay(snap)
    if any([[round(float(p), 6) for p in row] for row in snap[name + "_grid"]] != record[name + "_grid"]
           for name in grids):
        raise ValueError("snapshot_record_grid_mismatch")
    return grids, "original_v52_reproducible_lock"


def load_settled(root, as_of, *, before_day=None, exclude_day=None, finals=None):
    """Return authenticated per-game records and exclusion counts as of an instant.

    Replay rows carry the settlement availability timestamp. Chronological
    folds must apply it at each training boundary, even within this cohort.
    A full eligible daily slate cannot be inferred from per-game locks.
    """
    import v52_live

    root, as_of = Path(root), V.utc(as_of)
    finals = V._results(root) if finals is None else finals
    files = sorted((root / V.OUT_NAME / v52_live.GAME_DIR).glob("*/*.json"))
    eligible, excluded, counts = [], Counter(), Counter()
    for path in files:
        if exclude_day is not None and exclude_day(path.parent.name):
            excluded["excluded_protocol_day"] += 1
            continue
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
            leg, kickoff, cutoff, predicted = _original_lock(path, record)
            day, fid = record["sydney_date"], str(leg["fixture_id"])
            if predicted >= as_of or (before_day and day >= before_day):
                raise ValueError("lock_outside_requested_window")
            counts[fid] += 1
            state = v51_settle.leg_state(root, leg, predicted, finals, as_of)
            if state["state"] != "verified":
                raise ValueError("settlement_" + state["reason"])
            result = finals[("API-Football", fid)]
            if not result.get("verified_at_utc"):
                raise ValueError("missing_result_receipt")
            verified = V.utc(result["verified_at_utc"])
            corrected = V.utc(result["corrected_at_utc"]) if result.get("corrected_at_utc") else verified
            if not verified <= corrected <= as_of:
                raise ValueError("correction_not_available")
            grids, provenance = _archived_grids(record, leg, cutoff)
            eligible.append({"fixture_id": fid, "day": day, "kickoff_utc": kickoff.isoformat(),
                             "cutoff_utc": cutoff.isoformat(), "predicted_at_utc": predicted.isoformat(),
                             "settlement_available_at_utc": corrected.isoformat(),
                             "league_id": leg.get("league_id"), "actual": tuple(map(int, state["score"].split("-"))),
                             "home_team_id": str(leg["home_team_id"]), "away_team_id": str(leg["away_team_id"]),
                             "record_sha256": record["record_sha256"], "provenance": provenance,
                             "evidence": record.get("evidence") or {}, "grids": grids})
        except ValueError as exc:
            reason = str(exc)
            excluded[reason if reason.replace("_", "").isalnum() and len(reason) < 100 else "invalid_archive_value"] += 1
        except (KeyError, TypeError, OSError, AttributeError, OverflowError):
            excluded["unreadable_archive_record"] += 1
    rows = [row for row in eligible if counts[row["fixture_id"]] == 1]
    excluded["duplicate_fixture"] += len(eligible) - len(rows)
    return rows, {"records_scanned": len(files), "rows": len(rows), "days": len({row["day"] for row in rows}),
                  "excluded": {reason: count for reason, count in sorted(excluded.items()) if count},
                  "provenance": dict(Counter(row["provenance"] for row in rows))}
