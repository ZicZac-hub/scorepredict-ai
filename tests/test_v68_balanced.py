"""V68 issues the balanced five, keeps rule B and rule H beside it, and its protocol was written again for that."""
import json

import numpy as np
import pytest

import v68_agents as A
import v68_config as C
import v68_math as M
import v68_results as R
import v68_select as S
import v67_world
import v68_site as W
from test_v68_results import LATER, grade, play
from v64_model import goal_grid
from v68_world import DAY, REPO, decided, reseal

LIVE = REPO/"data"/"v68"


@pytest.fixture
def close_teams(monkeypatch):
    """The made-up world with matches that are not lost before they begin, so the rule finds a cheap five."""
    monkeypatch.setattr(v67_world, "true_rates", lambda home, away: (1.8 + .02*(home % 7), .6 + .02*(away % 5)))


def rows(lines):
    return [(0., M.cell(a), M.cell(b)) for a, b in lines]


def odd(x, strategy="J"):
    """The world's decision with two one-sided matches in it, worked out again by V68's own code."""
    g = [goal_grid(1.7, .7, {"size": 40., "rho": -.03}), goal_grid(1.5, .8, {"size": 40., "rho": -.03})]
    keep = .925 if strategy == "J" else .95
    base, new = M.write(*g, "A"), M.write(*g, strategy, keep=keep, floor=C.LEAST)
    matches = [{**m, "grid": np.asarray(q).tolist(), "engines": {k: np.asarray(q).tolist() for k in m["engines"]}} for m, q in zip(x["matches"], g)]
    total = round(sum(r[0] for r in new), 9)
    rule = {**x["line_rule"], "strategy": strategy, "keep": keep, "step": M.balanced(*g, keep, C.LEAST)[1], "five_likeliest": M.D.text(base), "five_likeliest_coverage": round(sum(r[0] for r in base), 9)}
    return reseal(x, matches=matches, lines=M.D.text(new), coverage=total, miss=round(1 - total, 9), line_rule=rule)


# ------------------------------------------------------------------ the sealed setting

def test_the_live_setting_and_the_protocol_are_the_second_ones_and_name_each_other():
    s, p = C.settings(REPO/"data"), C.read(LIVE/"protocol.json")
    assert s["version"] == "v68-weights-2" and s["lines"]["strategy"] == "J" and s["lines"]["keep"] == .925 and s["lines"]["beside"] == ["B", "H"] and s["lines"]["keep_of_the_others"] == .95
    assert C.intact(p) and p["version"] == "v68-protocol-2" and p["weights_sha256"] == s["sha256"] and s["protocol"] == p["version"]
    assert p["starts_with_day"] >= C.FIRST_DAY and "92.5%" in json.dumps(p["the_five_lines"]) and p["official_until_then"] == "V65"


def test_the_first_protocol_and_setting_are_kept_with_their_seals():
    old, first = C.read(LIVE/"protocols"/"v68-protocol-1.json"), C.read(LIVE/"protocols"/"v68-weights-1.json")
    assert C.intact(old) and C.intact(first) and old["weights_sha256"] == first["sha256"] and first["lines"] == {"alternative": "H", "keep": .95, "strategy": "B"}
    new = C.read(LIVE/"protocol.json")
    assert new["replaces"]["sha256"] == old["sha256"] and new["needed"] == old["needed"] and new["primary"] == old["primary"]
    assert {k: C.settings(REPO/"data")[k] for k in ("weights", "matches", "training_cutoff")} == {k: first[k] for k in ("weights", "matches", "training_cutoff")}


# ------------------------------------------------------------------ the decision

def test_the_decision_issues_the_rule_and_keeps_both_older_ones_beside_it(tmp_path, close_teams):
    _, rec = decided(tmp_path)
    grids = [m["grid"] for m in rec["matches"]]
    five, step = M.balanced(*grids, .925, C.LEAST)
    assert rec["lines"] == M.D.text(five) and rec["line_rule"]["strategy"] == "J" and rec["line_rule"]["step"] == step
    assert step == "both teams" and not M.one_sided(rows(rec["lines"])) and M.one_sided(rows(rec["line_rule"]["five_likeliest"])) and rec["beside"]["B"]["different"]
    for k in ("B", "H"):
        own = M.write(*grids, k, keep=.95, floor=C.LEAST)
        assert rec["beside"][k]["lines"] == M.D.text(own) and rec["beside"][k]["coverage"] == pytest.approx(sum(r[0] for r in own), abs=1e-8) and rec["beside"][k]["is_the_pick"] is False
    assert rec["alternative_five"]["lines"] == rec["beside"]["H"]["lines"]
    assert S.valid(rec, C.settings(tmp_path)) and A.again(rec) == []
    kept = C.read(C.path_of(tmp_path, "comparisons", DAY, "lines"))["strategies"]
    assert kept["J"]["lines"] == rec["lines"] and kept["B"]["lines"] == rec["beside"]["B"]["lines"]


def test_two_uneven_matches_keep_rule_b_and_say_so(tmp_path):
    _, rec = decided(tmp_path)
    assert rec["line_rule"]["step"] == "rule B" and rec["lines"] == rec["beside"]["B"]["lines"] and A.again(rec) == []


def test_a_decision_of_the_first_setting_still_passes(tmp_path):
    _, rec = decided(tmp_path)
    x = odd(rec, "B")
    assert A.again(reseal(x, line_rule={k: v for k, v in x["line_rule"].items() if k != "step"})) == []


# ------------------------------------------------------------------ the separate check

def test_the_auditor_finds_the_same_five_without_the_modules_mathematics(tmp_path):
    _, rec = decided(tmp_path)
    x = odd(rec)
    assert x["line_rule"]["step"] == "both teams" and x["lines"] != x["line_rule"]["five_likeliest"]
    assert A.again(x) == []


@pytest.mark.parametrize("fault, what", [("likeliest", "one team"), ("worse", "likelier five"), ("step", "step")])
def test_the_auditor_refuses_lines_that_break_the_rule(tmp_path, fault, what):
    _, rec = decided(tmp_path)
    x = odd(rec)
    grids, rule = [m["grid"] for m in x["matches"]], x["line_rule"]
    if fault == "likeliest":
        lines = rule["five_likeliest"]
    elif fault == "worse":
        order = M.ranked(*grids, 40)
        kept = [r for r in rows(x["lines"])[:4]]
        lines = M.D.text([*kept, next(r for r in order[::-1] if not M.one_sided([*kept, r]))])
    else:
        lines, rule = x["lines"], {**rule, "step": "rule B"}
    chance = {tuple(l): float(M.coverage(*grids, [l])) for l in lines}
    lines = sorted(lines, key=lambda l: -chance[tuple(l)])
    total = round(sum(chance.values()), 9)
    found = A.again(reseal(x, lines=lines, coverage=total, miss=round(1 - total, 9), line_rule=rule))
    assert any(what in f for f in found), found


# ------------------------------------------------------------------ the record

@pytest.mark.parametrize("won", ["J", "B", "H"])
def test_each_rule_has_its_own_wins_and_losses(tmp_path, close_teams, won):
    games, rec = decided(tmp_path)
    five = {"J": rec["lines"], "B": rec["beside"]["B"]["lines"], "H": rec["beside"]["H"]["lines"]}
    score = next((x for x in five[won] if all(x not in five[k] for k in five if k != won)), five[won][0])
    play(tmp_path, games, rec, score)
    g = grade(tmp_path)
    assert {k: g["beside_won"][k] for k in ("B", "H")} == {k: score in five[k] for k in ("B", "H")}
    b = R.board(tmp_path, LATER, C.settings(tmp_path), R.Scores(tmp_path, LATER))
    for k in ("B", "H"):
        hit = score in five[k]
        assert b["beside"][k] == {"pairs": 1, "hits": int(hit), "gained": int(hit and g["state"] != "won"), "lost": int(g["state"] == "won" and not hit), "expected": round(rec["beside"][k]["coverage"], 6)}
    assert b["main"]["settled"] == 1


# ------------------------------------------------------------------ the page

def test_the_page_names_the_rule_and_shows_both_older_fives(tmp_path, close_teams):
    _, rec = decided(tmp_path)
    d = W.double(tmp_path, DAY, rec, {}, {})
    assert d["rule"]["step"] == rec["line_rule"]["step"] and [x["name"] for x in d["beside"]] == ["B", "H", "6 to 10"] and all(len(x["lines"]) == 5 for x in d["beside"])
    old = {k: v for k, v in rec.items() if k != "beside"}
    assert W.double(tmp_path, DAY, {**old, "line_rule": {k: v for k, v in rec["line_rule"].items() if k != "step"}}, {}, {})["beside"] == []          # a preview from before this version


def test_the_auditor_still_checks_the_first_settings_line_five(tmp_path):
    _, rec = decided(tmp_path)
    for what, n, line in (("line five gives up more", 4, ["7-7", "7-7"]), ("the first four lines differ", 0, ["4-4", "3-3"])):
        x = odd(rec, "B")
        x["lines"][n] = line
        assert any(what in f for f in A.again(reseal(x))), what
