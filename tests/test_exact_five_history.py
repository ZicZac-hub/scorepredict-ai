"""Exact Five history: read-only rebuild, one-line wins, quarantine rules, date routing."""
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import exact_five_history as H
import v47_pro_five as V
import website_routing

REPO = Path(__file__).resolve().parents[1]
DATA = REPO / "data"
KO = datetime(2026, 12, 9, 19, 45, tzinfo=timezone.utc)
NOW = KO + timedelta(days=2)


# ------------------------------------------------------------------ synthetic records

def _leg(fid, home, away, ko=KO, **extra):
    return {"provider": "API-Football", "fixture_id": str(fid), "home_team": home, "away_team": away,
            "home_team_id": f"{fid}1", "away_team_id": f"{fid}2", "kickoff_utc": ko.isoformat(),
            "competition": "PL", "league_id": 39, **extra}


def _lines(pairs):
    return [{"score1": a, "score2": b, "first_probability": 0.1, "second_probability": 0.1,
             "joint_probability": 0.01} for a, b in pairs]


TEN = [("1-1", "0-1"), ("1-0", "1-1"), ("0-0", "1-1"), ("2-1", "1-1"), ("1-1", "1-1"),
       ("0-1", "1-1"), ("1-2", "1-1"), ("1-1", "0-0"), ("1-1", "1-0"), ("0-0", "0-0")]


def _record(root, folder, day, legs, lines=TEN, *, predicted=None, version="v47-market-calibrated-five-v6-daily-pair",
            extra=None):
    rec = {"version": version, "sydney_date": day, "fixtures": legs, "status": "frozen", "official_frozen": True,
           "five": {"lines": _lines(lines[:5]), "estimated_coverage": 0.05},
           "ten": {"lines": _lines(lines), "estimated_coverage": 0.1},
           "predicted_at_utc": (predicted or (KO - timedelta(minutes=70))).isoformat(),
           "cutoff_utc": (KO - timedelta(minutes=75)).isoformat(), **(extra or {})}
    rec["record_sha256"] = V.digest(rec)
    path = root / "v47_pro_five" / folder / f"{day}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec), encoding="utf-8")
    return rec


def _result(root, leg, h, a, *, status="FT", home_id=None, verified=None, store="dir"):
    row = {"provider": "API-Football", "fixture_id": leg["fixture_id"],
           "home_team_id": home_id or leg["home_team_id"], "away_team_id": leg["away_team_id"],
           "home_team": leg["home_team"], "away_team": leg["away_team"], "kickoff_utc": leg["kickoff_utc"],
           "home_goals": h, "away_goals": a, "status": status, "score_basis": "regulation", "evidence_version": 2,
           "verified_at_utc": (verified or (V.utc(leg["kickoff_utc"]) + timedelta(hours=3))).isoformat()}
    if store == "dir":
        folder = root / "v47_pro_five" / "results"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{leg['fixture_id']}.json").write_text(json.dumps(row), encoding="utf-8")
    else:
        path = root / "prematch" / "verified_results.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        data = json.loads(path.read_text()) if path.exists() else {}
        data[leg["fixture_id"]] = row
        path.write_text(json.dumps(data), encoding="utf-8")


def _rows(root, now=NOW):
    rows, _, _ = H.collect(root, now)
    return rows


def _one(root, series="v48_daily"):
    return next(r for r in _rows(root) if r["series"] == series)


def _files(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(Path(root).rglob("*")) if p.is_file()}


# ------------------------------------------------------------------ rules

def test_win_needs_both_scores_on_one_line_in_original_leg_order(tmp_path):
    legs = [_leg(11, "A", "B"), _leg(12, "C", "D")]
    _record(tmp_path, "pair_sets", "2026-12-10", legs)
    _result(tmp_path, legs[0], 1, 0)
    _result(tmp_path, legs[1], 1, 1)
    s = _one(tmp_path)["settlement"]
    assert (s["status"], s["five_hit"], s["five_rank"], s["ten_hit"], s["ten_rank"]) == ("verified", True, 2, True, 2)


def test_wrong_order_is_a_loss(tmp_path):
    # "1-1 & 1-0" is not on any line; "1-0 & 1-1" is (line 2). Swapping legs never wins.
    legs = [_leg(11, "A", "B"), _leg(12, "C", "D")]
    _record(tmp_path, "pair_sets", "2026-12-10", legs)
    _result(tmp_path, legs[0], 1, 1)
    _result(tmp_path, legs[1], 1, 0)
    row = _one(tmp_path)
    assert ["1-0", "1-1"] in row["lines"][:5] and row["settlement"]["finals"] == ["1-1", "1-0"]
    assert row["settlement"]["five_hit"] is False


def test_scores_on_different_lines_are_a_loss_with_a_reason(tmp_path):
    legs = [_leg(11, "A", "B"), _leg(12, "C", "D")]
    _record(tmp_path, "pair_sets", "2026-12-10", legs)
    _result(tmp_path, legs[0], 2, 1)     # line 4 first leg
    _result(tmp_path, legs[1], 0, 1)     # line 1 second leg
    s = _one(tmp_path)["settlement"]
    assert s["five_hit"] is False and s["miss_reason"] == "both_scores_present_not_on_one_line"


def test_line_ten_wins_ten_but_not_five(tmp_path):
    legs = [_leg(11, "A", "B"), _leg(12, "C", "D")]
    _record(tmp_path, "pair_sets", "2026-12-10", legs)
    _result(tmp_path, legs[0], 0, 0)
    _result(tmp_path, legs[1], 0, 0)
    s = _one(tmp_path)["settlement"]
    assert (s["five_hit"], s["ten_hit"], s["ten_rank"]) == (False, True, 10)


def test_duplicate_lines_are_quarantined(tmp_path):
    legs = [_leg(11, "A", "B"), _leg(12, "C", "D")]
    _record(tmp_path, "pair_sets", "2026-12-10", legs, [TEN[0]] * 2 + TEN[2:])
    row = _one(tmp_path)
    assert "duplicate_lines" in row["validation"]["errors"] and row["settlement"]["status"] == "quarantined"


def test_same_fixture_twice_and_prediction_after_kickoff_are_quarantined(tmp_path):
    _record(tmp_path, "pair_sets", "2026-12-10", [_leg(11, "A", "B"), _leg(11, "A", "B")])
    assert "same_fixture_twice" in _one(tmp_path)["validation"]["errors"]
    _record(tmp_path, "pair_sets", "2026-12-10", [_leg(11, "A", "B"), _leg(12, "C", "D")],
            predicted=KO + timedelta(minutes=1))
    assert "not_pre_kickoff" in _one(tmp_path)["validation"]["errors"]


def test_edited_record_fails_its_hash(tmp_path):
    legs = [_leg(11, "A", "B"), _leg(12, "C", "D")]
    _record(tmp_path, "pair_sets", "2026-12-10", legs)
    path = tmp_path / "v47_pro_five" / "pair_sets" / "2026-12-10.json"
    rec = json.loads(path.read_text())
    rec["five"]["lines"][0]["score1"] = "3-3"
    path.write_text(json.dumps(rec))
    assert "record_integrity" in _one(tmp_path)["validation"]["errors"]


def test_late_evidence_rejected_for_v51_v4_and_flagged_for_older(tmp_path):
    late = (KO - timedelta(minutes=30)).isoformat()      # after the cutoff (KO - 75 min)
    legs = [_leg(11, "A", "B", prices_observed_utc=late), _leg(12, "C", "D")]
    _record(tmp_path, "v51_sets", "2026-12-10", legs, version="v51-full-evidence-v4",
            extra={"decision_cutoff_utc": (KO - timedelta(minutes=75)).isoformat()})
    assert "late_evidence" in _one(tmp_path, "v51_big")["validation"]["errors"]
    _record(tmp_path, "v51_sets", "2026-12-10", legs, version="v51-full-evidence-v3")
    row = _one(tmp_path, "v51_big")
    assert not row["validation"]["errors"]
    assert "legacy_exception:late_evidence" in row["validation"]["warnings"]


def test_identity_conflict_and_conflicting_scores_are_quarantined(tmp_path):
    legs = [_leg(11, "A", "B"), _leg(12, "C", "D")]
    _record(tmp_path, "pair_sets", "2026-12-10", legs)
    _result(tmp_path, legs[0], 1, 0, home_id="999")      # same fixture id, other team
    _result(tmp_path, legs[1], 1, 1)
    s = _one(tmp_path)["settlement"]
    assert s["status"] == "quarantined" and s["five_hit"] is None
    _result(tmp_path, legs[0], 1, 0)
    _result(tmp_path, legs[0], 2, 0, store="prematch")   # another store disagrees about the score
    s = _one(tmp_path)["settlement"]
    assert s["status"] == "quarantined" and s["leg_states"][0]["reason"] == "score_conflict"


def test_unresolved_leg_is_pending_never_a_loss(tmp_path):
    legs = [_leg(11, "A", "B"), _leg(12, "C", "D")]
    _record(tmp_path, "pair_sets", "2026-12-10", legs)
    _result(tmp_path, legs[0], 4, 4)
    rows = _rows(tmp_path)
    assert rows[0]["settlement"]["status"] == "pending" and rows[0]["settlement"]["five_hit"] is None
    t = H.tally(rows)
    assert (t["settled"], t["misses"], t["pending"]) == (0, 0, 1)


def test_extra_time_uses_the_regulation_score(tmp_path):
    legs = [_leg(11, "A", "B"), _leg(12, "C", "D")]
    _record(tmp_path, "pair_sets", "2026-12-10", legs)
    _result(tmp_path, legs[0], 1, 0, status="AET")       # stored score is score.fulltime (90 minutes)
    _result(tmp_path, legs[1], 1, 1, status="PEN")
    assert _one(tmp_path)["settlement"]["five_rank"] == 2


def test_void_legs_are_excluded(tmp_path):
    legs = [_leg(11, "A", "B"), _leg(12, "C", "D")]
    _record(tmp_path, "pair_sets", "2026-12-10", legs)
    void = tmp_path / "v47_pro_five" / "void"
    void.mkdir(parents=True)
    (void / "11.json").write_text(json.dumps({"provider": "API-Football", "fixture_id": "11", "status": "PST",
                                              "original_kickoff_utc": KO.isoformat(),
                                              "recorded_at_utc": (KO - timedelta(hours=1)).isoformat()}))
    _result(tmp_path, legs[1], 1, 1)
    rows = _rows(tmp_path)
    assert rows[0]["settlement"]["status"] == "void" and H.tally(rows)["settled"] == 0


def test_same_pair_in_two_methods_is_one_pair_one_set_two_appearances(tmp_path):
    legs = [_leg(11, "A", "B"), _leg(12, "C", "D")]
    _record(tmp_path, "pair_sets", "2026-12-10", legs)
    rec = _record(tmp_path, "v49_sets", "2026-12-10", list(reversed(legs)),
                  [(b, a) for a, b in TEN], version="v49")       # same set, legs swapped
    assert rec["fixtures"][0]["fixture_id"] == "12"
    _result(tmp_path, legs[0], 1, 0)
    _result(tmp_path, legs[1], 1, 1)
    rows = _rows(tmp_path)
    assert all(r["settlement"]["five_rank"] == 2 for r in rows)
    assert H.counts(rows) == {"distinct_pairs": 1, "distinct_sets": 1, "method_appearances": 2}


def test_history_never_changes_a_file(tmp_path):
    legs = [_leg(11, "A", "B"), _leg(12, "C", "D")]
    _record(tmp_path, "pair_sets", "2026-12-10", legs)
    _result(tmp_path, legs[0], 1, 0)
    before = _files(tmp_path)
    H.build(tmp_path, NOW)
    assert _files(tmp_path) == before


def test_private_picks_stay_out_of_csv_and_published_counts(tmp_path):
    legs = [_leg(11, "A", "B"), _leg(12, "C", "D")]
    rec = _record(tmp_path, "custom_sets", "2026-12-10", legs, extra={"requested_by": "owner"})
    path = tmp_path / "v47_pro_five" / "custom_sets" / "2026-12-10.json"
    rec = json.loads(path.read_text())
    rec["ten_next"] = rec.pop("ten")
    rec.pop("record_sha256")
    rec["record_sha256"] = V.digest(rec)
    path.write_text(json.dumps(rec))
    _result(tmp_path, legs[0], 1, 0)
    _result(tmp_path, legs[1], 1, 1)
    view = H.build(tmp_path, NOW)
    private = [r for r in view["rows"] if r["category"] == "private_manual"]
    assert private and private[0]["five_hit"] is True
    assert view["counts"]["original_and_research"]["method_appearances"] == 0
    assert "owner" not in H.to_csv(view["rows"]) and H.to_csv(view["rows"]).count("\n") == 1
    assert H.to_csv(view["rows"], include_private=True).count("\n") == 2


# ------------------------------------------------------------------ date routing

def test_one_date_mapping_for_screen_and_archive(monkeypatch):
    import v51_full_evidence as F
    monkeypatch.setattr(F, "WEBSITE_FROM_DAY", "2026-12-12")
    assert website_routing.daily_series("2026-12-11") == website_routing.V48_DAILY
    assert website_routing.daily_series("2026-12-12") == website_routing.V51_BIG
    assert website_routing.shows(website_routing.V48_DAILY, "2026-12-11")
    assert not website_routing.shows(website_routing.V48_DAILY, "2026-12-12")


def test_archive_role_follows_the_date_and_keeps_the_original_flag(tmp_path, monkeypatch):
    import v51_full_evidence as F
    from website_prediction_archive import archive
    monkeypatch.setattr(F, "WEBSITE_FROM_DAY", "2026-12-12")
    base = tmp_path / "v47_pro_five"
    base.mkdir()
    fixtures = [{"home_team": "A", "away_team": "B"}, {"home_team": "C", "away_team": "D"}]
    row = {"fixtures": fixtures, "actual_scores": ["1-1", "1-1"], "status": "verified",
           "five": {"hit": False, "lines": ["0-0 & 0-0"]}, "ten": {"hit": False, "lines": ["0-0 & 0-0"]}}
    (base / "status.json").write_text(json.dumps({"pair_record": {"rows": [
        {**row, "day": "2026-12-11"}, {**row, "day": "2026-12-12"}]}}))
    rows = {r["day"]: r for r in archive(tmp_path)["rows"] if r["kind"] == "Exact five"}
    assert (rows["2026-12-11"]["official"], rows["2026-12-11"]["role"]) == (True, "website_daily")
    assert (rows["2026-12-12"]["official"], rows["2026-12-12"]["role"]) == (False, "earlier_daily_series")
    assert rows["2026-12-12"]["original_official"] is None      # the V48 record stores no flag


# ------------------------------------------------------------------ the real archive (computed from files)

needs_data = pytest.mark.skipif(not (DATA / "v47_pro_five" / "pair_sets").is_dir(), reason="needs the repository data")


# The real-data checks run at the current time: every 8-12 Dec final is verified by then in
# every store, whichever store a grader reads first.
@pytest.fixture(scope="module")
def real():
    rows, retro, _ = H.collect(DATA, datetime.now(timezone.utc))
    return rows, retro


def _find(rows, series, day):
    return [r for r in rows if r["series"] == series and r["day"] == day]


@needs_data
def test_v47_pro_v4_won_5_december_on_line_2(real):
    (row,) = _find(real[0], "v47_pro", "2026-12-05")
    assert row["method"] == "V47 Pro v4"
    assert row["settlement"]["finals"] == ["1-0", "1-1"] and row["settlement"]["five_rank"] == 2


@needs_data
def test_v50_strong_won_10_december_on_line_4(real):
    (row,) = _find(real[0], "v50_strong", "2026-12-10")
    assert row["role"] == "comparison" and row["original_flags"]["official"] is False
    assert row["settlement"]["finals"] == ["1-1", "1-1"] and row["settlement"]["five_rank"] == 4


@needs_data
def test_v48_lost_five_and_won_ten_on_10_december_at_line_10(real):
    (row,) = _find(real[0], "v48_daily", "2026-12-10")
    s = row["settlement"]
    assert (s["five_hit"], s["ten_hit"], s["ten_rank"]) == (False, True, 10)


@needs_data
def test_only_the_v8_control_won_v23_on_11_december(real):
    rows = {r["method"]: r for r in _find(real[0], "v23_baseline_v8", "2026-12-11") + _find(
        real[0], "v23_v23_market_form", "2026-12-11")}
    assert rows["V23 · baseline V8"]["settlement"]["five_rank"] == 3
    assert rows["V23 · V23 market form"]["settlement"]["five_hit"] is False


@needs_data
def test_website_daily_8_to_12_december_from_files(real):
    rows = [r for r in real[0] if r["role"] == "website_daily" and "2026-12-08" <= r["day"] <= "2026-12-12"]
    assert sorted(r["day"] for r in rows) == ["2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-12"]
    assert [r["series"] for r in sorted(rows, key=lambda r: r["day"])] == ["v48_daily"] * 4 + ["v51_big"]
    five, ten = H.tally(rows, "five"), H.tally(rows, "ten")
    assert (five["hits"], five["settled"]) == (0, 5)
    assert (ten["hits"], ten["settled"]) == (1, 5)


@needs_data
def test_archive_reads_result_stores_in_the_website_order(tmp_path):
    """Two stores with the same final: the archive and the website's grader agree on the store
    read first and on the first confirmation, so a later copy never un-settles a known result."""
    legs = [_leg(11, "A", "B"), _leg(12, "C", "D")]
    _record(tmp_path, "pair_sets", "2026-12-10", legs)
    _result(tmp_path, legs[0], 1, 0, verified=KO + timedelta(hours=1))                 # V47 results file
    _result(tmp_path, legs[0], 1, 0, verified=KO + timedelta(hours=9), store="prematch")
    _result(tmp_path, legs[1], 1, 1)
    between = KO + timedelta(hours=5)
    assert _one(tmp_path)["settlement"]["status"] == "verified"
    rows, _, results = H.collect(tmp_path, between)
    assert results.sources[("API-Football", "11")][0] == "prematch_verified"
    assert rows[0]["settlement"]["status"] == "verified"         # known since the first confirmation
    import v47_pro_five as v
    first = (KO + timedelta(hours=1)).isoformat()
    assert v._results(tmp_path)[("API-Football", "11")]["verified_at_utc"] == first
    assert results.get(("API-Football", "11"))["verified_at_utc"] == first


def test_replays_never_enter_a_published_rate(real):
    rows, retro = real
    assert retro and all(r["replay"] and r["category"] == "retrospective" for r in retro)
    assert not any(r["category"] == "retrospective" for r in rows)


@needs_data
def test_website_counts_match_the_main_screen():
    import matchday_site
    data = matchday_site.build(DATA, datetime.now(timezone.utc))
    shown = [d for d in data["doubles"] if "2026-12-08" <= d["day"] <= "2026-12-12"]
    history = data["prediction_archive"]["exact_five"]["website"]["days"]
    by_day = {d["day"]: d["row"] for d in history if d["row"]}
    for d in shown:
        row = by_day[d["day"]]
        assert (row["five_hit"], row["ten_hit"]) == (d["won5"], d["won10"])
        assert [x.split(" & ") for x in row["lines"]] == [[x[0], x[2]] for x in d["lines"]]
