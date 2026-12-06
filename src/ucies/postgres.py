"""Psycopg-compatible PostgreSQL adapter for UCIES append-only snapshots.

The adapter is intentionally inert until supplied with a verified tenant
context, a PostgreSQL connection factory, and an approved payload protector.
It applies a transaction-local tenant setting in addition to an explicit
tenant predicate so the database RLS policy can fail closed.
"""

from __future__ import annotations

import json
import re
from contextlib import AbstractContextManager, contextmanager
from datetime import datetime
from typing import Any, Callable, Iterator, Mapping, Protocol

from .storage import (
    CorruptStoredPayload,
    PayloadProtector,
    ProtectedPayload,
    RecordType,
    RevisionConflict,
    StoredRecord,
    StoredRecordMetadata,
    StorageError,
    TenantContext,
    associated_data,
    canonical_payload_bytes,
    payload_digest,
    validate_record_identity,
    validate_revision,
)


class Cursor(Protocol):
    def fetchone(self) -> tuple[Any, ...] | None: ...


class Connection(Protocol):
    def transaction(self) -> AbstractContextManager[Any]: ...

    def execute(self, query: str, params: tuple[Any, ...] = ()) -> Cursor: ...


ConnectionFactory = Callable[[], AbstractContextManager[Connection]]

_TABLES: dict[str, str] = {
    "acquired_item": "ucies.entity_records",
    "knowledge_claim": "ucies.entity_records",
    "evidence_record": "ucies.evidence_records",
    "audit_record": "ucies.audit_records",
}
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def psycopg_connection_factory(dsn: str) -> ConnectionFactory:
    """Return a connection factory using the optional Psycopg 3 package."""
    if not isinstance(dsn, str) or not dsn.strip():
        raise ValueError("dsn must be non-empty text")
    try:
        import psycopg  # type: ignore[import-not-found]
    except ImportError as exc:  # pragma: no cover - exercised without the optional extra
        raise RuntimeError("install the 'postgres' extra to use the Psycopg adapter") from exc
    return lambda: psycopg.connect(dsn)


class PostgresRecordStore:
    """Tenant-scoped append-only record store backed by PostgreSQL.

    The database runtime role must not own the tables and must not have
    SUPERUSER or BYPASSRLS. RLS is defense in depth, not application
    authorization. A production caller must provide a context derived from a
    verified principal and membership check (P14-06).
    """

    def __init__(self, connection_factory: ConnectionFactory, protector: PayloadProtector) -> None:
        if not callable(connection_factory):
            raise ValueError("connection_factory is required")
        if protector is None or not callable(getattr(protector, "protect", None)) or not callable(getattr(protector, "unprotect", None)):
            raise ValueError("an approved payload protector is required; plaintext persistence is disabled")
        self._connection_factory = connection_factory
        self._protector = protector

    @contextmanager
    def _tenant_transaction(self, context: TenantContext) -> Iterator[Connection]:
        if not isinstance(context, TenantContext):
            raise ValueError("a TenantContext from the authenticated service boundary is required")
        with self._connection_factory() as connection:
            with connection.transaction():
                connection.execute(
                    "SELECT set_config('ucies.tenant_id', %s, true)",
                    (str(context.tenant_id),),
                )
                yield connection

    @staticmethod
    def _table(record_type: str) -> str:
        table = _TABLES.get(record_type)
        if table is None:
            raise ValueError(f"unsupported record_type: {record_type!r}")
        return table

    @staticmethod
    def _validate_metadata_row(row: tuple[Any, ...] | None) -> tuple[int, str] | None:
        if row is None:
            return None
        if len(row) < 3:
            raise StorageError("database returned an incomplete revision row")
        revision, digest = row[0], row[1]
        if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
            raise StorageError("database returned an invalid revision number")
        if not isinstance(digest, str) or not _SHA256_RE.fullmatch(digest):
            raise StorageError("database returned an invalid payload digest")
        return revision, digest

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
        table = self._table(record_type)
        validate_record_identity(record_type, record_id)
        validate_revision(revision, previous_digest)
        plaintext = canonical_payload_bytes(payload, record_id=record_id)
        digest = payload_digest(plaintext)
        aad = associated_data(context, record_type, record_id, revision, digest)
        protected = self._protector.protect(plaintext, associated_data=aad)
        if not isinstance(protected, ProtectedPayload):
            raise ValueError("payload protector must return ProtectedPayload")

        with self._tenant_transaction(context) as connection:
            latest_row = connection.execute(
                f"SELECT revision, payload_digest, previous_digest "
                f"FROM {table} WHERE tenant_id = %s AND record_id = %s "
                "ORDER BY revision DESC LIMIT 1 FOR UPDATE",
                (str(context.tenant_id), record_id),
            ).fetchone()
            if latest_row is None:
                expected_revision, expected_previous = 1, None
            else:
                if len(latest_row) < 3:
                    raise StorageError("database returned an incomplete latest revision")
                latest_revision, latest_digest = latest_row[0], latest_row[1]
                checked = self._validate_metadata_row((latest_revision, latest_digest, latest_row[2]))
                if checked is None:
                    raise StorageError("database lost the latest revision during append")
                expected_revision, expected_previous = checked[0] + 1, checked[1]
            if revision != expected_revision or previous_digest != expected_previous:
                raise RevisionConflict(
                    f"expected revision {expected_revision} with previous digest {expected_previous!r}"
                )

            inserted = connection.execute(
                f"INSERT INTO {table} "
                "(tenant_id, record_id, revision, previous_digest, payload_digest, payload_ciphertext, key_reference) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING recorded_at",
                (
                    str(context.tenant_id), record_id, revision, previous_digest,
                    digest, protected.ciphertext, protected.key_reference,
                ),
            ).fetchone()
            if inserted is None or not inserted or not isinstance(inserted[0], datetime):
                raise StorageError("database did not return the persisted timestamp")
            recorded_at = inserted[0]
            if recorded_at.tzinfo is None or recorded_at.utcoffset() is None:
                raise StorageError("database returned a timestamp without a timezone")
        return StoredRecordMetadata(record_type, record_id, revision, previous_digest, digest, recorded_at)

    def get_latest(
        self,
        context: TenantContext,
        record_type: RecordType,
        record_id: str,
    ) -> StoredRecord | None:
        table = self._table(record_type)
        validate_record_identity(record_type, record_id)
        with self._tenant_transaction(context) as connection:
            row = connection.execute(
                f"SELECT revision, previous_digest, payload_digest, payload_ciphertext, key_reference, recorded_at "
                f"FROM {table} WHERE tenant_id = %s AND record_id = %s "
                "ORDER BY revision DESC LIMIT 1",
                (str(context.tenant_id), record_id),
            ).fetchone()
        if row is None:
            return None
        if len(row) < 6:
            raise StorageError("database returned an incomplete record")
        revision, previous, digest, ciphertext, key_reference, recorded_at = row[:6]
        self._validate_metadata_row((revision, digest, previous))
        validate_revision(revision, previous)
        if not isinstance(recorded_at, datetime) or recorded_at.tzinfo is None or recorded_at.utcoffset() is None:
            raise StorageError("database returned an invalid timestamp")
        try:
            protected = ProtectedPayload(ciphertext, key_reference)
            plaintext = self._protector.unprotect(
                protected,
                associated_data=associated_data(context, record_type, record_id, revision, digest),
            )
        except Exception as exc:
            raise CorruptStoredPayload("payload authentication/decryption failed") from exc
        if not isinstance(plaintext, bytes) or payload_digest(plaintext) != digest:
            raise CorruptStoredPayload("decrypted payload digest does not match stored digest")
        try:
            payload = json.loads(plaintext.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise CorruptStoredPayload("decrypted payload is not valid UTF-8 JSON") from exc
        if not isinstance(payload, dict) or payload.get("id") != record_id:
            raise CorruptStoredPayload("decrypted payload identity does not match the stored record")
        metadata = StoredRecordMetadata(record_type, record_id, revision, previous, digest, recorded_at)
        return StoredRecord(metadata, payload)
