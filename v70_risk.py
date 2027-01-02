"""What could break a V70 card, in numbers and words. For the record and the page: nothing here makes, changes or refuses a pick.

* how many past matches had both goal rates within 0.10 of this match's, and how many of them in the same league (``v70_similar.npz``:
  156,498 matches up to 3 September 2026, built once by ``research/v70/similar.py``, without any score);
* the chance of a draw, of 0-0 and of 1-1, as the market and as V70 see them;
* what all five lines need at the same time, and which results would end every line;
* the sixth line and the pair that came second.
"""
from datetime import date, timedelta
from functools import lru_cache
import hashlib
from pathlib import Path

import numpy as np

import v69_model as N
import v70_model as M

VERSION = "v70-risk-1"
INDEX, INDEX_SHA256 = "v70_similar.npz", "cce510ab1d3b1c3685ceca078e2b875ab7276e7df013387ed84df0d6e281f1ed"
NEAR = .10                                   # goals
FEW = 100                                    # below this many similar past matches the page calls a match rare
CLOSE = .005                                 # a lead over the second pair that is smaller than this is no real lead
WORDS = {"H": "a home win", "D": "a draw", "A": "an away win"}


@lru_cache(maxsize=1)
def index(path=None):
    """(rates, league, day) of the past matches, or None when the file is not the one that was built."""
    path = Path(path or Path(__file__).with_name(INDEX))
    try:
        if hashlib.sha256(path.read_bytes()).hexdigest() != INDEX_SHA256:
            return None
        with np.load(path, allow_pickle=False) as z:
            return z["rates"]/1e4, z["league"], z["day"]
    except (OSError, ValueError, KeyError):
        return None


def similar(rates, league):
    """{"all", "same_league", "first", "last", "low"}: past matches that the prices saw the same way. None without goal rates or without the file."""
    got = index()
    if got is None or rates is None:
        return None
    r, leagues, days = got
    near = (np.abs(r[:, 0] - rates[0]) <= NEAR) & (np.abs(r[:, 1] - rates[1]) <= NEAR)
    when = days[near]
    day = lambda n: (date(2000, 1, 1) + timedelta(days=int(n))).isoformat()          # noqa: E731
    return {"all": int(near.sum()), "same_league": int((leagues[near] == league).sum()), "league_in_index": bool((leagues == league).any()), "first": day(when.min()) if len(when) else None, "last": day(when.max()) if len(when) else None,
            "as_few_goals": int((r.sum(1) <= sum(rates)).sum())}


def goals(score):
    h, a = score.split("-")
    return int(h), int(a)


def outcome(score):
    h, a = goals(score)
    return "H" if h > a else "D" if h == a else "A"


def sixth(grids, chances):
    """The line that just missed the card: {"line", "chance", "gap"}. Among the six largest products only ranks with (i + 1)(j + 1) <= 6 can stand."""
    a, b = (N.top_scores(np.asarray(g, float)[None]) for g in grids)
    some = sorted(((float(a[0][0, i]*b[0][0, j]), i, j) for i in range(6) for j in range(6) if (i + 1)*(j + 1) <= 6), key=lambda x: (-x[0], x[1], x[2]))
    chance, i, j = some[5]
    name = lambda top, k: "{}-{}".format(*(int(v) for v in divmod(int(top[1][0, k]), 10)))           # noqa: E731
    return {"line": [name(a, i), name(b, j)], "chance": chance, "gap": min(chances) - chance}


def ends(lines, n):
    """What ends all five lines in match ``n``: {"result": the one they all need or None, "most_goals", "clean_sheet": the sides that must not score, "exact": {side: the one goal count}}."""
    have = [goals(x[n]) for x in lines]
    seen = {outcome(x[n]) for x in lines}
    exact = {side: have[0][k] for k, side in enumerate(("home", "away")) if len({h[k] for h in have}) == 1}
    return {"result": seen.pop() if len(seen) == 1 else None, "most_goals": {"home": max(h for h, _ in have), "away": max(a for _, a in have), "together": max(h + a for h, a in have)},
            "must_not_score": [s for s, v in exact.items() if v == 0], "exact": exact}


def report(card):
    """Everything above for one card of ``v70_worker.look``."""
    legs = []
    for n, (f, x, g) in enumerate(zip(card["fixtures"], card["sources"], card["grids"])):
        g = np.asarray(g, float)
        c = M.chances(x["main"]["prices"]) if x["main"] else None
        legs.append({"fixture_id": f["fixture_id"], "market_draw": c and c[1], "draw": float(np.trace(g)), "0-0": float(g[0, 0]), "1-1": float(g[1, 1]), "rates": x["rates"], "similar": similar(x["rates"], f["league_id"]), **ends(card["lines"], n)})
    second = card["next_pairs"][0]["coverage"] if card.get("next_pairs") else None
    return {"version": VERSION, "index_sha256": INDEX_SHA256 if index() else None, "legs": legs, "sixth": sixth(card["grids"], card["chances"]), "second_pair": second, "lead": None if second is None else card["coverage"] - second}


def warnings(card, r):
    """The report in plain sentences, the most important first."""
    out = []
    names = [(f["home_team"], f["away_team"]) for f in card["fixtures"]]
    for (home, away), x in zip(names, r["legs"]):
        if x["result"]:
            out.append(f"All five lines need {WORDS[x['result']]} in {home} v {away}. Any other result ends the card")
        for side in x["must_not_score"]:
            out.append(f"{home if side == 'home' else away} must not score in any line")
        for side, v in x["exact"].items():
            if v:
                out.append(f"{home if side == 'home' else away} must score exactly {v} in every line")
    top = [x["most_goals"] for x in r["legs"]]
    if all(t["home"] == t["away"] == top[0]["home"] for t in top):
        out.append(f"Any of the four teams scoring {top[0]['home'] + 1} or more ends every line")
    else:
        out += [f"In {h} v {a} every line ends when {h} score {t['home'] + 1} or more, or {a} {t['away'] + 1} or more" for (h, a), t in zip(names, top)]
    for (home, away), x in zip(names, r["legs"]):
        s = x["similar"]
        if s and s["all"] < FEW:
            out.append(f"{home} v {away} is a rare kind of match: only {s['all']} of 156,498 past matches had goal rates this close" + ("" if s["same_league"] else ", none of them in its own league" if s["league_in_index"] else ". Its league is not in that data"))
        if x["market_draw"] is not None and x["draw"] - x["market_draw"] > .04:
            out.append(f"V70 gives {home} v {away} a {100*x['draw']:.1f}% chance of a draw. The prices alone say {100*x['market_draw']:.1f}%")
    if r["lead"] is not None and r["lead"] < CLOSE:
        out.append(f"The second pair is only {100*r['lead']:.2f} percentage points behind")
    return out


def news(root, fixture, at):
    """What is stored about line-ups and absences of one match, as it was received by ``at``. V70's scores do not use it, and a gap is never read as good news."""
    import v67_players as P
    try:
        sheet, when = P.published(root, fixture, at)
        gone = P.absences(root, fixture, at)
        return {"line_ups": "confirmed" if sheet else "not published", "line_ups_received": when, "absences": gone["state"], "absences_received": gone["received"],
                "listed": {s: [{"name": p["name"], "state": p["state"], "kind": p["kind"]} for p in gone[s]] for s in ("home", "away")}, "used_by_V70": False}
    except (ArithmeticError, AttributeError, IndexError, KeyError, TypeError, ValueError, OSError) as exc:
        return {"line_ups": "cannot be read", "line_ups_received": None, "absences": f"cannot be read ({type(exc).__name__})", "absences_received": None, "listed": {"home": [], "away": []}, "used_by_V70": False}
