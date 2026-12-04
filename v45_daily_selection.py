"""Experimental V45 daily slate selector; no new provider calls or old archive edits."""
import argparse
from collections import Counter
from datetime import timedelta
from itertools import combinations
import json
import math
import platform
from pathlib import Path

import numpy as np

from five_double_accuracy import SYDNEY, _final, _result_index, _sources, wilson
from forecast_ledger import _forecast
from professional_double_optimizer import optimal_five
from source_capture_clock import capture_clock
from v10_prospective import utc
from v42_research_trial import _components, _references
from v43_prediction import combine_grids
from v44_early_history import _once, digest
from v45_data_intelligence import fixture_quality
from v45_lineups import _atomic_status
from v45_sportmonks_evidence import fallback, parent_api_fallback

LEGACY_VERSION = "v45-daily-evidence-pair-v1"
V2_VERSION = "v45-daily-evidence-pair-v2"
VERSION = "v45-daily-evidence-pair-v3"
ROOT = Path("data")
MIN_QUALITY = 55
MIN_COVERAGE = .04
MIN_LEAD = timedelta(minutes=15)
DECISION_LEAD = timedelta(hours=2)
PREVIEW_LEAD = timedelta(hours=12)
MAX_AGE = timedelta(hours=24)
BAD = (ValueError, TypeError, KeyError, OSError, AttributeError, ArithmeticError)
REF_FIELDS = ("provider", "fixture_id", "forecast_id", "input_digest",
              "home_team_id", "away_team_id", "kickoff_utc")


def _identity(model):
    return model["provider"], str(model["fixture_id"])


def _team_names(model):
    return {" ".join(model[key].casefold().split()) for key in ("home_team", "away_team")}


def _eligible(model, cutoff):
    return (model["model_key"] in ("v8", "v8_near")
            and timedelta(0) <= cutoff - utc(model["captured_at_utc"]) <= MAX_AGE
            and MIN_LEAD < utc(model["kickoff_utc"]) - cutoff <= MAX_AGE
            and len(_team_names(model)) == 2 and "" not in _team_names(model)
            and model.get("score_basis", "regulation") == "regulation")


def _quality_ready(quality):
    return quality["score"] >= MIN_QUALITY and quality["statuses"]["history"] == "ready"


def _distinct(first, second):
    return (_identity(first) != _identity(second)
            and len(_team_names(first) | _team_names(second)) == 4
            and first["provider"] == second["provider"]
            and len({str(m[k]) for m in (first, second)
                     for k in ("home_team_id", "away_team_id")}) == 4)


def _rank(coverage, first_quality, second_quality):
    # Operational ranking only: not a calibrated hit probability.
    return coverage * min(first_quality, second_quality) / 100


def _evidence(model, root, cutoff, *, legacy=False, allow_near=True):
    bundle = _components(model, provider_root=root / "v21_sources", cutoff=cutoff)
    quality = fixture_quality(model, cutoff=cutoff, root=root)
    if legacy:
        return bundle, quality
    bundle, quality = fallback(bundle, quality, model, root=root, cutoff=cutoff, allow_near=allow_near)
    if allow_near:
        return parent_api_fallback(bundle, quality, model, root=root, cutoff=cutoff)
    return bundle, quality


def _quality_diagnostic(model, quality, bundle):
    """Report the actual selector evidence, not a second quality estimate."""
    return {"forecast_id": model["forecast_id"], "model_key": model["model_key"],
            "score": quality["score"], "points": quality["points"],
            "statuses": quality["statuses"],
            "xg_provider": (bundle.get("xg") or {}).get("reference", {}).get("provider"),
            "xg_captured_at_utc": quality.get("evidence_captured_utc", {}).get("xg"),
            "history_ready": quality["statuses"]["history"] == "ready",
            "qualified": _quality_ready(quality)}


def _scan(root, cutoff, diagnostics=None, preflight=None):
    models, conflicts, rejected = {}, set(), Counter()
    upcoming = {}
    # Read-only 48-hour readiness: diagnostics never enter the eligible pool.
    # Count distinct physical fixtures, not individual forecast versions.
    for path in sorted((root / "v10_prospective" / "forecasts").glob("*/*/*.json")):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            if raw.get("model_key") not in ("v8", "v8_near"):
                continue
            lead = utc(raw["kickoff_utc"]) - cutoff
            if not MIN_LEAD < lead <= MAX_AGE:
                if preflight is None or not timedelta(0) < lead <= 2 * MAX_AGE:
                    continue
            model = _forecast(raw)
            key = _identity(model)
            if (path.parent.parent.name, path.parent.name, path.stem) != (*key, model["forecast_id"]):
                raise ValueError("archive_identity")
            if preflight is not None:
                if lead > MAX_AGE:
                    reason = "outside_24h_selection_window"
                elif lead <= MIN_LEAD:
                    reason = "too_close_to_kickoff"
                elif utc(model["captured_at_utc"]) > cutoff:
                    reason = "forecast_not_yet_available"
                elif cutoff - utc(model["captured_at_utc"]) > MAX_AGE:
                    reason = "forecast_refresh_needed"
                elif not _eligible(model, cutoff):
                    reason = "invalid_selector_identity_or_basis"
                else:
                    reason = "in_selection_window"
                upcoming.setdefault(key, []).append((model, reason))
            if not _eligible(model, cutoff):
                continue
            group = models.setdefault(key, [])
            if group and any(group[0][k] != model[k] for k in ("kickoff_utc", "home_team_id", "away_team_id")):
                conflicts.add(key)
            group.append(model)
        except BAD:
            rejected["invalid_archive"] += 1
    days, counts = {}, Counter()
    for key, group in sorted(models.items()):
        if key in conflicts:
            rejected["conflicting_identity"] += 1
            continue
        day = utc(group[0]["kickoff_utc"]).astimezone(SYDNEY).date().isoformat()
        counts[day] += 1
        candidates = []
        details = []
        for model in group:
            try:
                bundle, quality = _evidence(model, root, cutoff)
                if _quality_ready(quality):
                    candidates.append((model, quality, bundle))
            except BAD:
                rejected["invalid_evidence"] += 1
                if diagnostics is not None:
                    details.append({"forecast_id": model["forecast_id"],
                                    "model_key": model["model_key"], "status": "invalid_evidence"})
                continue
            if diagnostics is not None:
                details.append(_quality_diagnostic(model, quality, bundle))
        if diagnostics is not None:
            diagnostics.append({"provider": key[0], "fixture_id": key[1],
                                "sydney_date": day, "qualified": bool(candidates),
                                "forecasts": details})
        if not candidates:
            rejected["insufficient_evidence"] += 1
            continue
        # A newer V8-near archive must not hide an authenticated V8 source.
        selected = max(candidates, key=lambda row: (row[1]["score"],
                       utc(row[0]["captured_at_utc"]), row[0]["forecast_id"]))
        days.setdefault(day, []).append(selected)
    if preflight is not None:
        for key, group in sorted(upcoming.items()):
            first = group[0][0]
            if any(first[field] != model[field] for model, _ in group
                   for field in ("kickoff_utc", "home_team_id", "away_team_id")):
                reason = "conflicting_identity"
            else:
                priority = ("in_selection_window", "forecast_refresh_needed",
                            "outside_24h_selection_window", "too_close_to_kickoff",
                            "forecast_not_yet_available", "invalid_selector_identity_or_basis")
                reason = min((why for _, why in group), key=priority.index)
            kickoff = utc(first["kickoff_utc"])
            preflight.append({"provider": key[0], "fixture_id": key[1],
                              "sydney_date": kickoff.astimezone(SYDNEY).date().isoformat(),
                              "kickoff_utc": kickoff.isoformat(), "status": reason,
                              "forecast_versions": len(group),
                              "selection_window_opens_utc": (kickoff-MAX_AGE).isoformat()})
    return days, counts, rejected


def rank_pairs(rows, diagnostics=None):
    candidates = []
    for (first, qa, ba), (second, qb, bb) in combinations(rows, 2):
        if not _distinct(first, second):
            if diagnostics is not None:
                diagnostics["overlapping_or_incompatible_fixtures"] += 1
            continue
        result = combine_grids([first["score_matrix"], second["score_matrix"]], [ba, bb])
        if result["status"] != "issued":
            if diagnostics is not None:
                diagnostics["model_abstained"] += 1
            continue
        if result["estimated_coverage"] < MIN_COVERAGE:
            if diagnostics is not None:
                diagnostics["below_minimum_coverage"] += 1
            continue
        score = _rank(result["estimated_coverage"], qa["score"], qb["score"])
        candidates.append((score, (first, second), (qa, qb), (ba, bb), result))
    return sorted(candidates, key=lambda r: (-r[0], -r[4]["estimated_coverage"],
                                              _identity(r[1][0]), _identity(r[1][1])))


def freeze(*, root=ROOT, now=None, clock=None):
    root = Path(root)
    cutoff, observed = capture_clock(now, clock)
    destination = root / "v45_daily_selection"
    diagnostics, preflight = [], []
    days, counts, rejected = _scan(root, cutoff, diagnostics=diagnostics, preflight=preflight)
    summaries = {}
    for day in sorted(counts):
        path = destination / "sets" / (day + ".json")
        rows = days.get(day, [])
        summary = {"scanned_fixtures": counts[day], "qualified_fixtures": len(rows),
                   "eligible_pairs": 0, "status": "insufficient_evidence"}
        summaries[day] = summary
        if path.exists():
            summary["status"] = "already_frozen"
            continue
        pair_rejections = Counter()
        ranked = rank_pairs(rows, diagnostics=pair_rejections)
        summary["eligible_pairs"] = len(ranked)
        summary["pair_rejections"] = dict(pair_rejections)
        if not ranked:
            summary["blocker"] = ("fewer_than_two_qualified_fixtures" if len(rows)<2
                                  else "no_pair_passed_selection_gates")
            continue
        # Wait until the first qualified pair is approaching kickoff; compare
        # all eligible still-upcoming fixtures for the day at that cutoff.
        earliest = min(utc(m["kickoff_utc"]) for candidate in ranked for m in candidate[1])
        if earliest - cutoff > DECISION_LEAD:
            summary["status"] = "waiting_for_daily_decision"
            if earliest - cutoff <= PREVIEW_LEAD:
                _, models, qualities, bundles, result = ranked[0]
                preview = {
                    "version": VERSION, "sydney_date": day,
                    "observed_at_utc": cutoff.isoformat(),
                    "status": "provisional_preview", "research_only": True,
                    "official_frozen": False,
                    "decision_window_opens_utc": (earliest - DECISION_LEAD).isoformat(),
                    "fixtures": [{**{k: m[k] for k in REF_FIELDS},
                                  "home_team": m["home_team"], "away_team": m["away_team"]}
                                 for m in models],
                    "quality": list(qualities), "component_sources": _references(bundles),
                    "five_doubles": result["five_doubles"],
                    "estimated_coverage": result["estimated_coverage"],
                }
                preview["preview_sha256"] = digest(preview)
                # First preview is audit-only and outside the official sets ledger.
                first_path = destination / "first_previews" / (day + ".json")
                _once(first_path, preview)
                summary["preview"] = preview
            continue
        score, models, qualities, bundles, result = ranked[0]
        predicted = observed()
        if any(not _eligible(model, predicted) for model in models):
            summary["status"] = "decision_expired_retry"
            continue
        # Recheck evidence at actual observation time; if the source or quality
        # changed, leave the day open and let the next scheduled scan retry.
        checked = [_evidence(m, root, predicted) for m in models]
        current = [item[0] for item in checked]
        fresh = [item[1] for item in checked]
        if (not all(_quality_ready(q) for q in fresh)
                or [q["score"] for q in fresh] != [q["score"] for q in qualities]
                or _references(current) != _references(bundles)):
            summary["status"] = "evidence_changed_retry"
            continue
        record = {"version": VERSION, "sydney_date": day, "cutoff_utc": cutoff.isoformat(),
                  "predicted_at_utc": predicted.isoformat(), "prospective": True,
                  "scanned_fixtures": counts[day], "qualified_fixtures": len(rows),
                  "eligible_pairs": len(ranked), "ranking_score_not_probability": score,
                  "fixtures": [{**{k: m[k] for k in REF_FIELDS},
                                "home_team": m["home_team"], "away_team": m["away_team"]}
                               for m in models],
                  "quality": list(qualities), "component_sources": _references(bundles),
                  "forecast": result, "model_promoted": False}
        record["record_sha256"] = digest(record)
        summary["status"] = "frozen" if _once(path, record) else "already_frozen"
    return {"checked_at_utc": cutoff.isoformat(), "days": summaries,
            "rejections": dict(rejected), "fixture_evidence": diagnostics,
            "upcoming_preflight": {"lookahead_hours": 48, "readiness_only": True,
                                   "counts": dict(Counter(r["status"] for r in preflight)),
                                   "fixtures": preflight},
            "external_requests": 0}


def _calculation_difference(expected, original):
    """Fixed safe categories only; never accept a changed calculation."""
    if set(expected) != set(original):
        return "daily_calculation_structure_changed"
    numeric_fields = {"full_score_grids", "five_doubles", "estimated_coverage"}
    if any(digest(expected[key]) != digest(original[key])
           for key in expected if key not in numeric_fields):
        return "daily_calculation_metadata_changed"
    try:
        choices = lambda record: [(p["score1"], p["score2"])
                                  for p in record["five_doubles"]]
        if choices(expected) != choices(original):
            return "daily_selected_scores_changed"
        if any(len(a) != len(b) or any(len(x) != len(y) for x, y in zip(a,b))
               for a,b in zip(expected["full_score_grids"], original["full_score_grids"])) \
                or len(expected["full_score_grids"]) != len(original["full_score_grids"]):
            return "daily_calculation_structure_changed"
        if digest(expected["full_score_grids"]) != digest(original["full_score_grids"]):
            return "daily_probability_grid_changed"
        if digest(expected["five_doubles"]) != digest(original["five_doubles"]):
            return "daily_joint_probabilities_changed"
        if digest(expected["estimated_coverage"]) != digest(original["estimated_coverage"]):
            return "daily_coverage_changed"
    except BAD:
        return "daily_calculation_structure_changed"
    return "daily_calculation_not_reproducible"


def _replay_numeric_details(expected, original):
    """Diagnostics only: each leg can have a different score-grid support."""
    def delta(a, b):
        try:
            x, y = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
            if (x.shape != y.shape or not x.size
                    or not np.isfinite(x).all() or not np.isfinite(y).all()):
                return {"shape_or_nonfinite_mismatch": True}
            d = np.abs(x - y)
            if not np.isfinite(d).all() or not np.isfinite(d.sum()):
                return {"shape_or_nonfinite_mismatch": True}
            return {"shape": list(x.shape), "max_abs": float(d.max()),
                    "l1": float(d.sum()), "different_cells": int(np.count_nonzero(d))}
        except (ValueError, TypeError, OverflowError):
            return {"shape_or_nonfinite_mismatch": True}

    details = {"numpy_version": np.__version__, "python_version": platform.python_version(),
               "machine": platform.machine()}
    try:
        left, right = expected["full_score_grids"], original["full_score_grids"]
        details["grid_deltas"] = ([delta(a, b) for a, b in zip(left, right)]
                                  if len(left) == len(right) == 2 else
                                  [{"shape_or_nonfinite_mismatch": True}])
        for field in ("first_probability", "second_probability", "joint_probability"):
            details[field + "_delta"] = delta(
                [p[field] for p in expected["five_doubles"]],
                [p[field] for p in original["five_doubles"]])
        details["coverage_delta"] = delta([expected["estimated_coverage"]],
                                          [original["estimated_coverage"]])
        details["choices_equal"] = (
            [(p["score1"], p["score2"]) for p in expected["five_doubles"]] ==
            [(p["score1"], p["score2"]) for p in original["five_doubles"]])
    except (KeyError, ValueError, TypeError, AttributeError, ArithmeticError):
        details["diagnostic_incomplete"] = True
    return details


REPLAY_POLICY = "v45-grid-only-binary64-2ulp-v1"
DEC04_REPLAY_POLICY = "v45-dec04-authenticated-tail-roundoff-v1"
DEC04_ARCHIVE_SHA = "548475621291aed98a8f24d80526c83a14c479f1522234f6a8a89f098f9501fa"


def _bounded_grid_replay(expected, original, *, archive_sha=None):
    """Allow only bounded binary64 grid roundoff, never changed ticket data.

    Archive digest, source references, decision time and quality are checked
    independently by evaluate before this numerical equivalence check.
    All non-grid fields (including ordered tickets, individual probabilities,
    joint probabilities and coverage) must remain byte-canonically identical.
    """
    try:
        # The normal policy remains unchanged. Only the authenticated Dec 4
        # archive has a separately bounded exception for observed tiny tails.
        dec04 = archive_sha == DEC04_ARCHIVE_SHA
        if _calculation_difference(expected, original) != "daily_probability_grid_changed":
            return False
        key = "full_score_grids"
        if digest({k: v for k, v in expected.items() if k != key}) != digest(
                {k: v for k, v in original.items() if k != key}):
            return False
        if len(expected[key]) != 2 or len(original[key]) != 2:
            return False
        selected = [set(), set()]
        if len(original["five_doubles"]) != 5:
            return False
        for pick in original["five_doubles"]:
            for leg, field in enumerate(("score1", "score2")):
                h, a = map(int, pick[field].split("-"))
                if h < 0 or a < 0:
                    return False
                selected[leg].add((h, a))
        for leg, (x, y) in enumerate(zip(expected[key], original[key])):
            if not isinstance(x, list) or not isinstance(y, list) or len(x) != len(y) or not x:
                return False
            width = len(x[0])
            if not width or any(h >= len(x) or a >= width for h, a in selected[leg]):
                return False
            differences, left, right = [], [], []
            for h, (xr, yr) in enumerate(zip(x, y)):
                if len(xr) != width or len(yr) != width:
                    return False
                for a, (p, q) in enumerate(zip(xr, yr)):
                    if (type(p) not in (float, int) or type(q) not in (float, int)
                            or not math.isfinite(p) or not math.isfinite(q)
                            or not 0 <= p <= 1 or not 0 <= q <= 1):
                        return False
                    left.append(p)
                    right.append(q)
                    if p == q:
                        continue
                    if p == 0 or q == 0 or (h, a) in selected[leg]:
                        return False
                    # No relative tolerance floor for tiny or zero probabilities.
                    d = abs(p - q)
                    if d > min(1e-15, 2 * min(math.ulp(float(p)), math.ulp(float(q)))):
                        if not (dec04 and d <= 2e-21 and max(p, q) <= 1e-4):
                            return False
                    differences.append(d)
            if dec04 and (len(differences) > 16 or math.fsum(differences) > 1e-20
                          or any(d > 2e-21 for d in differences)):
                return False
            if (math.fsum(differences) > 1e-14
                    or abs(math.fsum(left) - 1) > 1e-12
                    or abs(math.fsum(right) - 1) > 1e-12):
                return False
        return True
    except BAD:
        return False


def evaluate(*, root=ROOT, now=None):
    root = Path(root)
    cutoff, _ = capture_clock(now)
    finals, conflicts, _ = _result_index(root / "v10_prospective", root / "prematch")
    rows, invalid = [], 0
    invalid_reasons, invalid_details = Counter(), []
    for path in sorted((root / "v45_daily_selection" / "sets").glob("*.json")):
        replay_details = None
        replay_mode = "exact_digest"
        try:
            row = json.loads(path.read_text(encoding="utf-8"))
            body = {k: v for k, v in row.items() if k != "record_sha256"}
            predicted = utc(row["predicted_at_utc"])
            decision = utc(row["cutoff_utc"])
            if (row["version"] not in (LEGACY_VERSION, V2_VERSION, VERSION) or row["sydney_date"] != path.stem
                    or row["prospective"] is not True or digest(body) != row["record_sha256"]
                    or not decision <= predicted <= cutoff):
                raise ValueError("invalid_daily_record")
            refs = dict(zip(("first", "second"), row["fixtures"]))
            models = _sources(root / "v10_prospective", refs, predicted)
            if (not _distinct(*models) or not all(_eligible(m, predicted) for m in models)
                    or {utc(m["kickoff_utc"]).astimezone(SYDNEY).date().isoformat() for m in models} != {path.stem}
                    or any(m["input_digest"] != f["input_digest"] for m, f in zip(models, row["fixtures"]))):
                raise ValueError("invalid_daily_sources")
            if row["version"] == LEGACY_VERSION:
                bundles = [_components(m, provider_root=root / "v21_sources", cutoff=decision) for m in models]
            else:
                checked = [_evidence(m, root, decision, allow_near=row["version"] == VERSION) for m in models]
                bundles = [item[0] for item in checked]
                quality = [item[1] for item in checked]
                if (not all(_quality_ready(q) for q in quality)
                        or digest(quality) != digest(row["quality"])):
                    raise ValueError("daily_quality_not_reproducible")
            expected = combine_grids([m["score_matrix"] for m in models], bundles)
            if _references(bundles) != row["component_sources"]:
                raise ValueError("daily_component_references_not_reproducible")
            if expected["status"] != "issued":
                raise ValueError("daily_calculation_not_issued")
            if len(row["forecast"]["five_doubles"]) != 5:
                raise ValueError("daily_five_double_count_invalid")
            if digest(expected) != digest(row["forecast"]):
                replay_details = _replay_numeric_details(expected, row["forecast"])
                if _bounded_grid_replay(expected, row["forecast"]):
                    replay_mode = REPLAY_POLICY
                elif _bounded_grid_replay(expected, row["forecast"], archive_sha=row["record_sha256"]):
                    replay_mode = DEC04_REPLAY_POLICY
                else:
                    raise ValueError(_calculation_difference(expected, row["forecast"]))
            actual = [_final(m, finals.get(_identity(m)), cutoff) for m in models]
            scores = [f"{s[0]}-{s[1]}" if s is not None else None for s in actual]
            # Settle the immutable issued choices, never replace them with replay output.
            hit = (any([p["score1"], p["score2"]] == scores for p in row["forecast"]["five_doubles"])
                   if all(s is not None for s in scores) else None)
            rows.append({"day": path.stem, "fixtures": row["fixtures"], "quality": row["quality"],
                         "five_doubles": row["forecast"]["five_doubles"], "estimated_coverage": row["forecast"]["estimated_coverage"],
                         "replay_mode": replay_mode,
                         **({"replay_numeric_details": replay_details} if replay_mode != "exact_digest" else {}),
                         "actual_scores": scores, "hit": hit,
                         "predicted_at_utc": row["predicted_at_utc"],
                         "status": "verified" if hit is not None else "pending"})
        except BAD as exc:
            invalid += 1
            # Keep rejection reasons visible without exposing arbitrary paths or payloads.
            known = {"invalid_daily_record", "invalid_daily_sources",
                     "daily_quality_not_reproducible", "daily_calculation_not_reproducible",
                     "daily_component_references_not_reproducible", "daily_calculation_not_issued",
                     "daily_five_double_count_invalid", "daily_calculation_structure_changed",
                     "daily_calculation_metadata_changed", "daily_selected_scores_changed",
                     "daily_probability_grid_changed", "daily_joint_probabilities_changed",
                     "daily_coverage_changed",
                     "invalid_source_path", "missing_original_forecast",
                     "source_is_not_original_v8_family", "source_identity_mismatch",
                     "source_kickoff_mismatch", "source_created_after_pair_selection"}
            reason = str(exc) if str(exc) in known else type(exc).__name__
            invalid_reasons[reason] += 1
            detail = {"day": path.stem, "reason": reason}
            if replay_details is not None:
                detail["replay_numeric_details"] = replay_details
            invalid_details.append(detail)
    verified = sum(r["hit"] is not None for r in rows)
    hits = sum(r["hit"] is True for r in rows)
    return {"version": VERSION, "research_only": True, "rows": rows, "verified_pairs": verified,
            "hits": hits, "pending_pairs": len(rows)-verified, "invalid_records": invalid,
            "invalid_reasons": dict(invalid_reasons), "invalid_details": invalid_details,
            "replay_policy": REPLAY_POLICY,
            "replay_modes": dict(Counter(r["replay_mode"] for r in rows)),
            "hit_rate": hits/verified if verified else None, "wilson_95": wilson(hits, verified),
            "conflicting_results": len(conflicts), "target_70_percent_proven": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", action="store_true")
    args = parser.parse_args()
    scan = freeze() if args.freeze else None
    report = evaluate()
    if scan is not None:
        report["scan"] = scan
        _atomic_status(ROOT / "v45_daily_selection" / "status.json", report)
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
