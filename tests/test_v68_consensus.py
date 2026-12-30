"""Agreement of three engines: the pair, the lines and the confidence are three questions and stay apart."""
import numpy as np
import pytest

import v67_math as X
import v68_consensus as K
from test_v68_math import A, B, grid

FIVE = [["1-0", "1-0"], ["1-0", "0-0"], ["0-0", "1-0"], ["1-1", "1-0"], ["1-0", "1-1"]]


def said(pair=("1", "2"), lines=FIVE, percentile=95., state="answered"):
    return {"state": state, "own_pair": list(pair), "lines": lines, "coverage": .11, "percentile": percentile}


def three(**changes):
    out = {name: said() for name in ("V65", "V66", "V67")}
    out.update(changes)
    return out


GOOD = {"complete": True, "missing": [], "conflicts": []}


def test_the_three_measurements_are_kept_apart():
    m = K.measure(three(V66=said(pair=("1", "9"), lines=[*FIVE[:3], ["4-4", "4-4"], ["5-5", "5-5"]], percentile=50.)), ("1", "2"))
    assert m["same_pair"] == {"engines": ["V65", "V67"], "count": 2, "of": 3} and m["shared_lines"]["all_three"] == 3
    assert m["high_confidence"] == {"engines": ["V65", "V67"], "count": 2, "known": 3, "limit": K.TOP}


def test_all_three_alike_is_exceptional():
    assert K.classify(K.measure(three(), ("1", "2")), GOOD)["level"] == "exceptional"


@pytest.mark.parametrize("change, level", [
    ({"V66": said(lines=[*FIVE[:3], ["4-4", "4-4"], ["5-5", "5-5"]])}, "high"),
    ({"V66": said(percentile=60.)}, "high"),
    ({"V66": said(percentile=None)}, "high"),                                       # too little history is never high confidence
    ({"V66": said(pair=("8", "9"))}, "moderate"),
    ({"V66": said(pair=("8", "9")), "V65": said(pair=("7", "9"))}, "low"),
    ({"V66": said(pair=("8", "9")), "V65": said(lines=[["3-3", "3-3"], ["4-4", "3-3"], ["3-3", "4-4"], ["2-2", "3-3"], ["3-3", "2-2"]])}, "low")])
def test_each_level_needs_all_its_conditions(change, level):
    assert K.classify(K.measure(three(**change), ("1", "2")), GOOD)["level"] == level


@pytest.mark.parametrize("state", ["unavailable", "stale", "after the cutoff"])
def test_an_engine_without_a_valid_answer_is_no_agreement(state):
    m = K.measure(three(V65={"state": state, "why": "no prices"}), ("1", "2"))
    assert m["same_pair"]["count"] == 2 and m["answered"] == ["V66", "V67"]
    got = K.classify(m, GOOD)
    assert got["level"] == "insufficient" and "V65" in got["why"]


@pytest.mark.parametrize("quality, level", [({**GOOD, "complete": False, "missing": ["absences"]}, "high"), ({**GOOD, "conflicts": ["two scores for one match"]}, "high")])
def test_missing_or_contradictory_evidence_is_never_exceptional(quality, level):
    assert K.classify(K.measure(three(), ("1", "2")), quality)["level"] == level


def test_a_percentile_needs_history():
    assert K.percentile(.12, [.1]*(K.LEAST_HISTORY - 1)) is None
    past = list(np.linspace(.05, .15, 101))
    assert K.percentile(.15, past) == pytest.approx(100, abs=1) and K.percentile(.05, past) < 2 and K.percentile(.1, past) == pytest.approx(50, abs=1.5)


def test_related_engines_are_not_counted_as_separate_opinions():
    noise = np.random.default_rng(1).normal(size=(400, 2))
    loss = {"V65": noise[:, 0], "V67": noise[:, 0] + .1*noise[:, 1], "V66": noise[:, 1]}
    got = K.related(loss)
    assert got["correlation"]["V65 and V67"] > .95 and abs(got["correlation"]["V65 and V66"]) < .2
    assert 1 <= got["effective_opinions"] < 2.4 and K.related({"V65": [1.], "V66": [2.], "V67": [1.]})["effective_opinions"] is None


def test_the_shared_bookmakers_are_listed():
    got = K.shared_bookmakers({"V65": ["a", "b", "c"], "V67": ["b", "c", "d"], "V66": []})
    assert got == {"V65 and V67": ["b", "c"]}


def test_the_comparison_of_every_quantity_on_one_match():
    got = K.compare({"V65": A, "V66": B, "V67": None, "V68": grid(1.2, .8)})
    assert set(got["engines"]) == {"V65", "V66", "V68"} and got["without_an_answer"] == ["V67"]
    for x in got["engines"].values():
        assert sum(x["result"].values()) == pytest.approx(1, abs=1e-4) and len(x["top"]) == 10
        assert {"expected_goals", "both_score", "over", "home_clean_sheet", "away_clean_sheet", "home_scores", "away_scores", "entropy"} <= x.keys()
    assert got["distance"]["V65 and V66"] == pytest.approx(X.X.moved(A, B), abs=1e-6)
