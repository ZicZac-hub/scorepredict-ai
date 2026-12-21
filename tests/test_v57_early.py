from datetime import datetime, timedelta, timezone
from tempfile import TemporaryDirectory
from pathlib import Path
from types import SimpleNamespace
import json
import unittest

import v57_big_five as engine
from v56_official import PREVIEW_FILE


class EarlyEligibility(unittest.TestCase):
    def test_early_only(self):
        now = datetime(2026, 12, 21, 14, tzinfo=timezone.utc)
        day = "2026-12-22"
        def game(i, league, delta=0):
            return dict(day=day, fixture_id=str(i), home_team=f"H{i}", away_team=f"A{i}",
                        kickoff_utc=(now + timedelta(hours=6, minutes=delta)).isoformat(),
                        big=league in engine.BIG_IDS, league_id=league, core=True,
                        top=[[f"{n}-0", .11] for n in range(5)])
        with TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / PREVIEW_FILE
            path.parent.mkdir(parents=True)
            def save(*games):
                path.write_text(json.dumps({"games": games}))
            ctx = SimpleNamespace(root=root, now=now, result=lambda *_: {})
            save(game(1, 39), game(2, 140), game(3, 94), game(4, 94))
            result = engine.select(ctx)["metrics"]["slates"][0]
            self.assertEqual(result["status"], "waiting")
            self.assertEqual(result["eligible"], 0)
            self.assertEqual(result["early_pair"]["fixture_ids"], ["1", "2"])
            self.assertEqual(result["early_pair"]["pairs"], 1)
            self.assertEqual(engine.inspect_inputs(ctx)["metrics"]["slates"][0]["early_pair"], result["early_pair"])
            self.assertFalse((engine.folder(root) / "decisions" / (day + ".json")).exists())
            self.assertIsNone(engine.early_pair(root, now + timedelta(hours=5), day))
            save(game(1, 39), game(2, 140, 21))
            self.assertIsNone(engine.early_pair(root, now, day))
            save(game(1, 39), dict(game(2, 140), core=False))
            self.assertIsNone(engine.early_pair(root, now, day))
            save(game(1, 39), dict(game(2, 140), top=[[f"{n}-0", .07] for n in range(5)]))
            self.assertIsNone(engine.early_pair(root, now, day))
            path.write_text("[]")
            self.assertIsNone(engine.early_pair(root, now, day))
