"""V68's day: three sealed answers at one moment, one sealed forecast, later moments that never touch it."""
from concurrent.futures import ThreadPoolExecutor
import copy
from datetime import timedelta
import hashlib
from itertools import combinations
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
import pytest

import v68_agents as A
import v68_config as C
import v68_engines as E
import v68_math as M
import v68_select as S
from v64_model import goal_grid
from v68_view import View
from v68_world import DAY, LOCK, MIDNIGHT, REPO, decided, feed, prices, reseal, ticking, world68


def prints(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(root).rglob("*")) if p.is_file() and "v68" not in p.relative_to(root).parts}


# ------------------------------------------------------------------ the forecast

def test_the_day_has_one_forecast_with_exactly_five_different_lines(tmp_path):
    rows, rec = decided(tmp_path)
    s = C.settings(tmp_path)
    assert S.valid(rec, s) and rec["official"] is False and rec["testing"] is True and rec["track"] == "midnight"
    assert len(rec["lines"]) == 5 == len({tuple(x) for x in rec["lines"]})
    assert len({t for f in rec["fixtures"] for t in (f["home_team_id"], f["away_team_id"])}) == 4 and len(rec["fixtures"]) == 2
    assert MIDNIGHT <= C.utc(rec["cutoff"]) <= C.utc(rec["issued"]) < C.utc(rec["first_kickoff"])
    assert rec["selection"]["pairs_compared"] == len(rows)*(len(rows) - 1)//2 and rec["selection"]["open_senior_matches"] == len(rows)
    assert len(rec["selection"]["alternatives"]) >= 5 and all(x["why_not"] and x["coverage"] <= rec["selection"]["alternatives"][0]["coverage"] + 1e-9 for x in rec["selection"]["alternatives"])
    assert 0 < rec["coverage"] < .5 and rec["coverage"] + rec["miss"] == pytest.approx(1)
    assert A.again(rec) == []
    text = json.dumps(rec).casefold()
    assert "guaranteed" not in text and "100% sure" not in text


def test_the_pair_is_the_best_of_all_worked_out_again_by_brute_force(tmp_path):
    rows, rec = decided(tmp_path)
    s, base = C.settings(tmp_path), tmp_path/"v68/engines"/DAY
    answers = {k: C.read(base/f"midnight-{k}.json")["answers"] for k in C.ENGINES}
    best = (0, None)
    for a, b in combinations([r["fixture_id"] for r in rows], 2):
        qa, qb = (sum(s["weights"][k]*np.array(answers[k][x]["grid"])/np.sum(answers[k][x]["grid"]) for k in C.ENGINES)[:10, :10] for x in (a, b))
        five = float(np.sort(np.multiply.outer(qa, qb).ravel())[-5:].sum())
        best = max(best, (five, (a, b)))
    assert sorted(f["fixture_id"] for f in rec["fixtures"]) == sorted(best[1]) and rec["line_rule"]["five_likeliest_coverage"] == pytest.approx(best[0], abs=1e-6)


def test_every_engine_is_sealed_before_it_is_combined(tmp_path):
    _, rec = decided(tmp_path)
    for k in C.ENGINES:
        own = C.read(tmp_path/"v68/engines"/DAY/f"midnight-{k}.json")
        assert C.intact(own) and own["sha256"] == rec["engines"][k]["sealed"] and own["cutoff"] == rec["cutoff"] and own["saw_other_engines"] is False
        assert C.utc(own["made"]) <= C.utc(rec["issued"])
        assert not {"V65", "V66", "V67", "V68"} - {k} & set(json.dumps(own.get("about")))


def test_a_second_writer_changes_nothing(tmp_path):
    decided(tmp_path)
    path = tmp_path/"v68/decisions"/f"{DAY}.json"
    before = path.read_bytes()
    assert S.decide(tmp_path, DAY, "late", ticking(LOCK + timedelta(minutes=5)), C.settings(tmp_path))[0] == "decided"
    assert path.read_bytes() == before
    rec = C.read(path)
    with ThreadPoolExecutor(6) as pool:
        won = list(pool.map(lambda n: C.write(tmp_path/"v68/decisions/2026-12-30.json", {**rec, "n": n}, once=True), range(6)))
    assert sum(won) == 1


def test_a_damaged_forecast_is_never_replaced_or_shown(tmp_path):
    _, rec = decided(tmp_path)
    path = tmp_path/"v68/decisions"/f"{DAY}.json"
    path.write_text(json.dumps({**rec, "lines": rec["lines"][::-1]}))
    with pytest.raises(ValueError, match="changed after it was saved"):
        S.decision(tmp_path, DAY)
    with pytest.raises(ValueError):
        S.decide(tmp_path, DAY, "late", ticking(LOCK), C.settings(tmp_path))
    assert C.read(path)["lines"] == rec["lines"][::-1]


@pytest.mark.parametrize("change", ["lines", "ten", "coverage", "official", "grid", "same team", "issued late", "price from the future", "engine from another moment", "expired"])
def test_a_forecast_that_does_not_hold_together_is_refused(tmp_path, change):
    _, rec = decided(tmp_path)
    x, s = copy.deepcopy(rec), C.settings(tmp_path)
    if change == "lines":
        x["lines"][4] = x["lines"][0]
    elif change == "ten":
        x["lines"] += [["4-4", "4-4"]]*5
    elif change == "coverage":
        x["coverage"] += .01
    elif change == "official":
        x["official"] = True
    elif change == "grid":
        x["matches"][0]["grid"][0][0] += .05
    elif change == "same team":
        x["fixtures"][1]["home_team_id"] = x["fixtures"][0]["home_team_id"]
    elif change == "issued late":
        x["issued"] = x["first_kickoff"]
    elif change == "price from the future":
        x["matches"][0]["newest_receipt"] = x["first_kickoff"]
    elif change == "engine from another moment":
        x["engines"]["V65"]["cutoff"] = x["issued"]
    else:
        x["matches"][0]["expires"] = x["cutoff"]
    assert S.valid(rec, s) and not S.valid(reseal(x), s)


# ------------------------------------------------------------------ an engine that is not there

@pytest.mark.parametrize("gone", ["V65", "V66"])
def test_one_engine_down_is_said_and_never_counted_as_agreement(tmp_path, monkeypatch, gone):
    monkeypatch.setitem(E.RUN, gone, lambda *a: 1/0)
    _, rec = decided(tmp_path)
    c = rec["consensus"]
    assert rec["engines"][gone]["state"] == "unavailable" and "ZeroDivisionError" in rec["engines"][gone]["why"]
    assert gone in c["not_answered"] and c["same_pair"]["count"] <= 2 and c["shared_lines"]["all_three"] == 0 and gone not in c["same_pair"]["engines"]
    assert c["classification"]["level"] == "insufficient"
    left = {k: w for k, w in C.settings(tmp_path)["weights"].items() if k != gone}
    for m in rec["matches"]:
        assert m["engines"][gone] is None and gone not in {k for k, w in m["shares"].items() if w}
        assert m["shares"]["V67"] == pytest.approx(left["V67"]/sum(left.values()), abs=1e-6)


def test_without_v67_there_is_no_pick_and_none_is_made_up(tmp_path, monkeypatch):
    world68(tmp_path)
    monkeypatch.setitem(E.RUN, "V67", lambda *a: 1/0)
    monkeypatch.setattr(C, "FIRST_DAY", DAY)
    state, why = S.decide(tmp_path, DAY, "midnight", ticking(LOCK), C.settings(tmp_path))
    assert state == "not yet" and "no pair" in why and S.decision(tmp_path, DAY) is None
    w = A.Work(tmp_path, lambda: MIDNIGHT + S.UNTIL + timedelta(minutes=1), {})
    assert A.day_state(w, DAY)[0] == "no qualified pick"
    note = C.read(tmp_path/"v68/skips"/f"{DAY}.json")
    assert C.intact(note) and note["state"] == "no qualified pick" and len(note["why"]) == 2 and "lines" not in note
    assert A.day_state(w, DAY)[0] == "no qualified pick" and S.decision(tmp_path, DAY) is None


def test_old_prices_give_no_forecast(tmp_path):
    rows = world68(tmp_path, priced=lambda r: [])
    for r in rows:
        prices(tmp_path, r, MIDNIGHT - timedelta(hours=30), updated=MIDNIGHT - timedelta(hours=31))
    assert S.decide(tmp_path, DAY, "midnight", ticking(LOCK), C.settings(tmp_path))[0] == "not yet"


def test_an_answer_changed_on_the_disk_is_not_combined(tmp_path, monkeypatch):
    world68(tmp_path)
    real = C.write

    def damaged(path, x, once=False):
        if str(path).endswith("midnight-V65.json"):
            x = {**x, "answers": {**x["answers"], "100": {**x["answers"]["100"], "grid": [[1/121]*11]*11}}}
        return real(path, x, once)
    monkeypatch.setattr(C, "write", damaged)
    assert S.decide(tmp_path, DAY, "midnight", ticking(LOCK), C.settings(tmp_path))[0] == "decided"
    rec = S.decision(tmp_path, DAY)
    assert rec["engines"]["V65"]["state"] == "unavailable" and "failed the check" in rec["engines"]["V65"]["why"]


@pytest.mark.parametrize("bad", ["nan", "negative", "small"])
def test_a_grid_that_is_no_distribution_costs_only_its_own_match(tmp_path, monkeypatch, bad):
    def broken(m, day, matches):
        def one(f):
            q = np.full((11, 11), 1/121)
            if str(f["id"]) == "100":
                q[0, 0] = {"nan": np.nan, "negative": -.1}.get(bad, 1/121)
                q = q[:10] if bad == "small" else q
            return {"grid": q.tolist(), "bookmakers": []}, None
        return E._each(matches, one), {}
    monkeypatch.setitem(E.RUN, "V66", broken)
    world68(tmp_path)
    *_, recs, _ = S.ask_all(tmp_path, DAY, ticking(LOCK))
    assert "100" in recs["V66"]["refused"] and len(recs["V66"]["answers"]) == 7 and len(recs["V65"]["answers"]) == 8


# ------------------------------------------------------------------ when

@pytest.mark.parametrize("day, utc", [("2027-01-01", "2026-12-31T13:00:00+00:00"), ("2027-04-04", "2027-04-03T13:00:00+00:00"), ("2027-04-05", "2027-04-04T14:00:00+00:00"), ("2026-10-04", "2026-10-03T14:00:00+00:00"), ("2026-10-05", "2026-10-04T13:00:00+00:00")])
def test_midnight_is_sydneys_on_both_sides_of_daylight_saving(day, utc):
    assert C.midnight(day) == C.utc(utc) and C.sydney_day(C.utc(utc)) == day and C.sydney_day(C.utc(utc) - timedelta(seconds=1)) != day


def test_a_kickoff_just_after_midnight_is_locked_an_hour_before(tmp_path):
    first = MIDNIGHT + timedelta(minutes=30)
    rows = world68(tmp_path, at=first - timedelta(minutes=61), hours=.5)
    s, early = C.settings(tmp_path), first - timedelta(minutes=60)
    assert S.opens(tmp_path, DAY, early) == (early, MIDNIGHT) and S.due(tmp_path, DAY, early - timedelta(minutes=1)) == (None, early)
    assert S.due(tmp_path, DAY, early)[0] == "early"
    state, why = S.decide(tmp_path, DAY, "early", ticking(early), s)
    rec = S.decision(tmp_path, DAY)
    if state == "decided":
        assert rec["route"] == "early" and C.utc(rec["issued"]) < MIDNIGHT and min(C.utc(f["kickoff_utc"]) for f in rec["fixtures"]) < MIDNIGHT + timedelta(hours=1)
    else:
        assert "after 1 am" in why and S.due(tmp_path, DAY, early + timedelta(minutes=5)) == (None, MIDNIGHT)
    assert rows


def test_a_day_without_a_pair_is_tried_again_and_then_closed(tmp_path):
    world68(tmp_path, count=1)
    s, at = C.settings(tmp_path), LOCK
    assert S.due(tmp_path, DAY, at)[0] == "midnight" and S.decide(tmp_path, DAY, "midnight", ticking(at), s)[0] == "not yet"
    assert S.due(tmp_path, DAY, at + timedelta(minutes=5))[0] is None and S.due(tmp_path, DAY, at + timedelta(minutes=11))[0] == "late"
    assert S.due(tmp_path, DAY, MIDNIGHT + S.UNTIL)[0] == "over"


def test_nothing_is_locked_inside_the_last_twenty_minutes(tmp_path):
    first = MIDNIGHT + timedelta(minutes=30)
    world68(tmp_path, at=first - timedelta(minutes=20), hours=.5, count=2)
    assert S.decide(tmp_path, DAY, "midnight", ticking(first - timedelta(minutes=19)), C.settings(tmp_path))[0] == "not yet"


# ------------------------------------------------------------------ the later moments

def later(root, rows, rec, minutes, late=0):
    first = C.utc(rec["first_kickoff"])
    at = first - timedelta(minutes=minutes) + timedelta(minutes=late)
    feed(root, rows, at - timedelta(minutes=3))
    for r in rows:
        prices(root, r, at - timedelta(minutes=2))
    return at


def test_a_later_moment_is_its_own_record_and_leaves_the_forecast_alone(tmp_path):
    rows, rec = decided(tmp_path)
    before = (tmp_path/"v68/decisions"/f"{DAY}.json").read_bytes()
    at = later(tmp_path, rows, rec, 60)
    assert S.stage(tmp_path, DAY, "T-60", ticking(at), C.settings(tmp_path)) == "forecast"
    x = C.read(S.stage_path(tmp_path, DAY, "T-60"))
    assert S.valid(x) and A.again(x) == [] and x["track"] == "T-60" and x["decision"] == rec["sha256"] and x["sha256"] != rec["sha256"] and C.utc(x["cutoff"]) >= at
    assert [f["fixture_id"] for f in x["fixtures"]] == [f["fixture_id"] for f in rec["fixtures"]] and 0 <= x["kept_lines"] <= 5
    assert S.stage(tmp_path, DAY, "T-60", ticking(at), C.settings(tmp_path)) == "saved"
    assert (tmp_path/"v68/decisions"/f"{DAY}.json").read_bytes() == before


def test_a_missed_moment_is_written_down_and_never_made_up(tmp_path):
    rows, rec = decided(tmp_path)
    at = later(tmp_path, rows, rec, 90, late=30)
    A.stages(A.Work(tmp_path, ticking(at), {}), DAY, rec)
    x = C.read(S.stage_path(tmp_path, DAY, "T-90"))
    assert x["status"] == "missed" and "lines" not in x and C.intact(x)
    assert S.stage(tmp_path, DAY, "T-90", ticking(at), C.settings(tmp_path)) == "saved"
    first = C.utc(rec["first_kickoff"])
    assert S.stage(tmp_path, DAY, "T-25", ticking(first), C.settings(tmp_path)) == "missed" and not S.stage_path(tmp_path, DAY, "T-25").exists()


def test_a_moment_before_the_lock_is_unavailable_not_missed(tmp_path):
    rows = world68(tmp_path, hours=1.2)
    assert S.decide(tmp_path, DAY, "midnight", ticking(LOCK), C.settings(tmp_path))[0] == "decided" and rows
    rec = S.decision(tmp_path, DAY)
    A.stages(A.Work(tmp_path, ticking(LOCK + timedelta(minutes=2)), {}), DAY, rec)
    got = {k: (C.read(S.stage_path(tmp_path, DAY, k)) or {}).get("status") for k in C.STAGES}
    assert got["T-120"] == "unavailable" and got["T-25"] is None


# ------------------------------------------------------------------ apart from every other engine

def test_a_whole_day_writes_nothing_outside_its_own_folder(tmp_path):
    world68(tmp_path)
    before, s = prints(tmp_path), C.settings(tmp_path)
    S.outlooks(tmp_path, [DAY], ticking(MIDNIGHT - timedelta(seconds=30)), s)
    S.decide(tmp_path, DAY, "midnight", ticking(LOCK), s)
    assert S.decision(tmp_path, DAY) and prints(tmp_path) == before
    with pytest.raises(PermissionError):
        C.write(tmp_path/"v65"/"weights.json", {})


def test_the_engines_never_see_v68(tmp_path):
    world68(tmp_path)
    C.write(tmp_path/"v68/decisions"/f"{DAY}.json", {"force": 1})
    with View(tmp_path) as view:
        assert not (view.root/"v68").exists() and (view.root/"v65/weights.json").exists() and (view.root/"v47_pro_five/odds").is_dir()
        home = view.root
        assert not (home/"v67/bookmakers").exists()
    assert not home.exists() and (tmp_path/"v65/weights.json").exists() and len(list((tmp_path/"v47_pro_five/odds").iterdir())) == 8


def test_no_other_engine_reads_v68():
    # claude_first reads Claude's sealed answers for the minute of the lock, and claude_costs V68's account of the day for the one limit
    # of both. The agents' loop fetches the folder of those answers and no other one. None of the three hands on a forecast (test_claude_first).
    allowed = {"matchday_site.py", "website_data_sync.py", "claude_first.py", "claude_costs.py", "zz_agent_watch.py"}
    assert (REPO/"zz_agent_watch.py").read_text(encoding="utf-8").count("data/v68") == 1 and '"data/v68/helper"' in (REPO/"zz_agent_watch.py").read_text(encoding="utf-8")
    guilty = [p.name for p in REPO.glob("*.py") if not p.name.startswith(("v68_", "v69_", "v70_")) and p.name not in allowed and ("import v68" in (t := p.read_text(encoding="utf-8")) or "data/v68" in t or '"v68"' in t)]
    assert guilty == []


def test_v66_and_v67_answers_are_exactly_their_own(tmp_path):
    """The number V68 combines is the number the engine's own code gives at the same moment."""
    import v67_config as C67
    import v67_football as F
    import v67_select as S67
    rows, rec = decided(tmp_path)
    at = C.utc(rec["cutoff"])
    s67, found = C67.settings(tmp_path), {str(f["id"]): f for f in S67.slate(tmp_path, at)[0].values()}
    foot = F.Football(tmp_path, at, s67["football"])
    mine = C.read(tmp_path/"v68/engines"/DAY/"midnight-V67.json")["answers"]
    for r in rows:
        row, why = S67.both(tmp_path, found[r["fixture_id"]], foot, s67, at=at, until=at)
        assert why is None and np.abs(np.array(mine[r["fixture_id"]]["grid"]) - row["_grid"]).max() < 1e-7


def test_the_switch_and_the_variable_stop_it(tmp_path):
    world68(tmp_path)
    assert C.mode(tmp_path, {}) == "shadow" and C.mode(tmp_path, {"V68_ENGINE": "off"}) == "off" and C.mode(tmp_path, {"V68_ENGINE": "live"}) == "off"
    (tmp_path/"v68/switch.json").write_text("{")
    assert C.mode(tmp_path, {}) == "off"
    shutil.copy(REPO/"data/v68/weights.json", tmp_path/"v68/weights.json")
    x = json.loads((tmp_path/"v68/weights.json").read_text())
    (tmp_path/"v68/weights.json").write_text(json.dumps({**x, "weights": {"V65": 1., "V66": 0., "V67": 0.}}))
    with pytest.raises(ValueError):
        C.settings(tmp_path)


def test_no_v68_module_changes_an_official_file():
    text = "\n".join(p.read_text(encoding="utf-8") for p in REPO.glob("v68_*.py"))
    for word in ("write_text(", "json.dump(", "to_csv(", "shutil.copy", "os.remove"):
        assert word not in text, word
    out = subprocess.run([sys.executable, "-c", "import v68_worker, sys; print('streamlit' in sys.modules)"], capture_output=True, text=True, cwd=REPO, env={**os.environ, "PYTHONPATH": str(REPO)})
    assert out.returncode == 0 and out.stdout.strip() == "False", out.stderr[-500:]


def test_the_exact_pool_of_pairs_needs_no_shortlist():
    rng = np.random.default_rng(3)
    grids = [goal_grid(*rng.uniform(.4, 2.4, 2), {"size": 40., "rho": -.03}) for _ in range(20)]
    found, compared = M.best_pairs(grids, [(str(2*i), str(2*i + 1)) for i in range(20)])
    assert compared == 190
    brute = max((float(np.sort(np.multiply.outer(grids[i][:10, :10], grids[j][:10, :10]).ravel())[-5:].sum()), i, j) for i, j in combinations(range(20), 2) if M.write(grids[i], grids[j]))
    assert found[0][1] == pytest.approx(brute[0]) and set(found[0][2:]) == set(brute[1:])
