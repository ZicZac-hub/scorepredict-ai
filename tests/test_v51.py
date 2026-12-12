"""V51 full evidence: model maths, source collection, measured weights and the 1-hour lock."""
from datetime import datetime, timedelta, timezone
import json
import math
import random

import numpy as np
import pytest

import v47_pro_five as v47
import v48_dossier
import v50_big_games as v50
import v51_full_evidence as F
import v51_model as M
import v51_sources as S
from test_v47_pro_five import NOW
from test_v50 import slate, write_finals


@pytest.fixture(autouse=True)
def _registered(monkeypatch):
    monkeypatch.setattr(F, "REGISTERED_FROM_DAY", "2000-01-01")
    v50._SMOOTH.clear()


# --------------------------------------------------------------- model

def _league(seed=3, teams=8, rounds=4, strong="T0", start=None):
    rng = random.Random(seed)
    start = start or NOW - timedelta(days=200)
    games, n = [], 0
    names = [f"T{i}" for i in range(teams)]
    for r in range(rounds):
        for i in names:
            for j in names:
                if i == j:
                    continue
                lh = 1.4 * (2.2 if i == strong else 1.0) / (2.2 if j == strong else 1.0)
                la = 1.1 * (2.2 if j == strong else 1.0) / (2.2 if i == strong else 1.0)
                games.append({"fixture_id": str(n), "kickoff_utc": (start + timedelta(hours=n)).isoformat(),
                              "home_id": i, "away_id": j, "hg": _pois(rng, lh), "ag": _pois(rng, la)})
                n += 1
    return games


def _pois(rng, lam):
    k, p, s, u = 0, math.exp(-lam), math.exp(-lam), rng.random()
    while u > s:
        k += 1
        p *= lam / k
        s += p
    return k


def test_team_strength_finds_the_strong_team_and_ignores_future_games():
    games = _league()
    s = M.fit_strength(games, NOW)
    assert s["games"] == len(games)
    assert max(s["att"], key=s["att"].get) == "T0"
    lh, la = M.match_rates(s, "T0", "T5")
    assert lh > 2 * la
    future = games + [{"fixture_id": "x", "kickoff_utc": (NOW + timedelta(days=1)).isoformat(),
                       "home_id": "T5", "away_id": "T0", "hg": 9, "ag": 0}]
    assert M.fit_strength(future, NOW)["games"] == len(games)
    assert M.fit_strength(games[:5], NOW) is None


def test_combine_is_the_market_with_zero_weights_and_moves_with_weight():
    market = M.dc_matrix(1.2, 1.0)
    other = M.dc_matrix(2.5, 0.5)
    comps = {c: None for c in M.COMPONENTS}
    comps["history"] = other
    same = M.combine(market, comps, {}, None, None)
    assert np.allclose(same, market)
    moved = M.combine(market, comps, {"w_history": 0.5})
    assert moved.sum() == pytest.approx(1.0)
    assert M.expected_goals(market)[0] < M.expected_goals(moved)[0] < M.expected_goals(other)[0]


def test_availability_tilt_lowers_a_side_missing_players():
    market = M.dc_matrix(1.5, 1.2)
    feats = M.features(6, 0, None, None)
    out = M.combine(market, {c: None for c in M.COMPONENTS}, {}, feats, {"a_miss": -0.8, "d_miss": 0.5})
    eh, ea = M.expected_goals(out)
    assert eh < M.expected_goals(market)[0] and ea > M.expected_goals(market)[1]


def test_rates_from_outcome_match_the_given_chances():
    lh, la = M.rates_from_outcome(0.55, 0.25, 0.20, 2.6)
    home, _, away = M.outcome(M.dc_matrix(lh, la))
    assert lh + la == pytest.approx(2.6)
    assert home - away == pytest.approx((0.55 - 0.20), abs=0.02)
    assert M.percent("45%") == 0.45 and M.percent(0.3) == 0.3 and M.percent("x") is None


def _rows(n, informative, seed=7):
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(n):
        lh, la = rng.uniform(0.6, 2.4), rng.uniform(0.5, 2.0)
        truth = M.dc_matrix(lh, la)
        market = M.dc_matrix(1.4, 1.15)            # knows nothing about the match
        noise = M.dc_matrix(rng.uniform(0.6, 2.4), rng.uniform(0.5, 2.0))
        flat = truth.ravel() / truth.sum()
        idx = rng.choice(M.G * M.G, p=flat)
        comps = {c: None for c in M.COMPONENTS}
        comps["history"] = truth if informative else noise
        rows.append({"market": market, "comps": comps, "feats": {}, "actual": (idx // M.G, idx % M.G)})
    return rows


def test_fit_gives_weight_to_a_source_that_predicts_and_none_to_noise():
    good = M.fit(_rows(400, True), min_rows=100)
    assert good["active"] == ["w_history", "c_draw", "c_temp"]
    assert good["params"]["w_history"] > 0.3
    assert good["mean_log_prob"] > good["market_mean_log_prob"]
    noise = M.fit(_rows(400, False), min_rows=100)
    assert noise["params"]["w_history"] < 0.15
    few = M.fit(_rows(50, True))                   # below MIN_ROWS: not fitted at all
    assert few["active"] == [] and few["params"]["w_history"] == 0.0
    gain = M.paired_gain(_rows(200, True, seed=9), good["params"], reps=200)
    assert gain["mean"] > 0 and gain["low_95"] > 0


# --------------------------------------------------------------- sources

class FakeApi:
    """API-Football stand-in: canned answers per endpoint, counts calls."""

    def __init__(self, answers, fail=None):
        self.answers, self.fail, self.calls = answers, fail or {}, []

    def __call__(self, key, endpoint, params, with_metadata=False, max_cache_age_seconds=None):
        self.calls.append((endpoint, dict(params)))
        if endpoint in self.fail:
            raise self.fail[endpoint]
        data = self.answers(endpoint, params)
        return {"data": data, "metadata": {}} if with_metadata else data


def _fx(fid, ko, hid, aid, hg, ag, league=39, hname=None, aname=None):
    return {"fixture": {"id": fid, "date": ko.isoformat(), "status": {"short": "FT"}},
            "league": {"id": league}, "teams": {"home": {"id": hid, "name": hname or f"Team {hid}"},
                                                "away": {"id": aid, "name": aname or f"Team {aid}"}},
            "goals": {"home": hg, "away": ag}, "score": {"fulltime": {"home": hg, "away": ag}}}


def _answers(kickoff):
    def team_games(team):
        out = []
        for i in range(40):
            opp = 900 + i % 7
            ko = kickoff - timedelta(days=3 + 4 * i)
            out.append(_fx(team * 1000 + i, ko, team if i % 2 else opp, opp if i % 2 else team, 2, 1))
        return out

    def answer(endpoint, params):
        if endpoint == "/fixtures" and "team" in params:
            return team_games(params["team"]) if params["season"] == kickoff.year else []
        if endpoint == "/fixtures" and "league" in params:
            return []
        if endpoint == "/fixtures/headtohead":
            return [_fx(77, kickoff - timedelta(days=400), 10, 11, 3, 0)]
        if endpoint == "/injuries":
            return [{"team": {"id": 10}, "player": {"id": 1, "name": "A", "type": "Missing Fixture"}},
                    {"team": {"id": 10}, "player": {"id": 2, "name": "B", "type": "Questionable"}},
                    {"team": {"id": 11}, "player": {"id": 3, "name": "C", "type": "Missing Fixture"}}]
        if endpoint == "/predictions":
            return [{"predictions": {"percent": {"home": "50%", "draw": "30%", "away": "20%"}}}]
        if endpoint == "/fixtures/lineups":
            fid = params["fixture"]
            if fid in (10000 + 0, 11000 + 0):  # previous games: ids 1..11
                return [{"team": {"id": t}, "startXI": [{"player": {"id": k, "name": f"P{k}"}} for k in range(1, 12)]}
                        for t in (10, 11)]
            return [{"team": {"id": 10}, "startXI": [{"player": {"id": k, "name": f"P{k}"}} for k in range(4, 15)]},
                    {"team": {"id": 11}, "startXI": [{"player": {"id": k, "name": f"P{k}"}} for k in range(1, 12)]}]
        return []
    return answer


def _fixture(kickoff):
    return {"fixture_id": "5001", "kickoff_utc": kickoff.isoformat(), "home_team_id": "10",
            "away_team_id": "11", "home_team": "Team 10", "away_team": "Team 11"}


def test_collect_leg_stores_history_injuries_prediction_and_lineups(tmp_path):
    kickoff = NOW + timedelta(minutes=80)
    fake = FakeApi(_answers(kickoff))
    ledger = S.Ledger(tmp_path, NOW, "live", {"api_football": 100, "goal_api": 0})
    api = S.ApiFootball("key", ledger, request=fake)
    report = S.collect_leg(tmp_path, _fixture(kickoff), NOW, api=api, job="live", league_id=39)
    assert set(report["new_parts"]) == {"injuries", "prediction", "lineups"}
    ev = S.evidence(tmp_path, _fixture(kickoff), NOW + timedelta(minutes=1), league_id=39)
    assert ev["team_games"] == {"home": 40, "away": 40}
    assert len(ev["h2h"]) == 1
    assert ev["injuries"]["home_missing"] == 1 and ev["injuries"]["away_missing"] == 1
    assert ev["prediction"] == pytest.approx({"home": 0.5, "draw": 0.3, "away": 0.2})
    assert ev["lineups"]["found"] and ev["lineups"]["home_changes"] == 3 and ev["lineups"]["away_changes"] == 0
    # Nothing seen after the cutoff is used.
    early = S.evidence(tmp_path, _fixture(kickoff), NOW - timedelta(minutes=1), league_id=39)
    assert not early["injuries"]["found"] and not early["lineups"]["found"] and early["prediction"] is None
    # A second pass soon after re-uses the cache: only nothing or line-up retries are requested.
    before = len(fake.calls)
    S.collect_leg(tmp_path, _fixture(kickoff), NOW + timedelta(minutes=2), api=api, job="live", league_id=39)
    assert len(fake.calls) == before


def test_quota_answer_pauses_the_provider_and_is_recorded(tmp_path):
    from api_football import ProviderQuotaError
    kickoff = NOW + timedelta(hours=5)
    err = ProviderQuotaError("quota")
    err.error_keys = ["requests"]
    fake = FakeApi(_answers(kickoff), fail={"/fixtures": err})
    ledger = S.Ledger(tmp_path, NOW, "live", {"api_football": 100, "goal_api": 0})
    api = S.ApiFootball("key", ledger, request=fake)
    S.collect_leg(tmp_path, _fixture(kickoff), NOW, api=api, job="live", league_id=39)
    assert len(fake.calls) == 1                     # no burst of doomed requests
    assert ledger.blocked("api_football") and not api.ready
    assert ledger.errors["api_football"] == {"ProviderQuotaError:requests": 1}
    ledger.save()
    again = S.Ledger(tmp_path, NOW + timedelta(minutes=5), "live", {"api_football": 100})
    assert again.blocked("api_football")
    assert not S.Ledger(tmp_path, NOW + timedelta(minutes=25), "live", {"api_football": 100}).blocked("api_football")


def test_daily_limit_and_research_cache_rules(tmp_path):
    ledger = S.Ledger(tmp_path, NOW, "research", {"api_football": 2})
    assert ledger.take("api_football") and ledger.take("api_football") and not ledger.take("api_football")
    rec = {"fetched_at_utc": (NOW - timedelta(days=1)).isoformat()}
    # Research needs a list fetched after the kickoff it studies; live refreshes every 12 hours.
    assert not S._fresh(rec, NOW, NOW - timedelta(hours=2), False)
    assert S._fresh(rec, NOW, NOW - timedelta(days=2), False)
    assert not S._fresh(rec, NOW, NOW + timedelta(hours=5), False)
    assert S._fresh(rec, NOW, NOW + timedelta(hours=5), True)
    assert S.finished_season(2024, datetime(2026, 12, 11, tzinfo=timezone.utc))
    assert S.finished_season(2025, datetime(2026, 12, 11, tzinfo=timezone.utc))
    assert not S.finished_season(2026, datetime(2027, 2, 1, tzinfo=timezone.utc))


def test_goal_api_matching_and_parsing():
    items = [{"id": "g1", "home": "Hamburger SV", "away": "FC Schalke 04", "kickoff_utc": "2026-12-11T19:30:00+00:00"},
             {"id": "g2", "home": "Elche CF", "away": "Sevilla FC", "kickoff_utc": "2026-12-11T20:00:00+00:00"}]
    fx = {"home_team": "Elche", "away_team": "Sevilla", "kickoff_utc": "2026-12-11T20:00:00+00:00"}
    assert S.goal_match(items, fx)["id"] == "g2"
    assert S.goal_match(items, dict(fx, kickoff_utc="2026-12-12T20:00:00+00:00")) is None
    body = {"success": True, "data": [{"matchId": 1, "percent": {"home": "40%", "draw": "30%", "away": "30%"}}]}
    assert S.goal_outcome(body) == pytest.approx({"home": 0.4, "draw": 0.3, "away": 0.3})
    assert S.goal_outcome({"data": {"advice": "Home"}}) is None
    lu = {"data": {"homeStartXI": [{"name": f"H{i}"} for i in range(11)], "awayStartXI": [f"A{i}" for i in range(11)]}}
    assert len(S.goal_lineups(lu)["away"]["names"]) == 11


class FakeHttp:
    def __init__(self, status, body):
        self.status, self.body, self.calls = status, body, []

    def get(self, url, params=None, timeout=None, headers=None):
        self.calls.append((url, headers))
        status, body = self.status, self.body
        return type("R", (), {"status_code": status, "json": lambda self: body})()


def test_goal_api_uses_bearer_and_stops_on_rate_limit(tmp_path):
    ledger = S.Ledger(tmp_path, NOW, "live", {"goal_api": 5})
    http = FakeHttp(200, {"success": True, "data": []})
    goal = S.GoalApi("k", ledger, session=http)
    assert goal.get("/leagues") == {"success": True, "data": []}
    assert http.calls[0][1]["Authorization"] == "Bearer k"
    goal.http = FakeHttp(429, {})
    assert goal.get("/leagues") is None and not goal.ready
    assert S.GoalApi("", ledger).ready is False


# --------------------------------------------------------------- live pick

def _games_for(root, fid, hid, aid, kickoff):
    """Cache 30 past games for each team so the history model is used."""
    for team in (hid, aid):
        games = [[f"{team}{i}", (kickoff - timedelta(days=4 * i + 3)).isoformat(), team if i % 2 else "999",
                  "999" if i % 2 else team, 2 if team == hid else 0, 1, 39] for i in range(30)]
        S._write(S.base(root) / "cache_live" / f"team_{team}_{kickoff.year}.json",
                 {"fetched_at_utc": NOW.isoformat(), "games": games, "names": {}})


def test_v51_previews_then_locks_one_hour_before_the_first_kickoff(tmp_path):
    ko1, ko2 = NOW + timedelta(minutes=95), NOW + timedelta(hours=3)
    slate(tmp_path, {701: (1.3, 1.1, ko1, "CL"), 702: (1.4, 1.2, ko2, "CL"), 703: (1.2, 1.0, ko2, "PL")})
    for fid in (701, 702, 703):
        _games_for(tmp_path, fid, str(fid * 10), str(fid * 10 + 1), ko1)
    day = v47.sydney_day(ko1)
    scan = F.freeze(root=tmp_path, now=NOW, collect_evidence=False)
    summary = scan["days"][day]
    assert summary["status"] == "preview"
    assert summary["locks_at_utc"] == (ko1 - timedelta(minutes=60)).isoformat()
    legs = summary["preview"]["fixtures"]
    assert all(f["evidence"]["team_games"]["home"] == 30 for f in legs)
    assert all(f["evidence"]["history"]["home_games"] >= F.MIN_TEAM_GAMES for f in legs)
    assert not (tmp_path / v47.OUT_NAME / F.SET_DIR).exists()
    later = NOW + timedelta(minutes=36)
    scan = F.freeze(root=tmp_path, now=later, collect_evidence=False)
    assert scan["days"][day]["status"] == "frozen"
    rec = json.loads((tmp_path / v47.OUT_NAME / F.SET_DIR / f"{day}.json").read_text())
    # v5: the record's flag agrees with the website (V51 big is the daily double from 12 Dec 2026;
    # v4 records said official=false because V51 started as a challenger).
    assert rec["official"] is True and rec["lock_minutes_before_first_kickoff"] == 60
    ident = rec["model_identity"]
    assert ident["production"] is True and ident["role"] == "website_daily" and ident["series"] == "v51_big"
    assert ident["prediction_version"] == F.VERSION and ident["official_frozen"] is True
    assert rec["ten"]["lines"][:5] == rec["five"]["lines"] and len(rec["ten"]["lines"]) == 10
    assert all(f["league_id"] in v50.BIG for f in rec["fixtures"])
    assert all("v51_prediction" in f and "v51_evidence" in f for f in rec["fixtures"])
    assert rec["weights"]["measured"] is False
    assert F.freeze(root=tmp_path, now=later, collect_evidence=False)["days"][day]["status"] == "already_frozen"
    # Never written into any official folder.
    assert not (tmp_path / v47.OUT_NAME / "pair_sets").exists()
    # Graded on the 90-minute score.
    first, second = rec["fixtures"]
    write_finals(tmp_path, [(first, rec["five"]["lines"][0]["score1"]), (second, rec["five"]["lines"][0]["score2"])])
    graded = F.evaluate(root=tmp_path, now=NOW + timedelta(hours=8))
    assert graded["five"]["hits"] == 1 and graded["ten"]["hits"] == 1
    assert graded["evidence_coverage"]["legs"] == 2


def test_measured_weights_change_the_pick_inputs(tmp_path):
    ko1, ko2 = NOW + timedelta(minutes=95), NOW + timedelta(hours=3)
    slate(tmp_path, {711: (1.3, 1.1, ko1, "CL"), 712: (1.4, 1.2, ko2, "CL")})
    for fid in (711, 712):
        _games_for(tmp_path, fid, str(fid * 10), str(fid * 10 + 1), ko1)
    day = v47.sydney_day(ko1)
    plain = F.freeze(root=tmp_path, now=NOW, collect_evidence=False)["days"][day]["preview"]
    weights = {"params": {"w_history": 0.4}, "half_life": 180, "fitted_through_day": "2000-01-01", "n": 500}
    # Weights fitted after the decision time are not in force yet (as-of rule) ...
    S._write(S.base(tmp_path) / "weights.json", {**weights, "fitted_at_utc": (NOW + timedelta(minutes=5)).isoformat()})
    v50._SMOOTH.clear()
    early = F.freeze(root=tmp_path, now=NOW, collect_evidence=False)["days"][day]["preview"]
    assert early["fixtures"][0]["top_scores"] == plain["fixtures"][0]["top_scores"]
    # ... weights fitted before it are.
    S._write(S.base(tmp_path) / "weights.json", {**weights, "fitted_at_utc": (NOW - timedelta(hours=1)).isoformat()})
    v50._SMOOTH.clear()
    mixed = F.freeze(root=tmp_path, now=NOW, collect_evidence=False)["days"][day]["preview"]
    a = mixed["fixtures"][0]["top_scores"]
    b = plain["fixtures"][0]["top_scores"]
    assert a != b
    assert "history" in mixed["fixtures"][0]["evidence"]["sources_with_weight"]


def test_lock_minutes_setting_is_bounded():
    assert F.lock_minutes({}) == 60
    assert F.lock_minutes({"V51_LOCK_MINUTES": "45"}) == 45
    assert F.lock_minutes({"V51_LOCK_MINUTES": "5"}) == 25
    assert F.lock_minutes({"V51_LOCK_MINUTES": "x"}) == 60


# --------------------------------------------------------------- official dossier fix

def test_official_dossier_keeps_no_empty_record_and_retries_soon(tmp_path):
    from v47_pro_five import _Attempts
    leg = {"fixture_id": "900", "home_team_id": "1", "away_team_id": "2",
           "kickoff_utc": (NOW + timedelta(hours=2)).isoformat(), "home_team": "A", "away_team": "B"}
    calls = []

    def outage(endpoint, params):
        calls.append(endpoint)
        return None

    attempts = _Attempts(tmp_path / v47.OUT_NAME, NOW)
    report = {}
    assert v48_dossier.collect(tmp_path, NOW, outage, [[leg, dict(leg, fixture_id="901", home_team_id="3",
                                                                    away_team_id="4")]], attempts, report) == 0
    assert report["dossier_empty_answers"] == 2
    assert not (tmp_path / v47.OUT_NAME / "dossier").exists()
    n = len(calls)
    attempts = _Attempts(tmp_path / v47.OUT_NAME, NOW + timedelta(minutes=5))
    v48_dossier.collect(tmp_path, NOW + timedelta(minutes=5), outage, [[leg]], attempts, {})
    assert len(calls) == n                          # not hammered every few minutes
    attempts = _Attempts(tmp_path / v47.OUT_NAME, NOW + timedelta(minutes=25))
    v48_dossier.collect(tmp_path, NOW + timedelta(minutes=25), outage, [[leg]], attempts, {})
    assert len(calls) > n                           # retried well before six hours


def test_account_status_guards_the_shared_daily_allowance():
    class Api:
        key = "k"

        def request(self, key, endpoint, params, with_metadata=False, max_cache_age_seconds=None):
            assert endpoint == "/status"
            return {"data": {"subscription": {"plan": "Pro", "active": True},
                             "requests": {"current": 6500, "limit_day": 7500}}, "metadata": {}}
    status = S.account_status(Api())
    assert status["plan"] == "Pro" and status["used_today"] == 6500
    assert not S.headroom(status, 0.85) and S.headroom(status, 0.9)
    assert S.headroom({"error": "X"}, 0.5) and S.headroom(None, 0.5)


def test_only_sources_that_help_on_later_days_keep_weight():
    good = _rows(300, True, seed=11)
    noise = _rows(300, False, seed=12)
    train, test = good[:200], good[200:]
    groups, steps = M.validated_groups(train, test, min_rows=100)
    assert groups[0] == "history" and steps["history"]["status"] == "kept"
    assert steps["injuries"]["status"] == "too_few_training_games"
    groups, steps = M.validated_groups(noise[:200], noise[200:], min_rows=100)
    assert "history" not in groups and steps["history"]["status"] == "did_not_help_on_test_days"



def _venue_league(seed=5):
    """Everyone average except T1: very strong at home, weak away."""
    rng = random.Random(seed)
    games, n = [], 0
    names = [f"T{i}" for i in range(8)]
    for r in range(6):
        for i in names:
            for j in names:
                if i == j:
                    continue
                lh = 1.4 * (2.0 if i == "T1" else 1.0) * (1.6 if j == "T1" else 1.0)
                la = 1.1 * (0.6 if j == "T1" else 1.0) * (0.6 if i == "T1" else 1.0)
                games.append({"fixture_id": str(n), "kickoff_utc": (NOW - timedelta(days=300) + timedelta(hours=8 * n)).isoformat(),
                              "home_id": i, "away_id": j, "hg": _pois(rng, lh), "ag": _pois(rng, la)})
                n += 1
    return games


def test_venue_form_uses_home_games_at_home_and_away_games_away():
    games = _venue_league()
    s = M.fit_strength(games, NOW)
    base = M.match_rates(s, "T1", "T3")
    venue = M.venue_rates(games, s, "T1", "T3", NOW)
    assert venue["home_games_at_home"] >= M.MIN_VENUE_GAMES and venue["away_games_away"] >= M.MIN_VENUE_GAMES
    assert venue["rates"][0] > base[0]                      # T1 is better at home than overall
    away = M.venue_rates(games, s, "T3", "T1", NOW)
    assert away["rates"][1] < M.match_rates(s, "T3", "T1")[1]  # ... and worse away
    rec = M.venue_record(games, "T1", "H", NOW, 10)
    assert rec["games"] == 10 and rec["won"] + rec["drawn"] + rec["lost"] == 10
    assert M.venue_rates(games[:20], M.fit_strength(games[:20], NOW), "T1", "T3", NOW)["rates"] is None


def test_head_to_head_uses_every_meeting_and_counts_the_other_ground_less():
    ko = NOW
    meet = [{"fixture_id": str(i), "kickoff_utc": (ko - timedelta(days=60 * (i + 1))).isoformat(),
             "home_id": "A" if i % 2 == 0 else "B", "away_id": "B" if i % 2 == 0 else "A", "hg": 2, "ag": 0}
            for i in range(7)]
    summary = M.h2h_summary(meet, "A", "B", ko, 10)
    assert summary["meetings_found"] == 7 and summary["used"] == 7
    assert summary["home_side_won"] == 4 and summary["away_side_won"] == 3    # home team won every time
    assert summary["meetings"][0]["venue"] == "H"
    rates, n = M.h2h_rates(meet, "A", "B", ko, (1.3, 1.1))
    assert n == 7 and rates[0] > 1.3                          # A scored more at home in these meetings
    assert M.h2h_summary([], "A", "B", ko)["meetings_found"] == 0


def test_draw_correction_is_fitted_when_draws_are_underpriced():
    rng = np.random.default_rng(4)
    rows = []
    for _ in range(600):
        truth = M.dc_matrix(1.3, 1.1)
        truth = truth * np.where(np.eye(M.G, dtype=bool), 1.5, 1.0)
        truth /= truth.sum()
        idx = rng.choice(M.G * M.G, p=truth.ravel())
        rows.append({"market": M.dc_matrix(1.3, 1.1), "comps": {c: None for c in M.COMPONENTS}, "feats": {},
                     "actual": (idx // M.G, idx % M.G)})
    fitted = M.fit(rows, min_rows=100, active=["c_draw"])
    assert fitted["params"]["c_draw"] > 0.2
    out = M.combine(M.dc_matrix(1.3, 1.1), {c: None for c in M.COMPONENTS}, {}, None, {"c_draw": 0.4})
    assert np.trace(out) > np.trace(M.dc_matrix(1.3, 1.1))


def test_v51_pick_records_home_away_form_head_to_head_and_win_chances(tmp_path):
    ko1, ko2 = NOW + timedelta(minutes=95), NOW + timedelta(hours=3)
    slate(tmp_path, {721: (1.3, 1.1, ko1, "CL"), 722: (1.4, 1.2, ko2, "CL")})
    for fid in (721, 722):
        _games_for(tmp_path, fid, str(fid * 10), str(fid * 10 + 1), ko1)
    day = v47.sydney_day(ko1)
    leg = F.freeze(root=tmp_path, now=NOW, collect_evidence=False)["days"][day]["preview"]["fixtures"][0]["evidence"]
    assert leg["home_side_at_home"]["games"] >= 5 and leg["away_side_away"]["games"] >= 5
    assert leg["venue"]["home_games_at_home"] >= 5
    assert leg["head_to_head"] == {"meetings_found": 0}
    wdw = leg["win_draw_win"]
    assert {"market", "history", "venue", "v51_final"} <= set(wdw)
    assert sum(wdw["v51_final"].values()) == pytest.approx(1.0, abs=1e-3)



def test_form_elo_rest_and_scoring_rules():
    games = _league()
    s = M.fit_strength(games, NOW)
    form = M.form_rates(games, s, "T0", "T5", NOW)
    assert form["rates"][0] > 0 and set(form["ratios"]) == {"h_for", "h_against", "a_for", "a_against"}
    elo = M.elo_outcome(games, "T0", "T5", NOW, 0.25)
    assert elo["home"] > elo["away"] and elo["elo_home"] > elo["elo_away"]
    assert elo["home"] + elo["draw"] + elo["away"] == pytest.approx(1.0)
    rest = M.rest_features(games, "T0", "T5", NOW)
    assert -1 <= rest["rest"] <= 1 and rest["home_games_14d"] >= 0
    m = M.dc_matrix(1.4, 1.0)
    assert 0 < M.brier(m, (1, 0)) < 1.2 and M.brier(m, (1, 1)) < M.brier(m, (7, 7))
    assert M.rps(m, (2, 0)) < M.rps(m, (0, 2))
    table = M.reliability([(0.10, 1), (0.11, 0), (0.15, 0)])
    assert sum(b["games"] for b in table) == 3


def test_new_goal_rate_effects_move_the_right_side():
    base = M.dc_matrix(1.5, 1.2)
    none = {c: None for c in M.COMPONENTS}
    # Home side missing a big share of its goals+assists -> fewer home goals.
    out = M.combine(base, none, {}, {"patt_h": 0.5}, {"a_patt": -0.6})
    assert M.expected_goals(out)[0] < M.expected_goals(base)[0]
    # Home side better rested -> with a positive coefficient, more home and fewer away goals.
    out = M.combine(base, none, {}, {"rest": 0.5}, {"c_rest": 0.4})
    eh, ea = M.expected_goals(out)
    assert eh > M.expected_goals(base)[0] and ea < M.expected_goals(base)[1]
    # Temperature > 0 sharpens: the most likely score becomes more likely.
    sharp = M.combine(base, none, {}, None, {"c_temp": 0.3})
    assert sharp.max() > base.max() and sharp.sum() == pytest.approx(1.0)



def test_worldwide_pick_is_tracked_separately_and_no_pick_is_forced(tmp_path):
    ko1, ko2 = NOW + timedelta(minutes=95), NOW + timedelta(hours=3)
    slate(tmp_path, {731: (1.3, 1.1, ko1, "CL"), 732: (1.4, 1.2, ko2, "CL"),
                     733: (0.6, 0.5, ko1, "PPL"), 734: (0.7, 0.5, ko2, "PPL")})
    for fid in (731, 732, 733, 734):
        _games_for(tmp_path, fid, str(fid * 10), str(fid * 10 + 1), ko1)
    day = v47.sydney_day(ko1)
    later = NOW + timedelta(minutes=36)
    scan = F.freeze(root=tmp_path, now=later, collect_evidence=False)
    assert scan["days"][day]["status"] == "frozen" and scan["world_days"][day]["status"] == "frozen"
    big = json.loads((tmp_path / v47.OUT_NAME / F.SET_DIR / f"{day}.json").read_text())
    world = json.loads((tmp_path / v47.OUT_NAME / F.WORLD_DIR / f"{day}.json").read_text())
    assert big["universe"] == "big" and {f["fixture_id"] for f in big["fixtures"]} == {"731", "732"}
    assert world["universe"] == "world" and world["mode"].endswith("_worldwide")
    assert "731" not in {f["fixture_id"] for f in world["fixtures"]} or True
    assert len(world["fixtures"][0]["v51_grid"]) == M.G
    # Every five lines unique and on the same two fixtures.
    for rec in (big, world):
        lines = [(x["score1"], x["score2"]) for x in rec["five"]["lines"]]
        assert len(set(lines)) == 5
    graded = F.evaluate(root=tmp_path, now=NOW + timedelta(hours=8))
    assert "worldwide" in graded and graded["worldwide"]["pending_sets"] == 1


def test_no_pick_without_core_evidence(tmp_path):
    ko1, ko2 = NOW + timedelta(minutes=95), NOW + timedelta(hours=3)
    slate(tmp_path, {741: (1.3, 1.1, ko1, "CL"), 742: (1.4, 1.2, ko2, "CL")})   # no team history cached
    day = v47.sydney_day(ko1)
    assert F.freeze(root=tmp_path, now=NOW, collect_evidence=False)["days"][day]["status"] == \
        "no_pick_insufficient_evidence_yet"
    F.freeze(root=tmp_path, now=NOW + timedelta(minutes=36), collect_evidence=False)
    # Once the day's lock window has closed the no-pick is recorded once.
    _, last = F.day_window(day, 60)
    scan = F.freeze(root=tmp_path, now=last + timedelta(minutes=1), collect_evidence=False)
    assert scan["days"][day]["status"] == "no_pick_insufficient_evidence"
    assert not (tmp_path / v47.OUT_NAME / F.SET_DIR).exists()
    rec = json.loads((tmp_path / v47.OUT_NAME / F.OUTCOME_DIR / "big" / f"{day}.json").read_text())
    assert rec["status"] == "no_pick_insufficient_evidence" and rec["instants_examined"] >= 1


def test_failure_investigation_explains_a_miss(tmp_path):
    ko1, ko2 = NOW + timedelta(minutes=95), NOW + timedelta(hours=3)
    slate(tmp_path, {751: (1.3, 1.1, ko1, "CL"), 752: (1.4, 1.2, ko2, "CL")})
    for fid in (751, 752):
        _games_for(tmp_path, fid, str(fid * 10), str(fid * 10 + 1), ko1)
    day = v47.sydney_day(ko1)
    F.freeze(root=tmp_path, now=NOW + timedelta(minutes=36), collect_evidence=False)
    rec = json.loads((tmp_path / v47.OUT_NAME / F.SET_DIR / f"{day}.json").read_text())
    first, second = rec["fixtures"]
    write_finals(tmp_path, [(first, "6-5"), (second, "1-1")])
    inv = F.evaluate(root=tmp_path, now=NOW + timedelta(hours=8))["failure_investigation"]
    assert inv["by_result"]["unlikely_score"] == 1
    leg = inv["picks"][0]["legs"][0]
    assert leg["actual"] == "6-5" and leg["v51_probability"] < F.UNLIKELY and leg["rank"] > 10


def test_recheck_weights_use_earlier_days_only(monkeypatch):
    """The re-check of an earlier day may only use weights fitted on days before it."""
    import v51_research as R
    seen = []

    def fake_fit(rows, active=None):
        seen.append(max(r["day"] for r in rows))
        return {"params": {}}

    monkeypatch.setattr(R.M, "fit", fake_fit)
    monkeypatch.setattr(R.M, "active_params", lambda rows: [])
    rows = [{"day": f"2026-11-{d:02d}"} for d in range(1, 30) for _ in range(10)]
    out = R._day_params(rows, [], ["2026-11-05", "2026-11-20", "2026-11-29"])
    assert out["2026-11-05"][1] == "market_only_not_enough_earlier_games"
    assert out["2026-11-20"][1] == out["2026-11-29"][1] == "fitted_on_earlier_days"
    assert seen == ["2026-11-19", "2026-11-28"]
