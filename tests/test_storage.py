from types import MappingProxyType
from uuid import UUID, uuid4

import pytest

from ucies.storage import (
    ProtectedPayload,
    TenantContext,
    associated_data,
    canonical_payload_bytes,
    payload_digest,
    validate_record_identity,
    validate_revision,
)

UUID_ZERO = UUID(int=0)


def test_tenant_context_requires_nonzero_uuid_and_actor():
    with pytest.raises(ValueError, match="tenant_id"):
        TenantContext(UUID_ZERO, "human:1")
    with pytest.raises(ValueError, match="actor_id"):
        TenantContext(uuid4(), "  ")


def test_canonical_payload_is_deterministic_and_detached():
    record_id = "AIT-123e4567-e89b-42d3-a456-426614174000"
    payload = MappingProxyType({"id": record_id, "nested": {"items": ("b", "a")}, "count": 2})

    first = canonical_payload_bytes(payload, record_id=record_id)
    second = canonical_payload_bytes({"count": 2, "nested": {"items": ["b", "a"]}, "id": record_id}, record_id=record_id)

    assert first == second
    assert payload_digest(first) == payload_digest(second)
    assert b'"id"' in first


def test_canonical_payload_rejects_mismatched_identity_and_nonfinite_values():
    with pytest.raises(ValueError, match="payload id"):
        canonical_payload_bytes({"id": "AIT-wrong"}, record_id="AIT-123e4567-e89b-42d3-a456-426614174000")
    with pytest.raises(ValueError, match="non-finite"):
        canonical_payload_bytes({"id": "AIT-123e4567-e89b-42d3-a456-426614174000", "x": float("nan")}, record_id="AIT-123e4567-e89b-42d3-a456-426614174000")


@pytest.mark.parametrize(
    ("record_type", "record_id"),
    [
        ("acquired_item", "AIT-123e4567-e89b-42d3-a456-426614174000"),
        ("evidence_record", "EV-123e4567-e89b-42d3-a456-426614174000"),
        ("knowledge_claim", "KNO-123e4567-e89b-42d3-a456-426614174000"),
        ("audit_record", "AUD-123e4567-e89b-42d3-a456-426614174000"),
    ],
)
def test_record_ids_use_the_runtime_namespaced_uuidv4_contract(record_type, record_id):
    validate_record_identity(record_type, record_id)


def test_record_id_rejects_wrong_namespace_and_non_v4_uuid():
    with pytest.raises(ValueError, match="namespace"):
        validate_record_identity("acquired_item", "EV-123e4567-e89b-42d3-a456-426614174000")
    with pytest.raises(ValueError, match="UUIDv4"):
        validate_record_identity("acquired_item", "AIT-123e4567-e89b-12d3-a456-426614174000")


def test_revision_chain_rules_are_fail_closed():
    validate_revision(1, None)
    validate_revision(2, "a" * 64)
    with pytest.raises(ValueError, match="revision 1"):
        validate_revision(1, "a" * 64)
    with pytest.raises(ValueError, match="previous_digest"):
        validate_revision(2, None)
    with pytest.raises(ValueError, match="positive integer"):
        validate_revision(True, None)


def test_associated_data_binds_tenant_record_revision_and_digest():
    context = TenantContext(uuid4(), "service:storage-test")
    aad = associated_data(context, "evidence_record", "EV-123e4567-e89b-42d3-a456-426614174000", 3, "a" * 64)

    assert str(context.tenant_id).encode() in aad
    assert b"evidence_record" in aad
    assert b"\"revision\":3" in aad
    assert b"a" * 64 in aad


def test_protected_payload_requires_ciphertext_and_key_reference():
    with pytest.raises(ValueError, match="ciphertext"):
        ProtectedPayload(b"", "key:v1")
    with pytest.raises(ValueError, match="key reference"):
        ProtectedPayload(b"ciphertext", " ")
