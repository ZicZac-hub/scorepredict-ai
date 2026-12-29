"""A small made-up football world for V67's tests: results, fixture lists and price answers in the archive's own form."""
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path
import shutil

import numpy as np

from v66_data import digest
import v64_model as M

REPO = Path(__file__).resolve().parents[1]
DAY = "2026-12-31"                                             # the Sydney match day of most tests
MIDNIGHT = datetime(2026, 12, 30, 13, tzinfo=timezone.utc)     # its start, in UTC
NAMING = datetime(2026, 12, 29, 7, 30, tzinfo=timezone.utc)    # 6:30 pm Sydney two days before
BOOKS = ("Alpha", "Bravo", "Charlie", "Delta", "Echo")
TEAMS = 24


def put(path, x):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(x, sort_keys=True), encoding="utf-8")


def strength(team):
    """A made-up team's real strength: the higher the number, the better."""
    return .45*math.sin(team*1.7)


def true_rates(home, away):
    return math.exp(.1 + .2 + strength(home) - strength(away)), math.exp(.1 + strength(away) - strength(home))


def results(root, before, rounds=46, seed=1):
    """A league season of finished matches, received the day after the last one."""
    rng, games, halves, n = np.random.default_rng(seed), [], {}, 1
    for r in range(rounds):
        order = rng.permutation(np.arange(1, TEAMS + 1))
        for h, a in zip(order[::2], order[1::2]):
            lh, la = true_rates(int(h), int(a))
            x, y = int(rng.poisson(lh)), int(rng.poisson(la))
            games.append([str(n), (before - timedelta(days=4*(rounds - r) + 1)).isoformat(), str(h), str(a), x, y, 1])
            halves[str(n)] = [x//2, y//2]
            n += 1
    put(root / "v47_pro_five/v51/cache_live/league_1_2026.json", {"key": "league_1_2026", "fetched_at_utc": (before - timedelta(days=1)).isoformat(), "games": games, "halftime": halves})
    return games


def fixtures(day_start, count=8, hours=6, first_id=100):
    """Rows of one Sydney day as the provider's whole-date answer holds them. Each team plays once."""
    out = []
    for i in range(count):
        out.append({"fixture_id": str(first_id + i), "kickoff_utc": (day_start + timedelta(hours=hours, minutes=30*(i//2))).isoformat(), "home_team_id": str(2*i + 1), "away_team_id": str(2*i + 2), "home_team": f"Home {i}", "away_team": f"Away {i}",
                    "league": "First Division", "league_id": 1, "country": "Testland", "season": 2026, "status": "NS", "regulation_score": {"home": None, "away": None}})
    return out


def feed(root, rows, at, folder="zz_agents/v66/raw"):
    dates = {}
    for r in rows:
        dates.setdefault(r["kickoff_utc"][:10], []).append(r)
    for date, some in dates.items():
        put(root / folder / f"{date}-{at.strftime('%Y%m%dT%H%M%S%f')}.json", {"date": date, "fetched_at_utc": at.isoformat(), "provider": "API-Football", "fixtures": some})


def price_lists(rates, books=BOOKS, margin=1.2, spread=.02, seed=5, most=6):
    """{bookmaker: ({score: price}, {market: prices})} from one real grid, each with its own margin and small differences."""
    q, rng, out = M.goal_grid(*rates, {"size": 40., "rho": -.03}), np.random.default_rng(seed), {}
    total, big = M.H + M.A, .0004
    for b, name in enumerate(books):
        def price(p, m=margin):
            return max(round(1/(m*max(p, big)*float(np.exp(spread*rng.normal()))), 2), 1.01)
        scores = {(h, a): price(q[h, a]) for h in range(most + 1) for a in range(most + 1)}
        short = 1.06
        other = {"1x2": {"Home": price(q[M.H > M.A].sum(), short), "Draw": price(q[M.H == M.A].sum(), short), "Away": price(q[M.H < M.A].sum(), short)},
                 "btts": {"Yes": price(q[1:, 1:].sum(), short), "No": price(1 - q[1:, 1:].sum(), short)},
                 "over_under": {k: v for n in (1, 2, 3) for k, v in ((f"Over {n}.5", price(q[total > n].sum(), short)), (f"Under {n}.5", price(q[total <= n].sum(), short)))}}
        out[name] = scores, other
    return out


def answer(row, lists, received, updated=None, suspended=()):
    """One stored price answer in ``v47_pro_five._save_quotes``'s form."""
    updated = updated or received - timedelta(minutes=30)
    quotes = [{"bookmaker": name, "decimal_odds": p, "executable_double_quote": False, "fair_probability": None, "fixture_id": row["fixture_id"], "kickoff_utc": row["kickoff_utc"], "market": "correct_score_90min", "observed_at_utc": received.isoformat(),
               "provider": "API-Football", "score": list(s), "source": "API-Football-prematch-odds", "timestamp_basis": "bookmaker_quote_updated_at", "updated_at_utc": updated.isoformat(), **({"suspended": True} if name in suspended else {})}
              for name, (scores, _) in lists.items() for s, p in scores.items()]
    rec = {"version": "test", "phase": "late", "query": {"fixture": int(row["fixture_id"])}, "fixture_id": row["fixture_id"], "observed_at_utc": received.isoformat(), "correct_score_market_quotes": quotes,
           "other_markets": {name: {k: {"update_utc": updated.isoformat(), "prices": v} for k, v in other.items()} for name, (_, other) in lists.items()}}
    return {**rec, "record_sha256": digest(rec)}


def prices(root, row, received, lists=None, updated=None, folder="v47_pro_five/odds", rates=None, **kw):
    lists = lists or price_lists(rates or true_rates(int(row["home_team_id"]), int(row["away_team_id"])), seed=int(row["fixture_id"]), **kw)
    put(root / folder / row["fixture_id"] / f"{received.strftime('%Y%m%dT%H%M%SZ')}_late.json", answer(row, lists, received, updated))
    return lists


def settings(root):
    for name in ("football", "market", "weights", "state_model", "switch"):
        (root / "v67").mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / "data" / "v67" / f"{name}.json", root / "v67" / f"{name}.json")


def world(root, *, count=8, at=NAMING, priced=None, hours=6):
    """Everything V67 needs to name a pair of ``DAY`` at ``at``. Returns the fixture rows."""
    settings(root)
    results(root, at)
    rows = fixtures(MIDNIGHT, count, hours)
    feed(root, rows, at - timedelta(minutes=20))
    put(root / "v47_pro_five/ahead_prices.json", {"day": DAY, "at": (at - timedelta(minutes=5)).isoformat(), "asked": 0, "left": 0})      # the shared collector is done with the day
    for r in rows if priced is None else priced(rows):
        prices(root, r, at - timedelta(minutes=10))
    return rows


def finish(root, rows, scores, at):
    """The same fixtures as finished matches in a newer whole-date answer."""
    done = [{**r, "status": "FT", "regulation_score": {"home": scores[r["fixture_id"]][0], "away": scores[r["fixture_id"]][1]}} if r["fixture_id"] in scores else r for r in rows]
    feed(root, done, at)
    return done
