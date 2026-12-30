"""V51 v5 evidence repairs (12 Dec 2026): one test per repaired weakness."""
from datetime import datetime, timedelta, timezone
import json
import math

import numpy as np
import pytest

import model_identity as MI
import v51_full_evidence as F
import v51_model as M
import v51_sources as S

KO = datetime(2026, 12, 20, 19, 45, tzinfo=timezone.utc)
CUT = KO - timedelta(minutes=60)


def _g(fid, days_before, hid, aid, hg, ag):
    return {"fixture_id": str(fid), "kickoff_utc": (KO - timedelta(days=days_before)).isoformat(),
            "home_id": str(hid), "away_id": str(aid), "hg": hg, "ag": ag}


# --------------------------------------------------------------- head-to-head from every list

def test_meetings_come_from_every_list_once_each():
    h2h_list = [_g(1, 300, "A", "B", 2, 0)]
    history = [_g(1, 300, "A", "B", 2, 0), _g(2, 100, "B", "A", 1, 1), _g(3, 50, "A", "C", 3, 0)]
    got = M.meetings("A", "B", h2h_list, history)
    assert sorted(g["fixture_id"] for g in got) == ["1", "2"]          # deduplicated, other opponents out
    assert M.meetings("A", "B", [], history) and len(M.meetings("A", "B", [], history)) == 2


def test_h2h_component_uses_history_meetings_when_the_h2h_list_is_empty(tmp_path):
    games = []
    for i in range(40):     # enough games for the strength model, including four A-B meetings
        opp = "B" if i % 10 == 0 else f"T{i % 7}"
        games.append(_g(f"a{i}", 5 + 7 * i, "A", opp, 2, 1) if i % 2 else _g(f"a{i}", 5 + 7 * i, opp, "A", 0, 1))
        games.append(_g(f"b{i}", 6 + 7 * i, "B", f"T{i % 5}", 1, 1))
    games.append(_g("future", -1, "A", "B", 9, 0))                        # after kickoff: never used
    ev = {"games": games, "h2h": [], "team_games": {"home": 40, "away": 40}}
    market = M.dc_matrix(1.4, 1.1)
    fixture = {"fixture_id": "x", "kickoff_utc": KO.isoformat(), "home_team_id": "A", "away_team_id": "B"}
    comps, info = F.components(tmp_path, market, ev, fixture, CUT, 180)
    assert comps["h2h"] is not None and info["h2h"]["meetings"] == 4
    assert info["head_to_head"]["meetings_found"] == 4
    assert all(m["score"] != "9-0" for m in info["head_to_head"]["meetings"])


# --------------------------------------------------------------- provider xG

def _xg_world(n=12, with_xg=True):
    games, stats = [], {}
    for i in range(n):
        g1 = _g(f"h{i}", 3 + 7 * i, "A", f"O{i % 4}", 1, 1)
        g2 = _g(f"w{i}", 4 + 7 * i, f"P{i % 4}", "B", 1, 1)
        g3 = _g(f"z{i}", 5 + 7 * i, f"O{i % 4}", f"P{i % 4}", 1, 1)
        games += [g1, g2, g3]
        if with_xg:
            stats[f"h{i}"] = {"home": {"xg": 2.4}, "away": {"xg": 0.6}}     # A creates a lot at home
            stats[f"w{i}"] = {"home": {"xg": 1.0}, "away": {"xg": 1.0}}
    return games, stats


def test_xg_rates_use_only_provider_xg_and_shift_towards_it():
    games, stats = _xg_world()
    strength = M.fit_strength(games, KO)
    base = M.match_rates(strength, "A", "B")
    got = M.xg_rates(games, stats, strength, "A", "B", KO)
    assert got["rates"][0] > base[0]                  # A's xG for at home is far above its goals
    assert got["basis"] == {"h": "home_games", "a": "away_games"} and got["games"] == {"h": 12, "a": 12}
    # Without provider xG there is no xG source (never a goal-based stand-in labelled xG).
    assert M.xg_rates(games, {}, strength, "A", "B", KO) is None
    few = {k: v for k, v in stats.items() if k in ("h0", "h1", "w0")}
    assert M.xg_rates(games, few, strength, "A", "B", KO)["rates"] is None


def test_xg_rates_ignore_games_at_or_after_kickoff():
    games, stats = _xg_world()
    strength = M.fit_strength(games, KO)
    before = M.xg_rates(games, stats, strength, "A", "B", KO)
    games2 = games + [_g("target", 0, "A", "B", 5, 0)]
    stats2 = dict(stats, target={"home": {"xg": 9.0}, "away": {"xg": 0.0}})
    assert M.xg_rates(games2, stats2, strength, "A", "B", KO)["rates"] == before["rates"]


def test_evidence_reads_only_statistics_received_by_the_cutoff(tmp_path):
    games = [[f"g{i}", (KO - timedelta(days=3 + i)).isoformat(), "A" if i % 2 else "Z", "Z" if i % 2 else "A",
              1, 0, 39] for i in range(12)]
    S._write(S.base(tmp_path) / "cache_live" / "team_A_2026.json",
             {"fetched_at_utc": (KO - timedelta(days=2)).isoformat(), "games": games, "names": {}})
    early = (CUT - timedelta(hours=1)).isoformat()
    late = (CUT + timedelta(minutes=5)).isoformat()
    for i in range(12):
        S._write(S.base(tmp_path) / "cache_live" / f"stats_g{i}.json",
                 {"fetched_at_utc": early if i < 6 else late, "teams": {"home": {"xg": 1.0}, "away": {"xg": 0.5}}})
    fx = {"fixture_id": "99", "kickoff_utc": KO.isoformat(), "home_team_id": "A", "away_team_id": "B"}
    ev = S.evidence(tmp_path, fx, CUT)
    assert sorted(ev["stats"]) == sorted(f"g{i}" for i in range(6))


def test_fixture_details_batches_twenty_and_stores_xg_and_formations(tmp_path):
    calls = []

    def item(fid, status="FT"):
        team = lambda tid, xg: {"team": {"id": tid}, "statistics": [{"type": "expected_goals", "value": str(xg)},
                                                                    {"type": "Shots on Goal", "value": 4}]}
        return {"fixture": {"id": int(fid), "status": {"short": status}},
                "teams": {"home": {"id": 1}, "away": {"id": 2}},
                "statistics": [team(1, 1.7), team(2, 0.4)],
                "lineups": [{"team": {"id": 1}, "formation": "4-3-3",
                             "startXI": [{"player": {"id": i, "name": f"p{i}"}} for i in range(11)]}],
                "players": [{"team": {"id": 1}, "players": [
                    {"player": {"id": 9, "name": "Striker"},
                     "statistics": [{"games": {"minutes": 90, "position": "F"}, "goals": {"total": 2, "assists": 0}}]},
                    {"player": {"id": 10, "name": "Bench"},
                     "statistics": [{"games": {"minutes": None, "position": "M"}, "goals": {"total": None}}]}]}]}

    class Api:
        ready = True

        def get(self, endpoint, params, max_age=0):
            calls.append((endpoint, params))
            ids = params["ids"].split("-")
            return [item(f, "NS" if f == "41" else "FT") for f in ids]

    ids = [str(i) for i in range(1, 46)]
    out = S.fixture_details(tmp_path, Api(), ids, KO, job="live", max_requests=2)
    assert len(calls) == 2 and all(c[0] == "/fixtures" for c in calls)
    assert len(calls[0][1]["ids"].split("-")) == 20 and out["games"] == 40 and out["with_xg"] == 40
    rec = S.cached(tmp_path, "stats_7")
    assert rec["teams"]["home"]["xg"] == 1.7 and rec["fetched_at_utc"] == KO.isoformat()
    assert S.cached(tmp_path, "lineup_7")["teams"]["1"]["formation"] == "4-3-3"
    assert rec["players"] == {"1": [["9", "Striker", "Attacker", 90, 2, 0]]}     # unused bench player left out
    # Already stored games are not asked for again; an unfinished game is not stored.
    S.fixture_details(tmp_path, Api(), ids, KO, job="live")
    assert calls[-1][1]["ids"].split("-") == [str(i) for i in range(41, 46)]
    assert S.cached(tmp_path, "stats_41") is None


# --------------------------------------------------------------- GOAL API

class Http:
    def __init__(self, answers):
        self.answers, self.calls = answers, []

    def get(self, url, params=None, timeout=None, headers=None):
        self.calls.append(url)
        for key, (status, body) in self.answers.items():
            if key in url:
                return type("R", (), {"status_code": status, "json": lambda self, b=body: b, "headers": {}})()
        return type("R", (), {"status_code": 200, "json": lambda self: {"success": True, "data": []}})()


def test_goal_endpoint_families():
    assert S.goal_endpoint("/fixtures/date/2026-12-12") == "fixtures/date"
    assert S.goal_endpoint("/fixtures/abc/predictions") == "fixtures/predictions"
    assert S.goal_endpoint("/fixtures/abc/lineups") == "fixtures/lineups"
    assert S.goal_endpoint("/fixtures/abc") == "fixtures/detail"
    assert S.goal_endpoint("/h2h/a/b/stats") == "h2h/stats"


def test_goal_plan_refusal_switches_off_one_endpoint_not_the_provider(tmp_path):
    ledger = S.Ledger(tmp_path, KO, "live", {"goal_api": 50})
    refusal = {"success": False, "error": "x", "code": "x", "capability": "predictions", "upgrade": "x"}
    http = Http({"/predictions": (403, refusal)})
    goal = S.GoalApi("k", ledger, session=http)
    assert goal.get("/fixtures/abc/predictions") is None
    assert goal.ready and not ledger.blocked("goal_api")              # no provider-wide pause
    assert goal.get("/fixtures/abc/lineups") == {"success": True, "data": []}
    used = ledger.used("goal_api")
    assert goal.get("/fixtures/xyz/predictions") is None and ledger.used("goal_api") == used   # no request spent
    caps = ledger.capabilities("goal_api")
    assert caps["fixtures/predictions"]["state"] == "not_in_plan" and caps["fixtures/lineups"]["state"] == "working"
    ledger.save()
    again = S.Ledger(tmp_path, KO + timedelta(hours=1), "live", {"goal_api": 50})
    assert not again.available("goal_api", "fixtures/predictions")          # the rest of the UTC day
    assert S.Ledger(tmp_path, KO + timedelta(days=1), "live", {"goal_api": 50}).available("goal_api",
                                                                                          "fixtures/predictions")


def test_goal_403_without_capability_backs_off_exponentially(tmp_path):
    ledger = S.Ledger(tmp_path, KO, "live", {"goal_api": 50})
    goal = S.GoalApi("k", ledger, session=Http({"/fixtures": (403, None)}))
    goal.get("/fixtures/date/2026-12-20")
    first = S.V.utc(ledger.paused["goal_api"]) - KO
    ledger.resume("goal_api")
    goal.get("/fixtures/date/2026-12-20")
    second = S.V.utc(ledger.paused["goal_api"]) - KO
    assert first == S.QUOTA_PAUSE and second == 2 * S.QUOTA_PAUSE


def test_goal_day_list_is_read_past_300_until_the_wanted_game(tmp_path):
    ledger = S.Ledger(tmp_path, KO, "live", {"goal_api": 50})
    pages = []

    class PagedHttp:
        def get(self, url, params=None, timeout=None, headers=None):
            off = params["offset"]
            pages.append(off)
            data = [{"id": f"g{off + i}", "homeTeam": {"name": f"H{off + i}"}, "awayTeam": {"name": f"A{off + i}"},
                     "kickoff": KO.isoformat()} for i in range(100)]
            if off == 400:
                data[5] = {"id": "como", "homeTeam": {"name": "Como"}, "awayTeam": {"name": "Bologna"},
                           "kickoff": KO.isoformat()}
            body = {"success": True, "data": data, "pagination": {"hasMore": off < 800, "total": 823}}
            return type("R", (), {"status_code": 200, "json": lambda self: body})()

    goal = S.GoalApi("k", ledger, session=PagedHttp())
    want = {"home_team": "Como", "away_team": "Bologna", "kickoff_utc": KO.isoformat()}
    items = S.goal_fixtures(tmp_path, goal, KO.date().isoformat(), KO, want=want)
    assert pages == [0, 100, 200, 300, 400] and S.goal_match(items, want)["id"] == "como"
    # Fresh list that already holds the game: no further request.
    S.goal_fixtures(tmp_path, goal, KO.date().isoformat(), KO + timedelta(minutes=5), want=want)
    assert pages == [0, 100, 200, 300, 400]


# --------------------------------------------------------------- disagreement and identity

def test_outside_advice_is_kept_out_of_the_model_disagreement():
    ev = {"team_games": {"home": 120, "away": 130}, "injuries": {"found": True}, "lineups": {"found": False},
          "players": {}, "prediction": {"home": 0.1, "draw": 0.45, "away": 0.45}, "goal_api": {}}
    info = {"venue": True, "head_to_head": {"meetings_found": 4},
            "win_draw_win": {"market": {"home": 0.60}, "history": {"home": 0.55}, "venue": {"home": 0.49},
                             "elo": {"home": 0.63}, "prediction": {"home": 0.20}}}
    q = F.evidence_quality(ev, info)
    assert q["model_spread_home_win"] == pytest.approx(0.11) and q["outside_advice_spread_home_win"] == pytest.approx(0.40)
    kinds = [w["kind"] for w in q["warnings"]]
    assert "outside_advice_differs" in kinds and "model_disagreement" not in kinds


def test_model_identity_agrees_with_the_website():
    assert MI.is_production("big", "2026-12-12") and MI.is_production("big", "2027-01-05")
    assert not MI.is_production("big", "2026-12-11") and not MI.is_production("world", "2026-12-13")
    rec = MI.record_identity("big", "2026-12-13", F.VERSION)
    assert rec["role"] == "website_daily" and rec["prediction_version"] == F.VERSION


def test_research_approval_needs_both_ranges_above_zero(tmp_path):
    path = tmp_path / "v47_pro_five" / "v51" / "research.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"test": {"test_gain_vs_market": {"low_95": -0.001, "mean": 0.002},
                                         "walk_forward": {"low_95": 0.001}}}))
    assert MI.research_approval(tmp_path)["approved"] is False
    path.write_text(json.dumps({"test": {"test_gain_vs_market": {"low_95": 0.001}, "walk_forward": {"low_95": 0.002}}}))
    assert MI.research_approval(tmp_path)["approved"] is True


# --------------------------------------------------------------- grids and the five lines

def test_every_pooled_grid_is_a_valid_distribution():
    rng = np.random.default_rng(5)
    for _ in range(50):
        market = M.dc_matrix(*rng.uniform(0.3, 3.0, 2))
        comps = {c: M.dc_matrix(*rng.uniform(0.3, 3.0, 2)) for c in M.COMPONENTS}
        w = {"w_" + c: float(x) for c, x in zip(M.COMPONENTS, rng.uniform(0, 0.1, len(M.COMPONENTS)))}
        coefs = {"c_draw": float(rng.uniform(-0.3, 0.3)), "c_temp": float(rng.uniform(-0.3, 0.3))}
        q = M.combine(market, comps, w, {"miss_h": 0.5, "rest": 0.3}, {**coefs, "a_miss": -0.2, "c_rest": 0.1})
        chk = M.grid_check(q, tol=1e-9)
        assert chk["valid"], chk
        assert chk["home"] + chk["draw"] + chk["away"] == pytest.approx(1.0)
    bad = np.full((M.G, M.G), np.nan)
    assert M.grid_check(bad)["problems"] == ["non_finite", "sum nan"]


def test_high_scores_are_folded_into_the_grid_not_dropped():
    m = M.to_matrix({(0, 0): 0.5, (14, 2): 0.25, (3, 12): 0.25})
    assert m.sum() == pytest.approx(1.0) and m[10, 2] == pytest.approx(0.25) and m[3, 10] == pytest.approx(0.25)


def test_five_lines_are_the_five_most_likely_joint_outcomes():
    a, b = M.dc_matrix(1.6, 0.9), M.dc_matrix(1.1, 1.2)
    lines = M.five_lines(a, b, k=5)
    joint = sorted((a[h1, a1] * b[h2, a2] for h1 in range(M.G) for a1 in range(M.G)
                    for h2 in range(M.G) for a2 in range(M.G)), reverse=True)[:5]
    assert [x["joint_probability"] for x in lines] == pytest.approx(joint)
    assert len({(x["score1"], x["score2"]) for x in lines}) == 5
    assert sum(x["joint_probability"] for x in lines) == pytest.approx(sum(joint))


def test_provider_health_does_not_call_a_matching_only_provider_working(tmp_path):
    ledger = S.Ledger(tmp_path, KO, "live", {"goal_api": 50, "api_football": 50})
    ledger.success("goal_api", "fixtures/date")
    ledger.disable("goal_api", "fixtures/predictions", "http_403_plan")
    health = F.provider_health(ledger, {"api_football": True, "goal_api": True})
    assert health["goal_api"]["overall"] == "partial"
    assert health["goal_api"]["endpoints"]["fixtures/predictions"]["state"] == "not_in_plan"
    assert health["api_football"]["overall"] == "no_requests_today"


def test_provider_health_calls_a_paused_account_paused_not_unconfigured(tmp_path):
    ledger = S.Ledger(tmp_path, KO, "live", {"goal_api": 50, "api_football": 50})
    ledger.success("api_football", "/odds")
    pause = {"api_football": False, "goal_api": True, "api_football_paused": "account used 85% of its daily requests"}
    health = F.provider_health(ledger, pause)["api_football"]
    assert health["configured"] is True and health["overall"] == "paused_daily_limit"
    missing = F.provider_health(ledger, {"api_football": False, "goal_api": True})["api_football"]
    assert missing["configured"] is False and missing["overall"] == "not_configured"


def test_collection_reports_the_pause_when_the_account_is_nearly_used(tmp_path, monkeypatch):
    ledger = S.Ledger(tmp_path, KO, "live", {"goal_api": 50, "api_football": 50})
    monkeypatch.setattr(F, "_api_clients", lambda *a: (ledger, object(), None))
    monkeypatch.setattr(F.S, "account_status", lambda api: {"used_today": 7473, "limit_day": 7500})
    monkeypatch.setattr(F, "collect", lambda root, now, universes, weights, api, goal, report: None)
    out = F.freeze(root=tmp_path, now=KO, publish=False, environ={}, worldwide=False)
    assert out["api_football_paused"]
    assert out["collection_health"]["providers"]["api_football"]["overall"] == "paused_daily_limit"


def test_collection_does_not_call_a_refusing_account_working(tmp_path, monkeypatch):
    """19 Dec 2026, 19:26 UTC: the day's requests were gone and the status still said "working"."""
    ledger = S.Ledger(tmp_path, KO, "live", {"goal_api": 50, "api_football": 50})
    ledger.success("api_football", "/odds")
    monkeypatch.setattr(F, "_api_clients", lambda *a: (ledger, object(), None))
    monkeypatch.setattr(F, "collect", lambda root, now, universes, weights, api, goal, report: None)
    for account, overall in (({"error": "ProviderQuotaError"}, "quota_refused"),
                             ({"used_today": 10, "limit_day": 7500}, "working"), (None, "working")):
        monkeypatch.setattr(F.S, "account_status", lambda api, account=account: account)
        out = F.freeze(root=tmp_path, now=KO, publish=False, environ={}, worldwide=False)
        health = out["collection_health"]["providers"]["api_football"]
        assert health["overall"] == overall and health["configured"] is True


def test_player_impact_from_earlier_matches_only():
    games = [[f"m{i}", (KO - timedelta(days=4 + i)).isoformat(), "A", "Z", 1, 0, 39] for i in range(10)]
    games.append(["later", (KO + timedelta(days=1)).isoformat(), "A", "Z", 5, 0, 39])
    stats = {f"m{i}": {"players": {"A": [["9", "Striker", "Attacker", 90, 1, 0], ["4", "Back", "Defender", 90, 0, 0]]}}
             for i in range(10)}
    stats["later"] = {"players": {"A": [["4", "Back", "Defender", 90, 9, 9]]}}
    hist = S.players_from_matches(stats, games, "A", KO)
    assert hist["games"] == 10
    rows = {p["id"]: p for p in hist["players"]}
    assert rows["9"]["goals"] == 10 and rows["4"]["goals"] == 0 and rows["4"]["minutes"] == 900
    imp = S.player_impact(hist["players"], {"9"})
    assert imp["attack_share_missing"] == 1.0 and imp["defence_share_missing"] == 0.0


def test_website_shows_plain_warnings_never_a_chance():
    import matchday_site
    q = {"warnings": [{"kind": "lineups_unconfirmed"}, {"kind": "outside_advice_differs", "home_win_spread": 0.4},
                      {"kind": "model_disagreement"}, {"kind": "unknown"}]}
    out = matchday_site._warnings(q)
    assert out == ["Line-ups not confirmed", "Outside tips differ (not used)"]
    assert not any("%" in w for w in out) and matchday_site._warnings({}) == []


def test_statistics_backfill_has_its_own_budget_and_reaches_every_day(tmp_path, monkeypatch):
    import v51_research as R
    rows = [{"day": d, "big": b, "kickoff_utc": f"{d}T19:00:00+00:00", "teams": [f"{d}{b}h", f"{d}{b}a"],
             "league_id": 39, "fixture_id": f"{d}{b}"} for d in ("2026-11-20", "2026-11-21", "2026-12-05")
            for b in (True, False)]
    spread = R.spread_by_day(rows)
    assert [r["day"] for r in spread[:3]] == ["2026-11-20", "2026-11-21", "2026-12-05"]   # each day before any repeats
    assert all(r["big"] for r in spread[:3])
    assert S.limits("stats", {})["api_football"] == 600 and S.limits("stats", {"V51_STATS_REQUESTS": "50"})["api_football"] == 50
    seen = []

    def details(root, api, ids, now, job="research", max_requests=None):
        seen.append((len(list(ids)), max_requests))
        return {"requests": 1, "games": 20, "with_xg": 15}
    monkeypatch.setattr(R.S, "fixture_details", details)
    monkeypatch.setattr(R.S, "account_status", lambda api: {"used_today": 100, "limit_day": 7500})
    monkeypatch.setattr(R.S, "recent_game_ids", lambda root, team, before, n, leagues: [f"{team}{i}" for i in range(n)])
    ledger = S.Ledger(tmp_path, KO, "stats", S.limits("stats", {"V51_STATS_REQUESTS": "40"}))
    api = S.ApiFootball("k", ledger, request=lambda *a, **k: [])
    report = {"errors": []}
    R.statistics_backfill(tmp_path, rows, KO, api, report)
    assert seen and seen[0][1] == 40 and report["statistics_backfill"]["with_xg"] == 15
    # A busy account (60% of its day used) stops the back-fill before any request.
    monkeypatch.setattr(R.S, "account_status", lambda api: {"used_today": 5000, "limit_day": 7500})
    report2 = {"errors": []}
    R.statistics_backfill(tmp_path, rows, KO, api, report2)
    assert report2["statistics_backfill"]["stopped"] == "account_daily_allowance_share_reached"


def test_only_actual_xg_sample_receipts_are_frozen(tmp_path):
    import v63_evidence as inputs
    games, stats = _xg_world()
    info = M.xg_rates(games, stats, M.fit_strength(games, KO), "A", "B", KO)
    assert set(info["fixtures"]["h"]) == {f"h{i}" for i in range(12)}
    assert set(info["fixtures"]["a"]) == {f"w{i}" for i in range(12)}
    early, late = (CUT - timedelta(minutes=5)).isoformat(), (CUT + timedelta(minutes=5)).isoformat()
    rows = {key: {"at": early, "sha256": "a"*64} for key in stats}
    rows["unused"] = {"at": late, "sha256": "c"*64}
    model = {"info": {"xg_provider": info}, "evidence": {"xg_receipts": rows}}
    measured = lambda: inputs.states(model, CUT)["inputs"]["measured_xg"]
    assert measured()["received_at_utc"] == early and measured()["receipts_verified"]
    assert set(measured()["receipts"]) == set(stats)
    rows["h0"]["at"] = late
    assert not measured()["receipts_verified"] and measured()["received_at_utc"] is None
    del rows["h0"]
    assert not measured()["receipts_verified"]


def test_xg_receipt_stays_with_the_version_known_by_cutoff(tmp_path):
    ko = (KO - timedelta(days=3)).isoformat()
    S._write(S.base(tmp_path) / "cache_live" / "team_A_2026.json",
             {"fetched_at_utc": (KO - timedelta(days=2)).isoformat(), "games": [["33", ko, "A", "B", 1, 0, 39]], "names": {}})
    early = (CUT - timedelta(hours=1)).isoformat()
    fx = {"fixture_id": "99", "kickoff_utc": KO.isoformat(), "home_team_id": "A", "away_team_id": "B"}
    for when, value in [(early, 1.), (CUT + timedelta(minutes=5), 2.)]:
        S.store_statistics(tmp_path, "33", {"teams": {"home": {"xg": value}, "away": {"xg": .5}}}, when, "live")
    ev = S.evidence(tmp_path, fx, CUT)
    assert ev["xg_receipts"]["33"]["at"] == early
    assert ev["stats"]["33"]["home"]["xg"] == 1.
    assert S.evidence(tmp_path, fx, CUT + timedelta(minutes=6))["xg_receipts"] != ev["xg_receipts"]
    assert not S.evidence(tmp_path, fx, CUT, backfilled=True)["xg_receipts"]
