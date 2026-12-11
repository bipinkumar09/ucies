"""Tests for UCIES governed interface layer."""

from __future__ import annotations

import tempfile
from datetime import UTC, datetime
from pathlib import Path

import pytest

from ucies.interface import (
    GovernedInterface,
    get_governed_interface,
    set_governed_interface,
)
from ucies.models import (
    EvidenceRecord,
    KnowledgeClaim,
    MemoryClass,
    Recommendation,
    RecommendationType,
)
from ucies.stores import (
    StoreRegistry,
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
    old_registry = None
    import ucies.stores as stores_module

    old_registry = stores_module._registry
    set_store_registry(reg)
    yield reg
    set_store_registry(old_registry)


@pytest.fixture
def interface(registry):
    """Create a governed interface with temp registry."""
    old_interface = None
    import ucies.interface as interface_module

    old_interface = interface_module._interface
    iface = GovernedInterface(registry)
    set_governed_interface(iface)
    yield iface
    set_governed_interface(old_interface)


class TestGovernedInterface:
    """Tests for the GovernedInterface class."""

    def test_working_put_and_get(self, interface):
        """Test working memory put/get through governed interface."""
        result = interface.working_put(
            session_id="sess-1",
            key="key1",
            data={"value": "test", "number": 42},
            caller_identity="user-1",
        )
        assert result.success is True
        assert result.data["key"] == "key1"
        assert result.audit_id is not None

        # Get the data
        result = interface.working_get(
            session_id="sess-1",
            key="key1",
            caller_identity="user-1",
        )
        assert result.success is True
        assert result.data["data"] == {"value": "test", "number": 42}

    def test_working_clear_session(self, interface):
        """Test clearing working memory session."""
        # Keys must match session prefix for clear_session to work
        interface.working_put("sess-1", "sess-1-key1", {"v": 1}, "user-1")
        interface.working_put("sess-1", "sess-1-key2", {"v": 2}, "user-1")
        interface.working_put("sess-2", "sess-2-key1", {"v": 3}, "user-1")

        result = interface.working_clear_session("sess-1", "user-1")
        assert result.success is True
        assert result.data["items_cleared"] == 2

        # sess-1 cleared, sess-2 intact
        assert interface.working_get("sess-1", "sess-1-key1", "user-1").data["data"] is None
        assert interface.working_get("sess-2", "sess-2-key1", "user-1").data["data"] == {"v": 3}

    def test_evidence_append_and_get(self, interface):
        """Test evidence append/get through governed interface."""
        record = EvidenceRecord(
            id="EV-1000",
            source="test-source",
            acquisition_method="manual",
            timestamp=datetime.now(UTC),
            epistemic_status="OBSERVED",
            confidence=0.9,
        )

        result = interface.evidence_append(record, "user-1")
        assert result.success is True
        assert result.data["id"] == "EV-1000"

        result = interface.evidence_get("EV-1000", "user-1")
        assert result.success is True
        assert result.data["record"]["id"] == "EV-1000"
        assert result.data["record"]["source"] == "test-source"

    def test_evidence_verify_integrity(self, interface):
        """Test evidence integrity verification."""
        record = EvidenceRecord(
            id="EV-1000",
            source="test-source",
            acquisition_method="manual",
            timestamp=datetime.now(UTC),
            epistemic_status="OBSERVED",
            confidence=0.9,
        )
        interface.evidence_append(record, "user-1")

        result = interface.evidence_verify_integrity("EV-1000", "user-1")
        assert result.success is True
        assert result.data["valid"] is True

    def test_evidence_request_deletion(self, interface):
        """Test lawful deletion request."""
        record = EvidenceRecord(
            id="EV-1000",
            source="test-source",
            acquisition_method="manual",
            timestamp=datetime.now(UTC),
            epistemic_status="OBSERVED",
            confidence=0.9,
        )
        interface.evidence_append(record, "user-1")

        result = interface.evidence_request_deletion(
            "EV-1000", "user-1", "GDPR request", "GDPR Art. 17", "user-1"
        )
        assert result.success is True
        assert result.data["requested"] is True

    def test_evidence_tombstone(self, interface):
        """Test lawful deletion (tombstone)."""
        record = EvidenceRecord(
            id="EV-1000",
            source="test-source",
            acquisition_method="manual",
            timestamp=datetime.now(UTC),
            epistemic_status="OBSERVED",
            confidence=0.9,
        )
        interface.evidence_append(record, "user-1")

        result = interface.evidence_tombstone("EV-1000", "legal-reviewer", "GDPR-ART17", "user-1")
        assert result.success is True
        assert result.data["tombstoned"] is True

        # Verify tombstoned
        store = interface.registry.get(MemoryClass.MEM_E)
        assert store.is_deleted("EV-1000") is True

    def test_knowledge_create_and_transition(self, interface):
        """Test knowledge claim creation and transition."""
        claim = KnowledgeClaim(
            id="KNO-1000",
            state="NEWLY_ACQUIRED",
            scope="test-scope",
            owner="test-owner",
            evidence_ids=["EV-1000"],
        )

        result = interface.knowledge_create(claim, "user-1")
        assert result.success is True
        assert result.data["state"] == "NEWLY_ACQUIRED"

        # Transition through states
        result = interface.knowledge_transition(
            "KNO-1000", "UNDER_ASSESSMENT", "reviewer", "contract-001", "user-1"
        )
        assert result.success is True
        assert result.data["state"] == "UNDER_ASSESSMENT"

        result = interface.knowledge_transition(
            "KNO-1000", "VERIFIED", "reviewer", "contract-002", "user-1"
        )
        assert result.success is True
        assert result.data["state"] == "VERIFIED"

        result = interface.knowledge_transition(
            "KNO-1000", "ACCEPTED_WITHIN_SCOPE", "owner", "contract-003", "user-1"
        )
        assert result.success is True
        assert result.data["state"] == "ACCEPTED_WITHIN_SCOPE"

    def test_knowledge_expire(self, interface):
        """Test knowledge claim expiry (retention)."""
        claim = KnowledgeClaim(
            id="KNO-1000",
            state="NEWLY_ACQUIRED",
            scope="test-scope",
            owner="test-owner",
        )
        interface.knowledge_create(claim, "user-1")

        # Transition to state from which EXPIRED is reachable
        interface.knowledge_transition("KNO-1000", "UNDER_ASSESSMENT", "reviewer", "c1", "user-1")
        interface.knowledge_transition("KNO-1000", "VERIFIED", "reviewer", "c2", "user-1")
        interface.knowledge_transition("KNO-1000", "ACCEPTED_WITHIN_SCOPE", "owner", "c3", "user-1")

        # Expire
        result = interface.knowledge_expire("KNO-1000", "system", "retention-policy", "user-1")
        assert result.success is True
        assert result.data["state"] == "EXPIRED"

    def test_knowledge_check_expiry(self, interface):
        """Test batch expiry check."""
        from datetime import timedelta

        # Create claim with past expiry
        past = (datetime.now(UTC) - timedelta(days=1)).isoformat()
        claim = KnowledgeClaim(
            id="KNO-1000",
            state="NEWLY_ACQUIRED",
            scope="test-scope",
            owner="test-owner",
            expiry=datetime.fromisoformat(past),
        )
        interface.knowledge_create(claim, "user-1")
        interface.knowledge_transition("KNO-1000", "UNDER_ASSESSMENT", "reviewer", "c1", "user-1")
        interface.knowledge_transition("KNO-1000", "VERIFIED", "reviewer", "c2", "user-1")
        interface.knowledge_transition("KNO-1000", "ACCEPTED_WITHIN_SCOPE", "owner", "c3", "user-1")

        # Check expiry
        result = interface.knowledge_check_expiry("system", "retention-policy", "user-1")
        assert result.success is True
        assert len(result.data["expired"]) == 1
        assert result.data["expired"][0] == "KNO-1000"

    def test_model_save_and_supersede(self, interface):
        """Test model version save and supersede."""
        result = interface.model_save_version("model-1", "v1.0", {"param": 1}, None, "user-1")
        assert result.success is True

        result = interface.model_save_version("model-1", "v1.1", {"param": 2}, "v1.0", "user-1")
        assert result.success is True

        result = interface.model_supersede("model-1", "v1.0", "user-1")
        assert result.success is True
        assert result.data["superseded"] is True

    def test_model_delete_artifact(self, interface):
        """Test model artifact deletion (retention)."""
        interface.model_save_version("model-1", "v1.0", {"param": 1}, None, "user-1")
        interface.model_supersede("model-1", "v1.0", "user-1")

        result = interface.model_delete_artifact("model-1", "v1.0", "user-1")
        assert result.success is True
        assert result.data["deleted"] is True

        # Data should be empty
        store = interface.registry.get(MemoryClass.MEM_M)
        data = store.get_version("model-1", "v1.0")
        assert data == {}

    def test_process_append_step(self, interface):
        """Test process step appending."""
        result = interface.process_append_step(
            "proc-1", "step-1", {"input": "data"}, {"output": "result"}, "completed", "user-1"
        )
        assert result.success is True
        assert result.data["record_id"].startswith("PROC-proc-1-step-1-")

    def test_domain_mirror_and_refresh(self, interface):
        """Test domain mirror and refresh."""
        result = interface.domain_mirror(
            "finance", "budget", {"total": 1000}, "ujis-finance", "user-1"
        )
        assert result.success is True

        result = interface.domain_refresh(
            "finance", "budget", {"total": 1200}, "ujis-finance-v2", "user-1"
        )
        assert result.success is True

        # Check current
        store = interface.registry.get(MemoryClass.MEM_U)
        current = store.get_current("finance", "budget")
        assert current is not None
        assert current["knowledge"] == {"total": 1200}

    def test_recommendation_create(self, interface):
        """Test recommendation creation."""
        rec = Recommendation(
            id="REC-1000",
            recommendation_type=RecommendationType.ACQUIRE,
            target_id="KNO-1000",
            target_type="knowledge_claim",
            proposed_by="user-1",
            rationale="Need more evidence",
        )

        result = interface.recommendation_create(rec, "user-1")
        assert result.success is True
        assert result.data["id"] == "REC-1000"
        assert result.data["status"] == "proposed"

    def test_retention_get_status(self, interface):
        """Test retention status retrieval."""
        result = interface.retention_get_status("user-1")
        assert result.success is True
        assert "MEM-E" in result.data
        assert "MEM-K" in result.data
        assert "MEM-M" in result.data
        assert "MEM-U" in result.data
        assert "MEM-W" in result.data
        assert "MEM-D" in result.data
        assert "MEM-P" in result.data

    def test_global_interface(self, temp_dir):
        """Test global interface getter/setter."""
        reg = StoreRegistry(temp_dir)
        import ucies.stores as stores_module

        old_registry = stores_module._registry
        set_store_registry(reg)
        set_governed_interface(GovernedInterface(reg))

        iface = get_governed_interface()
        assert iface is not None

        set_store_registry(old_registry)
        set_governed_interface(None)


class TestInterfaceAuditTrail:
    """Tests that verify audit trail is created for interface operations."""

    def test_audit_created_for_evidence(self, interface):
        """Verify audit record created for evidence operations."""
        record = EvidenceRecord(
            id="EV-1000",
            source="test-source",
            acquisition_method="manual",
            timestamp=datetime.now(UTC),
            epistemic_status="OBSERVED",
            confidence=0.9,
        )
        interface.evidence_append(record, "user-1")

        audit_store = interface.registry.get(MemoryClass.MEM_D)
        trail = audit_store.list_by_record("evidence", "EV-1000")
        assert len(trail) == 1
        assert trail[0].action == "append"
        assert trail[0].caller_identity == "user-1"

    def test_audit_created_for_knowledge(self, interface):
        """Verify audit record created for knowledge operations."""
        claim = KnowledgeClaim(
            id="KNO-1000",
            state="NEWLY_ACQUIRED",
            scope="test-scope",
            owner="test-owner",
        )
        interface.knowledge_create(claim, "user-1")

        audit_store = interface.registry.get(MemoryClass.MEM_D)
        trail = audit_store.list_by_record("knowledge_claim", "KNO-1000")
        assert len(trail) == 1
        assert trail[0].action == "create"

        # Transition also creates audit
        interface.knowledge_transition("KNO-1000", "UNDER_ASSESSMENT", "reviewer", "c1", "user-1")
        trail = audit_store.list_by_record("knowledge_claim", "KNO-1000")
        assert len(trail) == 2
        assert trail[1].action == "transition"

    def test_audit_created_for_model(self, interface):
        """Verify audit record created for model operations."""
        interface.model_save_version("model-1", "v1.0", {"param": 1}, None, "user-1")

        audit_store = interface.registry.get(MemoryClass.MEM_D)
        trail = audit_store.list_by_record("model", "model-1:v1.0")
        assert len(trail) == 1
        assert trail[0].action == "save_version"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
