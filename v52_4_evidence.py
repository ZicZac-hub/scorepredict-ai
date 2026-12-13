"""Point-in-time verification for independently pinned API-Football receipts.

Trusted envelope digests must come from a separately controlled capture
manifest. A digest supplied beside an input, or recomputed after fetching
historical data, cannot establish when the provider response was available.
"""

from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import hmac
import json
from math import isfinite
from pathlib import Path


EVIDENCE_VERSION = "v52.4-evidence-v1"
PROVIDER = "API-Football"
PROVIDER_BASE = "https://v3.football.api-sports.io/"
ENDPOINTS = {
    "prematch_odds": "odds",
    "prematch_stats": "predictions",
    "lineups": "fixtures/lineups",
}
IDENTITY_FIELDS = ("fixture_id", "home_team_id", "away_team_id", "league_id")


class EvidenceError(ValueError):
    """An evidence failure with a stable reason for completeness reports."""

    def __init__(self, code):
        self.code = code
        super().__init__(code)


def _require_json(value):
    if isinstance(value, dict) and all(type(key) is str for key in value):
        for item in value.values():
            _require_json(item)
        return
    if isinstance(value, list):
        for item in value:
            _require_json(item)
        return
    if value is None or type(value) in (str, bool, int):
        return
    if type(value) is float and isfinite(value):
        return
    raise EvidenceError("invalid_json_value")


def _unique_json_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise EvidenceError("duplicate_json_key")
        obj[key] = value
    return obj


def parse_evidence_json(data):
    """Read archived JSON with duplicate keys and non-finite numbers rejected."""
    value = json.loads(data, object_pairs_hook=_unique_json_keys)
    _require_json(value)
    return value


def payload_hash(payload):
    """SHA-256 over sorted, compact, ASCII-escaped JSON with finite numbers."""
    _require_json(payload)
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=True, allow_nan=False)
    return hashlib.sha256(canonical.encode("ascii")).hexdigest()


def evidence_hash(row):
    """Digest of the complete receipt, including source, clocks and identity."""
    return payload_hash(row)


def _utc(value):
    try:
        if isinstance(value, str):
            value = datetime.fromisoformat(value)
        if not isinstance(value, datetime) or value.utcoffset() is None:
            raise ValueError
        return value.astimezone(timezone.utc)
    except (OverflowError, ValueError):
        raise EvidenceError("invalid_timestamp") from None


def _id(value):
    if type(value) is int and value > 0:
        return str(value)
    if (type(value) is str and value and value[0] != "0"
            and value.isascii() and value.isdecimal()):
        return value
    raise EvidenceError("invalid_identity")


def _field(obj, *keys):
    for key in keys:
        if not isinstance(obj, dict):
            return None
        obj = obj.get(key)
    return obj


def _expect_id(value, expected, code):
    if value is None or _id(value) != expected:
        raise EvidenceError(code)


def _provider_items(payload, endpoint, identity, kickoff, source, received):
    if not isinstance(payload, dict) or payload.get("get") != endpoint:
        raise EvidenceError("provider_endpoint_mismatch")
    items = payload.get("response")
    params = payload.get("parameters")
    if (payload.get("errors") not in ([], {}) or not isinstance(params, dict)
            or not isinstance(items, list) or not items
            or type(payload.get("results")) is not int or payload["results"] != len(items)
            or not all(isinstance(item, dict) for item in items)):
        raise EvidenceError("invalid_provider_response")

    fixture_id, home_id, away_id, league_id = identity
    if endpoint == "odds":
        # Date-based requests may include many fixtures. Return only the verified item.
        if "fixture" in params:
            _expect_id(params["fixture"], fixture_id, "provider_fixture_mismatch")
        matched = [item for item in items if _field(item, "fixture", "id") is not None
                   and _id(_field(item, "fixture", "id")) == fixture_id]
        if len(matched) != 1:
            raise EvidenceError("missing_or_duplicate_provider_fixture")
        item = matched[0]
        _expect_id(_field(item, "league", "id"), league_id, "provider_competition_mismatch")
        if _utc(_field(item, "fixture", "date")) != kickoff:
            raise EvidenceError("provider_kickoff_mismatch")
        if _utc(item.get("update")) != source:
            raise EvidenceError("provider_publication_mismatch")
        bookmakers = item.get("bookmakers", [])
        if not isinstance(bookmakers, list):
            raise EvidenceError("invalid_provider_response")
        for bookmaker in bookmakers:
            if not isinstance(bookmaker, dict):
                raise EvidenceError("invalid_provider_response")
            bets = bookmaker.get("bets", [])
            if not isinstance(bets, list):
                raise EvidenceError("invalid_provider_response")
            for market in [bookmaker, *bets]:
                if not isinstance(market, dict):
                    raise EvidenceError("invalid_provider_response")
                if "update" in market and _utc(market["update"]) > received:
                    raise EvidenceError("provider_update_after_receipt")
        # The odds response lacks team IDs. The independently supplied fixture
        # record binds both teams to the exact provider fixture/league/kickoff.
        return matched

    _expect_id(params.get("fixture"), fixture_id, "provider_fixture_mismatch")
    if endpoint == "fixtures/lineups":
        teams = [_id(_field(item, "team", "id")) for item in items]
        if len(teams) != 2 or set(teams) != {home_id, away_id}:
            raise EvidenceError("provider_team_mismatch")
        return items

    if len(items) != 1:
        raise EvidenceError("missing_or_duplicate_provider_fixture")
    item = items[0]
    _expect_id(_field(item, "league", "id"), league_id, "provider_competition_mismatch")
    for side, team_id in (("home", home_id), ("away", away_id)):
        _expect_id(_field(item, "teams", side, "id"), team_id, "provider_team_mismatch")
    return items


def validate_evidence(row, *, fixture, cutoff, trusted_digests, seen=None):
    """Return only the verified fixture's provider items or raise EvidenceError.

    Fixture identity comes from a separate trusted schedule. The capture
    manifest must have verified the publication time for unfurnished provider
    timestamps, such as lineups, before attesting their envelope digest.
    ``seen`` may be a fresh set for a batch to reject repeated source IDs and
    duplicate content on the same fixture. Freshness is governed by the
    supplied pre-kickoff cutoff and any registered downstream age policy.
    """
    if not isinstance(row, dict) or not isinstance(fixture, dict):
        raise EvidenceError("invalid_evidence_record")
    if row.get("evidence_version") != EVIDENCE_VERSION:
        raise EvidenceError("unknown_evidence_version")
    kind = row.get("kind")
    if type(kind) is not str or kind not in ENDPOINTS or row.get("provider") != PROVIDER:
        raise EvidenceError("unsupported_evidence_source")
    endpoint = ENDPOINTS[kind]
    source_id = row.get("source_id")
    if (not isinstance(source_id, str) or not source_id or source_id.strip() != source_id
            or row.get("source_url") != PROVIDER_BASE + endpoint):
        raise EvidenceError("missing_provider_provenance")

    identity = tuple(_id(fixture.get(key)) for key in IDENTITY_FIELDS)
    if identity[1] == identity[2] or tuple(_id(row.get(key)) for key in IDENTITY_FIELDS) != identity:
        raise EvidenceError("fixture_identity_mismatch")
    kickoff = _utc(fixture.get("kickoff_utc"))
    if _utc(row.get("kickoff_utc")) != kickoff:
        raise EvidenceError("fixture_kickoff_mismatch")
    source = _utc(row.get("source_at"))
    received = _utc(row.get("received_at"))
    if not source <= received <= _utc(cutoff) < kickoff:
        raise EvidenceError("unavailable_at_cutoff")
    expected_basis = "provider_update" if endpoint == "odds" else "provider_publication"
    if row.get("source_timestamp_basis") != expected_basis:
        raise EvidenceError("unverified_publication_basis")

    digest = row.get("payload_sha256")
    payload = row.get("payload")
    fingerprint = payload_hash(payload)
    if not isinstance(digest, str) or not digest.isascii() or not hmac.compare_digest(fingerprint, digest):
        raise EvidenceError("payload_hash_mismatch")
    if evidence_hash(row) not in trusted_digests:
        raise EvidenceError("untrusted_capture_receipt")
    items = _provider_items(payload, endpoint, identity, kickoff, source, received)
    if seen is not None:
        source_key = ("source", PROVIDER, kind, identity[0], source_id)
        content_key = ("payload", PROVIDER, kind, identity[0], fingerprint)
        if source_key in seen or content_key in seen:
            raise EvidenceError("duplicate_evidence")
        seen.update((source_key, content_key))
    return deepcopy(items)


def legacy_evidence_inventory(data_root, *, before):
    """Check real compact archive fingerprints without upgrading their provenance.

    The date limit is applied to each stamped archive path before reading it.
    Legacy records have self-record hashes, not independently pinned raw
    response envelopes. The returned counts do not establish eligibility.
    """
    root = Path(data_root) / "v47_pro_five"
    cutoff = _utc(before)
    sources = {
        "v47_odds": ("odds", "observed_at_utc"),
        "v51_live_parts": ("v51/evidence", "seen_at_utc"),
        "v51_backfilled_parts": ("v51/evidence_research", "seen_at_utc"),
    }
    inventory = {}
    for label, (folder, clock_field) in sources.items():
        counts = Counter()
        kinds = Counter()
        for path in (root / folder).glob("*/*.json"):
            counts["files"] += 1
            try:
                if clock_field == "observed_at_utc":
                    stamp = path.stem.split("_", 1)[0]
                else:
                    stamp = path.stem.rsplit("_", 1)[-1]
                stamped_at = datetime.strptime(stamp, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
            except ValueError:
                counts["malformed_path_timestamp"] += 1
                continue
            if stamped_at >= cutoff:
                counts["at_or_after_audit_cutoff"] += 1
                continue
            try:
                row = parse_evidence_json(path.read_bytes())
                digest = row.pop("record_sha256", None)
                received = _utc(row.get(clock_field))
            except (OSError, ValueError, AttributeError, TypeError, RecursionError):
                counts["unreadable_or_malformed"] += 1
                continue
            if received >= cutoff:
                counts["at_or_after_audit_cutoff"] += 1
            elif str(row.get("fixture_id")) != path.parent.name:
                counts["fixture_path_mismatch"] += 1
            elif received.replace(microsecond=0) != stamped_at:
                counts["receipt_path_clock_mismatch"] += 1
            elif digest is None:
                counts["missing_self_digest"] += 1
            elif digest != payload_hash(row):
                counts["self_digest_mismatch"] += 1
            else:
                counts["matching_legacy_self_digest"] += 1
                kinds[str(row.get("part", "odds"))] += 1
        inventory[label] = {
            "strict_eligible": 0,
            "provenance": "compact_archived_receipt_without_independent_raw_provider_attestation",
            "counts": dict(sorted(counts.items())),
            "matching_records_by_kind": dict(sorted(kinds.items())),
        }
    return inventory
