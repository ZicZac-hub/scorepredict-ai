"""V50: Champions League board, big-game double and strong-team double (tracked, never official)."""
from datetime import timedelta
import json

import pytest

import v47_pro_five as v47
import v50_big_games as v50
from test_v47_pro_five import NOW, write_forecast
from test_v48 import market
from test_v49 import FOUR


@pytest.fixture(autouse=True)
def _registered(monkeypatch):
    monkeypatch.setattr(v50, "REGISTERED_FROM_DAY", "2000-01-01")
    v50._SMOOTH.clear()


def slate(root, games):
    """games: fid -> (home rate, away rate, kickoff, competition code)."""
    for fid, (lh, la, ko, comp) in games.items():
        row = write_forecast(root, fid, f"H{fid}", f"A{fid}", fid * 10, fid * 10 + 1, ko,
                             NOW - timedelta(hours=3), lh, la)
        row["competition"] = comp
        path = root / "v10_prospective" / "forecasts" / "API-Football" / str(fid) / f"f{fid}.json"
        path.write_text(json.dumps(row))
        market(root, fid, ko, lh, la, books=FOUR, boost=("Book B", 1.1))


def write_finals(root, legs_scores):
    out = {}
    for leg, score in legs_scores:
        h, a = map(int, score.split("-"))
        out[leg["fixture_id"]] = {
            "provider": "API-Football", "fixture_id": leg["fixture_id"], "home_team_id": leg["home_team_id"],
            "away_team_id": leg["away_team_id"], "kickoff_utc": leg["kickoff_utc"], "home_goals": h,
            "away_goals": a, "status": "FT", "score_basis": "regulation", "evidence_version": 2,
            "verified_at_utc": (NOW + timedelta(hours=5)).isoformat()}
    path = root / "v10_prospective" / "verified_results.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out))


def test_league_ids_from_ids_codes_and_names():
    assert v50.league_id({"competition": "CL"}) == 2
    assert v50.league_id({"competition": {"id": 3, "code": "EL"}}) == 3
    assert v50.league_id({"competition": "World · UEFA Champions League", "league_id": 2}) == 2
    assert v50.league_id({"competition": "World · UEFA Europa Conference League"}) == 848
    assert v50.league_id({"competition": "API-848"}) == 848
    assert v50.league_id({"competition": "Wales · Premier League", "league_id": 110}) == 110
    assert v50.league_id({"competition": "Asia · AFC Champions League Elite"}) is None


def test_board_lists_every_uefa_game_and_locks_once(tmp_path):
    ko1, ko2 = NOW + timedelta(minutes=15), NOW + timedelta(hours=2)
    slate(tmp_path, {501: (1.6, 1.3, ko1, "CL"), 502: (1.2, 1.4, ko2, "CL"),
                     503: (1.0, 0.8, ko2, "EL"), 504: (0.6, 0.5, ko2, "PPL")})
    day = v47.sydney_day(ko1)
    scan = v50.freeze(root=tmp_path, now=NOW)
    rec = scan["board"]["days"][day]["frozen"]
    assert rec["official"] is False and rec["version"] == v50.VERSION
    assert [f["fixture_id"] for f in rec["fixtures"]] == ["501", "502", "503"]   # UEFA only, by kickoff
    for leg in rec["fixtures"]:
        pred = leg["v50_prediction"]
        assert len(pred["top_scores"]) == v50.BOARD_SCORES
        assert pred["home_win"] + pred["draw"] + pred["away_win"] == pytest.approx(1.0)
        assert leg["league_name"] in ("Champions League", "Europa League")
    seven = rec["big_seven"]
    assert seven["fixture"]["fixture_id"] in {"501", "502", "503"} and seven["line_count"] == 7
    assert seven["estimated_coverage"] == pytest.approx(sum(x["probability"] for x in seven["lines"]))
    assert v50.freeze(root=tmp_path, now=NOW)["board"]["days"][day]["status"] == "already_frozen"
    # Nothing is written to the official sets.
    assert not (tmp_path / v47.OUT_NAME / "pair_sets").exists()


def test_big_double_only_uses_big_games(tmp_path):
    ko1, ko2 = NOW + timedelta(minutes=15), NOW + timedelta(hours=2)
    slate(tmp_path, {511: (0.5, 0.4, ko1, "PPL"), 512: (0.6, 0.4, ko2, "PPL"),   # the most concentrated
                     513: (1.3, 1.1, ko1, "CL"), 514: (1.4, 1.2, ko2, "PL")})
    day = v47.sydney_day(ko1)
    rec = v50.freeze(root=tmp_path, now=NOW)["big"]["days"][day]["frozen"]
    assert {f["fixture_id"] for f in rec["fixtures"]} == {"513", "514"}
    assert rec["kind"] == "big" and rec["ten"]["lines"][:5] == rec["five"]["lines"]
    assert all(f["league_id"] in v50.BIG for f in rec["fixtures"])


def test_strong_double_needs_a_strong_favourite_in_both_games(tmp_path):
    ko1, ko2 = NOW + timedelta(minutes=15), NOW + timedelta(hours=2)
    slate(tmp_path, {521: (0.6, 0.5, ko1, "PPL"), 522: (0.7, 0.5, ko2, "PPL"),   # tight, no favourite
                     523: (1.6, 0.3, ko1, "PPL"), 524: (0.3, 1.7, ko2, "PPL")})  # strong favourites, top 1-0 / 0-1
    day = v47.sydney_day(ko1)
    rec = v50.freeze(root=tmp_path, now=NOW)["strong"]["days"][day]["frozen"]
    assert {f["fixture_id"] for f in rec["fixtures"]} == {"523", "524"}
    assert all(f["v50_prediction"]["favourite_win"] >= v50.STRONG_MIN for f in rec["fixtures"])


def test_preview_before_the_lock_and_registration_day(tmp_path, monkeypatch):
    ko = NOW + timedelta(hours=3)
    slate(tmp_path, {531: (1.3, 1.1, ko, "CL"), 532: (1.2, 1.0, ko, "CL")})
    day = v47.sydney_day(ko)
    scan = v50.freeze(root=tmp_path, now=NOW)
    assert scan["board"]["days"][day]["status"] == "preview"
    assert scan["big"]["days"][day]["status"] == "preview"
    assert not (tmp_path / v47.OUT_NAME / v50.BOARD_DIR).exists()
    monkeypatch.setattr(v50, "REGISTERED_FROM_DAY", "2099-01-01")
    scan = v50.freeze(root=tmp_path, now=NOW)
    assert {scan[k]["days"][day]["status"] for k in ("board", "big", "strong")} == {"before_registration"}


def test_evaluate_grades_board_seven_and_double(tmp_path):
    ko1, ko2 = NOW + timedelta(minutes=15), NOW + timedelta(hours=2)
    slate(tmp_path, {541: (1.3, 1.1, ko1, "CL"), 542: (1.4, 1.2, ko2, "CL")})
    day = v47.sydney_day(ko1)
    scan = v50.freeze(root=tmp_path, now=NOW)
    board = scan["board"]["days"][day]["frozen"]
    pair = scan["big"]["days"][day]["frozen"]
    first, second = board["fixtures"]
    top1 = first["v50_prediction"]["top_scores"][0]["score"]
    write_finals(tmp_path, [(first, top1), (second, "7-7")])
    graded = v50.evaluate(root=tmp_path, now=NOW + timedelta(hours=6))
    summary = graded["board"]["summary"]
    assert summary["games_graded"] == 2 and summary["top1_hits"] == 1 and summary["top5_hits"] == 1
    seven = graded["board"]["rows"][0]["seven"]
    assert seven["status"] == "verified" and seven["hit"] == (seven["actual_score"] in seven["lines"])
    big = graded["big"]
    assert big["rows"][0]["status"] == "verified" and big["five"]["hits"] == 0
    assert {f["fixture_id"] for f in pair["fixtures"]} == {"541", "542"}
    # A tampered board is rejected, not graded.
    path = tmp_path / v47.OUT_NAME / v50.BOARD_DIR / f"{day}.json"
    data = json.loads(path.read_text())
    data["fixtures"][1]["v50_prediction"]["top_scores"][0]["score"] = "7-7"
    path.write_text(json.dumps(data))
    assert v50.evaluate(root=tmp_path, now=NOW + timedelta(hours=6))["board"]["invalid_records"] == 1
