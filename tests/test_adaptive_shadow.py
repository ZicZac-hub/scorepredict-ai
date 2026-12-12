"""Adaptive-strength shadow: forward-only, write-once, sealed until review, never official."""
import json
from datetime import datetime, timedelta, timezone

import pytest

import adaptive_shadow as A
import v47_pro_five as V

KO = datetime(2027, 1, 10, 19, 0, tzinfo=timezone.utc)


def test_registered_settings_match_the_code():
    proto = json.loads(A.PROTOCOL.read_text())
    assert proto["model"]["params"] == A.PARAMS
    assert proto["promotion_rule"]["min_settled_days"] >= 40
    assert "never" in proto["status"] and proto["review_day"] > proto["registered_at_utc"][:10]


def test_grid_and_blend_are_probabilities():
    g = A.grid(1.4, 1.1)
    assert abs(sum(map(sum, g)) - 1) < 1e-12 and min(map(min, g)) >= 0
    b = A.blend(A.grid(2.0, 0.6), g, 0.3)
    assert abs(sum(map(sum, b)) - 1) < 1e-12


def _cache(root, name, games, fetched, seen=None):
    folder = root / "v47_pro_five" / "v51" / "cache_live"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.json").write_text(json.dumps({"key": name, "fetched_at_utc": fetched.isoformat(),
                                                     "games": games, "seen": seen or {}}))


def test_training_uses_only_results_received_before_the_cutoff(tmp_path):
    cutoff = KO - timedelta(hours=1)
    early = ["1", (KO - timedelta(days=3)).isoformat(), "10", "20", 2, 1, 39]
    late = ["2", (KO - timedelta(days=2)).isoformat(), "20", "10", 0, 0, 39]
    _cache(tmp_path, "team_10_2027", [early, late], KO + timedelta(hours=5),
           {"1": (KO - timedelta(days=2)).isoformat(), "2": (KO + timedelta(hours=5)).isoformat()})
    rows = A.history(tmp_path, cutoff)
    assert [r[2:] for r in rows] == [("10", "20", 2, 1)]


def _v51_record(root, day, ko, cutoff):
    legs = []
    for fid, (lh, la) in ((501, (1.5, 1.0)), (502, (1.2, 1.3))):
        legs.append({"provider": "API-Football", "fixture_id": str(fid), "home_team": f"H{fid}",
                     "away_team": f"A{fid}", "home_team_id": f"{fid}1", "away_team_id": f"{fid}2",
                     "kickoff_utc": ko.isoformat(), "league_id": 39, "competition": "PL",
                     "v51_grid": A.grid(lh, la), "market_grid": A.grid(lh * 0.95, la * 1.05)})
    top = A.joint_lines(legs[0]["v51_grid"], legs[1]["v51_grid"], 10)
    rec = {"version": "v51-full-evidence-v4", "sydney_date": day, "fixtures": legs,
           "five": {"lines": top[:5], "estimated_coverage": sum(x["joint_probability"] for x in top[:5])},
           "ten": {"lines": top, "estimated_coverage": sum(x["joint_probability"] for x in top)},
           "predicted_at_utc": cutoff.isoformat(), "decision_cutoff_utc": cutoff.isoformat(),
           "cutoff_utc": cutoff.isoformat()}
    rec["record_sha256"] = V.digest(rec)
    folder = root / "v47_pro_five" / "v51_sets"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{day}.json").write_text(json.dumps(rec))
    return rec


@pytest.fixture
def registered(tmp_path, monkeypatch):
    proto = json.loads(A.PROTOCOL.read_text())
    proto["registered_at_utc"] = "2027-01-01T00:00:00+00:00"
    path = tmp_path / "protocol.json"
    path.write_text(json.dumps(proto))
    monkeypatch.setattr(A, "PROTOCOL", path)
    return tmp_path


def test_freeze_is_forward_only_write_once_and_records_skips(registered):
    root = registered
    _cache(root, "team_5011_2027", [["9", (KO - timedelta(days=9)).isoformat(), "5011", "5012", 1, 0, 39]],
           KO - timedelta(days=8))
    rec = _v51_record(root, "2027-01-11", KO, KO - timedelta(hours=1))
    _v51_record(root, "2026-12-20", KO - timedelta(days=21), KO - timedelta(days=21, hours=1))   # before registration
    _v51_record(root, "2027-01-09", KO - timedelta(days=2), KO - timedelta(days=2, hours=1))     # kicked off already
    A.freeze(root, KO - timedelta(minutes=50))
    out = root / "v47_pro_five" / A.OUT_DIR
    shadow = json.loads((out / "2027-01-11.json").read_text())
    assert shadow["official"] is False and shadow["shadow_of"]["record_sha256"] == rec["record_sha256"]
    assert shadow["arms"]["v51_unchanged"]["matches_frozen_record"] is True
    assert shadow["blend_weight"] == A.PARAMS["prior_weight"]
    assert shadow["protocol_sha256"] == A.file_sha256(A.PROTOCOL)
    assert json.loads((out / "skips" / "2027-01-09.json").read_text())["reason"] == "missed_lock"
    assert not (out / "2026-12-20.json").exists() and not (out / "skips" / "2026-12-20.json").exists()
    before = (out / "2027-01-11.json").read_bytes()
    A.freeze(root, KO - timedelta(minutes=40))
    assert (out / "2027-01-11.json").read_bytes() == before


def test_report_is_sealed_until_the_review_day(registered, monkeypatch):
    root = registered
    rec = _v51_record(root, "2027-01-11", KO, KO - timedelta(hours=1))
    A.freeze(root, KO - timedelta(minutes=50))
    sealed = A.report(root, KO + timedelta(days=1))
    assert "sealed" in sealed["status"] and "hits" not in sealed and sealed["frozen"] == 1
    results = root / "v47_pro_five" / "results"
    results.mkdir(parents=True)
    for leg, (h, a) in zip(rec["fixtures"], ((1, 0), (1, 1))):
        results.joinpath(f"{leg['fixture_id']}.json").write_text(json.dumps({
            "provider": "API-Football", "fixture_id": leg["fixture_id"], "home_team_id": leg["home_team_id"],
            "away_team_id": leg["away_team_id"], "kickoff_utc": leg["kickoff_utc"], "home_goals": h,
            "away_goals": a, "status": "FT", "score_basis": "regulation", "evidence_version": 2,
            "verified_at_utc": (KO + timedelta(hours=3)).isoformat()}))
    opened = A.report(root, KO + timedelta(days=1), unseal=True, boot=200)
    assert opened["settled_days"] == 1 and "keep V51" in opened["decision"]
    assert set(opened["hits"]) == {"challenger", "v51_unchanged", "market_only", "adaptive_alone"}
