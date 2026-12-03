from datetime import datetime, timedelta, timezone
from v45_daily_selection import _distinct, _eligible, _quality_ready, _rank, rank_pairs

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)

def model(fid, h, a, lead=60):
    return {"provider": "API-Football", "fixture_id": str(fid), "home_team": h,
            "away_team": a, "home_team_id": h, "away_team_id": a, "model_key": "v8",
            "captured_at_utc": (NOW-timedelta(minutes=30)).isoformat(),
            "kickoff_utc": (NOW+timedelta(minutes=lead)).isoformat(),
            "score_matrix": [[.2,.3],[.3,.2]]}

def test_evidence_gate_and_rank():
    assert not _quality_ready({"score": 65, "statuses": {"history": "missing"}})
    assert not _quality_ready({"score": 35, "statuses": {"history": "ready"}})
    assert _quality_ready({"score": 55, "statuses": {"history": "ready"}})
    assert _rank(.08, 55, 100) < _rank(.07, 80, 80)

def test_reject_started_future_capture_and_repeated_teams():
    assert _eligible(model(1,"A","B"),NOW)
    assert not _eligible(model(1,"A","B",lead=5),NOW)
    assert not _eligible({**model(1,"A","B"),"captured_at_utc":(NOW+timedelta(minutes=1)).isoformat()},NOW)
    assert not _distinct(model(1,"A","B"),model(2,"B","C"))
    assert _distinct(model(1,"A","B"),model(2,"C","D"))

def test_all_pairs_ranked(monkeypatch):
    def combine(grids, bundles):
        return {"status":"issued", "estimated_coverage": .08}
    monkeypatch.setattr("v45_daily_selection.combine_grids", combine)
    rows = [(model(i,*names), {"score":score}, {}) for i,names,score in
            [(1,("A","B"),55),(2,("C","D"),80),(3,("E","F"),100)]]
    ranked = rank_pairs(rows)
    assert len(ranked) == 3
    assert {m["fixture_id"] for m in ranked[0][1]} == {"2","3"}


def test_gate_diagnostics_distinguish_history_and_sportmonks(monkeypatch, tmp_path):
    import json
    from v45_daily_selection import _scan
    from v10_prospective import utc
    rows = [dict(model(1, "A", "B"), forecast_id="original-one"),
            dict(model(2, "C", "D"), forecast_id="original-two")]
    for row in rows:
        path = tmp_path / "v10_prospective" / "forecasts" / row["provider"] / row["fixture_id"] / (row["forecast_id"] + ".json")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(row))
    monkeypatch.setattr("v45_daily_selection._forecast", lambda raw: raw)
    def evidence(row, root, cutoff):
        history = row["fixture_id"] == "2"
        points = {"history": 35 if history else 0, "xg": 25, "market": 0, "lineup": 0}
        quality = {"score": sum(points.values()), "points": points,
                   "statuses": {"history": "ready" if history else "missing",
                                "xg": "qualified", "market": "missing_or_stale",
                                "lineup": "window_not_open"},
                   "evidence_captured_utc": {"xg": cutoff.isoformat()}}
        return {"xg": {"reference": {"provider": "Sportmonks"}}}, quality
    monkeypatch.setattr("v45_daily_selection._evidence", evidence)
    diagnostics = []
    days, counts, rejected = _scan(tmp_path, NOW, diagnostics=diagnostics)
    assert sum(counts.values()) == 2
    assert rejected["insufficient_evidence"] == 1
    assert sum(len(v) for v in days.values()) == 1
    assert _scan(tmp_path, NOW) == (days, counts, rejected)
    first, second = diagnostics
    assert not first["qualified"] and not first["forecasts"][0]["history_ready"]
    assert first["forecasts"][0]["xg_provider"] == "Sportmonks"
    assert first["forecasts"][0]["score"] == 25
    assert second["qualified"] and second["forecasts"][0]["score"] == 60


def test_daily_selection_refreshes_after_successful_main_evidence_collection():
    from pathlib import Path
    workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/v45-daily-selection.yml").read_text()
    assert 'workflows: ["Capture verified pre-match evidence", "Verify prospective prediction results", "Backfill independently verified final scores"]' in workflow
    assert "types: [completed]" in workflow
    assert "github.event.workflow_run.conclusion == 'success'" in workflow
    assert "github.event.workflow_run.head_branch == 'main'" in workflow
    assert "github.event.workflow_run.head_repository.full_name == github.repository" in workflow
    assert "ref: main" in workflow
    assert "python v45_daily_selection.py --freeze" in workflow
    assert "cancel-in-progress: false" in workflow


def test_preflight_distinguishes_future_window_and_stale_original_without_issuing(tmp_path, monkeypatch):
    import json
    from v45_daily_selection import _scan
    rows = [dict(model(1,"A","B",lead=1800),forecast_id="future"),
            dict(model(2,"C","D"),forecast_id="stale",
                 captured_at_utc=(NOW-timedelta(hours=25)).isoformat()),
            dict(model(3,"E","F",lead=10),forecast_id="late"),
            dict(model(4,"G","H"),forecast_id="fresh")]
    for row in rows:
        path=tmp_path/"v10_prospective"/"forecasts"/row["provider"]/row["fixture_id"]/(row["forecast_id"]+".json")
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(row))
    monkeypatch.setattr("v45_daily_selection._forecast",lambda raw:raw)
    calls=[]
    def evidence(row,root,cutoff):
        calls.append(row["fixture_id"])
        return {}, {"score":60,"statuses":{"history":"ready"}}
    monkeypatch.setattr("v45_daily_selection._evidence",evidence)
    preflight=[]
    days, counts, rejected=_scan(tmp_path,NOW,preflight=preflight)
    assert sum(counts.values())==1
    assert calls==["4"]
    assert {r["fixture_id"]:r["status"] for r in preflight}=={
        "1":"outside_24h_selection_window","2":"forecast_refresh_needed",
        "3":"too_close_to_kickoff","4":"in_selection_window"}
    assert _scan(tmp_path,NOW)==(days,counts,rejected)


def test_pair_diagnostics_distinguish_overlap_and_low_coverage(monkeypatch):
    from collections import Counter
    monkeypatch.setattr("v45_daily_selection.combine_grids",
                        lambda *a:{"status":"issued","estimated_coverage":.01})
    rows=[(model(i,*teams),{"score":80},{}) for i,teams in
          [(1,("A","B")),(2,("B","C")),(3,("D","E"))]]
    reasons=Counter()
    assert rank_pairs(rows,diagnostics=reasons)==[]
    assert reasons=={"overlapping_or_incompatible_fixtures":1,"below_minimum_coverage":2}


def test_early_preview_is_separate_and_write_once(tmp_path, monkeypatch):
    import json
    from v45_daily_selection import freeze
    day = "2026-12-01"
    models = [dict(model(1, "A", "B", lead=480), forecast_id="a", input_digest="a"),
              dict(model(2, "C", "D", lead=500), forecast_id="b", input_digest="b")]
    quality = {"score": 60, "statuses": {"history": "ready"}}
    rows = [(m, quality, {}) for m in models]
    monkeypatch.setattr("v45_daily_selection._scan",
                        lambda *args, **kwargs: ({day: rows}, {day: 2}, {}))
    def forecast(score):
        return {"estimated_coverage": .06,
                "five_doubles": [{"score1": score, "score2": "1-1"}]}
    monkeypatch.setattr("v45_daily_selection.rank_pairs",
                        lambda *a, **k: [(.036, models, [quality]*2, [{}, {}], forecast("2-1"))])
    first = freeze(root=tmp_path, now=NOW)["days"][day]
    assert first["status"] == "waiting_for_daily_decision"
    assert first["preview"]["official_frozen"] is False
    preview_path = tmp_path / "v45_daily_selection" / "first_previews" / (day + ".json")
    official_path = tmp_path / "v45_daily_selection" / "sets" / (day + ".json")
    assert preview_path.exists() and not official_path.exists()
    original = preview_path.read_bytes()
    monkeypatch.setattr("v45_daily_selection.rank_pairs",
                        lambda *a, **k: [(.036, models, [quality]*2, [{}, {}], forecast("1-1"))])
    updated = freeze(root=tmp_path, now=NOW+timedelta(minutes=10))["days"][day]
    assert updated["preview"]["five_doubles"][0]["score1"] == "1-1"
    assert preview_path.read_bytes() == original
    assert not official_path.exists()
    # Once a day is officially frozen the preview must never replace it.
    official_path.parent.mkdir(parents=True, exist_ok=True)
    official_path.write_text(json.dumps({"sentinel": True}))
    frozen = freeze(root=tmp_path, now=NOW+timedelta(minutes=20))["days"][day]
    assert frozen["status"] == "already_frozen" and "preview" not in frozen
    assert json.loads(official_path.read_text()) == {"sentinel": True}
