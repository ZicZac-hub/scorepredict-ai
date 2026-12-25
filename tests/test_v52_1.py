"""V52.1: challenger maths, the chronological gate, the activation rule, audits and data capture."""
from datetime import datetime, timedelta, timezone
import json
import math

import numpy as np
import pytest

import v47_pro_five as v47
import v47_worldwide as world
import v52_1_models as X
import v52_1_research as R1
import v52_model as L
from test_v47_pro_five import NOW


def _games(seed=1, n_rounds=12, strength=None):
    """A round-robin league with known attack strengths: (fid, ko, home, away, hg, ag, league, age)."""
    rng = np.random.default_rng(seed)
    teams = [str(i) for i in range(10)]
    strength = strength or {t: 0.5 * (i - 4.5) / 4.5 for i, t in enumerate(teams)}
    out, fid, age = [], 0, 400.0
    for r in range(n_rounds):
        for i, x in enumerate(teams):
            for y in teams[i + 1:]:
                h, a = (x, y) if r % 2 else (y, x)          # balanced home and away
                lh = math.exp(0.15 + 0.25 + strength[h] - strength[a])
                la = math.exp(0.15 + strength[a] - strength[h])
                fid += 1
                out.append((str(fid), f"2026-0{1 + int(fid % 9)}-01", h, a, int(rng.poisson(lh)), int(rng.poisson(la)),
                            39, age))
                age -= 0.7
    return out, strength


def test_hierarchical_model_recovers_who_is_stronger_and_shrinks_thin_teams():
    games, s = _games()
    strong = X.fit_hb(games, "9", "0", 39)
    weak = X.fit_hb(games, "0", "9", 39)
    assert strong["mh"] > weak["mh"] and strong["ma"] < weak["ma"]
    assert strong["vh"] > 0 and strong["va"] > 0
    thin = [g for g in games if "9" not in (g[2], g[3])] + [g for g in games if "9" in (g[2], g[3])][:3]
    assert X.fit_hb(thin, "9", "0", 39) is None          # fewer than MIN_TEAM_GAMES: no grid, not a guess


def test_state_space_and_venue_models_give_valid_grids():
    games, _ = _games(seed=2)
    game = {"games": games, "home_id": "8", "away_id": "1", "league_id": 39}
    for grid, _ in (X.hb_grid(game), X.hb_grid(game, venue=True), X.ss_grid(game), X.cp_grid(game)):
        assert grid is not None and grid.shape == (L.G, L.G)
        assert abs(grid.sum() - 1) < 1e-9 and np.all(grid > 0)
        h, a = X.M.expected_goals(grid)
        assert h > a                                       # the stronger side at home


def test_change_point_detects_a_sudden_collapse():
    games, s = _games(seed=3, n_rounds=8)
    later = []
    s2 = dict(s)
    s2["9"] = -0.8                                         # the best team collapses
    more, _ = _games(seed=4, n_rounds=4, strength=s2)
    for g in more:
        later.append((g[0] + "b", g[1], g[2], g[3], g[4], g[5], g[6], g[7] - 400 + 40))
    cps = X.change_points(sorted(games + later, key=lambda g: -g[7]), ("9",))
    assert cps["9"] is not None


def test_layers_are_identity_without_parameters_and_keep_a_valid_grid():
    q = L._norm(np.outer(X._pois_vec(1.4), X._pois_vec(1.1)))
    assert np.allclose(X.lhc_apply(q, {}), q)
    assert np.allclose(X.pi_apply(q, None, {"alpha": 1}), q)
    assert np.allclose(X.ls_mixture(q, None, {"kappa": 0.5}), q)
    out = X.pi_apply(q, {"patt_h": 0.4, "patt_a": 0.0, "pdef_h": 0.0, "pdef_a": 0.0}, {"alpha": 1.0, "beta": 0.0})
    assert sum(X.M.expected_goals(out)[:1]) < X.M.expected_goals(q)[0]   # home attack weakened
    mixed = X.ls_mixture(q, {"home": (0.6, 0.4)}, {"kappa": 0.8})
    assert abs(mixed.sum() - 1) < 1e-12 and X.M.expected_goals(mixed)[0] < X.M.expected_goals(q)[0]
    plain = L._norm(q * np.where(np.eye(L.G, dtype=bool), 1.3, 1.0))
    dp = X.dpm_apply(q, plain)
    assert abs(np.trace(dp) - np.trace(plain)) < 1e-9
    assert np.isclose(X.M.outcome(dp)[0] / X.M.outcome(dp)[2], X.M.outcome(q)[0] / X.M.outcome(q)[2])


def test_pool_weight_is_large_for_an_informative_grid_and_small_for_noise():
    rng = np.random.default_rng(5)
    noisy, informative = [], []
    for _ in range(600):
        lh, la = rng.uniform(0.8, 2), rng.uniform(0.6, 1.6)
        truth = L._norm(np.outer(X._pois_vec(lh), X._pois_vec(la)))
        c = int(rng.choice(L.CELLS, p=truth.ravel()))
        actual = (c // L.G, c % L.G)
        noisy.append((truth, L._norm(truth * np.exp(rng.normal(0, 0.6, truth.shape))), actual))
        flat = L._norm(np.outer(X._pois_vec(1.4), X._pois_vec(1.1)))     # a base that ignores the match
        informative.append((flat, truth, actual))
    w_noise, _ = X.fit_pool_weight(noisy)
    w_info, _ = X.fit_pool_weight(informative)
    assert w_noise < 0.15 and w_info > 0.6


def _game(day, i, q):
    return {"day": day, "fixture_id": f"{day}-{i}", "v52": q, "actual": (1, 1), "hb": q, "oa": None, "ss": None,
            "cp": None, "comps": None, "plain": None}


def test_gate_switches_a_component_off_when_later_inner_days_do_not_improve(monkeypatch):
    """The gate fits on the first 60% of the earlier days and keeps the component only when
    the last 40% improve; here the component helps early and hurts late, so it stays off."""
    days = [f"2032-07-{d:02d}" for d in range(1, 11)]
    train = [_game(d, i, None) for d in days for i in range(3)]
    calls = []

    def fit(games):
        calls.append(sorted({g["day"] for g in games}))
        return {"w": 0.5}
    p = R1._gated(train, fit, lambda val, p: -0.01)
    assert p is None
    assert calls == [days[:6]]                              # never fitted on the later inner days
    p = R1._gated(train, fit, lambda val, p: 0.01)
    assert p == {"w": 0.5} and calls[-1] == days            # refitted on every earlier day once validated


def _summary_row(day, gain):
    return {"day": day, "big": False, "ll": {"market": 3.0, "market_base": 2.9, "v51": 2.9, "v52": 2.9},
            "with": {"hb": 2.9 - gain}, "active": {"hb": True}, "standalone": {}, "ungated": {"hb": 2.9 - gain}}


def _wf(gains, games_per_day=40):
    days = [f"2032-07-{d + 1:02d}" for d in range(len(gains))]
    rows = [_summary_row(d, g) for d, g in zip(days, gains) for _ in range(games_per_day)]
    per_day = {d: {"v52": {"pairs": 100, "hits": 7, "expected": 7}, "hb": {"pairs": 100, "hits": 7, "expected": 7}}
               for d in days}
    fits = {d: {"hb": {"w": 0.1}, "ungated": {"hb": {"w": 0.1}}} for d in days}
    return {"per_game": rows, "per_day": per_day, "test_days": days, "final_days": days[-7:], "fits": fits}


def test_activation_rule_needs_every_condition():
    good = R1.summarise(_wf([0.004 + 0.001 * (i % 3) for i in range(16)]), challengers=("hb",))["challengers"]["hb"]
    assert good["activate"] is True
    mixed = R1.summarise(_wf([0.004 if i % 2 else -0.003 for i in range(16)]), challengers=("hb",))["challengers"]["hb"]
    assert mixed["activate"] is False and not mixed["activation_checks"]["range_above_zero"]
    few = R1.summarise(_wf([0.004] * 16, games_per_day=10), challengers=("hb",))["challengers"]["hb"]
    assert few["activate"] is False and not few["activation_checks"]["enough_active_games"]


def test_scenario_uses_only_earlier_matches_of_the_side():
    games = [(f"f{i}", f"2026-11-{i + 1:02d}", "10", "20", 1, 0, 39, 30 - i) for i in range(8)]
    stats = {f"f{i}": {"10": [("p1", 90 if i % 2 else 0, 1 if i % 2 else 0, 0), ("p2", 90, 0, 0)]} for i in range(8)}
    sc = R1.scenario({"games": games, "home_id": "10", "away_id": "20"}, stats)
    p, share = sc["home"]
    assert share == 1.0 and 0.5 < p < 0.85                   # played 4 of 8, shrunk towards 85%
    assert "away" not in sc


def test_provider_wait_status_and_referee_are_recorded_without_requests(tmp_path):
    ko = NOW - timedelta(hours=5)
    item = {"fixture": {"id": 901, "date": ko.isoformat(), "status": {"short": "2H"}, "referee": "A. Ref, England",
                        "venue": {"id": 5, "name": "Ground", "city": "Town"}},
            "teams": {"home": {"id": 10, "name": "H"}, "away": {"id": 11, "name": "A"}},
            "league": {"id": 39}, "goals": {"home": 1, "away": 0}, "score": {"fulltime": {"home": None, "away": None}}}
    rec = world.note_wait(tmp_path, item, NOW)
    assert rec["provider_status"] == "2H" and rec["fulltime_score_present"] is False
    assert json.loads((tmp_path / v47.OUT_NAME / "result_waits" / "901.json").read_text())["provider_status"] == "2H"
    final = dict(item, fixture={**item["fixture"], "status": {"short": "FT"}},
                 score={"fulltime": {"home": 1, "away": 0}})
    stored = world.accept_result(tmp_path, final, {"fixture_id": "901", "kickoff_utc": ko.isoformat(),
                                                   "home_team_id": "10", "away_team_id": "11"}, NOW)
    assert stored and stored["referee"] == "A. Ref, England" and stored["venue"]["city"] == "Town"
    assert stored["home_goals"] == 1 and stored["away_goals"] == 0


class _Resp:
    def __init__(self, code, body=None):
        self.status_code, self._body = code, body or {}

    def json(self):
        return self._body


def test_diagnostics_never_write_keys_and_classify_failures(tmp_path, monkeypatch):
    import v52_1_diagnostics as DG
    monkeypatch.setattr(DG, "ROOT", tmp_path)
    monkeypatch.setattr(DG, "OUT", tmp_path / "diag.json")
    env = {"OPENAI_API_KEY": "sk-secret-1", "OPENAI_MODEL": "gpt-x", "DEEPSEEK_API_KEY": "sk-secret-2",
           "DEEPSEEK_MODEL": "deepseek-chat", "XAI_API_KEY": "xai-secret", "XAI_MODEL": "grok-old",
           "SPORTMONKS_API_TOKEN": "tok-secret"}

    def get(url, headers=None, timeout=None):
        if "openai" in url:
            return _Resp(200, {"data": [{"id": "gpt-x"}]})
        if "deepseek" in url:
            return _Resp(401)
        if "x.ai" in url:
            return _Resp(200, {"data": [{"id": "grok-new"}]})
        if "enrichments" in url:
            return _Resp(200, {"data": [{"name": "Lineups"}]})
        return _Resp(200, {"data": []})
    rep = DG.run(env, get)
    text = (tmp_path / "diag.json").read_text()
    for secret in ("sk-secret-1", "sk-secret-2", "xai-secret", "tok-secret"):
        assert secret not in text
    ai = rep["ai_providers"]
    assert ai["openai"]["state"] == "working_or_untested"
    assert ai["deepseek"]["state"] == "key_rejected"
    assert ai["grok"]["state"] == "model_not_listed" and ai["grok"]["similar_models"] == ["grok-new"]
    assert ai["claude"]["state"] == "not_configured"
    assert "no expected-goals enrichment" in rep["sportmonks"]["reading"]
    assert rep["paid_model_calls"] == 0


def test_settlement_audit_flags_overdue_legs_and_measures_latency(tmp_path):
    import v52_1_audit as A
    base = tmp_path / v47.OUT_NAME
    ko = NOW - timedelta(hours=6)
    leg = {"provider": "API-Football", "fixture_id": "901", "home_team_id": "10", "away_team_id": "11",
           "kickoff_utc": ko.isoformat(), "home_team": "H", "away_team": "A"}
    leg2 = dict(leg, fixture_id="902")
    (base / "v52_game_sets" / "2032-07-03").mkdir(parents=True)
    for l in (leg, leg2):
        (base / "v52_game_sets" / "2032-07-03" / f"{l['fixture_id']}.json").write_text(json.dumps(
            {"fixture": l, "predicted_at_utc": (ko - timedelta(hours=1)).isoformat()}))
    finals = {("API-Football", "901"): {"provider": "API-Football", "fixture_id": "901", "home_team_id": "10",
                                        "away_team_id": "11", "kickoff_utc": ko.isoformat(), "home_goals": 1,
                                        "away_goals": 0, "status": "FT", "score_basis": "regulation",
                                        "verified_at_utc": (ko + timedelta(minutes=130)).isoformat()}}
    out = A.settlement(tmp_path, NOW, finals)
    assert out["legs_by_state"]["v52_every_game"] == {"verified": 1, "pending": 1}
    assert out["latency"]["v52_every_game"]["median_minutes_after_full_time"] == 15.0
    assert [o["fixture_id"] for o in out["overdue_pending"]] == ["902"]



# --------------------------------------------------------------- API-Football as the main source

class _Goal:
    ready = True

    def __init__(self):
        self.paths = []

    def available(self, path):
        return True

    def get(self, path, params=None):
        self.paths.append(path)
        return None


def _leg_fixture(kickoff):
    return {"fixture_id": "5001", "kickoff_utc": kickoff.isoformat(), "home_team_id": "10",
            "away_team_id": "11", "home_team": "Team 10", "away_team": "Team 11"}


@pytest.mark.parametrize("mode", ["fallback", "full", "off"])
def test_goal_api_is_only_a_line_up_fallback_by_default(tmp_path, monkeypatch, mode):
    import v51_sources as S
    if mode != "fallback":
        monkeypatch.setenv("GOAL_API_MODE", mode)
    else:
        monkeypatch.delenv("GOAL_API_MODE", raising=False)
    match = {"id": "77", "home_id": "1", "away_id": "2", "kickoff_utc": None}
    monkeypatch.setattr(S, "goal_fixtures", lambda *a, **k: [])
    monkeypatch.setattr(S, "goal_match", lambda items, fixture, explain=False: (match, "matched"))
    far = NOW + timedelta(hours=5)
    goal = _Goal()
    S.collect_leg(tmp_path, _leg_fixture(far), NOW, api=None, goal=goal, job="live", league_id=39)
    if mode == "full":
        assert any("/predictions" in p for p in goal.paths)            # earlier behaviour, on request
    else:
        assert goal.paths == []                                         # hours before kickoff: never asked
    near = NOW + timedelta(minutes=60)
    goal = _Goal()
    S.collect_leg(tmp_path / "near", _leg_fixture(near), NOW, api=None, goal=goal, job="live", league_id=39)
    if mode == "off":
        assert goal.paths == []
    elif mode == "fallback":
        assert goal.paths == ["/fixtures/77/lineups"]                   # API-Football had no XI: line-ups only
    assert all("/h2h/" not in p for p in goal.paths) or mode == "full"


def test_v52_records_name_api_football_as_the_main_source():
    import v52_live
    model = {"evidence": {"games": [1], "h2h": [1], "injuries": {"found": True, "status": "reported"}, "players": {"found": False},
                          "lineups": {"found": True, "source": "goal_api"}, "prediction": {"home": 0.5}},
             "info": {"xg_provider": {"expected_goals": [1.2, 1.0]}}}
    src = v52_live.data_sources(model)
    assert src["main_source"] == "API-Football" and src["odds"] == "API-Football"
    assert src["lineups"] == "GOAL API (fallback)" and src["players"] is None
    assert src["api_football_share"] == round(7 / 8, 4)
    # An answer that says "no injury feed for this league" supplied nothing (26 Dec 2026).
    model["evidence"]["injuries"]["status"] = "feed_not_covered"
    assert v52_live.data_sources(model)["injuries"] is None
