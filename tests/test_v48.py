"""V48: one pair a day, Bet 1 (top five) + Bet 2 (top ten incl. Bet 1), money check and research dossier."""
from datetime import timedelta
import json

import pytest

import v47_exact70 as exact70
import v47_pro_five as v47
import v47_result_five as result_five
import v48_daily_pair as pair
import v48_dossier as dossier
import v48_money as money
from test_v47_pro_five import NOW, odds_list, poisson_grid, quotes, write_forecast

ON = {"V47_WORLDWIDE": "false"}


def market(root, fid, kickoff, lh, la, books=("Book A", "Book B", "Book C"), observed=None, boost=None):
    """Correct-score prices from several bookmakers (``boost`` raises one book's prices)."""
    folder = root / "v24_market_catalog" / "fixtures" / str(fid)
    folder.mkdir(parents=True, exist_ok=True)
    qs = []
    for book in books:
        prices = odds_list(lh, la)
        if boost and book == boost[0]:
            prices = {k: o * boost[1] for k, o in prices.items()}
        qs += quotes(fid, kickoff, observed or NOW - timedelta(hours=2), prices, book=book)
    (folder / f"q{len(list(folder.glob('*.json')))}.json").write_text(
        json.dumps({"correct_score_market_quotes": qs}))


def slate(root, ko1=None, ko2=None, books=("Book A", "Book B", "Book C")):
    ko1 = ko1 or NOW + timedelta(minutes=15)
    ko2 = ko2 or NOW + timedelta(hours=2)
    lam = {601: (0.8, 0.6, ko1), 602: (0.9, 0.6, ko2), 603: (1.9, 1.6, ko2), 604: (2.0, 1.7, ko2)}
    for fid, (lh, la, ko) in lam.items():
        write_forecast(root, fid, f"H{fid}", f"A{fid}", fid * 10, fid * 10 + 1, ko, NOW - timedelta(hours=3), lh, la)
        market(root, fid, ko, lh, la, books=books, boost=("Book B", 1.1))
    return ko1


def finals(root, rec, scores):
    out = {}
    for leg, score in zip(rec["fixtures"], scores):
        if score is None:
            continue
        h, a = map(int, score.split("-"))
        out[leg["fixture_id"]] = {
            "provider": "API-Football", "fixture_id": leg["fixture_id"], "home_team_id": leg["home_team_id"],
            "away_team_id": leg["away_team_id"], "kickoff_utc": leg["kickoff_utc"], "home_goals": h,
            "away_goals": a, "status": "FT", "score_basis": "regulation", "evidence_version": 2,
            "verified_at_utc": (NOW + timedelta(hours=5)).isoformat()}
    path = root / "v10_prospective" / "verified_results.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out))


# ------------------------------------------------------------------ money

def test_double_price_uses_one_bookmaker_for_both_legs():
    a = {"X": {(1, 0): 6.0}, "Y": {(1, 0): 9.0}}
    b = {"X": {(0, 0): 10.0}, "Y": {(0, 0): 5.0}, "Z": {(0, 0): 50.0}}
    price = money.double_prices(a, b, (1, 0), (0, 0))
    assert price["best"] == 60.0 and price["best_book"] == "X"  # not 9 x 50 from two books
    assert price["median"] == pytest.approx(52.5) and price["books"] == 2
    assert money.double_prices(a, b, (2, 0), (0, 0)) is None


def test_exact_money_reports_payouts_and_expected_return(tmp_path):
    ko = NOW + timedelta(hours=1)
    for fid in (1, 2):
        market(tmp_path, fid, ko, 1.0, 0.8)
    legs = [{"fixture_id": str(f), "kickoff_utc": ko.isoformat()} for f in (1, 2)]
    lines = [{"score1": "1-0", "score2": "0-0", "joint_probability": 0.02},
             {"score1": "0-0", "score2": "1-0", "joint_probability": 0.02}]
    m = money.exact_money(tmp_path, legs, lines, NOW)
    expected = odds_list(1.0, 0.8)[(1, 0)] * odds_list(1.0, 0.8)[(0, 0)]
    assert m["lines"][0]["best_price"] == pytest.approx(expected, abs=0.01)
    assert m["expected_return_per_unit_best_book"] == pytest.approx(0.02 * expected, abs=0.001)
    # Prices published after the lock are never used.
    assert money.exact_money(tmp_path, legs, lines, NOW - timedelta(hours=3)) is None


def test_result_money_shows_a_winning_set_can_lose_money(tmp_path):
    lines = [{"result1": a, "result2": b, "joint_probability": p}
             for a, b, p in (("H", "H", 0.64), ("H", "D", 0.13), ("D", "H", 0.1), ("H", "A", 0.06), ("A", "H", 0.04))]
    legs = [{"fixture_id": "9", "kickoff_utc": (NOW + timedelta(hours=1)).isoformat()},
            {"fixture_id": "10", "kickoff_utc": (NOW + timedelta(hours=1)).isoformat()}]
    est = money.result_money(tmp_path, legs, lines, NOW)
    assert est["estimated"] and est["flat_most_likely_line_returns"] < 5
    assert est["dutched_win_returns"] < 5  # 97% coverage, ~8.6% margin per leg
    # Real raw prices when they exist (one bookmaker for both legs).
    for fid, prices in (("9", {"Home": 1.2, "Draw": 6.5, "Away": 13}), ("10", {"Home": 1.3, "Draw": 5.5, "Away": 9})):
        folder = tmp_path / v47.OUT_NAME / "odds" / fid
        folder.mkdir(parents=True)
        (folder / "a.json").write_text(json.dumps({
            "observed_at_utc": (NOW - timedelta(hours=1)).isoformat(),
            "other_markets": {"Bk": {"1x2": {"prices": prices,
                                             "update_utc": (NOW - timedelta(hours=1)).isoformat()}}}}))
    real = money.result_money(tmp_path, legs, lines, NOW)
    assert not real["estimated"] and real["lines"][0]["price"] == pytest.approx(1.56)
    assert real["dutched_win_returns"] == pytest.approx(5 / sum(1 / r["price"] for r in real["lines"]), abs=0.01)


# ------------------------------------------------------------------ daily pair

def test_bet_two_is_bet_one_plus_the_next_five():
    a = v47.grid_probs(poisson_grid(0.9, 0.7))
    b = v47.grid_probs(poisson_grid(1.0, 0.6))
    lines, cov = v47.optimal_five(a, b, k=10)
    five, cov5 = v47.optimal_five(a, b)
    bets = pair.split(lines)
    assert bets["five"] == five and len(bets["ten"]) == 10 and bets["ten"][:5] == five
    brute = sorted((pa * pb for pa in a.values() for pb in b.values()), reverse=True)
    assert sum(x["joint_probability"] for x in bets["ten"]) == pytest.approx(sum(brute[:10]))
    assert cov == pytest.approx(sum(brute[:10])) and cov5 == pytest.approx(sum(brute[:5]))


def test_daily_pair_freezes_two_bets_with_money_and_research(tmp_path):
    slate(tmp_path)
    preview = pair.freeze(root=tmp_path, now=NOW - timedelta(minutes=30))
    day = next(iter(preview["days"]))
    assert preview["days"][day]["status"] == "preview"
    assert not (tmp_path / v47.OUT_NAME / pair.SET_DIR).exists()
    rec = pair.freeze(root=tmp_path, now=NOW)["days"][day]["frozen"]
    assert {f["fixture_id"] for f in rec["fixtures"]} == {"601", "602"}  # the two low-scoring games
    assert rec["five"]["line_count"] == 5 and rec["ten"]["line_count"] == 10
    assert rec["ten"]["lines"][:5] == rec["five"]["lines"]
    assert rec["ten"]["estimated_coverage"] > rec["five"]["estimated_coverage"]
    frontier = rec["coverage_frontier"]
    assert 10 < frontier["lines_for_50_pct"] < frontier["lines_for_70_pct"]
    trial = rec["bookmaker_challenger"]
    assert len(trial["lines"]) == 5
    assert trial["bookmaker_counts"] == [3, 3]
    assert rec["five"]["money"]["priced_lines"] == 5 and rec["ten"]["money"]["priced_lines"] == 10
    assert rec["five"]["money"]["lines"][0]["best_book"] == "Book B"
    assert rec["dossier"]["numerical_weight"] == 0.0 and len(rec["dossier"]["legs"]) == 2
    assert pair.freeze(root=tmp_path, now=NOW)["days"][day]["status"] == "already_frozen"
    # Line 6 comes in: only Bet 2 wins; units are counted for each bet separately.
    line = rec["ten"]["lines"][5]
    finals(tmp_path, rec, (line["score1"], line["score2"]))
    graded = pair.evaluate(root=tmp_path, now=NOW + timedelta(hours=6))
    assert graded["five"]["verified_sets"] == graded["ten"]["verified_sets"] == 1
    assert graded["five"]["hits"] == 0 and graded["ten"]["hits"] == 1
    row = graded["rows"][0]
    assert row["five_attribution"]["classification"] in (
        "one_leg_score_outside_selected_options", "leg_scores_present_but_not_in_same_combination")
    challenger_hit = any(line["score1"] == pick["score1"] and line["score2"] == pick["score2"]
                         for pick in trial["lines"])
    assert graded["bookmaker_challenger"] == {
        "verified_sets": 1, "baseline_hits": 0, "challenger_hits": int(challenger_hit),
        "gained_hits": int(challenger_hit), "lost_hits": 0, "frozen_sets": 1,
    }
    assert row["five"]["money"]["profit"] == -5
    assert row["ten"]["money"]["returned"] == rec["ten"]["money"]["lines"][5]["best_price"]
    assert graded["ten"]["money"]["profit"] == pytest.approx(row["ten"]["money"]["returned"] - 10, abs=0.01)
    # Line 1 comes in: both bets win.
    top = rec["five"]["lines"][0]
    finals(tmp_path, rec, (top["score1"], top["score2"]))
    both = pair.evaluate(root=tmp_path, now=NOW + timedelta(hours=6))
    assert both["five"]["hits"] == both["ten"]["hits"] == 1
    assert both["rows"][0]["five_attribution"] == {
        "classification": "hit", "leg_scores_covered": [True, True]}


def test_daily_pair_requires_three_bookmakers_for_each_leg(tmp_path):
    first = slate(tmp_path, books=("Book A", "Book B"))
    market(tmp_path, 601, first, 0.8, 0.6, books=("Book C",))
    day = v47.sydney_day(first)
    assert pair.freeze(root=tmp_path, now=NOW)["days"][day]["status"] == "waiting_for_bookmaker_prices"
    market(tmp_path, 602, NOW + timedelta(hours=2), 0.9, 0.6, books=("Book C",))
    record = pair.freeze(root=tmp_path, now=NOW)["days"][day]["frozen"]
    assert [len(leg["bookmakers"]) for leg in record["fixtures"]] == [3, 3]


def test_daily_pair_miss_is_known_after_the_first_leg_and_tampering_is_rejected(tmp_path):
    slate(tmp_path)
    rec = next(iter(pair.freeze(root=tmp_path, now=NOW)["days"].values()))["frozen"]
    finals(tmp_path, rec, ("7-6", None))
    graded = pair.evaluate(root=tmp_path, now=NOW + timedelta(hours=6))
    row = graded["rows"][0]
    assert row["five"]["hit"] is False and row["ten"]["hit"] is False
    assert row["five"]["money"]["profit"] == -5 and row["ten"]["money"]["profit"] == -10
    assert row["status"] == "pending"
    assert "five_attribution" not in row
    assert graded["five"]["verified_sets"] == graded["ten"]["verified_sets"] == 0
    assert graded["five"]["money"]["staked"] == 0
    assert graded["target_review"]["issued"] == 1 and graded["target_review"]["verified"] == 0
    assert graded["bookmaker_challenger"]["frozen_sets"] == 1
    assert graded["bookmaker_challenger"]["verified_sets"] == 0
    path = next((tmp_path / v47.OUT_NAME / pair.SET_DIR).glob("*.json"))
    data = json.loads(path.read_text())
    data["five"]["lines"][0]["score1"] = "9-9"
    path.write_text(json.dumps(data))
    assert pair.evaluate(root=tmp_path, now=NOW)["invalid_records"] == 1


def test_daily_pair_rejects_duplicate_lines_even_when_the_record_digest_matches(tmp_path):
    slate(tmp_path)
    day = next(iter(pair.freeze(root=tmp_path, now=NOW)["days"]))
    path = tmp_path / v47.OUT_NAME / pair.SET_DIR / f"{day}.json"
    record = json.loads(path.read_text())
    record["five"]["lines"][1] = record["five"]["lines"][0]
    record["ten"]["lines"][1] = record["ten"]["lines"][0]
    for name in pair.BETS:
        record[name]["estimated_coverage"] = sum(line["joint_probability"] for line in record[name]["lines"])
    record.pop("record_sha256")
    record["record_sha256"] = v47.digest(record)
    path.write_text(json.dumps(record))
    graded = pair.evaluate(root=tmp_path, now=NOW + timedelta(hours=6))
    assert graded["invalid_records"] == 1
    assert graded["target_review"]["issued"] == 0


def test_daily_pair_void_evidence_does_not_remove_an_earlier_pending_set(tmp_path):
    slate(tmp_path)
    record = next(iter(pair.freeze(root=tmp_path, now=NOW)["days"].values()))["frozen"]
    leg = record["fixtures"][0]
    recorded = NOW + timedelta(hours=5)
    path = tmp_path / v47.OUT_NAME / "void" / f"{leg['fixture_id']}.json"
    path.parent.mkdir()
    path.write_text(json.dumps({
        "provider": "API-Football", "fixture_id": leg["fixture_id"], "status": "PST",
        "original_kickoff_utc": leg["kickoff_utc"], "recorded_at_utc": recorded.isoformat(),
    }))
    prior = pair.evaluate(root=tmp_path, now=recorded - timedelta(seconds=1))
    assert prior["pending_sets"] == 1 and prior["target_review"]["issued"] == 1
    after = pair.evaluate(root=tmp_path, now=recorded)
    assert after["void_sets"] == 1 and after["target_review"]["issued"] == 0
    assert "five_attribution" not in after["rows"][0]


def test_first_100_review_keeps_pending_sets_and_requires_70_hits():
    def row(index, status="verified", eligible=True):
        predicted = NOW + timedelta(days=index)
        return {"day": v47.sydney_day(predicted), "predicted_at_utc": predicted.isoformat(),
                "target_eligible": eligible, "status": status,
                "fixtures": [{"fixture_id": f"{index}/{leg}"} for leg in range(2)],
                "five": {"hit": index >= 30}}

    rows = [row(-2, "void"), row(-1, eligible=False)] + [row(i) for i in range(101)]
    rows[2]["status"] = "pending"
    review = pair._target_review(reversed(rows))
    assert (review["status"], review["issued"], review["verified"]) == ("waiting_for_verification", 100, 99)
    assert not review["met"]

    rows[2]["status"] = "verified"
    review = pair._target_review(rows)
    assert (review["status"], review["hits"], review["hit_rate"]) == ("met", 70, 0.7)
    assert review["wilson_95"][0] < 0.7 < review["wilson_95"][1]

    rows[32]["five"]["hit"] = False
    review = pair._target_review(rows)
    assert (review["status"], review["hits"], review["met"]) == ("below_target", 69, False)


def test_all_four_sets_lock_together_before_the_first_picked_match(tmp_path):
    ko1 = NOW + timedelta(minutes=15)
    ko2, ko3 = NOW + timedelta(hours=3), NOW + timedelta(hours=3, minutes=30)
    games = {701: (0.6, 0.5, ko1), 702: (0.6, 0.6, ko1), 703: (2.8, 0.4, ko2), 704: (2.7, 0.4, ko3)}
    for fid, (lh, la, ko) in games.items():
        write_forecast(tmp_path, fid, f"H{fid}", f"A{fid}", fid * 10, fid * 10 + 1, ko, NOW - timedelta(hours=3), lh, la)
        market(tmp_path, fid, ko, lh, la)
    day = v47.sydney_day(ko1)
    t = pair.freeze(root=tmp_path, now=NOW)["days"][day]
    assert t["status"] == "frozen" and t["frozen"]["locked_by"] == "own_first_kickoff"
    assert result_five.freeze(root=tmp_path, now=NOW)["days"][day]["frozen"]["locked_by"] == "joint_daily_lock"
    assert exact70.freeze(root=tmp_path, now=NOW)["days"][day]["status"] == "frozen"
    assert v47.freeze(root=tmp_path, now=NOW)["days"][day]["status"] == "frozen"


def test_owner_custom_set_keeps_one_pair_that_day(tmp_path):
    slate(tmp_path)
    day = v47.sydney_day(NOW + timedelta(minutes=15))
    folder = tmp_path / v47.OUT_NAME / pair.CUSTOM_DIR
    folder.mkdir(parents=True)
    (folder / f"{day}.json").write_text("{}")
    assert pair.freeze(root=tmp_path, now=NOW)["days"][day]["status"] == "owner_custom_set"
    assert not (tmp_path / v47.OUT_NAME / pair.SET_DIR).exists()


# ------------------------------------------------------------------ dossier

def api_game(fid, when, home, away, hg, ag, status="FT"):
    return {"fixture": {"id": fid, "date": when.isoformat(), "status": {"short": status}},
            "league": {"name": "L"}, "teams": {"home": {"id": home, "name": f"T{home}"},
                                               "away": {"id": away, "name": f"T{away}"}},
            "goals": {"home": hg, "away": ag}, "score": {"fulltime": {"home": hg, "away": ag}}}


def fake_api(calls, ko, per_season=40):
    def call(endpoint, params):
        calls.append((endpoint, dict(params)))
        if endpoint == "/fixtures":
            t, season = params["team"], params["season"]
            current = ko.year if ko.month >= 7 else ko.year - 1
            base = ko - timedelta(days=365 * max(0, current - season))
            games = [api_game(season * 1000 + t * 100 + i, base - timedelta(days=7 * (i + 1)),
                              t if i % 2 == 0 else 99, 99 if i % 2 == 0 else t, i % 3, 1)
                     for i in range(per_season)]
            return games + [api_game(season * 1000 + t * 100 + 99, ko + timedelta(days=1), t, 99, None, None, "NS")]
        if endpoint == "/fixtures/headtohead":
            home, away = map(int, params["h2h"].split("-"))
            return [api_game(7000, ko - timedelta(days=90), home, away, 1, 1)]
        if endpoint == "/injuries":
            return [{"player": {"name": "P One", "type": "Missing Fixture", "reason": "Knee"},
                     "team": {"id": 1, "name": "T1"}}]
        return []
    return call


def test_dossier_collect_pulls_three_seasons_and_waits_until_eight_hours(tmp_path):
    ko = NOW + timedelta(hours=3)
    legs = [{"fixture_id": 1, "home_team_id": 1, "away_team_id": 2, "kickoff_utc": ko.isoformat(), "season": 2026},
            {"fixture_id": 2, "home_team_id": 3, "away_team_id": 4, "kickoff_utc": ko.isoformat(), "season": 2026}]
    calls = []
    assert dossier.collect(tmp_path, NOW - timedelta(hours=6), fake_api(calls, ko), [legs]) == 0  # too early
    assert dossier.collect(tmp_path, NOW, fake_api(calls, ko), [legs]) == 2
    assert len(calls) == 16  # per leg: 3 seasons x 2 teams, head-to-head, injuries
    assert {c[1]["season"] for c in calls if c[0] == "/fixtures"} == {2024, 2025, 2026}
    rec = dossier.api_research(tmp_path, 1, NOW + timedelta(minutes=1))
    assert len(rec["teams"]["home"]["games"]) == 120  # unplayed games are dropped
    assert rec["head_to_head"][0]["home_goals"] == 1 and rec["injuries"][0]["player"] == "P One"
    assert dossier.api_research(tmp_path, 1, NOW - timedelta(minutes=1)) is None  # no look-ahead


def test_history_check_compares_team_history_with_bookmaker_lines(tmp_path):
    ko = NOW + timedelta(hours=3)
    legs = [{"fixture_id": 1, "home_team_id": 1, "away_team_id": 2, "kickoff_utc": ko.isoformat(),
             "home_team": "One", "away_team": "Two", "top_scores": [{"score": "1-0", "probability": 0.14}]},
            {"fixture_id": 2, "home_team_id": 3, "away_team_id": 4, "kickoff_utc": ko.isoformat(),
             "home_team": "Three", "away_team": "Four", "top_scores": [{"score": "0-0", "probability": 0.12}]}]
    def games(venue, score, n):
        return [{"venue": venue, "score": score, "date": (NOW - timedelta(days=7 * i)).date().isoformat()}
                for i in range(1, n + 1)]
    home = games("H", "1-0", 30) + games("A", "0-0", 30)
    away = games("A", "0-1", 30) + games("H", "1-1", 30)
    lines = [{"score1": "1-0", "score2": "1-0", "joint_probability": 0.02},
             {"score1": "3-3", "score2": "3-3", "joint_probability": 0.0001}]
    check = dossier.history_check(legs, [(home, away), (home, away)], lines)
    assert check["status"] == "ok" and check["numerical_weight"] == 0.0
    assert check["legs"][0]["history_top_scores"][0][0].endswith("-0")  # the away side never scored
    assert check["lines"][0]["history"] > 100 * check["lines"][1]["history"]
    assert check["lines"][0]["seen"][0] == {"times": 30, "games": 30}  # home side won 1-0 at home 30 times
    assert check["lines"][0]["seen"][1] == {"times": 30, "games": 30}  # away side lost 0-1 away 30 times
    thin = dossier.history_check(legs, [(home[:5], away), (home, away)], lines)
    assert thin["status"] == "not_enough_history"


def test_capture_collects_dossier_for_the_daily_pair(tmp_path):
    ko = NOW + timedelta(hours=3)
    for fid, (lh, la) in {801: (0.8, 0.6), 802: (0.9, 0.6)}.items():
        write_forecast(tmp_path, fid, f"H{fid}", f"A{fid}", fid * 10, fid * 10 + 1, ko, NOW - timedelta(hours=2), lh, la)
        market(tmp_path, fid, ko, lh, la)
    calls = []

    def fake(key, endpoint, params, with_metadata=False, **_):
        data = fake_api(calls, ko)(endpoint, params) if endpoint != "/odds" else []
        if endpoint == "/odds":
            calls.append((endpoint, dict(params)))
        return {"data": data, "metadata": {"fetched_at_utc": NOW.isoformat()}}

    report = v47.capture_odds(root=tmp_path, now=NOW, api_key="k", environ=ON, request=fake)
    research = [c for c in calls if c[0] != "/odds"]
    assert len(research) == 16 and report["dossier_fixtures"] == 2
    v47.capture_odds(root=tmp_path, now=NOW + timedelta(minutes=5), api_key="k", environ=ON, request=fake)
    assert len([c for c in calls if c[0] != "/odds"]) == 16  # not repeated within 6 hours
    off = v47.capture_odds(root=tmp_path / "x", now=NOW, api_key="k", environ={**ON, "V48_DOSSIER": "false"},
                           request=fake)
    assert "dossier_fixtures" not in off
    rec = next(iter(pair.freeze(root=tmp_path, now=ko - timedelta(minutes=20))["days"].values()))["frozen"]
    leg = rec["dossier"]["legs"][0]
    assert leg["teams"]["home"]["history_games"] == 120 and leg["injuries"]
    assert leg["teams"]["home"]["source"].startswith("API-Football, 120 games over 3 seasons")
    check = rec["dossier"]["history_check"]
    assert check["status"] == "ok" and len(check["lines"]) == 10


def test_form_summary_and_stored_finals_fallback(tmp_path):
    games = [{"score": s, "result": r} for s, r in (("1-0", "W"), ("0-0", "D"), ("0-2", "L"))]
    sm = dossier.form_summary(games)
    assert sm["form"] == "WDL" and sm["clean_sheets"] == 2 and sm["failed_to_score"] == 2 and sm["under_2_5"] == 3
    folder = tmp_path / v47.OUT_NAME / "archive" / "results"
    folder.mkdir(parents=True)
    (folder / "d.json").write_text(json.dumps({"fixtures": {"5": {
        "status": "FT", "regulation_score": {"home": 2, "away": 1}, "kickoff_utc": (NOW - timedelta(days=3)).isoformat(),
        "home_team_id": "1", "away_team_id": "7", "home_team": "One", "away_team": "Seven"}, "6": {
        "status": "FT", "regulation_score": {"home": 0, "away": 0}, "kickoff_utc": (NOW + timedelta(days=3)).isoformat(),
        "home_team_id": "7", "away_team_id": "1", "home_team": "Seven", "away_team": "One"}}}))
    rows = dossier.recent_finals(dossier._finals(tmp_path), "1", NOW)
    assert rows == [{"date": (NOW - timedelta(days=3)).date().isoformat(), "venue": "H", "opponent": "Seven",
                     "score": "2-1", "result": "W"}]  # the later game is not included
