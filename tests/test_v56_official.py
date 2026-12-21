"""V56 five-line decisions as the website's official exact five (owner, 21 Dec 2026).

No fallback: a V56 day without a V56 decision shows no lines, never V52's double.
"""
from datetime import timedelta
from pathlib import Path

import pytest

import matchday_site as M
import v47_pro_five as V
import v50_big_games as big
import v56_official as O
import website_prediction_archive as archive
import website_routing as R
from zz_agent_tools import read, write

from test_zz_agent_v56 import D, DAY, KO, NOW, PATH, context, game, pool  # noqa: F401  (fixture)

pytestmark = pytest.mark.v56_site


def decide(root):
    assert D.select(context(root))["metrics"]["slates"][0]["status"] == "saved"
    return read(D.folder(root) / "decisions" / (DAY + ".json"))


def finals_for(rec):
    out = {}
    for i, score in enumerate(rec["lines"][0], 1):
        h, a = map(int, score.split("-"))
        out["API-Football", str(i)] = {**game(i), "status": "FT", "home_goals": h, "away_goals": a,
                                       "score_basis": "regulation",
                                       "verified_at_utc": (KO + timedelta(hours=2)).isoformat()}
    return out


def test_owner_switch_day_and_order():
    source = Path(R.__file__).read_text(encoding="utf-8")
    assert 'V56_FROM_DAY = "2026-12-22"' in source
    real = {"switch": "2026-12-12", "switch_v52": "2026-12-14", "switch_v56": "2026-12-22"}
    assert R.daily_series("2026-12-21", **real) == R.V52_BIG
    assert R.daily_series("2026-12-22", **real) == R.V56_BIG
    assert R.daily_series("2027-03-01", **real) == R.V56_BIG
    # No fallback: from the switch V52's double is never the website's, whatever V56 does.
    assert not R.shows(R.V52_BIG, "2026-12-22", **real) and R.shows(R.V52_BIG, "2026-12-21", **real)


def test_locked_decision_is_the_official_five_with_its_own_numbers(pool):
    rec = decide(pool)
    [row] = O.rows(pool, NOW, {})
    assert row["status"] == "locked" and row["day"] == DAY
    assert [[x["score1"], x["score2"]] for x in row["lines"]] == rec["lines"]
    assert abs(sum(x["joint_probability"] for x in row["lines"]) - rec["coverage"]) < 1e-9
    item = M._v56_doubles(pool, NOW, {}, V, big)[DAY]
    assert item["locked"] and item["status"] == "locked" and item["five_only"] and item["engine"] == "V56"
    assert len(item["lines"]) == 5 and item["ten"] is None and item["won10"] is None
    assert item["five"] == round(100 * rec["coverage"], 1) and item["issued"] == rec["issued"]
    assert [g["id"] for g in item["games"]] == ["1", "2"]
    assert item["standing"]["engine"] == O.LABEL


def test_graded_with_regulation_scores_and_tampering_excluded(pool):
    rec = decide(pool)
    later = KO + timedelta(hours=3)
    [row] = O.rows(pool, later, finals_for(rec))
    assert row["status"] == "verified" and row["hit"] is True and row["winning_line"] == 1
    item = M._v56_doubles(pool, later, finals_for(rec), V, big)[DAY]
    assert item["won5"] is True and item["status"] == "verified" and item["finals"] == rec["lines"][0]
    path = D.folder(pool) / "decisions" / (DAY + ".json")
    rec["lines"][0] = rec["lines"][1]
    rec.pop("record_sha256")
    write(path, D.seal(rec))
    [row] = O.rows(pool, later, finals_for(rec))
    assert row["status"] == O.INVALID
    assert M._v56_doubles(pool, later, {}, V, big)[DAY]["lines"] == []


def test_no_fallback_days_show_no_lines(pool):
    early = NOW - timedelta(hours=2)                     # same Sydney day, too early to pick
    assert D.select(context(pool, early))["metrics"]["slates"][0]["status"] == "waiting"
    waiting = M._v56_doubles(pool, early, {}, V, big)[DAY]
    assert waiting["status"] == O.WAITING and waiting["lines"] == [] and "20 to 45 minutes" in waiting["note"]
    next_day = NOW + timedelta(days=1)
    D.select(context(pool, next_day))                    # closes the day without a pick
    assert read(D.folder(pool) / "decisions" / (DAY + ".json"))["status"] == "skipped"
    skipped = M._v56_doubles(pool, next_day, {}, V, big)[DAY]
    assert skipped["status"] == O.SKIPPED and skipped["lines"] == [] and "No pick" in skipped["note"]


def test_archive_and_history_mark_the_v56_pick_official(pool):
    import exact_five_history as H
    rec = decide(pool)
    later = KO + timedelta(hours=3)
    rows = archive.archive(pool, now=later, finals=finals_for(rec))["rows"]
    [v56] = [r for r in rows if r["model"] == O.LABEL]
    assert v56["official"] and v56["role"] == "website_daily" and v56["hit"] is True
    assert v56["lines"][0] == " & ".join(rec["lines"][0])
    H._CACHE.clear()
    collected, _, _ = H.collect(pool, later)
    [row] = [r for r in collected if r["series"] == R.V56_BIG]
    assert row["role"] == "website_daily" and row["category"] == H.DAILY and not row["validation"]["errors"]
    assert row["integrity"] == "ok" and row["ten"] is False
