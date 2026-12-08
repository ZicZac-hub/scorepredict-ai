"""V49 Seven: one match a day, its seven most likely exact scores."""
from datetime import timedelta
import json

import v47_pro_five as v47
import v49_single_seven as seven
from test_v47_pro_five import NOW, write_forecast
from test_v48 import market
from test_v49 import FOUR


def slate(root, games):
    for fid, (lh, la, ko, books) in games.items():
        write_forecast(root, fid, f"H{fid}", f"A{fid}", fid * 10, fid * 10 + 1, ko, NOW - timedelta(hours=3), lh, la)
        market(root, fid, ko, lh, la, books=books, boost=("Book B", 1.1))


def write_final(root, leg, score):
    h, a = map(int, score.split("-"))
    out = {leg["fixture_id"]: {
        "provider": "API-Football", "fixture_id": leg["fixture_id"], "home_team_id": leg["home_team_id"],
        "away_team_id": leg["away_team_id"], "kickoff_utc": leg["kickoff_utc"], "home_goals": h,
        "away_goals": a, "status": "FT", "score_basis": "regulation", "evidence_version": 2,
        "verified_at_utc": (NOW + timedelta(hours=5)).isoformat()}}
    path = root / "v10_prospective" / "verified_results.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out))


def test_picks_the_most_concentrated_eligible_match(tmp_path):
    ko1, ko2 = NOW + timedelta(minutes=15), NOW + timedelta(hours=2)
    slate(tmp_path, {
        701: (0.5, 0.4, ko1, FOUR[:3]),   # most concentrated, but only three bookmakers
        702: (0.7, 0.5, ko1, FOUR),       # most concentrated with four bookmakers
        703: (2.2, 0.1, ko2, FOUR),       # clear favourite, most likely 2-0: skipped
        704: (1.6, 1.4, ko2, FOUR),
    })
    day = v47.sydney_day(ko1)
    rec = seven.freeze(root=tmp_path, now=NOW)["days"][day]["frozen"]
    assert rec["fixture"]["fixture_id"] == "702" and rec["official"] is False
    lines = rec["seven"]["lines"]
    assert len(lines) == 7 and len({x["score"] for x in lines}) == 7
    assert rec["seven"]["estimated_coverage"] == sum(x["probability"] for x in lines)
    assert all("best_price" in x for x in rec["seven"]["money"]["lines"])
    assert seven.freeze(root=tmp_path, now=NOW)["days"][day]["status"] == "already_frozen"
    # Nothing is written to any other set.
    assert not (tmp_path / v47.OUT_NAME / "pair_sets").exists()


def test_preview_before_the_lock_and_registration_day(tmp_path, monkeypatch):
    ko = NOW + timedelta(hours=3)
    slate(tmp_path, {711: (0.7, 0.5, ko, FOUR), 712: (1.2, 1.0, ko, FOUR)})
    day = v47.sydney_day(ko)
    scan = seven.freeze(root=tmp_path, now=NOW)["days"][day]
    assert scan["status"] == "preview" and scan["preview"]["fixture"]["fixture_id"] == "711"
    assert not (tmp_path / v47.OUT_NAME / seven.SET_DIR).exists()
    monkeypatch.setattr(seven, "REGISTERED_FROM_DAY", "2099-01-01")
    assert seven.freeze(root=tmp_path, now=NOW)["days"][day]["status"] == "before_registration"


def test_grades_hits_misses_and_money_and_rejects_tampering(tmp_path):
    ko = NOW + timedelta(minutes=15)
    slate(tmp_path, {721: (0.7, 0.5, ko, FOUR), 722: (1.5, 1.2, ko, FOUR)})
    day = v47.sydney_day(ko)
    rec = seven.freeze(root=tmp_path, now=NOW)["days"][day]["frozen"]
    top = rec["seven"]["lines"][0]["score"]
    write_final(tmp_path, rec["fixture"], top)
    graded = seven.evaluate(root=tmp_path, now=NOW + timedelta(hours=6))
    row = graded["rows"][0]
    assert row["status"] == "verified" and row["seven"]["hit"] is True and row["actual_score"] == top
    best = next(x["best_price"] for x in rec["seven"]["money"]["lines"] if x["score"] == top)
    assert row["seven"]["money"] == {"staked": 7, "returned": best, "profit": round(best - 7, 2)}
    assert graded["seven"]["hits"] == 1 and graded["seven"]["verified_sets"] == 1
    write_final(tmp_path, rec["fixture"], "5-4")
    miss = seven.evaluate(root=tmp_path, now=NOW + timedelta(hours=6))["rows"][0]
    assert miss["seven"]["hit"] is False and miss["seven"]["money"]["profit"] == -7
    path = tmp_path / v47.OUT_NAME / seven.SET_DIR / f"{day}.json"
    data = json.loads(path.read_text())
    data["seven"]["lines"][0]["score"] = "9-9"
    path.write_text(json.dumps(data))
    assert seven.evaluate(root=tmp_path, now=NOW + timedelta(hours=6))["invalid_records"] == 1
