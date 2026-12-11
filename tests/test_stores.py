"""Tests for UCIES file-backed stores (SQLite)."""

from __future__ import annotations

import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from ucies.models import (
    AuditRecord,
    EvidenceRecord,
    KnowledgeClaim,
    MemoryClass,
)
from ucies.stores import (
    DecisionMemoryStore,
    DomainMemoryStore,
    EvidenceMemoryStore,
    KnowledgeMemoryStore,
    ModelMemoryStore,
    ProcessMemoryStore,
    StoreConflictError,
    StoreError,
    StoreNotFoundError,
    StoreRegistry,
    WorkingMemoryStore,
    get_store_registry,
    set_store_registry,
)


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test databases."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def registry(temp_dir):
    """Create a store registry with temp directory."""
    reg = StoreRegistry(temp_dir)
    # Replace global for tests that use it
    old_registry = None
    import ucies.stores as stores_module

    old_registry = stores_module._registry
    set_store_registry(reg)
    yield reg
    set_store_registry(old_registry)


class TestWorkingMemoryStore:
    """Tests for MEM-W: Working memory (volatile, per-process)."""

    def test_put_and_get(self, temp_dir):
        store = WorkingMemoryStore(temp_dir)
        store.put("key1", {"value": "test", "number": 42})
        result = store.get("key1")
        assert result == {"value": "test", "number": 42}

    def test_get_nonexistent(self, temp_dir):
        store = WorkingMemoryStore(temp_dir)
        result = store.get("nonexistent")
        assert result is None

    def test_update(self, temp_dir):
        store = WorkingMemoryStore(temp_dir)
        store.put("key1", {"v": 1})
        store.put("key1", {"v": 2})
        result = store.get("key1")
        assert result == {"v": 2}

    def test_delete(self, temp_dir):
        store = WorkingMemoryStore(temp_dir)
        store.put("key1", {"v": 1})
        assert store.delete("key1") is True
        assert store.get("key1") is None
        assert store.delete("key1") is False

    def test_clear(self, temp_dir):
        store = WorkingMemoryStore(temp_dir)
        store.put("key1", {"v": 1})
        store.put("key2", {"v": 2})
        count = store.clear()
        assert count == 2
        assert store.get("key1") is None
        assert store.get("key2") is None

    # Retention enforcement tests (MEM-W: session-scoped)
    def test_clear_session(self, temp_dir):
        store = WorkingMemoryStore(temp_dir)
        store.put("sess-1-key1", {"v": 1})
        store.put("sess-1-key2", {"v": 2})
        store.put("sess-2-key1", {"v": 3})
        count = store.clear_session("sess-1")
        assert count == 2
        assert store.get("sess-1-key1") is None
        assert store.get("sess-1-key2") is None
        assert store.get("sess-2-key1") == {"v": 3}

    def test_get_session_keys(self, temp_dir):
        store = WorkingMemoryStore(temp_dir)
        store.put("sess-1-key1", {"v": 1})
        store.put("sess-1-key2", {"v": 2})
        store.put("sess-2-key1", {"v": 3})
        keys = store.get_session_keys("sess-1")
        assert len(keys) == 2
        assert "sess-1-key1" in keys
        assert "sess-1-key2" in keys

    def test_clear_all_sessions(self, temp_dir):
        store = WorkingMemoryStore(temp_dir)
        store.put("sess-1-key1", {"v": 1})
        store.put("sess-2-key1", {"v": 2})
        count = store.clear_all_sessions()
        assert count == 2
        assert store.get("sess-1-key1") is None
        assert store.get("sess-2-key1") is None


class TestEvidenceMemoryStore:
    """Tests for MEM-E: Evidence memory (append-only)."""

    def test_append_and_get(self, temp_dir):
        store = EvidenceMemoryStore(temp_dir)
        confidence = 0.9
        record = EvidenceRecord(
            id="EV-1000",
            source="test-source",
            acquisition_method="manual",
            timestamp=datetime.now(UTC),
            epistemic_status="OBSERVED",
            confidence=confidence,
            supersession_links=[],
        )
        store.append(record)
        retrieved = store.get("EV-1000")
        assert retrieved is not None
        assert retrieved.id == "EV-1000"
        assert retrieved.source == "test-source"
        assert retrieved.confidence == confidence

    def test_append_duplicate_raises(self, temp_dir):
        store = EvidenceMemoryStore(temp_dir)
        record = EvidenceRecord(
            id="EV-1000",
            source="test-source",
            acquisition_method="manual",
            timestamp=datetime.now(UTC),
            epistemic_status="OBSERVED",
            confidence=0.9,
        )
        store.append(record)
        with pytest.raises(StoreConflictError):
            store.append(record)

    def test_list_by_status(self, temp_dir):
        store = EvidenceMemoryStore(temp_dir)
        for i, status in enumerate(["OBSERVED", "REPORTED", "OBSERVED"]):
            record = EvidenceRecord(
                id=f"EV-{1000 + i}",
                source=f"source-{i}",
                acquisition_method="manual",
                timestamp=datetime.now(UTC),
                epistemic_status=status,
                confidence=0.8,
            )
            store.append(record)
        observed = store.list_by_status("OBSERVED")
        expected_observed = 2
        assert len(observed) == expected_observed
        reported = store.list_by_status("REPORTED")
        expected_reported = 1
        assert len(reported) == expected_reported

    def test_verify_integrity(self, temp_dir):
        store = EvidenceMemoryStore(temp_dir)
        record = EvidenceRecord(
            id="EV-1000",
            source="test-source",
            acquisition_method="manual",
            timestamp=datetime.now(UTC),
            epistemic_status="OBSERVED",
            confidence=0.9,
        )
        store.append(record)
        assert store.verify_integrity("EV-1000") is True
        assert store.verify_integrity("EV-9999") is False

    # Retention enforcement tests (MEM-E: permanent, lawful-deletion only, tombstone)
    def test_request_deletion(self, temp_dir):
        store = EvidenceMemoryStore(temp_dir)
        record = EvidenceRecord(
            id="EV-1000",
            source="test-source",
            acquisition_method="manual",
            timestamp=datetime.now(UTC),
            epistemic_status="OBSERVED",
            confidence=0.9,
        )
        store.append(record)
        # Request deletion
        result = store.request_deletion("EV-1000", "user-1", "GDPR request", "GDPR Art. 17")
        assert result is True
        # Check deletion reason recorded
        row = store._fetchone(
            "SELECT deletion_reason, deletion_authorised_by FROM evidence_memory WHERE id = ?",
            ("EV-1000",),
        )
        assert row is not None
        assert "GDPR request" in row["deletion_reason"]
        assert row["deletion_authorised_by"] == "user-1"
        # Record still exists, not deleted
        assert store.is_deleted("EV-1000") is False

    def test_request_deletion_nonexistent(self, temp_dir):
        store = EvidenceMemoryStore(temp_dir)
        result = store.request_deletion("EV-9999", "user-1", "reason", "legal_basis")
        assert result is False

    def test_tombstone(self, temp_dir):
        store = EvidenceMemoryStore(temp_dir)
        record = EvidenceRecord(
            id="EV-1000",
            source="test-source",
            acquisition_method="manual",
            timestamp=datetime.now(UTC),
            epistemic_status="OBSERVED",
            confidence=0.9,
        )
        store.append(record)
        # Apply tombstone (lawful deletion)
        result = store.tombstone("EV-1000", "legal-reviewer", "GDPR-ART17")
        assert result is True
        assert store.is_deleted("EV-1000") is True
        # Content removed, but record ID preserved
        row = store._fetchone(
            "SELECT id, source, epistemic_status, deleted_at FROM evidence_memory WHERE id = ?",
            ("EV-1000",),
        )
        assert row["id"] == "EV-1000"
        assert not row["source"]  # Content removed
        assert row["epistemic_status"] == "DELETED"
        assert row["deleted_at"] is not None

    def test_tombstone_already_deleted(self, temp_dir):
        store = EvidenceMemoryStore(temp_dir)
        record = EvidenceRecord(
            id="EV-1000",
            source="test-source",
            acquisition_method="manual",
            timestamp=datetime.now(UTC),
            epistemic_status="OBSERVED",
            confidence=0.9,
        )
        store.append(record)
        store.tombstone("EV-1000", "reviewer", "REASON")
        # Second tombstone should return False
        result = store.tombstone("EV-1000", "reviewer", "REASON")
        assert result is False

    def test_tombstone_nonexistent(self, temp_dir):
        store = EvidenceMemoryStore(temp_dir)
        with pytest.raises(StoreNotFoundError):
            store.tombstone("EV-9999", "reviewer", "REASON")

    def test_list_deleted(self, temp_dir):
        store = EvidenceMemoryStore(temp_dir)
        for i in range(3):
            record = EvidenceRecord(
                id=f"EV-{1000 + i}",
                source=f"source-{i}",
                acquisition_method="manual",
                timestamp=datetime.now(UTC),
                epistemic_status="OBSERVED",
                confidence=0.8,
            )
            store.append(record)
        store.tombstone("EV-1000", "reviewer", "REASON")
        store.tombstone("EV-1002", "reviewer", "REASON")
        deleted = store.list_deleted()
        assert len(deleted) == 2
        assert "EV-1000" in deleted
        assert "EV-1002" in deleted


class TestKnowledgeMemoryStore:
    """Tests for MEM-K: Knowledge memory (state transitions only)."""

    def test_create_and_get(self, temp_dir):
        store = KnowledgeMemoryStore(temp_dir)
        claim = KnowledgeClaim(
            id="KNO-1000",
            state="NEWLY_ACQUIRED",
            scope="test-scope",
            owner="test-owner",
            evidence_ids=["EV-1000"],
        )
        store.create(claim)
        retrieved = store.get("KNO-1000")
        assert retrieved is not None
        assert retrieved.id == "KNO-1000"
        assert retrieved.state == "NEWLY_ACQUIRED"
        assert retrieved.scope == "test-scope"

    def test_create_duplicate_raises(self, temp_dir):
        store = KnowledgeMemoryStore(temp_dir)
        claim = KnowledgeClaim(
            id="KNO-1000",
            state="NEWLY_ACQUIRED",
            scope="test-scope",
            owner="test-owner",
        )
        store.create(claim)
        with pytest.raises(StoreConflictError):
            store.create(claim)

    def test_legal_transition(self, temp_dir):
        store = KnowledgeMemoryStore(temp_dir)
        claim = KnowledgeClaim(
            id="KNO-1000",
            state="NEWLY_ACQUIRED",
            scope="test-scope",
            owner="test-owner",
        )
        store.create(claim)
        # Legal transition: NEWLY_ACQUIRED -> UNDER_ASSESSMENT
        updated = store.transition("KNO-1000", "UNDER_ASSESSMENT", "reviewer", "contract-001")
        assert updated.state == "UNDER_ASSESSMENT"
        assert len(updated.state_history) == 1
        assert updated.state_history[0].from_state == "NEWLY_ACQUIRED"
        assert updated.state_history[0].to_state == "UNDER_ASSESSMENT"

    def test_illegal_transition_raises(self, temp_dir):
        store = KnowledgeMemoryStore(temp_dir)
        claim = KnowledgeClaim(
            id="KNO-1000",
            state="NEWLY_ACQUIRED",
            scope="test-scope",
            owner="test-owner",
        )
        store.create(claim)
        # Illegal: NEWLY_ACQUIRED -> VERIFIED (must go through UNDER_ASSESSMENT)
        with pytest.raises(StoreError, match="Illegal transition"):
            store.transition("KNO-1000", "VERIFIED", "reviewer", "contract-001")

    def test_invalid_state_raises(self, temp_dir):
        store = KnowledgeMemoryStore(temp_dir)
        claim = KnowledgeClaim(
            id="KNO-1000",
            state="NEWLY_ACQUIRED",
            scope="test-scope",
            owner="test-owner",
        )
        store.create(claim)
        with pytest.raises(StoreError, match="Invalid state"):
            store.transition("KNO-1000", "INVALID_STATE", "reviewer", "contract-001")

    def test_nonexistent_claim_raises(self, temp_dir):
        store = KnowledgeMemoryStore(temp_dir)
        with pytest.raises(StoreNotFoundError):
            store.transition("KNO-9999", "UNDER_ASSESSMENT", "reviewer", "contract-001")

    def test_list_by_state(self, temp_dir):
        store = KnowledgeMemoryStore(temp_dir)
        for i, state in enumerate(["NEWLY_ACQUIRED", "UNDER_ASSESSMENT", "NEWLY_ACQUIRED"]):
            claim = KnowledgeClaim(
                id=f"KNO-{1000 + i}",
                state=state,
                scope="test-scope",
                owner="test-owner",
            )
            store.create(claim)
        newly = store.list_by_state("NEWLY_ACQUIRED")
        assert len(newly) == 2
        under = store.list_by_state("UNDER_ASSESSMENT")
        assert len(under) == 1

    def test_list_by_scope(self, temp_dir):
        store = KnowledgeMemoryStore(temp_dir)
        claim1 = KnowledgeClaim(
            id="KNO-1000",
            state="NEWLY_ACQUIRED",
            scope="scope-a",
            owner="owner-1",
        )
        claim2 = KnowledgeClaim(
            id="KNO-1001",
            state="NEWLY_ACQUIRED",
            scope="scope-b",
            owner="owner-2",
        )
        store.create(claim1)
        store.create(claim2)
        scope_a = store.list_by_scope("scope-a")
        assert len(scope_a) == 1
        assert scope_a[0].id == "KNO-1000"

    def test_superseded_retrievable(self, temp_dir):
        """LAW-015: superseded items remain retrievable."""
        store = KnowledgeMemoryStore(temp_dir)
        claim = KnowledgeClaim(
            id="KNO-1000",
            state="NEWLY_ACQUIRED",
            scope="test-scope",
            owner="test-owner",
        )
        store.create(claim)
        # Transition through full lifecycle to RETRACTED
        store.transition("KNO-1000", "UNDER_ASSESSMENT", "r1", "c1")
        store.transition("KNO-1000", "VERIFIED", "r2", "c2")
        store.transition("KNO-1000", "ACCEPTED_WITHIN_SCOPE", "r3", "c3")
        store.transition("KNO-1000", "DEPRECATED", "r4", "c4")
        store.transition("KNO-1000", "SUPERSEDED", "r5", "c5")
        store.transition("KNO-1000", "RETRACTED", "r6", "c6")

        retrieved = store.get("KNO-1000")
        assert retrieved is not None
        assert retrieved.state == "RETRACTED"
        assert len(retrieved.state_history) == 6

    # Retention enforcement tests (MEM-K: permanent, expiry = state transition to EXPIRED)
    def test_expire(self, temp_dir):
        store = KnowledgeMemoryStore(temp_dir)
        claim = KnowledgeClaim(
            id="KNO-1000",
            state="NEWLY_ACQUIRED",
            scope="test-scope",
            owner="test-owner",
        )
        store.create(claim)
        # Transition to a state from which EXPIRED is reachable
        store.transition("KNO-1000", "UNDER_ASSESSMENT", "reviewer", "c1")
        store.transition("KNO-1000", "VERIFIED", "reviewer", "c2")
        store.transition("KNO-1000", "ACCEPTED_WITHIN_SCOPE", "owner", "c3")
        # Now expire
        expired = store.expire("KNO-1000", "system", "retention-policy")
        assert expired.state == "EXPIRED"
        assert expired.id == "KNO-1000"

    def test_expire_already_expired(self, temp_dir):
        store = KnowledgeMemoryStore(temp_dir)
        claim = KnowledgeClaim(
            id="KNO-1000",
            state="NEWLY_ACQUIRED",
            scope="test-scope",
            owner="test-owner",
        )
        store.create(claim)
        store.transition("KNO-1000", "UNDER_ASSESSMENT", "reviewer", "c1")
        store.transition("KNO-1000", "VERIFIED", "reviewer", "c2")
        store.transition("KNO-1000", "ACCEPTED_WITHIN_SCOPE", "owner", "c3")
        store.expire("KNO-1000", "system", "retention-policy")
        # Second expire should return same claim
        expired = store.expire("KNO-1000", "system", "retention-policy")
        assert expired.state == "EXPIRED"

    def test_check_and_expire_due(self, temp_dir):
        store = KnowledgeMemoryStore(temp_dir)
        # Create claim with expiry in the past
        past = (datetime.now(UTC) - timedelta(days=1)).isoformat()
        claim = KnowledgeClaim(
            id="KNO-1000",
            state="NEWLY_ACQUIRED",
            scope="test-scope",
            owner="test-owner",
            expiry=datetime.fromisoformat(past),
        )
        store.create(claim)
        store.transition("KNO-1000", "UNDER_ASSESSMENT", "reviewer", "c1")
        store.transition("KNO-1000", "VERIFIED", "reviewer", "c2")
        store.transition("KNO-1000", "ACCEPTED_WITHIN_SCOPE", "owner", "c3")
        # Check and expire
        expired = store.check_and_expire_due("system", "retention-policy")
        assert len(expired) == 1
        assert expired[0].id == "KNO-1000"
        assert expired[0].state == "EXPIRED"

    def test_check_and_expire_due_no_expiry(self, temp_dir):
        store = KnowledgeMemoryStore(temp_dir)
        claim = KnowledgeClaim(
            id="KNO-1000",
            state="NEWLY_ACQUIRED",
            scope="test-scope",
            owner="test-owner",
            # No expiry set
        )
        store.create(claim)
        store.transition("KNO-1000", "UNDER_ASSESSMENT", "reviewer", "c1")
        store.transition("KNO-1000", "VERIFIED", "reviewer", "c2")
        store.transition("KNO-1000", "ACCEPTED_WITHIN_SCOPE", "owner", "c3")
        expired = store.check_and_expire_due("system", "retention-policy")
        assert len(expired) == 0

    def test_get_expired(self, temp_dir):
        store = KnowledgeMemoryStore(temp_dir)
        # Create expired claim
        claim = KnowledgeClaim(
            id="KNO-1000",
            state="NEWLY_ACQUIRED",
            scope="test-scope",
            owner="test-owner",
        )
        store.create(claim)
        store.transition("KNO-1000", "UNDER_ASSESSMENT", "reviewer", "c1")
        store.transition("KNO-1000", "VERIFIED", "reviewer", "c2")
        store.transition("KNO-1000", "ACCEPTED_WITHIN_SCOPE", "owner", "c3")
        store.expire("KNO-1000", "system", "retention-policy")
        # Create non-expired claim
        claim2 = KnowledgeClaim(
            id="KNO-1001",
            state="NEWLY_ACQUIRED",
            scope="test-scope",
            owner="test-owner",
        )
        store.create(claim2)
        expired = store.get_expired()
        assert len(expired) == 1
        assert expired[0].id == "KNO-1000"


class TestModelMemoryStore:
    """Tests for MEM-M: Model memory (versioned)."""

    def test_save_and_get_version(self, temp_dir):
        store = ModelMemoryStore(temp_dir)
        store.save_version("model-1", "v1.0", {"param": 1})
        store.save_version("model-1", "v1.1", {"param": 2}, parent="v1.0")
        v1 = store.get_version("model-1", "v1.0")
        v1_1 = store.get_version("model-1", "v1.1")
        assert v1 == {"param": 1}
        assert v1_1 == {"param": 2}

    def test_duplicate_version_raises(self, temp_dir):
        store = ModelMemoryStore(temp_dir)
        store.save_version("model-1", "v1.0", {"param": 1})
        with pytest.raises(StoreConflictError):
            store.save_version("model-1", "v1.0", {"param": 2})

    def test_get_latest(self, temp_dir):
        store = ModelMemoryStore(temp_dir)
        store.save_version("model-1", "v1.0", {"param": 1})
        store.save_version("model-1", "v1.1", {"param": 2})
        store.save_version("model-1", "v1.2", {"param": 3})
        version, data = store.get_latest("model-1")
        assert version == "v1.2"
        assert data == {"param": 3}

    def test_supersede(self, temp_dir):
        store = ModelMemoryStore(temp_dir)
        store.save_version("model-1", "v1.0", {"param": 1})
        store.save_version("model-1", "v1.1", {"param": 2})
        assert store.supersede("model-1", "v1.0") is True
        # v1.0 is now superseded, v1.1 is latest
        version, _ = store.get_latest("model-1")
        assert version == "v1.1"
        # Superseding again should return False
        assert store.supersede("model-1", "v1.0") is False

    # Retention enforcement tests (MEM-M: version history permanent; artifacts until superseded + 90 days)
    def test_mark_artifact_deleted(self, temp_dir):
        store = ModelMemoryStore(temp_dir)
        store.save_version("model-1", "v1.0", {"param": 1})
        store.save_version("model-1", "v1.1", {"param": 2})
        store.supersede("model-1", "v1.0")
        # Mark artifact deleted
        result = store.mark_artifact_deleted("model-1", "v1.0")
        assert result is True
        # Data should be empty dict
        data = store.get_version("model-1", "v1.0")
        assert data == {}
        # Version record still exists
        row = store._fetchone(
            "SELECT artifact_deleted_at FROM model_memory WHERE id = ? AND version = ?",
            ("model-1", "v1.0"),
        )
        assert row["artifact_deleted_at"] is not None

    def test_mark_artifact_deleted_already_deleted(self, temp_dir):
        store = ModelMemoryStore(temp_dir)
        store.save_version("model-1", "v1.0", {"param": 1})
        store.supersede("model-1", "v1.0")
        store.mark_artifact_deleted("model-1", "v1.0")
        # Second call should return False
        result = store.mark_artifact_deleted("model-1", "v1.0")
        assert result is False

    def test_mark_artifact_deleted_nonexistent(self, temp_dir):
        store = ModelMemoryStore(temp_dir)
        with pytest.raises(StoreNotFoundError):
            store.mark_artifact_deleted("model-1", "v9.9")

    def test_check_and_delete_artifacts(self, temp_dir):
        store = ModelMemoryStore(temp_dir)
        store.save_version("model-1", "v1.0", {"param": 1})
        store.save_version("model-1", "v1.1", {"param": 2})
        store.supersede("model-1", "v1.0")
        # Manually set superseded_at to old date
        old_date = (datetime.now(UTC) - timedelta(days=100)).isoformat()
        store._execute(
            "UPDATE model_memory SET superseded_at = ? WHERE id = ? AND version = ?",
            (old_date, "model-1", "v1.0"),
        )
        # Check and delete with 90 day retention
        deleted = store.check_and_delete_artifacts(retention_days=90)
        assert len(deleted) == 1
        assert deleted[0] == ("model-1", "v1.0")

    def test_check_and_delete_artifacts_within_retention(self, temp_dir):
        store = ModelMemoryStore(temp_dir)
        store.save_version("model-1", "v1.0", {"param": 1})
        store.supersede("model-1", "v1.0")
        # Superseded recently (within retention period)
        deleted = store.check_and_delete_artifacts(retention_days=90)
        assert len(deleted) == 0

    def test_get_superseded_versions(self, temp_dir):
        store = ModelMemoryStore(temp_dir)
        store.save_version("model-1", "v1.0", {"param": 1})
        store.save_version("model-1", "v1.1", {"param": 2})
        store.save_version("model-1", "v1.2", {"param": 3})
        store.supersede("model-1", "v1.0")
        store.supersede("model-1", "v1.1")
        superseded = store.get_superseded_versions("model-1")
        assert len(superseded) == 2
        assert superseded[0]["version"] == "v1.0"
        assert superseded[1]["version"] == "v1.1"


class TestDecisionMemoryStore:
    """Tests for MEM-D: Decision memory (append-only audit)."""

    def test_append_and_get(self, temp_dir):
        store = DecisionMemoryStore(temp_dir)
        record = AuditRecord(
            id="AUD-1000",
            record_type="knowledge_claim",
            record_id="KNO-1000",
            action="transition",
            caller_identity="user-1",
            authorising_interface="cli",
            timestamp=datetime.now(UTC),
            details={"from": "NEWLY_ACQUIRED", "to": "UNDER_ASSESSMENT"},
        )
        store.append(record)
        retrieved = store.get("AUD-1000")
        assert retrieved is not None
        assert retrieved.action == "transition"
        assert retrieved.caller_identity == "user-1"

    def test_append_duplicate_raises(self, temp_dir):
        store = DecisionMemoryStore(temp_dir)
        record = AuditRecord(
            id="AUD-1000",
            record_type="knowledge_claim",
            record_id="KNO-1000",
            action="transition",
            caller_identity="user-1",
            authorising_interface="cli",
            timestamp=datetime.now(UTC),
        )
        store.append(record)
        with pytest.raises(StoreConflictError):
            store.append(record)

    def test_list_by_record(self, temp_dir):
        store = DecisionMemoryStore(temp_dir)
        for i, action in enumerate(["create", "transition", "transition"]):
            record = AuditRecord(
                id=f"AUD-{1000 + i}",
                record_type="knowledge_claim",
                record_id="KNO-1000",
                action=action,
                caller_identity="user-1",
                authorising_interface="cli",
                timestamp=datetime.now(UTC),
            )
            store.append(record)
        trail = store.list_by_record("knowledge_claim", "KNO-1000")
        assert len(trail) == 3
        assert [r.action for r in trail] == ["create", "transition", "transition"]

    def test_list_by_caller(self, temp_dir):
        store = DecisionMemoryStore(temp_dir)
        for i, caller in enumerate(["user-1", "user-2", "user-1"]):
            record = AuditRecord(
                id=f"AUD-{1000 + i}",
                record_type="knowledge_claim",
                record_id=f"KNO-{1000 + i}",
                action="create",
                caller_identity=caller,
                authorising_interface="cli",
                timestamp=datetime.now(UTC),
            )
            store.append(record)
        user1 = store.list_by_caller("user-1")
        assert len(user1) == 2
        user2 = store.list_by_caller("user-2")
        assert len(user2) == 1


class TestProcessMemoryStore:
    """Tests for MEM-P: Process memory (append-only)."""

    def test_append_step(self, temp_dir):
        store = ProcessMemoryStore(temp_dir)
        record_id = store.append_step(
            "proc-1", "step-1", {"input": "data"}, {"output": "result"}, "completed"
        )
        assert record_id.startswith("PROC-proc-1-step-1-")
        history = store.get_process("proc-1")
        assert len(history) == 1
        assert history[0]["step"] == "step-1"
        assert history[0]["status"] == "completed"

    def test_multiple_steps(self, temp_dir):
        store = ProcessMemoryStore(temp_dir)
        store.append_step("proc-1", "step-1", {"in": 1}, {"out": 1}, "completed")
        store.append_step("proc-1", "step-2", {"in": 2}, {"out": 2}, "completed")
        history = store.get_process("proc-1")
        assert len(history) == 2
        assert history[0]["step"] == "step-1"
        assert history[1]["step"] == "step-2"


class TestDomainMemoryStore:
    """Tests for MEM-U: Domain memory (UJIS read-only mirror)."""

    def test_mirror_and_get(self, temp_dir):
        store = DomainMemoryStore(temp_dir)
        record_id = store.mirror("finance", "budget", {"total": 1000}, "ujis-finance")
        assert record_id.startswith("UJIS-finance-budget-")
        knowledge = store.get("finance", "budget")
        assert len(knowledge) == 1
        assert knowledge[0]["knowledge"] == {"total": 1000}
        assert knowledge[0]["source"] == "ujis-finance"

    def test_multiple_mirrors(self, temp_dir):
        store = DomainMemoryStore(temp_dir)
        store.mirror("finance", "budget", {"total": 1000}, "ujis-finance")
        store.mirror("finance", "budget", {"total": 1100}, "ujis-finance")
        store.mirror("hr", "employees", {"count": 50}, "ujis-hr")
        finance = store.get("finance", "budget")
        assert len(finance) == 2
        # Most recent first
        assert finance[0]["knowledge"]["total"] == 1100
        hr = store.get("hr", "employees")
        assert len(hr) == 1

    # Retention enforcement tests (MEM-U: until superseded by source; stale mark + tombstone)
    def test_mark_stale(self, temp_dir):
        store = DomainMemoryStore(temp_dir)
        store.mirror("finance", "budget", {"total": 1000}, "ujis-finance")
        store.mirror("finance", "budget", {"total": 1100}, "ujis-finance")
        # Mark stale
        count = store.mark_stale("finance", "budget", "ujis-finance-v2")
        assert count == 2  # Both records marked stale
        # Check stale records
        stale = store.get_stale("finance")
        assert len(stale) == 2
        for s in stale:
            assert s["stale_at"] is not None
            assert s["superseded_by"] == "ujis-finance-v2"

    def test_refresh_from_source(self, temp_dir):
        store = DomainMemoryStore(temp_dir)
        store.mirror("finance", "budget", {"total": 1000}, "ujis-finance")
        # Refresh from source
        new_id = store.refresh_from_source("finance", "budget", {"total": 1200}, "ujis-finance-v2")
        # Old records marked stale
        stale = store.get_stale("finance")
        assert len(stale) == 1
        # New record is current
        current = store.get_current("finance", "budget")
        assert current is not None
        assert current["knowledge"] == {"total": 1200}
        assert current["source"] == "ujis-finance-v2"
        assert current["id"] == new_id

    def test_get_stale(self, temp_dir):
        store = DomainMemoryStore(temp_dir)
        store.mirror("finance", "budget", {"total": 1000}, "ujis-finance")
        store.mirror("hr", "employees", {"count": 50}, "ujis-hr")
        store.mark_stale("finance", "budget", "ujis-finance-v2")
        # Get all stale
        all_stale = store.get_stale()
        assert len(all_stale) == 1
        # Get stale for specific domain
        finance_stale = store.get_stale("finance")
        assert len(finance_stale) == 1
        hr_stale = store.get_stale("hr")
        assert len(hr_stale) == 0

    def test_get_current(self, temp_dir):
        store = DomainMemoryStore(temp_dir)
        store.mirror("finance", "budget", {"total": 1000}, "ujis-finance")
        current = store.get_current("finance", "budget")
        assert current is not None
        assert current["knowledge"] == {"total": 1000}
        # After marking stale
        store.mark_stale("finance", "budget", "ujis-finance-v2")
        current = store.get_current("finance", "budget")
        assert current is None  # No non-stale records
        # After refresh
        store.refresh_from_source("finance", "budget", {"total": 1200}, "ujis-finance-v2")
        current = store.get_current("finance", "budget")
        assert current is not None
        assert current["knowledge"] == {"total": 1200}


class TestStoreRegistry:
    """Tests for StoreRegistry (all 7 stores)."""

    def test_get_all_stores(self, temp_dir):
        reg = StoreRegistry(temp_dir)
        for mc in MemoryClass:
            store = reg.get(mc)
            assert store is not None

    def test_verify_isolation(self, temp_dir):
        reg = StoreRegistry(temp_dir)
        assert reg.verify_isolation() is True

    def test_global_registry(self, temp_dir):
        reg = get_store_registry(temp_dir)
        store = reg.get(MemoryClass.MEM_E)
        assert isinstance(store, EvidenceMemoryStore)
        # Same instance on second call
        reg2 = get_store_registry(temp_dir)
        assert reg2 is reg


class TestStoresIntegration:
    """Integration tests across stores."""

    def test_full_knowledge_lifecycle(self, temp_dir):
        """Test complete knowledge claim lifecycle across stores."""
        reg = StoreRegistry(temp_dir)

        # 1. Evidence comes in (MEM-E)
        evidence_store = reg.get(MemoryClass.MEM_E)
        evidence = EvidenceRecord(
            id="EV-1000",
            source="sensor-1",
            acquisition_method="automated",
            timestamp=datetime.now(UTC),
            epistemic_status="OBSERVED",
            confidence=0.95,
        )
        evidence_store.append(evidence)

        # 2. Knowledge claim created (MEM-K)
        knowledge_store = reg.get(MemoryClass.MEM_K)
        claim = KnowledgeClaim(
            id="KNO-1000",
            state="NEWLY_ACQUIRED",
            scope="sensor-data",
            owner="system",
            evidence_ids=["EV-1000"],
        )
        knowledge_store.create(claim)

        # 3. Transition through states
        knowledge_store.transition("KNO-1000", "UNDER_ASSESSMENT", "analyst", "contract-001")
        knowledge_store.transition("KNO-1000", "VERIFIED", "analyst", "contract-002")
        knowledge_store.transition("KNO-1000", "ACCEPTED_WITHIN_SCOPE", "owner", "contract-003")

        # 4. Audit trail recorded (MEM-D)
        audit_store = reg.get(MemoryClass.MEM_D)
        for i, (action, from_state, to_state) in enumerate(
            [
                ("create", None, "NEWLY_ACQUIRED"),
                ("transition", "NEWLY_ACQUIRED", "UNDER_ASSESSMENT"),
                ("transition", "UNDER_ASSESSMENT", "VERIFIED"),
                ("transition", "VERIFIED", "ACCEPTED_WITHIN_SCOPE"),
            ]
        ):
            audit = AuditRecord(
                id=f"AUD-{1000 + i}",
                record_type="knowledge_claim",
                record_id="KNO-1000",
                action=action,
                caller_identity="system" if action == "create" else "analyst",
                authorising_interface="cli",
                timestamp=datetime.now(UTC),
                details={"from": from_state, "to": to_state},
            )
            audit_store.append(audit)

        # 5. Verify audit trail
        trail = audit_store.list_by_record("knowledge_claim", "KNO-1000")
        assert len(trail) == 4

        # 6. Final state retrievable (LAW-015)
        final = knowledge_store.get("KNO-1000")
        assert final.state == "ACCEPTED_WITHIN_SCOPE"
        assert len(final.state_history) == 3

        # 7. Evidence integrity verified
        assert evidence_store.verify_integrity("EV-1000") is True


class TestHealthCheck:
    """Health-check probe behaviour (P0: /health must really probe stores)."""

    def test_all_healthy_with_real_stores(self, tmp_path):
        """Fresh registry on a temp dir: every store probes healthy."""
        registry = StoreRegistry(tmp_path)
        statuses = registry.health_check()
        assert set(statuses) == set(MemoryClass)
        assert all(s == "healthy" for s in statuses.values())

    def test_unhealthy_when_probe_raises(self, tmp_path):
        """A store whose probe raises is reported unhealthy, others healthy."""
        registry = StoreRegistry(tmp_path)
        # Break one store: point its DB at a path that cannot be opened
        broken = registry.get(MemoryClass.MEM_E)
        broken.db_path = Path(tmp_path / "no" / "such" / "dir" / "mem_e.db")

        statuses = registry.health_check()
        assert statuses[MemoryClass.MEM_E].startswith("unhealthy")
        healthy = {mc: s for mc, s in statuses.items() if mc != MemoryClass.MEM_E}
        assert all(s == "healthy" for s in healthy.values())

    def test_unhealthy_when_db_file_is_a_directory(self, tmp_path):
        """Boundary case: DB path exists but is a directory (not a DB file)."""
        registry = StoreRegistry(tmp_path)
        blocker = tmp_path / "data" / "mem_k.db"
        blocker.mkdir(parents=True)

        statuses = registry.health_check()
        assert statuses[MemoryClass.MEM_K].startswith("unhealthy")

    def test_empty_registry_dir_reports_healthy(self, tmp_path):
        """Empty data dir (no prior files) still probes healthy — stores self-create."""
        empty = tmp_path / "empty-data"
        registry = StoreRegistry(empty)
        statuses = registry.health_check()
        assert all(s == "healthy" for s in statuses.values())
        assert (empty / "data").exists()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
