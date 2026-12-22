"""V59: miss diagnosis, forward tests without future information, the waiting trial, the checks."""
from datetime import datetime, timedelta, timezone
import json

import numpy as np
import pytest

import v59_research as E
import zz_agent_diagnosis as X
import zz_agents as Z
from test_zz_agent_v57 import D, DAY, KO, NOW, PATH, base, context, decision, lineups, pool, quotes, save, write  # noqa: F401
from zz_agent_tools import read

START = datetime(2026, 11, 20, 12, tzinfo=timezone.utc)
FLAT = E.norm(np.fromfunction(lambda h, a: np.exp(-.9*h - .9*a), (11, 11)))


def match(i, day, ko, score=(1, 0), grid=None, teams=None, big=False):
    return {"fixture_id": str(i), "day": day, "ko": ko, "actual": score, "teams": teams or (f"h{i}", f"a{i}"), "big": big,
            "n_books": 6, "grid": FLAT if grid is None else grid, "g25": None, "comps": {}, "gk": None,
            "late": {"has_players": False, "has_lineups": False}}


def test_a_day_learns_only_from_finished_earlier_matches():
    rows = [match(1, "2026-11-20", START), match(2, "2026-11-21", START + timedelta(hours=26)),
            match(3, "2026-11-20", START + timedelta(hours=11))]
    start = START + timedelta(hours=12)                 # match 3 is of an earlier day, but still being played
    assert [r["fixture_id"] for r in E.earlier(rows, "2026-11-21", start)] == ["1"]


def test_a_later_result_cannot_change_an_earlier_setting(monkeypatch):
    monkeypatch.setattr(E, "MIN_TRAIN", 20)
    rng, rows, starts = np.random.default_rng(1), [], {}
    for d in range(8):
        day = (START + timedelta(days=d)).date().isoformat()
        starts[day] = START + timedelta(days=d)
        for i in range(250):
            rows.append(match(d*1000+i, day, starts[day] + timedelta(hours=2), (int(rng.poisson(1.6)), int(rng.poisson(1.0)))))
    _, before, chosen = E.walk(rows, starts, "Goal-level calibration")
    last = max(starts)
    changed = [dict(r, actual=(9, 9)) if r["day"] == last else r for r in rows]
    _, after, again = E.walk(changed, starts, "Goal-level calibration")
    assert chosen == again and before[last] != after[last]
    assert all(before[d] == after[d] for d in before if d != last)
    assert any(s != (0, 0) for s in chosen.values())    # the test can find a real, planted fault
    assert E.day_range(before)["low"] > 0


def test_every_first_setting_leaves_the_grid_alone():
    r = {**match(1, "2026-11-20", START), "g25": FLAT, "g60": FLAT, "g360": FLAT, "gk": (1, 0),
         "comps": {k: FLAT for k in ("history", "form", "elo", "xg_provider")},
         "late": {k: .3 for k in ("patt_h", "patt_a", "pdef_h", "pdef_a", "chg_h", "chg_a")}}
    for name, (_, settings, change, key) in E.IDEAS.items():
        assert np.allclose(change(r, settings[0]), r[key]), name
        assert abs(change(r, settings[-1]).sum() - 1) < 1e-9, name


def test_pairs_need_four_teams_and_close_kickoffs_and_hold_five_lines():
    rows = [match(1, "d", START), match(2, "d", START + timedelta(minutes=20)), match(3, "d", START + timedelta(minutes=41)),
            match(4, "d", START, teams=("h1", "x"))]
    found = E.pairs(rows, {r["fixture_id"]: r["grid"] for r in rows})
    ids = {tuple(sorted(r["fixture_id"] for r in p["legs"])) for p in found}
    assert ids == {("1", "2"), ("2", "4")}
    assert all(len(set(p["lines"])) == 5 and 0 < p["mass"] < 1 for p in found)


def test_waiting_takes_the_first_strong_window_or_the_last_fair_one():
    p = lambda at, mass: {"at": START + timedelta(hours=at), "mass": mass}  # noqa: E731
    found = [p(1, .055), p(2, .04), p(3, .11), p(4, .06)]
    assert E.first_over(found, .05)["mass"] == .055 and E.wait_for(found, .10)["mass"] == .11
    assert E.wait_for(found, .20)["mass"] == .06 and E.wait_for([p(1, .04)], .05) is None


@pytest.mark.parametrize("scores, reason", [(("5-5", "6-6"), "both_scores_not_on_the_lines"),
                                            (("5-5", "0-0"), "first_score_not_on_the_lines"),
                                            (("0-0", "5-5"), "second_score_not_on_the_lines"),
                                            (("0-0", "0-0"), None)])
def test_reasons_and_ranks_come_from_the_frozen_grids(scores, reason):
    lines = [["0-0", "0-0"], ["1-0", "0-0"], ["0-0", "1-0"], ["0-1", "0-0"], ["0-0", "0-1"]]
    got = X.explain([FLAT.tolist()]*2, lines, scores)
    assert got["reason"] == reason and got["ranks"][0] == (1 if scores[0] == "0-0" else got["ranks"][0])
    assert (got["joint_rank"] == 1) == (reason is None)
    assert X.explain(None, lines, scores)["reason"] == reason
    assert X.explain(None, lines, ("1-0", "1-0"))["reason"] == "both_scores_on_the_lines_but_not_together"


def test_waiting_trial_holds_out_for_a_stronger_later_pair(pool, monkeypatch):
    now = KO - 25*D.MINUTE
    top = [["0-0", .2], ["1-0", .15], ["0-1", .15], ["1-1", .1], ["2-0", .1]]
    later = [{"day": DAY, "core": True, "kickoff_utc": (KO + timedelta(hours=2)).isoformat(), "top": top,
              "home_team": f"L{i}", "away_team": f"M{i}"} for i in (1, 2)]
    preview = pool / "v47_pro_five/v52/games_preview.json"
    path = base.shadow_folder(pool, "wait_shadow") / "decisions" / (DAY + ".json")
    monkeypatch.setitem(base.SHADOWS["wait_shadow"], "wait_for", .99)       # this pair is never strong enough
    write(preview, {"games": later})
    out = base.select(context(pool, now), shadow="wait_shadow")["metrics"]["slates"][0]
    assert out["status"] == "waiting" and "later pair" in out["reason"] and not path.exists()
    write(preview, {"games": []})                                             # nothing later: the last window
    base.select(context(pool, now), shadow="wait_shadow")
    rec, registration = read(path), read(path.parents[1] / "registration.json")
    assert rec["version"] == "v59-world-wait-1" and base.validate(pool, rec, DAY, registration, now, shadow="wait_shadow")
    assert not base.validate(pool, rec, DAY, registration, now, shadow="world_shadow")
    assert not decision(pool)                                                 # never the official pick


def test_slow_decision_window_is_reported(pool):
    c = context(pool, KO + D.MINUTE, "zz-update")
    log = c.o.base / "runs" / "2026-12-20.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    def ran(*minutes):
        log.write_text("".join(json.dumps({"task": "five_select", "outcome": "done", "at": (KO - m*D.MINUTE).isoformat()}) + "\n"
                               for m in minutes))
    ran(50, 36, 22)
    [row] = X.window_gaps(c)
    assert row["longest_gap"] == 14 and row["checks"] == 2 and c.found[0]["code"] == "slow_window"
    c.found.clear()
    ran(44, 39, 34, 29, 24)
    assert X.window_gaps(c)[0]["longest_gap"] == 5 and not c.found


def test_audit_grades_replayed_doubles_again(tmp_path):
    lines = [["1-0", "1-0"], ["1-0", "0-0"], ["0-0", "1-0"], ["2-0", "1-0"], ["1-0", "2-0"]]
    for fid, goals in (("1", (1, 0)), ("2", (0, 0)), ("3", (4, 4))):
        write(tmp_path / f"v47_pro_five/results/{fid}.json", {
            "provider": "API-Football", "fixture_id": fid, "home_goals": goals[0], "away_goals": goals[1], "status": "FT",
            "score_basis": "regulation", "home_team_id": "10", "away_team_id": "11",
            "kickoff_utc": (START - timedelta(hours=2)).isoformat(), "verified_at_utc": START.isoformat()})
    pick = {"day": "2026-11-20", "lines": lines, "mass": .1}
    policies = [{"name": "A", "picks": [{**pick, "fixtures": ["1", "2"], "hit": True}, {**pick, "fixtures": ["1", "3"], "hit": True}]}]
    write(tmp_path / "zz_agents" / X.REPORT, {"made_at": "x", "policies": policies})
    o = Z.Orchestrator(tmp_path, now=NOW, env={})
    c = Z.Context(o, "zz-audit", {"kind": "ideas_check", "from": "zz-scores", "payload": {"made_at": "x"}})
    out = X.ideas_check(c)["metrics"]
    assert out["counted"] == {"A": [1, 2]} and out["wrong"] == 1 and c.found[0]["level"] == "fail"


def test_live_code_never_imports_the_experiments():
    from pathlib import Path
    root = Path(E.__file__).parent
    for name in ("v47_pro_five", "v51_full_evidence", "v52_live", "v56_double", "v57_big_five", "v56_official", "v54_prices"):
        text = (root / (name + ".py")).read_text(encoding="utf-8")
        assert "v59_research" not in text and "v59_run" not in text, name


def test_the_agents_page_has_no_empty_panels_before_the_first_reports():
    """An empty report used to reach the page as {} and stopped the whole Agents screen."""
    assert Z.misses_view({}) is None and Z.tests_view({}) is None
    row = {"day": DAY, "reason": "both_scores_not_on_the_lines"}
    assert Z.misses_view({"settled": 1, "rows": [row]})["rows"][0]["words"] == "Neither real score was on any line"
    assert Z.tests_view({"games": 1, "policies": [{"name": "A", "picks": [1]}]})["policies"] == [{"name": "A"}]
