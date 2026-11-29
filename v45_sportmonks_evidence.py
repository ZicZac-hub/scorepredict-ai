"""Use identity-bound independent Sportmonks xG as a V45 fallback, never twice."""
import json
from pathlib import Path
from sportmonks_xg_shadow import profile
from v44_early_history import digest
from v10_prospective import utc

BAD = (OSError, ValueError, TypeError, KeyError, AttributeError, ArithmeticError)


def sportmonks_component(model, *, root, cutoff):
    # The source validator requires the exact original V8 forecast identity.
    if model.get("provider") != "API-Football" or model.get("model_key") != "v8":
        return None
    folder = Path(root) / "sportmonks_xg" / "forecasts"
    candidates = []
    for path in sorted(folder.glob("*.json")):
        try:
            packet = json.loads(path.read_text(encoding="utf-8"))
            if packet.get("source_forecast_id") != model["forecast_id"]:
                continue
            result = profile(packet, model, cutoff)
            if not result.get("ready"):
                continue
            sha = digest(packet)
            ref = {"provider": "Sportmonks", "path": path.relative_to(root).as_posix(),
                   "snapshot_sha256": sha, "captured_at_utc": packet["captured_at_utc"]}
            candidates.append((utc(packet["captured_at_utc"]), sha,
                               {"reference": ref, "value": result}))
        except BAD:
            continue
    return max(candidates, key=lambda row: row[:2])[2] if candidates else None


def fallback(bundle, quality, model, *, root, cutoff):
    # Existing authenticated xG takes priority. Never add a second xG weight.
    if bundle.get("xg"):
        return bundle, quality
    component = sportmonks_component(model, root=root, cutoff=cutoff)
    if not component:
        return bundle, quality
    points = {**quality["points"], "xg": 25}
    updated = {**quality, "score": sum(points.values()), "points": points,
               "statuses": {**quality["statuses"], "xg": "qualified"},
               "evidence_captured_utc": {**quality["evidence_captured_utc"],
                                         "xg": component["reference"]["captured_at_utc"]},
               "xg_provider": "Sportmonks"}
    return {**bundle, "xg": component}, updated
