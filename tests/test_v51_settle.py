"""V51 settlement: one identity and kickoff policy, regulation scores, both legs
verified, the result queue, and the same frozen record for the site and archive."""
from datetime import timedelta
import json

import v47_pro_five as v47
import v47_worldwide as world
import v51_settle as T
from test_v47_pro_five import NOW

LEG = {"provider": "API-Football", "fixture_id": "901", "home_team_id": "10", "away_team_id": "11",
       "kickoff_utc": (NOW + timedelta(hours=1)).isoformat(), "home_team": "H", "away_team": "A"}


def _final(kickoff, h, a, status="FT", home="10", away="11", verified=None):
    return {("API-Football", "901"): {
        "provider": "API-Football", "fixture_id": "901", "home_team_id": home, "away_team_id": away,
        "kickoff_utc": kickoff.isoformat(), "home_goals": h, "away_goals": a, "status": status,
        "score_basis": "regulation", "evidence_version": 2,
        "verified_at_utc": (verified or kickoff + timedelta(hours=3)).isoformat()}}


def test_leg_policy_small_correction_reschedule_identity_and_extra_time(tmp_path):
    ko = v47.utc(LEG["kickoff_utc"])
    later = NOW + timedelta(days=4)
    assert T.leg_state(tmp_path, LEG, NOW, _final(ko, 1, 0), later) == {"state": "verified", "score": "1-0",
                                                                         "status": "FT"}
    moved = T.leg_state(tmp_path, LEG, NOW, _final(ko + timedelta(minutes=15), 2, 2), later)
    assert moved["state"] == "verified" and moved["kickoff_corrected_minutes"] == 15.0
    assert T.leg_state(tmp_path, LEG, NOW, _final(ko + timedelta(days=2), 1, 1), later)["reason"] == "rescheduled"
    # Kickoff brought forward by 15 minutes, past a prediction made 10 minutes before the old time.
    early = T.leg_state(tmp_path, LEG, ko - timedelta(minutes=10), _final(ko - timedelta(minutes=15), 1, 1), later)
    assert early == {"state": "void", "score": None, "reason": "kicked_off_before_prediction"}
    assert T.leg_state(tmp_path, LEG, NOW, _final(ko, 1, 1, away="99"), later)["reason"] == "identity_mismatch"
    # Extra time and penalties: the stored regulation score is what counts.
    assert T.leg_state(tmp_path, LEG, NOW, _final(ko, 1, 1, status="AET"), later)["score"] == "1-1"
    assert T.leg_state(tmp_path, LEG, NOW, {}, later)["state"] == "pending"


def test_void_status_and_both_legs_rule(tmp_path):
    folder = tmp_path / v47.OUT_NAME / "void"
    folder.mkdir(parents=True)
    (folder / "901.json").write_text(json.dumps({"provider": "API-Football", "fixture_id": "901", "status": "PST",
                                                 "original_kickoff_utc": LEG["kickoff_utc"],
                                                 "recorded_at_utc": NOW.isoformat()}))
    state = T.leg_state(tmp_path, LEG, NOW, {}, NOW + timedelta(hours=1))
    assert state == {"state": "void", "score": None, "reason": "provider_PST"}
    # The same fixture frozen again for its new date is not voided by the old postponement.
    moved = {**LEG, "kickoff_utc": (NOW + timedelta(days=3)).isoformat()}
    assert T.leg_state(tmp_path, moved, NOW, {}, NOW + timedelta(hours=1))["state"] == "pending"
    v_ = {"state": "verified", "score": "1-0"}
    p_ = {"state": "pending", "score": None}
    assert T.pair_state([v_, v_]) == "verified"
    assert T.pair_state([v_, p_]) == "pending"
    assert T.pair_state([v_, state]) == "void"


def _api_item(kickoff, full, goals, status="FT"):
    return {"fixture": {"id": 901, "date": kickoff.isoformat(), "status": {"short": status}},
            "league": {"id": 39, "name": "Premier League", "season": 2032, "country": "England"},
            "teams": {"home": {"id": 10, "name": "H"}, "away": {"id": 11, "name": "A"}},
            "goals": {"home": goals[0], "away": goals[1]},
            "score": {"fulltime": {"home": full[0], "away": full[1]}}}


def test_ingestion_stores_regulation_scores_and_moved_kickoffs_for_v51(tmp_path):
    ko = v47.utc(LEG["kickoff_utc"])
    item = _api_item(ko + timedelta(minutes=20), (1, 1), (2, 1), status="AET")
    # Older pickers: a kickoff 20 minutes off is still not stored (their graders need the frozen one).
    assert world.accept_result(tmp_path, item, LEG, NOW + timedelta(hours=4)) is None
    stored = world.accept_result(tmp_path, item, {**LEG, "store_moved_kickoff": True}, NOW + timedelta(hours=4))
    assert (stored["home_goals"], stored["away_goals"]) == (1, 1)          # extra-time goal excluded
    assert stored["frozen_kickoff_utc"] == ko.isoformat()
    finals = {("API-Football", "901"): stored}
    assert T.leg_state(tmp_path, LEG, NOW, finals, NOW + timedelta(hours=5))["score"] == "1-1"


def test_v51_doubles_come_first_in_the_result_queue_and_every_game_is_looked_up(tmp_path, monkeypatch):
    """Since 12 Dec 2026 (owner's fix): every frozen V51 game is checked for a result, so an
    older unfinished prediction can never drop out of the queue. V51_GAMES_DUE is kept only
    for compatibility; capture_odds' request budget and batch size bound the polling."""
    out = tmp_path / v47.OUT_NAME
    old = NOW - timedelta(hours=5)

    def leg(fid, ko=old):
        return {"provider": "API-Football", "fixture_id": str(fid), "home_team_id": str(fid * 10),
                "away_team_id": str(fid * 10 + 1), "kickoff_utc": ko.isoformat()}
    for folder, fids in (("v51_sets", (1, 2)), ("v51_world_sets", (3, 4)), ("sets", (5, 6))):
        (out / folder).mkdir(parents=True)
        (out / folder / "2032-07-03.json").write_text(json.dumps({"fixtures": [leg(f) for f in fids]}))
    (out / "v51_single_sets").mkdir(parents=True)
    (out / "v51_single_sets" / "2032-07-03.json").write_text(json.dumps({"fixture": leg(7)}))
    monkeypatch.setattr(world, "V51_GAMES_DUE", 3)
    for i in range(6):
        (out / "v51_game_sets" / "2032-07-03").mkdir(parents=True, exist_ok=True)
        (out / "v51_game_sets" / "2032-07-03" / f"{100 + i}.json").write_text(json.dumps({"fixture": leg(100 + i)}))
    live, _ = world.due_results(tmp_path, NOW, {})
    ids = [fid for fid, _ in live]
    assert set(ids[:4]) == {"1", "2", "3", "4"}                       # V51 doubles first
    assert {"5", "6", "7"} <= set(ids)
    assert sorted(i for i in ids if int(i) >= 100) == [str(100 + i) for i in range(6)]   # no newest-file cap
    assert all(row.get("store_moved_kickoff") for fid, row in live if fid in {"1", "2", "3", "4", "7"})
    assert not any(row.get("store_moved_kickoff") for fid, row in live if fid in {"5", "6"})
