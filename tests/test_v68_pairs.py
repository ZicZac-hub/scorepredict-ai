"""V68's own five for V65's official pair and for the owner's own pairs: the same work as its own pick, and no hand on V65's."""
import copy
from datetime import timedelta
import json

import numpy as np
import pytest

import claude_first
import v59_owner_pair as owner
import v65_early
import v68_agents as A
import v68_collect as Q
import v68_config as C
import v68_dossier as D
import v68_engines as E
import v68_math as M
import v68_pairs as L
import v68_results as R
import v68_select as S
import v68_site as W
import v68_worker as K
from test_claude_first import answered, helped
from test_v68_agents import Provider, clones, show             # noqa: F401
from test_v68_helper import Claude
from test_v68_results import LATER
from v67_world import put, true_rates
from v68_world import DAY, LOCK, MIDNIGHT, feed, finish, first_day, prices, reseal, ticking, world68    # noqa: F401

MIN = timedelta(minutes=1)
OFFICIAL, OWN = ("102", "103"), ("104", "105")
ASKED = "2026-12-29T08:00:00+00:00"


@pytest.fixture(autouse=True)
def empty_memory():
    W._CACHE.clear()


def name_them(monkeypatch, rows, official=OFFICIAL, own=OWN, asked=ASKED):
    """V65 names ``official`` and the owner ``own``, each as the project really stores them."""
    by = {r["fixture_id"]: r for r in rows}
    teams = ("home_team_id", "away_team_id", "home_team", "away_team")
    monkeypatch.setattr(v65_early, "nomination", lambda day, root=None: {"asked": ASKED, "by": "V65", "games": tuple({k: by[i][k] for k in (*teams, "fixture_id")} for i in official)} if official and day == DAY else None)
    monkeypatch.setattr(owner, "PAIRS", {})
    monkeypatch.setattr(owner, "EXTRAS", {DAY: {"asked": asked, "games": tuple({k: by[i][k] for k in teams} for i in own)}} if own else {})
    monkeypatch.setattr(owner, "EXTRAS_2", {})


def shown(root, now):
    W._CACHE.clear()
    out = W.payload(root, now, DAY)
    json.dumps(out, allow_nan=False)
    return out["day"]["named"]


def named(root, monkeypatch, **kw):
    rows = world68(root, **{k: v for k, v in kw.items() if k in ("at", "priced", "count")})
    name_them(monkeypatch, rows, **{k: v for k, v in kw.items() if k in ("official", "own", "asked")})
    return rows


def passed(root, at=LOCK, env=None, request=None):
    return A.run_agent(A.Work(root, ticking(at, .01), env or {}, request), "named-pairs")[0]


def five(root, track="official", ids=OFFICIAL):
    return C.read(L.path(root, DAY, "-".join([track, *ids])))


def v65s(root, rec, lines, track="official", ids=None, coverage=.07):
    """V65's own locked record in the parts that are read from it."""
    from zz_agent_tools import TRACKS
    rows = {str(f["id"]): S.fixture(f) for f in S.S67.day_list(root, LOCK, DAY)[0]}
    put(root/"zz_agents"/TRACKS[track]/"decisions"/f"{DAY}.json", {"legs": [{"fixture": rows[i]} for i in ids or [f["fixture_id"] for f in rec["fixtures"]]], "lines": lines, "coverage": coverage, "cutoff": LOCK.isoformat(), "issued": LOCK.isoformat(), "prediction_engine": "V65"})


# ------------------------------------------------------------------ the five

def test_both_pairs_get_v68s_five_at_midnight(tmp_path, monkeypatch):
    named(tmp_path, monkeypatch)
    rec = passed(tmp_path)
    assert rec["status"] == "successful" and rec["problems"] == [] and len(rec["evidence"]["made"]) == 2
    s = C.settings(tmp_path)
    for track, ids in (("official", OFFICIAL), ("unofficial", OWN)):
        x = five(tmp_path, track, ids)
        assert L.valid(x, s) and A.again(x) == [] and x["official"] is False and x["testing"] is True and x["for"] == L.TRACKS[track]
        assert [f["fixture_id"] for f in x["fixtures"]] == list(ids) and len({tuple(r) for r in x["lines"]}) == 5
        assert MIDNIGHT <= C.utc(x["cutoff"]) <= C.utc(x["issued"]) < C.utc(x["first_kickoff"])
        for i, m in enumerate(x["matches"]):                              # the same combination as V68's own pick, worked out again here
            q = [np.array(C.read(tmp_path/"v68/engines"/DAY/f"{x['name']}-{k}.json")["answers"][ids[i]]["grid"]) for k in C.ENGINES]
            assert np.abs(sum(s["weights"][k]*g/g.sum() for k, g in zip(C.ENGINES, q)) - np.array(m["grid"])).max() < 1e-6
    assert K.check(tmp_path) == []


def test_it_is_the_very_five_v68_would_write_for_its_own_pick(tmp_path, monkeypatch):
    rows = world68(tmp_path)
    s = C.settings(tmp_path)
    assert S.decide(tmp_path, DAY, "midnight", ticking(LOCK, 0.), s)[0] == "decided"
    own = S.decision(tmp_path, DAY)
    ids = tuple(f["fixture_id"] for f in own["fixtures"])
    name_them(monkeypatch, rows, official=ids, own=None)
    A.run_agent(A.Work(tmp_path, ticking(LOCK, 0.), {}), "named-pairs")
    x = five(tmp_path, "official", ids)
    assert x["lines"] == own["lines"] and x["coverage"] == pytest.approx(own["coverage"], abs=1e-9) and x["matches"][0]["grid"] == own["matches"][0]["grid"]


def test_v65s_lines_are_not_read_and_nothing_outside_v68_is_written(tmp_path, monkeypatch):
    from test_v68_select import prints
    named(tmp_path, monkeypatch)
    v65s(tmp_path, None, [["9-9", "9-9"]]*5, ids=OFFICIAL)
    before = prints(tmp_path)
    passed(tmp_path)
    x = five(tmp_path)
    assert prints(tmp_path) == before and "9-9" not in json.dumps(x["lines"])
    other = tmp_path/"other"
    other.mkdir()
    named(other, monkeypatch)
    v65s(other, None, [["0-0", "0-0"]]*5, ids=OFFICIAL)
    passed(other)
    assert five(other)["lines"] == x["lines"] and five(other)["coverage"] == x["coverage"]


def test_a_named_pair_needs_no_five_percent_and_says_nothing_about_the_choice(tmp_path, monkeypatch):
    named(tmp_path, monkeypatch)
    monkeypatch.setattr(C, "LEAST", .5)                                   # far above every real pair
    passed(tmp_path)
    x = five(tmp_path, "unofficial", OWN)
    assert L.valid(x) and x["coverage"] < .5 and x["line_rule"]["floor"] == 0. and A.again(x) == []
    assert x["consensus"]["classification"]["level"] == "named" and all(v["own_pair"] is None for v in x["engines"].values())


def test_one_five_for_each_pair_and_never_a_second(tmp_path, monkeypatch):
    named(tmp_path, monkeypatch)
    passed(tmp_path)
    file = L.path(tmp_path, DAY, "-".join(["official", *OFFICIAL]))
    data = file.read_bytes()
    assert passed(tmp_path, LOCK + 30*MIN)["evidence"]["made"] == [] and file.read_bytes() == data
    file.write_text(json.dumps({**json.loads(data), "coverage": .5}))
    rec = passed(tmp_path, LOCK + 40*MIN)
    assert any("changed after it was saved" in p for p in rec["problems"]) and json.loads(file.read_text())["coverage"] == .5
    assert any("was changed" in p for p in K.check(tmp_path))
    d = shown(tmp_path, LOCK + 41*MIN)
    assert d[0]["state"] == "invalid" and "lines" not in d[0] and "withheld" in d[0]["why"][0] and d[1]["state"] == "locked"


@pytest.mark.parametrize("change", ["lines", "track", "name", "late", "official"])
def test_a_record_that_does_not_hold_together_is_refused(tmp_path, monkeypatch, change):
    named(tmp_path, monkeypatch, own=None)
    passed(tmp_path)
    x = copy.deepcopy(five(tmp_path))
    if change == "lines":
        x["lines"][4] = x["lines"][0]
    elif change == "track":
        x["track"] = "midnight"
    elif change == "name":
        x["name"] = "official-1-2"
    elif change == "late":
        x["issued"] = (C.utc(x["first_kickoff"]) - MIN).isoformat()
    else:
        x["official"] = True
    assert L.valid(five(tmp_path)) and not L.valid(reseal(x))


# ------------------------------------------------------------------ when

def test_nothing_is_locked_before_midnight_and_a_provisional_five_is_marked(tmp_path, monkeypatch):
    named(tmp_path, monkeypatch, at=MIDNIGHT - 45*MIN)
    rec = passed(tmp_path, MIDNIGHT - 30*MIN)
    assert rec["evidence"]["made"] == [] and C.utc(rec["evidence"]["timed"]) == MIDNIGHT and not (tmp_path/"v68/pairs").exists()
    d = shown(tmp_path, MIDNIGHT - 28*MIN)
    assert [x["state"] for x in d] == ["provisional"]*2 and all(len(x["lines"]) == 5 and not x["locked"] and x["V65"] is None for x in d)
    assert A.timed(tmp_path, MIDNIGHT - 20*MIN) <= MIDNIGHT


def test_a_pair_named_later_follows_at_once(tmp_path, monkeypatch):
    late = MIDNIGHT + timedelta(hours=1)
    named(tmp_path, monkeypatch, at=late - MIN, official=None, asked=late.isoformat())
    assert passed(tmp_path, late - 2*MIN)["evidence"]["made"] == []
    assert passed(tmp_path, late + MIN)["evidence"]["made"] == [[DAY, "-".join(["unofficial", *OWN])]]


def test_old_prices_are_waited_for_and_after_the_deadline_nothing_is_made_up(tmp_path, monkeypatch):
    rows = named(tmp_path, monkeypatch, at=MIDNIGHT - timedelta(hours=8))
    rec = passed(tmp_path)
    assert rec["evidence"]["made"] == [] and "expired" in rec["evidence"]["waiting"][f"{DAY} Your own pair"] and C.utc(rec["evidence"]["timed"]) <= LOCK + 5*MIN
    d = shown(tmp_path, LOCK + MIN)[1]
    assert d["state"] == "waiting" and "expired" in d["why"][0] and "lines" not in d
    rec = passed(tmp_path, LOCK + timedelta(hours=2))
    assert rec["evidence"]["waiting"] and rec["evidence"]["timed"] is None                # every pass tries again, and nothing else is held up for it
    at = MIDNIGHT + timedelta(hours=3)
    feed(tmp_path, rows, at)
    for r in rows:
        if r["fixture_id"] in OFFICIAL:
            prices(tmp_path, r, at)
    assert passed(tmp_path, at + MIN)["evidence"]["made"] == [[DAY, "-".join(["official", *OFFICIAL])]]
    first = min(C.utc(r["kickoff_utc"]) for r in rows if r["fixture_id"] in OWN)
    for r in rows:
        prices(tmp_path, r, first - 4*MIN)
    passed(tmp_path, first - 4*MIN + timedelta(seconds=5))
    x = five(tmp_path, "unofficial", OWN)
    assert C.intact(x) and x["status"] == "no five" and "lines" not in x and "expired" in x["why"][0]
    passed(tmp_path, first - 3*MIN)
    assert five(tmp_path, "unofficial", OWN) == x and K.check(tmp_path) == []
    assert shown(tmp_path, first)[1]["state"] == "none"


def test_the_five_waits_for_claude_half_an_hour_at_most(tmp_path, monkeypatch):
    rows = named(tmp_path, monkeypatch)
    monkeypatch.setattr(claude_first, "FROM_DAY", DAY)
    rec = passed(tmp_path)
    assert rec["evidence"]["made"] == [] and all("Claude" in x for x in rec["evidence"]["waiting"].values())
    for r in rows:
        if r["fixture_id"] in OFFICIAL:
            answered(tmp_path, DAY, r, LOCK + 3*MIN)
    rec = passed(tmp_path, LOCK + 4*MIN)
    assert rec["evidence"]["made"] == [[DAY, "-".join(["official", *OFFICIAL])]] and five(tmp_path)["claude_check"]["state"] == "checked" and five(tmp_path)["claude_check"]["weight_in_the_pick"] == 0
    rec = passed(tmp_path, LOCK + 31*MIN)
    assert rec["evidence"]["made"] == [[DAY, "-".join(["unofficial", *OWN])]] and five(tmp_path, "unofficial", OWN)["claude_check"]["state"] == "not checked"


def test_claude_is_asked_about_a_pair_that_waits_for_him_although_its_next_try_is_near(tmp_path, monkeypatch):
    named(tmp_path, monkeypatch, official=None)
    monkeypatch.setattr(claude_first, "FROM_DAY", DAY)
    C.write(C.path_of(tmp_path, "skips", DAY), C.seal({"day": DAY, "why": ["test"]}))             # V68's own lock waits for nobody
    passed(tmp_path)
    assert L.held(tmp_path, DAY, LOCK + MIN) and not S.held(tmp_path, DAY) and A.timed(tmp_path, LOCK + 2*MIN) - (LOCK + 2*MIN) < timedelta(seconds=200)
    claude = Claude()
    helped(tmp_path, LOCK + 2*MIN, claude)
    assert len([b for b in claude.sent if b["max_tokens"] > 1]) >= 2
    assert passed(tmp_path, LOCK + 8*MIN)["evidence"]["made"] and five(tmp_path, "unofficial", OWN)["claude_check"]["state"] == "checked" and not L.held(tmp_path, DAY, LOCK + 9*MIN)


def test_a_five_made_long_after_midnight_keeps_the_check_v65_locked_with(tmp_path, monkeypatch):
    late = MIDNIGHT + timedelta(hours=4)
    rows = named(tmp_path, monkeypatch, at=late - MIN, own=None)
    monkeypatch.setattr(claude_first, "FROM_DAY", DAY)
    pair = [r for r in rows if r["fixture_id"] in OFFICIAL]
    for r in pair:
        answered(tmp_path, DAY, r, MIDNIGHT - timedelta(hours=3))
    claude_first.keep(tmp_path, DAY, claude_first.look(tmp_path, DAY, pair, MIDNIGHT, MIDNIGHT + 30*MIN), "x")
    passed(tmp_path, late)
    assert five(tmp_path)["claude_check"]["state"] == "checked" and "Claude checked both" in five(tmp_path)["claude_check"]["said"]


def test_a_fault_of_one_pair_costs_neither_the_other_nor_v68s_own_pick(tmp_path, monkeypatch):
    named(tmp_path, monkeypatch)
    real = L.work_out
    monkeypatch.setattr(L, "work_out", lambda root, day, name, *a, **kw: 1/0 if name.startswith("official") else real(root, day, name, *a, **kw))
    states, _ = K.run(tmp_path, ticking(LOCK, .01), {})
    assert {v["status"] for v in states.values()} == {"successful"} and S.decision(tmp_path, DAY) and five(tmp_path, "unofficial", OWN) and five(tmp_path) is None
    assert any("ZeroDivisionError" in p for p in C.read(A.report_path(tmp_path, "named-pairs"))["problems"])


def test_a_match_that_is_gone_is_said(tmp_path, monkeypatch):
    rows = named(tmp_path, monkeypatch)
    monkeypatch.setattr(owner, "EXTRAS", {DAY: {"asked": ASKED, "games": ({"home_team_id": "991", "away_team_id": "992", "home_team": "Nobody", "away_team": "Noone"}, {k: rows[4][k] for k in ("home_team_id", "away_team_id", "home_team", "away_team")})}})
    rec = passed(tmp_path)
    assert rec["evidence"]["waiting"] == {f"{DAY} Your own pair": "one of the two matches is not in the newest fixture list"} and len(rec["evidence"]["made"]) == 1
    d = shown(tmp_path, LOCK + MIN)[1]
    assert d["state"] == "waiting" and d["matches"][0]["name"] == "Nobody v Noone"


# ------------------------------------------------------------------ later moments, research, requests

def test_the_later_moments_belong_to_the_five_and_never_touch_it(tmp_path, monkeypatch):
    rows = named(tmp_path, monkeypatch, own=None)
    passed(tmp_path)
    x, name = five(tmp_path), "-".join(["official", *OFFICIAL])
    at = C.utc(x["first_kickoff"]) - 60*MIN
    feed(tmp_path, rows, at)
    for r in rows:
        h, a = true_rates(int(r["home_team_id"]), int(r["away_team_id"]))
        prices(tmp_path, r, at, rates=(1.35*h, .75*a))
    passed(tmp_path, at + timedelta(seconds=5))
    got = L.moments(tmp_path, DAY, name, x)
    assert [m["track"] for m in got] == ["T-60"] and got[0]["decision"] == x["sha256"] and got[0]["lines"] != x["lines"] and five(tmp_path) == x and A.again(got[0]) == []
    assert C.read(L.moment_path(tmp_path, DAY, name, "T-120"))["status"] == "missed" and not (tmp_path/"v68/stages").exists()
    assert K.check(tmp_path) == []
    later = shown(tmp_path, at + 2*MIN)[0]["moments"]
    assert {m["name"]: m["state"] for m in later} == {"T-120": "missed", "T-90": "missed", "T-60": "forecast", "T-45": "to come", "T-25": "to come"}


def test_each_pair_gets_a_research_file_and_the_ai_services_get_it_first(tmp_path, monkeypatch):
    named(tmp_path, monkeypatch)
    for n in range(3):
        passed(tmp_path, LOCK + 5*n*MIN)
    w = A.Work(tmp_path, ticking(LOCK + 20*MIN), {})
    got = w.researched()
    assert [[m["fixture"]["fixture_id"] for m in d["matches"]] for _, d, _ in got] == [list(OFFICIAL), list(OWN)] and all(locked for *_, locked in got)
    d = shown(tmp_path, LOCK + 20*MIN)
    assert all(m["dossier"]["courses"]["draws"] >= D.DRAWS for x in d for m in x["research"]) and len(json.dumps(d)) < 400_000


def test_a_waiting_pair_gets_fresh_prices_but_not_on_every_pass(tmp_path, monkeypatch):
    rows = named(tmp_path, monkeypatch, at=MIDNIGHT - timedelta(hours=8))
    C.write(C.path_of(tmp_path, "skips", DAY), C.seal({"day": DAY, "why": ["test"]}))
    at = LOCK + timedelta(hours=5)
    feed(tmp_path, rows, at - MIN)
    assert {f["fixture_id"] for f, what in Q.needs(tmp_path, at) if what == "prices"} == {*OFFICIAL, *OWN}
    got = Q.collect(tmp_path, at, {"API_FOOTBALL_KEY": "k"}, Provider(rows, at))
    assert got["sent"] == 4 and len(passed(tmp_path, at + MIN)["evidence"]["made"]) == 2
    (tmp_path/"b").mkdir()
    named(tmp_path/"b", monkeypatch, at=MIDNIGHT - timedelta(hours=8))
    feed(tmp_path/"b", rows, at - MIN)
    for r in rows:
        prices(tmp_path/"b", r, at - 10*MIN, updated=at - timedelta(hours=9))              # just asked, and the bookmakers are still old
    assert [w for f, w in Q.needs(tmp_path/"b", at) if w == "prices" and f["fixture_id"] in (*OFFICIAL, *OWN)] == []


# ------------------------------------------------------------------ results and the record

def test_the_result_is_compared_with_v65s_five_on_the_same_pair_and_counted_apart(tmp_path, monkeypatch):
    rows = named(tmp_path, monkeypatch)
    K.run(tmp_path, ticking(LOCK, .01), {})
    a, b = five(tmp_path), five(tmp_path, "unofficial", OWN)
    v65s(tmp_path, a, [["9-9", "9-9"]]*5)
    v65s(tmp_path, b, b["lines"], track="unofficial")
    goals = lambda s: tuple(map(int, s.split("-")))                                          # noqa: E731
    finish(tmp_path, rows, {**dict.fromkeys((r["fixture_id"] for r in rows), (0, 0)), **dict(zip(OFFICIAL, map(goals, a["lines"][3]))), **dict(zip(OWN, map(goals, b["lines"][0])))}, LATER)
    K.run(tmp_path, ticking(LATER + MIN, .01), {}, only=["result-settlement", "accuracy", "independent-auditor", "data-integrity"])
    g = C.read(L.result_path(tmp_path, DAY, a["name"]))
    assert g["state"] == "won" and g["line"] == 4 and g["forecast"] == a["sha256"]
    t = C.read(tmp_path/"v68/scoreboard.json")
    assert {k: t["named_by_others"]["official"][k] for k in ("settled", "won")} == {"settled": 1, "won": 1} and t["named_by_others"]["official"]["against_V65"] == {"both_finished": 1, "V68": 1, "V65": 0, "gained": 1, "lost": 0, "p": 1.}
    assert t["named_by_others"]["own"]["against_V65"]["V65"] == 1 and t["named_by_others"]["own"]["against_V65"]["gained"] == 0
    assert t["main"]["settled"] == 1 and t["days"]["decided"] == 1                           # V68's own record counts its own pick alone
    d = shown(tmp_path, LATER + 5*MIN)
    assert d[0]["state"] == "won" and [x["hit"] for x in d[0]["lines"]] == [False, False, False, True, False] and d[0]["V65"]["state"] == "lost" and d[0]["review"]["rank"] == M.rank_of(*(m["grid"] for m in a["matches"]), a["lines"][3])
    assert [x["in_V65"] for x in d[1]["lines"]] == [True]*5 and d[1]["V65"]["not_in_V68"] == [] and K.check(tmp_path) == []


def test_when_v65_goes_on_with_other_matches_the_new_pair_gets_its_own_five(tmp_path, monkeypatch):
    named(tmp_path, monkeypatch, own=None)
    passed(tmp_path)
    old = five(tmp_path)
    v65s(tmp_path, None, [["1-1", "1-1"]]*5, ids=("106", "107"))
    passed(tmp_path, LOCK + 10*MIN)
    new = five(tmp_path, "official", ("106", "107"))
    assert L.valid(new) and five(tmp_path) == old
    t = L.table(tmp_path, R.Scores(tmp_path, LOCK + 11*MIN))["official"]
    assert t["sealed"] == 2 and t["pair_was_replaced"] == 1 and t["open"] == 1
    d = shown(tmp_path, LOCK + 12*MIN)
    assert len(d) == 1 and [m["name"] for m in d[0]["matches"]] == ["Home 6 v Away 6", "Home 7 v Away 7"]


def test_the_first_five_on_main_stays_with_its_engines(clones, monkeypatch):                  # noqa: F811
    main, places = clones
    monkeypatch.setattr(K.time, "sleep", lambda s: None)
    names = ("pairs/2027-01-01/official-1-2", "engines/2027-01-01/official-1-2-V65", "pair_moments/2027-01-01/official-1-2-T-60", "engines/2027-01-01/official-1-2-T-60-V65")
    for at, who in zip(places, ("first", "second")):
        for name in (*names, "pair_views/2027-01-01/official-1-2"):
            put(at/f"data/v68/{name}.json", {"by": who})
        monkeypatch.chdir(at)
        assert K.publish()
    assert [show(main, f"data/v68/{name}.json") for name in names] == [{"by": "first"}]*4 and show(main, "data/v68/pair_views/2027-01-01/official-1-2.json") == {"by": "second"}


def test_a_day_without_named_pairs_is_quiet(tmp_path, monkeypatch):
    named(tmp_path, monkeypatch, official=None, own=None)
    rec = passed(tmp_path)
    assert rec["status"] == "successful" and rec["summary"] == "no pair is named" and not (tmp_path/"v68/pairs").exists() and shown(tmp_path, LOCK) == []
    assert E and L.table(tmp_path, R.Scores(tmp_path, LOCK))["own"]["settled"] == 0
