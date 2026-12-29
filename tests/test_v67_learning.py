"""An idea is found in the records, tested in the order of time, put on trial on days nobody has seen, and never applied."""
import copy
import json
import subprocess
import sys

import numpy as np
import pytest

import v67_config as C
import v67_learning as L
import v67_math as X
import v67_select as S
from v67_world import NAMING, REPO, settings
import v64_model as M

SHAPE = {"size": 40., "rho": -.03}


def records(days=30, a_day=20, seed=1, error=0., first="2027-01-01", start=0):
    """Settled register rows. ``error``: how much more often draws really come than the grid in use says."""
    rng, out = np.random.default_rng(seed), []
    for d in range(start, start + days):
        for n in range(a_day):
            lh, la = rng.uniform(.8, 2.2, 2)
            q = X.grid(M.goal_grid(lh, la, SHAPE))
            real = q*np.exp(error*(X.H == X.A))
            cell = rng.choice(121, p=(real/real.sum()).ravel())
            out.append({"day": C.later(first, d), "id": f"{d}-{n}", "score": [int(cell//11), int(cell % 11)], "grids": (q, q, q), "quoted": X.EXACT, "q": q})
    return out


@pytest.fixture
def world(tmp_path):
    settings(tmp_path)
    return tmp_path, C.settings(tmp_path)


def test_it_sleeps_without_enough_matches(world):
    root, s = world
    assert L.run(root, NAMING, records(19, 20), s) == [] and not (root / "v67/candidates").exists()


def test_a_real_error_goes_on_trial_and_a_later_period_decides(world):
    root, s = world
    seen = records(60, 40, error=.45)
    got = {idea: (number, state) for number, idea, state in L.run(root, NAMING, seen, s)}
    number, state = got["tilt: draw"]
    rec = L.saved(root, number)
    assert state == "on trial" and .25 <= rec["value"] <= .3 and rec["frozen_after"] == C.later("2027-01-01", 59) and rec["applied"] is False
    assert L.run(root, NAMING, seen, s) == []                                                  # the same evidence again: nothing is repeated
    soon = [*seen, *records(20, 40, seed=2, error=.45, start=60)]
    assert not [x for x in L.run(root, NAMING, soon, s) if x[0] == number]                     # 800 matches, but only 20 days
    held = [*seen, *records(40, 60, seed=3, error=.45, start=60)]
    assert (number, "tilt: draw", "for review") in L.run(root, NAMING, held, s)
    test = L.saved(root, number)["tests"][-1]
    assert test["only_days_after"] == rec["frozen_after"] and test["gain"]["matches"] == 2400 and test["gain"]["low"] > 0 and L.saved(root, number)["applied"] is False


def test_an_idea_that_fails_on_later_days_is_rejected_with_its_numbers(world):
    root, s = world
    seen = records(60, 40, error=.45)
    number = next(n for n, idea, state in L.run(root, NAMING, seen, s) if idea == "tilt: draw")
    L.run(root, NAMING, [*seen, *records(40, 60, seed=5, error=-.3, start=60)], s)
    rec = L.saved(root, number)
    assert rec["state"] == "rejected" and "no gain on later days" in rec["why"] and len(rec["tests"]) == 2 and rec["tests"][0]["state"] == "on trial"


def test_a_rejected_idea_waits_for_new_evidence(world):
    root, s = world
    rows = records(25, 20, seed=9)
    first = L.run(root, NAMING, rows, s)
    rejected = [n for n, _, state in first if state == "rejected"]
    for n in rejected:
        assert L.saved(root, n)["why"] and L.saved(root, n)["tests"][0]["gain"]
    again = L.run(root, NAMING, [*rows, *records(5, 20, seed=10, start=25)], s)
    assert not {x[0] for x in again} & set(rejected)                                          # 100 more matches are not enough
    more = [*rows, *records(25, 20, seed=11, start=25)]
    for n, _, _ in L.run(root, NAMING, more, s):
        if n in rejected:
            assert len(L.saved(root, n)["tests"]) == 2                                        # both answers stay


def test_each_days_number_comes_from_earlier_days_only():
    rows = records(30, 20, error=.4)
    late = copy.deepcopy(rows)
    for r in late:
        if r["day"] >= C.later("2027-01-01", 20):
            r["score"] = [3, 0]
    a, b = (L.walk(L.Evidence(x), "tilt", "draw") for x in (rows, late))
    n = 20*(20 - L.TRAIN//20)
    assert n > 0 and np.array_equal(a[0][:n], b[0][:n]) and a[1][:n] == b[1][:n] and not np.array_equal(a[0][n:], b[0][n:])


def test_a_trial_ends_when_the_settings_change(world):
    root, s = world
    seen = records(60, 40, error=.45)
    number = next(n for n, idea, state in L.run(root, NAMING, seen, s) if idea == "tilt: draw")
    L.run(root, NAMING, seen, {**s, "weights": C.seal({**s["weights"], "bookmaker": .8})})
    assert L.saved(root, number)["state"] == "rejected" and "settings" in L.saved(root, number)["why"]


def test_nothing_reads_an_idea_but_the_board(world):
    """No forecast, naming, lock or track opens a candidate, and nothing sets ``applied``."""
    text = {p.name: p.read_text(encoding="utf-8") for p in REPO.glob("v67_*.py")}
    assert {n for n, t in text.items() if "v67_learning" in t} == {"v67_agents.py", "v67_results.py"} and not [n for n, t in text.items() if n != "v67_learning.py" and '"candidates"' in t.replace('"candidates": L.listed(root)', "") and "v67_site" not in n]
    assert '"applied": True' not in "".join(text.values())
    code = "import sys, v67_select, v67_tracks, v67_football, v67_market; print('v67_learning' in sys.modules)"
    assert subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO).stdout.strip() == "False"


def test_the_evidence_repeats_the_grid_in_use(tmp_path):
    """``Evidence.mixed`` is the same formula as ``v67_math.combine``."""
    f, m = X.grid(M.goal_grid(1.6, .9, SHAPE)), X.grid(M.goal_grid(1.2, 1.3, SHAPE))
    quoted = X.EXACT & (X.H + X.A <= 6)
    ev = L.Evidence([{"day": "2027-01-01", "id": "1", "score": [1, 0], "grids": (f, m, f), "quoted": quoted}])
    assert np.abs(ev.mixed(.9)[0] - X.combine(f, m, quoted, .9)[0]).max() < 1e-12
