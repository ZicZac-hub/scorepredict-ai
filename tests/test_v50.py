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


def write_research(root, day, fixtures, written=None):
    path = root / v47.OUT_NAME / v50.ANALYST_DIR / f"{day}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"sydney_date": day, "written_at_utc": (written or NOW - timedelta(hours=1)).isoformat(),
                                "author": "test", "method": "test", "fixtures": fixtures}))


def test_adjusted_is_v49_without_research_and_moves_goals_with_it():
    import v49_dc_challenger as v49
    from test_v47_pro_five import poisson_grid
    raw = v47.grid_probs(poisson_grid(1.6, 1.2))
    assert v50.adjusted(raw) == v49.smooth(raw)
    goals = lambda p, side: sum(k[side] * q for k, q in p.items())
    fewer = v50.adjusted(raw, 0.9, 1.0)
    assert goals(fewer, 0) < goals(v50.adjusted(raw), 0) and sum(fewer.values()) == pytest.approx(1.0)
    assert goals(fewer, 1) == pytest.approx(goals(v50.adjusted(raw), 1), abs=0.02)


def test_cl_pro_uses_only_champions_league_games_and_locks_the_research(tmp_path):
    ko1, ko2 = NOW + timedelta(minutes=15), NOW + timedelta(hours=2)
    slate(tmp_path, {551: (0.5, 0.4, ko1, "PPL"), 552: (0.6, 0.4, ko2, "PPL"),   # most concentrated, not CL
                     553: (1.3, 1.1, ko1, "CL"), 554: (1.6, 1.2, ko2, "CL"), 555: (1.4, 1.3, ko2, "CL")})
    day = v47.sydney_day(ko1)
    write_research(tmp_path, day, {"553": {"home_attack": 0.9, "away_attack": 1.0, "notes": ["striker out"],
                                           "sources": ["https://example.org"]}})
    rec = v50.freeze(root=tmp_path, now=NOW)["cl_pro"]["days"][day]["frozen"]
    assert {f["fixture_id"] for f in rec["fixtures"]} <= {"553", "554", "555"}
    assert rec["research"]["file_sha256"] and len(rec["all_games"]) == 3
    research = {g["fixture_id"]: g for g in rec["all_games"]}
    assert research["553"]["home_attack"] == 0.9 and research["553"]["notes"] == ["striker out"]
    assert research["554"]["home_attack"] == 1.0 and research["554"]["notes"] == []
    assert rec["ten"]["lines"][:5] == rec["five"]["lines"]
    assert all("cl_pro_prediction" in f for f in rec["fixtures"])
    assert v50.freeze(root=tmp_path, now=NOW)["cl_pro"]["days"][day]["status"] == "already_frozen"


def test_research_written_after_the_lock_or_out_of_band_is_ignored(tmp_path):
    ko = NOW + timedelta(hours=3)
    slate(tmp_path, {561: (1.3, 1.1, ko, "CL"), 562: (1.2, 1.0, ko, "CL")})
    day = v47.sydney_day(ko)
    write_research(tmp_path, day, {"561": {"home_attack": 0.9, "away_attack": 1.0}}, written=NOW + timedelta(minutes=5))
    assert v50.analyst(tmp_path, day, NOW) is None
    write_research(tmp_path, day, {"561": {"home_attack": 0.5, "away_attack": 1.0}})
    assert v50.analyst(tmp_path, day, NOW) is None
    write_research(tmp_path, day, {"561": {"home_attack": 0.9, "away_attack": 1.0}})
    assert v50.analyst(tmp_path, day, NOW)["fixtures"]["561"]["home_attack"] == 0.9
    scan = v50.freeze(root=tmp_path, now=NOW)["cl_pro"]["days"][day]
    assert scan["status"] == "preview" and scan["research_file"] is True


def test_cl_pro_is_graded(tmp_path):
    ko1, ko2 = NOW + timedelta(minutes=15), NOW + timedelta(hours=2)
    slate(tmp_path, {571: (1.3, 1.1, ko1, "CL"), 572: (1.4, 1.2, ko2, "CL")})
    day = v47.sydney_day(ko1)
    rec = v50.freeze(root=tmp_path, now=NOW)["cl_pro"]["days"][day]["frozen"]
    top = rec["five"]["lines"][0]
    write_finals(tmp_path, list(zip(rec["fixtures"], (top["score1"], top["score2"]))))
    graded = v50.evaluate(root=tmp_path, now=NOW + timedelta(hours=6))["cl_pro"]
    assert graded["five"]["hits"] == graded["ten"]["hits"] == 1 and graded["rows"][0]["status"] == "verified"


def test_v49_approves_the_researched_pick_or_replaces_it(tmp_path, monkeypatch):
    ko1, ko2 = NOW + timedelta(minutes=15), NOW + timedelta(hours=2)
    slate(tmp_path, {581: (1.3, 1.1, ko1, "CL"), 582: (1.6, 1.2, ko2, "CL"), 583: (1.4, 1.3, ko2, "CL")})
    day = v47.sydney_day(ko1)
    write_research(tmp_path, day, {"581": {"home_attack": 0.97, "away_attack": 1.0}})
    scan = v50.freeze(root=tmp_path, now=NOW, publish=False)["cl_pro"]["days"][day]
    approval = scan["preview"]["v49_approval"]
    assert approval["approved_by"] == "V49" and approval["decision"] == "research_pick_approved"
    assert approval["checks"]["lines_in_v49_top_ten"] == 5 and approval["checks"]["pair_rank_for_v49"] <= 3
    # A pick V49 does not approve is replaced by V49's own pick.
    monkeypatch.setattr(v50, "APPROVAL_TOP_PAIRS", 0)
    rec = v50.freeze(root=tmp_path, now=NOW)["cl_pro"]["days"][day]["frozen"]
    assert rec["v49_approval"]["decision"] == "v49_pick_used"
    own = v50.rank_pairs([r for r in v47.candidate_rows(tmp_path, NOW) if v50.is_cl(r)], v50.is_cl)[0]
    assert [(x["score1"], x["score2"]) for x in rec["five"]["lines"]] == \
        [(x["score1"], x["score2"]) for x in own[3][:5]]
    assert "dossier" in rec and rec["dossier_weight"] == 0.0


def test_cl_pro_pair_feeds_the_api_dossier(tmp_path):
    ko = NOW + timedelta(hours=3)
    slate(tmp_path, {591: (1.3, 1.1, ko, "CL"), 592: (1.2, 1.0, ko, "CL"), 593: (0.5, 0.4, ko, "PPL")})
    day = v47.sydney_day(ko)
    rows = v47.candidate_rows(tmp_path, NOW)
    pairs = v50.cl_pro_pair(tmp_path, rows, day, NOW)
    assert len(pairs) == 1 and {f["fixture_id"] for f in pairs[0]} == {"591", "592"}


def test_official_pick_uses_researched_big_games_from_the_registration_day(tmp_path, monkeypatch):
    import v48_daily_pair as v48
    monkeypatch.setattr(v50, "BIG_OFFICIAL_FROM_DAY", "2000-01-01")
    ko1, ko2 = NOW + timedelta(minutes=15), NOW + timedelta(hours=2)
    slate(tmp_path, {601: (0.5, 0.4, ko1, "PPL"), 602: (0.6, 0.4, ko2, "PPL"),   # most concentrated, not big
                     603: (1.3, 1.1, ko1, "CL"), 604: (1.4, 1.2, ko2, "EL")})
    day = v47.sydney_day(ko1)
    write_research(tmp_path, day, {"603": {"home_attack": 0.95, "away_attack": 1.0, "notes": ["striker out"]}})
    rec = v48.freeze(root=tmp_path, now=NOW)["days"][day]["frozen"]
    assert {f["fixture_id"] for f in rec["fixtures"]} == {"603", "604"}
    policy = rec["policy"]
    assert policy["name"] == "big_games_researched" and policy["v49_approval"]["approved_by"] == "V49"
    assert policy["research"]["file_sha256"] and policy["big_candidates"]
    research = {f["fixture_id"]: f["research"] for f in rec["fixtures"]}
    goals = research["603"]["expected_goals"]
    assert goals["researched"][0] == pytest.approx(goals["market"][0] * 0.95, abs=0.002)
    assert research["603"]["notes"] == ["striker out"]
    assert rec["ten"]["lines"][:5] == rec["five"]["lines"]
    v48._validate_record(rec, day)  # still a valid official record


def test_official_pick_falls_back_to_all_leagues_without_big_games(tmp_path, monkeypatch):
    import v48_daily_pair as v48
    monkeypatch.setattr(v50, "BIG_OFFICIAL_FROM_DAY", "2000-01-01")
    ko1, ko2 = NOW + timedelta(minutes=15), NOW + timedelta(hours=2)
    slate(tmp_path, {611: (0.5, 0.4, ko1, "PPL"), 612: (0.6, 0.4, ko2, "PPL")})
    day = v47.sydney_day(ko1)
    rec = v48.freeze(root=tmp_path, now=NOW)["days"][day]["frozen"]
    assert rec["policy"]["name"] == "fallback_all_leagues_v49"
    assert {f["fixture_id"] for f in rec["fixtures"]} == {"611", "612"}


def test_official_pick_is_unchanged_before_the_registration_day(tmp_path):
    import v48_daily_pair as v48
    ko1, ko2 = NOW + timedelta(minutes=15), NOW + timedelta(hours=2)
    slate(tmp_path, {621: (0.5, 0.4, ko1, "PPL"), 622: (0.6, 0.4, ko2, "PPL"),
                     623: (1.3, 1.1, ko1, "CL"), 624: (1.4, 1.2, ko2, "EL")})
    day = v47.sydney_day(ko1)
    rec = v48.freeze(root=tmp_path, now=NOW)["days"][day]["frozen"]
    assert "policy" not in rec and {f["fixture_id"] for f in rec["fixtures"]} == {"621", "622"}


def test_scoring_profile_reads_the_api_dossier(tmp_path):
    folder = tmp_path / v47.OUT_NAME / "dossier" / "631"
    folder.mkdir(parents=True)
    games = [{"venue": "H", "home_goals": 2, "away_goals": 1, "result": "W", "score": "2-1"},
             {"venue": "A", "home_goals": 0, "away_goals": 0, "result": "D", "score": "0-0"},
             {"venue": "H", "home_goals": 1, "away_goals": 3, "result": "L", "score": "1-3"}]
    (folder / "x.json").write_text(json.dumps({"observed_at_utc": (NOW - timedelta(hours=1)).isoformat(),
                                               "teams": {"home": {"games": games}, "away": {"games": games}},
                                               "head_to_head": [{"home": "A", "away": "B", "home_goals": 1,
                                                                 "away_goals": 1}], "injuries": []}))
    prof = v50.scoring_profile(tmp_path, "631", NOW)
    assert prof["home_team_at_home"] == {"games": 2, "scored_per_game": 1.5, "conceded_per_game": 2.0,
                                         "record": "WL", "scores": ["2-1", "1-3"]}
    assert prof["away_team_away"]["games"] == 1 and prof["head_to_head"][0]["score"] == "1-1"
    assert v50.scoring_profile(tmp_path, "631", NOW - timedelta(hours=2)) is None  # nothing seen yet
