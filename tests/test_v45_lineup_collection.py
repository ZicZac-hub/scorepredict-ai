from datetime import datetime, timedelta, timezone
import v45_lineup_collection as priority
import v45_lineups as lineups

NOW = datetime(2032, 8, 17, 17, 30, tzinfo=timezone.utc)

def fixture(fid, lead):
    return {"provider":"API-Football", "fixture_id":str(fid),
            "home_team_id":str(fid*10+1), "away_team_id":str(fid*10+2),
            "home_team":"Home Town", "away_team":"Away Town",
            "kickoff_utc":(NOW+timedelta(minutes=lead)).isoformat(),
            "model_key":"v8", "forecast_id":str(fid), "input_digest":"synthetic",
            "captured_at_utc":(NOW-timedelta(hours=1)).isoformat()}

def test_prioritizes_ready_history_even_if_other_fixture_kicks_off_first(tmp_path,monkeypatch):
    first, second = fixture(11,25), fixture(12,30)
    near = dict(second, model_key="v8_near",forecast_id="near",
                captured_at_utc=(NOW-timedelta(minutes=20)).isoformat())
    monkeypatch.setattr(priority,"history_status",
                        lambda row,*a: "ready" if row is near else "missing")
    kwargs=dict(now=NOW,root=tmp_path,history_root=tmp_path/"history")
    assert priority.prioritized_originals([first,second,near],**kwargs)==[near]
    key=lineups.digest(lineups._event(near))
    attempt=tmp_path/"lineups"/"attempts"/key/"announcement.json"
    attempt.parent.mkdir(parents=True)
    attempt.write_text("{}")
    assert priority.prioritized_originals([first,second,near],**kwargs)==[first,second,near]

def test_conflicting_identity_cannot_be_selected(tmp_path,monkeypatch):
    first, second = fixture(11,25), fixture(12,30)
    conflict=dict(first,home_team_id="999")
    monkeypatch.setattr(priority,"history_status",lambda *a:"ready")
    assert priority.prioritized_originals([first,conflict,second],now=NOW,
                     root=tmp_path,history_root=tmp_path/"history")==[second]

def test_launcher_preserves_existing_collector_budget_and_clock(tmp_path,monkeypatch):
    row=fixture(11,30)
    monkeypatch.setattr(priority,"history_status",lambda *a:"ready")
    captured={}
    def fake(**kwargs):
        captured.update(kwargs)
        return {"reason":"synthetic"}
    monkeypatch.setattr(lineups,"collect",fake)
    env={"V45_LINEUP_DAILY_REQUESTS":"1"}
    assert priority.collect(root=tmp_path,source=tmp_path/"original",now=NOW,
        clock=lambda:NOW,originals=[row],environ=env)=={"reason":"synthetic"}
    assert captured["originals"]==[row]
    assert captured["environ"] is env
    assert captured["now"]==captured["clock"]()==NOW
