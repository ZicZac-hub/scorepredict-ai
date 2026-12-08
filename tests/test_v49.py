"""V49 challenger: smoothed scores, no 2-0 favourites, pair chosen by its ten best lines."""
from datetime import timedelta
import json

import pytest

import v47_pro_five as v47
import v48_daily_pair as pair
import v49_dc_challenger as v49
from test_v47_pro_five import NOW, poisson_grid, write_forecast
from test_v48 import finals, market

FOUR = ("Book A", "Book B", "Book C", "Book D")


def slate(root, books=FOUR):
    """test_v48's slate, priced by four bookmakers (V49 needs at least four)."""
    ko1, ko2 = NOW + timedelta(minutes=15), NOW + timedelta(hours=2)
    lam = {601: (0.8, 0.6, ko1), 602: (0.9, 0.6, ko2), 603: (1.9, 1.6, ko2), 604: (2.0, 1.7, ko2)}
    for fid, (lh, la, ko) in lam.items():
        write_forecast(root, fid, f"H{fid}", f"A{fid}", fid * 10, fid * 10 + 1, ko, NOW - timedelta(hours=3), lh, la)
        market(root, fid, ko, lh, la, books=books, boost=("Book B", 1.1))
    return ko1


def test_fit_recovers_dixon_coles_rates():
    truth = v49.dc_grid(1.45, 0.85, -0.08)
    lh, la, rho = v49.fit_dc(truth)
    assert lh == pytest.approx(1.45, abs=0.01) and la == pytest.approx(0.85, abs=0.01)
    assert rho == pytest.approx(-0.08, abs=0.01)
    # Already a Dixon-Coles grid: smoothing changes (almost) nothing.
    smoothed = v49.smooth(truth)
    assert sum(smoothed.values()) == pytest.approx(1.0)
    assert max(abs(smoothed[k] - truth[k]) for k in truth) < 1e-3


def test_smoothing_irons_out_a_noisy_bookmaker_list():
    clean = v47.grid_probs(poisson_grid(1.3, 1.0, 8))
    noisy = dict(clean)
    noisy[(3, 3)] *= 3          # one bookmaker-list spike on an unlikely score
    total = sum(noisy.values())
    noisy = {k: p / total for k, p in noisy.items()}
    smoothed = v49.smooth(noisy)
    assert abs(smoothed[(3, 3)] - clean[(3, 3)]) < abs(noisy[(3, 3)] - clean[(3, 3)])


def test_two_nil_favourites_are_skipped():
    assert not v49.eligible(v47.grid_probs(poisson_grid(2.2, 0.1)))   # most likely 2-0
    assert not v49.eligible(v47.grid_probs(poisson_grid(0.1, 2.2)))   # most likely 0-2
    assert v49.eligible(v47.grid_probs(poisson_grid(0.9, 0.6)))


def favourite_slate(root):
    ko1, ko2 = NOW + timedelta(minutes=15), NOW + timedelta(hours=2)
    games = {801: (0.8, 0.6, ko1), 802: (0.9, 0.6, ko2), 803: (2.1, 0.1, ko2), 804: (2.2, 0.1, ko2)}
    for fid, (lh, la, ko) in games.items():
        write_forecast(root, fid, f"H{fid}", f"A{fid}", fid * 10, fid * 10 + 1, ko, NOW - timedelta(hours=3), lh, la)
        market(root, fid, ko, lh, la, books=FOUR)
    return v47.sydney_day(ko1)


def test_challenger_never_uses_a_two_nil_favourite_and_never_touches_the_official_pick(tmp_path):
    day = favourite_slate(tmp_path)
    official = pair.freeze(root=tmp_path, now=NOW)["days"][day]
    rec = v49.freeze(root=tmp_path, now=NOW)["days"][day]["frozen"]
    assert rec["official"] is False and rec["version"] == v49.VERSION
    assert {f["fixture_id"] for f in rec["fixtures"]} == {"801", "802"}
    assert all(f["v48_top_score"] not in ("2-0", "0-2") for f in rec["fixtures"])
    assert rec["ten"]["lines"][:5] == rec["five"]["lines"] and rec["ten"]["line_count"] == 10
    assert all("home_rate" in f["fitted_model"] for f in rec["fixtures"])
    # The official V48 record is written by V48 alone and stays exactly as it was.
    path = tmp_path / v47.OUT_NAME / pair.SET_DIR / f"{day}.json"
    if official.get("status") == "frozen":
        assert json.loads(path.read_text()) == official["frozen"]
    assert (tmp_path / v47.OUT_NAME / v49.SET_DIR / f"{day}.json").exists()
    assert v49.freeze(root=tmp_path, now=NOW)["days"][day]["status"] == "already_frozen"


def test_a_match_priced_by_only_three_bookmakers_is_not_a_leg(tmp_path):
    ko1, ko2 = NOW + timedelta(minutes=15), NOW + timedelta(hours=2)
    games = {901: (0.5, 0.4, ko1, FOUR[:3]), 902: (0.8, 0.6, ko1, FOUR),
             903: (0.9, 0.6, ko2, FOUR), 904: (1.9, 1.6, ko2, FOUR)}
    for fid, (lh, la, ko, books) in games.items():
        write_forecast(tmp_path, fid, f"H{fid}", f"A{fid}", fid * 10, fid * 10 + 1, ko, NOW - timedelta(hours=3), lh, la)
        market(tmp_path, fid, ko, lh, la, books=books)
    day = v47.sydney_day(ko1)
    official = pair.freeze(root=tmp_path, now=NOW)["days"][day]["frozen"]
    assert "901" in {f["fixture_id"] for f in official["fixtures"]}   # V48 takes the most concentrated game
    rec = v49.freeze(root=tmp_path, now=NOW)["days"][day]["frozen"]
    assert "901" not in {f["fixture_id"] for f in rec["fixtures"]}
    assert all(len(f["bookmakers"]) >= v49.MIN_BOOKS for f in rec["fixtures"])


def test_challenger_locks_with_the_official_pair(tmp_path):
    slate(tmp_path)
    early = NOW - timedelta(minutes=30)
    day = v47.sydney_day(NOW + timedelta(minutes=15))
    assert v49.freeze(root=tmp_path, now=early)["days"][day]["status"] == "preview"
    official = tmp_path / v47.OUT_NAME / pair.SET_DIR / f"{day}.json"
    official.parent.mkdir(parents=True)
    official.write_text("{}")   # the official pair has just locked
    rec = v49.freeze(root=tmp_path, now=early)["days"][day]["frozen"]
    assert rec["locked_by"] == "with_official_pair"


def test_registration_day_is_respected(tmp_path, monkeypatch):
    slate(tmp_path)
    monkeypatch.setattr(v49, "REGISTERED_FROM_DAY", "2099-01-01")
    day = v47.sydney_day(NOW + timedelta(minutes=15))
    assert v49.freeze(root=tmp_path, now=NOW)["days"][day]["status"] == "before_registration"


def test_evaluate_grades_both_bets_and_compares_with_the_official_pair(tmp_path):
    slate(tmp_path)
    day = v47.sydney_day(NOW + timedelta(minutes=15))
    off = pair.freeze(root=tmp_path, now=NOW)["days"][day]["frozen"]
    rec = v49.freeze(root=tmp_path, now=NOW)["days"][day]["frozen"]
    assert {f["fixture_id"] for f in rec["fixtures"]} == {f["fixture_id"] for f in off["fixtures"]}
    top = rec["five"]["lines"][0]
    finals(tmp_path, rec, (top["score1"], top["score2"]))
    graded = v49.evaluate(root=tmp_path, now=NOW + timedelta(hours=6))
    assert graded["five"]["hits"] == graded["ten"]["hits"] == 1 and graded["official"] is False
    head = graded["head_to_head"]["five"]
    assert head["days"] == 1 and head["v49_wins"] == 1
    assert head["v48_wins"] == int(any([p["score1"], p["score2"]] == [top["score1"], top["score2"]]
                                       for p in off["five"]["lines"]))
    # A tampered record is rejected, not graded.
    path = tmp_path / v47.OUT_NAME / v49.SET_DIR / f"{day}.json"
    data = json.loads(path.read_text())
    data["five"]["lines"][0]["score1"] = "9-9"
    path.write_text(json.dumps(data))
    assert v49.evaluate(root=tmp_path, now=NOW + timedelta(hours=6))["invalid_records"] == 1
