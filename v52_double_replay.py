"""Read-only development replay of the double calibration on retained V52 grids.

Run with python v52_double_replay.py 2026-12-16T19:20:37Z at the original
data revision. This evaluates the same two official matches on each day, with
no hindsight reselection and no writes to the prediction or approval records.
"""
from datetime import timedelta
import json
from pathlib import Path

import numpy as np

import v52_live as live
import v52_xg_totals as XT
import v52_score_shape as shape
import v52_5_strength_shape as strength
import v52_7_monitor as monitor
import v52_double_calibration as double

V = live.V


def _scores(rows, fit=None):
    ratios = strength.fit(fit)[0] if fit else None
    losses, briers = [], []
    for _, q, y in rows:
        p = strength.apply(q, ratios) if ratios is not None else q
        losses.append(-np.log(max(float(p[y]), 1e-12)))
        briers.append(1 + float(np.sum(p*p)) - 2*float(p[y]))
    if not losses:
        return None
    return {"log_loss": float(np.mean(losses)), "brier": float(np.mean(briers))}


def replay(root, as_of):
    as_of = V.utc(as_of)
    tomorrow = (as_of.astimezone(V.SYDNEY).date() + timedelta(days=1)).isoformat()
    if tomorrow >= "2027-01-15":
        raise ValueError("outside_development_window")
    finals = V._results(root)

    def samples(day, lock):
        graded = live.E.grade_games(root, lock, finals, from_day="0000")
        return shape.training_rows(graded, finals, day, lock, V.utc, with_source=True)

    data = samples(tomorrow, as_of)
    selected = [(row, t) for row, rec, t in data if double.exclusion(rec) is None]
    train, valid, split = strength.split_history([row for row, _ in selected],
                                                available=[t for _, t in selected])
    report = {"as_of": as_of.isoformat(), "research_only": True, "promotion_allowed": False,
              "all_games": len(data), "eligible": len(selected), "fit": len(train),
              "validation": len(valid), "split": split, "same_pair_replay": []}
    report["xg_totals_development_only"] = XT.game_scores(data, replay_root=root)
    if len(train) >= strength.MIN_FIT and valid:
        broad = [row for row, _, t in data if row[0] < split["validation_from"]
                 and t < V.utc(split["fit_before_utc"])]
        report["development_only"] = {"v52": _scores(valid), "all_games_fit": _scores(valid, broad),
                                      "double_eligible_fit": _scores(valid, train)}

    pairs, invalid = live.grade_doubles(root, as_of, finals)
    report["invalid_records"] = invalid
    for item in pairs:
        day = item["day"]
        if day >= tomorrow:
            continue
        path = Path(root) / V.OUT_NAME / live.SET_DIR / f"{day}.json"
        rec = json.loads(path.read_text())
        lock = V.utc(item["decision_cutoff_utc"])
        issued = V.utc(rec["predicted_at_utc"])
        if issued > as_of:
            continue
        first = min(V.utc(f["kickoff_utc"]) for f in rec["fixtures"])
        if (not monitor.public_record(rec, item) or lock != first-timedelta(minutes=60)
                or not lock <= issued <= lock + timedelta(minutes=rec["grace_minutes"])):
            raise ValueError(f"invalid_official_lock_{day}")
        prior = [row for row, r, _ in samples(day, lock) if double.exclusion(r) is None]
        study = double.study(prior, *(leg["v52_grid"] for leg in rec["fixtures"]))
        observation = {"day": day, "training_games": len(prior), "status": item["status"],
                       "available": bool(study), "official_hit": None, "study_hit": None}
        # A correction can replace goals in the current index while retaining
        # the original receipt time. Never grade such a score before it arrived.
        if item["status"] == "verified":
            for leg in rec["fixtures"]:
                result = finals[("API-Football", str(leg["fixture_id"]))]
                if (not result.get("verified_at_utc") or
                        (result.get("corrected_at_utc") and V.utc(result["corrected_at_utc"]) > as_of)):
                    observation["status"] = "unavailable_as_of"
        if study and observation["status"] == "verified":
            observation.update(official_hit=item["five"]["hit"],
                               study_hit=list(item["actual_scores"]) in study["five"])
        if observation["status"] == "verified":
            alternate = XT.pair(root, rec["fixtures"], lock)
            if alternate:
                observation["xg_totals_replay"] = {
                    "official_hit": item["five"]["hit"],
                    "alternate_hit": list(item["actual_scores"]) in alternate["five"],
                    "changed_lines": len(set(map(tuple, alternate["five"])) -
                                         {(r["score1"], r["score2"]) for r in rec["five"]["lines"]})}
        report["same_pair_replay"].append(observation)
    return report


if __name__ == "__main__":
    import sys
    print(json.dumps(replay(V.ROOT, sys.argv[1]), indent=2, allow_nan=False))
