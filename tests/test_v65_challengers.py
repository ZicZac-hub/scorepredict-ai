"""The report on V65's fixed challengers: own arithmetic, only live matches, a recommendation only under the fixed conditions."""
from datetime import date, timedelta
import json
import math
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"research"/"v65"))
import challengers as R                                                            # noqa: E402

RULES = json.loads((ROOT/"research/v65/challengers.json").read_text(encoding="utf-8"))


def rows(days, per_day=16, gain=.02, first=date(2026, 12, 28), noise=.05):
    """[(day, V65's chance, the challenger's chance)] with a known mean gain."""
    rng, out = np.random.default_rng(1), []
    for d in range(days):
        for _ in range(per_day):
            p = float(rng.uniform(.05, .15))
            out.append(((first + timedelta(days=d)).isoformat(), p, p*math.exp(gain + float(rng.normal(0, noise)))))
    return out


def test_the_challengers_are_fixed_with_their_conditions():
    assert set(RULES["challengers"]) == {"0.40 V63 + 0.60 V64", "V64 alone", "V68's grid"} and RULES["report_on"] == "2027-01-25" and RULES["needs"] == {"days": 28, "matches": 400}
    assert date.fromisoformat(RULES["report_on"]).weekday() == 0                          # the weekly job runs on Mondays


def test_the_gain_is_the_mean_difference_and_the_range_draws_whole_days():
    x = R.compared(rows(30), "2026-12-31")
    assert x["matches"] == 480 and x["days"] == 30 and x["gain"] == pytest.approx(.02, abs=.006) and x["low"] < x["gain"] < x["high"]
    assert x["low_983"] < x["low"] and x["high_983"] > x["high"]
    one = [(d, .1, .1*math.exp(.5 if d == "2026-12-28" else 0.)) for d, *_ in rows(10)]
    wide = R.compared(one, "2026-12-31")
    assert wide["low"] == 0 and wide["high"] > .1                                          # one good day is one day, not sixteen matches


def test_it_recommends_only_when_every_condition_holds():
    good = R.compared(rows(30), "2026-12-31")
    assert R.verdict(good, RULES, "2027-01-25", True)["recommend"] is True
    assert R.verdict(good, RULES, "2027-01-24", True)["state"] == "waiting" and R.verdict(good, RULES, "2027-01-25", False)["recommend"] is False
    assert R.verdict(R.compared(rows(27), "2026-12-31"), RULES, "2027-01-25", True)["state"] == "waiting"
    assert R.verdict(R.compared(rows(30, 13), "2026-12-31"), RULES, "2027-01-25", True)["state"] == "waiting"
    assert R.verdict(R.compared(rows(30, gain=0.), "2026-12-31"), RULES, "2027-01-25", True)["recommend"] is False
    early = [(d, p, q if d <= "2026-12-31" else p*math.exp(-.0001)) for d, p, q in rows(30, gain=.4)]
    x = R.compared(early, "2026-12-31")
    assert x["fresh"]["gain"] < 0 and R.verdict(x, RULES, "2027-01-25", True)["recommend"] is False


def test_the_separate_code_must_agree():
    x = R.compared(rows(30), "2026-12-31")
    assert R.agrees(x, {"mean": x["gain"] + 5e-6, "n": 480}) and not R.agrees(x, {"mean": x["gain"] + .001, "n": 480}) and not R.agrees(x, {"mean": x["gain"], "n": 479}) and not R.agrees(x, None)


def test_the_registers_rows_become_chances_and_each_match_counts_once(tmp_path, monkeypatch):
    flat = lambda q: np.asarray(q).ravel().tolist()                                        # noqa: E731
    a, b = np.full((11, 11), 1/121), np.full((11, 11), .8/120)
    b[1, 0] = .2
    row = {"fixture": "7", "day": "2026-12-29", "v63": flat(a), "v64": flat(b), "v65": flat(.65*a + .35*b)}
    got = R.from_register([row, dict(row), {**row, "fixture": "8", "v64": None}, {**row, "fixture": "9"}], lambda r: "1-0" if r["fixture"] in ("7", "8") else None)
    assert got["V64 alone"] == [("2026-12-29", pytest.approx(.65/121 + .07), pytest.approx(.2))] and len(got["0.40 V63 + 0.60 V64"]) == 1
    assert got["0.40 V63 + 0.60 V64"][0][2] == pytest.approx(.4/121 + .12)


def test_the_report_runs_on_the_real_records_and_waits():
    out = R.report(ROOT/"data", "2026-12-31")
    assert set(out["challengers"]) == set(RULES["challengers"]) and all(v["verdict"]["state"] == "waiting" and v["verdict"]["recommend"] is False for v in out["challengers"].values())
    v64 = out["challengers"]["V64 alone"]
    assert v64["matches"] >= 200 and v64["gain"] > 0 and v64["confirmed_by_the_audits_code"] is True and out["changes_nothing"] is True
    text = R.words(out)
    assert "V64 alone" in text and "not yet" in text.casefold() and "guarantee" not in text
