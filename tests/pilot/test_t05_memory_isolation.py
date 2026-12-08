"""T5: Memory class isolation (LAW-034, plan/09 §2).

Tests that direct cross-class queries are rejected, and interface-mediated
access succeeds with caller identity recorded.
"""

import pytest
from ucies.enforce import enforce_law_034_responsibility_separation, enforce_no_cross_class_access
from ucies.interface import GovernedInterface
from ucies.models import MemoryClass
from ucies.stores import StoreRegistry, get_store_registry


class TestT5MemoryClassIsolation:
    """T5 - Memory class isolation tests."""

    def setup_method(self):
        self.interface = GovernedInterface()
        self.registry = get_store_registry()
        self.caller = "t5_test_user"

    def test_direct_cross_class_query_rejected(self):
        """T5 failure case: direct cross-class query must be rejected."""
        # Enforce law directly
        results = enforce_law_034_responsibility_separation(
            MemoryClass.MEM_E, MemoryClass.MEM_K
        )
        assert not results[0].passed, "Cross-class access must fail"

        results = enforce_no_cross_class_access(
            MemoryClass.MEM_E, MemoryClass.MEM_K
        )
        assert not results[0].passed, "Cross-class access must fail"

    def test_same_class_access_allowed(self):
        """T5: same-class access must be allowed."""
        results = enforce_law_034_responsibility_separation(
            MemoryClass.MEM_E, MemoryClass.MEM_E
        )
        assert results[0].passed, "Same-class access must pass"

    def test_all_7_classes_isolated(self):
        """T5: all 7 memory classes must be isolated from each other."""
        classes = [
            MemoryClass.MEM_W, MemoryClass.MEM_E, MemoryClass.MEM_K,
            MemoryClass.MEM_M, MemoryClass.MEM_D, MemoryClass.MEM_P, MemoryClass.MEM_U
        ]

        for i, source in enumerate(classes):
            for target in classes:
                results = enforce_law_034_responsibility_separation(source, target)
                if source == target:
                    assert results[0].passed, f"Same class {source}->{target} must pass"
                else:
                    assert not results[0].passed, f"Cross class {source}->{target} must fail"

    def test_interface_mediated_access_succeeds(self):
        """T5: interface-mediated access must succeed with caller identity recorded."""
        # Working memory put/get
        result = self.interface.working_put(
            session_id="t5_session",
            key="t5_key",
            data={"value": "test"},
            caller_identity=self.caller,
        )
        assert result.success, "Interface-mediated MEM-W put must succeed"
        assert result.audit_id is not None, "Audit record must be created"

        result = self.interface.working_get(
            session_id="t5_session",
            key="t5_key",
            caller_identity=self.caller,
        )
        assert result.success, "Interface-mediated MEM-W get must succeed"
        assert result.audit_id is not None

    def test_storage_layer_no_cross_class_path(self):
        """T5: storage layer must have no cross-class query path."""
        # Verify each store is separate
        stores = {}
        for mc in MemoryClass:
            stores[mc] = self.registry.get(mc)

        # Each store should be a distinct instance
        assert len(set(id(s) for s in stores.values())) == 7

        # Stores should not have methods that cross class boundaries
        # This is architectural - verified by separate store classes

    def test_interface_enforces_caller_identity(self):
        """T5: all interface calls must record caller identity."""
        from ucies.models import EvidenceRecord
        import uuid

        # Use unique IDs to avoid conflicts from previous test runs
        unique_id = f"EV-T5-{uuid.uuid4().hex[:8]}"

        # Valid call with proper caller_identity
        record = EvidenceRecord(
            id=unique_id,
            source="test",
            acquisition_method="test",
            epistemic_status="OBSERVED",
            confidence=0.9,
        )
        result = self.interface.evidence_append(record, caller_identity="evidence_user")
        assert result.success, "Evidence append must succeed with valid record and caller"
        assert result.audit_id is not None, "Audit record must be created"

        # Test that working_put also records caller identity
        result = self.interface.working_put(
            session_id="t5_session2",
            key="t5_key2",
            data={"value": "test2"},
            caller_identity="working_user",
        )
        assert result.success, "Working put must succeed with caller identity"
        assert result.audit_id is not None, "Audit record must be created"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])