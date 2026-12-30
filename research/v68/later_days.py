"""Offline V68 diagnostics. Run from the repository root with python research/v68/later_days.py.

Never writes a forecast. Price inventory is at one Sydney midnight. The separate T-60
study in evidence_trials.py reconstructs matches at different times.
"""
from collections import Counter
from datetime import timedelta
from pathlib import Path

import numpy as np

import engines_study as study  # noqa: F401  adds the project and V67 research imports to the path
import v67_market as market
import v67_results as results
import v67_select as prior
import v68_config as C
import v68_engines as engines
import v68_math as M
import v68_select as selection
from v68_view import View

ROOT = Path("data")
SETTINGS = C.settings(ROOT)
MARKET = C.read(ROOT / "v67/market.json")


def inventory():
    """No replacement quotes. Identify prices a filename-only screen would skip."""
    with View(ROOT) as view:
        for day in [f"2026-12-{d}" for d in range(21, 32)] + [C.FIRST_DAY]:
            lock = C.midnight(day)
            preview = C.utc(C.read(ROOT / "v68/outlook" / f"{C.FIRST_DAY}.json")["at"])
            at = min(lock, preview)
            fixtures, refused, _ = engines.Moment(view.root, at).matches(day)
            counts, usable, blind = Counter(), [], []
            for f in fixtures:
                fixture = prior.wide(f)
                fid = fixture["fixture_id"]
                answer, why = market.answer(view.root, fixture, at, MARKET, until=at + C.PRICE_LEAD)
                counts[why or "usable"] += 1
                if answer:
                    usable.append(fid)
                    print("PRICED", day, fid, fixture["home_team"], "v", fixture["away_team"], len(answer["lists"]),
                          "time OK" if C.stamp(f["ko"]) >= at+C.LAST_LOCK+C.PRICE_LEAD else "too close")
                when = lock - timedelta(minutes=14)
                if at == lock and f["seen"] <= when.timestamp():
                    saved = [q for q in market.quotes(view.root, fid)
                             if lock - timedelta(minutes=55) <= C.utc(q["observed_at_utc"]) <= when]
                    if saved:
                        old, _ = market.answer(view.root, fixture, when, MARKET, until=lock + C.PRICE_LEAD)
                        if not old:
                            blind.append(fid)
            print("PRICE", day, at.isoformat(), len(fixtures), refused, dict(counts),
                  "eligible", usable, "receipt blind spots", blind, flush=True)


def common_cutoff():
    """Sample cutoff after the training freeze, evaluated even if some results are pending."""
    day = "2026-12-31"
    at = C.midnight(day) + timedelta(minutes=36)
    assert at > C.utc(SETTINGS["training_cutoff"])
    _, games, reports, _ = selection.ask_all(ROOT, day, lambda: at)
    rows, excluded = selection.rows_of(games, reports, SETTINGS)
    print("POST-FIT", at, len(games), len(rows), Counter(x["why"] for x in excluded),
          {k: r.get("error") for k, r in reports.items()})
    scores = results.Scores(ROOT, C.utc(C.read(ROOT / "v68/agents/pair-selection.json")["finished"]))
    found = [scores.of(r["fixture"], at) for r in rows]
    print("RESULTS", Counter(x[0] for x in found))
    full = [i for i, r in enumerate(rows) if r["engines"]["V65"] and r["engines"]["V66"]
            and r["engines"]["V65"]["parts"]["V64"]
            and C.utc(r["fixture"]["kickoff_utc"]) >= at+C.LAST_LOCK+C.PRICE_LEAD]
    if len(full) < 2:
        return
    q = [r["engines"] for r in rows]
    arms = variants(*[np.array([q[i][k]["grid"] for i in full]) for k in C.ENGINES],
                    np.array([q[i]["V65"]["parts"]["V64"] for i in full]),
                    np.array([q[i]["V67"]["parts"]["bookmakers"] for i in full]),
                    np.array([rows[i]["grid"] for i in full]), SETTINGS["weights"]["V65"] / (1-SETTINGS["weights"]["V66"]))
    for name, grids in arms.items():
        pairs, _ = M.best_pairs(grids, [selection.teams(rows[i]) for i in full])
        if pairs:
            _, _, i, j = pairs[0]
            actual = [found[full[k]] for k in (i, j)]
            lines = M.write(grids[i], grids[j], "B", floor=C.LEAST)
            hit = (tuple(tuple(x[1]) for x in actual) in {r[1:] for r in lines}
                   if lines and all(x[0] == "finished" for x in actual) else None)
            print("COMMON", name, len(full), [rows[full[k]]["fixture"]["fixture_id"] for k in (i, j)], actual, hit)
            if name == "V68":
                print("MATCHES", [selection.named(rows[full[k]]["fixture"]) for k in (i, j)])
                for rule in ("A", "B", "H"):
                    five = M.write(grids[i], grids[j], rule, keep=SETTINGS["lines"]["keep"], floor=C.LEAST)
                    if five:
                        landed = (tuple(tuple(x[1]) for x in actual) in {r[1:] for r in five}
                                  if all(x[0] == "finished" for x in actual) else None)
                        print("LINES", rule, M.D.text(five), round(sum(r[0] for r in five), 6),
                              "shared result A/B", M.X.dependency(five), "hit", landed)


def variants(a, b, c, v64, books, base, w):
    return {"V68": base, "V67": c, "V67+V64": .5*(c+v64), "books+V64": .5*(books+v64),
            "no V66": w*a+(1-w)*c, "market": books, "V64": v64}


if __name__ == "__main__":
    inventory()
    common_cutoff()
