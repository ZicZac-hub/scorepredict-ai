"""Build the offline V52.4 evidence, development and selection report."""

import argparse
from collections import Counter
from datetime import date, timedelta
import json
from pathlib import Path

import v47_pro_five as v47
import v52_2_replay as archived
import v52_2_research as v522
from v52_3_intelligence import SEALED_START, day_window, utc
import v52_4_evidence as evidence
import v52_4_history as history
import v52_4_inventory as inventory
import v52_4_replay as replay
import v52_4_validation as validation


def _originals(root, rows):
    for row in rows:
        # The legacy data index can contain two versions of a fixture at the
        # rollout boundary. Use only the archive corresponding to its grid.
        version = "v52" if row["v52"] is not None else "v51"
        path = root / v47.OUT_NAME / (version + "_game_sets") / row["day"] / (row["fid"] + ".json")
        rec = archived.read(path)
        if (isinstance(rec, dict) and archived.intact(rec)
                and str(rec["fixture"]["fixture_id"]) == row["fid"]
                and rec["sydney_date"] == row["day"]):
            yield rec


def _frozen_comparison(rows):
    return {
        "all_version_status": "blocked_no_identical_verified_daily_cohort",
        **validation.frozen_reference_calibration(rows),
        "missing": {
            "V52.1": "no retained challenger daily grid series for the measured cohort",
            "V52.2": "conditional and posterior development folds unavailable",
            "V52.3": "offline primitives and archive audit only",
            "V52.4": "no authenticated complete day or confirmed prospective result",
        },
    }


def _corrected_cohort(rows, finals, as_of):
    """Delay corrected labels until confirmed, retaining undated rows for void diagnostics."""
    dated_finals = dict(finals)
    for key, final in finals.items():
        if final.get("corrected_at_utc") is None:
            continue
        try:
            effective = history.result_received_at(final)
        except (KeyError, TypeError, ValueError, AttributeError):
            dated_finals.pop(key)
            continue
        if effective > as_of:
            # The effective archive does not carry all earlier versions.
            dated_finals.pop(key)
        else:
            dated_finals[key] = dict(final, verified_at_utc=effective.isoformat())
    dated_rows = [dict(row, verified=history.result_received_at(dated_finals[key]))
                  for row in rows if (key := ("API-Football", row["fid"])) in dated_finals]
    return dated_rows, dated_finals


def _paired_replay_metrics(baseline, baseline_grades, challenger, challenger_grades):
    """Compare only days where both research arms establish common slate eligibility."""
    left = {d["day"]: validation.replay_metric_row(d, g)
            for d, g in zip(baseline, baseline_grades, strict=True)}
    right = {d["day"]: validation.replay_metric_row(d, g)
             for d, g in zip(challenger, challenger_grades, strict=True)}
    if set(left) != set(right):
        raise ValueError("replay arms must report the same days")
    matched, excluded = [], Counter()
    for day in sorted(left):
        a, b = left[day]["status"], right[day]["status"]
        if "unavailable" in (a, b):
            excluded["unverified_slate_or_decision"] += 1
        elif (a == "ineligible") != (b == "ineligible"):
            excluded["different_eligibility"] += 1
        else:
            matched.append(day)
    return {
        "cohort": "retrospective_research_not_prospective_issuance",
        "matched_days": matched,
        "excluded_days": dict(excluded),
        "baseline": validation.daily_metrics([left[d] for d in matched]),
        "challenger": validation.daily_metrics([right[d] for d in matched]),
        "paired": validation.compare_daily([left[d] for d in matched],
                                           [right[d] for d in matched]),
    }


def run(root, as_of, days):
    root, as_of = Path(root), utc(as_of)
    days = sorted(set(days))
    if as_of >= day_window(SEALED_START)[0] or any(day >= SEALED_START for day in days):
        raise ValueError("development runner is restricted to the pre-seal archive")
    for day in days:
        if date.fromisoformat(day).isoformat() != day:
            raise ValueError("expected an ISO Sydney date")

    receipts = inventory.HistoryArchive(root, as_of)
    rows, finals = _corrected_cohort(*v522.dataset(root, as_of), as_of)
    decisions = [replay.replay_day(root, day, as_of) for day in days]
    settled = [replay.grade_day(root, decision, as_of, finals) for decision in decisions]
    opponent = history.OpponentChallenger(receipts, history.original_results(root, as_of))
    challenger_days = [replay.replay_day(root, day, as_of, grid_for=opponent.replay_grid) for day in days]
    challenger_settled = [replay.grade_day(root, decision, as_of, finals) for decision in challenger_days]
    entries = [validation.replay_metric_row(decision, outcome)
               for decision, outcome in zip(decisions, settled)]
    # Archive visibility is measured separately from the evaluation population.
    # An uncovered day cannot establish a daily issuance or win rate.
    complete = [entry for entry, decision in zip(entries, decisions)
                if decision["completeness"] == "verified_eligible_slate"]
    return {
        "protocol": "v52.4-offline-development",
        "as_of_utc": as_of.isoformat(),
        "promotion_allowed": False,
        "archive_inventory": inventory.inventory(root, as_of, history=receipts),
        "evidence_integrity": evidence.legacy_evidence_inventory(root, before=as_of),
        "model_ablation": history.evaluate(root, as_of, _originals(root, rows), finals, challenger=opponent),
        "version_comparison": _frozen_comparison(rows),
        "calibration": {source: validation.nested_calibration(rows, source=source)
                        for source in ("v51", "v52")},
        "historical_failures": validation.exact_historical_failures(root, as_of, finals),
        "replay": [{"decision": decision, "settlement": outcome}
                   for decision, outcome in zip(decisions, settled)],
        "challenger_replay": [
            {"decision": decision, "settlement": outcome}
            for decision, outcome in zip(challenger_days, challenger_settled)
        ],
        "paired_daily_research": _paired_replay_metrics(decisions, settled, challenger_days, challenger_settled),
        "confirmed_daily_metrics": validation.daily_metrics(complete),
        "archive_only_decision_counts": dict(Counter(decision["status"] for decision in decisions)),
        "sydney_boundaries": {day: replay.window_parity(day) for day in
                              ("2026-04-05", "2026-10-04", "2026-12-12")},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=v47.ROOT)
    parser.add_argument("--as-of", required=True, help="ISO timestamp with an explicit offset")
    parser.add_argument("--day", action="append", help="Sydney development day, repeatable")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--freeze-root", type=Path, help="Separate directory for immutable research decisions")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.is_relative_to(args.root.resolve()):
        parser.error("choose a report path outside the prediction archive")
    as_of = utc(args.as_of)
    sydney_day = date.fromisoformat(v47.sydney_day(as_of))
    days = args.day or [(sydney_day - timedelta(days=i)).isoformat() for i in (2, 1)]
    report = run(args.root, as_of, days)
    if args.freeze_root:
        freeze_root = args.freeze_root.resolve()
        if freeze_root.is_relative_to(args.root.resolve()):
            parser.error("choose a research freeze directory outside the prediction archive")
        for item in report["replay"]:
            decision = item["decision"]
            if decision["status"] not in {"waiting", "incomplete_day"}:
                replay.freeze_day(freeze_root, decision)
    serialized = json.dumps(report, allow_nan=False, indent=2, sort_keys=True) + "\n"
    with output.open("x", encoding="utf-8") as handle:
        handle.write(serialized)
    print(json.dumps({
        "report": str(output),
        "matched_history_games": report["model_ablation"]["matched_games"],
        "confirmed_daily": report["confirmed_daily_metrics"],
        "promotion_allowed": False,
    }, allow_nan=False))


if __name__ == "__main__":
    main()
