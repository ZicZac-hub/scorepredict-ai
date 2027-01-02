"""The grade, the record and the comparison of V69: from verified 90-minute scores only, and never into the card."""
from datetime import timedelta
import json
import random

import pytest

import v66_data as V65
import v69_config as C
import v69_results as R
import v69_worker as W
from v67_world import put
from v69_world import DAY, finish, go, locked, low_limit, scores_of, world  # noqa: F401  low_limit works by being here

NIGHT = C.midnight(DAY)
HOUR = timedelta(hours=1)
LATER = NIGHT + 13*HOUR


def read(root, name):
    return json.loads((root/"v69"/name).read_text())


def graded(root, scores, **kw):
    rows, rec = locked(root)
    finish(root, DAY, rows, scores(rec), NIGHT + 12*HOUR, **kw)
    go(root, LATER)
    return rows, rec, read(root, f"results/{DAY}.json"), read(root, "scoreboard.json")


def test_won_only_when_both_scores_stand_on_one_line(tmp_path):
    rows, rec, g, b = graded(tmp_path, lambda rec: scores_of(rec, rec["lines"][2]))
    assert g["card"]["state"] == "won" and g["card"]["line"] == 3 and g["card"]["scores"] == rec["lines"][2] and g["record"] == rec["sha256"]
    assert g["card"]["paper"] == {"staked": 100., "returned": pytest.approx(20*rec["odds"][2])}
    assert b["won"] == b["settled"] == 1 and b["won_per_100_cards"] == 100 and b["paper"]["return_per_100"] == pytest.approx(20*rec["odds"][2]) and b["paper"]["longest_losing_run"] == 0
    assert b["expected_wins"] == pytest.approx(rec["coverage"]) and W.check(tmp_path, LATER) == []


def test_two_right_scores_on_different_lines_are_a_loss(tmp_path):
    def other(rec):
        a, b = ({x[i] for x in rec["lines"]} for i in (0, 1))
        return scores_of(rec, next([x, y] for x in a for y in b if [x, y] not in rec["lines"]))
    *_, g, b = graded(tmp_path, other)
    assert g["card"]["state"] == "lost" and g["card"]["line"] is None and g["card"]["paper"]["returned"] == 0 and b["won"] == 0 and b["settled"] == 1 and b["paper"] == {"staked": 100, "returned": 0., "return_per_100": 0., "longest_losing_run": 1}


def test_one_finished_match_is_pending(tmp_path):
    *_, g, b = graded(tmp_path, lambda rec: {rec["fixtures"][0]["fixture_id"]: (1, 0)})
    assert g["card"]["state"] == "pending" and g["card"]["scores"] == ["1-0", None] and b["settled"] == 0 and b["days"]["pending"] == 1 and b["won_per_100_cards"] is None and b["scheduled_days"] == 0


def test_a_match_that_was_called_off_makes_the_card_void(tmp_path):
    *_, g, b = graded(tmp_path, lambda rec: {rec["fixtures"][0]["fixture_id"]: (1, 0), rec["fixtures"][1]["fixture_id"]: None})
    assert g["card"]["state"] == "void" and g["card"]["why"] == "a match was postponed" and g["card"]["paper"] is None
    assert b["settled"] == 0 and b["days"]["void"] == 1 and b["scheduled_days"] == 1 and b["paper"]["staked"] == 0


def called_off(root, f, when, **more):
    """The shared archive's own note that a match was called off. The fixture lists do not say it yet."""
    put(root/"v47_pro_five/void"/f"{f['fixture_id']}.json", {"fixture_id": f["fixture_id"], "provider": "API-Football", "status": "PST", "original_kickoff_utc": f["kickoff_utc"], "provider_kickoff_utc": f["kickoff_utc"], "recorded_at_utc": when.isoformat(), **more})


def test_a_match_called_off_only_in_the_shared_archive_makes_the_card_void(tmp_path):
    """Colchester v Rotherham, 2 January 2027: the archive knew it at 3:31 am, and the card still waited for a result."""
    rows, rec = locked(tmp_path)
    called_off(tmp_path, rec["fixtures"][0], NIGHT + 11*HOUR)
    finish(tmp_path, DAY, rows, {rec["fixtures"][1]["fixture_id"]: (1, 1)}, NIGHT + 12*HOUR)
    go(tmp_path, LATER)
    g, b = read(tmp_path, f"results/{DAY}.json"), read(tmp_path, "scoreboard.json")
    assert g["card"]["state"] == "void" and g["card"]["why"] == "a match was postponed" and g["card"]["scores"] == [None, "1-1"] and g["card"]["paper"] is None
    assert b["days"]["void"] == 1 and b["days"]["pending"] == 0 and b["settled"] == 0 and b["scheduled_days"] == 1 and W.check(tmp_path, LATER) == []


@pytest.mark.parametrize("more", [{"provider": "Other"}, {"fixture_id": "1"}, {"status": "NS"}, {"recorded_at_utc": (LATER + HOUR).isoformat()}, {"recorded_at_utc": (NIGHT - HOUR).isoformat()},
                                  {"original_kickoff_utc": (NIGHT - 48*HOUR).isoformat()}, {"recorded_at_utc": "soon"}])
def test_a_note_of_another_match_time_or_source_voids_nothing(tmp_path, more):
    rows, rec = locked(tmp_path)
    called_off(tmp_path, rec["fixtures"][0], NIGHT + 11*HOUR, **more)
    finish(tmp_path, DAY, rows, {rec["fixtures"][1]["fixture_id"]: (1, 1)}, NIGHT + 12*HOUR)
    go(tmp_path, LATER)
    assert read(tmp_path, f"results/{DAY}.json")["card"]["state"] == "pending"


def test_a_verified_score_outweighs_the_note_and_the_other_engines_follow_the_same_rule(tmp_path):
    rows, rec = locked(tmp_path)
    called_off(tmp_path, rec["fixtures"][0], NIGHT + 11*HOUR)
    finish(tmp_path, DAY, rows, scores_of(rec, rec["lines"][1]), NIGHT + 12*HOUR)
    go(tmp_path, LATER)
    assert read(tmp_path, f"results/{DAY}.json")["card"]["state"] == "won"


@pytest.mark.parametrize("word", ["cancelled", "abandoned", "postponed"])
def test_cancelled_and_abandoned_too(word):
    f = [{"fixture_id": "1"}, {"fixture_id": "2"}]
    assert R.judge(f, [["1-0", "1-0"]], ["finished", word], ["1-0", None])["state"] == "void" and R.judge(f, [["1-0", "1-0"]], ["pending", word], [None, None])["state"] == "void"
    assert R.judge(f, [["1-0", "1-0"]], ["finished", "disputed"], ["1-0", None])["state"] == "pending"


def test_a_corrected_score_changes_the_grade_and_keeps_the_old_one(tmp_path):
    rows, rec, g, _ = graded(tmp_path, lambda rec: scores_of(rec, rec["lines"][0]))
    card = (tmp_path/"v69/decisions"/f"{DAY}.json").read_bytes()
    finish(tmp_path, DAY, rows, scores_of(rec, ["7-6", "6-7"]), LATER + HOUR)
    go(tmp_path, LATER + 2*HOUR)
    new = read(tmp_path, f"results/{DAY}.json")
    assert new["card"]["state"] == "lost" and new["corrections"] == [{"at": g["at"], "state": "won", "scores": rec["lines"][0]}] and read(tmp_path, "scoreboard.json")["won"] == 0
    assert (tmp_path/"v69/decisions"/f"{DAY}.json").read_bytes() == card and W.check(tmp_path, LATER + 3*HOUR) == []
    for p in (tmp_path/"zz_agents/v66/raw").glob("*.json"):          # every source goes quiet
        p.unlink()
    go(tmp_path, LATER + 4*HOUR)
    assert read(tmp_path, f"results/{DAY}.json") == new


def test_a_damaged_grade_is_not_counted_and_not_overwritten(tmp_path):
    graded(tmp_path, lambda rec: scores_of(rec, rec["lines"][0]))
    path = tmp_path/"v69/results"/f"{DAY}.json"
    g = json.loads(path.read_text())
    g["card"]["state"] = "lost"
    path.write_text(json.dumps(g))
    go(tmp_path, LATER + HOUR)
    b = read(tmp_path, "scoreboard.json")
    assert json.loads(path.read_text()) == g and b["damaged"] == [DAY] and b["settled"] == 0 and any("does not follow" in x for x in W.check(tmp_path, LATER + HOUR))


def test_a_changed_record_is_reported_and_written_again(tmp_path):
    graded(tmp_path, lambda rec: scores_of(rec, rec["lines"][0]))
    path = tmp_path/"v69/scoreboard.json"
    good = read(tmp_path, "scoreboard.json")
    path.write_text(json.dumps({**good, "won": 57, "settled": 320}))
    assert any("scoreboard.json was changed" in x for x in W.check(tmp_path, LATER))
    go(tmp_path, LATER + HOUR)
    again = read(tmp_path, "scoreboard.json")
    assert again["won"] == again["settled"] == 1 and C.intact(again) and W.check(tmp_path, LATER + HOUR) == []


def test_the_research_only_pair_is_counted_apart(tmp_path):
    """The best pair of every league has no odds here. It is graded, and it is no part of V69's record."""
    world(tmp_path, priced=lambda rows: [])
    rows = json.loads(next((tmp_path/"zz_agents/v66/raw").glob(f"{NIGHT.date()}-*.json")).read_text())["fixtures"]
    go(tmp_path, NIGHT + timedelta(seconds=20))
    go(tmp_path, C.ends(DAY) + timedelta(seconds=20))
    skip = read(tmp_path, f"skips/{DAY}.json")
    r = skip["research_only"]
    finish(tmp_path, DAY, rows, scores_of(r, r["lines"][1]), NIGHT + 12*HOUR)
    go(tmp_path, LATER)
    g, b = read(tmp_path, f"results/{DAY}.json"), read(tmp_path, "scoreboard.json")
    assert g["card"] is None and g["research_only"]["state"] == "won" and b["research_only"]["won"] == 1 == b["research_only"]["settled"]
    assert b["settled"] == b["won"] == 0 and b["days"]["no card"] == 1 == b["scheduled_days"] and b["won_per_100_scheduled_days"] == 0 and b["history"][0]["why"] == skip["why"] and W.check(tmp_path, LATER) == []


# ------------------------------------------------------------------ beside V65 and V68

def others(root, rec, v65=None, v68=None, day=DAY):
    """Sealed cards of the two other engines on V69's own two matches, with these lines."""
    for lines, place, mark, body in ((v65, "zz_agents/exact_five_big/decisions", "record_sha256", {"note": "Otôho d'Oyo", "legs": [{"fixture": f} for f in rec["fixtures"]]}), (v68, "v68/decisions", "sha256", {"fixtures": rec["fixtures"]})):
        if lines:
            x = {"day": day, "issued": rec["issued"], "lines": lines, **body}
            put(root/place/f"{day}.json", {**x, mark: V65.digest(x) if mark == "record_sha256" else C.digest(x)})


MISS = [["5-5", "5-4"], ["5-5", "5-3"], ["5-5", "5-2"], ["5-5", "5-1"], ["5-5", "5-0"]]


def test_the_same_days_are_compared(tmp_path):
    rows, rec = locked(tmp_path)
    others(tmp_path, rec, v65=MISS, v68=rec["lines"])
    finish(tmp_path, DAY, rows, scores_of(rec, rec["lines"][0]), NIGHT + 12*HOUR)
    go(tmp_path, LATER)
    b = read(tmp_path, "scoreboard.json")
    a = b["against"]
    assert (a["V65"]["days"], a["V65"]["V69"], a["V65"]["V65"], a["V65"]["only_V69"], a["V65"]["only_V65"], a["V65"]["p"]) == (1, 1, 0, 1, 0, 1.0)
    assert (a["V68"]["days"], a["V68"]["V68"], a["V68"]["only_V69"], a["V68"]["only_V68"], a["V68"]["p"]) == (1, 1, 0, 0, None) and b["same_days_all_three"] == {"days": 1, "V69": 1, "V65": 0, "V68": 1}
    assert b["review"]["open"] is False and b["review"]["gain_on_V65_lies_above_zero"] is False


def test_a_day_without_a_card_of_the_other_engine_is_left_out_and_a_changed_one_too(tmp_path):
    rows, rec = locked(tmp_path)
    others(tmp_path, rec, v65=MISS)
    path = tmp_path/"zz_agents/exact_five_big/decisions"/f"{DAY}.json"
    path.write_text(json.dumps({**json.loads(path.read_text()), "lines": rec["lines"]}))
    finish(tmp_path, DAY, rows, scores_of(rec, rec["lines"][0]), NIGHT + 12*HOUR)
    go(tmp_path, LATER)
    a = read(tmp_path, "scoreboard.json")["against"]
    assert all(a[k]["days"] == 0 and a[k]["V69_days_without_a_settled_card_of_it"] == 1 and a[k]["gain_95"] is None for k in ("V65", "V68"))


def test_the_real_records_of_both_engines_pass_their_checksums():
    """As they are stored in this repository, with every letter their team names have."""
    from v67_world import REPO
    for engine, days in (("V65", ("2026-12-30", "2026-12-31", "2027-01-01")), ("V68", ("2027-01-01",))):
        for day in days:
            got = R.other(REPO/"data", engine, day)
            assert got and len(got["fixtures"]) == 2 and len(got["lines"]) == 5, (engine, day)


def test_the_other_cards_are_opened_only_after_v69s_own_is_settled(tmp_path, monkeypatch):
    opened, real = [], R.other
    monkeypatch.setattr(R, "other", lambda root, engine, day: opened.append((engine, day)) or real(root, engine, day))
    rows = world(tmp_path)
    for moment in (C.opens(DAY), C.early(DAY), NIGHT, NIGHT + 3*HOUR):
        go(tmp_path, moment + timedelta(seconds=20))
    assert opened == [] and W.closed(tmp_path, DAY)
    rec = read(tmp_path, f"decisions/{DAY}.json")
    finish(tmp_path, DAY, rows, scores_of(rec, rec["lines"][0]), NIGHT + 12*HOUR)
    go(tmp_path, LATER)
    assert opened == [("V65", DAY), ("V68", DAY)]


def test_the_exact_test_and_the_interval():
    assert R.exact_test(0, 0) is None and R.exact_test(1, 0) == 1 and R.exact_test(6, 0) == pytest.approx(2/64) and R.exact_test(8, 2) == pytest.approx(2*(1 + 10 + 45)/1024) == R.exact_test(2, 8)
    low, high = R.gain_interval(0, 0, 100)
    assert low == pytest.approx(-high) and high < .03 and R.gain_interval(5, 5, 100)[0] < 0 < R.gain_interval(5, 5, 100)[1] and R.gain_interval(30, 5, 300)[0] > 0 and R.gain_interval(0, 0, 0) is None
    n, b, c = 102, 12.5, 4.5                                          # by hand: Agresti and Min on 12 and 4 of 100 days
    half = 1.959964*((b + c - (b - c)**2/n)**.5)/n
    assert R.gain_interval(12, 4, 100) == pytest.approx([(b - c)/n - half, (b - c)/n + half])


def test_about_a_thousand_days_show_10_against_14():
    """The number in the protocol: how often the interval lies above zero when V65 really wins 10% and V69 14%."""
    rng, clear = random.Random(69), {100: 0, 1000: 0}
    for days in clear:
        for _ in range(400):
            pairs = [(rng.random() < .14, rng.random() < .10) for _ in range(days)]
            clear[days] += R.gain_interval(sum(a and not b for a, b in pairs), sum(b and not a for a, b in pairs), days)[0] > 0
    assert clear[100]/400 < .3 and .7 < clear[1000]/400 < .9


def test_the_longest_losing_run():
    assert R.longest_loss([]) == 0 and R.longest_loss([True, False, False, True, False]) == 2 and R.longest_loss([False]*7) == 7
