"""Index final-score evidence available at a report's evaluation cutoff."""
from collections import Counter
from pathlib import Path

from five_double_accuracy import _final, _load, utc


def index_verified_results(root, prematch_root, clock):
    """Reject invalid submissions before detecting disagreements between finals."""
    indexed = {}
    conflicts = set()
    rejected = Counter()
    identity_fields = ("provider", "fixture_id", "home_team_id", "away_team_id")
    paths = (Path(root) / "verified_results.json", Path(prematch_root) / "verified_results.json")
    for path in paths:
        try:
            source = _load(path, {})
        except (ValueError, OSError):
            rejected["unreadable_result_file"] += 1
            continue
        if not isinstance(source, dict):
            rejected["result_file_not_dictionary"] += 1
            continue
        for result in source.values():
            if not isinstance(result, dict):
                rejected["result_not_dictionary"] += 1
                continue
            if any(result.get(field) in (None, "") for field in identity_fields):
                rejected["missing_result_identity"] += 1
                continue
            goals = _final(result, result, clock)
            if goals is None:
                rejected["invalid_or_unavailable_verified_final"] += 1
                continue
            provider, fixture_id, home, away = (str(result[field]) for field in identity_fields)
            key = (provider, fixture_id)
            signature = (home, away, utc(result["kickoff_utc"]), goals)
            if key in indexed and indexed[key][0] != signature:
                conflicts.add(key)
            indexed.setdefault(key, (signature, result))
    return (
        {key: entry[1] for key, entry in indexed.items() if key not in conflicts},
        conflicts,
        rejected,
    )


def index_slate_results(root, prematch_root, clock):
    """Reconcile the frozen slate audits with the live provider's regulation receipts.

    The caller still checks every frozen identity and original kickoff with _final.
    A second archive is not a second match. Disagreements are never resolved by
    file order. Nothing here feeds an estimator or creates a historical receipt.
    """
    from datetime import timedelta
    from result_recheck import steps

    indexed, conflicts, rejected = index_verified_results(root, prematch_root, clock)
    base = Path(prematch_root).parent / "v47_pro_five"
    for path in (base / "results").glob("*.json"):
        key = ("API-Football", path.stem)
        if key in conflicts:
            continue
        try:
            row = _load(path, {})
            if not isinstance(row, dict) or str(row.get("fixture_id")) != path.stem or row.get("provider") != key[0]:
                raise ValueError("identity")
            if utc(row["verified_at_utc"]) > clock:
                continue
            goals = _final(row, row, clock)
            teams = [str(row[k]) for k in ("home_team_id", "away_team_id")]
            if (goals is None or not path.stem.isdecimal() or not all(t.isdecimal() for t in teams)
                    or teams[0] == teams[1] or not str(row.get("source", "")).startswith("API-Football /fixtures")
                    or utc(row["verified_at_utc"]) < utc(row["kickoff_utc"]) + timedelta(minutes=90)):
                raise ValueError("receipt")
            changes = _load(base / "result_corrections" / path.name, {})
            void = _load(base / "void" / path.name, {})
            if (any(utc(s["at"]) <= clock for s in steps(changes))
                    or void and utc(void["recorded_at_utc"]) <= clock
                    or key in indexed and _final(row, indexed[key], clock) != goals):
                conflicts.add(key)
                indexed.pop(key, None)
                continue
            indexed.setdefault(key, row)
        except (OSError, KeyError, AttributeError, TypeError, OverflowError, ValueError):
            rejected["invalid_live_receipt"] += 1
    return indexed, conflicts, rejected
