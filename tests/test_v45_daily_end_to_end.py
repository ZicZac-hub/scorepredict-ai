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
        # Use the production per-leg diagnostics; the real grids have unequal
        # supports, so a single ragged np.asarray() is not valid.
        print("V45 replay diagnostic:", json.dumps(result["invalid_details"], sort_keys=True))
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


def test_replay_numeric_details_handle_unequal_leg_support_and_reject_changes():
    from copy import deepcopy
    from v45_daily_selection import _replay_numeric_details, _calculation_difference
    original = {"full_score_grids": [[[.4, .6]], [[.2, .3], [.1, .4]]],
                "five_doubles": [{"score1": "0-1", "score2": "1-1",
                                  "first_probability": .6, "second_probability": .4,
                                  "joint_probability": .24}],
                "estimated_coverage": .24, "status": "issued"}
    expected = deepcopy(original)
    expected["full_score_grids"][1][0][0] += 1e-16
    detail = _replay_numeric_details(expected, original)
    assert detail["grid_deltas"][0]["shape"] == [1, 2]
    assert detail["grid_deltas"][0]["different_cells"] == 0
    assert detail["grid_deltas"][1]["shape"] == [2, 2]
    assert detail["grid_deltas"][1]["different_cells"] == 1
    assert 0 < detail["grid_deltas"][1]["max_abs"] < 1e-15
    assert detail["choices_equal"] is True
    assert _calculation_difference(expected, original) == "daily_probability_grid_changed"
    expected["full_score_grids"][1][0][0] = float("nan")
    assert _replay_numeric_details(expected, original)["grid_deltas"][1] == {
        "shape_or_nonfinite_mismatch": True}
    expected["full_score_grids"][1] = [[.2]]
    assert _replay_numeric_details(expected, original)["grid_deltas"][1] == {
        "shape_or_nonfinite_mismatch": True}


def test_bounded_grid_replay_only_accepts_roundoff_on_unselected_cells():
    import math
    from copy import deepcopy
    from v45_daily_selection import _bounded_grid_replay
    grid = [[.25, .25], [.25, .25]]
    original = {"full_score_grids": [deepcopy(grid), deepcopy(grid)],
                "five_doubles": [{"score1": s, "score2": a,
                                  "first_probability": .25, "second_probability": .25,
                                  "joint_probability": .0625}
                                 for s,a in (("0-0","0-0"),("0-0","0-1"),("0-1","0-0"),
                                             ("0-1","0-1"),("1-0","1-0"))],
                "estimated_coverage": .3125, "status": "issued", "lineage": {}}
    expected = deepcopy(original)
    expected["full_score_grids"][0][1][1] = math.nextafter(.25, 1.)
    assert _bounded_grid_replay(expected, original)
    for key, value in (("estimated_coverage", .3126), ("lineage", {"changed":True})):
        changed = deepcopy(expected); changed[key] = value
        assert not _bounded_grid_replay(changed, original)
    changed = deepcopy(expected)
    changed["five_doubles"][0]["joint_probability"] = math.nextafter(.0625, 1.)
    assert not _bounded_grid_replay(changed, original)
    for value in (.25000000001, float("nan"), -1., True, 0.):
        changed = deepcopy(expected); changed["full_score_grids"][0][1][1] = value
        assert not _bounded_grid_replay(changed, original)
    changed = deepcopy(expected)
    changed["full_score_grids"][0][0][0] = math.nextafter(.25, 1.)
    assert not _bounded_grid_replay(changed, original)


def test_bounded_grid_replay_settles_original_and_rejects_material_difference(tmp_path, monkeypatch):
    import math
    from copy import deepcopy
    import v45_daily_selection as daily
    def evidence(model, root, cutoff, **kwargs):
        return {"xg":None,"market":None,"lineup":None}, {
            "score":55,"statuses":{"history":"ready"},"points":{"history":35,"lineup":20}}
    monkeypatch.setattr(daily, "_evidence", evidence)
    for i in (1,2):
        assert append_file_record(make_model(i,NOW+timedelta(minutes=70+i*5)),
                                  root=tmp_path/"v10_prospective",kind="forecasts")
    daily.freeze(root=tmp_path,now=NOW,clock=lambda:NOW)
    path=next((tmp_path/"v45_daily_selection"/"sets").glob("*.json"))
    saved=path.read_bytes()
    original=json.loads(saved)["forecast"]
    real=daily.combine_grids
    def altered(*args):
        result=deepcopy(real(*args))
        selected={p["score1"] for p in result["five_doubles"]}
        for h, row in enumerate(result["full_score_grids"][0]):
            for a,p in enumerate(row):
                if p>0 and f"{h}-{a}" not in selected:
                    row[a]=math.nextafter(p,1.)
                    return result
        raise AssertionError("no unselected positive score")
    monkeypatch.setattr(daily,"combine_grids",altered)
    report=daily.evaluate(root=tmp_path,now=NOW)
    assert report["pending_pairs"]==1 and report["invalid_records"]==0
    assert report["rows"][0]["replay_mode"]==daily.REPLAY_POLICY
    assert report["rows"][0]["five_doubles"]==original["five_doubles"]
    assert report["rows"][0]["estimated_coverage"]==original["estimated_coverage"]
    assert path.read_bytes()==saved
    def bad(*args):
        result=altered(*args)
        result["estimated_coverage"]+=.001
        return result
    monkeypatch.setattr(daily,"combine_grids",bad)
    assert daily.evaluate(root=tmp_path,now=NOW)["invalid_records"]==1
    assert path.read_bytes()==saved


def test_dec04_tail_exception_is_exact_archive_only_and_strict():
    import math
    from copy import deepcopy
    from v45_daily_selection import _bounded_grid_replay, DEC04_ARCHIVE_SHA
    tail = 1e-7
    grid = [[.25, .25], [.25-tail, tail]]
    picks = [("0-0","0-0"), ("0-0","0-1"), ("0-1","0-0"),
             ("0-1","0-1"), ("1-0","1-0")]
    original = {"full_score_grids": [deepcopy(grid), deepcopy(grid)],
                "five_doubles": [{"score1": s, "score2": a,
                                  "first_probability": grid[int(s[0])][int(s[2])],
                                  "second_probability": grid[int(a[0])][int(a[2])],
                                  "joint_probability": grid[int(s[0])][int(s[2])] * grid[int(a[0])][int(a[2])]}
                                 for s,a in picks],
                "estimated_coverage": .3125, "status": "issued", "lineage": {}}
    # Correct the grid mass and the independently recorded coverage.
    for g in original["full_score_grids"]:
        g[0][0] += .25
    for p in original["five_doubles"]:
        h,a=map(int,p["score1"].split("-")); p["first_probability"]=original["full_score_grids"][0][h][a]
        h,a=map(int,p["score2"].split("-")); p["second_probability"]=original["full_score_grids"][1][h][a]
        p["joint_probability"]=p["first_probability"]*p["second_probability"]
    original["estimated_coverage"]=math.fsum(p["joint_probability"] for p in original["five_doubles"])
    expected=deepcopy(original)
    expected["full_score_grids"][0][1][1]=tail+8*math.ulp(tail)
    assert not _bounded_grid_replay(expected, original)
    assert not _bounded_grid_replay(expected, original, archive_sha="unreviewed")
    assert _bounded_grid_replay(expected, original, archive_sha=DEC04_ARCHIVE_SHA)
    for value in (0., tail+1e-18, float("nan")):
        changed=deepcopy(expected); changed["full_score_grids"][0][1][1]=value
        assert not _bounded_grid_replay(changed, original, archive_sha=DEC04_ARCHIVE_SHA)
    changed=deepcopy(expected); changed["full_score_grids"][0][0][0]=math.nextafter(.5,1.)
    assert not _bounded_grid_replay(changed, original, archive_sha=DEC04_ARCHIVE_SHA)
    changed=deepcopy(expected); changed["estimated_coverage"]+=1e-8
    assert not _bounded_grid_replay(changed, original, archive_sha=DEC04_ARCHIVE_SHA)
