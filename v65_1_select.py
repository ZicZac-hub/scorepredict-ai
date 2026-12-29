"""Which two matches: V65.1 works out every match whose prices a lock would accept, not a shortlist.

V65 names its pair 30 to 54 hours ahead from the 14 matches with the most concentrated prices. V65.1 looks at the very
same information at the very same moment, but at every match. Each listed match is either worked out in full or refused
with the reason, and nothing is dropped in silence: no recent price answer, too few price lists, old prices, no history, a
disagreement between model and prices, an engine that did not answer in time. A match's grids are worked out once and
saved, so every later comparison reads the same numbers.

The checks are V65's own (``v65_early.legs``): the newest stored price answer of the last 16 hours is judged at its own
moment and needs three independent bookmaker lists, updated at most 360 and received at most 90 minutes before. Enough
history, at most 25 points between model and prices, four different teams, at least 5% for five lines. No limit is
lowered to get a pair. A day without one is recorded as skipped.

Four ways to rank are always written down side by side, each with its own best pair and lines:

    shortlist      the 14 matches with the most concentrated prices, coverage times both reliability discounts (V65)
    wide           every match, the same ranking
    close_kickoffs the same ranking within a 30-minute kickoff gap
    wide_coverage  every match, the chance of five lines alone
"""
from collections import Counter
from itertools import combinations
import time

import numpy as np

import v47_pro_five as V
import v56_double as base
import v61_owner_lock as midnight
import v62_official as official
import v62_prices as prices
import v63_double as v63
import v63_inputs as inputs
import v65_1_config as config
import v65_1_model as D
import v65_adapters as adapters
import v65_early as early
import v65_model as X

VERSION = "v65.1-select-1"
RULES = ("close_kickoffs", "shortlist", "wide", "wide_coverage")
KEEP = ("fixture_id", "home_team_id", "away_team_id", "home_team", "away_team", "kickoff_utc", "league_id", "competition", "provider")
LATE = "not worked out: the time for this pass was used up"


def listed(root, cutoff, day):
    """Every listed match of the day between senior first teams, not started at ``cutoff``."""
    return early.fixtures(root, cutoff, day)


def known(root, cutoff, ids):
    """{fixture: its row} of exactly these matches as the lists and forecasts of ``cutoff`` have them, whatever their league."""
    import v47_worldwide as W
    rows = {**W.world_forecasts(root, cutoff, set(), horizon=early.HORIZON), **V.latest_forecasts(root, cutoff, horizon=early.HORIZON)}
    leagues = {str(k): r.get("league_id") for k, r in W.world_fixture_index(root).items()}
    return {str(k): {**f, "league_id": f.get("league_id") or leagues.get(str(k))} for k, f in rows.items() if str(k) in set(map(str, ids))}


def work_out(root, fixture, cutoff, second):
    """(one match with both engines' grids as of ``cutoff``, None) or (None, why it is refused). Reads stored files only."""
    ev = prices.for_fixture(root, fixture, cutoff)
    if not ev["ok"]:
        return None, "prices: " + ev["state"]
    market = prices.consensus(ev)
    if not market:
        return None, "prices: no common score"
    try:
        support = inputs.gather(root, fixture, cutoff)
        row = V.candidate(root, fixture, cutoff, market=market, support=support)
        if not row or not row.get("probs"):
            return None, "no forecast could be made"
        row.update(support=support)
        game = midnight.forecast(root, row, cutoff)
        leg, why = base.leg(root, game, cutoff, 0., proof=True)
        why = why or official.check_leg(leg, game, cutoff) or inputs.problem(game, cutoff)
        if why:
            return None, why
    except (*base.BAD, IndexError) as exc:
        return None, "incomplete or invalid inputs: " + type(exc).__name__
    first = v63.blend(leg)
    answer, no = second.grid({**leg["fixture"], "league_id": fixture.get("league_id")}, cutoff=cutoff)
    states = game.get("evidence") or {}
    return {"fixture": {**{k: fixture.get(k) for k in KEEP}, "provider": "API-Football"}, "cutoff": cutoff.isoformat(),
            "v63": _plain(first["grid"]), "v64": None if answer is None else _plain(answer["grid"]), "v64_why": no, "market": _plain(leg["market_grid"]), "state": "combined" if answer else "degraded",
            "reliability": leg["reliability"], "lineup": bool(leg["lineup"]), "injury_list": bool(leg["injury_feed"]), "gap": leg["gap"], "bookmakers": len(ev["books"]),
            "newest_update": max(b["provider_update"] for b in ev["books"].values()).isoformat(), "newest_receipt": max(b["receipt"] for b in ev["books"].values()).isoformat(),
            "prices_sha256": prices.digest(ev), "missing": sorted((states.get("evidence_quality") or {}).get("missing") or ())}, None


def _plain(q):
    return np.asarray(q, dtype=float).round(9).tolist()


def evaluate(root, cutoff, day, *, seconds=config.SECONDS, clock=time.monotonic, pool=None, moments=None, after=None):
    """(every match that passed, the report) as of ``cutoff``. ``pool``: only these matches.

    ``moments``: {fixture: its own moment}, the time of its newest price answer, or None when that is too old. Without it
    every match is judged at ``cutoff``. ``after``: a match that starts earlier could not be followed and is refused."""
    cutoff, end = V.utc(cutoff), clock() + seconds
    matches = listed(root, cutoff, day) if pool is None else pool
    known = [m for m in (moments or {}).values() if m] or [cutoff]
    second = adapters.Second(root, min(known), seconds=seconds, clock=clock)
    out, refused = [], []
    for fid, f in sorted(matches.items(), key=lambda x: (str(x[1]["kickoff_utc"]), x[0])):
        name, at = {"fixture_id": fid, "match": f"{f['home_team']} v {f['away_team']}", "kickoff_utc": f["kickoff_utc"]}, cutoff if moments is None else moments.get(fid)
        if after is not None and V.utc(f["kickoff_utc"]) < after:
            refused.append({**name, "why": "starts too soon after midnight"})
        elif at is None:
            refused.append({**name, "why": "no price answer in the last 16 hours"})
        elif clock() > end:
            refused.append({**name, "why": LATE})
        else:
            got, why = work_out(root, f, at, second)
            out.append(got) if got else refused.append({**name, "why": why})
    late = sum(r["why"] == LATE for r in refused)
    return out, {"version": VERSION, "day": str(day), "cutoff": cutoff.isoformat(), "listed": len(matches), "worked_out": len(out), "without_v64": sum(r["v64"] is None for r in out),
                 "refused": refused, "reasons": dict(sorted(Counter(r["why"] for r in refused).items())), "complete": not late, "pairs_possible": len(out)*(len(out) - 1)//2}


def moments(root, cutoff, pool):
    """{fixture: just after its newest price answer known at ``cutoff``, or None when that is older than 16 hours}. V65's own rule."""
    return {fid: early._moment(root, fid, cutoff) for fid in pool}


def grids(rows):
    """V65's grid of every worked-out match: the arm that decides which matches are chosen."""
    return [D.arms(r["v63"], r["v64"])["control"] for r in rows]


def concentration(row):
    return sum(sorted((p for line in row["market"][:-1] for p in line[:-1]), reverse=True)[:5])


def distinct(a, b):
    """Four different teams, by V65's own rule."""
    return bool(base.distinct(a, b))


def rank(rows, least=config.LEAST):
    """{rule: its pairs, best first, as (value, coverage, i, j)}. Every pair of four different teams is looked at."""
    if len(rows) < 2:
        return {rule: [] for rule in RULES}
    qs = grids(rows)
    mass, mass63 = D.table(qs), D.table([r["v63"] for r in rows])
    ids = [r["fixture"]["fixture_id"] for r in rows]
    short = set(sorted(range(len(rows)), key=lambda i: (-concentration(rows[i]), ids[i]))[:early.SHORTLIST])
    good = [(i, j) for i, j in combinations(range(len(rows)), 2) if min(mass[i, j], mass63[i, j]) >= least and distinct(rows[i]["fixture"], rows[j]["fixture"])]
    out = {}
    for rule in RULES:
        use = [(i, j) for i, j in good if rule != "shortlist" or i in short and j in short]
        if rule == "close_kickoffs":
            use = [(i, j) for i, j in use if abs((V.utc(rows[i]["fixture"]["kickoff_utc"]) -
                                                 V.utc(rows[j]["fixture"]["kickoff_utc"])).total_seconds()) <= 1800]
        worth = lambda i, j: float(mass[i, j]*(1 if rule == "wide_coverage" else rows[i]["reliability"]*rows[j]["reliability"]))         # noqa: B023,E731
        out[rule] = sorted(((worth(i, j), float(mass[i, j]), i, j) for i, j in use), key=lambda r: (-r[0], ids[r[2]], ids[r[3]]))
    return out


def ordered(a, b):
    return sorted((a, b), key=lambda r: (V.utc(r["fixture"]["kickoff_utc"]), r["fixture"]["fixture_id"]))


def choose(rows, report, choice=config.CHOICE):
    """The day's selection as it is saved: the chosen pair, what each rule would take, and how close the next ones were."""
    order, body = rank(rows), {**report, "choice": choice, "rules": {}, "pairs_eligible": 0, "pair": None}
    body["pairs_eligible"] = len(order["wide"])
    for rule, found in order.items():
        if not found:
            body["rules"][rule] = None
            continue
        value, coverage, i, j = found[0]
        a, b = ordered(rows[i], rows[j])
        lines = D.five(*grids([a, b]))
        body["rules"][rule] = {"fixtures": [a["fixture"], b["fixture"]], "value": round(value, 9), "coverage": round(coverage, 9), "lines": D.text(lines), "pairs": len(found),
                               "next": [{"matches": [f"{rows[k]['fixture']['home_team']} v {rows[k]['fixture']['away_team']}" for k in r[2:]], "coverage": round(r[1], 6)} for r in found[1:4]]}
    best = body["rules"][choice]
    if len(rows) >= config.LEAST_MATCHES and best:
        body["pair"] = best["fixtures"]
    body["why"] = None if body["pair"] else (f"{len(rows)} of {report['listed']} matches passed every check, at least {config.LEAST_MATCHES} are needed" if len(rows) < config.LEAST_MATCHES
                                             else f"no pair of four different teams reached {config.LEAST:.0%}")
    return body


__all__ = ["RULES", "X", "choose", "concentration", "distinct", "evaluate", "grids", "known", "listed", "moments", "ordered", "rank", "work_out"]
