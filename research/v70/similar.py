"""Builds ``v70_similar.npz``: the two goal rates, the league and the day of every past match the correction was fitted on. No score is in it.

    python research/v70/similar.py --matches .../data/Matches.csv

V70's page and records use it to say how many past matches looked like the ones on a card. It changes no forecast and no pick.
The data set is Club Football Match Data (xgabora, MIT licence), up to 3 September 2026. It has no league of Algeria, Egypt, Morocco, South Africa
or Tunisia.
"""
import argparse
import hashlib
from pathlib import Path
import sys

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO), str(Path(__file__).resolve().parent)]

# The data set's letters to the provider's league numbers
LEAGUES = {"E0": 39, "E1": 40, "E2": 41, "E3": 42, "EC": 43, "SC0": 179, "SC1": 180, "SC2": 183, "SC3": 184, "SP1": 140, "SP2": 141, "I1": 135, "I2": 136, "D1": 78, "D2": 79, "F1": 61, "F2": 62, "N1": 88, "P1": 94, "B1": 144, "T1": 203, "G1": 197,
           "ARG": 128, "USA": 253, "BRA": 71, "JAP": 98, "MEX": 262, "ROM": 283, "POL": 106, "SWE": 113, "NOR": 103, "RUS": 235, "DEN": 119, "CHN": 169, "IRL": 357, "FIN": 244, "AUT": 218, "SUI": 207}


def build(path, out):
    import pandas as pd
    from study import load, log_rates
    d, good = load(path)
    d = d[good]
    rates = np.exp(log_rates(d))
    days = (pd.to_datetime(d["MatchDate"]) - pd.Timestamp("2000-01-01")).dt.days.to_numpy()
    league = d["Division"].map(LEAGUES).to_numpy()
    o = np.lexsort((days, league, rates[:, 1], rates[:, 0]))
    np.savez_compressed(out, rates=np.round(rates[o]*1e4).astype(np.uint16), league=league[o].astype(np.uint16), day=days[o].astype(np.uint16))
    print(len(d), "matches", hashlib.sha256(Path(out).read_bytes()).hexdigest())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--matches", required=True)
    p.add_argument("--out", default=str(REPO/"v70_similar.npz"))
    a = p.parse_args()
    build(a.matches, a.out)
