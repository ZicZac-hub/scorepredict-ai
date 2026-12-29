"""Reproduce the December benchmark and the daily replay. No provider calls or writes to live data."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

import replay as Y
import asof
import v65_train
import v67_agents as A
import v67_config as C
import v67_diversification as D
import v67_market as K
import v67_math as X
import v67_results as R
import v67_worker as W


def report(name, items):
    print(name, json.dumps(D.summary(items), sort_keys=True), flush=True)


def benchmark(root, foot):
    """As in repair.engines, pair by kickoff within Sydney day, without reusing a match."""
    rates = foot.forecast()
    settings = C.settings(root)
    matches, _, _ = v65_train.components(root)
    by_day = {}
    for row in matches.rows:
        fid, ko = int(row["id"]), row["kickoff"]
        day = C.sydney_day(ko)
        if day > "2026-12-28" or fid not in foot.at or not np.isfinite(rates[foot.at[fid]]).all():
            continue
        market, _ = K.answer(root, {"fixture_id": str(fid), "kickoff_utc": ko.isoformat()},
                             ko - timedelta(hours=1), settings["market"])
        if market:
            i = foot.at[fid]
            f = Y.grids(rates[i:i+1])[0]
            q, _ = X.combine(f, market["grid"], market["quoted"], settings["weights"]["bookmaker"])
            by_day.setdefault(day, []).append((q, X.text(tuple(map(int, row["score"]))), foot.rows[i][3:5]))
    pairs = []
    for day, rows in sorted(by_day.items()):
        for a, b in zip(rows[::2], rows[1::2]):
            if len({*a[2], *b[2]}) == 4:
                got = D.trial(a[0], b[0])
                if got:
                    pairs.append((got, [a[1], b[1]]))
    print("benchmark days", len(by_day), "matches", sum(map(len, by_day.values())))
    report("DISJOINT", pairs)


def daily(root, work):
    """Run the existing receipt-time simulation. On lock passes run the other eight workers too."""
    coefficients, _ = asof.fitted(root, work, asof.FIRST)
    place = asof.stage(root, work / "asof", coefficients)
    until = C.midnight("2026-12-29")
    seen, counts, runner = set(), dict.fromkeys(A.AGENTS, 0), W.run

    def follow(root, clock, env, only):
        states, after = runner(root, clock, env, only=only)
        days = {p.stem for p in (C.folder(root) / "decisions").glob("*.json")}
        if days - seen:
            extra, _ = runner(root, clock, env, only=[a for a in A.AGENTS if a not in states])
            states.update(extra)
            for name, state in states.items():
                if state["status"] == "successful":
                    counts[name] += 1
            seen.update(days)
        return states, after

    with patch.object(W, "run", follow):
        asof.played(place, asof.FIRST, until)
    print("HISTORICAL AGENTS", counts)
    results = R.Scores(place, datetime.now(timezone.utc))
    pairs = []
    for path in sorted((C.folder(place) / "decisions").glob("*.json")):
        if path.stem > "2026-12-28":
            continue
        rec = C.read(path)
        private = R.lock_file(place, rec)
        assert C.intact(private) and private["adaptive"]["baseline"] == rec["lines"]
        grade = R.outcome(rec, results)
        if grade["state"] in R.DONE:
            pairs.append((private["adaptive"], grade["scores"]))
    report("DAILY", pairs)


def live(root, work):
    """Rehearse all workers against the checkout, with no provider credentials and no writes to the checkout."""
    import shutil
    place = work / "live"
    place.mkdir()
    for item in root.iterdir():
        if item.name != C.DIR:
            (place / item.name).symlink_to(item.resolve())
    shutil.copytree(C.folder(root), C.folder(place))
    states, _ = W.run(place, env={}, only=A.AGENTS)
    print("LIVE SNAPSHOT AGENTS", {k: v["status"] for k, v in states.items()})
    assert len(states) == 10 and all(v["status"] == "successful" for v in states.values()), states
    for path in sorted((C.folder(root) / "decisions").glob("*.json"))[-2:]:
        rec = C.read(path)
        assert C.intact(rec)
        print("LOCK SIMULATION ONLY", path.stem, D.trial(*(m["grid"] for m in rec["matches"])))


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    parent = Path(sys.argv[2])
    parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=parent) as directory:
        work = Path(directory)
        live(root, work)
        benchmark(root, Y.Football(root, work))
        daily(root, work)
