"""Prioritize valid V45 lineup opportunities without changing registered models.

The existing collector owns the request ledger, phases, authentication and
receipts. This launcher only narrows its inputs to an actionable candidate.
"""
import json
from pathlib import Path

from forecast_ledger import read_file_records
from source_capture_clock import capture_clock
from v44_live_evidence_diagnostics import history_status
import v45_lineups as lineups
from v10_prospective import utc


def prioritized_originals(rows, *, now, root, history_root):
    groups = {}
    for row in rows:
        try:
            if (row.get("model_key") not in ("v8", "v8_near")
                    or row.get("score_basis", "regulation") != "regulation"
                    or utc(row["captured_at_utc"]) > now):
                continue
            event = tuple(lineups._event(row))
            groups.setdefault(event[:2], []).append((event, row))
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    # An incompatible archived identity is not an alternate candidate.
    clean = [row for group in groups.values()
             if len({event for event, _ in group}) == 1
             for _, row in group]
    by_event = {}
    for row in clean:
        by_event.setdefault(tuple(lineups._event(row)), []).append(row)
    for identity, earliest in lineups._eligible(clean, now):
        phase = lineups._capture_phase(utc(identity[-1])-now)
        attempt = Path(root)/"lineups"/"attempts"/lineups.digest(list(identity))/(phase+".json")
        if attempt.exists():
            continue
        if phase != "late" and lineups.status_for(earliest, root=root, cutoff=now)["status"] == "verified":
            continue
        for row in by_event[identity]:
            try:
                if history_status(row, now, history_root) == "ready":
                    return [row]
            except (OSError, ValueError, KeyError, TypeError, AttributeError, ArithmeticError):
                continue
    return clean


def collect(*, root=lineups.ROOT, source=lineups.FORECAST_ROOT, now=None, clock=None,
            originals=None, **kwargs):
    started, observed = capture_clock(now, clock)
    rows = read_file_records(source, "forecasts") if originals is None else originals
    if isinstance(rows, dict):
        rows = rows.values()
    candidates = prioritized_originals(rows, now=started, root=root,
                                       history_root=Path(source).parent/"v44_early_history")
    return lineups.collect(root=root, source=source, now=started, clock=observed,
                          originals=candidates, **kwargs)


if __name__ == "__main__":
    print(json.dumps(collect(), indent=2, sort_keys=True))
