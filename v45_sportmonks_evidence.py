"""Use identity-bound independent Sportmonks xG as a V45 fallback, never twice."""
import json
from pathlib import Path
from forecast_ledger import read_file_records
from sportmonks_xg_shadow import profile
from v44_early_history import digest
from v10_prospective import utc

BAD = (OSError, ValueError, TypeError, KeyError, AttributeError, ArithmeticError)


def _source_original(model, root, cutoff, allow_near):
    if model.get("provider") != "API-Football":
        return None
    if model.get("model_key") == "v8":
        return model
    if not allow_near or model.get("model_key") != "v8_near":
        return None
    parent = model.get("early_original_forecast_id")
    if not parent:
        return None
    try:
        records = read_file_records(Path(root) / "v10_prospective", "forecasts",
                                    provider=model["provider"], fixture_id=model["fixture_id"],
                                    forecast_id=parent)
        candidates = [r for r in records if r.get("model_key") == "v8"
                      and r.get("forecast_id") == parent]
        if len(candidates) != 1:
            return None
        original = candidates[0]
        fields = ("provider", "fixture_id", "home_team_id", "away_team_id",
                  "home_team", "away_team", "competition")
        if any(str(original[k]) != str(model[k]) for k in fields):
            return None
        if utc(original["kickoff_utc"]) != utc(model["kickoff_utc"]):
            return None
        if not (utc(original["captured_at_utc"]) <= utc(model["captured_at_utc"])
                <= cutoff < utc(model["kickoff_utc"])):
            return None
        return original
    except BAD:
        return None


def sportmonks_component(model, *, root, cutoff, allow_near=False):
    # Verify the exact original before using its source on the same event.
    original = _source_original(model, root, cutoff, allow_near)
    if original is None:
        return None
    folder = Path(root) / "sportmonks_xg"
    candidates = []
    paths = list((folder / "forecasts").glob("*.json")) + list((folder / "refreshes").glob("*.json"))
    for path in sorted(paths):
        try:
            packet = json.loads(path.read_text(encoding="utf-8"))
            if packet.get("source_forecast_id") != original["forecast_id"]:
                continue
            result = profile(packet, original, cutoff)
            if not result.get("ready"):
                continue
            sha = digest(packet)
            ref = {"provider": "Sportmonks", "path": path.relative_to(root).as_posix(),
                   "snapshot_sha256": sha, "captured_at_utc": packet["captured_at_utc"]}
            if model.get("model_key") == "v8_near":
                ref["original_forecast_id"] = original["forecast_id"]
                ref["original_input_digest"] = original["input_digest"]
                ref["applied_to_forecast_id"] = model["forecast_id"]
                ref["applied_to_input_digest"] = model["input_digest"]
            candidates.append((utc(packet["captured_at_utc"]), sha,
                               {"reference": ref, "value": result}))
        except BAD:
            continue
    return max(candidates, key=lambda row: row[:2])[2] if candidates else None


def fallback(bundle, quality, model, *, root, cutoff, allow_near=False):
    # Existing authenticated xG takes priority. Never add a second xG weight.
    if bundle.get("xg"):
        return bundle, quality
    component = sportmonks_component(model, root=root, cutoff=cutoff, allow_near=True) if allow_near else sportmonks_component(model, root=root, cutoff=cutoff)
    if not component:
        return bundle, quality
    points = {**quality["points"], "xg": 25}
    updated = {**quality, "score": sum(points.values()), "points": points,
               "statuses": {**quality["statuses"], "xg": "qualified"},
               "evidence_captured_utc": {**quality["evidence_captured_utc"],
                                         "xg": component["reference"]["captured_at_utc"]},
               "xg_provider": "Sportmonks"}
    return {**bundle, "xg": component}, updated


# New point-in-time policy; earlier frozen selections must replay under their
# original evidence rules. A direct or already qualified independent source
# always takes precedence over this supplemental parent-link fallback.
PARENT_API_LINK_FROM = "2026-12-04T04:00:00+00:00"


def parent_api_fallback(bundle, quality, model, *, root, cutoff):
    """Fill missing xG/market only from the exact authenticated V8 parent.

    Reuse the normal provider packet, historical xG and market freshness
    validators at the actual decision cutoff. Do not rebind or rewrite a
    source packet, substitute an unrelated forecast, or transfer lineup points.
    """
    if (utc(cutoff) < utc(PARENT_API_LINK_FROM)
            or model.get("model_key") != "v8_near"
            or all(bundle.get(kind) for kind in ("xg", "market"))):
        return bundle, quality
    original = _source_original(model, root, cutoff, True)
    if original is None:
        return bundle, quality
    from v42_research_trial import _components
    parent = _components(original, provider_root=Path(root) / "v21_sources", cutoff=cutoff)
    updated, points = dict(bundle), dict(quality["points"])
    statuses = dict(quality["statuses"])
    captured = dict(quality["evidence_captured_utc"])
    changed = False
    for kind, weight in (("xg", 25), ("market", 20)):
        if updated.get(kind) or not parent.get(kind):
            continue
        item = parent[kind]
        ref = {**item["reference"], "provider": "API-Football",
               "original_forecast_id": original["forecast_id"],
               "original_input_digest": original["input_digest"],
               "applied_to_forecast_id": model["forecast_id"],
               "applied_to_input_digest": model["input_digest"]}
        updated[kind] = {"reference": ref, "value": item["value"]}
        points[kind] = weight
        statuses[kind] = "qualified"
        captured[kind] = ref["captured_at_utc"]
        changed = True
    if not changed:
        return bundle, quality
    result = {**quality, "score": sum(points.values()), "points": points,
              "statuses": statuses, "evidence_captured_utc": captured}
    if not bundle.get("xg") and updated.get("xg"):
        result["xg_provider"] = "API-Football"
    return updated, result
