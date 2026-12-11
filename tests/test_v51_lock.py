"""V51 lock timing: one shared decision cutoff per pair, a short publication
grace that only uses inputs available at the cutoff, and missed locks."""
from datetime import timedelta
import json

import pytest

import v47_pro_five as v47
import v50_big_games as v50
import v51_full_evidence as F
from test_v47_pro_five import NOW
from test_v50 import slate
from test_v51 import _games_for


@pytest.fixture(autouse=True)
def _registered(monkeypatch):
    monkeypatch.setattr(F, "REGISTERED_FROM_DAY", "2000-01-01")
    v50._SMOOTH.clear()


def _pair(tmp_path, a=761, b=762):
    ko1, ko2 = NOW + timedelta(minutes=95), NOW + timedelta(hours=3)
    slate(tmp_path, {a: (1.3, 1.1, ko1, "CL"), b: (1.4, 1.2, ko2, "CL")})
    for fid in (a, b):
        _games_for(tmp_path, fid, str(fid * 10), str(fid * 10 + 1), ko1)
    return ko1, ko2, v47.sydney_day(ko1)


def test_run_15_minutes_before_kickoff_does_not_freeze_a_60_minute_pick(tmp_path):
    """Reproduced on v51-full-evidence-v3: the first run after a loop gap, 15
    minutes before the first kickoff, froze the "60-minute" pick with inputs
    seen up to 15 minutes before kickoff."""
    ko1, _, day = _pair(tmp_path)
    scan = F.freeze(root=tmp_path, now=ko1 - timedelta(minutes=15), collect_evidence=False)
    assert not (tmp_path / v47.OUT_NAME / F.SET_DIR / f"{day}.json").exists()
    assert scan["days"][day]["status"] == "missed_lock"


def _record(tmp_path, folder, day):
    path = tmp_path / v47.OUT_NAME / folder / f"{day}.json"
    return json.loads(path.read_text()) if path.exists() else None


def _late_quotes(root, fid, kickoff, observed, lh, la, books=4):
    from test_v47_pro_five import odds_list, quotes
    qs = []
    for b in range(books):
        qs += quotes(fid, kickoff, observed, odds_list(lh, la), book=f"Book {chr(65 + b)}")
    folder = root / v47.OUT_NAME / "odds" / str(fid)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"late_{observed:%H%M%S}.json").write_text(json.dumps({"correct_score_market_quotes": qs}))


def test_publication_within_grace_uses_only_inputs_received_by_the_cutoff(tmp_path):
    ko1, _, day = _pair(tmp_path)
    lock = ko1 - timedelta(minutes=60)
    # Inputs that arrive after the cutoff: new prices for the first leg and its line-ups.
    _late_quotes(tmp_path, 761, ko1, lock + timedelta(minutes=2), 3.0, 0.2)
    S = F.S
    S.save_part(tmp_path, "live", "761", "lineups",
                {"teams": {"home": {"ids": [str(i) for i in range(11)], "names": list("abcdefghijk")},
                           "away": {"ids": [str(i) for i in range(20, 31)], "names": list("lmnopqrstuv")}},
                 "source": "api_football"}, lock + timedelta(minutes=3))
    scan = F.freeze(root=tmp_path, now=lock + timedelta(minutes=5), collect_evidence=False)
    assert scan["days"][day]["status"] == "frozen"
    rec = _record(tmp_path, F.SET_DIR, day)
    assert rec["decision_cutoff_utc"] == rec["cutoff_utc"] == lock.isoformat()
    assert rec["locks_at_utc"] == lock.isoformat()
    assert 0 < rec["published_minutes_after_cutoff"] <= rec["grace_minutes"] == F.DEFAULT_GRACE_MINUTES
    for leg in rec["fixtures"]:
        inputs = leg["v51_inputs"]
        assert inputs["cutoff_utc"] == lock.isoformat()
        assert v47.utc(inputs["odds"]["newest_receipt_utc"]) <= lock
        assert v47.utc(leg["prices_observed_utc"]) <= lock
        assert inputs["parts"]["lineups"] is None            # saved 3 minutes after the cutoff
        assert leg["v51_evidence"]["lineups"]["found"] is False
        assert inputs["odds"]["quotes_sha256"] and inputs["odds"]["bookmakers"] >= 4
    # The same pick comes out of a run exactly at the cutoff, before the late inputs existed.
    other = tmp_path.parent / (tmp_path.name + "_at_cutoff")
    other.mkdir()
    _pair(other)
    F.freeze(root=other, now=lock, collect_evidence=False)
    same = _record(other, F.SET_DIR, day)
    assert [f["fixture_id"] for f in same["fixtures"]] == [f["fixture_id"] for f in rec["fixtures"]]
    assert same["five"]["lines"] == rec["five"]["lines"]


def test_missed_lock_is_recorded_once_and_never_becomes_a_pick(tmp_path):
    ko1, _, day = _pair(tmp_path)
    lock = ko1 - timedelta(minutes=60)
    late = lock + timedelta(minutes=F.DEFAULT_GRACE_MINUTES, seconds=1)
    assert F.freeze(root=tmp_path, now=late, collect_evidence=False)["days"][day]["status"] == "missed_lock"
    out = json.loads((tmp_path / v47.OUT_NAME / F.OUTCOME_DIR / "big" / f"{day}.json").read_text())
    assert out["status"] == "missed_lock" and out["decision_cutoff_utc"] == lock.isoformat()
    assert sorted(out["fixture_ids"]) == ["761", "762"]
    before = (tmp_path / v47.OUT_NAME / F.OUTCOME_DIR / "big" / f"{day}.json").read_bytes()
    # A later run can neither freeze the day nor rewrite the missed lock.
    assert F.freeze(root=tmp_path, now=late + timedelta(minutes=3), collect_evidence=False)["days"][day]["status"] \
        == "missed_lock"
    assert (tmp_path / v47.OUT_NAME / F.OUTCOME_DIR / "big" / f"{day}.json").read_bytes() == before
    assert _record(tmp_path, F.SET_DIR, day) is None


def test_history_results_received_after_the_cutoff_are_rejected(tmp_path):
    ko1, _, day = _pair(tmp_path)
    lock = ko1 - timedelta(minutes=60)
    S = F.S
    key = f"team_7610_{ko1.year}"
    rec = S._read(S.base(tmp_path) / "cache_live" / f"{key}.json")
    # The list is refreshed after the cutoff and now holds a result first received then.
    new_game = ["new1", (lock - timedelta(hours=1)).isoformat(), "7610", "999", 9, 0, 39]
    refreshed = {**rec, "fetched_at_utc": (lock + timedelta(minutes=2)).isoformat(), "games": rec["games"] + [new_game],
                 "seen": S.merge_seen(rec, rec["games"] + [new_game], lock + timedelta(minutes=2))}
    S._write(S.base(tmp_path) / "cache_live" / f"{key}.json", refreshed)
    fixture = {"fixture_id": "761", "kickoff_utc": ko1.isoformat(), "home_team_id": "7610", "away_team_id": "7611",
               "home_team": "H761", "away_team": "A761"}
    ev = S.evidence(tmp_path, fixture, lock)
    assert "new1" not in {g["fixture_id"] for g in ev["games"]}
    assert ev["inputs"]["rejected_received_after_cutoff"] == 1
    assert ev["team_games"]["home"] == 30                       # the 30 games received earlier still count
    after = S.evidence(tmp_path, fixture, lock + timedelta(minutes=3))
    assert "new1" in {g["fixture_id"] for g in after["games"]}
    # Research reconstruction may use it, labelled as such.
    rebuilt = S.evidence(tmp_path, fixture, lock, backfilled=True)
    assert rebuilt["inputs"]["reconstructed"] is True


def test_every_game_locks_at_its_own_cutoff_or_is_recorded_missed(tmp_path):
    ko1, ko2, day = _pair(tmp_path)
    lock1 = ko1 - timedelta(minutes=60)
    F.freeze(root=tmp_path, now=lock1 + timedelta(minutes=4), collect_evidence=False)
    game = json.loads((tmp_path / v47.OUT_NAME / F.GAME_DIR / day / "761.json").read_text())
    assert game["cutoff_utc"] == game["locks_at_utc"] == lock1.isoformat()
    assert v47.utc(game["v51_inputs"]["odds"]["newest_receipt_utc"]) <= lock1
    # The second game's lock is missed when the next run comes 15 minutes before its kickoff.
    F.freeze(root=tmp_path, now=ko2 - timedelta(minutes=15), collect_evidence=False)
    assert not (tmp_path / v47.OUT_NAME / F.GAME_DIR / day / "762.json").exists()
    missed = json.loads((tmp_path / v47.OUT_NAME / F.GAME_MISSED_DIR / day / "762.json").read_text())
    assert missed["status"] == "missed_lock"


def test_replaying_the_walk_gives_the_same_decision_without_the_log(tmp_path):
    ko1, _, day = _pair(tmp_path)
    lock = ko1 - timedelta(minutes=60)
    slates = F.Slates(tmp_path)
    a = F.walk_day(slates, "big", day, lock + timedelta(minutes=2), 60, {})
    b = F.walk_day(F.Slates(tmp_path), "big", day, lock + timedelta(minutes=2), 60,
                   {"examined_through_utc": (lock - timedelta(minutes=30)).isoformat()})
    assert a["state"] == b["state"] == "decided" and a["at"] == b["at"] == lock


def test_a_publication_that_finishes_after_the_grace_is_a_missed_lock(tmp_path):
    ko1, _, day = _pair(tmp_path)
    lock = ko1 - timedelta(minutes=60)
    start = lock + timedelta(minutes=9)
    clock = iter([start, lock + timedelta(minutes=10, seconds=30)] + [lock + timedelta(minutes=11)] * 50)
    import source_capture_clock
    real = source_capture_clock.capture_clock

    def slow(now=None, clock_=None):
        return real(now, clock=lambda: next(clock))
    v47.capture_clock = slow
    try:
        status = F.freeze(root=tmp_path, now=start, collect_evidence=False)["days"][day]["status"]
    finally:
        v47.capture_clock = real
    assert status == "missed_lock"
    assert _record(tmp_path, F.SET_DIR, day) is None
