import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import v54_prices as prices
import v57_big_five as five


class LatePrices(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.now = datetime(2026, 12, 21, 19, 20, tzinfo=timezone.utc)
        self.api = SimpleNamespace(ready=True, calls=0)
        self.games = []
        for i in range(4):
            f = dict(fixture_id=str(i), home_team_id=i*2, away_team_id=i*2+1,
                     home_team=f"Home{i}", away_team=f"Away{i}", league_id=39, big=True)
            self.games.append((self.now + timedelta(minutes=40),
                               dict(fixture=f, evidence=dict(core_evidence=True))))

    def run_cycle(self, fresh=False, minutes=0):
        def refresh(root, api, fixture, now):
            api.calls += 1
            return True
        with patch.object(prices, "locking_soon", return_value=[]), \
             patch.object(five, "candidates", return_value=self.games), \
             patch.object(prices, "_refresh_needed", return_value=not fresh), \
             patch.object(prices.S, "refresh_odds", side_effect=refresh):
            return prices.run(self.root, self.now + timedelta(minutes=minutes),
                              timedelta(hours=1), environ={}, api=self.api)

    def test_bounded_and_no_repeat(self):
        self.assertEqual(self.run_cycle()["late_saved"], 2)
        self.games = self.games[:2]
        self.assertEqual(self.run_cycle(minutes=5)["asked"], 0)
        self.assertEqual(self.run_cycle(minutes=11)["asked"], 2)
        self.assertEqual(self.run_cycle(minutes=20)["asked"], 0)

    def test_skip_fresh_unpaired_and_decided(self):
        self.assertEqual(self.run_cycle(fresh=True)["asked"], 0)
        self.games = self.games[:2]
        self.games[0][1]["evidence"]["core_evidence"] = False
        self.assertEqual(self.run_cycle()["asked"], 0)
        self.games[0][1]["evidence"]["core_evidence"] = True
        p = five.folder(self.root) / "decisions" / "2026-12-22.json"
        p.parent.mkdir(parents=True)
        p.write_text("{}")
        self.assertEqual(self.run_cycle()["asked"], 0)

    def test_clock_and_budget(self):
        self.api.receipt_clock = lambda: self.now + timedelta(minutes=21)
        self.assertEqual(self.run_cycle()["asked"], 0)
        self.api.ready = False
        del self.api.receipt_clock
        self.assertEqual(self.run_cycle()["asked"], 0)
