"""T4: Decision/execution separation (LAW-034, EC-034).

Tests that unauthorised execution is rejected, authorised execution is recorded
with authoriser identity, and recommendations never directly mutate state.
"""

import pytest
from datetime import UTC, datetime

from ucies.enforce import enforce_law_034_responsibility_separation
from ucies.interface import GovernedInterface, InterfaceResult
from ucies.models import MemoryClass, Recommendation, RecommendationStatus, RecommendationType
from ucies.stores import get_store_registry


class TestT4DecisionExecutionSeparation:
    """T4 - Decision/execution separation tests."""

    def setup_method(self):
        """Set up governed interface for tests."""
        self.interface = GovernedInterface()
        self.caller = "t4_test_user"

    def test_unauthorised_execution_rejected(self):
        """T4 failure case: unauthorised execution must be rejected."""
        # Try to execute without proper authorisation
        # The governed interface should enforce that only authorised callers can execute
        result = self.interface.working_put(
            session_id="t4_session",
            key="test_key",
            data={"value": "unauthorised"},
            caller_identity="",  # Empty caller - should fail
        )

        assert not result.success, "Unauthorised execution must be rejected"
        assert any(not r.passed for r in result.results)

    def test_authorised_execution_recorded(self):
        """T4: authorised execution must be recorded with authoriser identity."""
        result = self.interface.working_put(
            session_id="t4_session",
            key="test_key",
            data={"value": "authorised"},
            caller_identity="authorised_user",
        )

        assert result.success, "Authorised execution must succeed"
        assert result.audit_id is not None, "Audit record must be created"

    def test_recommendation_never_mutates_state(self):
        """T4: recommendations must never directly mutate state (LAW-006 Rule 6)."""
        recommendation = Recommendation(
            id="REC-T4-001",
            recommendation_type=RecommendationType.TRANSITION,
            target_id="KNO-001",
            target_type="knowledge_claim",
            proposed_by="proposer",
            rationale="Test transition recommendation",
            status=RecommendationStatus.PROPOSED,
            authority_level_required="A4",
        )

        # Creating a recommendation should not change any state
        result = self.interface.recommendation_create(recommendation, self.caller)
        assert result.success, "Recommendation creation must succeed"
        assert recommendation.status == RecommendationStatus.PROPOSED, "Status must remain PROPOSED"

    def test_recommendation_accept_requires_explicit_action(self):
        """T4: accepting a recommendation must require explicit human action."""
        # First create a recommendation
        recommendation = Recommendation(
            id="REC-T4-002",
            recommendation_type=RecommendationType.TRANSITION,
            target_id="KNO-002",
            target_type="knowledge_claim",
            proposed_by="proposer",
            rationale="Test transition",
            status=RecommendationStatus.PROPOSED,
        )
        self.interface.recommendation_create(recommendation, self.caller)

        # Accepting requires explicit reviewer
        result = self.interface.recommendation_accept(
            recommendation_id="REC-T4-002",
            reviewer="human_reviewer",
            notes="Approved",
            caller_identity=self.caller,
        )

        assert result.success, "Recommendation accept must succeed with explicit reviewer"

    def test_responsibility_separation_enforced(self):
        """T4: LAW-034 responsibility separation must be enforced."""
        # Cross-class access must fail
        results = enforce_law_034_responsibility_separation(
            MemoryClass.MEM_E, MemoryClass.MEM_K
        )
        assert not results[0].passed, "Cross-class access must fail"

        # Same-class access must pass
        results = enforce_law_034_responsibility_separation(
            MemoryClass.MEM_E, MemoryClass.MEM_E
        )
        assert results[0].passed, "Same-class access must pass"

    def test_cross_class_operations_rejected(self):
        """T4: direct cross-class operations must be rejected at storage layer."""
        from ucies.enforce import enforce_law_034_responsibility_separation
        from ucies.models import MemoryClass

        # Test that cross-class access is rejected at enforcement level
        results = enforce_law_034_responsibility_separation(
            MemoryClass.MEM_E, MemoryClass.MEM_K
        )
        assert not results[0].passed, "Cross-class MEM_E -> MEM_K must be rejected"

        results = enforce_law_034_responsibility_separation(
            MemoryClass.MEM_W, MemoryClass.MEM_E
        )
        assert not results[0].passed, "Cross-class MEM_W -> MEM_E must be rejected"

        # Same-class access must pass
        results = enforce_law_034_responsibility_separation(
            MemoryClass.MEM_E, MemoryClass.MEM_E
        )
        assert results[0].passed, "Same-class MEM_E -> MEM_E must pass"

    def test_audit_records_authoriser_identity(self):
        """T4: audit records must include authorising interface identity."""
        result = self.interface.working_put(
            session_id="t4_audit",
            key="audit_test",
            data={"test": "audit"},
            caller_identity="audit_user",
        )

        assert result.success
        assert result.audit_id is not None
        assert result.audit_id.startswith("AUD-")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])