"""Compare actual prices available 14 minutes before midnight and at midnight.

Only matches known at both times count. Both sets of quotes must last through
the same writing deadline. This measures market coverage, not V68's hit rate.
No provider requests and no writing of files.
"""
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import v67_market as market
import v67_results as results
import v67_select as fixtures
import v68_collect as collector
import v68_config as C
import v68_engines as engines
import v68_math as math
from v68_view import View


def evaluate(rows, found, at):
    grids = [x[1] for x in rows]
    teams = [(x[0]["home_team_id"], x[0]["away_team_id"]) for x in rows]
    pairs, _ = math.best_pairs(grids, teams)
    if not pairs:
        return "no pair"
    _, _, i, j = pairs[0]
    lines = math.write(grids[i], grids[j], "B", floor=C.LEAST)
    if not lines:
        return "no lines"
    outcomes = [found.of(rows[k][0], at) for k in (i, j)]
    if not all(state == "finished" for state, _ in outcomes):
        return "ungraded"
    hit = tuple(tuple(s) for _, s in outcomes) in {r[1:] for r in lines}
    return "hit" if hit else "miss"


def main():
    root = Path("data")
    latest = C.utc(C.read(root / "v68/agents/pair-selection.json")["finished"])
    scored = results.Scores(root, latest)
    settings = C.read(root / "v67/market.json")
    with View(root) as v:
        for n in range(21, 32):
            day = f"2026-12-{n}"
            lock = C.midnight(day)
            if lock > latest:
                continue
            before = lock - collector.BEFORE
            earlier = {f["id"]: fixtures.wide(f) for f in engines.Moment(v.root, before).matches(day)[0]}
            pool = [fixtures.wide(f) for f in engines.Moment(v.root, lock).matches(day)[0]
                    if f["id"] in earlier and fixtures.same_fixture(earlier[f["id"]], fixtures.wide(f))
                    and C.stamp(f["ko"]) >= lock + C.LAST_LOCK + C.PRICE_LEAD]
            control, extended, current = [], [], []
            stale, gains = Counter(), []
            for f in pool:
                fid = f["fixture_id"]
                old, why = market.answer(v.root, f, before, settings, until=lock + C.PRICE_LEAD)
                latest_price, _ = market.answer(v.root, f, lock, settings, until=lock + C.PRICE_LEAD)
                if old is None:
                    # Emulate the old filename check using only files already present.
                    receipts = [C.utc(q["observed_at_utc"]) for q in market.quotes(v.root, fid)]
                    if any(lock - collector.OLD <= t <= before for t in receipts):
                        stale[why] += 1
                if latest_price:
                    current.append((f, latest_price["grid"]))
                    if old:
                        control.append((f, latest_price["grid"]))
                    else:
                        gains.append(fid)
                if old:
                    extended.append((f, old["grid"]))
            print("LOCK", day, len(pool), "before", len(extended), "still valid", len(control),
                  "now", len(current), "added", gains, "blind", dict(stale),
                  "fixed market then wider", evaluate(control, scored, lock), evaluate(current, scored, lock))
        # All candidates and refusal reasons for the next eligible preview.
        start = C.FIRST_DAY
        at = C.utc(C.read(root / "v68/outlook" / f"{start}.json")["at"])
        m = engines.Moment(v.root, at)
        opened, exclusions, _ = m.matches(start)
        print("PREVIEW", at.isoformat(), exclusions)
        for f in opened:
            row = fixtures.wide(f)
            price, why = market.answer(v.root, row, at, settings, until=at+C.PRICE_LEAD)
            reason = m.football.answer(f)[1]
            print("MATCH", row["fixture_id"], row["home_team"], "vs", row["away_team"],
                  why or f'{len(price["lists"])} books', reason or "history OK")


if __name__ == "__main__":
    main()
