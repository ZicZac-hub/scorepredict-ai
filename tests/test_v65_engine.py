"""V65 as the official engine: one record a day, V63's rules inside it, a stated baseline when V64 has no answer."""
from datetime import timedelta
import json
import threading

import numpy as np
import pytest

import unofficial_pair as U
import v56_official as site
import v57_big_five as D
import v59_owner_pair as O
import v61_owner_lock as L
import v62_official as official
import v63_double as v63
import website_routing as routing
import zz_agent_tasks as tasks
import zz_agent_v65 as Z65
import zz_agents as agents
from test_unofficial_pair import extra                                                    # noqa: F401
from test_v61_owner_lock import DAY as NAMED_DAY, MIDNIGHT, MIN, named                    # noqa: F401
from test_zz_agent_v57 import context
from test_zz_agent_v63 import DAY, KO, M, NOW, game, fixture, prices
from v65_help import adapters, close, put, release, sealed, v65
from zz_agent_tools import read, write

pytestmark = pytest.mark.v56_site
V, base = D.V, D.base


@pytest.fixture
def live(tmp_path, monkeypatch):
    """Three frozen matches of one kickoff with current prices, 24 minutes before it, and V65 switched on."""
    monkeypatch.setattr(O, "PAIRS", {})
    monkeypatch.setattr(O, "EXTRAS", {})
    state = {"root": tmp_path, "quotes": prices(KO - 60*M) + prices(NOW)}
    monkeypatch.setattr(V, "load_quotes", lambda *_: state["quotes"])
    monkeypatch.setattr(base.sources, "evidence", lambda *a, **k: {"lineups": {"found": False}, "injuries": {"found": False}, "players": {}})
    for i in (1, 2, 3):
        write(tmp_path / V.OUT_NAME / "v52_game_sets" / DAY / f"{i}.json", game(fixture(i), KO - 60*M))
    state["second"] = release(tmp_path, monkeypatch, DAY)

    def tick(at=NOW, env=None):
        o = agents.Orchestrator(tmp_path, now=at, env={"ZZ_WORLD_SHADOW": "false", **(env or {})})
        o.load()
        ctx = agents.Context(o, "zz-pairs", {"kind": "five_select"})
        state["ctx"] = ctx
        return tasks.five_task(ctx)["metrics"]
    state.update(tick=tick, saved=lambda: site.decisions(tmp_path).get(DAY))
    return state


def test_v65_locks_once_with_v63_and_v64_inside(live):
    assert live["tick"](NOW - 2*M)["official_engine"] == "V65" and live["saved"]() is None      # the window is not open yet
    live["tick"]()
    rec, root = live["saved"](), live["root"]
    assert rec["version"] == v65.VERSION and rec["prediction_engine"] == "V65" and routing.five_engine(DAY, rec) == "V65"
    assert len({tuple(x) for x in rec["lines"]}) == 5 and len({x["fixture"]["fixture_id"] for x in rec["legs"]}) == 2
    ref = rec["v63_reference"]
    assert ref["prediction_engine"] == "V63" and D.validate(root, ref, DAY, None, NOW, archive=True)      # V63's own lock, unchanged and valid
    assert rec["v65"]["state"] == "combined" and rec["v65"]["weights"] == {"v63": .65, "v64": .35}
    for leg, old, m in zip(rec["legs"], ref["legs"], rec["v65"]["matches"]):
        assert close(leg["grid"], .65*np.array(old["grid"]) + .35*np.array(m["v64"]["grid"])) and m["moved_from_v63"] > .001
        assert m["v64"]["cutoff"] == rec["cutoff"] and m["shared_evidence"]["shared_bookmakers"] == ["alpha", "beta", "gamma"]
    assert D.validate(root, rec, DAY, None, NOW, archive=True) and official.state(root, DAY, NOW)["state"] in official.LOCKED
    assert Z65.reproduce(rec) is None
    live["tick"](NOW + M)
    assert live["saved"]() == rec                                           # written once
    assert [r["status"] for r in site.rows(root, NOW, {})] == ["locked"]


@pytest.mark.parametrize("field,value", [("lines", lambda r: r["lines"][::-1]), ("coverage", lambda r: .5), ("v65", lambda r: {**r["v65"], "weights": {"v63": .5, "v64": .5}}),
                                         ("v65_registration", lambda r: "x"), ("prediction_engine", lambda r: "V63"), ("version", lambda r: v65.NAMED),
                                         ("v65", lambda r: {**r["v65"], "state": "degraded"}), ("risk", lambda r: [])])
def test_a_changed_record_is_refused(live, field, value):
    live["tick"]()
    rec = live["saved"]()
    changed = base.seal({**{k: v for k, v in rec.items() if k != "record_sha256"}, field: value(rec)})
    assert not D.validate(live["root"], changed, DAY, None, NOW)
    v64 = json.loads(json.dumps(rec))
    v64["v65"]["matches"][0]["v64"]["grid"][1][0] += .01
    assert not D.validate(live["root"], base.seal({k: v for k, v in v64.items() if k != "record_sha256"}), DAY, None, NOW)


@pytest.mark.parametrize("fault", [dict(why="A v B: fewer than three bookmakers with recent prices"), {"raise": RuntimeError("provider down")}, dict(late=NOW + M)])
def test_without_v64_the_pick_is_v63s_and_says_degraded(live, fault):
    live["second"].update(fault)
    live["tick"]()
    rec = live["saved"]()
    assert rec["prediction_engine"] == "V65" and rec["v65"]["state"] == "degraded" and all(m["why"] and m["v64"] is None for m in rec["v65"]["matches"])
    assert rec["lines"] == rec["v63_reference"]["lines"] and D.validate(live["root"], rec, DAY, None, NOW)
    assert Z65.reproduce(rec) is None


def test_a_slow_second_engine_never_costs_the_lock(tmp_path, monkeypatch):
    release(tmp_path, monkeypatch, DAY)
    clock = iter([0., 100., 200.])
    s = adapters.Second(tmp_path, NOW, seconds=45, clock=lambda: next(clock))
    assert s.grid(fixture(1)) == (None, "V64 took too long")


@pytest.mark.parametrize("how", ["variable", "switch", "weights"])
def test_the_switch_back_gives_an_undecided_day_to_v63(live, how, monkeypatch):
    env = {"V65_ENGINE": "off"} if how == "variable" else {}
    if how == "switch":
        put(live["root"] / "v65/switch.json", {"mode": "off"})
    if how == "weights":
        put(live["root"] / "v65/weights.json", {"broken": True})
    assert live["tick"](env=env)["official_engine"] == "V63"
    rec = live["saved"]()
    assert rec["prediction_engine"] == "V63" and "v63_reference" not in rec and D.validate(live["root"], rec, DAY, None, NOW)
    assert (how == "weights") == any(i["code"] == "v65_release" for i in live["ctx"].found)     # a damaged release is reported, not silent
    if how != "weights":                                                   # after the switch forward the V63 pick of the day stands
        put(live["root"] / "v65/switch.json", {"mode": "official", "approved_by_owner": "2026-12-28"})
        live["tick"](NOW + M)
        assert live["saved"]() == rec and D.validate(live["root"], rec, DAY, None, NOW + M)


def test_days_before_the_start_keep_v63(live, monkeypatch):
    monkeypatch.setattr(v65, "FIRST", "2026-12-27")
    monkeypatch.setitem(v65.RULES, "from_day", "2026-12-27")
    live["tick"]()
    assert live["saved"]()["prediction_engine"] == "V63"


def test_two_workers_at_the_same_moment_leave_one_decision(live):
    """An old V63 run and a new V65 run reach the write together: one record, and the other is told so."""
    live["tick"]()
    rec, path = live["saved"](), live["root"] / "race/2026-12-26.json"
    out = {}
    threads = [threading.Thread(target=lambda k=k, r=r: out.update({k: official.record_once(path, r, lambda x: True)})) for k, r in (("old", rec["v63_reference"]), ("new", rec))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(out.values()) == ["conflict", "written"] and read(path) in (rec, rec["v63_reference"])


def test_old_prices_give_no_pick_and_the_day_is_skipped_not_forced(live):
    live["quotes"] = prices(NOW, age=361)
    live["tick"]()
    assert live["saved"]() is None
    live["tick"](KO + timedelta(days=1))
    assert live["saved"]()["status"] == "skipped"
    Z65.skips(live["root"], KO + timedelta(days=1))
    skip = read(live["root"] / "zz_agents/v65/skips" / f"{DAY}.json")
    assert skip["counted_as"] == "no pick, not a miss" and skip["checks"]["refused_for_prices"] > 0 and skip["could_data_have_arrived_in_time"].startswith("yes")


def test_the_pair_study_is_private_and_bound_to_the_lock(live):
    live["tick"]()
    got, rec = read(live["root"] / "zz_agents/v65/pairs" / f"{DAY}.json"), live["saved"]()
    assert got["research_only"] is True and got["official_sha256"] == rec["record_sha256"] and got["alternative"]["pairs_eligible"] == 3
    assert read(v63.trial_file(D.folder(live["root"]), DAY))["official_sha"] == rec["v63_reference"]["record_sha256"]


# ------------------------------------------------------------------ the owner's pairs

def test_a_named_pair_locks_at_midnight_with_v65(named, monkeypatch):                     # noqa: F811
    state = release(named["root"], monkeypatch, NAMED_DAY)
    v65.start(named["root"], D.folder(named["root"]), MIDNIGHT - MIN)
    v63.registration(D.folder(named["root"]), MIDNIGHT - MIN)
    assert named["run"](MIDNIGHT - MIN)["status"] == "waiting"
    assert named["run"](MIDNIGHT)["status"] == "saved"
    rec = read(D.folder(named["root"]) / "decisions" / (NAMED_DAY + ".json"))
    assert rec["version"] == v65.NAMED and rec["owner_pair"] == O.record(NAMED_DAY) and L.is_lock(rec) and L.is_lock(rec["v63_reference"])
    assert D.validate(named["root"], rec, NAMED_DAY, None, MIDNIGHT) and [x["fixture"]["fixture_id"] for x in rec["legs"]] == ["5", "6"]
    assert {x[2] for x in state["asked"]} == {41}                          # the league reaches V64's team strengths


def test_the_unofficial_pair_is_v65s_too_and_never_official(extra, monkeypatch):          # noqa: F811
    release(extra["root"], monkeypatch, NAMED_DAY)
    v65.start(extra["root"], D.folder(extra["root"]), MIDNIGHT - MIN)
    assert extra["lock"](MIDNIGHT) == [{"day": NAMED_DAY, "state": "locked"}]
    rec = read(U.path_of(extra["root"], NAMED_DAY))
    assert rec["version"] == v65.UNOFFICIAL and rec["official"] is False and rec["prediction_engine"] == "V65"
    assert U.valid(rec, NAMED_DAY, extra["root"]) and U.valid(rec["v63_reference"], NAMED_DAY)
    assert abs(sum(rec["chances"]) - rec["coverage"]) < 1e-5 and not (D.folder(extra["root"]) / "decisions").exists()
    official_copy = base.seal({**{k: v for k, v in rec.items() if k != "record_sha256"}, "official": True})
    assert not U.valid(official_copy, NAMED_DAY, extra["root"])


# ------------------------------------------------------------------ previews

def view(at, lines=None):
    f = [{**fixture(i), "league_id": 39} for i in (1, 2)]
    lines = lines or [{"score1": a, "score2": b} for a, b in (("0-0", "0-0"), ("1-0", "0-0"), ("0-0", "1-0"), ("0-1", "0-0"), ("0-0", "0-1"))]
    return {"day": DAY, "prediction_engine": "V63", "state": "preview only", "fixtures": f, "lines": lines, "coverage": .2, "expires": (at + 60*M).isoformat(), "readiness": []}


def test_a_preview_expires_and_can_never_be_graded_or_locked(live, monkeypatch):
    live["tick"](NOW - 200*M)
    root, at = live["root"], NOW - 100*M
    q = v63.shape.grid(np.outer(*[[.4, .3, .2, .1] + [0]*7]*2))
    legs = [{"fixture": fixture(i), "grid": q.tolist(), "books": [], "reliability": 1.} for i in (1, 2)]
    got = base.seal(v65.preview(root, D.folder(root), at, DAY, view(at), legs))
    assert got["prediction_engine"] == "V65" and got["preview_only"] is True and got["eligible_for_grading"] is False and len(got["lines"]) == 5
    assert got["combination"]["state"] == "combined" and got["v64_lines"] and got["critic"]["changes_scores"] is False
    assert v65.fresh_enough(got, view(at), at + 2*M) and not v65.fresh_enough(got, view(at), at + 5*M) and not v65.fresh_enough(got, view(at), at + 61*M)
    assert v65.fresh_enough(got, view(at), at, legs)
    assert not v65.fresh_enough(got, view(at), at - M, legs)
    assert not v65.fresh_enough(got, view(at), at, [])
    assert not v65.fresh_enough(got, view(at), at, [{**legs[0], "market_grid": q.tolist()}, legs[1]])
    assert not v65.fresh_enough(got, view(at), at, [{**legs[0], "grid": q[::-1].tolist()}, legs[1]])
    changed = view(at)
    changed["fixtures"][0]["kickoff_utc"] = (KO + M).isoformat()
    assert not v65.fresh_enough(got, changed, at, legs)
    assert not v65.fresh_enough(got, {**view(at), "readiness": [{"lineup": True}]}, at, legs)
    write(D.folder(root) / v65.PREVIEW, got)
    import v65_site
    assert v65_site.preview(root, at + M, DAY) and v65_site.preview(root, at + 61*M, DAY) is None
    assert Z65.sets(root, at + M)[0]["locked"] is False and Z65.sets(root, at + 61*M) == []
    for t in (at - M, at + 60*M):
        assert not Z65.sets(root, t) and v65_site.preview(root, t, DAY) is None
    assert not v65.preview_open({**got, "expires": (KO + M).isoformat()}, KO)
    def fail(*args):
        raise ValueError("bad grid")
    monkeypatch.setattr(v65, "preview", fail)
    assert tasks.v65_preview(context(root, at), D.folder(root), DAY, changed, legs)["state"] == "unavailable"
    assert not Z65.sets(root, at) and v65_site.preview(root, at, DAY) is None
    assert live["saved"]() is None and Z65.audit(context(root, at, agent="zz-audit"))["metrics"]["checked"] == 0


def test_settled_records_of_older_engines_are_untouched():
    """Every decision of the repository keeps its own engine and still passes its own checks."""
    from pathlib import Path
    data = Path(__file__).resolve().parents[1] / "data"
    seen = {}
    for path in sorted((D.folder(data) / "decisions").glob("*.json")):
        rec = read(path)
        if path.stem <= "2026-12-28":
            seen[path.stem] = rec["record_sha256"][:12]
            assert not v65.is_v65(rec) and v65.v63_of(rec) is rec
            if path.stem >= "2026-12-24":
                assert rec["prediction_engine"] == "V63"
    assert seen["2026-12-28"] == "9f49d21a4594" and seen["2026-12-27"] == "395fe9b40d55" and seen["2026-12-24"] == "1ff58e9f5f68"


# ------------------------------------------------------------------ results, clocks and restarts

def final(f, home, away, *, at=KO + 130*M, status="FT", **more):
    return {("API-Football", str(f["fixture_id"])): {"provider": "API-Football", "fixture_id": str(f["fixture_id"]), "home_team_id": f["home_team_id"], "away_team_id": f["away_team_id"],
                                                     "kickoff_utc": f["kickoff_utc"], "home_goals": home, "away_goals": away, "status": status, "score_basis": "regulation",
                                                     "verified_at_utc": at.isoformat(), **more}}


def graded(live, finals, at=KO + 200*M):
    row, = site.rows(live["root"], at, finals)
    return row["status"], row["actual_scores"], row["hit"], row["winning_line"]


def test_trial_waits_for_verified_finals_and_bad_trial_cannot_disqualify_an_official_hit(live, monkeypatch):
    import v65_coverage as trial
    live["tick"]()
    rec, root = live["saved"](), live["root"]
    body = trial._body(rec, NOW + M)
    path = trial._path(root, DAY)
    base.slate._once(path, body)
    a, b = (x["fixture"] for x in rec["legs"])
    hit = [[int(n) for n in s.split("-")] for s in rec["lines"][0]]
    finals = final(a, *hit[0])
    monkeypatch.setattr(V, "_results", lambda _: finals)
    def audit():
        Z65.audit(context(root, KO + 200*M, agent="zz-audit"))
        return read(Z65.folder(root) / "scoreboard.json")
    assert audit()["coverage_trial"]["verified"] == 0
    finals.update(final(b, *hit[1]))
    counts = audit()["coverage_trial"]
    assert counts["verified"] == counts["official_hits"] == counts["trial_hits"] == 1
    path.write_text("corrupt")
    report = audit()
    assert report["coverage_trial"]["invalid"] == 1
    assert report["decisions"]["official"][DAY]["state"] == "verified"


def test_a_v65_pick_is_graded_on_both_regulation_scores_of_one_line(live):
    live["tick"]()
    rec = live["saved"]()
    a, b = (x["fixture"] for x in rec["legs"])
    hit = [[int(n) for n in s.split("-")] for s in rec["lines"][3]]
    assert graded(live, {**final(a, *hit[0]), **final(b, *hit[1])}) == ("verified", rec["lines"][3], True, 4)
    # After extra time or penalties the stored row still holds the score of the 90 minutes. Without it nothing is graded.
    assert graded(live, {**final(a, *hit[0], status="AET"), **final(b, *hit[1], status="PEN")})[:3] == ("verified", rec["lines"][3], True)
    assert graded(live, {**final(a, *hit[0], score_basis="after_extra_time"), **final(b, *hit[1])})[0] == "pending"
    # Two right scores from two different lines are no hit.
    firsts, pairs = {x for x, _ in rec["lines"]}, {tuple(x) for x in rec["lines"]}
    mixed = next(([x, y] for x in firsts for _, y in rec["lines"] if (x, y) not in pairs), None)
    if mixed:
        c = [[int(n) for n in s.split("-")] for s in mixed]
        assert graded(live, {**final(a, *c[0]), **final(b, *c[1])}) == ("verified", mixed, False, None)


def test_the_permanent_record_and_the_archive_keep_v65s_name(live, monkeypatch):
    import hit_miss
    from archive_tools import history
    live["tick"]()
    rec = live["saved"]()
    a, b = (x["fixture"] for x in rec["legs"])
    lines = [[int(n) for n in s.split("-")] for s in rec["lines"][0]]
    got = hit_miss.update(context(live["root"], NOW + M, agent="zz-audit"))
    assert got["official"]["PENDING"] == 1 and not got["not_saved"]
    monkeypatch.setattr(V, "_results", lambda root: {**final(a, *lines[0]), **final(b, *lines[1])})
    got = hit_miss.update(context(live["root"], KO + 200*M, agent="zz-audit"))
    kept = read(hit_miss.folder(live["root"]) / "official" / f"{DAY}.json")
    assert got["official"]["HIT"] == 1 and (kept["engine"], kept["winning_line"], kept["decision_sha256"]) == (v65.VERSION, 1, rec["record_sha256"])
    assert history.engine_of(None, rec["version"]) == "V65" and history.doubles_engine({"method": routing.five_label(DAY, rec), "series": "x"}, {}) == "V65"


def test_one_final_waits_even_when_no_line_can_come_in(live):
    live["tick"]()
    a, b = (x["fixture"] for x in live["saved"]()["legs"])
    status, scores, hit, line = graded(live, final(a, 8, 8))
    assert (status, scores, hit, line) == ("pending", ["8-8", None], None, None)


def test_postponed_and_corrected_matches(live, monkeypatch):
    live["tick"]()
    a, b = (x["fixture"] for x in live["saved"]()["legs"])
    moved = {**final(a, 1, 0), **final(b, 1, 0)}
    moved["API-Football", str(b["fixture_id"])]["kickoff_utc"] = (KO + 26*60*M).isoformat()
    assert graded(live, moved, KO + 40*60*M)[0] == "void"                                   # played on another day: no hit and no miss
    before, after = {**final(a, 6, 6), **final(b, 0, 0)}, {**final(a, 1, 0, corrected_at_utc=(KO + 300*M).isoformat()), **final(b, 0, 0)}
    assert graded(live, before)[2] is False
    assert graded(live, after, KO + 400*M)[1] == ["1-0", "0-0"]
    for finals, compared, hits in ((moved, 0, None), (before, 1, 0), (after, 1, int(["1-0", "0-0"] in live["saved"]()["lines"]))):
        monkeypatch.setattr(Z65.V, "_results", lambda root: finals)                          # noqa: B023
        got = Z65.audit(context(live["root"], KO + 40*60*M, agent="zz-audit"))["metrics"]["official"]
        assert got["compared"] == compared and got["states"].get("void", 0) == 1 - compared   # a void pair counts for no engine
        assert not compared or (set(got["arms"]) == {"v63", "v64", "v65", "market"} and got["arms"]["v65"]["hits"] == hits)


def test_a_restart_after_a_lost_publication_keeps_the_same_record(live):
    live["tick"]()
    rec = live["saved"]()
    path = D.folder(live["root"]) / "decisions" / f"{DAY}.json"
    live["quotes"] = live["quotes"] + prices(NOW + M)            # a new worker on another machine, with newer prices
    live["tick"](NOW + 2*M)
    live["tick"](NOW + 90*M)
    assert read(path) == rec and [r["status"] for r in site.rows(live["root"], NOW + 90*M, {})] == ["pending"]


@pytest.mark.parametrize("day,utc", [("2026-12-29", "2026-12-28T13:00:00+00:00"), ("2027-04-04", "2027-04-03T13:00:00+00:00"), ("2027-04-05", "2027-04-04T14:00:00+00:00"),
                                     ("2027-10-04", "2027-10-03T13:00:00+00:00")])
def test_sydney_midnight_follows_daylight_saving(day, utc):
    at = O.midnight(day)
    assert at == V.utc(utc) and V.sydney_day(at) == day and V.sydney_day(at - M) < day


# ------------------------------------------------------------------ the balanced five beside the official one

def critics(root, at):
    o = agents.Orchestrator(root, now=at, env={})
    o.load()
    return agents.Context(o, "zz-critic", {"kind": "review"})


def test_the_critic_seals_it_after_a_real_lock_and_the_audit_counts_each_apart(live, monkeypatch):
    import v65_beside
    import v65_site as page
    import zz_agent_critic as critic
    live["tick"]()
    rec, root = live["saved"](), live["root"]
    monkeypatch.setattr(v65_beside, "datetime", type("Clock", (), {"now": staticmethod(lambda tz=None: NOW + M)}))
    critic.task(critics(root, NOW + M))
    x = read(v65_beside.path(root, DAY))
    assert x["source"] == rec["record_sha256"] and x["fives"]["official"]["lines"] == rec["lines"] and live["saved"]() == rec
    a, b = (leg["fixture"] for leg in rec["legs"])
    scores = x["fives"]["second"]["lines"][0]
    hit = [[int(n) for n in s.split("-")] for s in scores]
    monkeypatch.setattr(V, "_results", lambda _: {**final(a, *hit[0]), **final(b, *hit[1])})

    def audit():
        Z65.audit(context(root, KO + 200*M, agent="zz-audit"))
        return read(Z65.folder(root)/"scoreboard.json")["beside"]
    t = audit()
    assert t["days"] == 1 and t["second"]["hits"] == 1 and t["official"]["hits"] == int(scores in rec["lines"]) and t["invalid"] == 0
    made = page.of_record(root, DAY, rec, "official", scores)["balanced"]
    assert made["result"] == ("won" if scores in made["lines"] else "lost") and made["record"]["won"] + made["record"]["lost"] == 1
    v65_beside.path(root, DAY).write_text("corrupt")
    t = audit()
    assert t["days"] == 0 and t["invalid"] == 1 and page.of_record(root, DAY, rec)["balanced"] is None


def test_a_fault_beside_the_five_never_stops_the_critic(live, monkeypatch):
    import v65_beside
    import zz_agent_critic as critic
    live["tick"]()

    def broken(*a):
        raise ValueError("broken")
    monkeypatch.setattr(v65_beside, "capture", broken)
    assert critic.task(critics(live["root"], NOW + M))["metrics"]["reviewed"]
