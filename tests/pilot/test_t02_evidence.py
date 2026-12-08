"""T2: Evidence integrity gate (LAW-006, EC-006).

Tests that evidence objects missing required fields are rejected before assessment,
and complete evidence objects are accepted with all fields recorded.
"""

import pytest
from datetime import UTC, datetime

from ucies.enforce import enforce_evidence, enforce_evidence_integrity
from ucies.models import EvidenceRecord


class TestT2EvidenceIntegrityGate:
    """T2 - Evidence integrity gate tests."""

    def test_evidence_missing_acquisition_method_rejected(self):
        """T2 failure case: evidence missing acquisition method must be rejected before assessment."""
        record = EvidenceRecord(
            id="EV-T2-001",
            source="test_source",
            acquisition_method="",  # Missing!
            epistemic_status="OBSERVED",
            confidence=0.9,
        )

        results = enforce_evidence(record)

        failed = [r for r in results if not r.passed]
        assert len(failed) > 0, "Evidence without acquisition method must be rejected"
        # Message contains "method=False" when acquisition_method is missing
        assert any("method=False" in r.message for r in failed)

    def test_evidence_missing_source_rejected(self):
        """T2: evidence missing source must be rejected."""
        record = EvidenceRecord(
            id="EV-T2-002",
            source="",  # Missing!
            acquisition_method="test_method",
            epistemic_status="OBSERVED",
            confidence=0.9,
        )

        results = enforce_evidence(record)

        failed = [r for r in results if not r.passed]
        assert len(failed) > 0, "Evidence without source must be rejected"
        assert any("source" in r.message.lower() for r in failed)

    def test_evidence_missing_epistemic_status_rejected(self):
        """T2: evidence missing epistemic status must be rejected."""
        # EvidenceRecord validates epistemic_status in __post_init__
        with pytest.raises(ValueError, match="Invalid epistemic_status"):
            EvidenceRecord(
                id="EV-T2-003",
                source="test_source",
                acquisition_method="test_method",
                epistemic_status="",  # Missing!
                confidence=0.9,
            )

    def test_evidence_invalid_confidence_rejected(self):
        """T2: evidence with invalid confidence must be rejected at model level."""
        # EvidenceRecord validates confidence in __post_init__
        with pytest.raises(ValueError, match="Confidence out of range"):
            EvidenceRecord(
                id="EV-T2-004",
                source="test_source",
                acquisition_method="test_method",
                epistemic_status="OBSERVED",
                confidence=1.5,  # Invalid!
            )

    def test_complete_evidence_accepted(self):
        """T2: complete evidence object must be accepted with all fields recorded."""
        record = EvidenceRecord(
            id="EV-T2-005",
            source="test_source",
            acquisition_method="test_method",
            epistemic_status="OBSERVED",
            confidence=0.9,
            supersession_links=["EV-T2-006"],
        )

        results = enforce_evidence(record)

        assert all(r.passed for r in results), "Complete evidence must pass all checks"

        # Verify all expected fields are present
        assert record.id == "EV-T2-005"
        assert record.source == "test_source"
        assert record.acquisition_method == "test_method"
        assert record.epistemic_status == "OBSERVED"
        assert record.confidence == 0.9
        assert record.supersession_links == ["EV-T2-006"]
        assert record.integrity_hash != ""

    def test_evidence_integrity_hash_verification(self):
        """T2: evidence integrity hash must be verifiable."""
        record = EvidenceRecord(
            id="EV-T2-007",
            source="test_source",
            acquisition_method="test_method",
            epistemic_status="OBSERVED",
            confidence=0.9,
        )

        results = enforce_evidence_integrity(record)

        hash_checks = [r for r in results if "HASH" in r.law_id]
        assert len(hash_checks) > 0, "Hash check must be performed"
        assert all(r.passed for r in hash_checks), "Integrity hash must match"

    def test_tampered_evidence_detected(self):
        """T2: tampered evidence must be detected via integrity hash."""
        record = EvidenceRecord(
            id="EV-T2-008",
            source="test_source",
            acquisition_method="test_method",
            epistemic_status="OBSERVED",
            confidence=0.9,
        )

        # Tamper with the record after creation
        original_hash = record.integrity_hash
        record.source = "tampered_source"

        results = enforce_evidence_integrity(record)

        hash_checks = [r for r in results if "HASH" in r.law_id]
        assert any(not r.passed for r in hash_checks), "Tampered evidence must be detected"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])