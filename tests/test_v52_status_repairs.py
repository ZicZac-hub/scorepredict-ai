"""Regressions for official settlement, evidence collection and readiness."""
from contextlib import redirect_stdout
from datetime import timedelta
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

import matchday_site as site
import v47_pro_five as V
import v47_worldwide as pool
import v50_big_games as big
import v51_full_evidence as F
import v51_settle as settle
import v51_sources as S
import v52_7_monitor as monitor
import v52_failures as diagnostics
import v52_live as live
import website_prediction_archive as archive
import website_routing as route

NOW = V.utc("2026-12-17T14:00:00Z")
DAY = "2026-12-18"


def row(n, minutes, sources=4):
    f = dict(fixture_id=str(n), kickoff_utc=(NOW+timedelta(minutes=minutes)).isoformat(),
             home_team_id=2*n, away_team_id=2*n+1, home_team="Team A", away_team="Team B",
             competition="League", league_id=233)
    return dict(forecast=f, market=dict(bookmakers=list("abcd")[:sources]), exact_pool=True)


class StatusTests(unittest.TestCase):
    def setUp(self):
        # The shared legacy suite defaults to the older website until 9999.
        # Exercise the actual December routing in both test runners.
        routing = patch.object(route, "V52_FROM_DAY", "2026-12-14")
        routing.start()
        self.addCleanup(routing.stop)
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = live.base_dir(self.root) / "status.json"
        self.path.parent.mkdir(parents=True)

    def doubles(self, at, finals=None):
        return site._v51_doubles(self.root, self.root/V.OUT_NAME, live.E, at, finals or {}, V, big,
                                 series=route.V52_BIG, sub="v52", reports={},
                                 outcome_folder=live.OUTCOME_DIR)[DAY]

    def test_senior_identity_does_not_open_reserve_or_youth_matches(self):
        f = dict(home_team="Willem II", home_team_id="195", away_team="Ajax", competition="DED")
        self.assertTrue(pool.exact_score_pool(f))
        for case in (dict(home_team_id=999), dict(away_team="Ajax II"), dict(competition="U21"),
                     dict(competition="Other League"), dict(home_team="Another II")):
            self.assertFalse(pool.exact_score_pool({**f, **case}))

    def test_duplicate_sources_cannot_qualify(self):
        r = row(1, 90)
        self.assertTrue(F.score_neutral_leg(r))
        r["market"]["bookmakers"] = [0, 1, 2, 3]
        self.assertTrue(F.score_neutral_leg(r))
        r["market"]["bookmakers"] = ["a", "B", "a ", " b", "7", None, "", 7, True]
        self.assertFalse(F.score_neutral_leg(r))

    def test_too_late_for_lock_does_not_crowd_out_other_matches(self):
        rows = [row(i, 30) for i in range(12)] + [row(21, 60), row(22, 100), row(23, 90, 3)]
        extra = []
        with patch.object(V, "candidate_rows", return_value=rows), patch.object(F, "lock_minutes", return_value=60), \
                patch.object(F, "_concentration", return_value=1):
            picks = F._candidates(self.root, NOW, score_neutral=True, background=extra)["world"][DAY]
        self.assertEqual(picks[:2], rows[12:14])
        self.assertEqual(extra, rows[13:])
        self.assertNotIn(rows[14], picks)

    def test_no_background_spend_from_reserve_or_after_cutoff(self):
        api = SimpleNamespace(ready=True, priority=True)
        rows = [row(1, 50), row(2, 120)] + [row(n, 90, 3) for n in range(3, 7)]
        report = dict(new_lists=0, odds_refreshed=0, errors=[])
        with patch.object(S, "refresh_odds", return_value=True) as odds, \
                patch.object(S, "team_history", return_value=([], {}, 1)) as history:
            def run():
                F._cover_upcoming(self.root, NOW, timedelta(hours=1), rows, set(), api, report)
            run()
            self.assertFalse(odds.called or history.called)
            api.priority = False
            run()
            self.assertEqual(report["new_lists"], 2)
            self.assertEqual(report["odds_refreshed"], 2)
            self.assertEqual({call.args[3] for call in history.call_args_list}, {4, 5})
            self.assertEqual(report["errors"], [])

    def test_only_games_with_shot_data_enter_conversion(self):
        games = [[1, "2026-10-01", 1, 2, 4, 0], [2, "2026-11-01", 1, 3, 1, 0]]
        stats = {"2": {"teams": {"home": {"shots_on_target": 4}, "away": {"shots_on_target": 3}}}}
        recent = S.team_profile(games, 1, NOW, stats=stats, windows=[5])["last_5"]
        self.assertEqual(recent["conversion_per_shot_on_target"], .25)
        self.assertEqual(recent["games_missing_shots_on_target"], 1)

    def test_receipt_required_and_later_correction_not_backdated(self):
        f = row(1, 60)["forecast"]
        observed = NOW + timedelta(hours=3)
        data = dict(f, status="FT", provider="API-Football", score_basis="regulation", home_goals=1, away_goals=0)
        def result():
            return settle.leg_state(self.root, f, NOW, {("API-Football", "1"): data}, observed)
        self.assertEqual(result()["reason"], "missing_receipt")
        data["verified_at_utc"] = observed.isoformat()
        self.assertEqual(result()["score"], "1-0")
        data["corrected_at_utc"] = (observed+timedelta(seconds=1)).isoformat()
        self.assertEqual(result()["reason"], "later_correction")

    def test_blockers_are_simultaneous_and_snapshot_has_a_date(self):
        gate = dict(training_games=185, training_days=5, fit_games=142, validation_games=41,
                    minimum_games=200, minimum_days=5, minimum_fit=100, minimum_validation=50,
                    qualified=False, target_sydney_day=DAY, as_of=NOW.isoformat(),
                    all_games_control=dict(status="chronological_gate_failed", validation_gain_vs_v52=-.001))
        problems = monitor.blockers(gate)
        self.assertEqual({p["check"] for p in problems},
                         {"training_games", "validation_games", "validation_gain_vs_v52"})
        report = {"record": {"v527_readiness": {"next_day_as_of_now": gate}}}
        view = site._review(report, DAY, NOW, V)
        self.assertTrue(view["accuracy_short"])
        self.assertFalse(view["eligible"])
        self.assertIsNone(site._review(report, DAY, NOW-timedelta(seconds=1), V))
        self.assertIsNone(site._review(report, "2026-12-19", NOW, V))
        self.assertTrue(site._review(report, DAY, NOW+timedelta(hours=2), V)["delayed"])

    def test_preview_expiry_never_proves_missed_lock(self):
        preview = dict(fixtures=[row(n, 60)["forecast"] for n in (1, 2)])
        item = dict(status="preview", preview=preview, locks_at_utc=NOW.isoformat())
        self.path.write_text(json.dumps(dict(scan=dict(days={DAY:item}, grace_minutes=0))))
        self.assertEqual(self.doubles(NOW)["status"], "locking")
        expired = self.doubles(NOW+timedelta(seconds=1))
        self.assertEqual(expired["status"], "awaiting_decision")
        self.assertFalse(expired["locked"] or expired["lines"])

    def test_daily_and_archive_agree_before_kickoff_and_after_finals(self):
        legs = [row(n, 60*n)["forecast"] for n in (1, 2)]
        lines = [dict(score1=f"{n//2}-0", score2=f"{n%2}-0", first_probability=.1,
                      second_probability=.1, joint_probability=.01) for n in range(10)]
        rec = dict(sydney_date=DAY, fixtures=legs, predicted_at_utc=NOW.isoformat(), official=True,
                   v525_primary=dict(status="v525_primary"), five=dict(lines=lines[:5], estimated_coverage=.05),
                   ten=dict(lines=lines, estimated_coverage=.1))
        rec["record_sha256"] = V.digest(rec)
        path = self.root/V.OUT_NAME/live.SET_DIR/(DAY+".json")
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(rec))
        finals = {}
        for n, f in enumerate(legs):
            finals[("API-Football", f["fixture_id"])] = dict(f, status="FT", provider="API-Football",
                verified_at_utc=(NOW+timedelta(hours=3+n)).isoformat(), score_basis="regulation",
                home_goals=0, away_goals=0)
        for hours, state, won in [(0, "locked", None), (3, "pending", None), (4, "verified", True)]:
            at = NOW+timedelta(hours=hours)
            item = self.doubles(at, finals)
            saved = archive.archive(self.root, now=at, finals=finals)["rows"]
            five = next(r for r in saved if r["official"] and r["kind"] == "Exact five")
            self.assertEqual(five["model"], "V52.5")
            self.assertEqual((item["status"], item["won5"]), (state, won))
            self.assertEqual((five["status"], five["hit"]), (state, won))
            if hours == 0:
                self.assertEqual(item["games"][0]["progress"], "Kickoff pending")

    def test_failed_scan_keeps_timestamp_and_publishes_delayed_state(self):
        previous = dict(checked_at_utc=NOW.isoformat(), days={})
        self.path.write_text(json.dumps(dict(scan=previous)))
        with patch.object(V, "ROOT", self.root), patch("sys.argv", ["v52_live.py"]), \
                patch.dict("os.environ", {"V52_ENABLED":"true"}), redirect_stdout(StringIO()), \
                patch.object(live, "freeze", side_effect=ValueError("provider data")), \
                patch.object(live, "evaluate", return_value={"five": {"verified": 4}}):
            with self.assertRaises(SystemExit):
                live.main()
        result = json.loads(self.path.read_text())
        self.assertEqual(result["scan"], previous)
        self.assertEqual(result["cycle"]["errors"], {"scan":"ValueError"})
        self.assertEqual(result["record"]["five"]["verified"], 4)

    def test_a_long_shot_is_not_a_missing_score_and_overflow_is_not_exact(self):
        grid = np.ones((11, 11))
        grid[1, 2] = .1
        grid[10, 0] = 2
        leg = dict(v52_grid=(grid/grid.sum()).tolist())
        rec = dict(fixtures=[leg, leg])
        result = diagnostics.analyse(rec, ["1-2", "0-0"])
        self.assertIn("score_present_low_probability", result["categories"])
        self.assertNotIn("score_omitted_from_distribution", result["categories"])
        self.assertEqual(result["legs"][1]["rank"], 1)
        result = diagnostics.analyse(rec, ["10-0", "0-0"])
        self.assertIn("score_in_folded_tail", result["categories"])
        self.assertIsNone(result["legs"][0]["probability"])
        self.assertEqual(result["combination"], {})

    def test_missing_receipt_rechecks_only_matching_final_and_keeps_original(self):
        import exact_five_history
        import website_fast_results as fast
        f = row(1, 60)["forecast"]
        frozen = self.root/V.OUT_NAME/live.SET_DIR/(DAY+".json")
        frozen.parent.mkdir(parents=True)
        frozen.write_text(json.dumps(dict(fixtures=[f])))
        saved = self.root/V.OUT_NAME/"results"/"1.json"
        saved.parent.mkdir(parents=True)
        prior = dict(f, status="FT", provider="API-Football", score_basis="regulation",
                     home_goals=1, away_goals=0, evidence_version=2)
        saved.write_text(json.dumps(prior))
        checked = NOW + timedelta(hours=4)
        teams = {"home":{"id":2, "name":"Team A"}, "away":{"id":3, "name":"Team B"}}
        response = {"fixture": {"id":1, "date":f["kickoff_utc"], "status":{"short":"FT"}},
                    "teams":teams, "score":{"fulltime":{"home":2, "away":0}}}
        def request(*args, **kwargs):
            return {"data":[None, {"fixture":"invalid"}, response]}
        def collect():
            return fast.collect(self.root, now=checked, key="test", request=request)
        self.assertEqual(collect()["stored"], 0)
        receipts = self.root/V.OUT_NAME/"result_receipts"
        self.assertFalse(list(receipts.glob("*.json")))
        response["score"]["fulltime"]["home"] = 1
        self.assertEqual(collect()["stored"], 1)
        self.assertEqual(json.loads(saved.read_text()), prior)
        self.assertEqual(collect()["checked"], 0)
        finals = V._results(self.root)
        self.assertEqual(exact_five_history.Results(self.root).get(("API-Football","1"))["verified_at_utc"],
                         checked.isoformat())
        self.assertEqual(settle.leg_state(self.root, f, NOW, finals, checked)["score"], "1-0")
        self.assertEqual(settle.leg_state(self.root, f, NOW, finals, checked-timedelta(seconds=1))["state"],
                         "pending")

        # A confirmed correction needs a new matching receipt and cannot
        # erase the first provider confirmation.
        mutations = self.root/V.OUT_NAME/"result_corrections"
        mutations.mkdir()
        changed = checked + timedelta(minutes=30)
        correction = {"from":"1-0", "to":"2-0", "confirmed_at_utc":changed.isoformat()}
        (mutations/"1.json").write_text(json.dumps(dict(fixture_id="1", history=[correction])))
        self.assertEqual(collect()["stored"], 0)
        response["score"]["fulltime"]["home"] = 2
        self.assertEqual(collect()["stored"], 0)
        checked = changed+timedelta(minutes=1)
        self.assertEqual(collect()["stored"], 1)
        self.assertEqual(len(list(receipts.glob("*.json"))), 2)
        self.assertEqual(collect()["checked"], 0)
        self.assertEqual(settle.leg_state(self.root, f, NOW, V._results(self.root), checked)["score"], "2-0")
        self.assertEqual(json.loads(saved.read_text()), prior)

    def test_verified_leg_limits_live_combinations(self):
        import live_board
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        games = [dict(id=str(i), ko=now.isoformat()) for i in range(2)]
        daily = dict(lines=[["1-0", 0, "1-1"], ["0-0", 0, "1-1"]],
                     games=games, finals=["1-0", None], status="pending")
        with patch.object(live_board, "scores", return_value={"0":{"score":"0-0"}, "1":{"score":"1-0"}}):
            site._attach_live([], [], [], [daily], now)
        self.assertEqual(daily["live_lines_possible"]["five"], 1)
        self.assertNotIn("live", games[0])
        self.assertEqual(daily["status"], "pending")
