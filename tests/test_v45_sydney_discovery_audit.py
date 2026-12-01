import unittest
from datetime import date, datetime, timezone
from v45_sydney_discovery_audit import audit

NOW = datetime(2026, 12, 1, 9, tzinfo=timezone.utc)
DAY = date(2026, 12, 2)


def fixture(fid, kickoff, lid=39, status="NS"):
    return {"fixture": {"id": fid, "date": kickoff, "status": {"short": status}},
            "league": {"id": lid, "name": "League"},
            "teams": {"home": {"id": 10, "name": "A"}, "away": {"id": 20, "name": "B"}}}


def envelope(rows, stale=False):
    return {"data": rows, "metadata": {"fetched_at_utc": NOW.isoformat(),
            "freshness_known": True, "stale": stale}}


class SydneyDiscoveryTest(unittest.TestCase):
    def test_utc_boundaries_and_additional_leagues(self):
        calls = []
        def request(d):
            calls.append(d)
            return envelope([fixture(1, "2026-12-01T13:00:00Z"),
                             fixture(2, "2026-12-02T12:59:59Z", 99),
                             fixture(3, "2026-12-02T13:00:00Z"),
                             fixture(4, "2026-12-01T12:59:59Z"),
                             fixture(5, "2026-12-02T01:00:00Z", status="PST")])
        r = audit(DAY, NOW, request, {39})
        self.assertEqual(calls, ["2026-12-01", "2026-12-02"])
        self.assertEqual([f["fixture_id"] for f in r["fixtures"]], [1, 2])
        self.assertEqual(r["supported_fixture_count"], 1)
        self.assertEqual(r["additional_fixture_count"], 1)
        self.assertTrue(r["complete_date_requests"])
        self.assertFalse(any(f["forecast_qualified"] for f in r["fixtures"]))

    def test_stale_and_conflicting_identity(self):
        def request(d):
            if d.endswith("01"):
                return envelope([fixture(1, "2026-12-01T20:00:00Z"),
                                 fixture(1, "2026-12-01T21:00:00Z")])
            return envelope([fixture(2, "2026-12-02T01:00:00Z")], stale=True)
        r = audit(DAY, NOW, request, {39})
        self.assertFalse(r["complete_date_requests"])
        self.assertEqual(r["conflicting_fixture_ids"], [1])
        self.assertEqual(r["fixtures"], [])

    def test_quota_stops_second_call(self):
        class ProviderQuotaError(Exception):
            pass
        def request(d):
            raise ProviderQuotaError("redacted")
        r = audit(DAY, NOW, request, {39})
        self.assertEqual(r["adapter_calls"], 1)
        self.assertFalse(r["complete_date_requests"])
        self.assertNotIn("redacted", str(r))

    def test_past_day_rejected_without_request(self):
        with self.assertRaises(ValueError):
            audit(date(2026, 11, 30), NOW, lambda _: self.fail("called"), {39})


if __name__ == "__main__":
    unittest.main()
