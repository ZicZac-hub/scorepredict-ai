"""Separate V43 same-day-pair research; never replaces the frozen V8 original."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import re

from forecast_ledger import read_file_records, LedgerValidationError
from v10_prospective import ROOT as SOURCE_ROOT, utc
from v43_prediction import VERSION, forecast_pair

ROOT = Path("data/v43_daily_same_pair")
PROVIDER_ROOT = Path("data/v21_sources")
MAX_AGE = timedelta(hours=48)
MIN_LEAD = timedelta(minutes=5)
MAX_LEAD = timedelta(hours=3)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                    allow_nan=False).encode()).hexdigest()


def identity(leg):
    return (str(leg["provider"]), str(leg["fixture_id"]), str(leg["home_team_id"]),
            str(leg["away_team_id"]), utc(leg["kickoff_utc"]).isoformat())


def source_row(leg, now, source_root):
    candidates = []
    for record in read_file_records(root=source_root, provider=leg["provider"],
                                    fixture_id=leg["fixture_id"]):
        if (record.get("model_key") not in ("v8", "v8_near")
                or record.get("score_basis", "regulation") != "regulation"
                or identity(record) != identity(leg)
                or not timedelta(0) <= now - utc(record["captured_at_utc"]) <= MAX_AGE):
            continue
        candidates.append(record)
    if not candidates:
        return None
    saved = max(candidates, key=lambda r: (utc(r["captured_at_utc"]),
                                           r["model_key"] == "v8_near", r["forecast_id"]))
    ref = {k: saved[k] for k in ("provider", "fixture_id", "forecast_id", "input_digest",
                                "home_team_id", "away_team_id", "kickoff_utc")}
    return {"fixture": {"id": saved["fixture_id"], "provider": saved["provider"],
                        "utcDate": saved["kickoff_utc"],
                        "homeTeam": {"id": saved["home_team_id"], "name": saved["home_team"]},
                        "awayTeam": {"id": saved["away_team_id"], "name": saved["away_team"]},
                        "competition": {"code": saved.get("competition") or ""}},
            "kickoff": saved["kickoff_utc"], "archive_frozen": True,
            "frozen_at_utc": saved["captured_at_utc"], "source_forecast": ref,
            "result": {"scores": saved["top10_scores"], "matrix": saved["score_matrix"]},
            "league": saved.get("competition") or "", "past": []}


def _valid_choices(result):
    rows = result["five_doubles"]
    if len(rows) != 5 or len({(r["score1"], r["score2"]) for r in rows}) != 5:
        return False
    probs = [float(r["joint_probability"]) for r in rows]
    return (all(re.fullmatch(r"[0-9]+-[0-9]+", r[k]) for r in rows for k in ("score1", "score2"))
            and all(math.isfinite(p) and 0 < p <= 1 for p in probs)
            and 0 < math.fsum(probs) <= 1
            and math.isclose(math.fsum(probs), float(result["estimated_coverage"]), abs_tol=1e-10))


def _write_once(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf-8") as stream:
            json.dump(record, stream, sort_keys=True, indent=2, allow_nan=False)
            stream.write("\n")
    except FileExistsError:
        return False
    return True


def capture(packet, *, root=ROOT, source_root=SOURCE_ROOT, provider_root=PROVIDER_ROOT,
            clock=lambda: datetime.now(timezone.utc)):
    now = utc(clock())
    try:
        if packet.get("status") != "frozen_pre_kickoff" or packet.get("mode") != "prospective":
            return "invalid_original"
        day = packet["sydney_date"]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
            return "invalid_original"
        legs = [packet[k] for k in ("first", "second")]
        kickoff = min(utc(leg["kickoff_utc"]) for leg in legs)
        if not utc(packet["captured_at_utc"]) <= now or not MIN_LEAD < kickoff-now <= MAX_LEAD:
            return "outside_window"
        rows = [source_row(leg, now, source_root) for leg in legs]
        if any(row is None for row in rows):
            return "missing_fresh_baseline"
        result = forecast_pair(*rows, as_of=now, source_root=source_root, provider_root=provider_root)
        if result.get("status") != "issued" or not _valid_choices(result):
            return "model_abstained"
        finished = utc(clock())
        if not now <= finished < kickoff-MIN_LEAD:
            return "outside_window"
        lineage = result["lineage"]
        sources = [row["source_forecast"] for row in rows]
        key = digest({"original": digest(packet), "sources": sources,
                      "evidence": lineage["component_sources"], "version": VERSION})
        record = {"version": VERSION, "sydney_date": day, "original_sha256": digest(packet),
                  "decision_as_of_utc": now.isoformat(), "predicted_at_utc": finished.isoformat(),
                  "source_refs": sources, "source_times_utc": [r["frozen_at_utc"] for r in rows],
                  "lineage": lineage, "five_doubles": result["five_doubles"],
                  "estimated_coverage": result["estimated_coverage"],
                  "full_score_grids": result["full_score_grids"],
                  "model_promoted": False, "revision_key": key}
        record["record_sha256"] = digest(record)
        return "issued" if _write_once(Path(root)/day/(key+".json"), record) else "preserved"
    except (LedgerValidationError, OSError, ValueError, TypeError, KeyError, AttributeError,
            ArithmeticError):
        return "source_validation_failed"


def read_latest(packet, *, root=ROOT, now=None):
    now = utc(now or datetime.now(timezone.utc))
    try:
        day = packet["sydney_date"]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
            return None
        legs = [packet[k] for k in ("first", "second")]
        kickoff = min(utc(leg["kickoff_utc"]) for leg in legs)
        found = []
        for path in (Path(root)/day).glob("*.json"):
            try:
                row = json.loads(path.read_text(encoding="utf-8"))
                cutoff, predicted = utc(row["decision_as_of_utc"]), utc(row["predicted_at_utc"])
                refs, times = row["source_refs"], list(map(utc, row["source_times_utc"]))
                if (row["record_sha256"] != digest({k:v for k,v in row.items() if k != "record_sha256"})
                        or row["revision_key"] != path.stem or row["version"] != VERSION
                        or row["sydney_date"] != day or row["original_sha256"] != digest(packet)
                        or row["model_promoted"] is not False
                        or not utc(packet["captured_at_utc"]) <= cutoff <= predicted <= now
                        or not MIN_LEAD < kickoff-cutoff <= MAX_LEAD
                        or predicted >= kickoff-MIN_LEAD or len(refs) != 2 or len(times) != 2
                        or any(identity(a) != identity(b) for a,b in zip(legs,refs))
                        or any(not timedelta(0) <= cutoff-t <= MAX_AGE for t in times)
                        or not _valid_choices(row)):
                    continue
                found.append(row)
            except (OSError, ValueError, TypeError, KeyError, AttributeError, ArithmeticError):
                continue
        return max(found, key=lambda r: (utc(r["predicted_at_utc"]),r["revision_key"])) if found else None
    except (OSError, ValueError, TypeError, KeyError, AttributeError, ArithmeticError):
        return None


def main():
    counts = {}
    for path in sorted((SOURCE_ROOT/"doubles").glob("*.json")):
        try:
            packet = json.loads(path.read_text(encoding="utf-8"))
            status = capture(packet)
        except (OSError, ValueError, TypeError):
            status = "invalid_original"
        counts[status] = counts.get(status, 0) + 1
    print(json.dumps(counts, sort_keys=True))


if __name__ == "__main__":
    main()
