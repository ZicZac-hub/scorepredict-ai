"""Offline regression checks for the V62 follow-up. Run from the repository root."""
from datetime import timedelta
from pathlib import Path
import unittest
import numpy as np

import v47_pro_five as V
import v62_late_locks as late
import v62_prices as prices
import v62_shadow as shadow
from zz_agent_tools import read

T = V.utc("2026-12-25T13:00:00Z")
M = timedelta(minutes=1)
KO = T + 420*M

def book(name, receipt, suspended=False, kickoff=KO):
    return [dict(market="correct_score_90min", fixture_id="5", kickoff_utc=kickoff.isoformat(), bookmaker=name,
                 score=[h, a], updated_at_utc=(T-120*M).isoformat(), observed_at_utc=(T-receipt*M).isoformat(),
                 decimal_odds=90/((4-h)*(4-a)), suspended=suspended) for h in range(4) for a in range(4)]

def evaluate(q):
    return prices.evaluate(q, kickoff=KO, fixture_id="5", cutoff=T)

class TestFollowup(unittest.TestCase):
    def setUp(self):
        self.three = sum((book(k, 5) for k in "abc"), [])
        self.q = np.ones((11,11))/121

    def test_suspension_overrides_older_complete_list(self):
        for data in (self.three + book(" C ", 1, True), book("c", 1, True) + self.three):
            e = evaluate(data)
            self.assertEqual((e["accepted"],e["ok"],e["state"]), (2,False,prices.SUSPENDED))
            self.assertIsNone(prices.consensus(e))

    def test_incomplete_resume_is_not_enough(self):
        self.assertFalse(evaluate(self.three + book("c", 3, True) + book("c", 1)[:2])["ok"])

    def test_complete_resume(self):
        self.assertTrue(evaluate(self.three + book("c", 3, True) + book("c", 1))["ok"])

    def test_future_or_other_kickoff_suspension(self):
        self.assertTrue(evaluate(self.three + book("c", -3, True))["ok"])
        self.assertTrue(evaluate(self.three + book("c", 1, True, KO + 120*M))["ok"])

    def test_receipt_boundary(self):
        for age, expected in ((89, True), (90, True), (91, False)):
            self.assertEqual(evaluate(sum((book(k, age) for k in "abc"), []))["ok"], expected)

    def test_five_exact_scores_under_ties(self):
        rows = [{"v58":self.q, "score":(0,i)} for i in range(10)]
        result = shadow.single(rows,"v58")
        self.assertEqual((result["exact"],result["top_five"]), (1,5))

    def test_overflow_is_never_an_exact_hit(self):
        q = self.q.copy()
        q[10,0] = .6
        result = shadow.single([{"v58":q/q.sum(),"score":(10,0)}],"v58")
        self.assertEqual((result["exact"],result["top_five"]), (0,0))

    def test_two_minimums(self):
        self.assertIn("insufficient",shadow._minimum(28,56))
        self.assertIn("insufficient",shadow._minimum(27,1100))
        self.assertEqual(shadow._minimum(28,1000),"ready for review")

    def test_registration_excludes_exploration(self):
        # Held-out during the historical calculation does not mean new to the researcher.
        from unittest.mock import patch
        rows = []
        for i in range(3):
            t = T + timedelta(days=i)
            rows.append(dict(id=str(i),day=V.sydney_day(t),cutoff=t,kickoff=t+60*M,known=t+200*M,
                             score=(0,0),v58=self.q,market=self.q,recalibrated=self.q))
        with patch.object(shadow,"recalibrate",return_value={}):
            out=shadow.compare(rows,registered_through=V.sydney_day(T+timedelta(days=1)))
        self.assertEqual(out["forward"]["matches"],1)
        self.assertEqual(out["forward"]["excluded_archive_matches"],2)

    def test_later_inputs_match_locked_fixture(self):
        f=dict(provider="API-Football",fixture_id="5",home_team_id="11",away_team_id="12",kickoff_utc=KO.isoformat())
        item=dict(fixture=f,sydney_date=V.sydney_day(KO),cutoff_utc=(KO-60*M).isoformat(),
                  predicted_at_utc=(KO-50*M).isoformat(),status="frozen",prospective=True,v52_grid=self.q.tolist())
        def check(**delta):
            return shadow._later_grid({"fixture":f},shadow.base.seal({**item,**delta}),V.sydney_day(KO),T)
        self.assertIsNotNone(check())
        self.assertIsNone(check(fixture={**f,"away_team_id":"100"}))
        self.assertIsNone(check(predicted_at_utc=KO.isoformat()))
        self.assertIsNone(check(cutoff_utc=(KO-30*M).isoformat()))

    def test_future_late_set_is_hidden(self):
        root=Path("data")
        path=root/late.FOLDER/"2026-12-23.json"
        self.assertTrue(path.exists())
        saved=V.utc(read(path)["locked_at_utc"])
        ids=lambda t: [r["day"] for r in late.report(root,t,{})["rows"]]
        self.assertNotIn("2026-12-23",ids(saved-timedelta(seconds=1)))
        self.assertIn("2026-12-23",ids(saved))

if __name__ == "__main__":
    unittest.main()
