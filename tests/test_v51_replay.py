"""The research replay runs the live selection policy: same pair, instant and lines."""
from collections import defaultdict
from datetime import timedelta
import json

import pytest

import v47_pro_five as v47
import v50_big_games as v50
import v51_full_evidence as F
import v51_model as M
import v51_replay as RP
from test_v47_pro_five import NOW
from test_v50 import slate, write_finals
from test_v51 import _games_for


@pytest.fixture(autouse=True)
def _registered(monkeypatch):
    monkeypatch.setattr(F, "REGISTERED_FROM_DAY", "2000-01-01")
    v50._SMOOTH.clear()


def test_replay_matches_the_live_freeze_and_grades_bet1_per_slate(tmp_path):
    ko1, ko2 = NOW + timedelta(minutes=95), NOW + timedelta(hours=3)
    slate(tmp_path, {771: (1.3, 1.1, ko1, "CL"), 772: (1.4, 1.2, ko2, "CL"), 773: (1.1, 1.0, ko2, "PL")})
    for fid in (771, 772, 773):
        _games_for(tmp_path, fid, str(fid * 10), str(fid * 10 + 1), ko1)
    day = v47.sydney_day(ko1)
    lock = ko1 - timedelta(minutes=60)
    F.freeze(root=tmp_path, now=lock + timedelta(minutes=2), collect_evidence=False)
    live = json.loads((tmp_path / v47.OUT_NAME / F.SET_DIR / f"{day}.json").read_text())
    shared = RP.Shared(tmp_path, M.DEFAULT_HALF_LIFE)
    zero = {p: 0.0 for p in M.PARAMS}
    slates = {"market": RP.MethodSlates(shared, lambda d: zero)}
    first, last = F.day_window(day, 60)
    write_finals(tmp_path, [(live["fixtures"][0], live["five"]["lines"][0]["score1"]),
                            (live["fixtures"][1], live["five"]["lines"][0]["score2"])])
    kick = defaultdict(set, {day: {ko1, ko2}})
    out = RP.replay_day(tmp_path, shared, slates, day, 60, v47._results(tmp_path), NOW + timedelta(hours=8), kick)
    got = out["end_to_end"]["market"]
    assert got["decision_cutoff_utc"] == live["decision_cutoff_utc"]
    assert got["fixture_ids"] == [f["fixture_id"] for f in live["fixtures"]]
    assert got["five"] == [f"{x['score1']} & {x['score2']}" for x in live["five"]["lines"]]
    assert got["status"] == "verified" and got["five_hit"] is True and got["ten_hit"] is True
    assert out["fixed_pair"]["market"]["five"] == got["five"]
    summary = RP.summarise([out], "market", "end_to_end")
    assert summary["verified"] == summary["wins"] == 1 and summary["expected_hits"] == round(got["five_chance"], 3)


def test_fold_weights_only_use_earlier_days(monkeypatch):
    seen = []

    def fake_fit(rows, active=None):
        seen.append(max(r["day"] for r in rows))
        return {"params": {}}
    monkeypatch.setattr(RP.M, "fit", fake_fit)
    monkeypatch.setattr(RP.M, "active_params", lambda rows, *a: ["w_venue", "c_rest", "c_cong"])
    monkeypatch.setattr(RP.M, "validated_groups", lambda inner, val: (
        (seen.append(max(r["day"] for r in inner + val)) or ["venue"]), {}))
    rows = [{"day": f"2026-11-{d:02d}"} for d in range(1, 29) for _ in range(10)]
    fits, notes = RP.fold_params(rows, ["2026-11-10", "2026-11-25"])
    assert notes["bugfix"]["2026-11-10"] == "market_only_too_few_earlier_games"
    assert all(day < "2026-11-25" for day in seen) and "2026-11-24" in seen


def test_paired_differences_are_per_sydney_day():
    days = [{"end_to_end": {"market": {"status": "verified", "five_hit": False, "joint_log_prob": -6.0},
                            "venue": {"status": "verified", "five_hit": True, "joint_log_prob": -5.5}}},
            {"end_to_end": {"market": {"status": "verified", "five_hit": True, "joint_log_prob": -5.0},
                            "venue": {"status": "pending"}}}]
    p = RP.paired(days, "market", "venue", "end_to_end", "five_hit")
    assert p["days"] == 1 and p["mean"] == 1.0
    assert RP.paired(days, "market", "venue", "end_to_end", "joint_log_prob")["mean"] == 0.5
