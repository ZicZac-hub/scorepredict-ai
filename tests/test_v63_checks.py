"""Grid checks, five possible lines, honest reporting, fair collection and the lock's real times (26 Dec 2026)."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

import matchday_site as M
import v47_pro_five as V
import v51_sources as S
import v52_5_strength_shape as strength
import v52_score_shape as shape
import v53_slate as slate
import v56_double as base
import v56_official as site
import v57_big_five as five
import v59_owner_pair as owner
import v61_owner_lock as L
import v62_official as official
import v63_double as h
import v63_evidence as E
import v63_inputs
import v63_research as R
import v63_study as study
import zz_agent_news as news
import zz_agents
from test_zz_agent_v57 import context
from zz_agent_tools import read, write

DATA = Path(__file__).resolve().parent.parent / "data"
NOW = V.utc("2026-12-26T00:00:00Z")
MIN = timedelta(minutes=1)
CASES = ("2026-12-24", "2026-12-25", "2026-12-26")


def lock(day):
    return read(five.folder(DATA) / "decisions" / (day + ".json"))


# ------------------------------------------------------------------ grids that must agree

def test_an_unadjusted_forecast_is_compared_with_its_base():
    game = lock("2026-12-25")["games"][0]
    assert game["v58"]["adjusted"] is False and official.engine_problem(game) is None
    moved = json.loads(json.dumps(game))
    moved["v58"]["base_grid"][0][0] -= .01
    moved["v58"]["base_grid"][1][1] += .01
    assert official.engine_problem(moved) == "the V58 forecast differs from its unadjusted base"
    tiny = json.loads(json.dumps(game))
    tiny["v58"]["base_grid"][0][0] += 5e-7                                 # rounding of the sixth decimal is forgiven
    assert official.engine_problem(tiny) is None
    tiny["v58"]["base_grid"][0][0] += 5e-6
    assert official.engine_problem(tiny)
    extra = {**game, "v58": {**game["v58"], "xg_totals": {"inputs": {}}}}
    assert official.engine_problem(extra) == "an unadjusted V58 forecast that carries an adjustment"


def test_an_adjusted_forecast_is_replayed_exactly_once():
    game = lock("2026-12-26")["games"][1]
    assert game["v58"]["adjusted"] is True and official.engine_problem(game) is None
    assert official.engine_problem({**game, "v52_grid": game["v58"]["base_grid"]}) == "the V58 forecast does not replay"
    again = base.base_grid({"v52_grid": game["v52_grid"], "xg_totals": None})[0]
    assert np.abs(again - shape.grid(game["v52_grid"])).max() == 0
    assert official.engine_problem({**game, "xg_totals": game["v58"]["xg_totals"]}) == "the goal adjustment would be applied twice"


def test_the_full_validator_refuses_a_moved_base_grid():
    """Resealed throughout, so only the grid comparison can catch it."""
    day, rec = "2026-12-25", lock("2026-12-25")
    ref = json.loads(json.dumps(rec["v58_reference"]))
    def sealed(change):
        copy = json.loads(json.dumps(ref))
        change(copy)
        copy["games"] = [base.seal({k: v for k, v in g.items() if k != "record_sha256"}) for g in copy["games"]]
        for leg, g in zip(copy["legs"], copy["games"]):
            leg["source"] = g["record_sha256"]
        return h.promote(base.seal({k: v for k, v in copy.items() if k != "record_sha256"}), h.active(five.folder(DATA), day, V.utc(rec["cutoff"])), named=True)
    def move(copy):
        grid = copy["games"][0]["v58"]["base_grid"]
        grid[0][0] -= .01
        grid[1][1] += .01
    check = lambda r: L.validate(r, day, five.folder(DATA), NOW)  # noqa: E731
    assert check(sealed(lambda c: None)) and not check(sealed(move))


@pytest.mark.parametrize("day", CASES)
def test_the_price_grid_must_follow_from_the_accepted_prices(day):
    rec = lock(day)
    cutoff, leg = V.utc(rec["cutoff"]), rec["legs"][0]
    assert official.sources_problem(DATA, leg, cutoff) is None
    moved = json.loads(json.dumps(leg))
    moved["market_grid"][0][0] -= 1e-4
    moved["market_grid"][1][1] += 1e-4
    assert official.sources_problem(DATA, moved, cutoff) == "the recorded price grid does not follow from the accepted prices"
    for broken in (None, [], [[.5]], "x"):
        assert official.sources_problem(DATA, {**leg, "market_grid": broken}, cutoff) == "the recorded price grid cannot be checked"
    assert official.sources_problem(DATA, {k: v for k, v in leg.items() if k != "market_grid"}, cutoff)


# ------------------------------------------------------------------ five possible lines or none

def only(*cells):
    q = np.zeros((11, 11))
    for (a, b), p in cells:
        q[a, b] = p
    return q


FULL = np.array(lock("2026-12-26")["legs"][0]["grid"])


@pytest.mark.parametrize("a, b", [
    (only(((1, 1), 1.)), only(((0, 0), 1.))), (only(((1, 1), 1.)), only(((0, 0), .25), ((1, 0), .25), ((0, 1), .25), ((1, 1), .25))),
    (only(((1, 1), .5), ((2, 1), .5)), only(((0, 0), .5), ((1, 0), .5)))])
def test_a_sparse_pair_is_refused_and_never_padded(a, b):
    assert slate.five_of(slate._leg_top(a), slate._leg_top(b)) is None and strength.exact_five(a, b) is None
    with pytest.raises(ValueError):
        shape.five_lines(a, b)
    rec = lock("2026-12-26")
    assert L.validate({**rec, "legs": [{**x, "grid": g.tolist()} for x, g in zip(rec["legs"], (a, b))]}, "2026-12-26", five.folder(DATA), NOW) is False


def test_five_possible_scores_of_one_match_are_enough():
    one = only(((1, 1), 1.))
    five_cells = only(*(((i, 0), .2) for i in range(5)))
    mass, lines = slate.five_of(slate._leg_top(one), slate._leg_top(five_cells))
    assert mass == pytest.approx(1) and [x[2] for x in lines] == [(i, 0) for i in range(5)]       # equal chances: a fixed order
    assert shape.five_lines(one, five_cells) == [((1, 1), (i, 0)) for i in range(5)]
    with pytest.raises(ValueError):
        shape.grid(np.full((11, 11), np.nan))
    assert not slate.whole_five([(float("nan"), (i, 0), (0, 0)) for i in range(5)]) and not slate.whole_five([(.1, (0, 0), (0, 0))]*5)


# ------------------------------------------------------------------ both ages, and the lock's real times

def test_both_price_ages_are_shown():
    rec = lock("2026-12-26")
    got = site._prices(rec["legs"][1], rec["cutoff"], V)
    assert (got["books"], got["newest"], got["oldest"], got["updated_newest"], got["updated_oldest"]) == (7, 11.9, 11.9, 279.8, 279.8)
    assert site._prices({"books": [{"receipt_utc": "x"}]}, rec["cutoff"], V)["updated_oldest"] is None


@pytest.mark.parametrize("day, first, opens", [
    ("2026-12-27", "2026-12-26T13:00:00Z", "Sat 26 Dec 23:00"),                      # a midnight kickoff: the evening before
    ("2026-12-29", "2026-12-28T20:00:00Z", "Tue 29 Dec 00:00"),
    ("2027-04-04", "2027-04-03T13:30:00Z", "Sat 3 Apr 23:30"),                       # the night the clocks go back
    ("2027-10-03", "2027-10-02T20:00:00Z", "Sun 3 Oct 00:00")])                      # the night they go forward
def test_the_words_give_the_real_lock_time(tmp_path, monkeypatch, day, first, opens):
    first = V.utc(first)
    monkeypatch.setattr("v65_early.FIRST", "9999-12-31")                               # as on a day the owner named
    monkeypatch.setattr(owner, "PAIRS", {day: {"asked": "2026-12-20T00:00:00+00:00", "games": ()}})
    monkeypatch.setattr(owner, "first_kickoff", lambda root, d: first)
    got = L.decide(context(tmp_path, owner.lock_opens(day, first) - MIN), day, tmp_path)
    assert got["status"] == "waiting" and f"locks from {opens} to {L._when(first - owner.LAST_LOCK)} Sydney time" in got["reason"]
    assert "midnight" not in got["reason"] and got["opens"] == owner.lock_opens(day, first).isoformat()


def test_a_pair_named_later_opens_when_it_was_named(monkeypatch):
    asked = V.utc("2026-12-28T22:00:00Z")
    monkeypatch.setattr(owner, "PAIRS", {"2026-12-29": {"asked": asked.isoformat(), "games": ()}})
    assert owner.lock_opens("2026-12-29", V.utc("2026-12-29T04:00:00Z")) == asked and L._when(asked) == "Tue 29 Dec 09:00"


@pytest.mark.v56_site
def test_the_page_keeps_chance_miss_and_record_apart():
    import v50_big_games as big
    item = M._v56_doubles(DATA, NOW, V._results(DATA), V, big)["2026-12-26"]
    risk = item["risk"]
    assert (risk["any"], risk["none"]) == (8.4, 91.6) and "won" not in json.dumps(risk)
    kawkab = risk["matches"][1]
    assert kawkab["covered"] == 24.5 and kawkab["fixed"] == [{"team": "Kawkab Marrakech", "goals": 1, "chance": 36.5, "no_goal": 29.9}]
    words = item["standing"]["matches"][1]
    assert words["injuries"] == "no injury reports for this league" and words["goals"] == "goals adjusted once, from over/under prices"
    assert words["prices"]["updated_oldest"] == 279.8
    page = (Path(M.__file__).parent / "matchday_web" / "app.js").read_text(encoding="utf-8")
    assert "last changed by the bookmakers" in page and "riskBox(d)" in page


def test_the_preview_carries_the_same_warning_before_the_lock():
    text = Path(h.__file__).read_text(encoding="utf-8")
    assert 'state["risk"] = concentration(' in text
    # Without a grid only what the lines themselves show is said.
    lines = [dict(score1="0-1", score2=s, first_probability=.18, second_probability=.1, joint_probability=.018) for s in ("0-0", "0-1", "1-1", "1-0")]
    lines.append(dict(score1="0-0", score2="0-0", first_probability=.14, second_probability=.1, joint_probability=.014))
    fixtures = [{"home_team": a, "away_team": b} for a, b in (("A", "B"), ("C", "D"))]
    first, second = (view := M._risk_view(h.pattern(fixtures, lines)))["matches"]
    assert (view["any"], view["none"], first["covered"], first["left_out"]) == (8.6, 91.4, 32., 68.) and second["fixed"] == []
    assert first["repeated"] == [{"score": "0-1", "lines": 4}] and first["fixed"] == [{"team": "A", "goals": 0, "chance": None, "no_goal": None}]
    assert M._risk_view(None) is None and M._risk_view({"any_line": .1}) is None


# ------------------------------------------------------------------ what was known, input by input

def model(**evidence):
    ev = {"games": [1], "h2h": [], "injuries": {"found": False}, "lineups": {"found": False}, "players": {"found": False},
          "inputs": {"parts": {}}, **evidence}
    return {"evidence": ev, "info": {}, "used": ["history"]}


@pytest.mark.parametrize("status, state, usable", [
    ("reported", E.REPORTED, True), ("none_reported", E.NONE_REPORTED, True), ("feed_not_covered", E.UNSUPPORTED, False),
    ("feed_unknown", E.UNKNOWN, False), ("team_mismatch", E.UNKNOWN, False), ("not_checked", E.NOT_CHECKED, False)])
def test_injury_states(status, state, usable):
    seen = (NOW - 60*MIN).isoformat()
    row = E.states(model(injuries={"found": status != "not_checked", "status": status, "seen_at_utc": seen}), NOW)["inputs"]["injuries"]
    assert (row["state"], row["usable"], row["model_weight"], row["requested_from"]) == (state, usable, 0., "API-Football")


def test_failed_stale_and_not_checked_are_three_things():
    old = (NOW - 7*60*MIN).isoformat()
    note = {"parts": {"injuries": {"at": (NOW - 5*MIN).isoformat(), "outcome": "no_usable_answer"}}}
    fine = {"found": True, "status": "reported", "seen_at_utc": old}
    assert E.states(model(injuries=fine), NOW)["inputs"]["injuries"]["state"] == E.STALE
    assert E.states(model(injuries=fine), NOW, asked=note)["inputs"]["injuries"]["state"] == E.FAILED
    assert E.states(model(), NOW, asked=note)["inputs"]["injuries"]["state"] == E.FAILED
    assert E.states(model(), NOW - 6*MIN, asked=note)["inputs"]["injuries"]["state"] == E.NOT_CHECKED     # not known yet then


def test_measured_goals_and_totals_prices_are_not_the_same():
    m = model()
    m["v58"] = {"adjusted": True, "xg_totals": {"inputs": {"relative_xg": None, "totals": {"books": 5}}}}
    rows = E.states(m, NOW)["inputs"]
    assert not rows["measured_xg"]["usable"] and not rows["measured_xg"]["used_in_goal_adjustment"] and rows["totals_prices"]["used_in_goal_adjustment"]
    seen = E.states(m, NOW)
    assert seen["usable"] < seen["of"] and "share" not in seen


# ------------------------------------------------------------------ both matches get their turn

@pytest.fixture
def two(tmp_path, monkeypatch):
    now = NOW
    games = [{"provider": "API-Football", "fixture_id": str(i), "home_team_id": str(2*i), "away_team_id": str(2*i+1), "home_team": f"H{i}",
              "away_team": f"A{i}", "kickoff_utc": (now + timedelta(hours=20) + i*60*MIN).isoformat(), "league_id": 1} for i in (1, 2)]
    state = SimpleNamespace(root=tmp_path, now=now, games=games, turns=[], dead={("1", "players"), ("2", "players")})
    api = SimpleNamespace(ready=True, calls=0, priority=False)
    def collect(root, f, at, **kw):
        fid = f["fixture_id"]
        state.turns.append((fid, api.priority))
        api.calls += 1
        new = [p for p in owner.evidence_due(root, f, at) if p != "history" and (fid, p) not in state.dead]
        for p in new:
            S.save_part(root, "live", fid, p, {"teams": {"home": {}, "away": {}} if p == "lineups" else {}}, at)
        return {"new_lists": 0, "new_parts": new}
    monkeypatch.setattr(S, "collect_leg", collect)
    monkeypatch.setattr(S, "refresh_odds", lambda *a: False)
    monkeypatch.setattr(owner, "PAIRS", {"2026-12-27": {"asked": (now - 60*MIN).isoformat(), "games": ()}})
    monkeypatch.setattr(owner, "EXTRAS", {})
    monkeypatch.setattr(owner, "days_ahead", lambda at: ["2026-12-27"])
    monkeypatch.setattr(owner, "fixtures", lambda root, at, day, found=None: games)
    monkeypatch.setattr(owner, "first_kickoff", lambda root, day, found=None: V.utc(games[0]["kickoff_utc"]))
    state.api = api
    state.go = lambda at: owner.prepare(tmp_path, at, api)
    return state


def test_a_tie_and_a_dead_endpoint_do_not_hold_the_turn(two):
    """Neither match can ever get player statistics. The first one used to be asked on every cycle."""
    for i in range(24):
        two.go(two.now + i*5*MIN)
    seen = [fid for fid, _ in two.turns]
    assert seen[:2] == ["1", "2"] and abs(seen.count("1") - seen.count("2")) <= 1 and len(seen) < 24
    note = owner.asked(two.root, "1")["parts"]["players"]
    assert note["outcome"] == "no_usable_answer" and note["failures"] >= 3


def test_retries_are_bounded_and_start_again_after_an_answer(two):
    f = two.games[0]
    for i in range(200):
        two.go(two.now + i*5*MIN)
    assert owner.RETRY_MAX == timedelta(hours=3)
    asked = [t for t, _ in two.turns if t == "1"]
    assert 8 <= len(asked) <= 24                                           # sixteen hours, not two hundred turns
    two.dead.clear()
    at = two.now + 200*5*MIN + owner.RETRY_MAX
    two.go(at), two.go(at + 5*MIN)
    assert owner.asked(two.root, "1")["parts"]["players"] == {"at": owner.asked(two.root, "1")["parts"]["players"]["at"], "outcome": "answered", "failures": 0}
    assert "players" not in owner.evidence_due(two.root, f, at + 10*MIN)


def test_what_another_collector_stored_is_not_asked_again(two):
    for part in ("injuries", "players", "prediction"):
        S.save_part(two.root, "live", "1", part, {"teams": {}}, two.now)
    two.go(two.now)
    two.go(two.now + 5*MIN)
    assert [fid for fid, _ in two.turns][0] == "1" and set(owner.evidence_due(two.root, two.games[0], two.now)) <= {"history"}
    assert [fid for fid, _ in two.turns][1] == "2"


def test_evidence_uses_the_reserve_only_when_it_must(two):
    two.go(two.now), two.go(two.now + 5*MIN)
    assert all(first for _, first in two.turns)                             # nothing stored yet
    two.turns.clear()
    two.go(two.now + 20*MIN)
    assert two.turns and not any(first for _, first in two.turns)            # the lock is far away
    assert two.api.priority is False


def test_a_blocked_client_is_no_failure_of_the_provider(two):
    two.api.ready = False
    two.go(two.now)
    assert not two.turns and owner.asked(two.root, "1") is None
    owner._collected(two.root, two.games[0], two.now, {"players": two.now}, {"new_parts": []}, False)
    assert owner.asked(two.root, "1")["parts"]["players"]["outcome"] == "not_asked"


def test_after_the_lock_only_ordinary_requests_for_comparison(two, monkeypatch):
    write(five.folder(two.root) / "decisions" / "2026-12-27.json", {"status": "frozen"})
    asked = []
    monkeypatch.setattr(S, "capture_lineups", lambda root, f, now, **kw: asked.append((f["fixture_id"], two.api.priority, kw["with_goal"])) or {"checks": 1})
    monkeypatch.setattr(S, "refresh_odds", lambda *a: True)
    assert "after_lock" not in two.go(two.now)                               # hours before kickoff: nothing
    got = two.go(V.utc(two.games[0]["kickoff_utc"]) - 30*MIN)
    assert got["after_lock"]["lineups"] == 2 and asked == [("1", False, False), ("2", False, False)] and got["named"] == 0
    monkeypatch.setattr(S, "capture_lineups", lambda *a, **kw: 1/0)
    assert two.go(V.utc(two.games[0]["kickoff_utc"]) - 30*MIN)["after_lock"] == {"error": "ZeroDivisionError"}


def test_early_news_searches_leave_room_for_the_last_hours(tmp_path, monkeypatch):
    ctx = context(tmp_path, NOW)
    ctx.o.env.update(GEMINI_API_KEY="k", GEMINI_MODEL="m")
    ctx.env = ctx.o.env
    games = {h_: {"fixture_id": str(h_), "home_team": "A", "away_team": "B", "kickoff_utc": (NOW + timedelta(hours=h_)).isoformat()} for h_ in (4, 20)}
    monkeypatch.setitem(news.ASK, "gemini", lambda *a: ("NONE", [], True))
    def used(n):
        write(news.folder(tmp_path) / "usage.json", {"day": NOW.date().isoformat(), "searches": n})
    for start, hours, searched in ((31, 20, 1), (32, 20, 0), (32, 4, 1), (47, 4, 1), (48, 4, 0)):
        for path in news.folder(tmp_path).glob("*.json"):
            path.unlink()
        used(start)
        monkeypatch.setattr(news, "targets", lambda root, now, f=games[hours]: [f])
        assert news.search(ctx, post=lambda *a, **k: None)["metrics"]["searched_now"] == searched, (start, hours)


# ------------------------------------------------------------------ research stays research

def named_lock():
    return lock("2026-12-26")


def test_a_comparison_that_is_late_or_impossible_says_why(monkeypatch):
    rec = named_lock()
    late = study.build(DATA, rec, V.utc(rec["legs"][0]["fixture"]["kickoff_utc"]))
    assert late["state"] == "impossible" and "before the named pair kicked off" in late["reason"] and late["official"] is False
    monkeypatch.setattr(study, "_original", lambda *a: {"state": "impossible", "reason": "x"})
    monkeypatch.setattr(study, "pool", lambda *a, **k: ([], {"complete": True, "refused": {"fewer than three recent price lists": 4}}))
    none = study.build(DATA, rec, V.utc(rec["issued"]))
    assert none["state"] == "impossible" and "fewer than three recent price lists" in none["reason"]


def test_a_slow_machine_never_chooses_from_half_a_list(tmp_path, monkeypatch):
    """The stored choice may depend on the inputs, not on how fast this computer was."""
    rec, ticks = named_lock(), iter(range(0, 10**6, study.SECONDS + 1))
    monkeypatch.setattr(study, "_original", lambda *a: {"state": "impossible", "reason": "x"})
    monkeypatch.setattr(study, "_known_matches", lambda *a: {"5": {}, "6": {}})
    slow = study.build(DATA, rec, V.utc(rec["issued"]), clock=lambda: next(ticks))
    assert slow["state"] == "impossible" and slow["reason"] == study.TOO_SLOW and "alternative" not in slow
    monkeypatch.setattr(study, "FROM_DAY", "2026-12-26")
    write(five.folder(tmp_path) / "decisions" / "2026-12-26.json", rec)
    monkeypatch.setattr(study, "build", lambda *a, **k: slow)
    assert study.record(context(tmp_path, V.utc(rec["issued"]) + 3*MIN), "2026-12-26")["state"] == "waiting"
    assert not study.path_of(tmp_path, "2026-12-26").exists()                               # tried again on the next run


def test_the_automatic_choice_uses_both_floors_and_the_kickoff_gap():
    legs = lock("2026-12-26")["v58_reference"]["legs"]
    ko = [V.utc(x["fixture"]["kickoff_utc"]) for x in legs]
    assert ko[1] - ko[0] <= 20*MIN and study.choose(list(zip(ko, legs)))
    assert study.choose([(ko[0], legs[0]), (ko[0] + 21*MIN, legs[1])]) is None and study.choose([(ko[0], legs[0])]) is None


def test_the_study_is_written_once_and_never_beside_the_lock(tmp_path, monkeypatch):
    day, rec = "2026-12-29", {"status": "frozen", "version": h.NAMED, "issued": NOW.isoformat(), "legs": [], "day": "2026-12-29"}
    monkeypatch.setattr(owner, "PAIRS", {day: {"asked": NOW.isoformat(), "games": ()}})
    write(five.folder(tmp_path) / "decisions" / (day + ".json"), rec)
    before = (five.folder(tmp_path) / "decisions" / (day + ".json")).read_bytes()
    monkeypatch.setattr(study, "build", lambda *a, **k: study.seal({"state": "impossible", "reason": "x", "day": day}))
    assert study.record(context(tmp_path, NOW + MIN), day)["state"] == "waiting"
    assert study.record(context(tmp_path, NOW + 3*MIN), day)["state"] == "impossible"
    saved = study.path_of(tmp_path, day).read_bytes()
    study.record(context(tmp_path, NOW + 9*MIN), day)
    assert study.path_of(tmp_path, day).read_bytes() == saved and "v63_selector" in str(study.path_of(tmp_path, day))
    assert (five.folder(tmp_path) / "decisions" / (day + ".json")).read_bytes() == before
    assert study.record(context(tmp_path, NOW), "2026-12-26") is None                      # days before the rule are not compared
    empty = study.grade(tmp_path, NOW, {})
    assert empty["days"] == 0 and empty["evidence"].startswith("insufficient") and not empty["live_change"]


def frozen(day, i, score, q):
    at = V.utc(day + "T01:00:00Z")
    return {"id": f"{day}{i}", "day": day, "cutoff": at, "kickoff": at + 60*MIN, "known": at + 240*MIN, "score": score, "v58": q, "market": q, "v63": q,
            "history": None, "venue": None, "evidence": None, "cup": False, "lineups": False, "fixture": {}}


def test_the_harness_finds_a_planted_error_and_never_looks_ahead(monkeypatch):
    monkeypatch.setattr(R, "MIN_TRAIN", 50)
    rng, truth = np.random.default_rng(1), shape.grid(FULL)
    wrong, cells = R.zero_goals({"v63": truth}, .4), [(a, b) for a in range(11) for b in range(11)]
    days = [f"2026-12-{d:02d}" for d in range(1, 15)]
    rows = [frozen(d, i, cells[rng.choice(121, p=truth.ravel())], wrong) for d in days for i in range(60)]
    used = R.walk(rows, "Zero-goal chance")
    assert set(used) == set(days[5:]) and list(used.values())[-1] < 0                       # it lowers the planted excess
    early = {r["id"]: r["Zero-goal chance"].copy() for r in rows if r["day"] == days[6]}
    for r in rows:
        r.pop("Zero-goal chance", None)
        if r["day"] > days[6]:
            r["score"] = (0, 0)                                                            # rewrite only the future
    assert R.walk(rows, "Zero-goal chance")[days[6]] == used[days[6]]
    assert all(np.array_equal(r["Zero-goal chance"], early[r["id"]]) for r in rows if r["day"] == days[6])
    assert all(IDEA[0][0] in (0., .5, 1., (0., 0., 0.)) for IDEA in R.IDEAS.values())


def test_no_live_module_reads_the_research():
    folder = Path(h.__file__).parent
    for name in ("v63_double.py", "v63_inputs.py", "v61_owner_lock.py", "v57_big_five.py", "v52_live.py", "v56_official.py", "matchday_site.py"):
        text = (folder / name).read_text(encoding="utf-8")
        assert "v63_research" not in text and "import v63_study" not in text
    rules = json.loads((folder / "research" / "v63_repair_protocol.json").read_text(encoding="utf-8"))
    assert rules["ideas"] == list(R.IDEAS) and rules["final_period_from"] == R.FINAL_FROM
    assert rules["named_days"]["from_day"] == study.FROM_DAY == v63_inputs.FROM_DAY
    assert (h.RULES["minimum_paired_days"], h.RULES["minimum_settled_doubles"], h.RULES["market_share"]) == (28, 1000, .5)
    assert zz_agents and datetime.now(timezone.utc)


def test_the_release_checks_cover_the_new_files():
    text = (Path(h.__file__).parent / ".github" / "workflows" / "zz-agents.yml").read_text(encoding="utf-8")
    assert "v63_inputs.py" in text and "v63_evidence.py" in text and text.count("vars.V63_INPUT_POLICY") == 2
    from zz_agent_worker import worker_env
    assert worker_env("zz-pairs", "five_select", {"V63_INPUT_POLICY": "off"})["V63_INPUT_POLICY"] == "off"
