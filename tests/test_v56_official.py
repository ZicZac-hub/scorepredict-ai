"""The website's official exact five from 22 Dec 2026 (owner, 21 Dec 2026): V56's five-line
rules, big leagues only since the owner's "start predicting big league" (V57).

No fallback: a day without a decision shows no lines, never V52's double.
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

from test_zz_agent_v57 import D, DAY, KO, NOW, PATH, context, game, pool  # noqa: F401  (fixture)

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
    assert item["locked"] and item["status"] == "locked" and item["five_only"] and item["engine"] == "V57"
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


@pytest.mark.parametrize("first", [0, 1])
def test_one_verified_final_is_visible_without_grading_the_double(pool, first):
    rec = decide(pool)
    finals = finals_for(rec)
    later = KO + timedelta(hours=3)
    # The other receipt exists but was not verified at this cutoff.
    finals["API-Football", str(2 - first)]["verified_at_utc"] = (later + timedelta(minutes=1)).isoformat()
    expected = [None, None]
    expected[first] = rec["lines"][0][first]

    item = M._v56_doubles(pool, later, finals, V, big)[DAY]
    assert item["finals"] == expected
    assert item["games"][first]["progress"] == "Verified final " + expected[first]
    assert item["status"] == "pending" and item["won5"] is None and item["winning_line"] is None
    assert M._performance([item], "won5")["settled"] == 0
    rows = archive.archive(pool, now=later, finals=finals)["rows"]
    [saved] = [r for r in rows if r["model"] == O.LABEL]
    assert saved["finals"] == expected and saved["status"] == "pending" and saved["hit"] is None

    complete = M._v56_doubles(pool, later + timedelta(minutes=1), finals, V, big)[DAY]
    assert complete["finals"] == rec["lines"][0] and complete["won5"] is True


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


def test_service_follows_the_sydney_date_and_counts_v56_misses(tmp_path):
    doubles = [{"day": "2026-12-21", "estimate": .1, "won5": False, "status": "verified"},
               {"day": "2026-12-22", "status": O.WAITING},
               {"day": "2026-12-23", "status": O.NOT_RECORDED, "five_only": True}]
    real = dict(V56_FROM_DAY="2026-12-22")
    with pytest.MonkeyPatch.context() as mp:
        for k, v in real.items():
            mp.setattr(R, k, v)
        mp.setattr(R, "V52_FROM_DAY", "2026-12-14")
        before = M._service(tmp_path, doubles, "2026-12-21")   # tomorrow listed, today still V52
        assert before["engine"] == "V52" and before["settled"] == 1 and before["missed_days"] == 0
        after = M._service(tmp_path, doubles, "2026-12-23")
        assert M._service(tmp_path, doubles, "2026-12-22")["engine"] == "V57"
        assert after["engine"] == "V58" and after["settled"] == 0 and after["missed_days"] == 1


def test_history_lists_only_validated_skips(pool):
    import exact_five_history as H
    early, next_day = NOW - timedelta(hours=2), NOW + timedelta(days=1)
    D.select(context(pool, early))
    D.select(context(pool, next_day))
    assert [d["status"] for d in H.website_daily(pool, [], next_day)] == ["no_eligible_pair"]
    path = D.folder(pool) / "decisions" / (DAY + ".json")
    rec = read(path)
    rec["closed"] = early.isoformat()                    # moved before the day ended: fails the checks
    rec.pop("record_sha256")
    write(path, D.seal(rec))
    assert [d["status"] for d in H.website_daily(pool, [], next_day)] == ["quarantined"]


def preview_game(fid, home, away, ko, core=True, day=DAY, top=None, big=True):
    top = top or [["1-1", .14], ["1-0", .12], ["0-0", .10], ["2-1", .09], ["0-1", .08], ["2-0", .07]]
    return {"fixture_id": str(fid), "home_team": home, "away_team": away, "kickoff_utc": ko.isoformat(),
            "day": day, "core": core, "top": top, "competition": "Premier League" if big else "Test League",
            "league_id": 39 if big else 999, "big": big}


def write_preview(root, games):
    write(root / O.PREVIEW_FILE, {"games": games, "updated_at_utc": NOW.isoformat()})


def test_outlook_takes_the_earliest_window_that_can_still_qualify(tmp_path):
    early, later = KO, KO + timedelta(hours=1)
    thin = [["1-1", .05], ["1-0", .05], ["0-0", .05], ["2-1", .05], ["0-1", .05]]
    write_preview(tmp_path, [
        preview_game(1, "A", "B", early), preview_game(2, "C", "D", early + timedelta(minutes=10)),
        preview_game(3, "E", "F", early, core=False),                      # no core evidence: never paired
        preview_game(4, "A", "G", early + timedelta(minutes=5)),           # shares team A with game 1
        preview_game(5, "H", "I", later), preview_game(6, "J", "K", later, top=thin),
        preview_game(7, "L", "M", later + timedelta(minutes=15)),
        preview_game(8, "N", "O", early, day="2026-12-22"),               # another Sydney day
        {**preview_game(9, "P", "Q", early), "top": [["1-1", "x"]] * 5},  # malformed: skipped
        {k: v for k, v in preview_game(10, "R", "S", early).items() if k != "away_team"},
        preview_game(11, "T", "U", early, big=False),                    # not a big league: never paired
    ])
    o = O.outlook(tmp_path, NOW, DAY)
    assert [f["fixture_id"] for f in o["fixtures"]] == ["1", "2"] and o["pairs"] == 3  # 1-2, 2-4, 5-7 (pairs with 6 miss 5%)
    assert len(o["lines"]) == 5 and o["lines"][0]["score1"] == "1-1" and o["lines"][0]["score2"] == "1-1"
    assert abs(o["coverage"] - sum(x["joint_probability"] for x in o["lines"])) < 1e-12
    assert o["decides_from"] == (early - timedelta(minutes=45)).isoformat()
    # Once a game can no longer be decided (kickoff 20 minutes away or less), its pairs drop out.
    o = O.outlook(tmp_path, early - timedelta(minutes=19), DAY)
    assert [f["fixture_id"] for f in o["fixtures"]] == ["4", "2"] and o["pairs"] == 2
    o = O.outlook(tmp_path, early - timedelta(minutes=14), DAY)
    assert [f["fixture_id"] for f in o["fixtures"]] == ["5", "7"] and o["pairs"] == 1
    assert O.outlook(tmp_path, later, DAY) is None


def test_open_day_shows_a_labelled_preview_until_the_decision(pool):
    write_preview(pool, [preview_game(1, "A", "B", KO + timedelta(hours=2)),
                         preview_game(2, "C", "D", KO + timedelta(hours=2))])
    item = M._v56_doubles(pool, NOW, {}, V, big)[DAY]
    assert item["status"] == "preview" and not item["locked"] and item["preview_only"] and item["five_only"]
    assert len(item["lines"]) == 5 and item["ten"] is None and item["won5"] is None
    assert M._performance([item], "won5")["pending"] == 0              # a preview is never a pick
    rec = decide(pool)                                                   # the real decision replaces it
    item = M._v56_doubles(pool, NOW, {}, V, big)[DAY]
    assert item["locked"] and not item.get("preview_only") and item["five"] == round(100 * rec["coverage"], 1)
