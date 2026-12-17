"""Tests for the pending count, fast publishing and the saved alternative pairs."""
from copy import deepcopy
from pathlib import Path
import unittest

import numpy as np

import matchday_site as site
import v47_pro_five as V
import v51_settle as settle
import v52_7_monitor as monitor


DAY = "2026-12-18"
LOCK = "2026-12-16T14:00:00Z"
ISSUED = "2026-12-16T14:03:00Z"
KICK = "2026-12-16T15:00:00Z"
NOW = V.utc("2026-12-17T14:30:00Z")


def pending(fid):
    fixture = dict(fixture_id=str(fid), provider="API-Football", competition="Premier League",
                   home_team="East", away_team="West", kickoff_utc=KICK,
                   prices_observed_utc=LOCK, bookmakers=["A", "B", "C", "D"])
    rec = dict(fixture=fixture, sydney_date="2026-12-17", mode="v52_every_game",
               cutoff_utc=LOCK, predicted_at_utc=ISSUED, evidence=dict(core_evidence=True),
               status="frozen", prospective=True, v52_grid=np.ones((11,11))/121)
    return dict(record=rec, leg_state={"state":"pending"})


class Counts(unittest.TestCase):
    def test_pending_is_an_upper_bound_and_never_training(self):
        games = [pending(i) for i in (1,2,3,3,4,5,6)]
        games[1]["record"]["sydney_date"] = DAY
        games[4]["record"]["evidence"]["core_evidence"] = False
        games[5]["record"]["v52_grid"] = None
        games[6]["record"]["predicted_at_utc"] = KICK
        count = monitor.pending_evidence(games, DAY, 185)
        self.assertEqual(count, dict(possible_prior_games=1, same_or_future_day=1,
            invalid_or_ineligible=3, duplicates=2, shortfall_if_all_verify=14))
        current = monitor.readiness(games, {}, DAY, NOW)
        self.assertEqual(current["training_games"], 0)
        self.assertFalse(current["qualified"])
        view = dict(current=current, settlement=dict(verified=0, pending=7, void=0))
        snapshot = dict(record=dict(v527_readiness=view))
        self.assertEqual(site._review(snapshot, DAY, NOW, V)["pending_breakdown"], [1,1,3,2])
        view["settlement"]["pending"] = 6
        self.assertIsNone(site._review(snapshot, DAY, NOW, V)["pending_breakdown"])
        del current["pending_evidence"]
        self.assertIsNone(site._review(snapshot, DAY, NOW, V)["pending_breakdown"])

    def test_pending_copy_of_a_verified_game_is_not_additional(self):
        one = pending(1)
        one["leg_state"]["state"] = "verified"
        result = monitor.pending_evidence([pending(1), one], DAY, 199)
        self.assertEqual((result["duplicates"], result["shortfall_if_all_verify"]), (1, 1))

    def test_fast_results_includes_first_confirmation(self):
        workflow = Path(__file__).resolve().parents[1]/".github/workflows/fast-website-results.yml"
        stage = workflow.read_text().split("python website_fast_results.py", 1)[1].split("if git diff --cached", 1)[0]
        self.assertIn("for folder in results void result_receipts", stage)
        self.assertIn('git add -- "$path/"', stage)


class Comparison(unittest.TestCase):
    def setUp(self):
        from tempfile import TemporaryDirectory
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        legs = {str(i): dict(fixture_id=str(i), home_team_id=str(i*2), away_team_id=str(i*2+1),
                             home_team="Home", away_team="Away", core_evidence=True, kickoff_utc=KICK)
                for i in (1,2,3)}
        self.finals = {("API-Football", fid): dict(leg, provider="API-Football", status="FT",
            score_basis="regulation", verified_at_utc="2026-12-16T17:00:00Z",
            home_goals=int(fid), away_goals=0) for fid, leg in legs.items()}
        official = dict(estimated_coverage=.05, lines=[
            dict(score1=f"{i}-0", score2="1-0", first_probability=.1,
                 second_probability=.1, joint_probability=.01) for i in range(5)])
        self.best = dict(ids=["3","2"], coverage=.05, lines=[
            dict(scores=[f"{i}-0","2-0"], first=.1, second=.1, joint=.01) for i in range(5)])
        self.comp = dict(research_only=True, scope="official_cutoff_certified_slate",
            cutoff=LOCK, fixtures=legs, eligible_pairs=2, policies=dict(market=dict(certified=2, best=self.best)))
        self.rec = dict(official=True, official_frozen=True, prospective=True, status="frozen",
            sydney_date="2026-12-17", fixtures=[legs["1"],legs["2"]], predicted_at_utc=ISSUED,
            eligible_pairs=2, decision_cutoff_utc=LOCK, five=official, ten=official,
            v52=dict(v527_comparison=self.comp))

    def grade(self):
        import json
        base = self.root/V.OUT_NAME/"v52_sets"
        base.mkdir(parents=True, exist_ok=True)
        rec = deepcopy(self.rec)
        rec["record_sha256"] = V.digest(rec)
        (base/"2026-12-17.json").write_text(json.dumps(rec))
        rows, invalid = settle.grade_pair_dir(self.root, "v52_sets", NOW, self.finals)
        self.assertEqual(invalid, 0)
        return monitor.selection_results(self.root, [(rows[0],rec)]*2, self.finals, NOW)

    def test_alternate_uses_its_own_scores_once_without_promotion(self):
        result = self.grade()
        self.assertFalse(result["promotion_allowed"])
        stats = result["policies"]["market"]
        self.assertEqual(stats["days"][0]["actual"], ["3-0","2-0"])
        self.assertEqual((stats["matched_days"],stats["different_pair_days"]), (1,1))
        self.assertEqual((stats["alternate_only_hits"],stats["official_hits"]), (1,0))

    def test_either_side_pending_or_void_never_counts(self):
        for fid in ("1","3"):
            final = self.finals["API-Football", fid]
            for change in (dict(home_team_id="999"), dict(verified_at_utc=None),
                           dict(corrected_at_utc="2026-12-18T10:00:00Z"), dict(score_basis="extra_time")):
                self.finals["API-Football", fid] = dict(final, **change)
                stats = self.grade()["policies"]["market"]
                self.assertEqual((stats["pending"], stats["matched_days"]), (1,0))
            self.finals["API-Football", fid] = dict(final, kickoff_utc="2026-12-16T19:00:00Z")
            stats = self.grade()["policies"]["market"]
            self.assertEqual((stats["void"], stats["matched_days"]), (1,0))
            self.finals["API-Football", fid] = final

    def test_wrong_cutoff_malformed_five_and_late_lock_are_excluded(self):
        self.best["lines"][0] = deepcopy(self.best["lines"][1])
        self.assertEqual(self.grade()["policies"]["market"]["invalid"], 1)
        self.best["lines"][0]["scores"][0] = "0-0"
        self.comp["fixtures"]["3"]["kickoff_utc"] = ISSUED
        self.assertEqual(self.grade()["policies"]["market"]["invalid"], 1)
        self.comp["cutoff"] = ISSUED
        self.assertEqual(self.grade()["policies"], {})
        del self.rec["v52"]["v527_comparison"]
        self.assertEqual(self.grade()["invalid_records"], 0)
