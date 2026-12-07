"""V47 bookmaker-calibrated five doubles: probability, timing, capture and grading."""
from datetime import datetime, timedelta, timezone
from itertools import product
import json
import math

import pytest

import v47_pro_five as v47

NOW = datetime(2032, 7, 3, 6, tzinfo=timezone.utc)
OFF = {"V47_WORLDWIDE": "false", "V48_DOSSIER": "false"}  # dossier has its own tests (test_v48.py)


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
    ko1, ko2, ko3 = (NOW + timedelta(minutes=m) for m in (15, 120, 150))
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
                     for (h, a), o in odds_list(1.2, 1.0).items()]},
                     {"name": "Goals Over/Under", "values": [{"value": "Over 2.5", "odd": "1.9"},
                                                             {"value": "Under 2.5", "odd": "1.95"}]}]}]}
                for fid in fids]
        return {"data": data, "metadata": {"fetched_at_utc": NOW.isoformat()}}

    report = v47.capture_odds(root=tmp_path, now=NOW, api_key="k", environ=OFF, request=fake)
    assert calls[0] == {"league": 39, "season": 2032, "date": ko.date().isoformat()}
    assert report["early_fixtures_priced"] == 2
    saved = json.loads(next((tmp_path / v47.OUT_NAME / "odds" / "31").glob("*.json")).read_text())
    assert saved["other_markets"]["Book"]["over_under"]["prices"] == {"Over 2.5": 1.9, "Under 2.5": 1.95}
    # Next run inside the post-lineup window refreshes the chosen pair only.
    later = NOW + timedelta(minutes=30)
    report = v47.capture_odds(root=tmp_path, now=later, api_key="k", environ=OFF, request=fake)
    assert [c.get("fixture") for c in calls[1:]] == [31, 32]
    assert report["late_fixtures_priced"] == 2
    # Budget is enforced across runs.
    v47.capture_odds(root=tmp_path, now=later, api_key="k",
                     environ={**OFF, "V47_DAILY_ODDS_REQUESTS": "3"}, request=fake)
    assert len(calls) == 3


def test_capture_without_key_or_disabled_makes_no_request(tmp_path):
    called = []
    fake = lambda *a, **k: called.append(1)
    assert v47.capture_odds(root=tmp_path, now=NOW, api_key="", environ={}, request=fake)["status"] == "no_api_key"
    assert v47.capture_odds(root=tmp_path, now=NOW, api_key="k", environ={"V47_ENABLED": "false"},
                            request=fake)["status"] == "disabled"
    assert not called


# ------------------------------------------------------------ V47.2 worldwide

import v47_worldwide as world


def api_fixture(fid, kickoff, home, away, league=887, season=2032, status="NS", ft=(None, None)):
    return {"fixture": {"id": fid, "date": kickoff.isoformat(), "status": {"short": status}},
            "league": {"id": league, "season": season, "name": "Low League", "country": "Testland"},
            "teams": {"home": {"id": home, "name": f"T{home}"}, "away": {"id": away, "name": f"T{away}"}},
            "goals": {"home": ft[0], "away": ft[1]},
            "score": {"fulltime": {"home": ft[0], "away": ft[1]}}}


def write_world_list(root, day, items, fetched=NOW):
    folder = root / v47.OUT_NAME / "fixtures"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{day}.json").write_text(json.dumps(
        {"date": day, "fetched_at_utc": fetched.isoformat(), "fixtures": [world._compact(i) for i in items]}))


def write_profile(root, leagues):
    folder = root / v47.OUT_NAME
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "league_profile.json").write_text(json.dumps({"leagues": {
        str(lg): {"fixtures": 10, "mean_top_score_probability": p} for lg, p in leagues.items()}}))


def market_for(root, fid, kickoff, lh, la, books=3):
    folder = root / "v24_market_catalog" / "fixtures" / str(fid)
    folder.mkdir(parents=True, exist_ok=True)
    qs = []
    for b in range(books):
        qs += quotes(fid, kickoff, NOW - timedelta(hours=2), odds_list(lh, la), book=f"Book {b}")
    (folder / "q.json").write_text(json.dumps({"correct_score_market_quotes": qs}))


def test_sharpening_moves_mass_to_the_likeliest_scores():
    probs = v47.devig_power({k: 1 / o for k, o in odds_list(1.2, 1.0).items()})
    top = max(probs, key=probs.get)
    assert v47.sharpen(probs)[top] > probs[top]
    assert abs(sum(v47.sharpen(probs).values()) - 1) < 1e-12


def test_low_scoring_worldwide_pair_beats_modelled_pair_and_needs_three_books(tmp_path):
    ko = NOW + timedelta(minutes=15)
    day = ko.date().isoformat()
    # modelled pair: open, high-scoring games
    write_forecast(tmp_path, 11, "Alpha", "Beta", 1, 2, ko, NOW - timedelta(hours=5), 1.9, 1.5)
    write_forecast(tmp_path, 12, "Gamma", "Delta", 3, 4, ko, NOW - timedelta(hours=5), 1.8, 1.6)
    write_market(tmp_path, 11, ko, NOW - timedelta(hours=2), odds_list(1.9, 1.5))
    write_market(tmp_path, 12, ko, NOW - timedelta(hours=2), odds_list(1.8, 1.6))
    write_world_list(tmp_path, day, [api_fixture(901, ko, 50, 51), api_fixture(902, ko, 52, 53),
                                     api_fixture(903, ko, 54, 55)])
    market_for(tmp_path, 901, ko, 0.8, 0.6)
    market_for(tmp_path, 902, ko, 0.7, 0.7)
    market_for(tmp_path, 903, ko, 0.5, 0.5, books=2)  # too thin: ignored
    rec = next(iter(v47.freeze(root=tmp_path, now=NOW)["days"].values()))["frozen"]
    assert {f["fixture_id"] for f in rec["fixtures"]} == {"901", "902"}
    assert rec["method"]["worldwide_pool"] is True
    assert rec["fixtures"][0]["home_team"].startswith("T")
    # The switch keeps the old modelled-only behaviour.
    other = tmp_path / "copy"
    import shutil
    shutil.copytree(tmp_path, other, ignore=shutil.ignore_patterns("sets"))
    rec2 = next(iter(v47.freeze(root=other, now=NOW, worldwide=False)["days"].values()))["frozen"]
    assert {f["fixture_id"] for f in rec2["fixtures"]} == {"11", "12"}


def test_accept_result_checks_identity_and_uses_regulation_score(tmp_path):
    ko = NOW - timedelta(hours=4)
    expected = {"fixture_id": "901", "kickoff_utc": ko.isoformat(), "home_team_id": "50", "away_team_id": "51"}
    aet = api_fixture(901, ko, 50, 51, status="AET", ft=(1, 1))
    aet["goals"] = {"home": 2, "away": 1}
    assert world.accept_result(tmp_path, api_fixture(901, ko, 50, 99, status="FT", ft=(1, 0)), expected, NOW) is None
    assert world.accept_result(tmp_path, api_fixture(901, ko, 50, 51, status="1H", ft=(1, 0)), expected, NOW) is None
    stored = world.accept_result(tmp_path, aet, expected, NOW)
    assert (stored["home_goals"], stored["away_goals"]) == (1, 1)
    assert world.accept_result(tmp_path, aet, expected, NOW) is None  # never overwritten
    assert v47._results(tmp_path)[("API-Football", "901")]["home_goals"] == 1


def test_capture_prioritizes_headline_pairs_in_live_result_requests(tmp_path):
    kickoff = NOW - timedelta(hours=5)
    later = NOW - timedelta(hours=4)
    main = world._compact(api_fixture(901, kickoff, 50, 51))
    custom = world._compact(api_fixture(902, kickoff, 52, 53))
    newer = world._compact(api_fixture(903, later, 54, 55))
    for directory, fixtures in (("pair_sets", [main]), ("custom_sets", [custom]),
                                ("sets", [newer, dict(main, home_team_id="999")])):
        path = tmp_path / v47.OUT_NAME / directory / "frozen.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"fixtures": fixtures}))
    catalog = tmp_path / "v24_market_catalog" / "fixtures" / "904"
    catalog.mkdir(parents=True)
    (catalog / "q.json").write_text(json.dumps({"source_fixture_kickoff_utc": later.isoformat(),
                                               "correct_score_market_quotes": [{"x": 1}]}))
    calls = []

    def fake(key, endpoint, params, **_):
        calls.append((endpoint, params))
        return {"data": [api_fixture(901, kickoff, 50, 51, status="FT", ft=(1, 1)),
                         api_fixture(902, kickoff, 52, 53, status="FT", ft=(0, 1)),
                         api_fixture(903, later, 54, 55, status="FT", ft=(2, 2))],
                "metadata": {"fetched_at_utc": NOW.isoformat()}}

    report = v47.capture_odds(root=tmp_path, now=NOW, api_key="k", request=fake,
                              environ={**OFF, "V47_DAILY_ODDS_REQUESTS": "0", "V47_LIVE_REQUESTS": "1"})
    assert calls == [("/fixtures", {"ids": "901-902-903"})]
    assert report["results_stored"] == 3
    assert report["live_requests_used_today"] == 1
    assert report["requests_used_today"] == 0


def test_capture_settles_rescheduled_headline_fixture_after_prior_void(tmp_path):
    original = NOW - timedelta(days=2)
    kickoff = NOW - timedelta(hours=4)
    old_fixture = world._compact(api_fixture(901, original, 50, 51))
    new_fixture = world._compact(api_fixture(901, kickoff, 50, 51))
    base = tmp_path / v47.OUT_NAME / "pair_sets"
    base.mkdir(parents=True)
    for leg in (old_fixture, new_fixture):
        day = v47.sydney_day(leg["kickoff_utc"])
        (base / f"{day}.json").write_text(json.dumps({"fixtures": [leg]}))
    assert world.accept_void(tmp_path, api_fixture(901, original, 50, 51, status="PST"),
                             old_fixture, original + timedelta(hours=3))
    calls = []

    def fake(key, endpoint, params, **_):
        calls.append((endpoint, params))
        return {"data": [api_fixture(901, kickoff, 50, 51, status="FT", ft=(1, 1))],
                "metadata": {"fetched_at_utc": NOW.isoformat()}}

    report = v47.capture_odds(root=tmp_path, now=NOW, api_key="k", request=fake, environ=OFF)
    assert calls == [("/fixtures", {"ids": "901"})]
    assert report["results_stored"] == 1
    final = v47._results(tmp_path)[("API-Football", "901")]
    assert final["kickoff_utc"] == kickoff.isoformat()
    assert world.is_void(tmp_path, "901", kickoff=original, as_of=NOW)
    assert not world.is_void(tmp_path, "901", kickoff=kickoff, as_of=NOW)


def test_capture_worldwide_order_lists_then_predictable_leagues_then_research(tmp_path):
    ko = NOW + timedelta(hours=6)
    write_profile(tmp_path, {887: 0.15, 555: 0.10})
    calls = []
    old = tmp_path / "v24_market_catalog" / "fixtures" / "777"
    old.mkdir(parents=True)
    (old / "a.json").write_text(json.dumps({"source_fixture_kickoff_utc": (NOW - timedelta(days=2)).isoformat(),
                                            "source_league_id": 887,
                                            "correct_score_market_quotes": [{"x": 1}]}))

    def fake(key, endpoint, params, with_metadata=False, **_):
        calls.append((endpoint, dict(params)))
        if endpoint == "/fixtures" and "date" in params:
            data = [api_fixture(901, ko, 50, 51), api_fixture(902, ko, 52, 53, league=555),
                    api_fixture(903, ko, 54, 55, league=12345)]
            data = [d for d in data if d["fixture"]["date"][:10] == params["date"]]
        elif endpoint == "/fixtures":
            data = [api_fixture(777, NOW - timedelta(days=2), 60, 61, status="FT", ft=(0, 0))]
        else:
            data = []
        return {"data": data, "metadata": {"fetched_at_utc": NOW.isoformat()}}

    report = v47.capture_odds(root=tmp_path, now=NOW, api_key="k", environ={"V47_ARCHIVE": "false"},
                              request=fake)
    endpoints = [c[0] for c in calls]
    assert endpoints[0] == "/fixtures" and "date" in calls[0][1]
    odds = [c[1] for c in calls if c[0] == "/odds"]
    assert odds[0] == {"league": 887, "season": 2032, "date": ko.date().isoformat()}
    assert odds[1]["league"] == 555
    index = world.world_fixture_index(tmp_path)
    assert set(index) == {"901", "902"}  # unprofiled league 12345 not stored
    assert calls[-1] == ("/fixtures", {"ids": "777"})
    assert report["results_stored"] == 1


def test_fixture_lists_cover_every_utc_date_in_the_next_30_hours(tmp_path):
    late = datetime(2032, 7, 3, 23, 30, tzinfo=timezone.utc)
    asked = []
    world.refresh_fixture_lists(tmp_path, late, lambda params: asked.append(params["date"]) or [], set())
    assert asked == ["2032-07-03", "2032-07-04", "2032-07-05"]


# ------------------------------------------------------ Sportmonks side-by-side

import v47_sportmonks_shadow as shadow


def write_xg(root, fid, kickoff, captured, home="H", away="A", strong=1.6, weak=0.6):
    folder = root / "sportmonks_xg" / "forecasts"
    folder.mkdir(parents=True, exist_ok=True)
    history = []
    for i in range(4):
        when = (kickoff - timedelta(days=7 * (i + 1))).isoformat()
        history.append({"available_before_target_kickoff": True, "home_team_id": home, "away_team_id": f"x{i}",
                        "home_xg": strong, "away_xg": weak, "kickoff_utc": when})
        history.append({"available_before_target_kickoff": True, "home_team_id": f"y{i}", "away_team_id": away,
                        "home_xg": strong, "away_xg": weak, "kickoff_utc": when})
    # a match after kickoff must never be used
    history.append({"available_before_target_kickoff": True, "home_team_id": home, "away_team_id": "z",
                    "home_xg": 9.0, "away_xg": 9.0, "kickoff_utc": (kickoff + timedelta(days=1)).isoformat()})
    (folder / f"API-Football_{fid}_abc.json").write_text(json.dumps({
        "api_football_fixture_id": str(fid), "captured_at_utc": captured.isoformat(),
        "kickoff_utc": kickoff.isoformat(), "sportmonks_home_team_id": home,
        "sportmonks_away_team_id": away, "historical_xg": history}))


def test_xg_grid_uses_only_data_known_before_decision(tmp_path):
    ko = NOW + timedelta(hours=1)
    write_xg(tmp_path, 41, ko, NOW - timedelta(hours=3))
    probs = shadow.xg_probs(tmp_path, "41", ko - v47.DECISION_LEAD, ko)
    home_win = sum(p for (h, a), p in probs.items() if h > a)
    assert home_win > 0.5 and abs(sum(probs.values()) - 1) < 1e-9
    late = tmp_path / "late"
    write_xg(late, 42, ko, ko - timedelta(minutes=10))  # captured after the decision time
    assert shadow.xg_probs(late, "42", ko - v47.DECISION_LEAD, ko) is None


def test_challengers_do_not_change_picks_until_promoted(tmp_path):
    ko = NOW + timedelta(minutes=15)
    _slate(tmp_path)
    write_xg(tmp_path, 11, ko, NOW - timedelta(hours=3), home="1", away="2")
    write_xg(tmp_path, 13, NOW + timedelta(minutes=150), NOW - timedelta(hours=3), home="5", away="6")
    rec = next(iter(v47.freeze(root=tmp_path, now=NOW)["days"].values()))["frozen"]
    assert rec["sportmonks_used"] == [None, None]
    assert set(rec["sportmonks_shadow"]["five_doubles"]) == {"v47_xg10", "v47_xg20"}
    assert rec["sportmonks_shadow"]["available"]["v47_pred15"] == [False, False]
    # Once the rule is met, V47 itself uses the promoted blend.
    status = tmp_path / v47.OUT_NAME / shadow.SHADOW_DIR / "status.json"
    status.parent.mkdir(parents=True, exist_ok=True)
    status.write_text(json.dumps({"promoted": {"method": "v47_xg20", "weight": 0.2}}))
    row = v47.candidate(tmp_path, v47.latest_forecasts(tmp_path, NOW)["11"], NOW)
    assert row["sportmonks_method"] == "v47_xg20"


def test_side_by_side_report_collects_evidence_and_never_promotes_early(tmp_path):
    ko = NOW - timedelta(hours=6)
    write_forecast(tmp_path, 51, "A", "B", 1, 2, ko, ko - timedelta(hours=5))
    write_market(tmp_path, 51, ko, ko - timedelta(hours=2), odds_list(1.2, 1.0))
    write_xg(tmp_path, 51, ko, ko - timedelta(hours=3), home="1", away="2")
    (tmp_path / "v10_prospective" / "verified_results.json").write_text(json.dumps({"51": {
        "provider": "API-Football", "fixture_id": "51", "home_team_id": "1", "away_team_id": "2",
        "kickoff_utc": ko.isoformat(), "home_goals": 1, "away_goals": 0, "status": "FT",
        "score_basis": "regulation", "evidence_version": 2,
        "verified_at_utc": (ko + timedelta(hours=3)).isoformat()}}))
    report = shadow.evaluate(tmp_path, NOW)
    assert report["settled_fixtures_compared"] == 1
    assert report["methods"]["v47_xg10"]["settled_fixtures"] == 1
    assert report["status"] == "collecting_evidence" and report["promoted"] is None
    assert shadow.promoted(tmp_path) is None


def test_switch_on_rule_promotes_only_a_proven_challenger(tmp_path, monkeypatch):
    test_side_by_side_report_collects_evidence_and_never_promotes_early(tmp_path)
    monkeypatch.setattr(shadow, "PROMOTION_MIN_FIXTURES", 1)
    report = shadow.evaluate(tmp_path, NOW)
    improvement = report["methods"]["v47_xg20"]["log_loss_improvement_vs_v47"]
    if improvement["lower_95"] > 0:
        assert report["promoted"]["method"] in ("v47_xg10", "v47_xg20")
        assert report["status"] == "switch_on_rule_met"
    else:
        assert report["promoted"] is None
        assert report["status"] == "enough_fixtures_but_not_better_than_v47"


# ------------------------------------------------------- V47.3 strong days

def test_strong_day_flag_follows_threshold_and_record_splits(tmp_path, monkeypatch):
    _slate(tmp_path)
    monkeypatch.setenv("V47_MIN_COVERAGE", "0.01")
    rec = next(iter(v47.freeze(root=tmp_path, now=NOW)["days"].values()))["frozen"]
    assert rec["strong_day"] is True and rec["strong_threshold"] == 0.01
    other = tmp_path / "weak"
    _slate(other)
    monkeypatch.setenv("V47_MIN_COVERAGE", "0.99")
    weak = next(iter(v47.freeze(root=other, now=NOW)["days"].values()))["frozen"]
    assert weak["strong_day"] is False
    report = v47.evaluate(root=tmp_path, now=NOW)
    assert report["strong_days"]["verified_sets"] == 0 and report["pending_sets"] == 1


def test_lock_is_twenty_minutes_before_kickoff(tmp_path):
    _slate(tmp_path)  # first leg kicks off at NOW + 15 min
    day = v47.sydney_day(NOW + timedelta(minutes=15))
    early = v47.freeze(root=tmp_path, now=NOW - timedelta(minutes=20))["days"][day]
    assert early["status"] == "preview"
    assert early["preview"]["freezes_at_utc"] == (NOW - timedelta(minutes=5)).isoformat()
    assert v47.freeze(root=tmp_path, now=NOW - timedelta(minutes=4))["days"][day]["status"] == "frozen"


def test_research_backfill_is_capped_per_day(tmp_path, monkeypatch):
    monkeypatch.setattr(world, "RESEARCH_DAILY_MAX", 2)
    monkeypatch.setattr(world, "RESEARCH_MAX_PER_RUN", 10)
    for i in range(100):
        folder = tmp_path / "v24_market_catalog" / "fixtures" / str(5000 + i)
        folder.mkdir(parents=True)
        (folder / "a.json").write_text(json.dumps({
            "source_fixture_kickoff_utc": (NOW - timedelta(days=2)).isoformat(),
            "source_league_id": 1, "correct_score_market_quotes": [{"x": 1}]}))
    calls = []

    def fake(key, endpoint, params, with_metadata=False, **_):
        calls.append(params)
        return {"data": [], "metadata": {"fetched_at_utc": NOW.isoformat()}}

    for minute in (0, 5, 10):
        v47.capture_odds(root=tmp_path, now=NOW + timedelta(minutes=minute), api_key="k",
                         environ=OFF, request=fake)
    assert sum("ids" in c for c in calls) == 2


# ------------------------------------------------- V47.4 budget and settlement

def _odds_payload(fids_teams, ko):
    return [{"fixture": {"id": fid, "date": ko.isoformat()},
             "teams": {"home": {"id": h}, "away": {"id": a}},
             "update": (NOW - timedelta(minutes=5)).isoformat(),
             "bookmakers": [{"name": f"Book{b}", "bets": [{"name": "Exact Score", "values": [
                 {"value": f"{x}:{y}", "odd": str(round(o, 2))} for (x, y), o in odds_list(1.0, 0.9).items()]}]}
                 for b in range(3)]} for fid, h, a in fids_teams]


def test_empty_answers_are_not_requested_again_every_cycle(tmp_path):
    ko = NOW + timedelta(hours=20)
    write_forecast(tmp_path, 61, "A", "B", 1, 2, ko, NOW - timedelta(hours=1))
    write_forecast(tmp_path, 62, "C", "D", 3, 4, ko, NOW - timedelta(hours=1))
    write_forecast(tmp_path, 63, "E", "F", 5, 6, ko, NOW - timedelta(hours=1))
    calls = []

    def empty(key, endpoint, params, with_metadata=False, **_):
        calls.append(params)
        return {"data": [], "metadata": {"fetched_at_utc": NOW.isoformat()}}

    for minute in range(0, 60, 4):  # fifteen loop cycles
        v47.capture_odds(root=tmp_path, now=NOW + timedelta(minutes=minute), api_key="k",
                         environ=OFF, request=empty)
    assert len(calls) == 1  # one league/date page; no per-fixture fallback for 3 targets
    v47.capture_odds(root=tmp_path, now=NOW + timedelta(hours=9), api_key="k", environ=OFF, request=empty)
    assert len(calls) == 2  # retried after the cool-down


def test_live_bucket_survives_an_exhausted_early_budget(tmp_path):
    ko = NOW + timedelta(minutes=50)
    write_forecast(tmp_path, 71, "A", "B", 1, 2, ko, NOW - timedelta(hours=2))
    write_forecast(tmp_path, 72, "C", "D", 3, 4, ko, NOW - timedelta(hours=2))
    write_market(tmp_path, 71, ko, NOW - timedelta(hours=3), odds_list(1.0, 0.9))
    write_market(tmp_path, 72, ko, NOW - timedelta(hours=3), odds_list(1.1, 0.8))
    ledger = tmp_path / v47.OUT_NAME / "requests" / f"{NOW.date().isoformat()}.json"
    ledger.parent.mkdir(parents=True)
    ledger.write_text(json.dumps({"requests": 150, "limit": 150}))
    calls = []

    def fake(key, endpoint, params, with_metadata=False, **_):
        calls.append(params)
        fid = params["fixture"]
        teams = {71: (1, 2), 72: (3, 4)}[fid]
        return {"data": _odds_payload([(fid, *teams)], ko), "metadata": {"fetched_at_utc": NOW.isoformat()}}

    report = v47.capture_odds(root=tmp_path, now=NOW, api_key="k", environ=OFF, request=fake)
    assert sorted(c["fixture"] for c in calls) == [71, 72]
    assert report["late_fixtures_priced"] == 2 and report["live_requests_used_today"] == 2


def test_late_refresh_covers_the_two_best_pairs(tmp_path):
    ko = NOW + timedelta(minutes=50)
    for fid, lh in ((81, 0.8), (82, 0.9), (83, 1.0), (84, 2.5)):
        write_forecast(tmp_path, fid, f"H{fid}", f"A{fid}", fid * 10, fid * 10 + 1, ko, NOW - timedelta(hours=2))
        write_market(tmp_path, fid, ko, NOW - timedelta(hours=3), odds_list(lh, 0.8))
    calls = []

    def fake(key, endpoint, params, with_metadata=False, **_):
        calls.append(params.get("fixture"))
        return {"data": [], "metadata": {"fetched_at_utc": NOW.isoformat()}}

    v47.capture_odds(root=tmp_path, now=NOW, api_key="k", environ=OFF, request=fake)
    refreshed = {c for c in calls if c}
    # exact-score best pair + runner-up's new leg, plus the result-mode pair (favourite 84)
    assert {81, 82, 84} <= refreshed and len(refreshed) <= 5


def test_postponed_leg_voids_the_set_and_stops_requests(tmp_path):
    _slate(tmp_path)
    rec = next(iter(v47.freeze(root=tmp_path, now=NOW)["days"].values()))["frozen"]
    later = NOW + timedelta(hours=6)
    calls = []
    first = rec["fixtures"][0]

    def fake(key, endpoint, params, with_metadata=False, **_):
        calls.append(params)
        data = []
        if endpoint == "/fixtures" and "ids" in params:
            for leg in rec["fixtures"]:
                status = "PST" if leg is first else "NS"
                data.append({"fixture": {"id": int(leg["fixture_id"]), "date": leg["kickoff_utc"],
                                         "status": {"short": status}},
                             "league": {"id": 39, "season": 2032, "name": "L"},
                             "teams": {"home": {"id": int(leg["home_team_id"]), "name": leg["home_team"]},
                                       "away": {"id": int(leg["away_team_id"]), "name": leg["away_team"]}},
                             "goals": {"home": None, "away": None},
                             "score": {"fulltime": {"home": None, "away": None}}})
        return {"data": data, "metadata": {"fetched_at_utc": later.isoformat()}}

    report = v47.capture_odds(root=tmp_path, now=later, api_key="k", environ=OFF, request=fake)
    assert report["void_legs"] == 1
    fid, kickoff = first["fixture_id"], first["kickoff_utc"]
    void = json.loads((tmp_path / v47.OUT_NAME / "void" / f"{fid}.json").read_text())
    recorded = v47.utc(void["recorded_at_utc"])
    assert world.is_void(tmp_path, fid, kickoff=kickoff, as_of=recorded)
    assert not world.is_void(tmp_path, fid, kickoff=kickoff, as_of=recorded - timedelta(seconds=1))
    assert not world.is_void(tmp_path, fid, kickoff=later, as_of=recorded)
    graded = v47.evaluate(root=tmp_path, now=later)
    assert graded["void_sets"] == 1 and graded["pending_sets"] == 0 and graded["verified_sets"] == 0
    before = len(calls)
    v47.capture_odds(root=tmp_path, now=later + timedelta(minutes=10), api_key="k", environ=OFF, request=fake)
    assert len(calls) == before  # neither leg is asked for again within the hour


# ------------------------------------------------------ V47-R result five double

import v47_result_five as result_five


def test_result_probabilities_and_five_cover_the_likeliest_pairs():
    probs = v47.grid_probs(poisson_grid(2.2, 0.6))
    r = result_five.result_probs(probs)
    assert abs(sum(r.values()) - 1) < 1e-12 and r["H"] > 0.6
    rows, cover = result_five.optimal_five(r, {"H": 0.7, "D": 0.2, "A": 0.1})
    assert len(rows) == 5 and rows[0]["result1"] == "H" and rows[0]["result2"] == "H"
    assert cover == sum(x["joint_probability"] for x in rows) and cover > 0.7


def test_result_set_freezes_strong_favourites_and_grades(tmp_path):
    ko1, ko2 = NOW + timedelta(minutes=15), NOW + timedelta(hours=2)
    write_forecast(tmp_path, 91, "Fav", "Weak", 1, 2, ko1, NOW - timedelta(hours=3), 2.6, 0.5)
    write_forecast(tmp_path, 92, "Big", "Small", 3, 4, ko2, NOW - timedelta(hours=3), 2.4, 0.6)
    write_forecast(tmp_path, 93, "Even", "Same", 5, 6, ko2, NOW - timedelta(hours=3), 1.2, 1.2)
    for fid, ko, (lh, la) in ((91, ko1, (2.6, 0.5)), (92, ko2, (2.4, 0.6)), (93, ko2, (1.2, 1.2))):
        write_market(tmp_path, fid, ko, NOW - timedelta(hours=2), odds_list(lh, la))
    preview = result_five.freeze(root=tmp_path, now=NOW - timedelta(minutes=30))
    assert next(iter(preview["days"].values()))["status"] == "preview"
    rec = next(iter(result_five.freeze(root=tmp_path, now=NOW)["days"].values()))["frozen"]
    assert {f["fixture_id"] for f in rec["fixtures"]} == {"91", "92"}
    assert ["H", "H"] in [[p["result1"], p["result2"]] for p in rec["five_doubles"]]
    assert result_five.freeze(root=tmp_path, now=NOW)["days"][rec["sydney_date"]]["status"] == "already_frozen"
    results = {}
    for leg, score in zip(rec["fixtures"], ((3, 1), (2, 0))):
        results[leg["fixture_id"]] = {
            "provider": "API-Football", "fixture_id": leg["fixture_id"], "home_team_id": leg["home_team_id"],
            "away_team_id": leg["away_team_id"], "kickoff_utc": leg["kickoff_utc"], "home_goals": score[0],
            "away_goals": score[1], "status": "FT", "score_basis": "regulation", "evidence_version": 2,
            "verified_at_utc": (NOW + timedelta(hours=5)).isoformat()}
    (tmp_path / "v10_prospective" / "verified_results.json").write_text(json.dumps(results))
    graded = result_five.evaluate(root=tmp_path, now=NOW + timedelta(hours=6))
    assert graded["verified_sets"] == 1 and graded["hits"] == 1
    assert graded["rows"][0]["actual_results"] == ["H", "H"]
    # The exact-score V47 set is independent and unchanged by the result mode.
    assert not (tmp_path / v47.OUT_NAME / "sets").exists()


def test_result_legs_are_settled_and_re_priced(tmp_path):
    ko = NOW + timedelta(minutes=50)
    for fid, lh in ((95, 2.6), (96, 2.5), (97, 1.0), (98, 1.1)):
        write_forecast(tmp_path, fid, f"H{fid}", f"A{fid}", fid * 10, fid * 10 + 1, ko, NOW - timedelta(hours=2), lh, 0.6)
        write_market(tmp_path, fid, ko, NOW - timedelta(hours=3), odds_list(lh, 0.6 if fid < 97 else 1.0))
    calls = []

    def fake(key, endpoint, params, with_metadata=False, **_):
        calls.append(params.get("fixture"))
        return {"data": [], "metadata": {"fetched_at_utc": NOW.isoformat()}}

    v47.capture_odds(root=tmp_path, now=NOW, api_key="k", environ=OFF, request=fake)
    assert {95, 96} <= {c for c in calls if c}  # the favourites' result pair is re-priced too


def test_result_play_flag_and_weekly_loss_tracking(tmp_path, monkeypatch):
    test_result_set_freezes_strong_favourites_and_grades(tmp_path)
    rec = json.loads(next((tmp_path / v47.OUT_NAME / result_five.SET_DIR).glob("*.json")).read_text())
    assert rec["play"] == (rec["estimated_coverage"] >= rec["play_threshold"])
    graded = result_five.evaluate(root=tmp_path, now=NOW + timedelta(hours=6))
    assert graded["weekly"] and graded["weekly"][0]["wins"] == 1 and graded["weekly"][0]["within_limit"]
    monkeypatch.setenv("V47R_MIN_COVERAGE", "0.999")
    assert result_five.play_threshold() == 0.999


def test_both_sets_lock_together_before_the_first_picked_match(tmp_path):
    # Exact-score pair starts first (NOW+15m); the result pair starts later (NOW+3h).
    ko1, ko2, ko3 = NOW + timedelta(minutes=15), NOW + timedelta(hours=3), NOW + timedelta(hours=3, minutes=30)
    write_forecast(tmp_path, 301, "Lo1", "Lo2", 1, 2, ko1, NOW - timedelta(hours=3), 0.6, 0.5)
    write_forecast(tmp_path, 302, "Lo3", "Lo4", 3, 4, ko1, NOW - timedelta(hours=3), 0.6, 0.6)
    write_forecast(tmp_path, 303, "Fav", "Weak", 5, 6, ko2, NOW - timedelta(hours=3), 2.8, 0.4)
    write_forecast(tmp_path, 304, "Big", "Small", 7, 8, ko3, NOW - timedelta(hours=3), 2.7, 0.4)
    for fid, ko, (lh, la) in ((301, ko1, (0.6, 0.5)), (302, ko1, (0.6, 0.6)),
                              (303, ko2, (2.8, 0.4)), (304, ko3, (2.7, 0.4))):
        write_market(tmp_path, fid, ko, NOW - timedelta(hours=2), odds_list(lh, la))
    day = v47.sydney_day(ko1)
    exact = v47.freeze(root=tmp_path, now=NOW)["days"][day]
    assert exact["status"] == "frozen"
    result = result_five.freeze(root=tmp_path, now=NOW)["days"][day]
    assert result["status"] == "frozen" and result["frozen"]["locked_by"] == "joint_daily_lock"
    assert v47.utc(result["frozen"]["predicted_at_utc"]) < ko1  # final before the first picked kickoff


def test_daily_pair_carries_optional_exact_scores_for_the_same_pair(tmp_path):
    test_result_set_freezes_strong_favourites_and_grades(tmp_path)
    rec = json.loads(next((tmp_path / v47.OUT_NAME / result_five.SET_DIR).glob("*.json")).read_text())
    exact = rec["exact_five_for_pair"]
    assert len(exact["five_doubles"]) == 5 and 0 < exact["coverage"] < 1
    graded = result_five.evaluate(root=tmp_path, now=NOW + timedelta(hours=6))
    assert graded["exact_on_pair"]["verified"] == 1  # finals 3-1 and 2-0 graded against the exact picks


def test_bookmaker_list_uses_its_newest_capture_only():
    ko = NOW + timedelta(hours=3)
    old = quotes(1, ko, NOW - timedelta(hours=6), odds_list(1.2, 1.0))
    newer_prices = dict(odds_list(1.2, 1.0))
    newer_prices.pop((0, 0))  # bookmaker withdrew 0-0 in its newest list
    new = quotes(1, ko, NOW - timedelta(hours=1), newer_prices)
    result = v47.market_distribution(old + new, cutoff=NOW, kickoff=ko)
    assert (0, 0) not in result["probs"]  # the stale 0-0 price is not mixed back in


def test_exact_score_pool_keeps_senior_league_games_only():
    pool = world.exact_score_pool
    assert pool({"competition": "Bulgaria · First League", "home_team": "Levski Sofia", "away_team": "CSKA Sofia"})
    assert pool({"competition": {"code": "PL", "name": "Premier League"}, "home_team": "Arsenal",
                 "away_team": "Brentford"})
    for comp, home, away in (("Spain · Copa del Rey", "Antequera", "Levante"),
                             ("Germany · DFB Pokal", "Eintracht Frankfurt", "Borussia Dortmund"),
                             ("Italy · Campionato Primavera - 2", "Renate U19", "Cremonese U19"),
                             ("World · Friendlies Women", "Germany W", "Peru W"),
                             ("Spain · Segunda División RFEF - Group 2", "Girona II", "Peña Sport"),
                             ("Netherlands · Eerste Divisie", "Helmond Sport", "Jong Utrecht"),
                             ("World · Friendlies Clubs", "A", "B")):
        assert not pool({"competition": comp, "home_team": home, "away_team": away}), comp


def test_exact_pairs_skip_cup_games_but_result_pairs_keep_them():
    import v47_result_five as r5
    ko = NOW + timedelta(hours=5)
    rows = []
    for fid, comp, lam in ((1, "Testland · Cup", (0.6, 0.5)), (2, "Testland · League", (1.0, 0.8)),
                           (3, "Testland · League", (1.1, 0.9))):
        fc = {"fixture_id": fid, "kickoff_utc": ko.isoformat(), "competition": comp,
              "home_team": f"H{fid}", "away_team": f"A{fid}", "home_team_id": 10 * fid,
              "away_team_id": 10 * fid + 1}
        probs = v47.grid_probs(poisson_grid(*lam))
        rows.append({"forecast": fc, "market": {"probs": probs}, "probs": probs, "result_basis": probs,
                     "exact_pool": world.exact_score_pool(fc)})
    exact = v47.rank_pairs(rows)
    assert [{p[1]["forecast"]["fixture_id"], p[2]["forecast"]["fixture_id"]} for p in exact] == [{2, 3}]
    result = r5.rank_pairs(rows)
    assert any(1 in {p[1]["forecast"]["fixture_id"], p[2]["forecast"]["fixture_id"]} for p in result)


def test_exact_scores_have_no_market_draw_lift_but_results_keep_it():
    market = v47.grid_probs(poisson_grid(1.2, 1.0))
    exact = v47.calibrated(None, market, market_draw_lift=v47.EXACT_MARKET_DRAW_LIFT)
    result = v47.calibrated(None, market)
    draws = lambda p: sum(x for (h, a), x in p.items() if h == a)
    assert v47.EXACT_MARKET_DRAW_LIFT == 1.0
    assert draws(result) > draws(exact)
    assert abs(draws(exact) - draws(v47.sharpen(market))) < 1e-12


def test_concentrated_markets_are_not_sharpened_for_exact_scores(tmp_path):
    tight = v47.grid_probs(poisson_grid(0.7, 0.5))   # top score well above 13%
    loose = v47.grid_probs(poisson_grid(1.8, 1.5))   # top score below 13%
    assert max(tight.values()) >= v47.EXACT_TEMPER_AT > max(loose.values())
    t = v47.exact_calibrated(None, tight, tmp_path)
    total = sum(tight.values())
    assert all(abs(t[k] - x / total) < 1e-12 for k, x in tight.items())
    close = lambda x, y: x.keys() == y.keys() and all(abs(x[k] - y[k]) < 1e-12 for k in x)
    assert close(v47.exact_calibrated(None, loose, tmp_path), v47.sharpen(loose))
    (tmp_path / v47.OUT_NAME).mkdir(parents=True)
    (tmp_path / v47.OUT_NAME / v47.EXACT_RULES).write_text('{"temper_off": true}')
    assert close(v47.exact_calibrated(None, tight, tmp_path), v47.sharpen(tight))


def write_other_markets(root, fid, observed, books=3, updated=None, over25=(1.9, 1.95)):
    folder = root / v47.OUT_NAME / "odds" / str(fid)
    folder.mkdir(parents=True, exist_ok=True)
    stamp = (updated or observed).isoformat()
    markets = {f"Book {b}": {"1x2": {"update_utc": stamp, "prices": {"Home": 2.1, "Draw": 3.3, "Away": 3.6}},
                             "over_under": {"update_utc": stamp, "prices": {"Over 2.5": over25[0], "Under 2.5": over25[1],
                                                                             "Over 3.5": 3.4, "Under 3.5": 1.3}},
                             "btts": {"update_utc": stamp, "prices": {"Yes": 1.85, "No": 1.95}}}
               for b in range(books)}
    (folder / "other.json").write_text(json.dumps({"observed_at_utc": observed.isoformat(),
                                                   "correct_score_market_quotes": [], "other_markets": markets}))


def test_other_market_consensus_needs_three_prelock_books_and_both_core_markets(tmp_path):
    ko = NOW + timedelta(hours=3)
    cut = ko - v47.DECISION_LEAD
    write_other_markets(tmp_path, 7, NOW - timedelta(hours=1))
    cons = v47.other_market_consensus(v47.load_other_markets(tmp_path, 7), cutoff=cut, kickoff=ko)
    assert set(cons) == set(v47.OTHER_MARKETS)
    assert abs(sum(cons["1x2"].values()) - 1) < 1e-12 and cons["1x2"]["home"] > cons["1x2"]["away"]
    assert abs(cons["over_2_5"]["yes"] - (1 / 1.9) / (1 / 1.9 + 1 / 1.95)) < 1e-12
    write_other_markets(tmp_path, 8, NOW - timedelta(hours=1), books=2)
    assert v47.other_market_consensus(v47.load_other_markets(tmp_path, 8), cutoff=cut, kickoff=ko) is None
    # Prices updated after the lock never count.
    write_other_markets(tmp_path, 9, NOW - timedelta(hours=1), updated=cut + timedelta(minutes=1))
    assert v47.other_market_consensus(v47.load_other_markets(tmp_path, 9), cutoff=cut, kickoff=ko) is None


def test_candidate_blends_other_markets_and_trial_can_switch_it_off(tmp_path):
    ko = NOW + timedelta(hours=3)
    fc = write_forecast(tmp_path, 41, "A", "B", 1, 2, ko, NOW - timedelta(hours=2))
    market_for(tmp_path, 41, ko, 1.3, 1.0)
    cut = ko - v47.DECISION_LEAD
    plain = v47.candidate(tmp_path, dict(fc), cut)
    assert plain["other_markets"] is False
    write_other_markets(tmp_path, 41, NOW - timedelta(hours=1), over25=(1.45, 2.8))  # market expects goals
    blended = v47.candidate(tmp_path, dict(fc), cut)
    assert blended["other_markets"] is True
    goals = lambda p: sum(x for (h, a), x in p.items() if h + a > 2.5)
    assert goals(blended["probs"]) > goals(plain["probs"])
    assert blended["result_basis"] == plain["result_basis"]  # Result Five Double unchanged
    import v47_archive as arc
    check = {"verdict": "switch_off"}
    assert arc.decide_trials(tmp_path, {"multi_market_check": check}, NOW) == {
        "temper_off": False, "multi_market_off": True}
    assert not v47.multi_market_on(tmp_path) and v47.exact_temper(tmp_path) == v47.EXACT_TEMPER_AT
    assert v47.candidate(tmp_path, dict(fc), cut)["probs"] == plain["probs"]
    assert arc.decide_trials(tmp_path, {"multi_market_check": check}, NOW)["multi_market_off"] is False


# ------------------------------------------------- V47-X exact-score double 70

import v47_exact70 as exact70


def test_exact70_lines_are_the_fewest_that_reach_the_target():
    a = v47.grid_probs(poisson_grid(0.9, 0.7))
    b = v47.grid_probs(poisson_grid(1.0, 0.6))
    lines, cov = exact70.lines_to_target(a, b, 0.70, 400)
    assert cov >= 0.70 and cov - lines[-1]["joint_probability"] < 0.70  # one fewer line misses
    probs = [p["joint_probability"] for p in lines]
    assert probs == sorted(probs, reverse=True)
    assert exact70.lines_to_target(a, b, 0.70, 10) == (None, pytest.approx(sum(probs[:10])))
    groups = exact70.grouped(lines)
    assert sum(len(g["scores2"]) for g in groups) == len(lines)


def test_exact70_prefers_the_pair_needing_fewest_lines_and_grades(tmp_path):
    ko1, ko2 = NOW + timedelta(minutes=15), NOW + timedelta(hours=2)
    lam = {401: (0.7, 0.5), 402: (0.8, 0.5), 403: (1.8, 1.6), 404: (1.9, 1.7)}
    for fid, (lh, la) in lam.items():
        ko = ko1 if fid == 401 else ko2
        write_forecast(tmp_path, fid, f"H{fid}", f"A{fid}", fid * 10, fid * 10 + 1, ko, NOW - timedelta(hours=3), lh, la)
        write_market(tmp_path, fid, ko, NOW - timedelta(hours=2), odds_list(lh, la))
    preview = exact70.freeze(root=tmp_path, now=NOW - timedelta(minutes=30))
    day = next(iter(preview["days"]))
    assert preview["days"][day]["status"] == "preview"
    rec = exact70.freeze(root=tmp_path, now=NOW)["days"][day]["frozen"]
    assert {f["fixture_id"] for f in rec["fixtures"]} == {"401", "402"}  # low-scoring pair needs fewest lines
    assert rec["estimated_coverage"] >= 0.70 and rec["line_count"] == len(rec["lines"]) <= exact70.DEFAULT_MAX_LINES
    assert exact70.freeze(root=tmp_path, now=NOW)["days"][day]["status"] == "already_frozen"
    first = rec["lines"][0]
    results = {}
    for leg, score in zip(rec["fixtures"], (first["score1"], first["score2"])):
        h, a = map(int, score.split("-"))
        results[leg["fixture_id"]] = {
            "provider": "API-Football", "fixture_id": leg["fixture_id"], "home_team_id": leg["home_team_id"],
            "away_team_id": leg["away_team_id"], "kickoff_utc": leg["kickoff_utc"], "home_goals": h,
            "away_goals": a, "status": "FT", "score_basis": "regulation", "evidence_version": 2,
            "verified_at_utc": (NOW + timedelta(hours=5)).isoformat()}
    (tmp_path / "v10_prospective" / "verified_results.json").write_text(json.dumps(results))
    graded = exact70.evaluate(root=tmp_path, now=NOW + timedelta(hours=6))
    assert graded["verified_sets"] == 1 and graded["hits"] == 1 and graded["weekly"][0]["within_limit"]


def test_exact70_miss_is_known_after_the_first_leg(tmp_path):
    test_exact70_prefers_the_pair_needing_fewest_lines_and_grades(tmp_path)
    path = next((tmp_path / v47.OUT_NAME / exact70.SET_DIR).glob("*.json"))
    rec = json.loads(path.read_text())
    leg = rec["fixtures"][0]
    results = {leg["fixture_id"]: {
        "provider": "API-Football", "fixture_id": leg["fixture_id"], "home_team_id": leg["home_team_id"],
        "away_team_id": leg["away_team_id"], "kickoff_utc": leg["kickoff_utc"], "home_goals": 7,
        "away_goals": 6, "status": "FT", "score_basis": "regulation", "evidence_version": 2,
        "verified_at_utc": (NOW + timedelta(hours=5)).isoformat()}}
    (tmp_path / "v10_prospective" / "verified_results.json").write_text(json.dumps(results))
    graded = exact70.evaluate(root=tmp_path, now=NOW + timedelta(hours=6))
    assert graded["rows"][0]["hit"] is False


def test_all_three_sets_lock_together_before_the_first_picked_match(tmp_path):
    ko1, ko2, ko3 = NOW + timedelta(minutes=15), NOW + timedelta(hours=3), NOW + timedelta(hours=3, minutes=30)
    write_forecast(tmp_path, 501, "Lo1", "Lo2", 1, 2, ko1, NOW - timedelta(hours=3), 0.6, 0.5)
    write_forecast(tmp_path, 502, "Lo3", "Lo4", 3, 4, ko1, NOW - timedelta(hours=3), 0.6, 0.6)
    write_forecast(tmp_path, 503, "Fav", "Weak", 5, 6, ko2, NOW - timedelta(hours=3), 2.8, 0.4)
    write_forecast(tmp_path, 504, "Big", "Small", 7, 8, ko3, NOW - timedelta(hours=3), 2.7, 0.4)
    for fid, ko, (lh, la) in ((501, ko1, (0.6, 0.5)), (502, ko1, (0.6, 0.6)),
                              (503, ko2, (2.8, 0.4)), (504, ko3, (2.7, 0.4))):
        write_market(tmp_path, fid, ko, NOW - timedelta(hours=2), odds_list(lh, la))
    day = v47.sydney_day(ko1)
    # The result pair starts 3 hours later, so on its own it only previews.
    assert result_five.freeze(root=tmp_path, now=NOW)["days"][day]["status"] == "preview"
    x = exact70.freeze(root=tmp_path, now=NOW)["days"][day]
    assert x["status"] == "frozen" and x["frozen"]["locked_by"] == "own_first_kickoff"
    assert v47.utc(x["frozen"]["predicted_at_utc"]) < ko1
    r = result_five.freeze(root=tmp_path, now=NOW)["days"][day]
    assert r["status"] == "frozen" and r["frozen"]["locked_by"] == "joint_daily_lock"
    assert v47.freeze(root=tmp_path, now=NOW)["days"][day]["status"] == "frozen"
