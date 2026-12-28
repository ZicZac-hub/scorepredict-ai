"""The two prospective fifth-line alternatives and their independent, verified counts."""
import numpy as np

import v65_1_choices as choices
import v65_1_model as D


def grid(a):
    q = np.zeros((11, 11))
    for cell, p in a.items():
        q[cell] = p
    return q/q.sum()


def sample(away=.282):
    # The six biggest products require a draw in match one. The seventh covers an away win.
    a = grid({(0, 0): .303, (1, 1): .296, (0, 1): away, (1, 0): .17, (2, 0): .13})
    b = grid({(1, 0): .31, (0, 0): .307, (1, 1): .304, (0, 1): .079})
    return a, b


def test_rank_seven_changes_only_the_fifth_when_nearly_tied():
    a, b = sample()
    before = D.text(D.five(a, b))
    got = choices.compare({"control": a}, {"control": b})
    f = got["variants"]["fifth"]
    assert got["legs"][0]["all_require"] == "draw" and f["changed"] and f["v65_rank"] == 7
    assert before[:4] == f["lines"][:4] and f["lines"][4] == ["0-1", "1-0"]
    assert len(set(map(tuple, f["lines"]))) == 5 and 0 < f["cost"] <= .05*D.five(a, b)[4][0]
    assert "underdog" not in got["variants"] and not got["v64_available"]
    assert not choices.compare({"control": a}, {"control": b}, floor=1)["variants"]["fifth"]["changed"]


def test_no_forced_upset_and_no_swap_when_alternative_is_too_far():
    for away in (.282, .2):
        a, b = sample(away)
        original = choices.compare({"control": a, "v64": a}, {"control": b, "v64": b})
        assert not original["variants"]["underdog"]["changed"]
        v = a.copy()
        v[0, 1] += .16
        v /= v.sum()
        got = choices.compare({"control": a, "v64": v}, {"control": b, "v64": b})
        assert got["legs"][0]["underdog"] == "away" and ["0-1", "1-0"] in got["v64_only"]
        for variant in got["variants"].values():
            assert variant["changed"] == (away == .282)
            assert abs(sum(variant["chances"]) - variant["coverage"]) < 1e-8


def test_swapping_fixture_order_reverses_the_line_and_folded_cells_are_refused():
    a, b = sample()
    assert choices.compare({"control": b}, {"control": a})["variants"]["fifth"]["lines"][4] == ["1-0", "0-1"]
    assert choices.compare({"control": grid({(10, 0): 1})}, {"control": a}) is None


def test_verified_only_and_a_missing_arm_does_not_remove_other_comparisons():
    def row(state, baseline, trial):
        arms = {"control": {"hit": baseline, "expected": .1}, "fifth": {"hit": trial, "expected": .099}}
        if trial:
            arms["v64"] = arms["fifth"]
        return {"state": state, "arms": arms, "record": {"choices": {"legs": []}}, "scores": []}
    result = choices.calibration([row("verified", True, False), row("verified", False, True),
                                  row("pending", False, True), row("void", True, False)])
    f = result["paired"]["fifth"]
    assert f["doubles"] == 2 and f["gained"] == f["lost"] == f["hits"] == 1
    assert result["paired"]["v64"]["doubles"] == 1
    assert result["bands"][0]["observed"] == .5 and result["bands"][0]["predicted"] == .1
    assert result["paired"]["control"]["brier"] == .41
