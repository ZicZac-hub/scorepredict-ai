"""What could break a card (``v70_risk``), on the record and on the page. None of it may change a pick."""
from datetime import timedelta
import itertools
import json

import numpy as np
import pytest

import v69_model as N
import v70_config as C
import v70_model as M
import v70_results as R
import v70_risk as K
import v70_site as P
import v70_worker as W
from test_v70_site import page, text
from v70_world import DAY, go, locked, low_limit, world  # noqa: F401  low_limit works by being here

NIGHT = C.midnight(DAY)
HOUR = timedelta(hours=1)
# Bet365's prices of the two matches in the preview of 2 January 2027, 8 pm
BISKRA = {"1x2": {"Home": 2.62, "Draw": 2.62, "Away": 2.88}, "over_under": {"Over 2.5": 3.5, "Under 2.5": 1.28}}
ROUISSET = {"1x2": {"Home": 2.35, "Draw": 2.75, "Away": 3.1}, "over_under": {"Over 2.5": 3.4, "Under 2.5": 1.3}}


def card():
    q, rates = M.tables([BISKRA, ROUISSET], M.shape())
    lines = N.five_lines(*q)
    names = (("US Biskra", "Olympique Akbou"), ("MB Rouisset", "MC Oran"))
    return {"fixtures": [{"fixture_id": str(n), "home_team": h, "away_team": a, "league_id": 186} for n, (h, a) in enumerate(names)], "lines": [[W.text(s), W.text(t)] for s, t, _ in lines], "chances": [c for *_, c in lines], "coverage": sum(c for *_, c in lines),
            "sources": [{"source": "prices", "main": {"prices": p}, "rates": r} for p, r in zip((BISKRA, ROUISSET), rates)], "grids": [g.tolist() for g in q], "next_pairs": [{"coverage": .158142255735519, "matches": ["AS Marsa v Stade Tunisien", "US Biskra v Olympique Akbou"]}]}


def test_the_numbers_of_the_audit():
    c = card()
    r = K.report(c)
    a, b = r["legs"]
    assert c["lines"] == [["0-0", "0-0"], ["0-0", "1-1"], ["0-0", "1-0"], ["1-1", "0-0"], ["1-1", "1-1"]] and c["coverage"] == pytest.approx(.159417, abs=1e-6)
    assert [round(100*x["market_draw"], 2) for x in (a, b)] == [34.47, 32.62] and [round(100*x["draw"], 2) for x in (a, b)] == [39.70, 38.47]
    assert [x["similar"]["all"] for x in (a, b)] == [24, 106] and [x["similar"]["as_few_goals"] for x in (a, b)] == [12, 21] and not a["similar"]["league_in_index"] and a["similar"]["same_league"] == 0
    assert a["result"] == "D" and b["result"] is None and 100*r["lead"] == pytest.approx(.127, abs=1e-3) and 100*r["sixth"]["gap"] == pytest.approx(.014, abs=1e-3)
    said = K.warnings(c, r)
    assert said[0] == "All five lines need a draw in US Biskra v Olympique Akbou. Any other result ends the card" and said[1] == "Any of the four teams scoring 2 or more ends every line" and any("only 24 of 156,498" in x and "Its league is not in that data" in x for x in said) and "second pair is only 0.13" in said[-1]
    assert sum("must not score" in x for x in said) == 0


def test_the_sixth_line_is_the_sixth_of_all():
    rng = np.random.default_rng(8)
    for _ in range(20):
        q = [rng.dirichlet(np.ones(121)*.7).reshape(11, 11) for _ in range(2)]
        every = sorted((q[0][a, b]*q[1][c, d] for a, b, c, d in itertools.product(range(10), repeat=4)), reverse=True)
        got = K.sixth(q, [c for *_, c in N.five_lines(*q)])
        assert got["chance"] == pytest.approx(every[5], rel=1e-12) and got["gap"] == pytest.approx(every[4] - every[5], abs=1e-15)
        (h, a), (x, y) = (K.goals(s) for s in got["line"])
        assert q[0][h, a]*q[1][x, y] == pytest.approx(every[5], rel=1e-12)


def test_what_ends_a_card():
    got = K.ends([["1-0", "0-2"], ["2-0", "0-2"], ["1-0", "1-2"], ["3-0", "0-3"], ["2-0", "0-2"]], 0)
    assert got == {"result": "H", "most_goals": {"home": 3, "away": 0, "together": 3}, "must_not_score": ["away"], "exact": {"away": 0}}


def test_a_changed_index_gives_no_numbers(tmp_path):
    K.index.cache_clear()
    (tmp_path/"x.npz").write_bytes(b"1")
    assert K.index(tmp_path/"x.npz") is None and K.index(tmp_path/"gone.npz") is None
    K.index.cache_clear()
    assert len(K.index()[0]) == 156498 and K.similar(None, 39) is None and K.similar((1.5, 1.2), 39)["same_league"] > 0


def test_it_is_on_the_record_and_on_the_page(tmp_path):
    _, rec = locked(tmp_path)
    assert rec["risk"] == json.loads(json.dumps(K.report(rec))) and [n["used_by_V70"] for n in rec["team_news"]] == [False]*2 and all(len(p["lines"]) == 5 and len(p["similar"]) == 2 for p in rec["next_pairs"])
    assert rec["team_news"][0]["line_ups"] == "not published" and rec["team_news"][0]["absences"] == "unknown"
    words = text(page(tmp_path, NIGHT + HOUR))
    assert "What could break this card" in words and "Same league" in words and "The sixth line, " in words and "It does not mean that everybody is fit" in words and "hours old at the look" in words
    assert f"Rules: v70-validation-2 · code {rec['code']}" in words and P.escape("All five lines together, V70's estimate") in words
    for x in K.warnings(rec, rec["risk"]):
        assert P.escape(x) in words


def test_the_preview_says_when_the_next_look_comes(tmp_path):
    world(tmp_path)
    go(tmp_path, C.opens(DAY) + timedelta(seconds=20))
    words = text(page(tmp_path, C.opens(DAY) + timedelta(minutes=15)))
    assert "<b>Next look:</b> Fri 08 Jan, 19:00 Sydney, in 45 minutes." in words and "8 usable matches in the chosen leagues" in words


def test_a_disputed_score_is_called_disputed(tmp_path, monkeypatch):
    _, rec = locked(tmp_path)
    monkeypatch.setattr(R.Found, "of", lambda self, f, issued: ("disputed", None) if f["fixture_id"] == rec["fixtures"][0]["fixture_id"] else ("finished", (1, 0)))
    go(tmp_path, NIGHT + 13*HOUR)
    board = json.loads((tmp_path/"v70/scoreboard.json").read_text())
    assert board["days"]["pending"] == 1 == board["days"]["disputed"] and board["settled"] == 0 and "Disputed: two sources disagree" in text(page(tmp_path, NIGHT + 13*HOUR)) and P.one_day(tmp_path, DAY, NIGHT + 13*HOUR, C.settings(tmp_path))["state"] == "disputed"


def test_the_calibration_counts_settled_cards_only():
    rows = [{"state": s, "stated": p} for s, p in (("won", .11), ("lost", .115), ("lost", .15), ("void", .15), ("pending", .11))]
    assert R.calibration(rows) == [{"from": 0., "to": .12, "cards": 2, "won": 1, "expected": pytest.approx(.225)}, {"from": .14, "to": .16, "cards": 1, "won": 0, "expected": .15}]
    assert R.calibration([]) == []
