"""Every forecast is graded on its own matches, every price in a grid is valid when the lines are written, and the three
research tracks stay apart. Each test names the defect it would have caught before 30 December 2026."""
from datetime import timedelta
import itertools
import json
import subprocess
import sys

import numpy as np
import pytest

import v67_agents as A
import v67_collect as Q
import v67_config as C
import v67_football as F
import v67_market as K
import v67_math as X
import v67_results as R
import v67_select as S
import v67_tracks as T
import v67_worker as W
from test_v67_repair import KEY, Provider, arrive, early, go, old_prices
from v67_world import DAY, MIDNIGHT, NAMING, REPO, answer, feed, finish, fixtures, price_lists, prices, put, results, settings, true_rates, world
from v66_data import digest


def ticking(*moments):
    """A clock that says each moment once and then stays at the last."""
    left = list(moments)
    return lambda: left.pop(0) if len(left) > 1 else left[0]


def grade(root, rows, scores, at):
    finish(root, rows, scores, at)
    W.run(root, lambda: at + timedelta(minutes=1), {}, only=["zz-audit"])
    return C.read(root / "v67/scoreboard/board.json")


# ------------------------------------------------------------------ 1. the right scores for the right pair

def replaced(root, minutes=600):
    """A+B named and its 120-minute snapshot saved, A+B withdrawn, C+D locked by the automatic route."""
    rows = early(root, [minutes]*6)
    first = MIDNIGHT + timedelta(minutes=minutes)
    pair = [f["fixture_id"] for f in S.nomination(root, DAY)["pair"]]
    arrive(root, rows, first - timedelta(minutes=119))
    snap = root / "v67/comparisons" / DAY / "T-120.json"
    foot = F.Football(root, first - timedelta(minutes=119), C.settings(root)["football"])
    assert S.snapshot(root, DAY, "T-120", foot, None, C.settings(root), lambda: first - timedelta(minutes=119)) == "forecast" and snap.exists()
    S.withdraw(root, DAY, first - timedelta(minutes=100), "called off", C.settings(root))
    off = [{**r, "status": "PST"} if r["fixture_id"] in pair else r for r in rows]
    arrive(root, off, first - timedelta(minutes=24))
    go(root, first - timedelta(minutes=24))
    rec = S.decision(root, DAY)
    assert rec["route"] == "automatic" and not {f["fixture_id"] for f in rec["fixtures"]} & set(pair)
    return rows, pair, rec, C.read(snap), first


def test_a_withdrawn_pair_is_never_paid_with_the_scores_of_its_replacement(tmp_path):
    rows, pair, rec, snap, first = replaced(tmp_path)
    before = (tmp_path / "v67/comparisons" / DAY / "T-120.json").read_bytes()
    said = dict(zip((f["fixture_id"] for f in rec["fixtures"]), (tuple(map(int, x.split("-"))) for x in snap["lines"][0])))
    board = grade(tmp_path, rows, said, first + timedelta(hours=3))             # C+D end with the very scores A+B's snapshot named
    assert C.read(tmp_path / "v67/results" / f"{DAY}.json")["scores"] == snap["lines"][0]
    table = board["private"]["table"]
    assert "T-120" not in table and board["private"]["finished_pairs"] == 1                  # no credit, and not in the number compared
    left = board["private"]["left_out"]
    assert [x["moment"] for x in left] == ["T-120"] and left[0]["why"] == "made for another naming or decision" and set(left[0]["fixtures"]) == set(pair) and left[0]["state"] != "won"
    assert (tmp_path / "v67/comparisons" / DAY / "T-120.json").read_bytes() == before


def test_the_pair_that_took_its_place_gets_its_own_file(tmp_path):
    rows, pair, rec, snap, first = replaced(tmp_path)
    assert S.snapshot_path(tmp_path, DAY, "T-120", rec).name == f"T-120-{rec['sha256'][:10]}.json" and S.belongs(snap, S.nomination(tmp_path, DAY)) and not S.belongs(snap, rec)
    assert A.moments(A.Work(tmp_path, lambda: first - timedelta(minutes=23), {}), DAY)["T-120"]["state"] == "missed"          # never "forecast" from the other pair


def compared(tmp_path, change=None, scores=None):
    """The same pair named, seen 60 minutes before and locked, then finished. ``change``: edits the saved snapshot."""
    rows = early(tmp_path, [300]*6)
    first = MIDNIGHT + timedelta(minutes=300)
    arrive(tmp_path, rows, MIDNIGHT + timedelta(minutes=1))
    go(tmp_path, MIDNIGHT + timedelta(minutes=1))
    arrive(tmp_path, rows, first - timedelta(minutes=59))
    go(tmp_path, first - timedelta(minutes=59))
    path = tmp_path / "v67/comparisons" / DAY / "T-60.json"
    snap, rec = C.read(path), S.decision(tmp_path, DAY)
    if change:
        body = json.loads(json.dumps(snap))
        change(body)
        path.write_text(json.dumps(C.seal(body)))
    said = {f["fixture_id"]: tuple(map(int, x.split("-"))) for f, x in zip(rec["fixtures"], scores or snap["lines"][0])}
    return grade(tmp_path, rows, said, first + timedelta(hours=3)), rec, snap, rows, first


def test_the_same_pair_is_compared_and_can_hit(tmp_path):
    board, rec, snap, rows, first = compared(tmp_path)
    assert board["private"]["table"]["T-60"] == {"pairs": 1, "hits": 1, "gained": 0 if snap["lines"][0] in rec["lines"] else 1, "lost": 0} and board["private"]["left_out"] == []
    again = [grade(tmp_path, rows, {f["fixture_id"]: tuple(map(int, x.split("-"))) for f, x in zip(rec["fixtures"], snap["lines"][0])}, first + timedelta(hours=n)) for n in (4, 5)]
    assert all(b["private"] == board["private"] and b["pairs"] == board["pairs"] for b in again)               # retries and restarts count nothing twice


def swap(body):
    body["identity"], body["matches"], body["lines"] = body["identity"][::-1], body["matches"][::-1], [x[::-1] for x in body["lines"]]


def test_a_swapped_order_is_read_by_the_match_numbers(tmp_path):
    board, *_ = compared(tmp_path, swap, scores=None)
    assert board["private"]["table"]["T-60"]["hits"] == 1


@pytest.mark.parametrize("change, why", [
    (lambda b: b["identity"][0].update(home_team_id=b["identity"][0]["away_team_id"], away_team_id=b["identity"][0]["home_team_id"]), "a team or the kickoff changed"),
    (lambda b: b["identity"][1].update(away_team_id="999"), "a team or the kickoff changed"),
    (lambda b: b["identity"][0].update(kickoff_utc=(MIDNIGHT + timedelta(hours=9)).isoformat()), "a team or the kickoff changed"),
    (lambda b: b["identity"][0].update(fixture_id="777"), "other matches"),
    (lambda b: b.update(decision="0"*64, nomination="1"*64), "another naming or decision"),
    (lambda b: (b.pop("identity"), b.update(matches=[])), "does not say which matches"),
    (lambda b: b.update(issued=(MIDNIGHT + timedelta(hours=6)).isoformat()), "after the first kickoff")])
def test_a_snapshot_that_cannot_be_tied_to_the_pair_is_left_out_with_its_reason(tmp_path, change, why):
    board, *_ = compared(tmp_path, change)
    assert "T-60" not in board["private"]["table"] and why in board["private"]["left_out"][0]["why"]


def test_an_old_snapshot_is_tied_by_the_rows_it_holds(tmp_path):
    board, *_ = compared(tmp_path, lambda b: b.pop("identity"))
    assert board["private"]["table"]["T-60"]["pairs"] == 1


def test_a_corrected_result_moves_every_comparison_once(tmp_path):
    board, rec, snap, rows, first = compared(tmp_path)
    other = {f["fixture_id"]: (7, 7) for f in rec["fixtures"]}
    board = grade(tmp_path, rows, other, first + timedelta(hours=5))
    saved = C.read(tmp_path / "v67/results" / f"{DAY}.json")
    assert saved["state"] == "lost" and len(saved["corrections"]) == 1 and board["private"]["table"]["T-60"] == {"pairs": 1, "hits": 0, "gained": 0, "lost": 0}
    assert S.decision(tmp_path, DAY) == rec


def test_the_private_file_of_another_writers_decision_is_not_used(tmp_path):
    board, rec, *_ = compared(tmp_path)
    assert board["private"]["table"]["rule A"]["pairs"] == 1
    path = tmp_path / "v67/comparisons" / DAY / "lock.json"
    path.write_text(json.dumps(C.seal({**C.read(path), "decision": "0"*64})))
    table = R.comparisons(tmp_path, None, C.settings(tmp_path))["table"]
    assert "rule A" not in table and table["football only"]["pairs"] == 1               # both sources follow from the sealed decision itself


def test_a_match_moved_to_another_day_is_counted_on_that_day(tmp_path):
    """Before, its row on the first day's list hid the valid one of the later day."""
    rows = early(tmp_path, [300]*6)
    arrive(tmp_path, rows, MIDNIGHT + timedelta(minutes=1))
    go(tmp_path, MIDNIGHT + timedelta(minutes=1), ("zz-scores",))
    later = C.later(DAY, 1)
    moved = [{**rows[0], "kickoff_utc": (C.midnight(later) + timedelta(minutes=300)).isoformat()}, *rows[1:]]
    at = C.midnight(later) + timedelta(minutes=1)
    arrive(tmp_path, moved[:1], at)
    go(tmp_path, at, ("zz-scores",))
    end = at + timedelta(hours=9)
    finish(tmp_path, moved, {moved[0]["fixture_id"]: (1, 0)}, end)
    found = R.Scores(tmp_path, end)
    got, _, _ = R.register_rows(tmp_path, found, C.settings(tmp_path))
    assert [(r["day"], r["id"]) for r in got if r["id"] == moved[0]["fixture_id"]] == [(later, moved[0]["fixture_id"])]


@pytest.mark.parametrize("status, state", [("AET", "won"), ("PEN", "won"), ("ABD", "abandoned"), ("CANC", "cancelled"), ("PST", "postponed"), ("AWD", "void")])
def test_only_verified_regulation_time_counts(tmp_path, status, state):
    rows = early(tmp_path, [300]*6)
    arrive(tmp_path, rows, MIDNIGHT + timedelta(minutes=1))
    go(tmp_path, MIDNIGHT + timedelta(minutes=1))
    rec = S.decision(tmp_path, DAY)
    said = dict(zip((f["fixture_id"] for f in rec["fixtures"]), (tuple(map(int, x.split("-"))) for x in rec["lines"][0])))
    end = MIDNIGHT + timedelta(minutes=500)
    done = [{**r, "status": status if r["fixture_id"] == rec["fixtures"][0]["fixture_id"] else "FT", "regulation_score": dict(zip(("home", "away"), said[r["fixture_id"]])), "score_after_extra_time": {"home": 5, "away": 4}} if r["fixture_id"] in said else r for r in rows]
    feed(tmp_path, done, end)
    W.run(tmp_path, lambda: end, {}, only=["zz-audit"])
    assert C.read(tmp_path / "v67/results" / f"{DAY}.json")["state"] == state


# ------------------------------------------------------------------ 2. no old price in a grid

def with_old(root, row, at, minutes, books=("Alpha", "Bravo", "Charlie", "Delta", "Echo"), old=("Echo",), goals=True):
    """Prices received now. ``old`` bookmakers updated theirs ``minutes`` before the six hours are over."""
    for path in (root / "v47_pro_five/odds" / row["fixture_id"]).glob("*.json"):
        path.unlink()
    rec = answer(row, price_lists(true_rates(int(row["home_team_id"]), int(row["away_team_id"])), books=books, seed=3, spread=.05), at)
    was = (at - timedelta(minutes=360 - minutes)).isoformat()
    for q in rec["correct_score_market_quotes"]:
        if q["bookmaker"] in old and not goals:
            q["updated_at_utc"] = was
        if q["bookmaker"] in old and goals:
            q["updated_at_utc"] = was
    for name, kinds in rec["other_markets"].items():
        if name in old:
            for entry in kinds.values():
                entry["update_utc"] = was
    rec.pop("record_sha256")
    put(root / "v47_pro_five/odds" / row["fixture_id"] / f"{at.strftime('%Y%m%dT%H%M%SZ')}_late.json", json.loads(json.dumps({**rec, "record_sha256": digest(rec)})))


def ready(root):
    rows = early(root, [300]*6)
    pair = {f["fixture_id"] for f in S.nomination(root, DAY)["pair"]}
    at = MIDNIGHT + timedelta(minutes=1)
    arrive(root, rows, at)
    return rows, [r for r in rows if r["fixture_id"] in pair], at


def test_a_list_that_runs_out_during_the_lock_is_left_out_though_others_remain(tmp_path):
    rows, pair, at = ready(tmp_path)
    with_old(tmp_path, pair[0], at, 3)                           # valid at the cutoff and at the start of the work, run out when the lines are written
    s, foot = C.settings(tmp_path), F.Football(tmp_path, at, C.settings(tmp_path)["football"])
    clock = ticking(at, at + timedelta(minutes=4))
    assert S.decide(tmp_path, DAY, S.nomination(tmp_path, DAY)["pair"], foot, None, s, clock, "named", S.nomination(tmp_path, DAY)["sha256"]) == ("decided", None)
    rec = S.decision(tmp_path, DAY)
    m = next(m for m in rec["matches"] if m["fixture"]["fixture_id"] == pair[0]["fixture_id"])
    assert "Echo" not in m["market"]["bookmakers"] and len(m["market"]["bookmakers"]) == 4 and "echo" not in m["prices"]["scores"] and "echo" not in m["prices"]["goals"]
    assert all(C.utc(m["market"]["first_expiry"]) >= C.utc(rec["issued"]) for m in rec["matches"]) and S.valid(rec, s) and A.reproduce(rec, s) == []
    clean = tmp_path / "clean"
    rows2, pair2, _ = ready(clean)                               # the grid equals the one of a world where Echo never existed
    with_old(clean, pair2[0], at, 3)
    got, _ = K.answer(clean, S.wide(next(f for f in S.slate(clean, at)[0].values() if str(f["id"]) == pair[0]["fixture_id"])), at, s["market"], until=at + timedelta(minutes=4))
    assert np.allclose(got["grid"].round(10), m["market"]["grid"], atol=1e-9)


def test_a_decision_with_a_list_that_had_run_out_is_not_valid(tmp_path):
    rows, pair, at = ready(tmp_path)
    go(tmp_path, at)
    rec = S.decision(tmp_path, DAY)
    assert S.valid(rec)
    rec["matches"][0]["market"]["first_expiry"] = (C.utc(rec["issued"]) - timedelta(seconds=1)).isoformat()
    assert not S.valid(C.seal(rec))


@pytest.mark.parametrize("what", ["postponed", "moved", "suspended", "withdrawn price"])
def test_the_last_look_before_the_file_is_written(tmp_path, monkeypatch, what):
    """Something changes on disk after the calculation and before the write: nothing is locked, and the next pass tries again."""
    rows, pair, at = ready(tmp_path)
    s, foot, make = C.settings(tmp_path), F.Football(tmp_path, at, C.settings(tmp_path)["football"]), S.make_decision

    def then(*a, **k):
        got = make(*a, **k)
        if what in ("postponed", "moved"):
            change = {"status": "PST"} if what == "postponed" else {"kickoff_utc": (C.utc(pair[0]["kickoff_utc"]) + timedelta(hours=2)).isoformat()}
            feed(tmp_path, [{**r, **change} if r is pair[0] else r for r in rows], at + timedelta(seconds=20))
        else:
            lists = price_lists(true_rates(int(pair[0]["home_team_id"]), int(pair[0]["away_team_id"])), seed=int(pair[0]["fixture_id"]))
            some = ("Alpha",) if what == "suspended" else ()
            if what != "suspended":
                del lists["Alpha"]
            rec = answer(pair[0], lists, at + timedelta(seconds=20), suspended=some)
            put(tmp_path / "v47_pro_five/odds" / pair[0]["fixture_id"] / "20301230T130120Z_late.json", rec)
        return got
    monkeypatch.setattr(S, "make_decision", then)
    state, why = S.decide(tmp_path, DAY, S.nomination(tmp_path, DAY)["pair"], foot, None, s, lambda: at + timedelta(seconds=30), "named")
    assert state == "not yet" and S.decision(tmp_path, DAY) is None and why.startswith(f"{pair[0]['home_team']} v {pair[0]['away_team']}")


def test_no_decision_is_written_after_the_deadline(tmp_path):
    rows, pair, _ = ready(tmp_path)
    first = MIDNIGHT + timedelta(minutes=300)
    at = first - timedelta(minutes=21)
    arrive(tmp_path, rows, at)
    s, foot = C.settings(tmp_path), F.Football(tmp_path, at, C.settings(tmp_path)["football"])
    clock = ticking(at, at, first - timedelta(minutes=19))
    assert S.decide(tmp_path, DAY, S.nomination(tmp_path, DAY)["pair"], foot, None, s, clock, "named")[0] == "not yet" and S.decision(tmp_path, DAY) is None


@pytest.mark.parametrize("fault", ["future receipt", "future update", "other match", "other kickoff", "invalid price", "suspended"])
def test_what_may_not_count_as_a_price(tmp_path, fault):
    rows = world(tmp_path, priced=lambda r: [])
    rec = answer(rows[0], price_lists(true_rates(1, 2), books=("Alpha", "Bravo", "Charlie")), NAMING - timedelta(minutes=5), suspended=("Alpha",) if fault == "suspended" else ())
    for q in rec["correct_score_market_quotes"]:
        if fault == "future receipt":
            q["observed_at_utc"] = (NAMING + timedelta(minutes=5)).isoformat()
        elif q["bookmaker"] == "Alpha":
            q.update({"future update": {"updated_at_utc": (NAMING + timedelta(minutes=1)).isoformat()}, "other match": {"fixture_id": "555"}, "other kickoff": {"kickoff_utc": (C.utc(q["kickoff_utc"]) + timedelta(hours=1)).isoformat()}, "invalid price": {"decimal_odds": 1.0}}.get(fault, {}))
    if fault == "future receipt":
        rec["observed_at_utc"] = (NAMING + timedelta(minutes=5)).isoformat()
    rec.pop("record_sha256")
    put(tmp_path / "v47_pro_five/odds/100/x.json", {**rec, "record_sha256": digest(rec)})
    w = S.wide(next(f for f in S.slate(tmp_path, NAMING)[0].values() if f["id"] == 100))
    assert K.answer(tmp_path, w, NAMING, C.settings(tmp_path)["market"])[0] is None


def test_a_feed_that_is_only_rounded_differently_counts_once(tmp_path):
    lists = {k: v[0] for k, v in price_lists(true_rates(1, 2), books=("Alpha", "Bravo", "Charlie")).items()}
    lists["Copy"] = {s: p*1.001 for s, p in lists["Alpha"].items()}
    kept, copies = K.distinct(lists)
    assert sorted(kept) == ["Alpha", "Bravo", "Charlie"] and copies == [["Copy", "Alpha"]]
    kept, copies = K.distinct(lists, {"Alpha": NAMING, "Bravo": NAMING, "Charlie": NAMING, "Copy": NAMING + timedelta(minutes=9)})
    assert "Copy" in kept and copies == [["Alpha", "Copy"]]              # the copy that lasts longest speaks for the feed


def test_every_attempt_to_renew_a_price_is_written_down(tmp_path):
    rows = world(tmp_path)
    old_prices(tmp_path, rows[:4])
    ask = Provider(rows, NAMING, dead={rows[1]["fixture_id"]})
    real = ask.__call__

    def shaky(key, endpoint, params, **kw):
        if endpoint == "/odds" and str(params.get("fixture")) == rows[2]["fixture_id"]:
            raise ConnectionError("down")
        return real(key, endpoint, params, **kw)
    W.run(tmp_path, lambda: NAMING, KEY, shaky, only=["zz-pairs", "zz-data"])
    seen = {k: v[-1]["result"] for k, v in Q.note(tmp_path, DAY, "naming")["attempts"].items()}
    assert seen == {rows[0]["fixture_id"]: "new prices saved", rows[1]["fixture_id"]: "the provider lists no prices", rows[2]["fixture_id"]: "the provider gave no fresh answer", rows[3]["fixture_id"]: "new prices saved"}
    W.run(tmp_path, lambda: NAMING + timedelta(minutes=26), {}, only=["zz-pairs"])
    why = {r["fixture_id"]: r for r in S.nomination(tmp_path, DAY)["refused_matches"]}
    assert why[rows[2]["fixture_id"]]["asked_again"][0]["result"] == "the provider gave no fresh answer" and "prices" in why[rows[1]["fixture_id"]]["why"]


# ------------------------------------------------------------------ 3. three tracks

def tracked(root, minutes=(300,)*6, at=MIDNIGHT + timedelta(minutes=1), only=("zz-pairs", "zz-scores"), before=None):
    rows = early(root, list(minutes))
    arrive(root, rows, at)
    if before:
        before(rows)
    go(root, at, only)
    go(root, at + timedelta(minutes=2), only)
    return rows


def picks(root, day=DAY):
    return {t: T.saved(root, day, t) for t in T.TRACKS}


def test_each_track_freezes_its_own_five_lines_and_the_combined_one_is_the_decision(tmp_path):
    tracked(tmp_path)
    got, rec = picks(tmp_path), S.decision(tmp_path, DAY)
    assert got["combined"]["decision"] == rec["sha256"] and got["combined"]["identity"] == S.identity(rec["fixtures"]) and "lines" not in got["combined"]
    assert len({r["id"] for r in got.values()}) == 3 and len(list((tmp_path / "v67/decisions").iterdir())) == 1
    for t in T.PRIVATE:
        r = got[t]
        assert r["status"] == "pick" and r["published"] is False and len({tuple(x) for x in r["lines"]}) == 5 and r["coverage"] >= C.LEAST and C.utc(r["issued"]) < S.first_kickoff(r["fixtures"])
    assert T.wrong(tmp_path) == [] and W.check(tmp_path) == []
    before = {t: T.path_of(tmp_path, DAY, t).read_bytes() for t in T.TRACKS}
    go(tmp_path, MIDNIGHT + timedelta(minutes=30), ("zz-pairs", "zz-scores"))
    assert before == {t: T.path_of(tmp_path, DAY, t).read_bytes() for t in T.TRACKS}


def test_each_private_pair_is_the_best_of_its_own_source(tmp_path):
    rows = tracked(tmp_path)
    s, got = C.settings(tmp_path), picks(tmp_path)
    foot = F.Football(tmp_path, C.utc(got["football"]["cutoff"]), s["football"])
    pool = T.qualifying(tmp_path, C.utc(got["football"]["cutoff"]), DAY)
    for t, some in (("football", T.football_rows(pool, foot)[0]), ("bookmakers", T.bookmaker_rows(tmp_path, pool, C.utc(got["bookmakers"]["cutoff"]), None, s["market"])[0])):
        best = max(((sum(r[0] for r in X.five(a["_grid"], b["_grid"], "A")), {a["fixture"]["fixture_id"], b["fixture"]["fixture_id"]}) for a, b in itertools.combinations(some, 2)), key=lambda x: x[0])
        assert best[1] == {f["fixture_id"] for f in got[t]["fixtures"]} and got[t]["pool"]["worked_out"] == len(rows)


def shape(rec):
    return rec["fixtures"], rec["lines"], rec["chances"], rec["basis"]


def test_other_prices_change_nothing_in_the_football_track(tmp_path):
    tracked(tmp_path / "a")
    tracked(tmp_path / "b", before=lambda rows: [prices(tmp_path / "b", r, MIDNIGHT - timedelta(minutes=1), rates=(3.1, .4)) for r in rows])
    a, b = picks(tmp_path / "a"), picks(tmp_path / "b")
    assert shape(a["football"]) == shape(b["football"]) and shape(a["bookmakers"]) != shape(b["bookmakers"])


def test_other_results_change_nothing_in_the_bookmaker_track(tmp_path):
    tracked(tmp_path / "a")
    tracked(tmp_path / "b", before=lambda rows: results(tmp_path / "b", NAMING, seed=44))
    a, b = picks(tmp_path / "a"), picks(tmp_path / "b")
    assert shape(a["bookmakers"]) == shape(b["bookmakers"]) and shape(a["football"]) != shape(b["football"])


def test_the_football_track_opens_no_price_file(tmp_path):
    rows = early(tmp_path, [300]*6)
    at = MIDNIGHT + timedelta(minutes=1)
    arrive(tmp_path, rows, at)
    code = """
import json, os, pathlib, sys, datetime
root, seen = os.path.realpath(sys.argv[1]), set()
def note(event, args):
    if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
        path = os.path.realpath(os.fsdecode(args[0]))
        if path.startswith(root + os.sep):
            seen.add(os.path.relpath(path, root))
import v67_config as C, v67_football as F, v67_tracks as T
sys.addaudithook(note)
at, s = datetime.datetime.fromisoformat(sys.argv[2]), C.settings(pathlib.Path(root))
print(T.freeze(root, sys.argv[3], "football", F.Football(root, at, s["football"]), {k: v for k, v in s.items() if k != "market"} | {"market": {"sha256": "x"}}, lambda: at))
print(json.dumps(sorted(seen)))
"""
    out = subprocess.run([sys.executable, "-c", code, str(tmp_path), at.isoformat(), DAY], capture_output=True, text=True, cwd=REPO)
    state, files = out.stdout.splitlines()[-2:]
    assert state == "pick", out.stderr[-1500:]
    assert not [f for f in json.loads(files) if "odds" in f or "bookmakers" in f or "market_catalog" in f]


def test_a_source_without_data_records_no_pick_and_the_other_goes_on(tmp_path):
    rows = early(tmp_path, [300]*6)                                  # the prices are a day old at the lock: nothing can count
    feed(tmp_path, rows, MIDNIGHT - timedelta(minutes=5))
    go(tmp_path, MIDNIGHT + timedelta(minutes=12), ("zz-scores",))
    got = picks(tmp_path)
    assert got["football"]["status"] == "pick" and got["bookmakers"] is None            # tried again while matches are still to come
    assert "waiting" in C.read(A.report_path(tmp_path, "zz-scores"))["evidence"]["tracks"][DAY]["bookmakers"]
    go(tmp_path, MIDNIGHT + timedelta(hours=4, minutes=1), ("zz-scores",))
    assert picks(tmp_path)["bookmakers"]["status"] == "no pick" and "at least 4" in picks(tmp_path)["bookmakers"]["why"]
    go(tmp_path, MIDNIGHT + timedelta(days=1, minutes=5), ("zz-pairs", "zz-scores"))
    assert picks(tmp_path)["combined"]["status"] == "no pick" and S.decision(tmp_path, DAY) is None


def test_a_broken_track_never_costs_the_lock_or_the_other_track(tmp_path, monkeypatch):
    def broken(*a, **k):
        raise RuntimeError("no football")
    monkeypatch.setattr(T, "football_rows", broken)
    tracked(tmp_path)
    got = picks(tmp_path)
    assert S.decision(tmp_path, DAY) and got["football"] is None and got["bookmakers"]["status"] == "pick" and got["combined"]["status"] == "pick"
    rec = C.read(A.report_path(tmp_path, "zz-scores"))
    assert rec["status"] == "successful" and "no football" in rec["problems"][0]


def test_research_waits_while_a_lock_is_due(tmp_path):
    rows = early(tmp_path, [0]*6)                                    # the register and the lock open at the same minute
    at = MIDNIGHT - timedelta(minutes=59)
    feed(tmp_path, rows, at)
    go(tmp_path, at, ("zz-pairs", "zz-scores"))                      # no fresh prices yet: the lock is still open
    assert S.decision(tmp_path, DAY) is None and picks(tmp_path)["football"] is None
    arrive(tmp_path, rows, at + timedelta(minutes=5))
    go(tmp_path, at + timedelta(minutes=5), ("zz-pairs", "zz-scores"))
    assert S.decision(tmp_path, DAY) and all(picks(tmp_path).values())


def made_up(root, day, track, pair, lines, issued):
    body = {"id": T.number(day, track), "day": day, "track": track, "status": "pick", "fixtures": pair, "identity": S.identity(pair), "lines": lines, "coverage": .1, "issued": issued.isoformat(), "pool": {"worked_out": 6, "fixtures": [f["fixture_id"] for f in pair]}}
    C.write(T.path_of(root, day, track), C.seal(body), once=True)


def test_every_track_is_graded_on_its_own_pair_and_counted_once(tmp_path):
    rows = tracked(tmp_path)
    for t in T.PRIVATE:
        T.path_of(tmp_path, DAY, t).unlink()
    issued, lines = MIDNIGHT + timedelta(minutes=2), [["1-0", "2-1"], ["0-0", "0-0"], ["1-1", "1-1"], ["2-0", "2-0"], ["0-1", "0-1"]]
    made_up(tmp_path, DAY, "football", rows[:2], lines, issued)
    made_up(tmp_path, DAY, "bookmakers", rows[2:4], lines, issued)
    scores = {rows[0]["fixture_id"]: (1, 0), rows[1]["fixture_id"]: (2, 1), rows[2]["fixture_id"]: (2, 1), rows[3]["fixture_id"]: (1, 0), rows[4]["fixture_id"]: (9, 0), rows[5]["fixture_id"]: (0, 9)}
    board = grade(tmp_path, rows, scores, MIDNIGHT + timedelta(minutes=500))
    t = board["tracks"]["table"]
    assert (t["football"]["hits"], t["football"]["settled"]) == (1, 1) and (t["bookmakers"]["hits"], t["bookmakers"]["settled"]) == (0, 1)      # the same scores the other way round are a miss
    assert t["combined"]["settled"] == 1 == board["pairs"]["settled"] and t["combined"]["hits"] == board["pairs"]["won"]
    again = grade(tmp_path, rows, scores, MIDNIGHT + timedelta(minutes=600))
    assert again["tracks"] == board["tracks"]
    corrected = grade(tmp_path, rows, {**scores, rows[0]["fixture_id"]: (3, 3)}, MIDNIGHT + timedelta(minutes=700))
    assert corrected["tracks"]["table"]["football"]["hits"] == 0 and C.read(tmp_path / "v67/track_results" / f"{DAY}.json")["tracks"]["football"]["corrections"] == [{"state": "won", "scores": ["1-0", "2-1"]}]


def test_the_page_never_shows_a_private_pick(tmp_path):
    tracked(tmp_path)
    import v67_site
    shown = json.dumps(v67_site.card(tmp_path, DAY, MIDNIGHT + timedelta(minutes=5))) + v67_site.card_html(v67_site.card(tmp_path, DAY, MIDNIGHT + timedelta(minutes=5)))
    rec, secret = S.decision(tmp_path, DAY), picks(tmp_path)
    for t in T.PRIVATE:
        for f in secret[t]["fixtures"]:
            if f["fixture_id"] not in {x["fixture_id"] for x in rec["fixtures"]}:
                assert f["home_team"] not in shown


def test_all_three_sources_on_the_locked_pair_use_one_rule(tmp_path):
    tracked(tmp_path)
    s, rec = C.settings(tmp_path), S.decision(tmp_path, DAY)
    private = C.read(tmp_path / "v67/comparisons" / DAY / "lock.json")
    assert private["source_rule"] == rec["line_rule"] == X.MAIN and private["identity"] == S.identity(rec["fixtures"]) and private["last_look"]["prices"] == "every list counted"
    f, m, _ = zip(*(S.grids_of(x, s) for x in rec["matches"]))
    want = {"football only": X.D.text(X.five(*f, X.MAIN, floor=C.LEAST)), "bookmakers only": X.D.text(X.five(*m, X.MAIN, floor=C.LEAST))}
    assert {k: private["sources"][k] for k in want} == want == R.same_pair(rec, s)


def test_the_archive_guards_the_new_records():
    from archive_tools.integrity import LOCKED
    day = "data/v67/comparisons/2026-12-31/"
    assert all(LOCKED.match(p) for p in (day + "T-120.json", day + "T-120-0a1b2c3d4e.json", day + "lock.json", "data/v67/tracks/2026-12-31/football.json", "data/v67/decisions/2026-12-31.json"))
    assert not any(LOCKED.match(p) for p in (day + "market.json", "data/v67/track_results/2026-12-31.json", "data/v67/usage/2026-12-31-tracks.json"))
