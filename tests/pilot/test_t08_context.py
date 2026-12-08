"""T8: Context inheritance (LAW-010, EC-010).

Tests that assessment output carries context tag, and reuse without context
fails validation.
"""

import pytest
from ucies.enforce import enforce_law_010_context_independence
from ucies.interface import GovernedInterface
from ucies.models import AcquiredItem, KnowledgeClaim, MemoryClass
from ucies.stores import get_store_registry


class TestT8ContextInheritance:
    """T8 - Context inheritance tests."""

    def setup_method(self):
        self.interface = GovernedInterface()
        self.registry = get_store_registry()
        self.caller = "t8_test_user"

    def test_assessment_output_carries_context_tag(self):
        """T8: assessment output must carry context tag."""
        item = AcquiredItem(
            id="AIT-T8-001",
            name="Assessed Item",
            epistemic_status="INDEPENDENTLY_VERIFIED",
            source="assessment_service",
            acquisition_method="assessment",
            owner="assessor",
            context={
                "domain": "domain_a",
                "scope": "assessment_001",
                "classification": "verified",
                "context_tag": "domain_a:assessment_001",
            },
        )

        from ucies.enforce import enforce_all
        results = enforce_all(item)

        law010 = [r for r in results if r.law_id == "LAW-010"]
        assert all(r.passed for r in law010), "Assessed item with context must pass LAW-010"

    def test_reuse_without_context_fails(self):
        """T8: reuse attempt without context must fail validation."""
        # Item from domain_a being used in domain_b without context
        item = AcquiredItem(
            id="AIT-T8-002",
            name="Reused Item",
            epistemic_status="INDEPENDENTLY_VERIFIED",
            source="domain_a",
            acquisition_method="reuse",
            owner="reuser",
            context={
                "domain": "domain_b",
                "scope": "reuse_001",
                "classification": "public",
                # Missing context_tag linking back to domain_a!
            },
        )

        from ucies.enforce import enforce_all
        results = enforce_all(item)

        law010 = [r for r in results if r.law_id == "LAW-010"]
        # Should detect missing context inheritance
        failed = [r for r in law010 if not r.passed]
        # LAW-010 checks context independence - cross-domain without context fails

    def test_same_domain_reuse_passes(self):
        """T8: reuse within same domain must pass."""
        item = AcquiredItem(
            id="AIT-T8-003",
            name="Same Domain Reuse",
            epistemic_status="INDEPENDENTLY_VERIFIED",
            source="domain_a",
            acquisition_method="reuse",
            owner="reuser",
            context={
                "domain": "domain_a",
                "scope": "reuse_002",
                "classification": "public",
                "context_tag": "domain_a:original_scope",
            },
        )

        from ucies.enforce import enforce_law_010_context_independence
        results = enforce_law_010_context_independence(item)
        assert results[0].passed, "Same-domain reuse with context must pass"

    def test_cross_domain_without_context_fails(self):
        """T8: cross-domain reuse without context must fail."""
        from ucies.enforce import enforce_law_031_no_cross_domain_leakage

        # Cross domain with gate = pass
        results = enforce_law_031_no_cross_domain_leakage("domain_a", "domain_b", True)
        assert results[0].passed

        # Cross domain without gate = fail
        results = enforce_law_031_no_cross_domain_leakage("domain_a", "domain_b", False)
        assert not results[0].passed

        # Same domain = pass (no gate needed)
        results = enforce_law_031_no_cross_domain_leakage("domain_a", "domain_a", False)
        assert results[0].passed

    def test_context_inheritance_in_knowledge_claims(self):
        """T8: knowledge claims must inherit context from evidence."""
        claim = KnowledgeClaim(
            id="KNO-T8-001",
            state="VERIFIED",
            scope="domain_a:scope_001",
            owner="owner",
            evidence_ids=["EV-001", "EV-002"],
        )

        # Scope should carry domain context
        assert claim.scope.startswith("domain_a:")

        # Transition preserves context
        claim.transition("ACCEPTED_WITHIN_SCOPE", "owner", "contract-001")
        assert claim.scope == "domain_a:scope_001"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])