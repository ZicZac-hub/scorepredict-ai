"""Synthetic end-to-end V45 ledger test; not a historical accuracy result."""
from datetime import datetime, timedelta, timezone
import json
from forecast_ledger import append_file_record
from v45_daily_selection import freeze, evaluate, SYDNEY

NOW = datetime(2030, 11, 30, 8, tzinfo=timezone.utc)


def make_model(fid, kickoff):
    # A normalized finite score grid; no actual scores in forecast records.
    probabilities = [.28, .34, .22, .10, .04, .015, .005]
    grid = [[a*b for b in probabilities] for a in probabilities]
    return {"provider":"API-Football","fixture_id":str(fid),"model_key":"v8",
            "model_version":"synthetic-v8","input_digest":"synthetic-"+str(fid),
            "home_team_id":str(fid*10+1),"away_team_id":str(fid*10+2),
            "home_team":"Home "+str(fid),"away_team":"Away "+str(fid),
            "competition":"PL","kickoff_utc":kickoff.isoformat(),
            "captured_at_utc":(NOW-timedelta(hours=1)).isoformat(),
            "evidence_as_of_utc":(NOW-timedelta(hours=1)).isoformat(),
            "score_basis":"regulation","score_matrix":grid}


def test_daily_freeze_and_verified_settlement(tmp_path, monkeypatch):
    # Only the evidence adapter is stubbed; real score-grid combination,
    # ledger publication, immutable reload, and verified settlement run.
    def evidence(model, root, cutoff, **kwargs):
        return {"xg":None,"market":None,"lineup":None}, {
            "score":55,"statuses":{"history":"ready"},
            "points":{"history":35,"lineup":20}}
    monkeypatch.setattr("v45_daily_selection._evidence", evidence)
    models = [make_model(i,NOW+timedelta(minutes=70+i*5)) for i in (1,2,3)]
    root=tmp_path/"v10_prospective"
    for m in models:
        assert append_file_record(m,root=root,kind="forecasts")
    day=models[0]["kickoff_utc"][:10]
    day=datetime.fromisoformat(models[0]["kickoff_utc"]).astimezone(SYDNEY).date().isoformat()
    scan=freeze(root=tmp_path,now=NOW,clock=lambda:NOW)
    assert scan["days"][day]["status"]=="frozen"
    assert scan["days"][day]["scanned_fixtures"]==3
    assert scan["days"][day]["eligible_pairs"]==3
    file=tmp_path/"v45_daily_selection"/"sets"/(day+".json")
    original=file.read_bytes()
    assert freeze(root=tmp_path,now=NOW,clock=lambda:NOW)["days"][day]["status"]=="already_frozen"
    assert file.read_bytes()==original
    pending=evaluate(root=tmp_path,now=NOW)
    assert pending["invalid_records"]==0
    assert pending["pending_pairs"]==1 and pending["verified_pairs"]==0
    record=json.loads(original)
    pick=record["forecast"]["five_doubles"][0]
    finished=NOW+timedelta(hours=5)
    finals={}
    for leg,score in zip(record["fixtures"],(pick["score1"],pick["score2"])):
        h,a=map(int,score.split("-"))
        finals[leg["fixture_id"]]={**leg,"home_goals":h,"away_goals":a,
            "status":"FT","score_basis":"regulation","evidence_version":2,
            "verified_at_utc":finished.isoformat()}
    (root/"verified_results.json").write_text(json.dumps(finals))
    result=evaluate(root=tmp_path,now=finished)
    assert result["invalid_records"]==0
    assert result["verified_pairs"]==1 and result["hits"]==1
    assert result["pending_pairs"]==0
    assert file.read_bytes()==original
    # Disagreement between result providers must not create a false settlement.
    conflict=tmp_path/"prematch"
    conflict.mkdir()
    bad={k:dict(v,home_goals=v["home_goals"]+1) for k,v in finals.items()}
    (conflict/"verified_results.json").write_text(json.dumps(bad))
    report=evaluate(root=tmp_path,now=finished)
    assert report["verified_pairs"]==0 and report["pending_pairs"]==1
    assert report["conflicting_results"]==2


def test_exact_parent_lookup_isolated_from_unrelated_corrupt_record(tmp_path):
    from forecast_ledger import read_file_records, LedgerValidationError
    import pytest
    root = tmp_path / "v10_prospective"
    original = make_model(1, NOW+timedelta(hours=2))
    assert append_file_record(original, root=root, kind="forecasts")
    records = read_file_records(root, "forecasts", provider="API-Football", fixture_id="1")
    parent = records[0]["forecast_id"]
    folder = root / "forecasts" / "API-Football" / "1"
    (folder / ("f"*64 + ".json")).write_text("not-json")
    with pytest.raises(LedgerValidationError):
        read_file_records(root, "forecasts", provider="API-Football", fixture_id="1")
    assert read_file_records(root, "forecasts", provider="API-Football",
                             fixture_id="1", forecast_id=parent) == records
    # A corrupted exact parent still fails closed.
    (folder / (parent+".json")).write_text("not-json")
    with pytest.raises(LedgerValidationError):
        read_file_records(root, "forecasts", provider="API-Football",
                          fixture_id="1", forecast_id=parent)


def test_invalid_record_reports_reason(tmp_path):
    folder = tmp_path / "v45_daily_selection" / "sets"
    folder.mkdir(parents=True)
    (folder / "2030-11-30.json").write_text("{invalid")
    result = evaluate(root=tmp_path, now=NOW)
    assert result["invalid_records"] == 1
    assert result["verified_pairs"] == 0
    assert result["invalid_reasons"] == {"JSONDecodeError": 1}
    assert result["invalid_details"] == [{"day": "2030-11-30", "reason": "JSONDecodeError"}]


def test_december_1_archived_pair_replays_when_present():
    # Replay the actual incident against archived pre-match inputs, not a new
    # prediction. No external calls and no mutation of the archived ledger.
    from pathlib import Path
    import pytest
    data = Path(__file__).resolve().parents[1] / "data"
    frozen = data / "v45_daily_selection" / "sets" / "2026-12-01.json"
    if not frozen.is_file():
        pytest.skip("December 1 incident archive not present")
    original = frozen.read_bytes()
    result = evaluate(root=data, now=datetime.fromisoformat("2026-11-30T19:12:24.994907+00:00"))
    day_rows = [row for row in result["rows"] if row["day"] == "2026-12-01"]
    if not day_rows:
        # A digest difference alone does not show whether the underlying
        # calculation changed or merely encountered platform-level rounding.
        # Report bounded numeric deltas; never accept a mismatched record here.
        import math
        import numpy as np
        from five_double_accuracy import _sources
        from v45_daily_selection import _evidence, _references, combine_grids, utc, _calculation_difference
        row = json.loads(original)
        cutoff = utc(row["cutoff_utc"])
        models = _sources(data / "v10_prospective",
                          dict(zip(("first", "second"), row["fixtures"])),
                          utc(row["predicted_at_utc"]))
        bundles = [_evidence(m, data, cutoff, allow_near=True)[0] for m in models]
        expected = combine_grids([m["score_matrix"] for m in models], bundles)
        stored = row["forecast"]
        def numeric_delta(a, b):
            x, y = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
            if x.shape != y.shape or not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):
                return {"shape_or_nonfinite_mismatch": True}
            d = np.abs(x - y)
            return {"max_abs": float(d.max()), "l1": float(d.sum()),
                    "different_cells": int(np.count_nonzero(d))}
        if expected["status"] == "issued":
            print("V45 replay diagnostic:", json.dumps({
                "numpy_version": np.__version__,
                "reason": _calculation_difference(expected, stored),
                "references_equal": _references(bundles) == row["component_sources"],
                "grid_delta": numeric_delta(expected["full_score_grids"], stored["full_score_grids"]),
                "choices_equal": [(p["score1"], p["score2"]) for p in expected["five_doubles"]] ==
                                 [(p["score1"], p["score2"]) for p in stored["five_doubles"]],
                "coverage_delta": abs(expected["estimated_coverage"] - stored["estimated_coverage"]),
                "joint_delta": numeric_delta([p["joint_probability"] for p in expected["five_doubles"]],
                                             [p["joint_probability"] for p in stored["five_doubles"]])
            }, sort_keys=True))
    assert len(day_rows) == 1, result["invalid_details"]
    assert day_rows[0]["status"] == "pending"
    assert frozen.read_bytes() == original


def test_replay_diagnostics_distinguish_exact_numeric_and_structural_changes():
    from copy import deepcopy
    from v45_daily_selection import _calculation_difference
    expected = {"full_score_grids": [[[.4, .6]], [[.3, .7]]],
                "five_doubles": [{"score1": "0-1", "score2": "0-1",
                                  "joint_probability": .42}],
                "estimated_coverage": .42, "status": "issued",
                "lineage": {"numerical_ai_weight": 0.0}}
    changed = deepcopy(expected)
    changed["full_score_grids"][0][0][0] += 1e-16
    assert _calculation_difference(expected, changed) == "daily_probability_grid_changed"
    changed = deepcopy(expected)
    changed["five_doubles"][0]["score1"] = "1-0"
    assert _calculation_difference(expected, changed) == "daily_selected_scores_changed"
    changed = deepcopy(expected)
    changed["five_doubles"][0]["joint_probability"] += .01
    assert _calculation_difference(expected, changed) == "daily_joint_probabilities_changed"
    changed = deepcopy(expected)
    changed["estimated_coverage"] += .01
    assert _calculation_difference(expected, changed) == "daily_coverage_changed"
    changed = deepcopy(expected)
    changed["lineage"]["numerical_ai_weight"] = .1
    assert _calculation_difference(expected, changed) == "daily_calculation_metadata_changed"
    changed = deepcopy(expected)
    changed["full_score_grids"].pop()
    assert _calculation_difference(expected, changed) == "daily_calculation_structure_changed"
