"""Verified results are re-checked; a confirmed provider correction replaces the shown score."""
from datetime import datetime, timedelta, timezone
import json

import result_recheck as R
import v47_pro_five as V

KO = datetime(2026, 12, 12, 15, 0, tzinfo=timezone.utc)
VERIFIED = KO + timedelta(hours=2)


def _item(fid, h, a, status="FT", home_id=1, away_id=2):
    return {"fixture": {"id": int(fid), "date": KO.isoformat(), "status": {"short": status}},
            "league": {"id": 39, "name": "Premier League", "season": 2026, "country": "England"},
            "teams": {"home": {"id": home_id, "name": "Home FC"}, "away": {"id": away_id, "name": "Away FC"}},
            "goals": {"home": h, "away": a},
            "score": {"fulltime": {"home": h, "away": a}, "halftime": {"home": 0, "away": 0},
                      "extratime": {"home": None, "away": None}, "penalty": {"home": None, "away": None}}}


def _store(root, fid="77", h=1, a=0):
    rec = {"provider": "API-Football", "fixture_id": fid, "home_team_id": "1", "away_team_id": "2",
           "home_team": "Home FC", "away_team": "Away FC", "league_id": 39, "kickoff_utc": KO.isoformat(),
           "home_goals": h, "away_goals": a, "status": "FT", "score_basis": "regulation", "evidence_version": 2,
           "verified_at_utc": VERIFIED.isoformat(), "source": "test"}
    path = root / V.OUT_NAME / "results" / f"{fid}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec))
    return rec


def test_schedule_asks_again_at_2h_12h_2d_and_7d(tmp_path):
    _store(tmp_path)
    finals = V._results(tmp_path)
    assert R.due(tmp_path, finals, VERIFIED + timedelta(hours=1), priority=set()) == []
    assert R.due(tmp_path, finals, VERIFIED + timedelta(hours=2, minutes=1), priority=set()) == ["77"]
    R.compare(tmp_path, _item(77, 1, 0), finals[("API-Football", "77")], VERIFIED + timedelta(hours=2))
    assert R.due(tmp_path, finals, VERIFIED + timedelta(hours=5), priority=set()) == []
    assert R.due(tmp_path, finals, VERIFIED + timedelta(hours=12, minutes=1), priority=set()) == ["77"]
    assert R.due(tmp_path, finals, VERIFIED + timedelta(days=9), priority=set()) == []      # outside the window


def test_an_old_result_first_checked_late_keeps_the_spacing(tmp_path):
    _store(tmp_path)
    finals = V._results(tmp_path)
    late = VERIFIED + timedelta(days=3)
    R.compare(tmp_path, _item(77, 1, 0), finals[("API-Football", "77")], late)
    assert R.due(tmp_path, finals, late + timedelta(hours=1), priority=set()) == []
    assert R.due(tmp_path, finals, late + timedelta(hours=10, minutes=1), priority=set()) == ["77"]


def test_a_correction_is_applied_only_when_seen_twice_and_keeps_history(tmp_path):
    original = _store(tmp_path, h=1, a=0)
    finals = V._results(tmp_path)
    stored = finals[("API-Football", "77")]
    t1 = VERIFIED + timedelta(hours=2)
    assert R.compare(tmp_path, _item(77, 1, 1), stored, t1) == "pending"
    assert V._results(tmp_path)[("API-Football", "77")]["away_goals"] == 0          # not yet
    assert R.compare(tmp_path, _item(77, 1, 1), stored, t1 + timedelta(minutes=5)) == "pending"   # too soon
    assert R.due(tmp_path, finals, t1 + timedelta(minutes=16), priority=set()) == ["77"]   # confirmation due
    assert R.compare(tmp_path, _item(77, 1, 1), stored, t1 + timedelta(minutes=16)) == "corrected"
    now_final = V._results(tmp_path)[("API-Football", "77")]
    assert (now_final["home_goals"], now_final["away_goals"]) == (1, 1)
    assert now_final["corrected_from"] == "1-0" and now_final["correction_count"] == 1
    # The stored result file is history: unchanged.
    assert json.loads((tmp_path / V.OUT_NAME / "results" / "77.json").read_text()) == original
    corr = json.loads((tmp_path / V.OUT_NAME / R.CORRECTION_DIR / "77.json").read_text())
    assert corr["history"][0]["from"] == "1-0" and corr["history"][0]["to"] == "1-1"
    # Later checks compare with the corrected score.
    assert R.compare(tmp_path, _item(77, 1, 1), now_final, t1 + timedelta(hours=12)) == "confirmed_same"


def test_a_difference_that_goes_away_is_dropped(tmp_path):
    _store(tmp_path)
    stored = V._results(tmp_path)[("API-Football", "77")]
    t1 = VERIFIED + timedelta(hours=2)
    assert R.compare(tmp_path, _item(77, 2, 0), stored, t1) == "pending"
    assert R.compare(tmp_path, _item(77, 1, 0), stored, t1 + timedelta(minutes=20)) == "reverted"
    assert not (tmp_path / V.OUT_NAME / R.CORRECTION_DIR / "77.json").exists()
    assert V._results(tmp_path)[("API-Football", "77")]["home_goals"] == 1


def test_wrong_teams_or_unfinished_answers_are_ignored(tmp_path):
    _store(tmp_path)
    stored = V._results(tmp_path)[("API-Football", "77")]
    t1 = VERIFIED + timedelta(hours=2)
    assert R.compare(tmp_path, _item(77, 3, 3, home_id=9), stored, t1) is None
    assert R.compare(tmp_path, _item(77, 3, 3, status="2H"), stored, t1) is None


def test_a_confirmed_void_writes_the_void_record(tmp_path):
    _store(tmp_path)
    stored = V._results(tmp_path)[("API-Football", "77")]
    t1 = VERIFIED + timedelta(hours=2)
    R.compare(tmp_path, _item(77, 3, 0, status="AWD"), stored, t1)
    assert R.compare(tmp_path, _item(77, 3, 0, status="AWD"), stored, t1 + timedelta(minutes=20)) == "corrected"
    import v47_worldwide as W
    assert W.is_void(tmp_path, "77")


def test_run_asks_twenty_per_request_and_counts(tmp_path):
    for i in range(25):
        _store(tmp_path, fid=str(100 + i))
    finals = V._results(tmp_path)
    asked = []

    def fetch(params):
        ids = params["ids"].split("-")
        asked.append(len(ids))
        return [_item(int(f), 1, 0) for f in ids]
    report = {}
    R.run(tmp_path, finals, VERIFIED + timedelta(hours=3), fetch, report, max_groups=1)
    assert asked == [20] and report["result_rechecks"]["same"] == 20


def test_the_website_shows_where_a_result_was_corrected():
    import matchday_site
    finals = {("API-Football", "77"): {"corrected_from": "1-0", "corrected_at_utc": "2026-12-12T18:00:00+00:00"}}
    games = [{"id": "77", "final": "1-1"}, {"id": "78", "final": "2-0"}]
    doubles = [{"games": [{"id": "77"}, {"id": "80"}], "finals": ["1-1", None]}]
    matchday_site._attach_corrections(finals, games, [], [], doubles)
    assert games[0]["corrected_from"] == "1-0" and "corrected_from" not in games[1]
    assert doubles[0]["games"][0]["corrected_from"] == "1-0" and "corrected_from" not in doubles[0]["games"][1]


def test_capture_rechecks_from_the_daily_bucket_not_the_live_one(tmp_path):
    now = VERIFIED + timedelta(hours=3)
    _store(tmp_path)
    calls = []

    def fake(key, endpoint, params, with_metadata=False, **_):
        calls.append((endpoint, dict(params)))
        data = [_item(77, 1, 0)] if endpoint == "/fixtures" and params.get("ids") == "77" else []
        return {"data": data, "metadata": {"fetched_at_utc": now.isoformat()}}

    report = V.capture_odds(root=tmp_path, now=now, api_key="k", environ={"V47_ARCHIVE": "false"}, request=fake)
    used = json.loads((tmp_path / V.OUT_NAME / "requests" / f"{now.date()}.json").read_text())
    assert used["by_kind"].get("recheck") == 1 and used["live_requests"] == 0
    assert report["result_rechecks"]["same"] == 1
    assert json.loads((tmp_path / V.OUT_NAME / R.CHECK_DIR / "77.json").read_text())["checks"][0]["score"] == "1-0"
