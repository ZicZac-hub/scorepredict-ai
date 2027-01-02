"""Other ways to choose, logged beside V70's card and never used for it.

Each one gets the same matches, prices, time, leagues, bookmaker, 10% limit and hour before the kickoff as V70, and its card of the day is written
once, before the kickoffs, in ``data/v70/comparisons``. ``v70_results`` grades it with the same verified scores. Nothing is promoted by a program.

* "prices alone": no correction of the score shape;
* "smaller correction": the correction counts less when fewer than 100 past matches looked the same to the prices;
* "league draws": the chance of every draw is moved by how often the league drew more or less than V70 said (``v70_leagues.json``);
* "no draw-only match": V70's own chances, but the likeliest pair in which no match needs a draw in all five lines.
"""
from functools import lru_cache
import json
from pathlib import Path

import numpy as np

import v70_config as C
import v70_model as M
import v70_risk as K

VERSION = "v70-compare-1"
METHODS = {"prices alone": "main-market prices without the score correction", "smaller correction": "the correction weighted by similar past matches out of 100, at most 1",
           "league draws": "every draw multiplied by the league's own factor", "no draw-only match": "V70's chances, the likeliest pair where no match has five draws in its five lines"}
DEEP = 400                                   # how many pairs "no draw-only match" goes down the list


@lru_cache(maxsize=1)
def factors():
    return {int(k): v["factor"] for k, v in json.loads(Path(__file__).with_name("v70_leagues.json").read_text(encoding="utf-8"))["leagues"].items()}


def normal(q):
    return q/q.sum((1, 2), keepdims=True)


def grids(use, q):
    """{method: the score tables of the same matches}. A match with V69's football forecast has no correction to change."""
    q = np.asarray(q, float)
    plain, small, league = q.copy(), q.copy(), q.copy()
    diagonal = np.eye(q.shape[1], dtype=bool)
    for n, m in enumerate(use):
        if m["rates"]:
            plain[n] = M.plain_tables(np.log(np.array([m["rates"]])))[0]
            near = K.similar(m["rates"], m["f"]["l"])
            w = min(1., near["all"]/100) if near else 1.
            small[n] = np.exp(w*np.log(np.maximum(q[n], 1e-300)) + (1 - w)*np.log(np.maximum(plain[n], 1e-300)))
        league[n][diagonal] *= factors().get(m["f"]["l"], 1.)
    return {"prices alone": plain, "smaller correction": normal(small), "league draws": normal(league), "no draw-only match": q}


def draw_only(lines):
    return any(all(line[n][0] == line[n][1] for line in lines) for n in (0, 1))


def cards(use, q, lists, books, at, fixture, text):
    """{method: its card of the day, or why there is none}. ``fixture`` and ``text``: the worker's plain forms."""
    f, out = [m["f"] for m in use], {}
    for name, g in grids(use, q).items():
        found, _ = M.pairs(g, [x["h"] for x in f], [x["a"] for x in f], [x["ko"] for x in f], lists, books, at.timestamp(), DEEP if name == "no draw-only match" else 1)
        best = next((p for p in found if name != "no draw-only match" or not draw_only([x[:2] for x in p["lines"]])), None)
        chance = sum(c for *_, c in best["lines"]) if best else None
        if best is None or chance < C.LEAST_CHANCE:
            out[name] = {"card": False, "best_chance": chance}
            continue
        out[name] = {"card": True, "fixtures": [fixture(f[i]) for i in best["matches"]], "lines": [[text(a), text(b)] for a, b, _ in best["lines"]], "chances": [c for *_, c in best["lines"]], "coverage": chance, "bookmaker": best["offer"]["bookmaker"], "odds": best["offer"]["odds"]}
    return out


def record(day, found, at, code, revision):
    """The sealed form. ``found``: a look of ``v70_worker`` with its comparisons. None when one of their matches starts before it can be written."""
    if any(C.utc(x["kickoff_utc"]) <= at for c in found["compare"].values() if c["card"] for x in c["fixtures"]):
        return None
    mine = found["card"]
    return C.seal({"day": str(day), "engine": "V70", "kind": "comparison, never a pick", "version": VERSION, "methods": METHODS, "cutoff": found["cutoff"], "issued": at.isoformat(), "cards": found["compare"], "pool": found["compare_pool"],
                   "V70": None if not mine else {"fixtures": [x["fixture_id"] for x in mine["fixtures"]], "lines": mine["lines"], "coverage": mine["coverage"]}, "code": code, "revision": revision})


def faults(rec, day):
    """What is wrong with a sealed comparison."""
    try:
        if not C.intact(rec):
            return ["its checksum is wrong"]
        cutoff, issued, out = C.utc(rec["cutoff"]), C.utc(rec["issued"]), []
        if rec["day"] != str(day) or rec["version"] != VERSION or rec["kind"] != "comparison, never a pick" or not cutoff <= issued < C.ends(day) or cutoff < C.early(day):
            out.append("it is not a comparison of this night")
        for name, c in rec["cards"].items():
            if c["card"] and (len({tuple(x) for x in c["lines"]}) != C.LINES or len({x[k] for x in c["fixtures"] for k in ("home_team_id", "away_team_id")}) != 4 or any(C.utc(x["kickoff_utc"]) <= issued or C.sydney_day(x["kickoff_utc"]) != rec["day"] for x in c["fixtures"])):
                out.append(f"the card of \"{name}\" cannot be right")
        return out
    except C.BAD as exc:
        return [f"it cannot be read ({type(exc).__name__})"]


def saved(root):
    """{day: every genuine comparison}."""
    out = {}
    for path in sorted((C.folder(root)/"comparisons").glob("*.json")):
        rec = C.read(path)
        if not faults(rec, path.stem):
            out[path.stem] = rec
    return out


def tally(root, rows, grade):
    """Each method beside V70 on the same days. ``rows``: V70's own days as the scoreboard has them. ``grade``: (fixtures, lines, issued) to a state.

    Only nights on which both were made at the same moment count as the same day, or nights without a card of V70."""
    mine, out = {r["day"]: r for r in rows}, {}
    for name in METHODS:
        t = {"days": 0, "cards": 0, "settled": 0, "won": 0, "both_settled": 0, "only_V70_won": 0, "only_it_won": 0, "both_won": 0, "only_it_chose": 0, "only_V70_chose": 0, "same_card": 0, "expected_wins": 0.}
        for day, rec in saved(root).items():
            row, c = mine.get(day), rec["cards"].get(name)
            if row is None or c is None or row["state"] != "no card" and row["cutoff"] != rec["cutoff"]:
                continue
            t["days"] += 1
            if not c["card"]:
                t["only_V70_chose"] += row["state"] != "no card"
                continue
            t["cards"] += 1
            t["only_it_chose"] += row["state"] == "no card"
            t["same_card"] += bool(rec["V70"]) and row["state"] != "no card" and rec["V70"]["lines"] == c["lines"] and rec["V70"]["fixtures"] == [x["fixture_id"] for x in c["fixtures"]]
            state = grade(c["fixtures"], c["lines"], rec["issued"])
            if state in ("won", "lost"):
                t["settled"] += 1
                t["won"] += state == "won"
                t["expected_wins"] += c["coverage"]
                if row["state"] in ("won", "lost"):
                    a, b = row["state"] == "won", state == "won"
                    t["both_settled"] += 1
                    t["both_won"] += a and b
                    t["only_V70_won"] += a and not b
                    t["only_it_won"] += b and not a
        out[name] = t
    return out
