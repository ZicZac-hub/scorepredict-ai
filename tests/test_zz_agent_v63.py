"""V63 live routing, immutable comparisons, price readiness and publication."""
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import numpy as np
import v54_prices as fetch
import v56_official as site
import v57_big_five as daily
import v61_owner_lock as named
import v63_double as h
import website_routing as routing
import zz_agent_tasks as tasks
import zz_agents as agents
from zz_agent_tools import write

# Use the daily five route under pytest's historical website fixtures.
# This suite is also runnable with the standard-library unittest runner.
try:
    import pytest
except ModuleNotFoundError:
    pass
else:
    pytestmark = pytest.mark.v56_site

V, base, M = h.V, h.base, h.base.MINUTE
DAY = "2026-12-26"
KO = daily.owner.midnight(DAY) + 420*M
NOW = KO - 24*M
PROBS = {(i, j): (4-i)*(4-j)/100 for i in range(4) for j in range(4)}
GRID = base.model.to_matrix(PROBS).tolist()


def fixture(i):
    return dict(provider="API-Football", fixture_id=str(i), home_team_id=str(2*i), away_team_id=str(2*i+1),
                home_team=f"Home {i}", away_team=f"Away {i}", kickoff_utc=KO.isoformat(),
                league_id=39, status="NS", big=True)


def game(f, t):
    return base.seal(dict(fixture=f, sydney_date=DAY, status="frozen", prospective=True, cutoff_utc=t.isoformat(),
                          predicted_at_utc=t.isoformat(), v52_grid=GRID, market_grid=GRID,
                          evidence={"core_evidence": True}, prediction_engine="V58",
                          v58=dict(engine="V58", cutoff_utc=t.isoformat(), adjusted=False)))


def prices(at, age=85):
    return [dict(market="correct_score_90min", kickoff_utc=KO.isoformat(), bookmaker=name, score=s,
                 observed_at_utc=(at-2*M).isoformat(), updated_at_utc=(at-age*M).isoformat(),
                 decimal_odds=.9/p) for name in ("alpha", "beta", "gamma") for s,p in PROBS.items()]


class Live(TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        # These cases need a day without a named pair, whatever the owner names later.
        stack.enter_context(patch.object(daily.owner, "PAIRS", {k: v for k, v in daily.owner.PAIRS.items() if k != DAY}))
        self.root = Path(stack.enter_context(TemporaryDirectory()))
        self.dir = daily.folder(self.root)
        self.quotes = prices(KO-60*M) + prices(NOW)
        stack.enter_context(patch.object(V, "load_quotes", side_effect=lambda *_: self.quotes))
        stack.enter_context(patch.object(base.sources, "evidence", return_value={
            "lineups": {"found": False}, "injuries": {"found": False}, "players": {}}))
        for i in (1, 2, 3):
            write(self.root / V.OUT_NAME / "v52_game_sets" / DAY / f"{i}.json", game(fixture(i), KO-60*M))

    def tick(self, at):
        o = agents.Orchestrator(self.root, now=at, env={"ZZ_WORLD_SHADOW": "false"})
        o.load()
        return tasks.five_task(agents.Context(o, "zz-pairs", {"kind":"five_select"}))["metrics"]

    def test_auto_write_once_and_replay(self):
        self.assertEqual(self.tick(NOW-2*M)["official_engine"], "V63")
        self.assertFalse(site.decisions(self.root))
        self.tick(NOW)
        rec = site.decisions(self.root)[DAY]
        self.assertEqual(rec["version"], h.VERSION)
        trial = h.read(h.trial_file(self.dir, DAY))
        self.assertTrue(trial["research_only"])
        self.assertEqual(trial["official_sha"], rec["record_sha256"])
        self.assertEqual(h.grade_trial(self.root, rec, NOW, {})["state"], "pending")
        self.assertEqual(len(set(map(tuple, rec["lines"]))), 5)
        self.assertEqual(routing.five_engine(DAY, rec), "V63")
        self.assertEqual(site.rows(self.root, NOW, {})[0]["status"], "locked")
        self.assertTrue(daily.validate(self.root, rec, DAY, None, NOW, archive=True))
        self.assertFalse(daily.validate(self.root, rec["v58_reference"], DAY, None, NOW))
        for k, v in (("lines", rec["lines"][::-1]), ("coverage", 1.), ("market_share", 0.),
                     ("v63_registration","wrong"), ("risk",[])):
            changed = base.seal({**{key:x for key,x in rec.items() if key!="record_sha256"}, k:v})
            self.assertFalse(daily.validate(self.root, changed, DAY, None, NOW))
        self.tick(NOW+M)
        self.assertEqual(site.decisions(self.root)[DAY], rec)
        rows = [h.compare(rec, rec["lines"][0])]
        self.assertEqual(h.report(rows)["v63_hits"], 1)
        self.assertEqual(h.compare(rec, ["9-9","9-9"])["missing_legs"], [1,2])

    def test_named_only_at_open(self):
        at = daily.owner.midnight(DAY)
        self.quotes = prices(at)
        fixtures = [fixture(i) for i in (1,2)]
        config = {DAY: {"asked": (at-30*M).isoformat(), "games": fixtures}}
        with patch.object(daily.owner, "PAIRS", config), patch.object(daily.owner, "listed", return_value=fixtures), \
             patch.object(named, "rows", return_value=[{"forecast":f,"probs":PROBS} for f in fixtures]), \
             patch.object(named, "forecast", side_effect=lambda root,row,now: game(row["forecast"],now)):
            self.tick(at-M)
            self.assertNotIn(DAY, site.decisions(self.root))
            self.tick(at)
            rec = site.decisions(self.root)[DAY]
            self.assertEqual(rec["version"], h.NAMED)
            self.assertTrue(daily.validate(self.root, rec, DAY, None, at, archive=True))
            self.assertEqual(rec["owner_pair"], daily.owner.record(DAY))

    def test_blocked_and_late(self):
        self.quotes = prices(NOW, age=361)
        self.tick(NOW)
        self.assertNotIn(DAY, site.decisions(self.root))
        self.quotes = prices(KO-60*M) + prices(NOW)
        self.tick(KO-19*M)
        self.assertNotIn(DAY, site.decisions(self.root))

    def test_fresh_receipt_cannot_hide_expiring_provider(self):
        self.quotes = prices(NOW, 350)
        self.assertTrue(fetch._refresh_needed(self.root, fixture(1), NOW, NOW+11*M))
        self.assertFalse(fetch._refresh_needed(self.root, fixture(1), NOW, NOW+10*M))

    def test_preview_budget_and_age(self):
        at = NOW - 180*M
        h.registration(self.dir, at)
        write(self.dir / "v63_preview.json", base.seal(dict(day=DAY, preview_only=True,
              as_of=at.isoformat(), fixtures=[fixture(1),fixture(2)])))
        self.assertEqual(len(fetch._preview_prices(self.root, at, 60*M)), 2)
        self.assertEqual(fetch._preview_prices(self.root, at+31*M, 60*M), [])

    def test_actual_hybrid_and_pair_ranking(self):
        q = np.zeros_like(GRID)
        q[0,1] = 1.
        rows = []
        for i in (1,2,3):
            leg = dict(fixture=fixture(i), grid=GRID, market_grid=GRID if i==1 else q.tolist(), reliability=1.)
            rows.append((KO, leg, h.slate._leg_top(GRID)))
        ref, _ = h.rank(rows, NOW, .05)
        self.assertEqual([x["fixture"]["fixture_id"] for x in ref["legs"]], ["1","2"])
        ref, _ = h.shadow_rank(rows, NOW, .05)
        self.assertEqual([x["fixture"]["fixture_id"] for x in ref["legs"]], ["2","3"])
        self.assertTrue(np.allclose(h.blend(ref["legs"][0])["grid"], (np.array(GRID)+q)/2))
        self.assertIsNone(h.rank(rows, KO-19*M, .05)[0])

    def test_worker_page_distinguishes_both_models(self):
        o = agents.Orchestrator(self.root, now=NOW, env={})
        o.load()
        o.results["zz-pairs.five_select"] = {"at":NOW.isoformat(), "metrics": self.tick(NOW)}
        o.save()
        view = agents.control_centre(self.root, NOW)["five_study"]
        self.assertEqual(view["engine"], "Blended model")
        self.assertEqual(view["reference_engine"], "Match model")

    def test_invalid_registration_fails_closed(self):
        write(self.dir / h.FILE, {})
        with self.assertRaises(ValueError):
            self.tick(NOW)
        self.assertNotIn(DAY, site.decisions(self.root))
