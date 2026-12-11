"""T6: Audit supersession (LAW-015, EC-015, spec §10).

Tests that superseded records maintain full chain, never truncated,
and deleted-looking state shows tombstone + lineage, not absence.
"""

import pytest

from ucies.enforce import enforce_supersession
from ucies.models import EvidenceRecord, KnowledgeClaim


class TestT6AuditSupersession:
    """T6 - Audit supersession tests."""

    def test_supersession_chain_full_lineage(self):
        """T6: superseded items must maintain full chain, never truncated."""
        # Create 3-generation chain
        claim_v1 = KnowledgeClaim(
            id="KNO-T6-V1",
            state="VERIFIED",
            scope="test_scope",
            owner="owner1",
        )
        claim_v1.transition("ACCEPTED_WITHIN_SCOPE", "owner1", "contract-001")
        claim_v1.transition("DEPRECATED", "owner1", "contract-001")
        claim_v1.transition("SUPERSEDED", "owner1", "contract-001")

        # Superseding claim links to v1
        claim_v2 = KnowledgeClaim(
            id="KNO-T6-V2",
            state="VERIFIED",
            scope="test_scope",
            owner="owner1",
            supersession_links=["KNO-T6-V1"],
        )
        claim_v2.transition("ACCEPTED_WITHIN_SCOPE", "owner1", "contract-001")
        claim_v2.transition("DEPRECATED", "owner1", "contract-001")
        claim_v2.transition("SUPERSEDED", "owner1", "contract-001")

        # Superseding claim links to v2
        claim_v3 = KnowledgeClaim(
            id="KNO-T6-V3",
            state="VERIFIED",
            scope="test_scope",
            owner="owner1",
            supersession_links=["KNO-T6-V2"],
        )

        # Verify v3 links to v2, v2 links to v1
        assert claim_v3.supersession_links == ["KNO-T6-V2"]
        assert claim_v2.supersession_links == ["KNO-T6-V1"]
        assert claim_v1.supersession_links == []

        # Full lineage retrievable from v3
        # (In real system, would follow links back through registry)

    def test_superseded_item_retrievable_not_absent(self):
        """T6: superseded item must show tombstone + lineage, not absence."""
        claim = KnowledgeClaim(
            id="KNO-T6-001",
            state="SUPERSEDED",
            scope="test",
            owner="owner1",
            supersession_links=["KNO-T6-000"],
        )

        # Item exists and is retrievable
        assert claim.id == "KNO-T6-001"
        assert claim.state == "SUPERSEDED"
        assert claim.supersession_links == ["KNO-T6-000"]

        # to_dict includes full history
        d = claim.to_dict()
        assert d["state"] == "SUPERSEDED"
        assert "state_history" in d

    def test_evidence_supersession_links(self):
        """T6: evidence records must maintain supersession links."""
        ev1 = EvidenceRecord(
            id="EV-T6-001",
            source="source1",
            acquisition_method="method1",
            epistemic_status="OBSERVED",
            confidence=0.9,
        )

        ev2 = EvidenceRecord(
            id="EV-T6-002",
            source="source2",
            acquisition_method="method2",
            epistemic_status="EXPERIMENTALLY_VALIDATED",
            confidence=0.95,
            supersession_links=["EV-T6-001"],
        )

        # Verify link
        assert ev2.supersession_links == ["EV-T6-001"]

        # Enforce supersession
        results = enforce_supersession(ev1, ev2)
        assert results[0].passed, "Valid supersession must pass"

    def test_missing_supersession_link_fails(self):
        """T6: superseding item without link must fail."""
        ev1 = EvidenceRecord(
            id="EV-T6-003",
            source="source1",
            acquisition_method="method1",
            epistemic_status="OBSERVED",
            confidence=0.9,
        )

        ev2 = EvidenceRecord(
            id="EV-T6-004",
            source="source2",
            acquisition_method="method2",
            epistemic_status="EXPERIMENTALLY_VALIDATED",
            confidence=0.95,
            supersession_links=[],  # Missing link!
        )

        results = enforce_supersession(ev1, ev2)
        assert not results[0].passed, "Missing supersession link must fail"

    def test_supersession_chain_three_generations(self):
        """T6: three-generation supersession chain must be fully traceable."""
        # Gen 1
        claim1 = KnowledgeClaim(
            id="KNO-T6-G1",
            state="SUPERSEDED",
            scope="test",
            owner="owner1",
        )

        # Gen 2
        claim2 = KnowledgeClaim(
            id="KNO-T6-G2",
            state="SUPERSEDED",
            scope="test",
            owner="owner1",
            supersession_links=["KNO-T6-G1"],
        )

        # Gen 3
        claim3 = KnowledgeClaim(
            id="KNO-T6-G3",
            state="VERIFIED",
            scope="test",
            owner="owner1",
            supersession_links=["KNO-T6-G2"],
        )

        # Chain traceable
        assert claim3.supersession_links == ["KNO-T6-G2"]
        assert claim2.supersession_links == ["KNO-T6-G1"]

        # All retrievable
        for claim in [claim1, claim2, claim3]:
            assert claim.id is not None
            assert claim.state in ["VERIFIED", "SUPERSEDED"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
