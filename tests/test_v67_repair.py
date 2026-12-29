"""The defects found on 29 December 2026, each with the test that would have caught it.

1. The replay knew the final scores of matches that were still being played.
2. The naming judged a price at the moment it had come, not at the moment of the choice.
3. Nothing could be made before the lock, and a match at midnight Sydney was never in the day's register.
"""
from datetime import timedelta
import sys

import numpy as np
import pytest

import v67_agents as A
import v67_collect as Q
import v67_config as C
import v67_market as K
import v67_math as X
import v67_select as S
import v67_worker as W
from v67_world import DAY, MIDNIGHT, NAMING, REPO, feed, fixtures, price_lists, prices, put, settings, results, true_rates, world

sys.path.insert(0, str(REPO / "research" / "v67"))
import replay as Y                                          # noqa: E402

KEY = {"API_FOOTBALL_KEY": "test"}


# ------------------------------------------------------------------ 1. nothing from the future in a replay

def past(rounds=24, teams=12, seed=3, gap=4*86400):
    """Results of one league, six matches a round at the same minute, each known three hours after kickoff."""
    rng, rows, n, base = np.random.default_rng(seed), [], 1, 1_760_000_000.
    for r in range(rounds):
        order = rng.permutation(np.arange(1, teams + 1))
        for h, a in zip(order[::2], order[1::2]):
            k = base + r*gap
            rows.append((k + Y.KNOWN_AFTER, k, n, int(h), int(a), int(rng.poisson(1.5)), int(rng.poisson(1.1)), 1, None, None))
            n += 1
    return rows, base + rounds*gap


def walked(rows, start, fid, **how):
    got = Y.walk_features("nowhere", sorted(rows, key=lambda r: (r[1], r[2])), start, extra={}, **how)
    row = next(x for x in got if x[0][2] == fid)
    return row[1], row[2]


def scored(row, home, away):
    return (*row[:5], home, away, *row[7:])


@pytest.mark.parametrize("minutes", [0, 15, 60, 119, 200])
def test_a_match_still_being_played_moves_no_other_forecast(minutes):
    rows, t = past()
    other = (t + Y.KNOWN_AFTER, t, 900, 1, 2, 0, 0, 1, None, None)
    asked = (t + 60*minutes + Y.KNOWN_AFTER, t + 60*minutes, 901, 3, 4, 1, 1, 1, None, None)
    said = [walked([*rows, scored(other, *score), asked], t, 901) for score in ((0, 0), (6, 5))]
    assert said[0] == said[1]
    before = [walked([*rows, scored(other, *score), asked], t, 901, fault=True) for score in ((0, 0), (6, 5))]
    assert before[0] != before[1]                            # the order that was replaced: this test can fail


def test_a_result_counts_once_it_had_arrived_and_not_before():
    rows, t = past()
    late = lambda hours: (t + hours*3600, t, 900, 1, 2, 6, 5, 1, None, None)                                # noqa: E731
    asked = (t + 6*3600 + Y.KNOWN_AFTER, t + 6*3600, 901, 1, 4, 1, 1, 1, None, None)          # frozen five hours after the other kickoff
    without = walked([*rows, asked], t, 901)
    assert walked([*rows, late(3), asked], t, 901) != without
    assert walked([*rows, late(20), asked], t, 901) == without          # its genuine receipt came after the cutoff


def test_no_result_unknown_at_a_cutoff_changes_any_earlier_forecast():
    """The rule itself, on a crowded fortnight: change every result that had not arrived, and nothing moves."""
    rows, t = past()
    rng = np.random.default_rng(8)
    busy = [(k + Y.KNOWN_AFTER + float(rng.choice([0, 5400, 40000])), k, 1000 + i, *(int(x) for x in rng.choice(np.arange(1, 13), 2, replace=False)), 1, 1, 1, None, None)
            for i, k in enumerate(sorted(t + float(x) for x in rng.integers(0, 14*86400, 60)))]
    every = Y.walk_features("nowhere", sorted([*rows, *busy], key=lambda r: (r[1], r[2])), t, extra={})
    for row, seen, features, _ in every[::7]:
        changed = [scored(r, 7, 7) if r[0] > Y.frozen(row) else r for r in busy]
        assert walked([*rows, *changed], t, row[2]) == (seen, features)


def test_the_common_cutoff_of_a_day_is_the_same_for_every_match():
    """With one cutoff for the whole pool, no result of that day can reach any forecast of the day."""
    rows, t = past()
    day = [(t + 3600*h + Y.KNOWN_AFTER, t + 3600*h, 900 + h, 2*h + 1, 2*h + 2, 1, 1, 1, None, None) for h in range(5)]
    common = {"cutoff": lambda r: t}
    before = Y.walk_features("nowhere", [*rows, *day], t, extra={}, **common)
    after = Y.walk_features("nowhere", [*rows, *(scored(r, 8, 0) for r in day)], t, extra={}, **common)
    assert [x[1:] for x in before] == [x[1:] for x in after]


def test_a_saved_step_is_made_again_when_its_code_changes(tmp_path, monkeypatch):
    made = []
    make = lambda: made.append(1) or len(made)                                                              # noqa: E731
    for name in ("a.py", "b.py"):
        (tmp_path / name).write_text("1")
    monkeypatch.setattr(Y, "HERE", tmp_path / "research" / "v67")
    keep = tmp_path / "work" / "x.pkl"
    assert [Y.kept(keep, make, ("a.py",)) for _ in range(2)] == [1, 1]
    (tmp_path / "b.py").write_text("2")
    assert Y.kept(keep, make, ("a.py",)) == 1
    (tmp_path / "a.py").write_text("2")
    assert Y.kept(keep, make, ("a.py",)) == 2
    keep.write_bytes(b"\x80\x04K\x01.")                      # a file of the time before the mark
    assert Y.kept(keep, make, ("a.py",)) == 3


# ------------------------------------------------------------------ 2. the age of a price is its age now

class Provider:
    """API-Football as V67 asks it: single matches and whole dates by pages of ten."""

    def __init__(self, rows, at, used=100, dead=()):
        self.rows, self.at, self.used, self.dead, self.asked = rows, at, used, set(dead), []

    def item(self, r):
        lists, stamp = price_lists(true_rates(int(r["home_team_id"]), int(r["away_team_id"])), seed=int(r["fixture_id"])), (self.at - timedelta(minutes=10)).isoformat()
        return {"fixture": {"id": int(r["fixture_id"]), "date": r["kickoff_utc"]}, "update": stamp, "bookmakers": [{"name": n, "bets": [
            {"name": "Exact Score", "values": [{"value": f"{h}:{a}", "odd": str(p)} for (h, a), p in s.items()]}, {"name": "Match Winner", "values": [{"value": k, "odd": str(v)} for k, v in o["1x2"].items()]},
            {"name": "Goals Over/Under", "values": [{"value": k, "odd": str(v)} for k, v in o["over_under"].items()]}]} for n, (s, o) in lists.items()]}

    def __call__(self, key, endpoint, params, with_metadata=False, max_cache_age_seconds=None):
        if endpoint == "/status":
            return {"data": {"subscription": {"active": True}, "requests": {"current": self.used, "limit_day": 7500}}, "metadata": {}}
        self.asked.append((endpoint, dict(params)))
        data = []
        if endpoint == "/odds":
            some = [r for r in self.rows if r["fixture_id"] not in self.dead and (r["fixture_id"] == str(params["fixture"]) if "fixture" in params else r["kickoff_utc"][:10] == params["date"])]
            page = params.get("page", 1)
            data = [self.item(r) for r in some[10*(page - 1):10*page]]
        return {"data": data, "metadata": {"retrieved_at_utc": self.at.isoformat(), "fetched_at_utc": self.at.isoformat(), "stale": False}}

    def odds(self):
        return [p for e, p in self.asked if e == "/odds"]


def old_prices(root, rows, at=NAMING):
    """The answers of ``rows`` arrived five hours ago: good then, expired now."""
    for r in rows:
        for path in (root / "v47_pro_five/odds" / r["fixture_id"]).glob("*.json"):
            path.unlink()
        prices(root, r, at - timedelta(hours=5))


def best_pair(rec):
    return {f["fixture_id"] for f in rec["pair"]}


def test_an_expired_price_is_never_judged_as_if_it_were_new(tmp_path):
    rows = world(tmp_path / "all")
    W.run(tmp_path / "all", lambda: NAMING, {}, only=["zz-pairs"])
    first = S.nomination(tmp_path / "all", DAY)
    stale = [r for r in rows if r["fixture_id"] in best_pair(first)]
    world(tmp_path / "some")
    old_prices(tmp_path / "some", stale)
    W.run(tmp_path / "some", lambda: NAMING, {}, only=["zz-data", "zz-pairs"])                  # no key: nothing can be asked for again
    rec = S.nomination(tmp_path / "some", DAY)
    assert not best_pair(rec) & best_pair(first) and rec["worked_out"] == len(rows) - 2          # the choice changed, as on 30 December
    why = {r["fixture_id"]: r for r in rec["refused_matches"]}
    assert all("expired" in why[r["fixture_id"]]["why"] and why[r["fixture_id"]]["prices_received"] for r in stale)
    assert rec["prices"]["expired"] == 0 and rec["price_rule"] == C.PRICE_RULE and rec["prices"]["oldest_receipt_minutes"] <= 90
    grids = C.read(tmp_path / "some/v67/selections" / f"{DAY}.json")
    assert {m["market"]["judged_at"] for m in grids["matches"]} == {rec["cutoff"]} and all(C.utc(m["market"]["expires"]) >= C.utc(rec["made"]) for m in grids["matches"])


def test_the_reliability_uses_the_real_age(tmp_path):
    rows = world(tmp_path)
    prices(tmp_path, rows[0], NAMING - timedelta(minutes=80), updated=NAMING - timedelta(minutes=300))
    for path in (tmp_path / "v47_pro_five/odds" / rows[0]["fixture_id"]).glob("*T0720*.json"):
        path.unlink()
    s, foot = C.settings(tmp_path), None
    import v67_football as F
    foot = F.Football(tmp_path, NAMING, s["football"])
    row = next(r for r in S.evaluate(tmp_path, S.day_list(tmp_path, NAMING, DAY)[0], foot, s)[0] if r["fixture"]["fixture_id"] == rows[0]["fixture_id"])
    assert row["market"]["age_minutes"] == 300 and row["market"]["ages"] == {"update": {"middle": 300, "oldest": 300}, "receipt": {"middle": 80, "oldest": 80}}
    S.ranking(tmp_path, [row], NAMING)
    assert row["reliability"]["price_age_minutes"] == 300 and row["reliability"]["value"] == pytest.approx(S.reliability(300, row["gap"], *S.known_team_news(tmp_path, row, NAMING)), abs=1e-6)
    assert S.price_ages(row, NAMING + timedelta(minutes=5))["ages"]["receipt"]["oldest"] == 85 and S.price_ages(row, NAMING + timedelta(minutes=5))["expires_in_minutes"] == 5


def test_a_price_that_runs_out_during_the_calculation_is_dropped(tmp_path):
    rows = world(tmp_path)
    for path in (tmp_path / "v47_pro_five/odds" / rows[3]["fixture_id"]).glob("*.json"):
        path.unlink()
    prices(tmp_path, rows[3], NAMING - timedelta(minutes=87, seconds=30))
    s, moments = C.settings(tmp_path), [NAMING, NAMING + timedelta(minutes=3)]
    import v67_football as F
    (rec, grids), why = S.name_pair(tmp_path, DAY, F.Football(tmp_path, NAMING, s["football"]), s, lambda: moments.pop(0) if len(moments) > 1 else moments[0])
    assert why is None and rec["refused"]["prices: expired during the calculation"] == 1 and rows[3]["fixture_id"] not in {m["fixture"]["fixture_id"] for m in grids["matches"]}


def test_expired_candidates_are_asked_for_again_before_the_ranking(tmp_path):
    rows = world(tmp_path)
    old_prices(tmp_path, rows[:5])
    ask = Provider(rows, NAMING)
    states, _ = W.run(tmp_path, lambda: NAMING, KEY, ask, only=["zz-pairs", "zz-data"])
    assert not S.nomination(tmp_path, DAY) and "ran out" in C.read(A.report_path(tmp_path, "zz-pairs"))["evidence"]["days"][DAY]["why"]
    assert sorted(str(p["fixture"]) for p in ask.odds()) == sorted(r["fixture_id"] for r in rows[:5])
    W.run(tmp_path, lambda: NAMING + timedelta(minutes=1), KEY, ask, only=["zz-pairs", "zz-data"])
    rec = S.nomination(tmp_path, DAY)
    assert rec["worked_out"] == len(rows) and rec["prices"]["expired"] == 0 and len(ask.odds()) == 5          # the whole pool again, and nothing asked twice


def test_many_expired_candidates_are_asked_for_by_whole_pages(tmp_path):
    settings(tmp_path)
    results(tmp_path, NAMING)
    rows = fixtures(MIDNIGHT, 12, 1)
    feed(tmp_path, rows, NAMING - timedelta(minutes=20))
    put(tmp_path / "v47_pro_five/ahead_prices.json", {"day": DAY, "at": NAMING.isoformat(), "asked": 0, "left": 0})
    for r in rows:
        prices(tmp_path, r, NAMING - timedelta(hours=5))
    ask = Provider(rows, NAMING)
    for n in range(3):
        W.run(tmp_path, lambda n=n: NAMING + timedelta(minutes=n), KEY, ask, only=["zz-pairs", "zz-data"])
    assert {(p.get("date"), p.get("page")) for p in ask.odds()} == {("2026-12-30", 1), ("2026-12-30", 2)} and S.nomination(tmp_path, DAY)["worked_out"] == 12


def test_a_full_pass_does_not_end_the_wait(tmp_path, monkeypatch):
    """The limit of one pass is no refusal: the naming still waits for the rest."""
    rows = world(tmp_path)
    old_prices(tmp_path, rows)
    monkeypatch.setattr(Q, "PER_PASS", 7)                      # four fixture lists come first
    ask = Provider(rows, NAMING)
    for n in range(4):
        W.run(tmp_path, lambda n=n: NAMING + timedelta(minutes=n), KEY, ask, only=["zz-pairs", "zz-data"])
        if n == 0:
            assert len(ask.odds()) == 3 and Q.waiting(tmp_path, NAMING + timedelta(minutes=1), DAY) == 5
    assert S.nomination(tmp_path, DAY)["worked_out"] == len(rows) and len(ask.odds()) == len(rows)


def test_the_wait_for_new_prices_ends(tmp_path):
    rows = world(tmp_path)
    old_prices(tmp_path, rows[:2])
    at = lambda m: (lambda: NAMING + timedelta(minutes=m))                                                  # noqa: E731
    assert A.day_state(A.Work(tmp_path, at(0), {}), DAY)[0] == "no pair yet"                    # zz-data stands still: nobody asks
    assert A.day_state(A.Work(tmp_path, at(24), {}), DAY)[0] == "no pair yet"
    assert A.day_state(A.Work(tmp_path, at(25), {}), DAY)[0] == "named" and S.nomination(tmp_path, DAY)["worked_out"] == len(rows) - 2


def test_the_refresh_leaves_the_pair_and_the_official_pick_their_requests(tmp_path):
    rows = world(tmp_path)
    old_prices(tmp_path, rows)
    C.write(tmp_path / "v67/usage" / f"{NAMING.date()}.json", {"day": str(NAMING.date()), "sent": Q.PER_DAY - Q.KEEP_FOR_PAIR, "by": {}})
    ask = Provider(rows, NAMING)
    got = Q.collect(tmp_path, NAMING, KEY, ask)
    assert not ask.odds() and "kept for its pair" in got["day_prices"][f"{DAY} naming"]["why_not"] and got["why_not"] is None      # the pair itself could still ask
    (tmp_path / "v67/usage" / f"{NAMING.date()}.json").unlink()
    ask = Provider(rows, NAMING, used=4600)                    # above 60% of the account's day
    assert "official work" in Q.collect(tmp_path, NAMING, KEY, ask)["day_prices"][f"{DAY} naming"]["why_not"] and not ask.odds()
    assert Q.PER_DAY == 90 and Q.PER_PASS == 12 and sum(Q.PURPOSES[k] for k in ("naming", "register")) <= Q.PER_DAY - Q.KEEP_FOR_PAIR
    assert S.nomination(tmp_path, DAY) is None and A.day_state(A.Work(tmp_path, lambda: NAMING, {}), DAY)[1].startswith("0 of 8")      # an honest reason, no pick


def test_a_copy_of_a_list_does_not_keep_a_match_usable(tmp_path):
    """Four names, three different lists. The match is good only until the oldest of the three runs out."""
    rows = world(tmp_path, priced=lambda r: [])
    lists = price_lists(true_rates(1, 2), books=("Alpha", "Bravo", "Charlie", "Delta"))
    lists["Bravo"] = lists["Alpha"]
    import json
    from v67_world import answer
    from v66_data import digest
    at = NAMING - timedelta(minutes=10)
    rec = answer(rows[0], lists, at)
    old = (NAMING - timedelta(minutes=350)).isoformat()
    for q in rec["correct_score_market_quotes"]:
        if q["bookmaker"] == "Delta":
            q["updated_at_utc"] = old
    rec = {k: v for k, v in rec.items() if k != "record_sha256"}
    put(tmp_path / "v47_pro_five/odds/100/x.json", json.loads(json.dumps({**rec, "record_sha256": digest(rec)})))
    w = S.wide(next(f for f in S.slate(tmp_path, NAMING)[0].values() if f["id"] == 100))
    got, _ = K.answer(tmp_path, w, NAMING, C.settings(tmp_path)["market"])
    assert got["same_feed"] == [["bravo", "alpha"]] and C.utc(got["expires"]) == NAMING + timedelta(minutes=10)
    assert K.state(tmp_path, w, NAMING) == "fresh" and K.answer(tmp_path, w, NAMING + timedelta(minutes=11), C.settings(tmp_path)["market"])[0] is None


# ------------------------------------------------------------------ 3. midnight kickoffs, moments before the lock

def early(root, minutes, day=DAY, at=NAMING):
    """A day whose matches start ``minutes`` after midnight Sydney, named."""
    settings(root)
    results(root, at)
    start = C.midnight(day)
    rows = [{**r, "kickoff_utc": (start + timedelta(minutes=m)).isoformat()} for r, m in zip(fixtures(start, len(minutes)), minutes)]
    feed(root, rows, at - timedelta(minutes=20))
    put(root / "v47_pro_five/ahead_prices.json", {"day": day, "at": (at - timedelta(minutes=5)).isoformat(), "asked": 0, "left": 0})
    for r in rows:
        prices(root, r, at - timedelta(minutes=10))
    W.run(root, lambda: at, {}, only=["zz-pairs"])
    assert S.nomination(root, day)
    return rows


def arrive(root, rows, at):
    feed(root, rows, at - timedelta(minutes=12))
    for r in rows:
        prices(root, r, at - timedelta(minutes=8))


def go(root, at, only=("zz-pairs",)):
    return W.run(root, lambda: at, {}, only=list(only))


@pytest.mark.parametrize("minutes", [0, 30])
def test_a_kickoff_just_after_midnight_gets_every_moment_and_one_lock(tmp_path, minutes):
    rows = early(tmp_path, [minutes]*6)
    first = MIDNIGHT + timedelta(minutes=minutes)
    assert S.lock_opens(DAY, first) == first - timedelta(minutes=60)
    named = S.path_of(tmp_path, "nominations", DAY).read_bytes()
    arrive(tmp_path, rows, first - timedelta(minutes=119))
    go(tmp_path, first - timedelta(minutes=119))
    snap = C.read(S.path_of(tmp_path, "comparisons", DAY, "T-120"))
    assert snap["status"] == "forecast" and snap["basis"] == "nomination" and snap["decision"] is None and snap["lines_kept"] is None and snap["published"] is False
    assert S.decision(tmp_path, DAY) is None                                       # a snapshot is no lock
    import v67_site
    assert v67_site.card(tmp_path, DAY, first - timedelta(minutes=119))["lines"] is None        # and never shown as a pick
    arrive(tmp_path, rows, first - timedelta(minutes=59))
    go(tmp_path, first - timedelta(minutes=59))
    rec, before = S.decision(tmp_path, DAY), S.path_of(tmp_path, "decisions", DAY).read_bytes()
    assert rec["route"] == "named" and rec["nomination"] == snap["nomination"] and C.utc(rec["issued"]) < MIDNIGHT and S.valid(rec, C.settings(tmp_path))
    assert all(m["market"]["at_lock"]["expires_in_minutes"] > 0 for m in rec["matches"])
    for left in (57, 29, 24):
        arrive(tmp_path, rows, first - timedelta(minutes=left))
        go(tmp_path, first - timedelta(minutes=left))
    for name in ("T-60", "T-30", "T-25"):
        got = C.read(S.path_of(tmp_path, "comparisons", DAY, name))
        assert got["basis"] == "decision" and got["decision"] == rec["sha256"] and got["lines_kept"] is not None
    assert S.path_of(tmp_path, "decisions", DAY).read_bytes() == before and S.path_of(tmp_path, "nominations", DAY).read_bytes() == named
    moments = C.read(A.report_path(tmp_path, "zz-pairs"))["evidence"]["days"][DAY]["moments"]
    assert {k: v["state"] for k, v in moments.items()} == dict.fromkeys(C.STAGES, "forecast")


def test_a_match_at_midnight_is_in_the_days_register(tmp_path):
    rows = early(tmp_path, [0, 0, 30, 60, 300, 600])
    opens = MIDNIGHT - timedelta(minutes=60)
    go(tmp_path, opens - timedelta(minutes=1), ("zz-scores",))
    assert not S.path_of(tmp_path, "combined", DAY).exists()
    arrive(tmp_path, rows, opens + timedelta(minutes=1))
    _, after = go(tmp_path, opens + timedelta(minutes=1), ("zz-scores",))
    rec = C.read(S.path_of(tmp_path, "combined", DAY))
    assert {m["fixture"]["fixture_id"] for m in rec["matches"]} == {r["fixture_id"] for r in rows}
    assert all(C.utc(m["fixture"]["kickoff_utc"]) > C.utc(rec["issued"]) for m in rec["matches"]) and {m["market"]["judged_at"] for m in rec["matches"]} == {rec["cutoff"]}
    before = S.path_of(tmp_path, "combined", DAY).read_bytes()
    go(tmp_path, MIDNIGHT + timedelta(minutes=5), ("zz-scores",))
    assert S.path_of(tmp_path, "combined", DAY).read_bytes() == before


def test_a_late_register_still_holds_what_has_not_started(tmp_path):
    rows = early(tmp_path, [0, 0, 300, 360, 420, 480])
    late = MIDNIGHT + timedelta(minutes=50)
    arrive(tmp_path, rows, late)
    go(tmp_path, late, ("zz-scores",))
    assert len(C.read(S.path_of(tmp_path, "combined", DAY))["matches"]) == 4
    assert S.register_opens(tmp_path, DAY, MIDNIGHT - timedelta(hours=3)) == MIDNIGHT - timedelta(minutes=60)


@pytest.mark.parametrize("gap", [0, 45, 300, 1300])
def test_any_gap_between_the_two_kickoffs_locks_by_the_first(tmp_path, gap):
    rows = early(tmp_path, [120, 120, 120 + gap, 120 + gap][:2] + [120 + gap]*2)
    pair = S.nomination(tmp_path, DAY)["pair"]
    first = S.first_kickoff(pair)
    assert S.lock_opens(DAY, first) == MIDNIGHT
    arrive(tmp_path, rows, MIDNIGHT + timedelta(minutes=1))
    go(tmp_path, MIDNIGHT + timedelta(minutes=1))
    rec = S.decision(tmp_path, DAY)
    assert C.utc(rec["first_kickoff"]) == first and {C.utc(m["market"]["judged_at"]) for m in rec["matches"]} == {C.utc(rec["cutoff"])}


@pytest.mark.parametrize("day, hours", [("2027-04-04", 25), ("2027-10-03", 23)])
def test_midnight_kickoffs_on_the_nights_the_clocks_change(tmp_path, day, hours):
    start = C.midnight(day)
    assert (C.midnight(C.later(day, 1)) - start) == timedelta(hours=hours)
    at = C.opens(day) + timedelta(minutes=30)
    rows = early(tmp_path, [0]*4, day, at)
    arrive(tmp_path, rows, start - timedelta(minutes=118))
    go(tmp_path, start - timedelta(minutes=118))
    arrive(tmp_path, rows, start - timedelta(minutes=58))
    go(tmp_path, start - timedelta(minutes=58))
    rec = S.decision(tmp_path, day)
    assert rec["day"] == day and S.valid(rec) and C.read(S.path_of(tmp_path, "comparisons", day, "T-120"))["basis"] == "nomination"


def test_a_late_run_still_locks_and_says_which_moments_were_missed(tmp_path):
    rows = early(tmp_path, [0]*4)
    late = MIDNIGHT - timedelta(minutes=22)                                       # GitHub started the run 38 minutes late
    arrive(tmp_path, rows, late)
    go(tmp_path, late)
    assert S.decision(tmp_path, DAY)["route"] == "named"
    moments = C.read(A.report_path(tmp_path, "zz-pairs"))["evidence"]["days"][DAY]["moments"]
    assert moments["T-120"]["state"] == moments["T-60"]["state"] == "missed" and not S.path_of(tmp_path, "comparisons", DAY, "T-120").exists()


def test_a_snapshot_waits_for_prices_that_are_on_their_way(tmp_path):
    rows = early(tmp_path, [0]*4)
    at = MIDNIGHT - timedelta(minutes=120)
    go(tmp_path, at)
    assert not S.path_of(tmp_path, "comparisons", DAY, "T-120").exists()          # the stored prices are a day old
    arrive(tmp_path, rows, at + timedelta(minutes=3))
    go(tmp_path, at + timedelta(minutes=3))
    assert C.read(S.path_of(tmp_path, "comparisons", DAY, "T-120"))["status"] == "forecast"


def test_without_new_prices_the_moment_and_the_day_say_why(tmp_path):
    rows = early(tmp_path, [0]*4)
    feed(tmp_path, rows, MIDNIGHT - timedelta(hours=3))
    go(tmp_path, MIDNIGHT - timedelta(minutes=113))
    snap = C.read(S.path_of(tmp_path, "comparisons", DAY, "T-120"))
    assert snap["status"] == "no forecast" and all("expired" in x for x in snap["why"])
    feed(tmp_path, rows, MIDNIGHT - timedelta(minutes=50))
    for left in (60, 40, 21, 19):
        go(tmp_path, MIDNIGHT - timedelta(minutes=left))
    assert S.decision(tmp_path, DAY) is None and "deadline" in S.withdrawn(tmp_path, DAY)["why"]
    go(tmp_path, MIDNIGHT + timedelta(days=1, minutes=3))
    note = C.read(S.path_of(tmp_path, "skips", DAY))
    assert note["state"] == "no pick" and "deadline" in " ".join(note["why"])


@pytest.mark.parametrize("change", [{"kickoff_utc": (MIDNIGHT + timedelta(minutes=40)).isoformat()}, {"status": "PST"}])
def test_a_moved_or_called_off_match_gets_no_snapshot_and_no_lock(tmp_path, change):
    rows = early(tmp_path, [0]*4)
    fid = S.nomination(tmp_path, DAY)["pair"][0]["fixture_id"]
    at = MIDNIGHT - timedelta(minutes=119)
    arrive(tmp_path, [{**r, **change} if r["fixture_id"] == fid else r for r in rows], at)
    go(tmp_path, at)
    assert S.withdrawn(tmp_path, DAY) and not S.path_of(tmp_path, "comparisons", DAY, "T-120").exists() and S.decision(tmp_path, DAY) is None


def test_a_faulty_snapshot_never_costs_the_lock(tmp_path, monkeypatch):
    rows = early(tmp_path, [0]*4)

    def broken(*a, **k):
        raise ValueError("no grid")
    monkeypatch.setattr(S, "snapshot", broken)
    arrive(tmp_path, rows, MIDNIGHT - timedelta(minutes=118))
    states, _ = go(tmp_path, MIDNIGHT - timedelta(minutes=118))
    assert states["zz-pairs"]["status"] == "successful" and "no grid" in C.read(A.report_path(tmp_path, "zz-pairs"))["problems"][0]
    arrive(tmp_path, rows, MIDNIGHT - timedelta(minutes=58))
    go(tmp_path, MIDNIGHT - timedelta(minutes=58))
    assert S.decision(tmp_path, DAY)["route"] == "named"


def test_a_restart_goes_on_where_the_files_are(tmp_path):
    rows = early(tmp_path, [0]*4)
    at = MIDNIGHT - timedelta(minutes=59)
    arrive(tmp_path, rows, at)
    for agent in A.AGENTS:                                                         # the runner is new and no report is left
        A.report_path(tmp_path, agent).unlink(missing_ok=True)
    go(tmp_path, at, A.AGENTS)
    rec = S.decision(tmp_path, DAY)
    for n in (1, 2):
        go(tmp_path, at + timedelta(minutes=n), A.AGENTS)
    assert S.decision(tmp_path, DAY) == rec and len(list((tmp_path / "v67/decisions").iterdir())) == 1 and W.check(tmp_path) == []


def test_the_automatic_slot_asks_for_its_own_matches_in_time(tmp_path):
    rows = early(tmp_path, [600]*6)
    first = MIDNIGHT + timedelta(minutes=600)
    S.withdraw(tmp_path, DAY, MIDNIGHT, "called off", C.settings(tmp_path))
    at = first - timedelta(minutes=40)
    feed(tmp_path, rows, at)
    ask = Provider(rows, at)
    Q.collect(tmp_path, at, KEY, ask)
    assert {str(p["fixture"]) for p in ask.odds()} == {r["fixture_id"] for r in rows}
    go(tmp_path, first - timedelta(minutes=24))
    assert S.decision(tmp_path, DAY)["route"] == "automatic"


def test_the_two_saved_namings_were_made_from_expired_prices():
    """The finding itself, from the sealed files of 29 December 2026. They stay as they are."""
    root = REPO / "data"
    s, seen = C.settings(root), {}
    for day in ("2026-12-30", "2026-12-31"):
        rec, grids = C.read(S.path_of(root, "nominations", day)), C.read(S.path_of(root, "selections", day))
        assert C.intact(rec) and C.intact(grids) and rec["grids_sha256"] == grids["sha256"]
        fresh = [m for m in grids["matches"] if C.utc(m["market"]["expires"]) >= C.utc(rec["made"])]
        for m in fresh:
            m["_grid"] = S.grids_of(m, s)[2]
            m["age"] = m["reliability"]["price_age_minutes"] + (C.utc(rec["made"]) - C.utc(m["market"]["judged_at"])).total_seconds()/60
        worth = [S.reliability(m["age"], m["gap"], m["reliability"]["absences_known"], m["reliability"]["lineup_out"]) for m in fresh]
        pairs, _ = X.best_pairs([m["_grid"] for m in fresh], [(m["fixture"]["home_team_id"], m["fixture"]["away_team_id"]) for m in fresh], worth, C.LEAST)
        again = {S.named(fresh[k]) for k in pairs[0][2:]}
        seen[day] = len(grids["matches"]), len(grids["matches"]) - len(fresh), again == {S.named({"fixture": f}) for f in rec["pair"]}
    assert seen == {"2026-12-30": (22, 17, False), "2026-12-31": (30, 2, True)}
