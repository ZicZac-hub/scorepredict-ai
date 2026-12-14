from copy import deepcopy
import json

import pytest

from v52_4_evidence import (
    EVIDENCE_VERSION,
    EvidenceError,
    evidence_hash,
    legacy_evidence_inventory,
    parse_evidence_json,
    payload_hash,
    validate_evidence,
)


CUTOFF = "2026-12-13T08:00:00Z"
KICKOFF = "2026-12-13T09:00:00Z"
PUBLISHED = "2026-12-13T07:50:00Z"
RECEIVED = "2026-12-13T07:55:00Z"


@pytest.fixture
def record():
    fixture = dict(fixture_id="41", home_team_id="42", away_team_id="43",
                   league_id="44", kickoff_utc=KICKOFF)
    item = dict(fixture={"id": 41, "date": KICKOFF}, league={"id": 44},
                update=PUBLISHED, bookmakers=[])
    payload = dict(get="odds", parameters={"fixture": "41"}, errors=[],
                   results=1, response=[item])
    row = dict(fixture, evidence_version=EVIDENCE_VERSION, provider="API-Football",
               kind="prematch_odds", source_id="request-1",
               source_url="https://v3.football.api-sports.io/odds",
               source_timestamp_basis="provider_update", source_at=PUBLISHED,
               received_at=RECEIVED, payload=payload, payload_sha256=payload_hash(payload))
    return row, fixture


def validate(row, fixture, *, digests=None, cutoff=CUTOFF, seen=None):
    return validate_evidence(row, fixture=fixture, cutoff=cutoff, seen=seen,
                             trusted_digests={evidence_hash(row)} if digests is None else digests)


def test_canonical_hash_and_archive_parse():
    assert payload_hash({"ü": 3, "a": [True]}) == payload_hash({"a": [True], "ü": 3})
    assert payload_hash({"1": True}) != payload_hash({"1": 1})
    assert parse_evidence_json(b'{"a":1}') == {"a": 1}
    with pytest.raises(EvidenceError, match="duplicate_json_key"):
        parse_evidence_json(b'{"response":[{"id":1,"id":2}]}')
    for unhashable in ({"x": float("nan")}, {1: "x"}, (1,)):
        with pytest.raises(EvidenceError, match="invalid_json_value"):
            payload_hash(unhashable)


def test_payload_hash_and_capture_attestation_are_both_required(record):
    row, fixture = record
    pinned = {evidence_hash(row)}
    assert validate(row, fixture, digests=pinned) == row["payload"]["response"]
    tampered = deepcopy(row)
    tampered["payload"]["response"][0]["bookmakers"] = [{"name": "injected"}]
    with pytest.raises(EvidenceError, match="payload_hash_mismatch"):
        validate(tampered, fixture, digests=pinned)
    tampered["payload_sha256"] = payload_hash(tampered["payload"])
    with pytest.raises(EvidenceError, match="untrusted_capture_receipt"):
        validate(tampered, fixture, digests=pinned)
    with pytest.raises(EvidenceError, match="untrusted_capture_receipt"):
        validate(dict(row, received_at=PUBLISHED), fixture, digests=pinned)


@pytest.mark.parametrize("field,value,reason", [
    ("evidence_version", "unknown", "unknown_evidence_version"),
    ("fixture_id", "67", "fixture_identity_mismatch"),
    ("home_team_id", "67", "fixture_identity_mismatch"),
    ("away_team_id", "67", "fixture_identity_mismatch"),
    ("league_id", "67", "fixture_identity_mismatch"),
    ("league_id", True, "invalid_identity"),
    ("kickoff_utc", "2026-12-14T09:00:00Z", "fixture_kickoff_mismatch"),
    ("source_id", "  ", "missing_provider_provenance"),
    ("source_url", "https://untrusted.invalid/odds", "missing_provider_provenance"),
    ("source_at", "2026-12-13T08:01:00Z", "unavailable_at_cutoff"),
    ("received_at", "2026-12-13T08:01:00Z", "unavailable_at_cutoff"),
    ("received_at", "2026-12-13T07:40:00Z", "unavailable_at_cutoff"),
    ("received_at", "2026-12-13T07:55:00", "invalid_timestamp"),
    ("source_timestamp_basis", "receipt", "unverified_publication_basis"),
    ("payload_sha256", "exists-but-incorrect", "payload_hash_mismatch"),
])
def test_bad_metadata_is_rejected_even_if_pinned(record, field, value, reason):
    row, fixture = record
    with pytest.raises(EvidenceError, match=reason):
        validate(dict(row, **{field: value}), fixture)


def test_exact_cutoff_and_post_kickoff(record):
    row, fixture = record
    row["received_at"] = "2026-12-13T19:00:00+11:00"
    assert validate(row, fixture)
    with pytest.raises(EvidenceError, match="unavailable_at_cutoff"):
        validate(row, fixture, cutoff=KICKOFF)


@pytest.mark.parametrize("field,value,reason", [
    ("league", {"id": 1}, "provider_competition_mismatch"),
    ("fixture", {"id": 1}, "missing_or_duplicate_provider_fixture"),
    ("fixture", {"id": 41, "date": "2026-12-14T09:00:00Z"}, "provider_kickoff_mismatch"),
    ("update", RECEIVED, "provider_publication_mismatch"),
])
def test_payload_provider_identity_and_publication(record, field, value, reason):
    row, fixture = record
    row["payload"]["response"][0][field] = value
    row["payload_sha256"] = payload_hash(row["payload"])
    with pytest.raises(EvidenceError, match=reason):
        validate(row, fixture)


def test_no_nested_market_updates_after_receipt(record):
    row, fixture = record
    row["payload"]["response"][0]["bookmakers"] = [{"bets": [{"update": CUTOFF}]}]
    row["payload_sha256"] = payload_hash(row["payload"])
    with pytest.raises(EvidenceError, match="provider_update_after_receipt"):
        validate(row, fixture)


def test_deduplicates_sources_and_payloads_after_authentication(record):
    row, fixture = record
    seen = set()
    with pytest.raises(EvidenceError, match="untrusted_capture_receipt"):
        validate(row, fixture, digests=set(), seen=seen)
    assert not seen
    assert validate(row, fixture, seen=seen)
    with pytest.raises(EvidenceError, match="duplicate_evidence"):
        validate(dict(row, source_id="request-2"), fixture, seen=seen)
    row["payload"]["response"][0]["bookmakers"] = [{"name": "second snapshot"}]
    row["payload_sha256"] = payload_hash(row["payload"])
    with pytest.raises(EvidenceError, match="duplicate_evidence"):
        validate(row, fixture, seen=seen)
    assert validate(dict(row, source_id="request-3"), fixture, seen=seen)


def test_date_request_only_returns_verified_target_and_rejects_duplicate_target(record):
    row, fixture = record
    selected = deepcopy(row["payload"]["response"][0])
    row["payload"]["parameters"] = {"date": "2026-12-13"}
    row["payload"]["response"].append({"fixture": {"id": 333}})
    row["payload"]["results"] = 2
    row["payload_sha256"] = payload_hash(row["payload"])
    assert validate(row, fixture) == [selected]
    row["payload"]["response"].append(selected)
    row["payload"]["results"] = 3
    row["payload_sha256"] = payload_hash(row["payload"])
    with pytest.raises(EvidenceError, match="missing_or_duplicate_provider_fixture"):
        validate(row, fixture)


@pytest.mark.parametrize("kind,endpoint,items", [
    ("lineups", "fixtures/lineups", [{"team": {"id": 42}}, {"team": {"id": 43}}]),
    ("prematch_stats", "predictions", [{"league": {"id": 44}, "teams": {
        "home": {"id": 42}, "away": {"id": 43}}}]),
])
def test_team_bound_provider_response(record, kind, endpoint, items):
    row, fixture = record
    payload = dict(get=endpoint, parameters={"fixture": "41"}, errors={},
                   results=len(items), response=deepcopy(items))
    row.update(kind=kind, source_url="https://v3.football.api-sports.io/" + endpoint,
               source_timestamp_basis="provider_publication", payload=payload,
               payload_sha256=payload_hash(payload))
    assert validate(row, fixture) == items
    if kind == "lineups":
        payload["response"][1]["team"]["id"] = 42
    else:
        payload["response"][0]["teams"]["away"]["id"] = 42
    row["payload_sha256"] = payload_hash(payload)
    with pytest.raises(EvidenceError, match="provider_team_mismatch"):
        validate(row, fixture)


def test_legacy_inventory_verifies_record_content_but_keeps_provenance_separate(tmp_path):
    folder = tmp_path / "v47_pro_five" / "odds" / "41"
    folder.mkdir(parents=True)
    row = dict(fixture_id="41", observed_at_utc=RECEIVED, phase="early")
    row["record_sha256"] = payload_hash(row)
    (folder / "20261213T075500Z_early.json").write_text(json.dumps(row))
    (folder / "20261213T075500Z_late.json").write_text(json.dumps(dict(row, phase="late")))
    (folder / "20261213T080000Z_early.json").write_text("unreadable after cutoff")
    market = legacy_evidence_inventory(tmp_path, before=CUTOFF)["v47_odds"]
    assert market["strict_eligible"] == 0
    assert market["counts"] == {"files": 3, "matching_legacy_self_digest": 1,
                                "self_digest_mismatch": 1, "at_or_after_audit_cutoff": 1}
