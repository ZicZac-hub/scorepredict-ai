"""Write-once prospective research at the official V52 decision cutoff.

The official pair is the matched control. A separate slate comparison uses the
same decision instant and retains eligible 2–0 / 0–2 modal fixtures.
"""

import argparse
from collections import Counter
from datetime import date, timedelta
import json
from math import log
from pathlib import Path

import numpy as np

import v47_pro_five as archive
import v50_big_games as eligibility
import v51_settle as settle
import v52_5_shadow as model
import website_routing

FOLDER = "v52_5_shadow"
ARM = "conditional_margin_same_pair"
DAILY_ARM = "conditional_margin_inclusive_slate"
MARKET_ARM = "reconstructed_market_same_pair"
SEALED_START = date(2027, 1, 15)
SEALED_END = date(2027, 7, 15)


def _path(root, day):
    return Path(root) / archive.OUT_NAME / FOLDER / "decisions" / f"{day}.json"


def _write(path, body):
    record = {**body, "record_sha256": archive.digest(body)}
    return archive._once(path, record)


def _score(value):
    return tuple(int(x) for x in value.split("-"))


def sealed_day(day):
    return SEALED_START <= date.fromisoformat(day) < SEALED_END


def _five(lines):
    return [{"score1": f"{a[0]}-{a[1]}", "score2": f"{b[0]}-{b[1]}",
             "joint_probability": p} for a, b, p in lines]


def _arm(fixtures, lines):
    return {"fixture_ids": list(fixtures), "five": _five(lines), "coverage": model.coverage(lines),
            "maximum_repeated_leg_scores": model.concentration(lines)}


def _team_keys(f):
    return frozenset((("id", str(f["home_team_id"])), ("id", str(f["away_team_id"])),
                      ("name", archive._team_key(f["home_team"])), ("name", archive._team_key(f["away_team"]))))


def _completed(official, day):
    legs = settle._intact(official, day)
    if (official.get("status") != "frozen" or not official.get("prospective")
            or official.get("model_identity", {}).get("series") != website_routing.V52_BIG or len(legs) != 2
            or len({str(x["fixture_id"]) for x in legs}) != 2):
        raise ValueError("expected two official V52 legs")
    return legs


def capture(root, slates, day, official, observe, minutes):
    """Freeze inside the official publication window using already-collected data."""
    from v52_5_prematch import load_settled, snapshot

    path = _path(root, day)
    if path.exists():
        return "already_recorded"
    if sealed_day(day):
        return note_outcome(root, day, "excluded_v52_2_sealed_cohort", observe)
    legs = _completed(official, day)
    cutoff = archive.utc(official["decision_cutoff_utc"])
    official_time = archive.utc(official["predicted_at_utc"])
    lead = timedelta(minutes=minutes)
    deadline = cutoff + timedelta(minutes=official["grace_minutes"])
    if not cutoff <= official_time <= archive.utc(observe()) <= deadline:
        return note_outcome(root, day, "outside_publication_window", observe)

    # During and after the sealed cohort, do not train on any of its labels.
    # The archive reader receives the actual as-of time and the day exclusion.
    training, audit = load_settled(root, cutoff, before_day=day, exclude_day=sealed_day)
    training = [x for x in training if all(0 <= score < length - 1 for score, length in
                                           zip(x["actual"], x["grids"]["v52"].shape, strict=True))]
    training_days = len({x["day"] for x in training})
    ready = len(training) >= model.MIN_TRAINING_GAMES and training_days >= model.MIN_TRAINING_DAYS
    ratios = model.fit_margin((x["grids"]["v52"], x["actual"]) for x in training) if ready else {}
    official_ids = [str(x["fixture_id"]) for x in legs]
    official_five = official["five"]["lines"]
    if len({(x["score1"], x["score2"]) for x in official_five}) != 5 or len(official_five) != 5:
        raise ValueError("official pair did not have five distinct scores")

    raw = {}
    candidates = []
    excluded = []
    by_id = {}
    for row in slates.all_rows_at(cutoff):
        forecast = row["forecast"]
        fid = str(forecast["fixture_id"])
        kickoff = archive.utc(forecast["kickoff_utc"])
        if archive.sydney_day(kickoff) != day or kickoff - lead < cutoff:
            continue
        books = (row.get("market") or {}).get("bookmakers") or ()
        if (eligibility.league_id(forecast) not in eligibility.BIG or not row.get("exact_pool", True)
                or len(books) < eligibility.v49.MIN_BOOKS):
            excluded.append({"fixture_id": fid, "reason": "league_pool_or_book_count"})
            continue
        leg = slates.model(row, cutoff)
        if not leg.get("core_evidence"):
            excluded.append({"fixture_id": fid, "reason": "missing_core_evidence",
                             "missing": {key: leg["comps"].get(key) is None for key in ("history", "venue")}})
            continue
        if fid in by_id:
            raise ValueError("duplicate eligible fixture")
        try:
            evidence = snapshot(root, leg, cutoff, slates.weights(cutoff))
        except ValueError as exc:
            excluded.append({"fixture_id": fid, "reason": "unverified_prematch_inputs", "detail": str(exc)})
            continue
        legacy_eligible = eligibility.v49_leg(row)
        raw[fid] = {"fixture": {key: forecast[key] for key in ("home_team_id", "away_team_id",
                                                            "home_team", "away_team")},
                    "fixture_id": fid, "kickoff_utc": kickoff.isoformat(), "evidence": evidence,
                    "v52_folded_grid": np.asarray(leg["matrix"]).tolist(), "v52_eligible": legacy_eligible}
        calibrated = model.apply_margin(leg["matrix"], ratios)
        raw[fid]["challenger_folded_grid"] = calibrated.tolist()
        raw[fid]["v52_challenger_total_variation"] = float(np.abs(calibrated - leg["matrix"]).sum() / 2)
        if fid in official_ids:
            from v52_5_market import reconstruct

            try:
                rebuilt, info = reconstruct(root, forecast, cutoff, evidence["market_grid"])
            except (OSError, ValueError) as exc:
                info = {"status": "invalid_market_inputs", "detail": str(exc)}
            raw[fid]["market_reconstruction"] = info
            if info.get("status") == "reconstructed":
                raw[fid]["reconstructed_market_grid"] = rebuilt.tolist()
        candidate = model.Fixture(fid, kickoff, model.explicit_grid(calibrated), evidence, _team_keys(forecast))
        candidates.append(candidate)
        by_id[fid] = candidate
    if any(fid not in by_id for fid in official_ids):
        return note_outcome(root, day, "official_pair_missing_from_slate", observe, excluded=excluded)

    arms = {"official_arm_e": {"fixture_ids": official_ids, "five": official_five,
                               "coverage": official["five"]["estimated_coverage"]}}
    market_key = "reconstructed_market_grid"
    if all(market_key in raw[fid] for fid in official_ids):
        try:
            lines = model.top_five(*(model.explicit_grid(raw[fid][market_key]) for fid in official_ids))
        except ValueError:
            market_status = "uncertified_score_tail"
        else:
            arms[MARKET_ARM] = _arm(official_ids, lines)
            market_status = "frozen"
    else:
        market_status = "insufficient_market_inputs"
    control = [model.Fixture(x.fixture_id, x.kickoff, model.explicit_grid(raw[x.fixture_id]["v52_folded_grid"]),
                             x.evidence, x.team_keys) for x in candidates]
    inclusive, baseline_pairs = model.select_pair(control, day, cutoff, lead)
    if inclusive:
        _, a, b, lines = inclusive
        arms["v52_inclusive_slate"] = _arm((a.fixture_id, b.fixture_id), lines)
    pairs = []
    status = "insufficient_authenticated_training"
    if ready:
        try:
            lines = model.top_five(*(by_id[fid].grid for fid in official_ids))
            arms[ARM] = _arm(official_ids, lines)
        except ValueError:
            status = "uncertified_matched_score_tail"
        best, pairs = model.select_pair(candidates, day, cutoff, lead)
        if best:
            _, a, b, lines = best
            arms[DAILY_ARM] = _arm((a.fixture_id, b.fixture_id), lines)
        if ARM in arms:
            status = "frozen"
    published = archive.utc(observe())
    if not official_time <= published <= deadline or any(x.kickoff <= published for x in candidates):
        return note_outcome(root, day, "outside_publication_window", observe)
    cohorts = {"training_games": len(training), "training_days": training_days, "loader": audit,
               "cutoff_utc": cutoff.isoformat(),
               "training_rows_sha256": archive.digest([{"day": x["day"], "score": list(x["actual"]),
                                                        "v52_grid": np.asarray(x["grids"]["v52"]).tolist()}
                                                       for x in training]),
               "margin_parameters": [{"stratum": list(k), "ratios": v.tolist()} for k, v in ratios.items()],
               "pseudo_matches": model.PSEUDO_MATCHES}
    record = {"sydney_date": day, "version": model.VERSION, "status": status, "research_only": True,
              "cutoff_utc": cutoff.isoformat(), "predicted_at_utc": published.isoformat(),
              "official_record_sha256": official["record_sha256"], "training": cohorts,
              "slate": raw, "excluded": excluded, "arms": arms, "v52_candidate_pairs": baseline_pairs,
              "challenger_candidate_pairs": pairs,
              "market_status": market_status, "decision_clock": "official_v52_shared_cutoff_snapshot"}
    return status if _write(path, record) else "already_recorded"


def note_outcome(root, day, status, observe, **details):
    published = archive.utc(observe())
    body = {"sydney_date": day, "version": model.VERSION, "status": status, "research_only": True,
            "predicted_at_utc": published.isoformat(), "arms": {}, **details}
    return status if _write(_path(root, day), body) else "already_recorded"


def _summary(q):
    home, away = np.indices(q.shape)
    explicit = model.explicit_grid(q)
    exact_home, exact_away = np.indices(explicit.shape)
    favourite = "home" if explicit[exact_home > exact_away].sum() >= explicit[exact_away > exact_home].sum() else "away"
    return {"favourite": favourite,
            "expected_goals": [float((home * q).sum()), float((away * q).sum())],
            "expected_goals_basis": "folded_grid_lower_bound",
            "margin_probabilities": model.margin_probabilities(explicit, favourite)}


def _outcome(root, record, arm, finals, now):
    raw = [record["slate"][fid] for fid in arm["fixture_ids"]]
    states = [settle.leg_state(root, {**r["fixture"], "fixture_id": r["fixture_id"],
                                    "kickoff_utc": r["kickoff_utc"]}, record["predicted_at_utc"], finals, now)
              for r in raw]
    status = settle.pair_state(states)
    result = {"status": status, "legs": states, "expected_coverage": arm["coverage"]}
    if status != "verified":
        return result
    actual = [s["score"] for s in states]
    hit = any([ln["score1"], ln["score2"]] == actual for ln in arm["five"])
    return {**result, "actual_scores": actual, "hit": hit}


def _available_result(row, now):
    if not row.get("verified_at_utc"):
        return False
    try:
        verified = archive.utc(row["verified_at_utc"])
        corrected = archive.utc(row.get("corrected_at_utc") or row["verified_at_utc"])
        return verified <= corrected <= now
    except (ValueError, TypeError):
        return False


def evaluate(root, now, finals, *, publish=False):
    """Score frozen arms read-only or append one immutable failure receipt."""
    finals = {key: row for key, row in finals.items() if _available_result(row, now)}
    base = Path(root) / archive.OUT_NAME / FOLDER
    tallies = {}
    comparisons = {"matched_same_pair_verified": 0, "matched_hit_difference": 0,
                   "official_clock_slate_verified": 0, "slate_hit_difference": 0}
    decisions = []
    pairs = {name: [] for name in (ARM, MARKET_ARM, "v52_inclusive_slate", DAILY_ARM)}
    invalid = 0
    for path in sorted((base / "decisions").glob("*.json")):
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
            checksum = rec.pop("record_sha256")
            if checksum != archive.digest(rec) or path.stem != rec["sydney_date"]:
                raise ValueError("untrusted decision receipt")
            if archive.utc(rec["predicted_at_utc"]) > now:
                continue
            outcomes = {name: _outcome(root, rec, arm, finals, now) for name, arm in rec["arms"].items()}
        except (OSError, ValueError, KeyError, TypeError):
            invalid += 1
            continue
        decisions.append({"sydney_date": path.stem, "status": rec["status"], "arms": outcomes})
        for name, outcome in outcomes.items():
            bucket = tallies.setdefault(name, {"verified": 0, "hits": 0, "pending": 0,
                                               "void": 0, "expected_hits": 0.0,
                                               "brier_sum": 0.0, "log_loss_sum": 0.0})
            bucket[outcome["status"]] += 1
            if outcome["status"] == "verified":
                hit, p = outcome["hit"], outcome["expected_coverage"]
                bucket["hits"] += hit
                bucket["expected_hits"] += p
                bucket["brier_sum"] += (p - hit) ** 2
                bucket["log_loss_sum"] -= log(max(p if hit else 1 - p, 1e-12))
        official = outcomes.get("official_arm_e", {})
        for name, series in pairs.items():
            arm = outcomes.get(name, {})
            if official.get("status") == arm.get("status") == "verified":
                series.append({"day": path.stem, "control_hit": official["hit"], "challenger_hit": arm["hit"]})
        for arm, count_key, diff_key in ((ARM, "matched_same_pair_verified", "matched_hit_difference"),
                                         (DAILY_ARM, "official_clock_slate_verified", "slate_hit_difference")):
            if official.get("status") == outcomes.get(arm, {}).get("status") == "verified":
                comparisons[count_key] += 1
                comparisons[diff_key] += outcomes[arm]["hit"] - official["hit"]
        if publish:
            for name, outcome in outcomes.items():
                if outcome.get("hit") is not False:
                    continue
                arm = rec["arms"][name]
                raw = [rec["slate"][fid] for fid in arm["fixture_ids"]]
                use_grid = {ARM: "challenger_folded_grid", DAILY_ARM: "challenger_folded_grid",
                            MARKET_ARM: "reconstructed_market_grid"}.get(name, "v52_folded_grid")
                grids = [model.explicit_grid(x[use_grid]) for x in raw]
                actual = [_score(score) for score in outcome["actual_scores"]]
                market = [r["evidence"].get("market_grid") for r in raw]
                report = {"sydney_date": path.stem, "arm": name, "decision_sha256": checksum, "version": rec["version"],
                          "verified_as_of_utc": now.isoformat(), "fixture_ids": arm["fixture_ids"],
                          "observed_goals": [list(s) for s in actual], "five": arm["five"],
                          "actual_model_score": model.actual_joint(*grids, *actual),
                          "actual_market_score": model.actual_joint(*(model.explicit_grid(q) for q in market),
                                                                   *actual) if all(q is not None for q in market) else None,
                          "leg_statistics": [_summary(np.asarray(r[use_grid])) for r in raw],
                          "leg_evidence": [r["evidence"] for r in raw],
                          "other_verified_arms": {k: v["hit"] for k, v in outcomes.items() if v["status"] == "verified"},
                          "failure_scope": "joint_score_outside_frozen_five"}
                _write(base / "failures" / f"{path.stem}_{name}.json", report)
    for bucket in tallies.values():
        verified = bucket["verified"]
        for metric in ("brier", "log_loss"):
            total = bucket.pop(metric + "_sum")
            bucket[metric] = total / verified if verified else None
    return {"invalid_records": invalid, "arms": tallies, "comparisons": comparisons,
            "decision_counts": dict(Counter(day["status"] for day in decisions)),
            "paired_verified_outcomes": pairs, "decisions": decisions}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", default=archive.ROOT, type=Path)
    parser.add_argument("--as-of", required=True, type=archive.utc)
    args = parser.parse_args()
    report = evaluate(args.data_root, args.as_of, archive._results(args.data_root))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
