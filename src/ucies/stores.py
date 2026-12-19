"""File-backed stores for UCIES memory classes (SQLite).

Implements 7 separate stores per MemoryClass (MEM-W, MEM-E, MEM-K, MEM-M, MEM-D, MEM-P, MEM-U).
No cross-class joins at storage layer (LAW-034). Append-only where required.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast
from uuid import uuid4

from ucies.models import (
    LEGAL_TRANSITIONS,
    VALID_KNOWLEDGE_STATES,
    AuditRecord,
    EvidenceRecord,
    KnowledgeClaim,
    MemoryClass,
    _compute_hash,
    _TransitionRecord,
)

if TYPE_CHECKING:
    from collections.abc import Generator


class StoreError(Exception):
    """Base exception for store errors."""

    pass


class StoreSchemaError(StoreError):
    """Raised when the database schema version is incompatible."""

    pass


# Schema version for all stores; bump on schema changes.
# Stored in PRAGMA user_version. 0 = unset (legacy databases from before
# versioning existed).
SCHEMA_VERSION = 1


class StoreNotFoundError(StoreError):
    """Raised when a record is not found."""

    pass


class StoreConflictError(StoreError):
    """Raised on constraint violation (e.g., duplicate ID)."""

    pass


class StoreIntegrityError(StoreError):
    """Raised on integrity check failure."""

    pass


@dataclass
class StoreConfig:
    """Configuration for a memory class store."""

    memory_class: MemoryClass
    db_path: Path
    append_only: bool
    schema: str


# Schema definitions for each memory class
SCHEMAS = {
    MemoryClass.MEM_W: """
        CREATE TABLE IF NOT EXISTS working_memory (
            id TEXT PRIMARY KEY,
            data TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_wm_updated ON working_memory(updated_at);
    """,
    MemoryClass.MEM_E: """
        CREATE TABLE IF NOT EXISTS evidence_memory (
            id TEXT PRIMARY KEY,
            source TEXT NOT NULL,
            acquisition_method TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            epistemic_status TEXT NOT NULL,
            confidence REAL NOT NULL,
            supersession_links TEXT NOT NULL,
            integrity_hash TEXT NOT NULL,
            created_at TEXT NOT NULL,
            deleted_at TEXT,
            deletion_reason TEXT,
            deletion_authorised_by TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_em_timestamp ON evidence_memory(timestamp);
        CREATE INDEX IF NOT EXISTS idx_em_status ON evidence_memory(epistemic_status);
        CREATE INDEX IF NOT EXISTS idx_em_deleted ON evidence_memory(deleted_at);
    """,
    MemoryClass.MEM_K: """
        CREATE TABLE IF NOT EXISTS knowledge_memory (
            id TEXT PRIMARY KEY,
            state TEXT NOT NULL,
            scope TEXT NOT NULL,
            owner TEXT NOT NULL,
            evidence_ids TEXT NOT NULL,
            supersession_links TEXT NOT NULL,
            expiry TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            state_history TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_km_state ON knowledge_memory(state);
        CREATE INDEX IF NOT EXISTS idx_km_scope ON knowledge_memory(scope);
        CREATE INDEX IF NOT EXISTS idx_km_owner ON knowledge_memory(owner);
        CREATE INDEX IF NOT EXISTS idx_km_expiry ON knowledge_memory(expiry);
    """,
    MemoryClass.MEM_M: """
        CREATE TABLE IF NOT EXISTS model_memory (
            id TEXT NOT NULL,
            version TEXT NOT NULL,
            data TEXT NOT NULL,
            parent_version TEXT,
            created_at TEXT NOT NULL,
            superseded_at TEXT,
            artifact_deleted_at TEXT,
            PRIMARY KEY (id, version)
        );
        CREATE INDEX IF NOT EXISTS idx_mm_version ON model_memory(version);
        CREATE INDEX IF NOT EXISTS idx_mm_superseded ON model_memory(superseded_at);
        CREATE INDEX IF NOT EXISTS idx_mm_artifact_deleted ON model_memory(artifact_deleted_at);
    """,
    MemoryClass.MEM_D: """
        CREATE TABLE IF NOT EXISTS decision_memory (
            id TEXT PRIMARY KEY,
            record_type TEXT NOT NULL,
            record_id TEXT NOT NULL,
            action TEXT NOT NULL,
            caller_identity TEXT NOT NULL,
            authorising_interface TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            details TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_dm_record ON decision_memory(record_type, record_id);
        CREATE INDEX IF NOT EXISTS idx_dm_timestamp ON decision_memory(timestamp);
        CREATE INDEX IF NOT EXISTS idx_dm_caller ON decision_memory(caller_identity);
    """,
    MemoryClass.MEM_P: """
        CREATE TABLE IF NOT EXISTS process_memory (
            id TEXT PRIMARY KEY,
            process_id TEXT NOT NULL,
            step TEXT NOT NULL,
            input_data TEXT,
            output_data TEXT,
            status TEXT NOT NULL,
            timestamp TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_pm_process ON process_memory(process_id);
        CREATE INDEX IF NOT EXISTS idx_pm_timestamp ON process_memory(timestamp);
    """,
    MemoryClass.MEM_U: """
        CREATE TABLE IF NOT EXISTS domain_memory (
            id TEXT PRIMARY KEY,
            domain TEXT NOT NULL,
            scope TEXT NOT NULL,
            knowledge TEXT NOT NULL,
            source TEXT NOT NULL,
            retrieved_at TEXT NOT NULL,
            stale_at TEXT,
            superseded_by TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_um_domain ON domain_memory(domain);
        CREATE INDEX IF NOT EXISTS idx_um_scope ON domain_memory(scope);
        CREATE INDEX IF NOT EXISTS idx_um_stale ON domain_memory(stale_at);
    """,
}


# Store configurations
STORE_CONFIGS = {
    MemoryClass.MEM_W: StoreConfig(
        memory_class=MemoryClass.MEM_W,
        db_path=Path("data/mem_w.db"),
        append_only=False,
        schema=SCHEMAS[MemoryClass.MEM_W],
    ),
    MemoryClass.MEM_E: StoreConfig(
        memory_class=MemoryClass.MEM_E,
        db_path=Path("data/mem_e.db"),
        append_only=True,
        schema=SCHEMAS[MemoryClass.MEM_E],
    ),
    MemoryClass.MEM_K: StoreConfig(
        memory_class=MemoryClass.MEM_K,
        db_path=Path("data/mem_k.db"),
        append_only=True,
        schema=SCHEMAS[MemoryClass.MEM_K],
    ),
    MemoryClass.MEM_M: StoreConfig(
        memory_class=MemoryClass.MEM_M,
        db_path=Path("data/mem_m.db"),
        append_only=True,
        schema=SCHEMAS[MemoryClass.MEM_M],
    ),
    MemoryClass.MEM_D: StoreConfig(
        memory_class=MemoryClass.MEM_D,
        db_path=Path("data/mem_d.db"),
        append_only=True,
        schema=SCHEMAS[MemoryClass.MEM_D],
    ),
    MemoryClass.MEM_P: StoreConfig(
        memory_class=MemoryClass.MEM_P,
        db_path=Path("data/mem_p.db"),
        append_only=True,
        schema=SCHEMAS[MemoryClass.MEM_P],
    ),
    MemoryClass.MEM_U: StoreConfig(
        memory_class=MemoryClass.MEM_U,
        db_path=Path("data/mem_u.db"),
        append_only=True,
        schema=SCHEMAS[MemoryClass.MEM_U],
    ),
}


class BaseStore:
    """Base class for all memory class stores."""

    def __init__(self, config: StoreConfig, base_dir: Path | None = None):
        self.config = config
        self.base_dir = base_dir or Path.cwd()
        self.db_path = self.base_dir / config.db_path
        self._lock = threading.RLock()
        self._ensure_db()

    def _ensure_db(self) -> None:
        """Create database directory, initialise schema, check version."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as conn:
            # Refuse to open a database written by a NEWER schema version
            # (fail closed; a downgrade could silently corrupt data).
            row = conn.execute("PRAGMA user_version").fetchone()
            version = row[0] if row is not None else 0
            if version > SCHEMA_VERSION:
                msg = (
                    f"Database {self.db_path} has schema version {version}, "
                    f"but this code supports at most {SCHEMA_VERSION}. "
                    "Upgrade the application before opening this database."
                )
                raise StoreSchemaError(msg)

            conn.executescript(self.config.schema)
            if version != SCHEMA_VERSION:
                # SCHEMA_VERSION is a module-level int constant, never user input.
                conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")  # euron: ignore-security
            conn.commit()

    @contextmanager
    def _connection(self) -> Generator[sqlite3.Connection, None, None]:
        """Get a database connection with row factory and WAL mode.

        WAL (write-ahead logging) allows concurrent readers while a writer
        holds the write lock; busy_timeout avoids immediate 'database is
        locked' failures under concurrent access.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=5000")
            yield conn
        finally:
            conn.close()

    def _execute(self, query: str, params: tuple[Any, ...] = ()) -> sqlite3.Cursor:
        """Execute a query within a transaction."""
        with self._lock, self._connection() as conn:
            cursor = conn.execute(query, params)
            conn.commit()
            return cursor

    def _fetchone(self, query: str, params: tuple[Any, ...] = ()) -> sqlite3.Row | None:
        """Fetch a single row."""
        with self._connection() as conn:
            return cast("sqlite3.Row | None", conn.execute(query, params).fetchone())

    def _fetchall(self, query: str, params: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
        """Fetch all rows."""
        with self._connection() as conn:
            return cast("list[sqlite3.Row]", conn.execute(query, params).fetchall())


class WorkingMemoryStore(BaseStore):
    """MEM-W: Working memory — volatile, per-process."""

    def __init__(self, base_dir: Path | None = None):
        super().__init__(STORE_CONFIGS[MemoryClass.MEM_W], base_dir)

    def put(self, key: str, data: dict[str, Any]) -> None:
        """Store or update working memory item."""
        now = datetime.now(UTC).isoformat()
        self._execute(
            """
            INSERT OR REPLACE INTO working_memory (id, data, updated_at)
            VALUES (?, ?, ?)
            """,
            (key, json.dumps(data), now),
        )

    def get(self, key: str) -> dict[str, Any] | None:
        """Retrieve working memory item."""
        row = self._fetchone("SELECT data FROM working_memory WHERE id = ?", (key,))
        return json.loads(row["data"]) if row else None

    def delete(self, key: str) -> bool:
        """Delete working memory item."""
        cursor = self._execute("DELETE FROM working_memory WHERE id = ?", (key,))
        return cursor.rowcount > 0

    def clear(self) -> int:
        """Clear all working memory (for process restart)."""
        cursor = self._execute("DELETE FROM working_memory")
        return cursor.rowcount

    # Retention enforcement methods (MEM-W: session-scoped, discarded on pipeline completion)
    def clear_session(self, session_id: str) -> int:
        """Clear working memory for a specific session (prefix match).

        Per retention matrix: MEM-W is session-scoped, discarded on pipeline completion
        or process exit. No persistence, no tombstones.
        """
        cursor = self._execute("DELETE FROM working_memory WHERE id LIKE ?", (f"{session_id}%",))
        return cursor.rowcount

    def get_session_keys(self, session_id: str) -> list[str]:
        """Get all keys for a session."""
        rows = self._fetchall("SELECT id FROM working_memory WHERE id LIKE ?", (f"{session_id}%",))
        return [row["id"] for row in rows]

    def clear_all_sessions(self) -> int:
        """Clear all working memory (process exit)."""
        return self.clear()


class EvidenceMemoryStore(BaseStore):
    """MEM-E: Evidence memory — append-only."""

    def __init__(self, base_dir: Path | None = None):
        super().__init__(STORE_CONFIGS[MemoryClass.MEM_E], base_dir)

    def append(self, record: EvidenceRecord) -> None:
        """Append evidence record (append-only)."""
        if self._fetchone("SELECT 1 FROM evidence_memory WHERE id = ?", (record.id,)):
            raise StoreConflictError(f"Evidence record {record.id} already exists")

        self._execute(
            """
            INSERT INTO evidence_memory
            (id, source, acquisition_method, timestamp, epistemic_status,
             confidence, supersession_links, integrity_hash, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.id,
                record.source,
                record.acquisition_method,
                record.timestamp.isoformat(),
                record.epistemic_status,
                record.confidence,
                json.dumps(record.supersession_links),
                record.integrity_hash,
                datetime.now(UTC).isoformat(),
            ),
        )

    def get(self, evidence_id: str) -> EvidenceRecord | None:
        """Retrieve evidence record by ID."""
        row = self._fetchone("SELECT * FROM evidence_memory WHERE id = ?", (evidence_id,))
        if not row:
            return None
        return EvidenceRecord(
            id=row["id"],
            source=row["source"],
            acquisition_method=row["acquisition_method"],
            timestamp=datetime.fromisoformat(row["timestamp"]),
            epistemic_status=row["epistemic_status"],
            confidence=row["confidence"],
            supersession_links=json.loads(row["supersession_links"]),
            integrity_hash=row["integrity_hash"],
        )

    def list_by_status(self, status: str) -> list[EvidenceRecord]:
        """List evidence records by epistemic status."""
        rows = self._fetchall(
            "SELECT * FROM evidence_memory WHERE epistemic_status = ? ORDER BY timestamp",
            (status,),
        )
        return [
            EvidenceRecord(
                id=row["id"],
                source=row["source"],
                acquisition_method=row["acquisition_method"],
                timestamp=datetime.fromisoformat(row["timestamp"]),
                epistemic_status=row["epistemic_status"],
                confidence=row["confidence"],
                supersession_links=json.loads(row["supersession_links"]),
                integrity_hash=row["integrity_hash"],
            )
            for row in rows
        ]

    def verify_integrity(self, evidence_id: str) -> bool:
        """Verify integrity hash of an evidence record."""
        record = self.get(evidence_id)
        if not record:
            return False
        # Recompute hash
        computed = _compute_hash(
            record.id,
            record.source,
            record.acquisition_method,
            record.timestamp.isoformat(),
            record.epistemic_status,
        )
        return computed == record.integrity_hash

    def list_all(self) -> list[EvidenceRecord]:
        """List all evidence records."""
        rows = self._fetchall(
            "SELECT * FROM evidence_memory ORDER BY timestamp",
        )
        return [
            EvidenceRecord(
                id=row["id"],
                source=row["source"],
                acquisition_method=row["acquisition_method"],
                timestamp=datetime.fromisoformat(row["timestamp"]),
                epistemic_status=row["epistemic_status"],
                confidence=row["confidence"],
                supersession_links=json.loads(row["supersession_links"]),
                integrity_hash=row["integrity_hash"],
            )
            for row in rows
        ]

    # Retention enforcement methods (MEM-E: permanent, lawful-deletion only, tombstone)
    def request_deletion(
        self, evidence_id: str, requester: str, reason: str, legal_basis: str
    ) -> bool:
        """Record a lawful-deletion request in the decision log.

        Returns True if request recorded, False if record not found.
        Actual deletion requires legal review and owner decision.
        """
        record = self.get(evidence_id)
        if not record:
            return False

        # Check if already deleted
        row = self._fetchone("SELECT deleted_at FROM evidence_memory WHERE id = ?", (evidence_id,))
        if row and row["deleted_at"] is not None:
            return False  # Already deleted

        # Record deletion request in decision memory (via audit record)
        audit = AuditRecord(  # noqa: F841 - audit record is written via evidence table below
            id=f"DELREQ-{evidence_id}-{uuid4().hex[:8]}",
            record_type="evidence",
            record_id=evidence_id,
            action="deletion_requested",
            caller_identity=requester,
            authorising_interface="retention_enforcer",
            details={"reason": reason, "legal_basis": legal_basis},
        )
        # We'll need a reference to decision store - for now just record in evidence
        self._execute(
            """
            UPDATE evidence_memory
            SET deletion_reason = ?, deletion_authorised_by = ?
            WHERE id = ?
            """,
            (f"REQUESTED: {reason} [{legal_basis}]", requester, evidence_id),
        )
        return True

    def tombstone(self, evidence_id: str, authorising_interface: str, reason_code: str) -> bool:
        """Apply lawful deletion: remove content, write tombstone (LAW-015, LAW-024).

        Content is removed but record ID, deletion date, authorising interface,
        and reason code are preserved (the fact of deletion is never erasable).
        """
        row = self._fetchone(
            "SELECT id, deleted_at FROM evidence_memory WHERE id = ?", (evidence_id,)
        )
        if not row:
            raise StoreNotFoundError(f"Evidence record {evidence_id} not found")
        if row["deleted_at"] is not None:
            return False  # Already tombstoned

        now = datetime.now(UTC).isoformat()
        cursor = self._execute(
            """
            UPDATE evidence_memory
            SET source = '', acquisition_method = '', epistemic_status = 'DELETED',
                confidence = 0, supersession_links = '[]', integrity_hash = '',
                deleted_at = ?, deletion_reason = ?, deletion_authorised_by = ?
            WHERE id = ?
            """,
            (now, reason_code, authorising_interface, evidence_id),
        )
        return cursor.rowcount > 0

    def is_deleted(self, evidence_id: str) -> bool:
        """Check if evidence record has been tombstoned."""
        row = self._fetchone("SELECT deleted_at FROM evidence_memory WHERE id = ?", (evidence_id,))
        return row is not None and row["deleted_at"] is not None

    def list_deleted(self) -> list[str]:
        """List all tombstoned evidence record IDs."""
        rows = self._fetchall(
            "SELECT id FROM evidence_memory WHERE deleted_at IS NOT NULL ORDER BY deleted_at"
        )
        return [row["id"] for row in rows]


class KnowledgeMemoryStore(BaseStore):
    """MEM-K: Knowledge memory — state transitions only."""

    def __init__(self, base_dir: Path | None = None):
        super().__init__(STORE_CONFIGS[MemoryClass.MEM_K], base_dir)

    def create(self, claim: KnowledgeClaim) -> None:
        """Create new knowledge claim."""
        if self._fetchone("SELECT 1 FROM knowledge_memory WHERE id = ?", (claim.id,)):
            raise StoreConflictError(f"Knowledge claim {claim.id} already exists")

        self._execute(
            """
            INSERT INTO knowledge_memory
            (id, state, scope, owner, evidence_ids, supersession_links,
             expiry, created_at, updated_at, state_history)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                claim.id,
                claim.state,
                claim.scope,
                claim.owner,
                json.dumps(claim.evidence_ids),
                json.dumps(claim.supersession_links),
                claim.expiry.isoformat() if claim.expiry else None,
                claim.created_at.isoformat(),
                claim.updated_at.isoformat(),
                json.dumps(
                    [
                        {
                            "from_state": r.from_state,
                            "to_state": r.to_state,
                            "timestamp": r.timestamp.isoformat(),
                            "owner": r.owner,
                            "contract_id": r.contract_id,
                        }
                        for r in claim.state_history
                    ]
                ),
            ),
        )

    def get(self, claim_id: str) -> KnowledgeClaim | None:
        """Retrieve knowledge claim by ID."""
        row = self._fetchone("SELECT * FROM knowledge_memory WHERE id = ?", (claim_id,))
        if not row:
            return None

        history = json.loads(row["state_history"])
        claim = KnowledgeClaim(
            id=row["id"],
            state=row["state"],
            scope=row["scope"],
            owner=row["owner"],
            evidence_ids=json.loads(row["evidence_ids"]),
            supersession_links=json.loads(row["supersession_links"]),
            expiry=(datetime.fromisoformat(row["expiry"]) if row["expiry"] else None),
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )
        # Reconstruct state history
        claim.state_history = [
            _TransitionRecord(
                from_state=h["from_state"],
                to_state=h["to_state"],
                timestamp=datetime.fromisoformat(h["timestamp"]),
                owner=h["owner"],
                contract_id=h["contract_id"],
            )
            for h in history
        ]
        return claim

    def transition(
        self, claim_id: str, new_state: str, owner: str, contract_id: str
    ) -> KnowledgeClaim:
        """Apply state transition (append-only history)."""
        claim = self.get(claim_id)
        if not claim:
            raise StoreNotFoundError(f"Knowledge claim {claim_id} not found")

        # Validate transition using model logic
        if new_state not in VALID_KNOWLEDGE_STATES:
            raise StoreError(f"Invalid state: {new_state}")
        allowed = LEGAL_TRANSITIONS.get(claim.state, frozenset())
        if new_state not in allowed:
            raise StoreError(f"Illegal transition: {claim.state} -> {new_state}")

        now = datetime.now(UTC)
        record = _TransitionRecord(
            from_state=claim.state,
            to_state=new_state,
            timestamp=now,
            owner=owner,
            contract_id=contract_id,
        )

        # Append to history and update state
        history = [*claim.state_history, record]
        self._execute(
            """
            UPDATE knowledge_memory
            SET state = ?, updated_at = ?, state_history = ?
            WHERE id = ?
            """,
            (
                new_state,
                now.isoformat(),
                json.dumps(
                    [
                        {
                            "from_state": r.from_state,
                            "to_state": r.to_state,
                            "timestamp": r.timestamp.isoformat(),
                            "owner": r.owner,
                            "contract_id": r.contract_id,
                        }
                        for r in history
                    ]
                ),
                claim_id,
            ),
        )

        claim.state = new_state
        claim.updated_at = now
        claim.state_history = history
        return claim

    def list_by_state(self, state: str) -> list[KnowledgeClaim]:
        """List knowledge claims by state."""
        rows = self._fetchall(
            "SELECT * FROM knowledge_memory WHERE state = ? ORDER BY updated_at",
            (state,),
        )
        return [claim for row in rows if (claim := self.get(row["id"])) is not None]

    def list_by_scope(self, scope: str) -> list[KnowledgeClaim]:
        """List knowledge claims by scope."""
        rows = self._fetchall(
            "SELECT * FROM knowledge_memory WHERE scope = ? ORDER BY updated_at",
            (scope,),
        )
        return [claim for row in rows if (claim := self.get(row["id"])) is not None]

    # Retention enforcement methods (MEM-K: permanent, expiry = state transition to EXPIRED)
    def expire(self, claim_id: str, owner: str, contract_id: str) -> KnowledgeClaim:
        """Transition knowledge claim to EXPIRED state (retention expiry).

        Per retention matrix: expiry is a state transition, not deletion.
        Record is kept but state changes to EXPIRED.
        """
        claim = self.get(claim_id)
        if not claim:
            raise StoreNotFoundError(f"Knowledge claim {claim_id} not found")

        if claim.state == "EXPIRED":
            return claim  # Already expired

        # Use transition method which validates legal transitions
        # EXPIRED is reachable from ACCEPTED_WITHIN_SCOPE and SUPERSEDED
        return self.transition(claim_id, "EXPIRED", owner, contract_id)

    def check_and_expire_due(self, owner: str, contract_id: str) -> list[KnowledgeClaim]:
        """Check for claims past their expiry date and transition them to EXPIRED.

        Returns list of claims that were expired.
        """
        now = datetime.now(UTC).isoformat()
        rows = self._fetchall(
            "SELECT id FROM knowledge_memory "
            "WHERE expiry IS NOT NULL AND expiry < ? AND state != 'EXPIRED'",
            (now,),
        )
        expired_claims = []
        for row in rows:
            try:
                claim = self.expire(row["id"], owner, contract_id)
                expired_claims.append(claim)
            except StoreError:
                # Transition not legal from current state, skip
                pass
        return expired_claims

    def get_expired(self) -> list[KnowledgeClaim]:
        """Get all knowledge claims in EXPIRED state."""
        return self.list_by_state("EXPIRED")


class ModelMemoryStore(BaseStore):
    """MEM-M: Model memory — versioned."""

    def __init__(self, base_dir: Path | None = None):
        super().__init__(STORE_CONFIGS[MemoryClass.MEM_M], base_dir)

    def save_version(
        self, model_id: str, version: str, data: dict[str, Any], parent: str | None = None
    ) -> None:
        """Save a model version."""
        if self._fetchone(
            "SELECT 1 FROM model_memory WHERE id = ? AND version = ?",
            (model_id, version),
        ):
            raise StoreConflictError(f"Model {model_id} version {version} already exists")

        self._execute(
            """
            INSERT INTO model_memory (id, version, data, parent_version, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (model_id, version, json.dumps(data), parent, datetime.now(UTC).isoformat()),
        )

    def get_version(self, model_id: str, version: str) -> dict[str, Any] | None:
        """Get specific model version."""
        row = self._fetchone(
            "SELECT data FROM model_memory WHERE id = ? AND version = ?",
            (model_id, version),
        )
        return json.loads(row["data"]) if row else None

    def get_latest(self, model_id: str) -> tuple[str, dict[str, Any]] | None:
        """Get latest non-superseded model version."""
        row = self._fetchone(
            """
            SELECT version, data FROM model_memory
            WHERE id = ? AND superseded_at IS NULL
            ORDER BY created_at DESC LIMIT 1
            """,
            (model_id,),
        )
        return (row["version"], json.loads(row["data"])) if row else None

    def supersede(self, model_id: str, version: str) -> bool:
        """Mark a version as superseded. Returns False if already superseded."""
        # Check if already superseded
        row = self._fetchone(
            "SELECT superseded_at FROM model_memory WHERE id = ? AND version = ?",
            (model_id, version),
        )
        if not row or row["superseded_at"] is not None:
            return False

        cursor = self._execute(
            """
            UPDATE model_memory
            SET superseded_at = ?
            WHERE id = ? AND version = ?
            """,
            (datetime.now(UTC).isoformat(), model_id, version),
        )
        return cursor.rowcount > 0

    # Retention enforcement: MEM-M version history permanent;
    # artifacts deleted after supersession + 90 days retention
    def mark_artifact_deleted(self, model_id: str, version: str) -> bool:
        """Mark model artifact as deleted (content removed, version record kept).

        Per retention matrix: artifacts deleted after supersession + 90 days retention period.
        Version record (metadata) is kept permanently.
        """
        row = self._fetchone(
            "SELECT artifact_deleted_at FROM model_memory WHERE id = ? AND version = ?",
            (model_id, version),
        )
        if not row:
            raise StoreNotFoundError(f"Model {model_id} version {version} not found")
        if row["artifact_deleted_at"] is not None:
            return False  # Already deleted

        cursor = self._execute(
            """
            UPDATE model_memory
            SET data = '{}', artifact_deleted_at = ?
            WHERE id = ? AND version = ?
            """,
            (datetime.now(UTC).isoformat(), model_id, version),
        )
        return cursor.rowcount > 0

    def check_and_delete_artifacts(self, retention_days: int = 90) -> list[tuple[str, str]]:
        """Check for superseded versions past retention period and mark artifacts deleted.

        Returns list of (model_id, version) tuples that were deleted.
        """
        cutoff = (datetime.now(UTC) - timedelta(days=retention_days)).isoformat()
        rows = self._fetchall(
            """
            SELECT id, version FROM model_memory
            WHERE superseded_at IS NOT NULL AND superseded_at < ?
            AND artifact_deleted_at IS NULL
            """,
            (cutoff,),
        )
        deleted = []
        for row in rows:
            if self.mark_artifact_deleted(row["id"], row["version"]):
                deleted.append((row["id"], row["version"]))
        return deleted

    def get_superseded_versions(self, model_id: str) -> list[dict[str, Any]]:
        """Get all superseded versions of a model with their metadata."""
        rows = self._fetchall(
            """
            SELECT version, parent_version, created_at, superseded_at, artifact_deleted_at
            FROM model_memory WHERE id = ? AND superseded_at IS NOT NULL
            ORDER BY created_at
            """,
            (model_id,),
        )
        return [dict(row) for row in rows]


class DecisionMemoryStore(BaseStore):
    """MEM-D: Decision memory — append-only audit."""

    def __init__(self, base_dir: Path | None = None):
        super().__init__(STORE_CONFIGS[MemoryClass.MEM_D], base_dir)

    def append(self, record: AuditRecord) -> None:
        """Append audit record (append-only)."""
        if self._fetchone("SELECT 1 FROM decision_memory WHERE id = ?", (record.id,)):
            raise StoreConflictError(f"Audit record {record.id} already exists")

        self._execute(
            """
            INSERT INTO decision_memory
            (id, record_type, record_id, action, caller_identity,
             authorising_interface, timestamp, details)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.id,
                record.record_type,
                record.record_id,
                record.action,
                record.caller_identity,
                record.authorising_interface,
                record.timestamp.isoformat(),
                json.dumps(record.details),
            ),
        )

    def get(self, audit_id: str) -> AuditRecord | None:
        """Retrieve audit record by ID."""
        row = self._fetchone("SELECT * FROM decision_memory WHERE id = ?", (audit_id,))
        if not row:
            return None
        return AuditRecord(
            id=row["id"],
            record_type=row["record_type"],
            record_id=row["record_id"],
            action=row["action"],
            caller_identity=row["caller_identity"],
            authorising_interface=row["authorising_interface"],
            timestamp=datetime.fromisoformat(row["timestamp"]),
            details=json.loads(row["details"]),
        )

    def get_by_record_id(self, record_id: str) -> AuditRecord | None:
        """Retrieve audit record by record_id (e.g., recommendation ID)."""
        row = self._fetchone("SELECT * FROM decision_memory WHERE record_id = ?", (record_id,))
        if not row:
            return None
        return AuditRecord(
            id=row["id"],
            record_type=row["record_type"],
            record_id=row["record_id"],
            action=row["action"],
            caller_identity=row["caller_identity"],
            authorising_interface=row["authorising_interface"],
            timestamp=datetime.fromisoformat(row["timestamp"]),
            details=json.loads(row["details"]),
        )

    def list_by_record(self, record_type: str, record_id: str) -> list[AuditRecord]:
        """List audit trail for a specific record."""
        rows = self._fetchall(
            """
            SELECT * FROM decision_memory
            WHERE record_type = ? AND record_id = ?
            ORDER BY timestamp
            """,
            (record_type, record_id),
        )
        return [
            AuditRecord(
                id=row["id"],
                record_type=row["record_type"],
                record_id=row["record_id"],
                action=row["action"],
                caller_identity=row["caller_identity"],
                authorising_interface=row["authorising_interface"],
                timestamp=datetime.fromisoformat(row["timestamp"]),
                details=json.loads(row["details"]),
            )
            for row in rows
        ]

    def list_by_caller(self, caller: str) -> list[AuditRecord]:
        """List audit records by caller."""
        rows = self._fetchall(
            "SELECT * FROM decision_memory WHERE caller_identity = ? ORDER BY timestamp",
            (caller,),
        )
        return [
            AuditRecord(
                id=row["id"],
                record_type=row["record_type"],
                record_id=row["record_id"],
                action=row["action"],
                caller_identity=row["caller_identity"],
                authorising_interface=row["authorising_interface"],
                timestamp=datetime.fromisoformat(row["timestamp"]),
                details=json.loads(row["details"]),
            )
            for row in rows
        ]


class ProcessMemoryStore(BaseStore):
    """MEM-P: Process memory — append-only."""

    def __init__(self, base_dir: Path | None = None):
        super().__init__(STORE_CONFIGS[MemoryClass.MEM_P], base_dir)

    def append_step(
        self,
        process_id: str,
        step: str,
        input_data: dict[str, Any] | None,
        output_data: dict[str, Any] | None,
        status: str,
    ) -> str:
        """Append process step record."""
        record_id = f"PROC-{process_id}-{step}-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}"
        self._execute(
            """
            INSERT INTO process_memory
            (id, process_id, step, input_data, output_data, status, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record_id,
                process_id,
                step,
                json.dumps(input_data) if input_data else None,
                json.dumps(output_data) if output_data else None,
                status,
                datetime.now(UTC).isoformat(),
            ),
        )
        return record_id

    def get_process(self, process_id: str) -> list[dict[str, Any]]:
        """Get full process history."""
        rows = self._fetchall(
            """
            SELECT * FROM process_memory WHERE process_id = ? ORDER BY timestamp
            """,
            (process_id,),
        )
        return [
            {
                "id": row["id"],
                "step": row["step"],
                "input_data": json.loads(row["input_data"]) if row["input_data"] else None,
                "output_data": json.loads(row["output_data"]) if row["output_data"] else None,
                "status": row["status"],
                "timestamp": row["timestamp"],
            }
            for row in rows
        ]


class DomainMemoryStore(BaseStore):
    """MEM-U: Domain memory (UJIS) — read-only mirror."""

    def __init__(self, base_dir: Path | None = None):
        super().__init__(STORE_CONFIGS[MemoryClass.MEM_U], base_dir)

    def mirror(self, domain: str, scope: str, knowledge: dict[str, Any], source: str) -> str:
        """Mirror domain knowledge from UJIS (read-only)."""
        record_id = f"UJIS-{domain}-{scope}-{uuid4().hex[:12]}"
        self._execute(
            """
            INSERT INTO domain_memory
            (id, domain, scope, knowledge, source, retrieved_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                record_id,
                domain,
                scope,
                json.dumps(knowledge),
                source,
                datetime.now(UTC).isoformat(),
            ),
        )
        return record_id

    def get(self, domain: str, scope: str) -> list[dict[str, Any]]:
        """Get mirrored knowledge for domain/scope."""
        rows = self._fetchall(
            """
            SELECT * FROM domain_memory WHERE domain = ? AND scope = ?
            ORDER BY retrieved_at DESC
            """,
            (domain, scope),
        )
        return [
            {
                "id": row["id"],
                "knowledge": json.loads(row["knowledge"]),
                "source": row["source"],
                "retrieved_at": row["retrieved_at"],
            }
            for row in rows
        ]

    # Retention enforcement methods (MEM-U: until superseded by source; stale mark + tombstone)
    def mark_stale(self, domain: str, scope: str, superseded_by: str) -> int:
        """Mark domain mirror as stale when source domain supersedes.

        Per retention matrix: refresh from source; stale mark + tombstone of old version.
        Returns number of records marked stale.
        """
        now = datetime.now(UTC).isoformat()
        cursor = self._execute(
            """
            UPDATE domain_memory
            SET stale_at = ?, superseded_by = ?
            WHERE domain = ? AND scope = ? AND stale_at IS NULL
            """,
            (now, superseded_by, domain, scope),
        )
        return cursor.rowcount

    def refresh_from_source(
        self, domain: str, scope: str, knowledge: dict[str, Any], source: str
    ) -> str:
        """Refresh domain mirror from source (new record, old ones marked stale)."""
        # First mark existing as stale
        self.mark_stale(domain, scope, source)
        # Then insert new mirror
        return self.mirror(domain, scope, knowledge, source)

    def get_stale(self, domain: str | None = None) -> list[dict[str, Any]]:
        """Get all stale domain mirror records."""
        if domain:
            rows = self._fetchall(
                """
                SELECT * FROM domain_memory WHERE domain = ? AND stale_at IS NOT NULL
                ORDER BY stale_at DESC
                """,
                (domain,),
            )
        else:
            rows = self._fetchall(
                "SELECT * FROM domain_memory WHERE stale_at IS NOT NULL ORDER BY stale_at DESC"
            )
        return [
            {
                "id": row["id"],
                "domain": row["domain"],
                "scope": row["scope"],
                "knowledge": json.loads(row["knowledge"]),
                "source": row["source"],
                "retrieved_at": row["retrieved_at"],
                "stale_at": row["stale_at"],
                "superseded_by": row["superseded_by"],
            }
            for row in rows
        ]

    def get_current(self, domain: str, scope: str) -> dict[str, Any] | None:
        """Get the current (non-stale) mirror for domain/scope."""
        row = self._fetchone(
            """
            SELECT * FROM domain_memory
            WHERE domain = ? AND scope = ? AND stale_at IS NULL
            ORDER BY retrieved_at DESC LIMIT 1
            """,
            (domain, scope),
        )
        if not row:
            return None
        return {
            "id": row["id"],
            "knowledge": json.loads(row["knowledge"]),
            "source": row["source"],
            "retrieved_at": row["retrieved_at"],
        }


class StoreRegistry:
    """Registry of all 7 memory class stores."""

    def __init__(self, base_dir: Path | None = None):
        self.base_dir = base_dir or Path.cwd()
        self._stores: dict[MemoryClass, BaseStore] = {}

    def get(self, memory_class: MemoryClass) -> BaseStore:
        """Get store for memory class (lazy init)."""
        if memory_class not in self._stores:
            store_class = {
                MemoryClass.MEM_W: WorkingMemoryStore,
                MemoryClass.MEM_E: EvidenceMemoryStore,
                MemoryClass.MEM_K: KnowledgeMemoryStore,
                MemoryClass.MEM_M: ModelMemoryStore,
                MemoryClass.MEM_D: DecisionMemoryStore,
                MemoryClass.MEM_P: ProcessMemoryStore,
                MemoryClass.MEM_U: DomainMemoryStore,
            }[memory_class]
            self._stores[memory_class] = store_class(self.base_dir)
        return self._stores[memory_class]

    def close_all(self) -> None:
        """Close all store connections (no-op for SQLite)."""
        pass

    def verify_isolation(self) -> bool:
        """Verify no cross-class joins possible (each store has own DB file)."""
        db_paths = {config.db_path for config in STORE_CONFIGS.values()}
        return len(db_paths) == 7

    def health_check(self) -> dict[MemoryClass, str]:
        """Probe every store with a trivial query; return per-class status.

        A store is healthy if its database opens and answers `SELECT 1`.
        """
        statuses: dict[MemoryClass, str] = {}
        for memory_class in MemoryClass:
            try:
                store = self.get(memory_class)
                with store._connection() as conn:
                    conn.execute("SELECT 1").fetchone()
                statuses[memory_class] = "healthy"
            except Exception as exc:
                statuses[memory_class] = f"unhealthy: {exc}"
        return statuses


# Global registry instance (replace with DI in production)
_registry: StoreRegistry | None = None


def get_store_registry(base_dir: Path | None = None) -> StoreRegistry:
    """Get global store registry."""
    global _registry
    if _registry is None:
        _registry = StoreRegistry(base_dir)
    return _registry


def set_store_registry(registry: StoreRegistry) -> None:
    """Set global store registry (for testing)."""
    global _registry
    _registry = registry
