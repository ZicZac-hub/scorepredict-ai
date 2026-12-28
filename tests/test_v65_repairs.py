"""Eight faults found by the audit of 28 December 2026. Each test failed on the code before its repair.

Offline, synthetic matches only. The numbers are those of section 10 of the V65.1 brief.
"""
from datetime import datetime, timedelta, timezone
import json
import time
from types import SimpleNamespace

import numpy as np
import pytest

import v59_owner_pair as O
import v62_prices as P
import v64_model as M
import v65_adapters as adapters
import v65_double as v65
import v65_panel
import zz_agent_v65 as Z65
from test_v62_prices import KO as PRICE_KO, NOW as PRICE_NOW, book, books
from test_v64_worker import KO, MIN, fixture, put
from test_v65_agents import ask_panel, stored_facts
from test_v65_early import DAY, HOUR, KO as DAY_KO, MIDNIGHT, OPENS, _start, ahead, named            # noqa: F401
from test_v65_engine import DAY as LIVE_DAY, NOW as LIVE_NOW, live                                    # noqa: F401
from test_v65_engine import fixture as live_fixture
from v65_help import release
from zz_agent_tools import read, write

pytestmark = pytest.mark.v56_site

# ------------------------------------------------------------------ 1. training prices

@pytest.fixture
def T():
    pytest.importorskip("scipy")                 # the agents' own environment has no scipy and never trains
    import v64_train
    return v64_train


def _live(T, monkeypatch, quotes):
    monkeypatch.setattr(T.gate, "gather", lambda *a: {"captures": []})
    return T._books_at({}, "5", PRICE_KO, int((PRICE_KO - PRICE_NOW).total_seconds()//60), quotes, None)


def test_1_training_reads_only_the_price_lists_a_lock_accepts(T, monkeypatch):
    fresh, old, late = books(3), book("old", provider=400), book("late", receipt=91)
    lists, _, usable = _live(T, monkeypatch, fresh + old + late)
    accepted = P.evaluate(fresh + old + late, cutoff=PRICE_NOW, kickoff=PRICE_KO, fixture_id="5")
    assert usable and len(lists) == accepted["accepted"] == 3                       # it was five: two that every lock refuses
    lists, _, usable = _live(T, monkeypatch, books(2) + old + late)
    assert not usable and lists == []                                              # a match no lock could use trains nothing


def test_1_an_archived_list_must_pass_the_provider_limit_too(T):
    """The archive holds no receipt times, so only the provider's own time can be checked. The record says so."""
    def entry(minutes):
        return {"prices": {f"{h}-{a}": q["decimal_odds"] for q in book("x") for h, a in [q["score"]]}, "update_utc": (PRICE_NOW - minutes*MIN).isoformat()}
    cache = {"5": {"kickoff_utc": PRICE_KO.isoformat(), "observed_at_utc": (PRICE_KO + timedelta(days=9)).isoformat(),
                   "books": {"a": entry(10), "b": entry(359), "c": entry(360), "d": entry(361), "e": entry(2000)}, "markets": {}}}
    lists, _, usable = T._books_at(cache, "5", PRICE_KO, int((PRICE_KO - PRICE_NOW).total_seconds()//60), None, None)
    assert len(lists) == 3 and usable is None                                      # None: the receipt could not be judged


# ------------------------------------------------------------------ 2. when a result was really known

def _row(i, day, kickoff, known, q):
    return {"id": str(i), "day": day, "kickoff": kickoff, "known": known, "score": (1, 0), "teams": (f"a{i}", f"b{i}"),
            "grids": {60: {"scores": q, "market": q, "strength": None}}, "v63": q}


def _two_days():
    q = M.goal_grid(1.4, 1.1, {})
    first = datetime(2026, 12, 19, 4, tzinfo=timezone.utc)
    held = _row(3, "2026-12-19", first, first + 3*HOUR, q)
    slow = _row(1, "2026-12-18", first - 12*HOUR, first - .5*HOUR, q)               # 135 minutes were long over, the result came after the cutoff
    quick = _row(2, "2026-12-18", first - 3*HOUR, first - 1.1*HOUR, q)              # received 114 minutes after kickoff, before the cutoff
    return [slow, quick, held]


def test_2_v64_trains_on_a_result_once_it_was_received(T, monkeypatch):
    table, asked = T.Table(_two_days()), []
    monkeypatch.setattr(T.Table, "fit", lambda self, m: asked.append([r["id"] for r, x in zip(self.rows, m) if x]) or {"scores": .3, "market": .3, "strength": .3})
    T.walk(table, "2026-12-19")
    assert asked == [["2"]]                                                        # it was ["1"]: the late one, and not the one that was there


def test_2_v65_trains_on_a_result_once_it_was_received(T):
    import v65_train
    rows = _two_days()
    m = v65_train.Matched(rows, [r["v63"] for r in rows], [r["v63"] for r in rows])
    assert [r["id"] for r, x in zip(rows, m.known_before("2026-12-19")) if x] == ["2"]


# ------------------------------------------------------------------ 3. another fixture number

def test_3_the_named_fixture_number_cannot_be_replaced(ahead):                      # noqa: F811
    """V65 names fixture 5. The list then holds the same two teams on the same day as fixture 9 only."""
    _start(ahead)
    assert [str(g.get("fixture_id")) for g in O.pair(DAY)["games"]] == ["5", "6"]
    ahead["fixtures"][0]["fixture_id"] = "9"
    why = [w for _, f, w in O.resolve(ahead["root"], MIDNIGHT, DAY) if f is None]
    assert why and why[0][0] == "renumbered" and "another fixture number" in why[0][1]
    assert not O.matches(ahead["fixtures"][0], DAY) and O.matches(ahead["fixtures"][1], DAY)
    assert ahead["run"](MIDNIGHT)["status"] == "waiting"                            # it was "saved", for a match nobody had named
    assert not (ahead["root"] / "zz_agents/exact_five_big/decisions" / f"{DAY}.json").exists()


def test_3_a_second_number_for_the_same_teams_does_not_hide_the_named_one(ahead):  # noqa: F811
    _start(ahead)
    ahead["fixtures"].append({**ahead["fixtures"][0], "fixture_id": "9"})
    assert [f["fixture_id"] for _, f, _ in O.resolve(ahead["root"], MIDNIGHT, DAY)] == ["5", "6"]


def test_3_a_decision_keeps_the_form_it_was_made_in(ahead):                         # noqa: F811
    """A lock made before this repair stores the four team fields. It must stay valid after it."""
    _start(ahead)
    assert all(set(g) == {"home_team_id", "away_team_id", "home_team", "away_team"} for g in O.record(DAY)["games"])


# ------------------------------------------------------------------ 4. V64's 45 seconds

def test_4_an_answer_that_arrives_after_the_deadline_is_refused(tmp_path, monkeypatch):
    release(tmp_path, monkeypatch, LIVE_DAY)
    clock = {"now": 0.}
    second = adapters.Second(tmp_path, LIVE_NOW, seconds=45, clock=lambda: clock["now"])
    quick = adapters.v64.leg

    def slow(*a):
        clock["now"] += 60                                                         # the history was ready in time, the match was not
        return quick(*a)
    monkeypatch.setattr(adapters.v64, "leg", slow)
    assert second.grid(live_fixture(1)) == (None, "V64 took too long")


def test_4_the_lock_does_not_wait_for_a_hanging_engine(tmp_path, monkeypatch):
    release(tmp_path, monkeypatch, LIVE_DAY)
    monkeypatch.setattr(adapters.v64, "leg", lambda *a: time.sleep(5))
    second, start = adapters.Second(tmp_path, LIVE_NOW, seconds=.3), time.monotonic()
    assert second.grid(live_fixture(1)) == (None, "V64 took too long")
    assert second.grid(live_fixture(2)) == (None, "V64 took too long") and time.monotonic() - start < 2


# ------------------------------------------------------------------ 5. an empty history

def test_5_an_empty_training_history_gives_the_prior_not_a_crash(T):
    table = T.Table(_two_days())
    got = table.fit(np.zeros(3, dtype=bool))
    assert got == pytest.approx({"scores": 1/3, "market": 1/3, "strength": 1/3}, abs=1e-4)
    grids, used = T.walk(table, "2026-12-18")                                      # its first day has nothing before it
    assert np.allclose(grids.sum((1, 2)), 1) and set(used) == {"2026-12-18", "2026-12-19"}


def test_5_no_priced_match_at_all(T):
    table = T.Table([])
    grids, used = T.walk(table, "2026-12-18")
    assert grids.shape == (0, 11, 11) and used == {}


# ------------------------------------------------------------------ 6. outside answers and a new kickoff

def _vote(kickoff):
    return {"research_only": True, "fixture_id": "5", "home_team_id": "10", "away_team_id": "11", "kickoff_utc": kickoff.isoformat(), "captured_at_utc": (KO - 90*MIN).isoformat(),
            "models": {"openai": "m"}, "shared_evidence_sha256": "e", "votes": {"openai": {"home": .5, "draw": .3, "away": .2, "score": [1, 0]}}}


def test_6_an_answer_about_another_kickoff_is_no_evidence(tmp_path):
    put(tmp_path / "llm_research/forecasts/API-Football_5_a.json", _vote(KO))
    assert set(Z65.panel(tmp_path, fixture("5"), (KO - 25*MIN).isoformat())["votes"]) == {"openai"}
    moved = {**fixture("5"), "kickoff_utc": (KO + 3*HOUR).isoformat()}
    assert Z65.panel(tmp_path, moved, (KO - 25*MIN).isoformat()) == {"votes": {}, "mean": None}


def test_6_the_services_are_asked_again_after_a_new_kickoff(tmp_path):
    now, asked = KO - 200*MIN, []
    pair = [fixture("5"), fixture("6")]
    for f in pair:
        stored_facts(tmp_path, f["fixture_id"], now - 10*MIN)

    def preview(fixtures, at):
        write(tmp_path / "zz_agents/exact_five_big/v65_preview.json", Z65.base.seal({
            "day": "2027-01-03", "prediction_engine": "V65", "preview_only": True, "fixtures": fixtures, "as_of": at.isoformat(), "expires": (at + 30*MIN).isoformat()}))
    preview(pair, now)
    ask_panel(tmp_path, now, asked)
    assert len(asked) == 2 and v65_panel.asked(tmp_path / "llm_research", pair) == {"5", "6"}
    later = [{**f, "kickoff_utc": (KO + 30*MIN).isoformat()} for f in pair]
    assert v65_panel.asked(tmp_path / "llm_research", later) == set()
    for f in later:
        stored_facts(tmp_path, f["fixture_id"], now, kickoff=f["kickoff_utc"])
    preview(later, now + 5*MIN)
    assert ask_panel(tmp_path, now + 5*MIN, asked)["v65_pair"]["state"] == "selected" and len(asked) == 4


# ------------------------------------------------------------------ 7. an away win for both matches

def test_7_the_second_match_does_not_undo_the_first_ones_away_win(T):
    a = b = M.goal_grid(1.75, 1.05, {})                                            # home sides ahead, away wins 20% or more in both
    assert a[M.SIDES["away"]].sum() >= M.REALISTIC
    five = M.five_lines(a, b)
    away = lambda s: s[1] > s[0]                                                   # noqa: E731
    assert not any(away(x) for _, x, _ in five) and not any(away(y) for _, _, y in five)
    got = T._away_line(a, b, five)
    assert any(away(x) for _, x, _ in got) and any(away(y) for _, _, y in got)
    assert len({(x, y) for _, x, y in got}) == 5
    assert sum(p for p, _, _ in got) <= sum(p for p, _, _ in five)


def test_7_the_best_set_that_meets_both_wishes_is_taken(T):
    """Checked against every set of five among the hundred likeliest pairs that can matter."""
    from itertools import combinations
    a, b = M.goal_grid(1.75, 1.05, {}), M.goal_grid(1.5, 1.1, {})
    got = T._away_line(a, b, M.five_lines(a, b))
    pa, pb = (np.where(M.EXACT, q, 0.) for q in (a, b))
    pairs = sorted(((float(pa[x]*pb[y]), x, y) for x in np.ndindex(5, 5) for y in np.ndindex(5, 5)), reverse=True)
    away = lambda s: s[1] > s[0]                                                   # noqa: E731
    pool = pairs[:6] + [next(p for p in pairs if away(p[1])), next(p for p in pairs if away(p[2])), next(p for p in pairs if away(p[1]) and away(p[2]))]
    pool = list(dict.fromkeys(pool))
    best = max(sum(p for p, _, _ in s) for s in combinations(pool, 5) if any(away(x) for _, x, _ in s) and any(away(y) for _, _, y in s))
    assert sum(p for p, _, _ in got) == pytest.approx(best)


# ------------------------------------------------------------------ 8. every issued pick is counted

def _pick(day, arms, hit):
    one = {"hit": hit, "expected": .1, "joint_log_loss": 4., "joint_brier": 1., "lines": [["1-0", "1-0"]]}
    return {"day": day, "arms": {k: dict(one) for k in arms}, "engine": "V65", "state": "combined" if "v64" in arms else "degraded"}


def test_8_a_fallback_pick_is_in_the_table_of_issued_picks():
    rows = [_pick("2027-01-01", Z65.ARMS, True), _pick("2027-01-02", ("v63", "v65", "market"), False), _pick("2027-01-03", ("v63", "v65", "market"), True)]
    got = Z65.pair_table(rows)
    assert got["compared"] == 1                                                    # the four engines meet on one pick only
    assert got["issued"]["picks"] == 3 and got["issued"]["hits"] == 2              # and these are the results of what was issued
    assert got["issued"]["by_state"] == {"combined": {"picks": 1, "hits": 1, "expected": .1}, "degraded": {"picks": 2, "hits": 1, "expected": .2}}


def test_8_the_audit_counts_a_day_that_v63_had_to_decide(live, monkeypatch):        # noqa: F811
    """V65 was switched off at the lock. V63's pick was that day's issued pick."""
    live["tick"](env={"V65_ENGINE": "off"})
    rec = live["saved"]()
    assert rec["prediction_engine"] == "V63"
    monkeypatch.setattr(v65, "FIRST", LIVE_DAY)
    real = [x.split("-") for x in rec["lines"][0]]
    scores = iter(["-".join(real[0]), "-".join(real[1])]*4)
    monkeypatch.setattr(Z65.settle, "leg_state", lambda *a: {"state": "verified", "score": next(scores)})
    monkeypatch.setattr(Z65.V, "_results", lambda root: {})
    monkeypatch.setattr(Z65, "reviews", lambda *a: {})
    ctx = SimpleNamespace(root=live["root"], now=LIVE_NOW + 9*HOUR, env={}, issue=lambda *a, **k: None)
    got = Z65.audit(ctx)["metrics"]["official"]
    assert got["issued"]["picks"] == 1 and got["issued"]["hits"] == 1 and got["issued"]["by_state"]["V63 decided"]["picks"] == 1 and got["compared"] == 0


def test_8_the_page_gets_the_issued_picks(tmp_path, monkeypatch):
    import v65_site
    release(tmp_path, monkeypatch, LIVE_DAY)
    monkeypatch.setattr(v65_site.v65, "registration", lambda folder: {"started": LIVE_NOW.isoformat()})
    table = Z65.pair_table([_pick("2027-01-01", Z65.ARMS, True), _pick("2027-01-02", ("v63", "v65", "market"), True)])
    write(tmp_path / "zz_agents/v65/scoreboard.json", {"pairs": {"official": {**table, "states": {}}}})
    shown = v65_site.release(tmp_path, LIVE_NOW)["pairs"]
    assert shown["official"]["compared"] == 1 and shown["official"]["issued"] == {"picks": 2, "hits": 2} and shown["unofficial"]["issued"] == {"picks": 0, "hits": 0}


def test_8_registered_matches_without_v64_are_counted_as_issued(tmp_path, monkeypatch):
    from test_v65_agents import _register_row
    import v47_pro_five as V
    saved = Z65.base.seal({"fixture": fixture("5")})
    write(tmp_path / "v47_pro_five/v52_game_sets/2027-01-03/5.json", saved)
    row = {k: v for k, v in _register_row(source=saved["record_sha256"]).items() if k != "sha256"}
    row.update(inputs=Z65.INPUTS, v63=row["v65"], market=row["v65"], v64=None, state="degraded")
    row["sha256"] = V.digest(row)
    path = tmp_path / "zz_agents/v65/register/2027-01-03.jsonl"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(row))
    monkeypatch.setattr(Z65.settle, "leg_state", lambda *a: {"state": "verified", "score": "1-1"})
    got = Z65.match_table(tmp_path, KO + timedelta(days=1), {})
    assert got["compared"] == 0 and got["issued"]["matches"] == 1 and got["issued"]["without_v64"] == 1 and got["issued"]["log_loss"] > 0


__all__ = ["DAY_KO", "OPENS", "read"]
