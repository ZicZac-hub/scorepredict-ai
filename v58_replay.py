"""Offline policy replay. No live writes, fitting or access to results during selection."""
from collections import Counter
from pathlib import Path
from functools import partial

import v56_double as world
import v57_big_five as big

V = world.V


def picks(root, day):
    # Simulate a check 25 minutes before each recorded kickoff. Only earlier
    # receipts can enter a grid. Keep the first eligible lock per policy.
    times = set()
    for path in (root / V.OUT_NAME / "v52_game_sets" / day).glob("*.json"):
        try:
            rec = world.read(path)
            ko = V.utc(rec["fixture"]["kickoff_utc"])
            if V.sydney_day(ko) == day and world.slate.intact(rec) and rec["prospective"] is True:
                times.add(ko - 25 * world.MINUTE)
        except world.BAD:
            continue
    chosen = {}
    for now in sorted(times):
        legs, _ = world.scan(root, now, day, 0.)
        if len(legs) < 2:
            continue
        ids = {str(r["fixture"]["fixture_id"]) for _, r in big.candidates(root, now, day)}
        for name, pool, rank in (
            ("big", [x for x in legs if str(x[1]["fixture"]["fixture_id"]) in ids], big.rank),
            ("world", legs, world.rank),
            ("both_XI", [x for x in legs if x[1]["lineup"]], world.rank),
            ("world_last_call", legs, partial(world.rank, shadow=True)),
        ):
            if name in chosen:
                continue
            best, _ = rank(pool, now)
            if best:
                chosen[name] = (now, best)
    return chosen


def report(root, as_of):
    days = sorted(p.name for p in (root / V.OUT_NAME / "v52_game_sets").iterdir()
                  if p.is_dir() and p.name < V.sydney_day(as_of))
    selected = {day: picks(root, day) for day in days}
    finals = V._results(root)
    for name in ("big", "world", "both_XI", "world_last_call"):
        counts = Counter()
        wins = []
        expected = brier = 0.
        for day, choices in selected.items():
            if name not in choices:
                counts["no_selection"] += 1
                continue
            when, pick = choices[name]
            states = [world.settle.leg_state(root, leg["fixture"], when.isoformat(), finals, as_of)
                      for leg in pick["legs"]]
            status = world.settle.pair_state(states)
            counts[status] += 1
            if status == "verified":
                scores = [s["score"] for s in states]
                hit = scores in pick["lines"]
                counts["hits"] += int(hit)
                expected += pick["coverage"]
                brier += (hit - pick["coverage"])**2
                if hit:
                    wins.append(dict(day=day, teams=[[x["fixture"]["home_team"], x["fixture"]["away_team"]]
                                                     for x in pick["legs"]], scores=scores, line=pick["lines"].index(scores)+1))
                if not hit:
                    missing = sum(s not in {line[i] for line in pick["lines"]} for i, s in enumerate(scores))
                    counts[("wrong_pair", "one_missing", "both_missing")[missing]] += 1
        yield dict(policy=name, days=len(days), winning_lines=wins, **counts, expected=round(expected, 3),
                   brier=round(brier/counts["verified"], 4) if counts["verified"] else None)


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", required=True, help="ISO timestamp with UTC offset")
    args = parser.parse_args()
    print(json.dumps(list(report(Path("data"), V.utc(args.as_of))), indent=2))
