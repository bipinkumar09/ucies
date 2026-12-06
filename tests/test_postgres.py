from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from ucies.postgres import PostgresRecordStore
from ucies.storage import CorruptStoredPayload, ProtectedPayload, RevisionConflict, StorageError, TenantContext


class Cursor:
    def __init__(self, row=None):
        self._row = row

    def fetchone(self):
        return self._row


class FakeDatabase:
    def __init__(self):
        self.rows = {}
        self.calls = []
        self.events = []
        self.in_transaction = False


class FakeConnection:
    TABLES = ("ucies.entity_records", "ucies.evidence_records", "ucies.audit_records")

    def __init__(self, database):
        self.database = database

    def transaction(self):
        return Transaction(self.database)

    def execute(self, query, params=()):
        self.database.calls.append((query, params))
        self.database.events.append(("execute", query, self.database.in_transaction))
        if not self.database.in_transaction:
            raise AssertionError("adapter SQL must execute inside a transaction")
        if "set_config('ucies.tenant_id'" in query:
            return Cursor((params[0],))
        table = next((name for name in self.TABLES if name in query), None)
        if table is None:
            raise AssertionError(f"unexpected SQL: {query}")
        if query.startswith("SELECT revision, payload_digest, previous_digest"):
            tenant_id, record_id = params
            rows = self.database.rows.get((table, tenant_id, record_id), [])
            if not rows:
                return Cursor(None)
            latest = max(rows, key=lambda row: row[0])
            return Cursor((latest[0], latest[2], latest[1]))
        if query.startswith("SELECT revision, previous_digest, payload_digest"):
            tenant_id, record_id = params
            rows = self.database.rows.get((table, tenant_id, record_id), [])
            if not rows:
                return Cursor(None)
            return Cursor(max(rows, key=lambda row: row[0]))
        if query.startswith("INSERT INTO"):
            tenant_id, record_id, revision, previous, digest, ciphertext, key_reference = params
            recorded_at = datetime.now(timezone.utc)
            row = (revision, previous, digest, ciphertext, key_reference, recorded_at)
            self.database.rows.setdefault((table, tenant_id, record_id), []).append(row)
            return Cursor((recorded_at,))
        raise AssertionError(f"unexpected SQL: {query}")


class Transaction:
    def __init__(self, database):
        self.database = database

    def __enter__(self):
        if self.database.in_transaction:
            raise AssertionError("unexpected nested transaction")
        self.database.in_transaction = True
        self.database.events.append(("begin",))
        return self

    def __exit__(self, exc_type, exc, tb):
        self.database.events.append(("rollback" if exc_type else "commit",))
        self.database.in_transaction = False
        return False


class ConnectionContext:
    def __init__(self, connection):
        self.connection = connection

    def __enter__(self):
        return self.connection

    def __exit__(self, exc_type, exc, tb):
        return False


class Protector:
    def protect(self, plaintext: bytes, *, associated_data: bytes) -> ProtectedPayload:
        return ProtectedPayload(b"test-ciphertext:" + plaintext, "test-key:v1")

    def unprotect(self, payload: ProtectedPayload, *, associated_data: bytes) -> bytes:
        prefix = b"test-ciphertext:"
        if not payload.ciphertext.startswith(prefix):
            raise ValueError("bad authentication tag")
        return payload.ciphertext[len(prefix):]


def make_store():
    database = FakeDatabase()

    def connect():
        return ConnectionContext(FakeConnection(database))

    return PostgresRecordStore(connect, Protector()), database


def test_append_and_read_are_tenant_scoped_encrypted_and_digest_checked():
    store, database = make_store()
    context = TenantContext(uuid4(), "service:storage-test")
    record_id = "AIT-123e4567-e89b-42d3-a456-426614174000"
    payload = {"id": record_id, "secret": "birth-data"}

    metadata = store.append(context, "acquired_item", record_id, payload)
    table_key, row = next(iter(database.rows.items()))
    assert table_key[1] == str(context.tenant_id)
    assert row[0][3] != b'{"id":"' + record_id.encode() + b'","secret":"birth-data"}'
    assert metadata.revision == 1
    assert metadata.recorded_at.tzinfo is not None

    loaded = store.get_latest(context, "acquired_item", record_id)
    assert loaded is not None
    assert loaded.payload == payload
    assert loaded.metadata.payload_digest == metadata.payload_digest
    setting_calls = [(query, params) for query, params in database.calls if "set_config" in query]
    assert len(setting_calls) == 2
    assert all("true" in query and params == (str(context.tenant_id),) for query, params in setting_calls)
    assert [event[0] for event in database.events if event[0] in {"begin", "commit", "rollback"}] == [
        "begin", "commit", "begin", "commit"
    ]
    assert all(event[2] is True for event in database.events if event[0] == "execute")


def test_append_rolls_back_when_revision_metadata_is_invalid():
    store, database = make_store()
    context = TenantContext(uuid4(), "service:rollback-test")
    record_id = "AIT-123e4567-e89b-42d3-a456-426614174000"
    database.rows[("ucies.entity_records", str(context.tenant_id), record_id)] = [
        (0, None, "a" * 64, b"ciphertext", "test-key:v1", datetime.now(timezone.utc))
    ]

    with pytest.raises(StorageError, match="invalid revision number"):
        store.append(context, "acquired_item", record_id, {"id": record_id})

    assert database.events[-1] == ("rollback",)
    assert database.in_transaction is False


def test_append_requires_the_exact_next_revision_and_predecessor_digest():
    store, _ = make_store()
    context = TenantContext(uuid4(), "service:revision-test")
    record_id = "KNO-123e4567-e89b-42d3-a456-426614174000"
    first = store.append(context, "knowledge_claim", record_id, {"id": record_id, "state": "NEWLY_ACQUIRED"})

    second = store.append(
        context,
        "knowledge_claim",
        record_id,
        {"id": record_id, "state": "UNDER_ASSESSMENT"},
        revision=2,
        previous_digest=first.payload_digest,
    )
    assert second.revision == 2

    with pytest.raises(RevisionConflict, match="expected revision 3"):
        store.append(
            context,
            "knowledge_claim",
            record_id,
            {"id": record_id, "state": "VERIFIED"},
            revision=3,
            previous_digest=first.payload_digest,
        )


def test_same_record_id_is_isolated_between_tenants():
    store, database = make_store()
    record_id = "EV-123e4567-e89b-42d3-a456-426614174000"
    first_context = TenantContext(uuid4(), "human:first")
    second_context = TenantContext(uuid4(), "human:second")
    store.append(first_context, "evidence_record", record_id, {"id": record_id, "value": "first"})
    store.append(second_context, "evidence_record", record_id, {"id": record_id, "value": "second"})

    assert store.get_latest(first_context, "evidence_record", record_id).payload["value"] == "first"
    assert store.get_latest(second_context, "evidence_record", record_id).payload["value"] == "second"
    assert len(database.rows) == 2
    assert any("tenant_id = %s" in query for query, _ in database.calls)


def test_invalid_payload_identity_and_missing_protector_fail_before_database_use():
    database = FakeDatabase()

    def connect():
        return ConnectionContext(FakeConnection(database))

    with pytest.raises(ValueError, match="payload protector"):
        PostgresRecordStore(connect, None)

    store = PostgresRecordStore(connect, Protector())
    with pytest.raises(ValueError, match="payload id"):
        store.append(TenantContext(uuid4(), "service:test"), "audit_record", "AUD-123e4567-e89b-42d3-a456-426614174000", {"id": "AUD-wrong"})
    assert database.calls == []


def test_bad_ciphertext_fails_closed_on_read():
    store, database = make_store()
    context = TenantContext(uuid4(), "service:corruption-test")
    record_id = "AUD-123e4567-e89b-42d3-a456-426614174000"
    store.append(context, "audit_record", record_id, {"id": record_id, "action": "read"})
    table_key = next(iter(database.rows))
    row = database.rows[table_key][0]
    database.rows[table_key][0] = (*row[:3], b"tampered", *row[4:])

    with pytest.raises(CorruptStoredPayload, match="authentication/decryption"):
        store.get_latest(context, "audit_record", record_id)


def test_payload_digest_mismatch_fails_closed_on_read():
    store, database = make_store()
    context = TenantContext(uuid4(), "service:digest-test")
    record_id = "EV-123e4567-e89b-42d3-a456-426614174000"
    store.append(context, "evidence_record", record_id, {"id": record_id, "value": "trusted"})
    table_key = next(iter(database.rows))
    row = database.rows[table_key][0]
    database.rows[table_key][0] = (*row[:2], "f" * 64, *row[3:])

    with pytest.raises(CorruptStoredPayload, match="digest"):
        store.get_latest(context, "evidence_record", record_id)


def test_migrations_define_rls_append_only_triggers_and_guarded_rollback():
    migration = Path("migrations/0001_persistence.sql").read_text()
    rollback = Path("migrations/0001_persistence.down.sql").read_text()

    assert migration.count("FORCE ROW LEVEL SECURITY") == 4
    assert migration.count("BEFORE TRUNCATE") == 4
    assert "current_setting('ucies.tenant_id', true)" in migration
    assert "BEFORE UPDATE OR DELETE" in migration
    assert "refusing rollback" in rollback
    assert "CASCADE" not in rollback
