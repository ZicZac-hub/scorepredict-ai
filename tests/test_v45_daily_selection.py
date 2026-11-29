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
