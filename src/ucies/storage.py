"""Persistence contracts for tenant-scoped UCIES snapshots.

This module deliberately contains no authentication or key-management
implementation. Callers must derive :class:`TenantContext` from a verified
principal, and production use must inject an approved payload protector.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal, Mapping, Protocol
from uuid import UUID


RecordType = Literal["acquired_item", "evidence_record", "knowledge_claim", "audit_record"]
RECORD_PREFIXES: dict[str, str] = {
    "acquired_item": "AIT",
    "evidence_record": "EV",
    "knowledge_claim": "KNO",
    "audit_record": "AUD",
}
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class StorageError(RuntimeError):
    """Base class for persistence-contract errors."""


class RevisionConflict(StorageError):
    """Raised when an append does not extend the currently stored revision."""


class CorruptStoredPayload(StorageError):
    """Raised when decrypted content does not match its stored digest/key."""


@dataclass(frozen=True, slots=True)
class TenantContext:
    """Tenant and actor scope supplied by the authenticated service boundary.

    This value object does not authenticate either field. Never construct it
    from an untrusted request field; P14-06 must provide verified principal
    and membership context before this adapter is enabled for product traffic.
    """

    tenant_id: UUID
    actor_id: str

    def __post_init__(self) -> None:
        if not isinstance(self.tenant_id, UUID) or self.tenant_id.int == 0:
            raise ValueError("tenant_id must be a non-zero UUID")
        if not isinstance(self.actor_id, str) or not self.actor_id.strip():
            raise ValueError("actor_id must be non-empty text")


@dataclass(frozen=True, slots=True)
class ProtectedPayload:
    """Opaque ciphertext and non-secret key reference from a payload protector."""

    ciphertext: bytes
    key_reference: str

    def __post_init__(self) -> None:
        if not isinstance(self.ciphertext, bytes) or not self.ciphertext:
            raise ValueError("protected payload ciphertext must be non-empty bytes")
        if not isinstance(self.key_reference, str) or not self.key_reference.strip():
            raise ValueError("protected payload requires a non-secret key reference")


class PayloadProtector(Protocol):
    """Application-level authenticated encryption supplied by deployment.

    Implementations must bind the key reference to their authenticated
    envelope so changing the database metadata cannot redirect decryption.
    """

    def protect(self, plaintext: bytes, *, associated_data: bytes) -> ProtectedPayload:
        """Encrypt and authenticate plaintext with the supplied associated data."""

    def unprotect(self, payload: ProtectedPayload, *, associated_data: bytes) -> bytes:
        """Authenticate and decrypt a payload, failing on a tag/key mismatch."""


@dataclass(frozen=True, slots=True)
class StoredRecordMetadata:
    record_type: RecordType
    record_id: str
    revision: int
    previous_digest: str | None
    payload_digest: str
    recorded_at: datetime


@dataclass(frozen=True, slots=True)
class StoredRecord:
    metadata: StoredRecordMetadata
    payload: Mapping[str, Any]


class RecordStore(Protocol):
    """Append-only, tenant-scoped repository port for governed snapshots."""

    def append(
        self,
        context: TenantContext,
        record_type: RecordType,
        record_id: str,
        payload: Mapping[str, Any],
        *,
        revision: int = 1,
        previous_digest: str | None = None,
    ) -> StoredRecordMetadata:
        """Append the next immutable revision for a tenant-owned record."""

    def get_latest(
        self,
        context: TenantContext,
        record_type: RecordType,
        record_id: str,
    ) -> StoredRecord | None:
        """Return the latest tenant-scoped revision, or ``None`` if absent."""


def validate_record_identity(record_type: str, record_id: str) -> None:
    """Check the runtime ID namespace and canonical UUIDv4 shape."""
    prefix = RECORD_PREFIXES.get(record_type)
    if prefix is None:
        raise ValueError(f"unsupported record_type: {record_type!r}")
    if not isinstance(record_id, str) or not record_id.startswith(f"{prefix}-"):
        raise ValueError(f"record_id must use the {prefix}-<UUIDv4> namespace")
    try:
        parsed = UUID(record_id[len(prefix) + 1:])
    except (TypeError, ValueError, AttributeError) as exc:
        raise ValueError(f"record_id must contain a canonical UUIDv4 after {prefix}-") from exc
    if parsed.version != 4 or str(parsed) != record_id[len(prefix) + 1:]:
        raise ValueError(f"record_id must contain a canonical UUIDv4 after {prefix}-")


def _json_value(value: Any) -> Any:
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("payload must not contain non-finite numbers")
        return value
    if isinstance(value, Mapping):
        if any(not isinstance(key, str) for key in value):
            raise ValueError("payload object keys must be strings")
        return {key: _json_value(child) for key, child in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_value(child) for child in value]
    raise ValueError(f"payload contains non-JSON value: {type(value).__name__}")


def canonical_payload_bytes(payload: Mapping[str, Any], *, record_id: str) -> bytes:
    """Serialize a detached canonical JSON object and bind it to its record ID."""
    if not isinstance(payload, Mapping):
        raise ValueError("payload must be a JSON object")
    normalized = _json_value(payload)
    if not isinstance(normalized, dict):
        raise ValueError("payload must be a JSON object")
    if normalized.get("id") != record_id:
        raise ValueError("payload id must match record_id")
    try:
        return json.dumps(
            normalized,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("payload cannot be represented as canonical JSON") from exc


def payload_digest(plaintext: bytes) -> str:
    if not isinstance(plaintext, bytes):
        raise TypeError("plaintext must be bytes")
    return hashlib.sha256(plaintext).hexdigest()


def validate_revision(revision: int, previous_digest: str | None) -> None:
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
        raise ValueError("revision must be a positive integer")
    if revision == 1 and previous_digest is not None:
        raise ValueError("revision 1 must not have a previous_digest")
    if revision > 1 and (not isinstance(previous_digest, str) or not _SHA256_RE.fullmatch(previous_digest)):
        raise ValueError("revisions after 1 require a lowercase SHA-256 previous_digest")


def associated_data(
    context: TenantContext,
    record_type: RecordType,
    record_id: str,
    revision: int,
    digest: str,
) -> bytes:
    """Bind ciphertext authentication to its tenant and immutable identity."""
    value = {
        "tenant_id": str(context.tenant_id),
        "record_type": record_type,
        "record_id": record_id,
        "revision": revision,
        "payload_digest": digest,
    }
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
