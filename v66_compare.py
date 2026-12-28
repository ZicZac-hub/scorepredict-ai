"""Separate offline evaluator. Compare sealed records at their own timestamps only."""

from datetime import datetime
from pathlib import Path
from collections import defaultdict
import numpy as np
from v66_study import finals, label, measure, stats
from v66_data import UTC, read, save, utc, history, known, lists, slate, digest
from v66_model import Fit, fold, joint


def comparison(root, now):
    obs, _ = history(root, now)
    results = finals(root, obs, now.timestamp())
    snaps, _ = lists(root, True)
    table = []
    scores = defaultdict(list)
    for path in sorted(
        (root / "zz_agents" / "exact_five_big" / "decisions").glob("*.json")
    ):
        r = read(path)
        if r.get("prediction_engine") not in ("V63", "V65") or r["status"] != "frozen":
            continue
        if (
            digest({k: v for k, v in r.items() if k != "record_sha256"})
            != r["record_sha256"]
        ):
            raise ValueError("invalid reference")
        cut = utc(r["cutoff"]).timestamp()
        raw = slate(snaps, cut)
        ids = [int(x["fixture"]["fixture_id"]) for x in r["legs"]]
        if any(
            i not in raw
            or raw[i]["status"] != "NS"
            or raw[i]["ko"] <= utc(r["issued"]).timestamp()
            for i in ids
        ):
            continue
        fs = [raw[i] for i in ids]
        if not all(
            g["ko"] == utc(l["fixture"]["kickoff_utc"]).timestamp()
            and [g["h"], g["a"]]
            == [int(l["fixture"][s + "_team_id"]) for s in ("home", "away")]
            for g, l in zip(fs, r["legs"])
        ):
            continue
        fit = Fit(known(obs, cut), cut)
        arms = {
            "V66": [fold(fit.matrix(f)) for f in fs],
            "V63": [np.asarray(l["grid"]) for l in r.get("v63_reference", r)["legs"]],
        }
        if r["prediction_engine"] == "V65":
            arms["V65"] = [np.asarray(l["grid"]) for l in r["legs"]]
        shadow = read(root / "v64" / "matched" / "official" / path.name, {}).get(
            "forecast"
        )
        if (
            shadow
            and shadow["cutoff"] == r["cutoff"]
            and ids == [int(l["fixture"]["fixture_id"]) for l in shadow["legs"]]
            and utc(shadow["made"]).timestamp() < min(f["ko"] for f in fs)
        ):
            arms["V64"] = [np.asarray(l["grid"]) for l in shadow["legs"]]
        actual = [label(g, results) for g in fs]
        row = dict(day=r["day"], cutoff=r["cutoff"], ids=ids, actual=actual, hits={})
        for arm, qs in arms.items():
            for q, s in zip(qs, actual):
                if s:
                    scores[arm].append(measure(q, s))
            row["hits"][arm] = (
                None
                if None in actual
                else any(
                    line[:2] == [f"{x}-{y}" for x, y in actual] for line in joint(*qs)
                )
            )
        table.append(row)
    return dict(matched=table, scores={k: stats(v) for k, v in scores.items()})


if __name__ == "__main__":
    data = comparison(Path("data"), datetime.now(UTC))
    print(data)
    save(Path("research/v66/matched.json"), data)
