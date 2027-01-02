"""Builds ``v70_leagues.json``: how often each league's matches really ended in a draw, against what V70's own score tables said.

    python research/v70/league_draws.py --matches .../data/Matches.csv

Only for the separately logged comparison "league draws" (``v70_compare``). It changes no forecast and no pick. The last three years up to
3 September 2026, pulled towards 1 as if 300 more matches had been exactly as expected. The correction itself was fitted on the same matches, so this
looks a little better than it is. What counts is how it does on future matches.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO), str(Path(__file__).resolve().parent)]
FIRST, PULL = "2023-09-04", 300.

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--matches", required=True)
    a = p.parse_args()
    import v70_model as M
    from similar import LEAGUES
    from study import load, log_rates
    d, good = load(a.matches)
    d = d[good & (d["MatchDate"] >= FIRST)]
    q = M.from_logs(log_rates(d), M.shape())
    said, real, league = np.trace(q, axis1=1, axis2=2), (d["FTHome"] == d["FTAway"]).to_numpy(), d["Division"].map(LEAGUES).to_numpy()
    out = {str(n): {"matches": int((league == n).sum()), "draws": int(real[league == n].sum()), "expected": round(float(said[league == n].sum()), 2), "factor": round(float((real[league == n].sum() + PULL*said.mean())/(said[league == n].sum() + PULL*said.mean())), 4)} for n in sorted(set(league.tolist()))}
    (REPO/"v70_leagues.json").write_text(json.dumps({"version": "v70-league-draws-1", "from": FIRST, "to": str(d["MatchDate"].max()), "pull": PULL, "leagues": out}, indent=1) + "\n", encoding="utf-8")
    print(len(d), {k: v["factor"] for k, v in out.items()})
