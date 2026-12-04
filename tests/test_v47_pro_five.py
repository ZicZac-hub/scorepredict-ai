"""V47 bookmaker-calibrated five doubles: probability, timing, capture and grading."""
from datetime import datetime, timedelta, timezone
from itertools import product
import json
import math

import pytest

import v47_pro_five as v47

NOW = datetime(2032, 7, 3, 6, tzinfo=timezone.utc)


def poisson_grid(lh, la, n=8):
    f = lambda k, l: math.exp(-l) * l ** k / math.factorial(k)
    return [[f(h, lh) * f(a, la) for a in range(n)] for h in range(n)]


def odds_list(lh, la, margin=1.25):
    grid = poisson_grid(lh, la, 6)
    total = sum(map(sum, grid))
    return {(h, a): 1 / (grid[h][a] / total * margin) for h in range(6) for a in range(6)}


def quotes(fid, kickoff, observed, prices, book="Book A", updated=None):
    return [{"market": "correct_score_90min", "fixture_id": str(fid), "bookmaker": book,
             "score": [h, a], "decimal_odds": o, "kickoff_utc": kickoff.isoformat(),
             "observed_at_utc": observed.isoformat(),
             "updated_at_utc": (updated or observed).isoformat()} for (h, a), o in prices.items()]


def write_forecast(root, fid, home, away, hid, aid, kickoff, captured, lh=1.3, la=1.1):
    folder = root / "v10_prospective" / "forecasts" / "API-Football" / str(fid)
    folder.mkdir(parents=True, exist_ok=True)
    row = {"model_key": "v8", "score_basis": "regulation", "provider": "API-Football",
           "fixture_id": str(fid), "forecast_id": f"f{fid}", "input_digest": f"d{fid}",
           "home_team": home, "away_team": away, "home_team_id": str(hid), "away_team_id": str(aid),
           "kickoff_utc": kickoff.isoformat(), "captured_at_utc": captured.isoformat(),
           "competition": "PL", "score_matrix": poisson_grid(lh, la)}
    (folder / f"f{fid}.json").write_text(json.dumps(row))
    return row


def write_market(root, fid, kickoff, observed, prices):
    folder = root / "v24_market_catalog" / "fixtures" / str(fid)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "q.json").write_text(json.dumps(
        {"correct_score_market_quotes": quotes(fid, kickoff, observed, prices)}))


def test_power_devig_sums_to_one_and_keeps_more_on_favourites():
    implied = {k: 1 / o for k, o in odds_list(1.4, 1.0).items()}
    fair = v47.devig_power(implied)
    total = sum(implied.values())
    assert abs(sum(fair.values()) - 1) < 1e-12
    top = max(fair, key=fair.get)
    assert fair[top] > implied[top] / total  # longshot bias removed toward likely scores
    assert v47.devig_power({(1, 0): 0.2, (0, 0): 0.3}) is None  # no margin: incomplete list


def test_market_distribution_respects_time_and_completeness():
    ko = NOW + timedelta(hours=3)
    good = quotes(1, ko, NOW - timedelta(hours=1), odds_list(1.2, 1.0))
    late = quotes(1, ko, NOW + timedelta(minutes=5), odds_list(3.0, 0.2), book="Late")
    short = quotes(1, ko, NOW - timedelta(hours=1), dict(list(odds_list(1, 1).items())[:5]), book="Short")
    stale = quotes(1, ko, NOW - timedelta(hours=60), odds_list(3.0, 0.2), book="Stale")
    result = v47.market_distribution(good + late + short + stale, cutoff=NOW, kickoff=ko)
    assert result["bookmakers"] == ["Book A"]
    assert abs(sum(result["probs"].values()) - 1) < 1e-12
    assert v47.market_distribution(late, cutoff=NOW) is None


def test_calibration_lifts_draws_and_blends_market():
    model = v47.grid_probs(poisson_grid(1.3, 1.1))
    market = v47.devig_power({k: 1 / o for k, o in odds_list(1.3, 1.1).items()})
    out = v47.calibrated(model, market)
    draw = lambda d: sum(p for k, p in d.items() if k[0] == k[1])
    assert draw(out) > draw(model)
    assert abs(sum(out.values()) - 1) < 1e-12
    assert v47.calibrated(model, None) == v47.draw_lift(model, v47.MODEL_DRAW_LIFT)


def test_optimal_five_matches_brute_force():
    a = v47.grid_probs(poisson_grid(1.6, 0.9))
    b = v47.grid_probs(poisson_grid(1.0, 1.0))
    rows, cover = v47.optimal_five(a, b)
    brute = sorted((pa * pb for pa, pb in product(a.values(), b.values())), reverse=True)[:5]
    assert [r["joint_probability"] for r in rows] == pytest.approx(brute)
    assert cover == pytest.approx(sum(brute))


def _slate(tmp_path, observed=None):
    observed = observed or NOW - timedelta(hours=2)
    ko1, ko2, ko3 = (NOW + timedelta(minutes=m) for m in (30, 120, 150))
    write_forecast(tmp_path, 11, "Alpha", "Beta", 1, 2, ko1, NOW - timedelta(hours=5), 1.0, 0.9)
    write_forecast(tmp_path, 12, "Gamma", "Delta", 3, 4, ko2, NOW - timedelta(hours=5), 2.2, 1.6)
    write_forecast(tmp_path, 13, "Eps", "Zeta", 5, 6, ko3, NOW - timedelta(hours=5), 0.9, 0.8)
    write_forecast(tmp_path, 14, "Alpha", "Omega", 1, 7, ko3, NOW - timedelta(hours=5), 0.8, 0.8)
    for fid, ko, (lh, la) in ((11, ko1, (1.0, 0.9)), (12, ko2, (2.2, 1.6)), (13, ko3, (0.9, 0.8))):
        write_market(tmp_path, fid, ko, observed, odds_list(lh, la))
    return ko1


def test_freeze_picks_priced_low_scoring_pair_once(tmp_path):
    _slate(tmp_path)
    preview = v47.freeze(root=tmp_path, now=NOW - timedelta(hours=1))
    day = next(iter(preview["days"]))
    assert preview["days"][day]["status"] == "preview"
    assert not (tmp_path / v47.OUT_NAME / "sets").exists()
    # read-only mode never writes, even when due
    v47.freeze(root=tmp_path, now=NOW, publish=False)
    assert not (tmp_path / v47.OUT_NAME / "sets").exists()
    result = v47.freeze(root=tmp_path, now=NOW)
    record = result["days"][day]["frozen"]
    assert {f["fixture_id"] for f in record["fixtures"]} == {"11", "13"}  # 14 has no prices
    assert len(record["five_doubles"]) == 5
    again = v47.freeze(root=tmp_path, now=NOW + timedelta(minutes=5))
    assert again["days"][day]["status"] == "already_frozen"


def test_unpriced_slate_waits(tmp_path):
    ko = NOW + timedelta(hours=2)
    write_forecast(tmp_path, 21, "A", "B", 1, 2, ko, NOW - timedelta(hours=1))
    write_forecast(tmp_path, 22, "C", "D", 3, 4, ko, NOW - timedelta(hours=1))
    day = v47.sydney_day(ko)
    assert v47.freeze(root=tmp_path, now=NOW)["days"][day]["status"] == "waiting_for_bookmaker_prices"


def test_evaluate_grades_verified_finals(tmp_path):
    ko1 = _slate(tmp_path)
    frozen = v47.freeze(root=tmp_path, now=NOW)
    rec = next(iter(frozen["days"].values()))["frozen"]
    s1, s2 = rec["five_doubles"][0]["score1"], rec["five_doubles"][0]["score2"]
    results = {}
    for leg, score in zip(rec["fixtures"], (s1, s2)):
        h, a = map(int, score.split("-"))
        results[leg["fixture_id"]] = {
            "provider": "API-Football", "fixture_id": leg["fixture_id"], "home_team_id": leg["home_team_id"],
            "away_team_id": leg["away_team_id"], "kickoff_utc": leg["kickoff_utc"], "home_goals": h,
            "away_goals": a, "status": "FT", "score_basis": "regulation", "evidence_version": 2,
            "verified_at_utc": (NOW + timedelta(hours=5)).isoformat()}
    (tmp_path / "v10_prospective" / "verified_results.json").write_text(json.dumps(results))
    report = v47.evaluate(root=tmp_path, now=NOW + timedelta(hours=6))
    assert report["verified_sets"] == 1 and report["hits"] == 1
    assert v47.evaluate(root=tmp_path, now=NOW + timedelta(hours=1))["pending_sets"] == 1


def test_tampered_set_is_not_counted(tmp_path):
    _slate(tmp_path)
    v47.freeze(root=tmp_path, now=NOW)
    path = next((tmp_path / v47.OUT_NAME / "sets").glob("*.json"))
    data = json.loads(path.read_text())
    data["five_doubles"][0]["score1"] = "9-9"
    path.write_text(json.dumps(data))
    assert v47.evaluate(root=tmp_path, now=NOW)["invalid_records"] == 1


def test_capture_requests_league_date_then_late_refresh_within_budget(tmp_path):
    ko = NOW + timedelta(minutes=80)
    write_forecast(tmp_path, 31, "A", "B", 1, 2, ko, NOW - timedelta(hours=2))
    write_forecast(tmp_path, 32, "C", "D", 3, 4, ko, NOW - timedelta(hours=2))
    calls = []

    def fake(key, endpoint, params, with_metadata=False, **_):
        calls.append(params)
        fids = [params["fixture"]] if "fixture" in params else [31, 32]
        data = [{"fixture": {"id": fid, "date": ko.isoformat()},
                 "teams": {"home": {"id": {31: 1, 32: 3}[fid]}, "away": {"id": {31: 2, 32: 4}[fid]}},
                 "update": (NOW - timedelta(minutes=5)).isoformat(),
                 "bookmakers": [{"name": "Book", "bets": [{"name": "Exact Score", "values": [
                     {"value": f"{h}:{a}", "odd": str(round(o, 2))}
                     for (h, a), o in odds_list(1.2, 1.0).items()]}]}]} for fid in fids]
        return {"data": data, "metadata": {"fetched_at_utc": NOW.isoformat()}}

    report = v47.capture_odds(root=tmp_path, now=NOW, api_key="k", environ={}, request=fake)
    assert calls[0] == {"league": 39, "season": 2032, "date": ko.date().isoformat()}
    assert report["early_fixtures_priced"] == 2
    # Next run inside the post-lineup window refreshes the chosen pair only.
    later = NOW + timedelta(minutes=30)
    report = v47.capture_odds(root=tmp_path, now=later, api_key="k", environ={}, request=fake)
    assert [c.get("fixture") for c in calls[1:]] == [31, 32]
    assert report["late_fixtures_priced"] == 2
    # Budget is enforced across runs.
    v47.capture_odds(root=tmp_path, now=later, api_key="k",
                     environ={"V47_DAILY_ODDS_REQUESTS": "3"}, request=fake)
    assert len(calls) == 3


def test_capture_without_key_or_disabled_makes_no_request(tmp_path):
    called = []
    fake = lambda *a, **k: called.append(1)
    assert v47.capture_odds(root=tmp_path, now=NOW, api_key="", environ={}, request=fake)["status"] == "no_api_key"
    assert v47.capture_odds(root=tmp_path, now=NOW, api_key="k", environ={"V47_ENABLED": "false"},
                            request=fake)["status"] == "disabled"
    assert not called
