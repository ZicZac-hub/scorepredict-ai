"""Check live capacity, new-league discovery, point-in-time prices and isolation."""
from copy import deepcopy
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import pytest

import v47_pro_five as V
import v51_sources as S
import v51_full_evidence as F
import v52_coverage as C
import v52_live as live


pytestmark = pytest.mark.v52_site

NOW = V.utc("2026-12-17T16:00:00Z")
KO = NOW+timedelta(hours=4)
DATE = KO.date().isoformat()
LEAD = timedelta(hours=1)


def fixture(fid=72):
    return {"fixture": {"id": fid, "date": KO.isoformat(), "status": {"short": "NS"}},
            "league": {"type": "League", "id": 456, "season": 2026,
                       "country": "Portugal", "name": "Liga"},
            "teams": {"home": {"name": "Alpha", "id": 1}, "away": {"name": "Beta", "id": 2}}}


def prices(n=4):
    f = fixture()
    f["update"] = NOW.isoformat()
    f["bookmakers"] = [dict(name=f"Book {i}", bets=[dict(name="Correct Score", values=[
        dict(value=f"{h}-{a}", odd="12") for h in range(4) for a in range(4)])]) for i in range(n)]
    return f


class Discovery(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.ledger = S.Ledger(self.root, NOW, "live", dict(api_football=800))
        self.account = dict(active=True, limit_day=7500, used_today=3721)
        self.page = prices()
        self.stale = False
        self.calls = []
        self.page_number = 1
        self.api = S.ApiFootball("test", self.ledger, self.request, max_calls=60, cycle_reserve=16, reserve=80)

    def request(self, key, endpoint, params, **kwargs):
        self.calls.append((endpoint, params))
        data = []
        if params.get("date") == DATE:
            data = [self.page] if endpoint == "/odds" else [fixture()]
        return dict(data=data, metadata=dict(fetched_at_utc=NOW.isoformat(), provider="API-Football",
                    stale=self.stale, paging=dict(current=self.page_number, total=1)))

    def run_sweep(self):
        with patch.object(S, "team_history", return_value=([], {}, 0)):
            return C.collect(self.root, self.api, NOW, LEAD)

    def test_default_budget_expands_but_preserves_account_and_local_limits(self):
        self.ledger.counts["api_football"] = 734
        result = C.live_allowance(self.ledger, self.account, .85)
        self.assertEqual((result["base"],result["effective"]), (800,2400))
        self.assertTrue(self.ledger.take("api_football", 80))
        for base, current, expected in ((800, 6200, 910), (800, 6375, 735), (750, 1000, 750), (0, 500, 0)):
            self.ledger.limit["api_football"] = base
            result = C.live_allowance(self.ledger, dict(self.account, used_today=current), .85)
            self.assertEqual(result["effective"], expected)
        for account in (None, {}, dict(self.account, active=False), dict(self.account, used_today="N/A")):
            self.ledger.limit["api_football"] = 800
            self.assertFalse(C.live_allowance(self.ledger, account, .85)["can_expand"])

    def test_busy_regular_collector_leaves_daily_and_cycle_capacity(self):
        self.ledger.counts["api_football"] = 734
        allowance = C.live_allowance(self.ledger, self.account, .85)
        with C.reserve_discovery(self.api, allowance):
            for _ in range(60):
                self.api.get("/fixtures", {})
            self.assertEqual(self.api.calls,32)
        self.assertEqual((self.api.reserve,self.api.cycle_reserve), (80,16))
        with patch.object(S, "team_history", return_value=([], {}, 0)):
            report = C.collect_reserved(self.root, self.api, NOW, LEAD, allowance)
        self.assertEqual(report["four_sources"],1)
        self.assertEqual(allowance["discovery_used"],report["total_requests"])
        self.assertLessEqual(self.api.calls,44)
        self.ledger.save()
        again = S.Ledger(self.root, NOW, "live", dict(api_football=800))
        self.assertEqual(again.discovery_calls,report["total_requests"])
        self.assertEqual(again.used("api_football"),734+self.api.calls)
        tomorrow = S.Ledger(self.root,NOW+timedelta(days=1),"live",dict(api_football=800))
        self.assertEqual(tomorrow.discovery_calls,0)

    def test_limits_both_background_tasks_and_keeps_priority(self):
        self.ledger.counts["api_football"] = 2317
        self.ledger.discovery_calls = 798
        allowance = C.live_allowance(self.ledger, self.account, .85)
        with C.reserve_discovery(self.api, allowance):
            for _ in range(5):
                self.api.get("/fixtures", {})
            self.assertEqual(self.api.calls,1)
        C.collect_reserved(self.root, self.api, NOW, LEAD, allowance)
        # The last requests go to the fixture list alone; prices and team data stop before it.
        self.assertEqual([c[0] for c in self.calls if c[1].get("date")],["/fixtures","/fixtures"])
        self.assertEqual(self.ledger.discovery_calls,800)
        self.assertEqual(self.ledger.used("api_football"),2320)
        self.assertFalse(C.collect_reserved(self.root,self.api,NOW,LEAD,allowance)["requests"])
        self.assertFalse(allowance["can_expand"])
        self.assertIsNone(self.api.get("/fixtures", {}))
        self.api.priority = True
        self.api.get("/fixtures", {})
        self.assertEqual(self.ledger.used("api_football"),2321)

    def test_rechecks_after_priority_and_restores_on_error(self):
        self.ledger.counts["api_football"] = 2319
        allowance = C.live_allowance(self.ledger, self.account, .85)
        with C.reserve_discovery(self.api, allowance):
            self.api.priority = True
            self.api.get("/fixtures", {})
            self.api.priority = False
        self.assertEqual(C.collect_reserved(self.root,self.api,NOW,LEAD,allowance)["requests"],0)
        self.assertFalse(allowance["can_expand"])
        self.ledger.counts.clear()
        self.ledger.limit["api_football"] = 800
        allowance = C.live_allowance(self.ledger, self.account, .85)
        def broken(*args, **kwargs):
            self.api.get("/fixtures", {})
            raise ValueError("page error")
        with patch.object(C, "collect", broken), self.assertRaises(ValueError):
            C.collect_reserved(self.root,self.api,NOW,LEAD,allowance)
        self.assertEqual(self.api.reserve,80)
        self.assertEqual(self.ledger.discovery_calls,1)
        with self.assertRaises(ValueError), C.reserve_discovery(self.api, allowance):
            raise ValueError("ordinary error")
        self.assertEqual((self.api.reserve,self.api.cycle_reserve),(80,16))

    def test_extra_does_not_spend_regular_allocation(self):
        self.ledger.discovery_calls = 799
        self.ledger.counts["api_football"] = 500
        allowance = C.live_allowance(self.ledger, self.account, .85)
        C.collect_reserved(self.root, self.api, NOW, LEAD, allowance)
        self.assertEqual(self.api.calls,1)
        self.assertEqual(self.ledger.discovery_calls,800)
        self.assertIsNotNone(self.api.get("/fixtures", {}))
        for base in (0, 780, 1000):
            self.ledger.limit["api_football"] = base
            cap = C.live_allowance(self.ledger, self.account, .85)
            self.assertFalse(cap["can_expand"])
            with C.reserve_discovery(self.api,cap):
                self.assertEqual((self.api.reserve,self.api.cycle_reserve),(80,16))

    def test_new_qualified_game_only_on_individual_board(self):
        report = self.run_sweep()
        self.assertEqual((report["four_sources"],report["prices_saved"]), (1,1))
        self.assertEqual(len(list(C.rows(self.root, NOW, set()))), 1)
        self.assertFalse(list(C.rows(self.root, NOW-timedelta(seconds=1), set())))
        self.assertFalse(list(C.rows(self.root, NOW, {"72"})))
        self.assertFalse(V.candidate_rows(self.root, NOW))
        slate = live.Slates(self.root, worldwide=True)
        with patch.object(slate, "model", return_value={"core_evidence":True}):
            for _ in range(2):
                self.assertEqual([r["forecast"]["fixture_id"] for r in slate.all_rows_at(NOW)], ["72"])
            self.assertFalse(slate.rows_at(NOW)["world"])
            self.assertFalse(slate.rows_at(NOW)["big"])
        self.assertFalse(live.Slates(self.root, worldwide=False).all_rows_at(NOW))
        other = live.Slates(self.root, worldwide=True)
        with patch.object(other,"model",return_value={"core_evidence":False}):
            self.assertFalse(other.all_rows_at(NOW))
        self.assertEqual(self.run_sweep()["requests"], 0)

    def test_fixture_without_inline_type_uses_directory_and_retries_old_empty_dates(self):
        original = self.request
        def provider(key, endpoint, params, **kwargs):
            env = original(key, endpoint, params, **kwargs)
            if endpoint == "/leagues":
                self.assertEqual(params, {"current": "true"})
                env["data"] = [{"league": {"id": 456,"type": "League"}},
                               {"league": {"id": 457,"type": "Cup"}}]
            if endpoint == "/fixtures":
                game = fixture()
                del game["league"]["type"]
                game["fixture"]["date"] = params["date"] + "T20:00:00+00:00"
                if params["date"] != DATE:
                    game["fixture"]["id"] += 50
                env["data"] = [game]
            return env
        self.api.request = provider
        old = NOW-timedelta(minutes=10)
        S._write(C._base(self.root)/"cursor"/(DATE+".json"),
                 dict(received=old.isoformat(), done=True, page=1))
        report = self.run_sweep()
        self.assertEqual((report["prices_saved"],report["four_sources"]), (1,1))
        self.assertEqual(sum(ep == "/leagues" for ep, _ in self.calls),1)
        state = report["dates"][DATE]
        self.assertEqual((state["raw_fixtures"],state["missing_type"],state["directory_ids"]),(1,1,2))
        self.assertEqual((state["listed"],state["matching_rows"],state["prices_saved"]), (1,1,1))
        self.assertFalse(list(C.rows(self.root,old,set())))
        self.assertTrue(list(C.rows(self.root,NOW,set())))
        self.assertEqual(self.run_sweep()["dates"][DATE]["prices_saved"],1)

    def test_unknown_cup_and_conflicting_types_cannot_enter(self):
        game = fixture()
        del game["league"]["type"]
        def accepted(types, item=game):
            return C._catalog([item],DATE,NOW,set(),types)
        self.assertFalse(accepted({}))
        self.assertFalse(accepted({"456": "Cup"}))
        self.assertFalse(accepted({"456": "Cup"},fixture()))
        types = C._league_types([None, {}, {"league": {"id":456,"type":"League"}},
                                 {"league":{"id":"456","type":"Cup"}},
                                 {"league":{"id":456,"type":"League"}}])
        self.assertFalse(accepted(types))
        self.assertTrue(accepted({"456":"League"}))

    def test_unavailable_directory_retries_instead_of_saving_an_empty_sweep(self):
        def provider(key, endpoint, params, **kwargs):
            env = self.request(key,endpoint,params,**kwargs)
            if endpoint == "/fixtures" and env["data"]:
                del env["data"][0]["league"]["type"]
            return env
        self.api.request = provider
        result = self.run_sweep()
        self.assertTrue(result["directory_unavailable"])
        self.assertEqual([ep for ep,_ in self.calls], ["/fixtures","/leagues"])
        cursor = S._read(C._base(self.root)/"cursor"/(DATE+".json"))
        self.assertIn("retry",cursor)
        self.assertNotIn("done",cursor)
        self.assertEqual(self.run_sweep()["requests"],0)
        self.assertFalse(list(C.rows(self.root,NOW,set())))

    def test_directory_outage_does_not_pause_prices_for_an_existing_list(self):
        self.page_number = 4
        self.run_sweep()
        other = (NOW + timedelta(days=1)).date().isoformat()
        def provider(key, endpoint, params, **kwargs):
            env = self.request(key,endpoint,params,**kwargs)
            if endpoint == "/fixtures":
                item = fixture()
                del item["league"]["type"]
                env["data"] = [item]
            return env
        self.api.request = provider
        self.page_number = 1
        cursor = C._base(self.root)/"cursor"
        state = S._read(cursor/(DATE+".json"))
        state.pop("retry")
        S._write(cursor/(DATE+".json"),state)
        (cursor/(other+".json")).unlink()
        with patch.object(C,"_dates",return_value=[other,DATE]):
            report = self.run_sweep()
        self.assertTrue(report["directory_unavailable"])
        self.assertEqual(report["prices_saved"],1)

    def test_reject_ineligible_or_conflicting_identity(self):
        good = fixture()
        for update in (dict(league=dict(good["league"],type="Cup")),
                       dict(fixture=dict(good["fixture"],status={"short":"FT"})),
                       dict(teams=dict(good["teams"],away={"name":"Beta U21","id":2})),
                       dict(teams=dict(good["teams"],away={"name":"Beta","id":1}))):
            self.assertFalse(C._catalog([dict(good,**update)],DATE,NOW,set()))
        other = deepcopy(good)
        other["teams"]["home"]["id"] = 444
        self.assertFalse(C._catalog([good,other],DATE,NOW,set()))
        self.assertFalse(C._catalog([good],DATE,NOW,{"72"}))

    def test_late_wrong_team_wrong_competition_and_stale_quotes(self):
        pool = C._catalog([fixture()], DATE, NOW, set())
        for item, instant in [(prices(),KO-LEAD), (dict(prices(),league={"id":879}),NOW),
                              (dict(prices(),teams={"away":{"id":333}}),NOW)]:
            self.assertEqual(C._store(self.root,[item],pool,{"fetched_at_utc":NOW.isoformat()},instant,LEAD,{}),0)
        self.stale = True
        self.assertFalse(self.run_sweep()["prices_saved"])
        self.assertFalse(list(C.rows(self.root,NOW,set())))

    def test_four_distinct_sources_required(self):
        self.page["bookmakers"][-1]["name"] = " BOOK 0 "
        report = self.run_sweep()
        self.assertEqual(report["four_sources"], 0)
        self.assertFalse(live.Slates(self.root,worldwide=True).all_rows_at(NOW))

    def test_no_request_from_reserve_or_priority(self):
        self.ledger.counts["api_football"] = 720
        self.assertEqual(self.run_sweep()["requests"],0)
        self.ledger.counts.clear()
        self.api.priority = True
        self.assertEqual(self.run_sweep()["requests"],0)
        self.assertFalse(self.calls)

    def test_bad_page_retries_later_without_advancing(self):
        self.page_number = 4
        self.assertEqual(self.run_sweep()["failures"],1)
        self.assertEqual(self.run_sweep()["requests"],0)
        state = S._read(C._base(self.root)/"cursor"/(DATE+".json"))
        self.assertEqual(state["page"],1)
        self.assertFalse(state["done"])

    def test_genuine_lock_and_later_regulation_result_required(self):
        import v52_double_calibration as double

        def provider(key, endpoint, params, **kwargs):
            if endpoint == "/fixtures" and "team" in params:
                games = []
                team = params["team"]
                if params["season"] == 2026:
                    for i in range(40):
                        opponent = 100+i%8
                        left, right = (team, opponent) if i%2 else (opponent, team)
                        game = fixture(team*1000+i)
                        game["fixture"].update(date=(NOW-timedelta(days=4*i+3)).isoformat(),
                                               status={"short":"FT"})
                        game["teams"]["home"]["id"] = left
                        game["teams"]["away"]["id"] = right
                        game.update(goals=dict(home=2, away=1), score={"fulltime":dict(home=2, away=1)})
                        games.append(game)
                return dict(data=games)
            return self.request(key, endpoint, params, **kwargs)
        self.api.request = provider
        self.assertEqual(C.collect(self.root, self.api, NOW, LEAD)["four_sources"], 1)
        at = KO-LEAD
        with patch.object(F, "lock_minutes", return_value=60):
            slate = live.Slates(self.root, worldwide=True, minutes=60)
            report = live.E.board(self.root, at, lambda: at, {}, 60, slates=slate)
            self.assertEqual(report["locked_now"],1)
            self.assertEqual(live.E.board(self.root,at,lambda: at,{},60,slates=slate)["locked_now"],0)
            after = KO+timedelta(hours=2)
            final = dict(provider="API-Football",fixture_id="72",home_team_id="1",away_team_id="2",
                         status="FT",kickoff_utc=KO.isoformat(),verified_at_utc=after.isoformat(),
                         home_goals=2,away_goals=0,score_basis="regulation")
            finals = {("API-Football","72"):final}
            for when, day, n in ((KO,"2026-12-19",0),(after,"2026-12-18",0),(after,"2026-12-19",1)):
                games = live.E.grade_games(self.root,when,finals,from_day="0000")
                self.assertEqual(len(games),1)
                rows,_,_ = double.assess(games,finals,day,when)
                self.assertEqual(len(rows),n)
