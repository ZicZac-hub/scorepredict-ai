"""V65's pair chosen at midnight: one private record a day, in time or never, and the official pick untouched."""
import json

import pytest

import v65_1_config as C
import v65_1_midnight as M
import v65_1_record as R
import v65_1_report as report
import v65_1_worker as W
from test_v65_1_worker import CHOSEN, DAY, HOUR, KO, MIDNIGHT, MIN, finish, fixture, root, saved                      # noqa: F401


def record(state):
    return saved(state, "midnight", f"{DAY}.json")


def pick(**more):
    return {"day": DAY, "track": "official", "engine": "V65", "state": "verified", "hit": False, "chance": .08, "matches": ["a", "b"], **more}


def board(state, *picks, at=KO + 5*HOUR):
    return M.board(state["root"], at, state["finals"], picks, R.graded, R.sign)


def test_the_best_pair_of_midnight_is_written_once_from_midnights_prices(root):                                        # noqa: F811
    root["official"] = [fixture(3), fixture(4)]
    assert root["go"](MIDNIGHT - MIN)["days"][DAY]["midnight"] == M.WAITING and root["go"](MIDNIGHT + 2*MIN)["days"][DAY]["midnight"] == M.WAITING
    assert root["go"](MIDNIGHT + 5*MIN)["days"][DAY]["midnight"] == M.DONE
    rec = record(root)
    assert M.valid(rec, DAY) and [f["fixture_id"] for f in rec["card"]["fixtures"]] == ["1", "2"] and len({tuple(x) for x in rec["card"]["lines"]}) == 5      # the two with the fewest goals
    assert rec["official"] is False and W.V.utc(rec["cutoff"]) == MIDNIGHT and {r["cutoff"] for r in rec["matches"]} == {MIDNIGHT.isoformat()}
    assert [f["fixture_id"] for f in rec["early"]["fixtures"]] == ["3", "4"] and rec["card"]["coverage"] > rec["early"]["coverage"] + M.MARGIN and rec["switch"] is True and rec["same_pair"] is False
    root["rates"] = {i: (3., .2) for i in root["rates"]}
    root["go"](MIDNIGHT + 30*MIN)
    assert record(root) == rec and W.check(root["root"]) == []


def test_a_small_lead_is_no_reason_to_switch(root):                                                                    # noqa: F811
    root["rates"][3] = (1.01, .8)
    root["official"] = [fixture(1), fixture(3)]
    root["go"](MIDNIGHT + 5*MIN)
    rec = record(root)
    assert [f["fixture_id"] for f in rec["card"]["fixtures"]] == ["1", "2"] and 0 < rec["card"]["coverage"] - rec["early"]["coverage"] < M.MARGIN and rec["switch"] is False


def test_the_same_pair_is_no_switch_and_an_unpriced_early_pair_has_no_answer(root):                                    # noqa: F811
    root["official"] = [fixture(1), fixture(2)]
    root["go"](MIDNIGHT + 5*MIN)
    assert record(root)["same_pair"] is True and record(root)["switch"] is False
    M.path(root["root"], DAY).unlink()
    root["official"], root["refuse"] = [fixture(4), fixture(5)], {"5": "prices: PROVIDER_EXPIRED"}
    root["go"](MIDNIGHT + 10*MIN)
    rec = record(root)
    assert rec["early"]["coverage"] is None and rec["switch"] is None and M.valid(rec, DAY)


def test_it_is_made_in_time_or_never(root):                                                                            # noqa: F811
    root["official"] = [fixture(3), fixture(4)]
    assert root["go"](MIDNIGHT + C.LATEST + MIN)["days"][DAY]["midnight"] == M.MISSED and not M.path(root["root"], DAY).exists()
    assert M.state(root["root"], "2027-01-02", W.owner.midnight("2027-01-02") + 5*MIN) == M.MISSED                     # before the record's first day
    assert M.due_at(root["root"], DAY, MIDNIGHT - HOUR) == MIDNIGHT + C.STORE_WAIT and M.due_at(root["root"], DAY, MIDNIGHT + 3*HOUR) is None


def test_it_waits_for_V65s_pair_and_for_late_data(root):                                                               # noqa: F811
    assert "V65's own pair" in root["go"](MIDNIGHT + 5*MIN)["days"][DAY]["midnight"]
    root["refuse"] = {i: "prices: RECEIPT_EXPIRED" for i in "345"}
    root["official"] = [fixture(3), fixture(4)]
    assert "waiting for stored data" in root["go"](MIDNIGHT + 10*MIN)["days"][DAY]["midnight"] and not M.path(root["root"], DAY).exists()
    root["go"](MIDNIGHT + C.LATEST - MIN)
    rec = record(root)
    assert rec["card"] is None and "at least 4 are needed" in rec["why"] and M.valid(rec, DAY) and board(root)["no_pair"] == 1      # no limit is lowered


@pytest.mark.parametrize("change", [lambda r: r["card"]["lines"].reverse(), lambda r: r["card"].update(coverage=.5), lambda r: r.update(switch=False), lambda r: r.update(margin=.5), lambda r: r.update(same_pair=True),
                                    lambda r: r.update(made=(KO + HOUR).isoformat()), lambda r: r["matches"][0].update(newest_receipt=(MIDNIGHT + MIN).isoformat()), lambda r: r["early"].update(coverage=.01)])
def test_a_changed_record_fails_its_check_and_is_not_counted(root, change):                                            # noqa: F811
    root["official"] = [fixture(3), fixture(4)]
    root["go"](MIDNIGHT + 5*MIN)
    rec = record(root)
    change(rec)
    M.path(root["root"], DAY).write_text(json.dumps(W.seal({k: v for k, v in rec.items() if k != "record_sha256"})))
    assert W.check(root["root"]) == [f"midnight/{DAY}.json fails its own check"] and board(root)["damaged"] == 1 and board(root)["records"] == 0


def test_only_days_on_which_both_cards_are_settled_are_compared(root):                                                 # noqa: F811
    root["official"] = [fixture(3), fixture(4)]
    root["go"](MIDNIGHT + 5*MIN)
    a, b = record(root)["card"]["lines"][2]
    finish(root, {"1": a})
    assert board(root, pick())["pending"] == 1 and board(root, pick())["rules"]["midnight"]["days"] == 0
    finish(root, {"2": b})
    for other in (pick(state="pending", hit=None), pick(state="void", hit=None), pick(engine="V63"), pick(track="unofficial")):
        assert board(root, other)["verified"] == 1 and board(root, other)["rules"]["midnight"]["days"] == 0
    got = board(root, pick())["rules"]
    assert got["midnight"]["hits"] == got["midnight"]["gained"] == got["switch"]["gained"] == 1 and got["midnight"]["official_hits"] == got["midnight"]["lost"] == 0 and got["midnight"]["left_V65s_pair"] == 1
    assert got["midnight"]["official_expected"] == .08 and board(root, pick(hit=True))["rules"]["midnight"]["gained"] == 0
    assert "Not proven" in board(root, pick())["says"]


def test_a_day_without_a_switch_has_V65s_own_card(root):                                                               # noqa: F811
    root["rates"][3] = (1.01, .8)
    root["official"] = [fixture(1), fixture(3)]
    root["go"](MIDNIGHT + 5*MIN)
    finish(root, {"1": "5-5", "2": "5-4"})
    got = board(root, pick(hit=True))["rules"]
    assert got["midnight"]["lost"] == 1 and got["switch"] == {**got["switch"], "hits": 1, "official_hits": 1, "gained": 0, "lost": 0, "left_V65s_pair": 0}


def test_the_report_and_the_switch(root):                                                                              # noqa: F811
    root["official"] = [fixture(3), fixture(4)]
    root["go"](MIDNIGHT + 5*MIN)
    text = (root["root"] / "v65_1/SHADOW_REPORT.md").read_text()
    assert "chosen at midnight" in text and "Home 1 v Away 1 and Home 2 v Away 2" in text and "The official pick never changes" in text
    assert report.shadow({**R.board(root["root"], KO), "midnight": None}, "shadow")
    M.path(root["root"], DAY).unlink()
    (root["root"] / "v65_1/switch.json").write_text(json.dumps({"mode": "shadow", "parts": {"midnight": "off"}}))
    assert "midnight" not in root["go"](MIDNIGHT + 5*MIN)["days"][DAY] and not M.path(root["root"], DAY).exists()


def test_a_failure_stops_nothing_else(root, monkeypatch):                                                              # noqa: F811
    root["official"] = [fixture(3), fixture(4)]
    root["go"](CHOSEN + 5*MIN)
    monkeypatch.setattr(M, "make", lambda *a: (_ for _ in ()).throw(ValueError("bad file")))
    got = root["go"](MIDNIGHT + 5*MIN)
    assert any("bad file" in p for p in got["problems"]) and got["days"][DAY]["official"]["1"] == got["days"][DAY]["own"]["1"] == "frozen"
