"""Exercise the live background queue with a local API-Football transport."""
from datetime import timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import v47_pro_five as V
import v51_full_evidence as F
import v51_sources as S


NOW = V.utc("2026-12-18T10:30:00Z")


class PriceCollection(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.requested = []
        self.rows = [dict(forecast=dict(fixture_id=str(i),
                         kickoff_utc=(NOW+timedelta(hours=2)).isoformat()),
                         exact_pool=True, market=dict(bookmakers=["a", "b", "c"]))
                     for i in range(1, 6)]

    def cycle(self, minutes, allowance=800, seen=None, fail=False):
        now = NOW+timedelta(minutes=minutes)
        def request(key, endpoint, params, **options):
            self.requested.append(params["fixture"])
            if fail:
                raise TimeoutError()
            return []
        ledger = S.Ledger(self.root, now, "live", dict(api_football=allowance))
        api = S.ApiFootball("test", ledger, request=request, reserve=F.DAILY_RESERVE)
        report = dict(new_lists=0, odds_refreshed=0, errors=[])
        F._cover_upcoming(self.root, now, timedelta(hours=1), self.rows,
                          set(seen or ()), api, report)
        ledger.save()
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["additional_coverage"]["odds_checks"], api.calls)
        self.assertLessEqual(api.calls, 2)
        return api.calls

    def test_all_five_get_a_turn_after_empty_or_failed_replies(self):
        self.cycle(0, fail=True)
        self.cycle(5)
        self.cycle(10)
        self.assertEqual(self.requested, [1, 2, 3, 4, 5, 1])

    def test_recent_quote_and_protected_reserve_do_not_spend_slots(self):
        self.assertEqual(self.cycle(0, allowance=F.DAILY_RESERVE), 0)
        path = self.root/V.OUT_NAME/"odds"/"1"/"recent.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(dict(observed_at_utc=NOW.isoformat())))
        self.cycle(1)
        self.assertEqual(self.requested, [2, 3])
        self.cycle(11)
        self.assertEqual(self.requested, [2, 3, 1, 4])

    def test_skip_covered_and_closed_games_and_wait_between_retries(self):
        self.rows[1]["exact_pool"] = False
        self.rows[2]["forecast"]["kickoff_utc"] = (NOW+timedelta(hours=1)).isoformat()
        self.rows[3]["market"]["bookmakers"] = ["a", "b", " a "]
        for minute in (0, 5, 10, 60):
            self.cycle(minute, seen={"1"})
        self.assertEqual(self.requested, [5, 5])

    def test_recheck_clock_after_first_call(self):
        # The second fixture closes while the first request is in flight.
        def closing_clock(client, cycle):
            return NOW if not self.requested else NOW+timedelta(hours=1)
        with patch.object(S, "receipt_time", side_effect=closing_clock):
            self.cycle(0)
        self.assertEqual(self.requested, [1])
