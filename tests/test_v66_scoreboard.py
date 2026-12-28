"""The three-model comparison, the workers' statuses and the smaller V66 copies."""
from datetime import timedelta
import json
import random

import numpy as np
import pytest

import v66_data as D
import v66_live as L
import v66_scoreboard as S
import v66_site
import zz_agent_v66 as A
from test_v66 import T, run, seed

DAY = "2026-12-29"


def sealed(doc, key):
    return {**doc, key: D.digest(doc)}


def world(root, scores=((0, 0), (1, 0)), v65_lines=None):
    """One day on which V65 and V66 both cover fixtures 100 and 101."""
    games = seed(root)
    rec = run(root)
    grid = np.full((11, 11), 1 / 121)
    grid[1, 1] += 0.05
    grid /= grid.sum()
    legs = [{"fixture": {"fixture_id": str(g["fixture_id"]), "kickoff_utc": g["kickoff_utc"]}, "grid": grid.tolist()} for g in games]
    D.save(root / f"zz_agents/exact_five_big/decisions/{DAY}.json", sealed(
        dict(status="frozen", prediction_engine="V65", issued=T.isoformat(), legs=legs, coverage=0.11,
             lines=v65_lines or [["0-0", "1-0"], ["1-1", "1-1"], ["0-0", "0-0"], ["1-0", "1-0"], ["1-0", "0-0"]]), "record_sha256"))
    path = root / f"zz_agents/v65/register/{DAY}.jsonl"
    path.parent.mkdir(parents=True)
    rows = [sealed(dict(fixture=str(g["fixture_id"]), day=DAY, kickoff=g["kickoff_utc"], made=T.isoformat(), inputs="accepted-prices-1", v65=grid.ravel().tolist()), "sha256") for g in games]
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    now = {}
    for g, score in zip(games, scores):
        f = D.fixture(g, T + timedelta(hours=9))
        if score:
            f.update(status="FT", score=list(score))
        now[f["id"]] = f
    return rec, now


def board(root, now, at=T + timedelta(hours=9)):
    return S.build(root, at, now)


def test_each_model_is_graded_on_its_own_sealed_lines_and_the_same_matches(tmp_path):
    rec, now = world(tmp_path)
    got = board(tmp_path, now)
    want = "win" if any(line[:2] == ["0-0", "1-0"] for line in rec["pair"]["lines"]) else "loss"
    assert (got["pairs"]["V65"]["hits"], got["pairs"]["V65"]["settled"]) == (1, 1)
    assert got["pairs"]["V66"]["hits"] == (want == "win") and got["pairs"]["V66"]["settled"] == 1
    assert got["pairs"]["V66-M"]["predictions"] == 0 and got["matches"]["V66-M"]["n"] == 0
    both = got["common"][0]
    assert (both["n"], got["common"][1]["n"]) == (2, 0) and both["scores"]["V65"]["n"] == both["scores"]["V66"]["n"] == 2
    f = {g["id"]: g for g in rec["games"]}
    loss = -np.mean([np.log(f[100]["grid"][0][0]), np.log(f[101]["grid"][1][0])])
    assert got["matches"]["V66"]["loss"]["mean"] == pytest.approx(loss, abs=1e-5)
    assert got["enough"] is False and got["same_days"]["days"] == 1
    # It agrees with the audit's own, separate grading of the same record.
    own = L.settle(rec, now)
    assert own["state"] == want and got["matches"]["V66"]["exact"]["hits"] == sum(m["exact"] for m in own["matches"].values())


def test_pending_void_late_and_damaged_records_never_count(tmp_path):
    _, now = world(tmp_path, scores=((0, 0), None))
    got = board(tmp_path, now)
    assert got["pairs"]["V65"]["pending"] == got["pairs"]["V66"]["pending"] == 1 and got["pairs"]["V66"]["rate"] is None
    now[101]["status"] = "PST"
    assert board(tmp_path, now)["pairs"]["V66"]["void"] == 1
    path = tmp_path / f"zz_agents/exact_five_big/decisions/{DAY}.json"
    rec = json.loads(path.read_text())
    path.write_text(json.dumps({**rec, "lines": [["9-9", "9-9"]] * 5}))                          # changed after the seal
    late = {k: v for k, v in rec.items() if k != "record_sha256"} | {"issued": (T + timedelta(hours=8)).isoformat()}
    D.save(path.with_name("2026-12-30.json"), sealed(late, "record_sha256"))                       # sealed after kickoff
    got = board(tmp_path, now)
    assert got["records_refused"]["V65"] == 2 and got["pairs"]["V65"]["predictions"] == 0


def test_two_sources_that_disagree_leave_the_match_unsettled(tmp_path):
    _, now = world(tmp_path)
    g = now[100]
    result = dict(provider="API-Football", score_basis="regulation", status="FT", kickoff_utc=D.datetime.fromtimestamp(g["ko"], D.UTC).isoformat(),
                  verified_at_utc=(T + timedelta(hours=9)).isoformat(), home_goals=0, away_goals=0)
    D.save(tmp_path / "v47_pro_five/results/100.json", result)
    assert board(tmp_path, now)["common"][0]["n"] == 2
    D.save(tmp_path / "v47_pro_five/results/100.json", {**result, "home_goals": 3})
    got = board(tmp_path, now)
    assert got["results_in_dispute"] == [100] and got["common"][0]["n"] == 1 and got["pairs"]["V65"]["pending"] == 1


def test_days_without_a_pick_and_ranges():
    rows = [dict(day="2026-12-29", state="win", coverage=0.2, joint=3.0), dict(day="2026-12-31", state="loss", coverage=0.1, joint=5.0), dict(day="2027-01-02", state="pending", coverage=0.1)]
    got = S.pair_table(rows, "V66", "2027-01-02")
    assert (got["days"], got["days_with_pick"], got["days_without_pick"], got["predictions"], got["settled"]) == (4, 2, 2, 3, 2)
    assert got["brier"] == pytest.approx((0.8**2 + 0.1**2) / 2) and got["expected"] == 0.3
    assert S.wilson(1, 15) == [0.0119, 0.2982]                                                       # the interval of the published replay
    assert S.interval([1.0, 2.0], ["a", "a"]) == dict(mean=1.5, low=None, high=None)
    spread = S.interval([1.0, 3.0], ["a", "b"])
    assert spread["low"] == 1.0 and spread["high"] == 3.0


@pytest.mark.parametrize("late,error,lease,want", [(-1, None, 0, "Successful"), (16, None, 0, "Stale"), (200, None, 0, "Disconnected"), (-1, "TimeoutError", 0, "Failed"), (-1, None, 5, "Running"), (16, None, -5, "Stale")])
def test_worker_status_comes_from_its_records(tmp_path, late, error, lease, want):
    at = T - timedelta(minutes=5)
    item = dict(at=at.isoformat(), next=(T - timedelta(minutes=late)).isoformat(), last_success=at.isoformat(), work={"checked": 1, "settled": 0})
    if late > 0:
        item.update(at=(T - timedelta(minutes=late + 5)).isoformat(), last_success=(T - timedelta(minutes=late + 5)).isoformat())
    if error:
        item["error"] = error
    D.save(D.folder(tmp_path) / "agents/zz-audit.json", item)
    if lease:
        D.save(tmp_path / "zz_agents/queue.json", {"open": [dict(agent="zz-audit", kind="v66", status="running", lease_until=(T + timedelta(minutes=lease)).isoformat())]})
    assert A.worker_status(tmp_path, "zz-audit", T)["status"] == want
    assert A.worker_status(tmp_path, "zz-news", T)["status"] == "Disconnected"


def test_training_copies_store_only_what_changed(tmp_path):
    random.seed(4)
    rows = [[1000.0 + i, 500.0 + i, i, i % 40 + 1, i % 39 + 50, i % 4, i % 3, 7, None, None] for i in range(4000)]
    keys = []
    for n in range(D.FULL_COPY_EVERY + 3):
        if n:
            rows = rows[:50 * n] + rows[50 * n + 1:] + [[9e5 + n, 1.0 + n, 9000 + n, 1, 2, 1, 0, 7, [0, 0], 5.0]]
        key = D.digest(rows)
        D.freeze_training(tmp_path, rows, key)
        D.save(D.folder(tmp_path) / f"decisions/2026-12-{n + 1:02d}.json", dict(created=f"2026-12-{n + 1:02d}", training=dict(n=len(rows), digest=key)))
        keys.append((key, len(rows)))
    folder = D.folder(tmp_path) / "training"
    docs = [D.read(folder / f"{k}.json") for k, _ in keys]
    full = [i for i, d in enumerate(docs) if "rows" in d]
    assert full == [0, D.FULL_COPY_EVERY + 1]
    assert (folder / f"{keys[1][0]}.json").stat().st_size < (folder / f"{keys[0][0]}.json").stat().st_size / 20
    for key, n in keys:
        assert D.digest(D.frozen_training(tmp_path, dict(digest=key, n=n))) == key
    (folder / f"{keys[2][0]}.json").unlink()                                                         # a lost link is reported, never guessed
    with pytest.raises(ValueError, match="incomplete"):
        D.frozen_training(tmp_path, dict(digest=keys[5][0], n=keys[5][1]))


def test_later_previews_stay_a_day_unless_their_pair_changes(tmp_path):
    games = [D.fixture(g, T) for g in seed(tmp_path)]
    old = dict(created=T.isoformat(), games=[dict(g) for g in games], pair=dict(ids=[100, 101]))
    later = T + timedelta(hours=5)
    fresh = [dict(g, seen=later.timestamp()) for g in games]
    assert L.hold_preview(old, 5, later, fresh) and not L.hold_preview(old, 1, later, fresh)
    assert L.hold_preview(old, 1, T + timedelta(hours=1), games)
    assert not L.hold_preview(old, 5, T + timedelta(hours=25), fresh)
    assert not L.hold_preview(old, 5, later, [dict(fresh[0], status="PST"), fresh[1]])
    assert not L.hold_preview(old, 5, later, [dict(fresh[0], ko=fresh[0]["ko"] + 60), fresh[1]])
    assert not L.hold_preview(old, 5, later, fresh[1:]) and not L.hold_preview(None, 5, later, fresh)
    p = D.folder(tmp_path) / "previews/x.json"
    D.save(p, {"n": 1})
    D.save(p, {"n": 2})
    assert not (D.folder(tmp_path) / "history/previews").exists()


def test_pages_show_the_comparison_and_plain_reasons(tmp_path):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    _, now = world(tmp_path)
    base = D.folder(tmp_path)
    D.save(base / "scoreboard.json", board(tmp_path, now))
    D.save(base / "market_status.json", dict(at=T.isoformat(), days={DAY: dict(state="waiting for two priced fixtures", checks={"MISSING": 4, "eligible": 1})}))
    at = AppTest.from_string(f"from pathlib import Path\nimport streamlit as st,v66_site\nv66_site.render(st,Path({str(tmp_path)!r}))").run()
    at.date_input[0].set_value(T.astimezone(D.SYD).date()).run()
    at.selectbox[0].select("Model Accuracy").run()
    assert not at.exception and list(at.table[0].value.columns)[1:] == ["V65", "V66", "V66 + Books"]
    assert "Too early" in at.warning[0].value
    at.selectbox[0].select("V66 + Bookmakers").run()
    assert not at.exception and at.table[0].value["Reason"].tolist() == ["No correct-score prices"]
    at.selectbox[0].select("Agent Status").run()
    assert not at.exception and set(at.table[0].value["Status"]) == {"Disconnected"}


def test_the_long_replay_is_shown_as_a_replay_only(tmp_path):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    seed(tmp_path)
    at = AppTest.from_string(f"from pathlib import Path\nimport streamlit as st,v66_site\nv66_site.render(st,Path({str(tmp_path)!r}))").run()
    at.selectbox[0].select("Backtesting").run()
    text = " ".join(m.value for m in at.markdown)
    assert not at.exception and "100 times, 13.9%" in text and "promised 18.8%" in text
    assert "not counted under Model Accuracy" in " ".join(c.value for c in at.caption)


def test_the_long_replay_uses_no_later_match(tmp_path):
    """The replay's training set ends before each week, and its best pair is the true best of all pairs."""
    import importlib.util
    import v66_model as M
    spec = importlib.util.spec_from_file_location("long_replay", D.Path(__file__).parents[1] / "research/v66/long_replay.py")
    R = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(R)
    rng = np.random.default_rng(1)
    games = [dict(id=i, h=2 * i + 1, a=2 * i + 2, day="x", grid=M.fold(np.outer(M.pmf(u), M.pmf(v)))) for i, (u, v) in enumerate(rng.uniform(0.3, 2.5, (40, 2)))]
    assert R.best_pair(games) == M.rank(games, keep=False)[0]
    before = dict(M.SETTINGS)
    rows = [(1000.0 + i, 500.0 + i, i, 1 + i % 4, 5 + i % 3, i % 3, i % 2, 1, None, None) for i in range(60)]
    R.fits(rows, 2000.0, R.ARMS)
    assert M.SETTINGS == before
    with pytest.raises(ValueError, match="late training"):
        R.fits(rows, 1010.0, {"A": (12, None, "A")})


def test_the_weight_of_the_prices_is_learned_from_earlier_days_only(tmp_path, monkeypatch):
    import v66_books as B
    study = D.read(B.STUDY)
    share, seen = B.share_for(tmp_path, "2027-01-10")
    assert share == study["best"] == 0.9 and seen["study"] == study["matches"] > 3000 and seen["own"] == 0
    # Its own results move the weight, but only for days after them. Here the football model is always right.
    small = dict(study, matches=2)
    monkeypatch.setattr(B, "STUDY", tmp_path / "study.json")
    D.save(B.STUDY, small)
    grid = np.full((11, 11), 0.2 / 120)
    grid[3, 2] = 0.8
    quoted = {"0-0": 0.6, "1-0": 0.3, "3-2": 0.1}
    game = dict(id=1, football_grid=grid.tolist(), prices=dict(probabilities=quoted))
    monkeypatch.setattr(B, "verify", lambda rec: True)
    for n in range(1, 4):
        lock = dict(sha=f"s{n}", games=[game])
        D.save(D.folder(tmp_path) / f"market_locks/2027-01-0{n}.json", lock)
        D.save(D.folder(tmp_path) / f"market_results/2027-01-0{n}.json", dict(source_sha=f"s{n}", matches={"1": dict(state="finished", score="3-2")}))
    assert B.share_for(tmp_path, "2027-01-01") == (0.9, dict(study=2, own=0, study_sha=D.digest(small)))
    late, seen = B.share_for(tmp_path, "2027-01-04")
    assert seen["own"] == 3 and late < 0.5
    D.save(D.folder(tmp_path) / "market_results/2027-01-03.json", dict(source_sha="other", matches={"1": dict(state="finished", score="3-2")}))
    assert B.share_for(tmp_path, "2027-01-04")[1]["own"] == 2                       # a grade of another record is not used
    B.STUDY.unlink()
    assert B.share_for(tmp_path, "2027-01-04")[0] == B.EVEN


def test_mixing_moves_only_quoted_scores_and_keeps_the_total():
    import v66_books as B
    grid = np.random.default_rng(2).dirichlet(np.ones(121)).reshape(11, 11)
    quoted = {(0, 0): 0.5, (1, 0): 0.3, (1, 1): 0.2}
    for share in (0, 0.5, 0.9, 1):
        q, mass = B.mixed(grid, quoted, share)
        assert q.sum() == pytest.approx(1) and q[5, 5] == grid[5, 5]
        assert mass == pytest.approx(grid[0, 0] + grid[1, 0] + grid[1, 1])
        assert q[0, 0] == pytest.approx((1 - share) * grid[0, 0] + share * mass * 0.5)
    assert np.array_equal(B.mixed(grid, quoted, 0)[0], grid)
