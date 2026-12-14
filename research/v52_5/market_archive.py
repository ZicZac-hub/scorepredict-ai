"""Reproduce the market reconstruction matched archive diagnostic.

Run from the repository root with python -m research.v52_5.market_archive.
"""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

import numpy as np

import v47_pro_five as V
import v52_live as L
from v52_5_market import reconstruct
from v52_5_prematch import load_settled
from v52_5_shadow import actual_joint, coverage, explicit_grid, top_five

CLOCK = "2026-12-13T22:05:00+00:00"
SOURCE_COMMIT = "ea7ea2a364a14246c30020efe5da6df5e6783652"
FLOOR = 1e-12
SEEDS = ("market", "v52")
BASELINES = ("market", "v51", "v52")
FAVOURITE_SCORES = ((2, 0), (3, 0), (4, 0), (2, 1), (3, 1), (4, 1), (3, 2))
MARGIN_GROUPS = ("win_by_1", "win_by_2", "win_by_3", "win_by_4_plus", "fail_to_win", "clean_sheet")


def score_metrics(q, actual):
    predicted = tuple(int(x) for x in np.unravel_index(q.argmax(), q.shape))
    h, a = np.indices(q.shape)
    difference = h - a
    wdl = np.array([q[difference > 0].sum(), q[difference == 0].sum(), q[difference < 0].sum()])
    actual_wdl = int(1 - np.sign(actual[0] - actual[1]))
    observed_probability = q[actual]
    return {
        "log_loss": float(-np.log(max(observed_probability, FLOOR))),
        "score_brier": float(1 - 2 * observed_probability + (q ** 2).sum()),
        "wdl_accuracy": int(wdl.argmax() == actual_wdl),
        "score_hit": int(predicted == actual),
        "top_probability": float(q[predicted]),
        "four_plus_probability": float(q[h + a >= 4].sum()),
        "low_score_probability": float(q[h + a <= 2].sum()),
        "expected_total": float(((h + a) * q).sum()),
        "wdl_log_loss": float(-np.log(max(wdl[actual_wdl], FLOOR))),
        "modal_low_score": int(sum(predicted) <= 2),
        "modal_high_score": int(sum(predicted) >= 4),
        "modal": f"{predicted[0]}-{predicted[1]}",
    }


def favourite_metrics(q, actual, away):
    oriented, observed = (q.T, actual[::-1]) if away else (q, actual)
    h, a = np.indices(oriented.shape)
    difference = h - a
    real_diff = observed[0] - observed[1]
    masks = (difference == 1, difference == 2, difference == 3, difference >= 4, difference <= 0, a == 0)
    observed_groups = (real_diff == 1, real_diff == 2, real_diff == 3, real_diff >= 4,
                       real_diff <= 0, observed[1] == 0)
    probabilities = {group: float(oriented[mask].sum()) for group, mask in zip(MARGIN_GROUPS, masks, strict=True)}
    events = dict(zip(MARGIN_GROUPS, map(int, observed_groups), strict=True))
    probabilities.update({f"{h}-{a}": float(oriented[h, a]) for h, a in FAVOURITE_SCORES})
    events.update({f"{h}-{a}": int(observed == (h, a)) for h, a in FAVOURITE_SCORES})
    return {"probabilities": probabilities, "observed": events,
            "brier": {key: (value - events[key]) ** 2 for key, value in probabilities.items()}}


def _average(rows):
    return {key: float(np.mean([row[key] for row in rows])) for key in rows[0]} if rows else {}


def _reconstructed(root, fixture, cutoff, grids):
    for seed in SEEDS:
        q, info = reconstruct(root, fixture, cutoff, grids[seed])
        yield f"{seed}_reconstructed", q, info


def _official_pairs(root, clock, finals):
    official, invalid = L.grade_doubles(root, clock, finals)
    pairs = []
    for row in official:
        if row["status"] != "verified":
            continue
        record = json.loads((root / V.OUT_NAME / L.SET_DIR / f"{row['day']}.json").read_text())
        actual = [tuple(map(int, score.split("-"))) for score in row["actual_scores"]]
        grids, notes = defaultdict(list), defaultdict(list)
        for leg in record["fixtures"]:
            leg_grids = {name: np.asarray(leg[f"{name}_grid"]) for name in BASELINES}
            for name, q in leg_grids.items():
                grids[name].append(explicit_grid(q / q.sum()))
            for model, q, info in _reconstructed(root, leg, record["decision_cutoff_utc"], leg_grids):
                if info["status"] == "reconstructed":
                    grids[model].append(explicit_grid(q))
                    notes[model].append({"fixture_id": leg["fixture_id"],
                                         "applied_markets": info["applied_markets"],
                                         "market_hashes": [item["record_sha256"] for item in info["sources"]]})
        arms = {}
        for model, pair in grids.items():
            if len(pair) == 2:
                lines = top_five(*pair)
                arms[model] = {"five": lines, "coverage": coverage(lines),
                               "hit": any(list(line[:2]) == actual for line in lines),
                               "actual_score": actual_joint(*pair, *actual), "market_evidence": notes.get(model)}
        pairs.append({"sydney_date": row["day"], "official": row["five"],
                      "fixture_ids": [leg["fixture_id"] for leg in record["fixtures"]], "arms": arms})
    return {"valid_pairs": len(official), "invalid": invalid, "pairs": pairs}


def diagnostic(root, clock):
    finals = V._results(root)
    archive, provenance = load_settled(root, clock, before_day="2027-01-15", finals=finals)
    exclusions, statuses = Counter(), Counter()
    seen, observations, scores_by_model, strong_by_model = set(), [], defaultdict(list), defaultdict(list)
    days = defaultdict(lambda: defaultdict(list))
    hashes_by_fixture = {}

    for row in archive:
        actual, day, fid = row["actual"], row["day"], row["fixture_id"]
        if max(actual) >= 10:
            exclusions["observed_folded_tail"] += 1
            continue
        source = root / V.OUT_NAME / L.GAME_DIR / day / f"{fid}.json"
        fixture = json.loads(source.read_text())["fixture"]
        grids = row["grids"].copy()
        info_by_model = {}
        for model, q, info in _reconstructed(root, fixture, row["cutoff_utc"], grids):
            statuses[f"{model}_{info['status']}"] += 1
            if info["status"] != "reconstructed":
                break
            statuses[f"{model}_optional_conflicts"] += bool(info["inconsistent_optional_markets"])
            grids[model], info_by_model[model] = q, info
        else:
            seen.add(day)
            observations.append({"goals_at_most_two": sum(actual) <= 2, "goals_four_plus": sum(actual) >= 4,
                                 "actual_total": sum(actual)})
            hashes_by_fixture[fid] = {
                "baseline_lock_sha256": row["record_sha256"],
                "market_packets_sha256": [item["record_sha256"]
                                          for item in info_by_model["market_reconstructed"]["sources"]],
            }
            home, away = np.tril(grids["v52"], -1).sum(), np.triu(grids["v52"], 1).sum()
            for model, q in grids.items():
                metrics = score_metrics(q, actual)
                scores_by_model[model].append(metrics)
                days[day][model].append(metrics["log_loss"])
                if max(home, away) >= .60:
                    strong_by_model[model].append((metrics["score_hit"], favourite_metrics(q, actual, away > home)))
            continue
        exclusions["market_evidence_insufficient"] += 1

    report = {
        "as_of_utc": clock.isoformat(), "source_commit": SOURCE_COMMIT, "analysis": "exploratory",
        "evidence": "Authenticated V52 locks and timestamped API-Football odds. The same two Sydney days "
                    "were visible when the method was designed. The reconstruction fits market prices only. ",
        "log_loss_probability_floor": FLOOR, "archive_provenance": provenance,
        "market_reconstruction_status": dict(statuses), "additional_exclusions": dict(exclusions),
        "matched_games": len(observations), "matched_sydney_days": sorted(seen),
        "observed": _average(observations), "source_hashes": hashes_by_fixture, "models": {},
        "per_day_log_loss": {day: {model: {"fixtures": len(values), "log_loss": float(np.mean(values))}
                                   for model, values in by_model.items()} for day, by_model in days.items()},
        "official_pair_diagnostics": _official_pairs(root, clock, finals),
    }
    for model, rows in scores_by_model.items():
        strong = strong_by_model[model]
        model_summary = {
            **_average([{key: value for key, value in r.items() if key != "modal"} for r in rows]),
            "modal_scores": dict(Counter(row["modal"] for row in rows)),
            "strong_favourites": len(strong), "strong_favourite_exact_hits": sum(hit for hit, _ in strong),
        }
        for metric in ("probabilities", "observed", "brier"):
            model_summary[f"strong_favourite_{metric}"] = _average([row[metric] for _, row in strong])
        report["models"][model] = model_summary
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=Path("data"))
    cli.add_argument("--as-of", default=CLOCK)
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    report = json.dumps(diagnostic(args.root, V.utc(args.as_of)), allow_nan=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report, end="")


if __name__ == "__main__":
    main()
