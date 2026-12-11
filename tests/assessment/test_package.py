"""Tests for Evidence Package Builder."""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import Mock

import pytest

from ucies.assessment.package import (
    EvidencePackage,
    EvidencePackageBuilder,
    PackageStatus,
    PackageType,
)
from ucies.interface import GovernedInterface, InterfaceResult
from ucies.models import EvidenceRecord, KnowledgeClaim


class TestEvidencePackageBuilder:
    """Tests for EvidencePackageBuilder."""

    @pytest.fixture
    def mock_interface(self):
        """Create mock interface."""
        interface = Mock(spec=GovernedInterface)
        return interface

    @pytest.fixture
    def builder(self, mock_interface):
        """Create builder with mock interface."""
        return EvidencePackageBuilder(interface=mock_interface)

    @pytest.fixture
    def sample_evidence(self):
        """Create sample evidence record."""
        return EvidenceRecord(
            id="EVD-TEST-001",
            source="test",
            acquisition_method="manual",
            epistemic_status="EXPERIMENTALLY_VALIDATED",
            confidence=0.9,
            supersession_links=[],
            integrity_hash="abc123",
        )

    @pytest.fixture
    def sample_knowledge(self):
        """Create sample knowledge claim."""
        return KnowledgeClaim(
            id="KNO-TEST-001",
            state="VERIFIED",
            scope="physics",
            owner="test-user",
            evidence_ids=["EVD-TEST-001"],
        )

    def test_build_package_evidence(self, builder, mock_interface, sample_evidence):
        """Test building package for evidence record."""
        mock_interface.evidence_get = Mock(
            return_value=InterfaceResult(
                success=True,
                data={"record": sample_evidence},
                results=[],
                audit_id="AUD-001",
            )
        )

        package = builder.build_package(
            primary_item_id="EVD-TEST-001",
            package_type=PackageType.ASSESSMENT,
            caller_identity="test-user",
        )

        assert isinstance(package, EvidencePackage)
        assert package.package_type == PackageType.ASSESSMENT
        assert package.primary_item_id == "EVD-TEST-001"
        assert package.primary_item_type == "evidence"
        assert len(package.evidence_records) == 1
        # EvidenceRecord auto-generates ID if not in EV-#### format
        assert package.evidence_records[0].id.startswith("EV-")
        assert package.status == PackageStatus.COMPLETE
        assert package.integrity_hash != ""

    def test_build_package_knowledge(self, builder, mock_interface, sample_knowledge):
        """Test building package for knowledge claim."""
        mock_interface.evidence_get = Mock(
            return_value=InterfaceResult(
                success=False,
                data=None,
                results=[],
                audit_id="AUD-001",
            )
        )
        mock_interface.knowledge_get = Mock(
            return_value=InterfaceResult(
                success=True,
                data=sample_knowledge,
                results=[],
                audit_id="AUD-002",
            )
        )

        package = builder.build_package(
            primary_item_id="KNO-TEST-001",
            package_type=PackageType.REVIEW,
            caller_identity="test-user",
        )

        assert package.primary_item_type == "knowledge"
        assert len(package.supporting_claims) == 1
        assert package.supporting_claims[0].id == "KNO-TEST-001"

    def test_build_package_not_found(self, builder, mock_interface):
        """Test building package for non-existent item."""
        mock_interface.evidence_get = Mock(
            return_value=InterfaceResult(
                success=False,
                data=None,
                results=[],
                audit_id="AUD-003",
            )
        )
        mock_interface.knowledge_get = Mock(
            return_value=InterfaceResult(
                success=False,
                data=None,
                results=[],
                audit_id="AUD-004",
            )
        )
        mock_interface.working_get = Mock(
            return_value=InterfaceResult(
                success=False,
                data=None,
                results=[],
                audit_id="AUD-005",
            )
        )
        mock_interface.episodic_get = Mock(
            return_value=InterfaceResult(
                success=False,
                data=None,
                results=[],
                audit_id="AUD-006",
            )
        )
        mock_interface.semantic_get = Mock(
            return_value=InterfaceResult(
                success=False,
                data=None,
                results=[],
                audit_id="AUD-007",
            )
        )
        mock_interface.procedural_get = Mock(
            return_value=InterfaceResult(
                success=False,
                data=None,
                results=[],
                audit_id="AUD-008",
            )
        )
        mock_interface.utility_get = Mock(
            return_value=InterfaceResult(
                success=False,
                data=None,
                results=[],
                audit_id="AUD-009",
            )
        )

        package = builder.build_package(
            primary_item_id="NONEXISTENT",
            package_type=PackageType.ASSESSMENT,
            caller_identity="test-user",
        )

        assert package.status == PackageStatus.FAILED
        assert "not found" in package.build_errors[0].lower()

    def test_build_assessment_package(self, builder, mock_interface, sample_evidence):
        """Test building assessment package from multiple evidence."""
        mock_interface.evidence_get = Mock(
            side_effect=[
                InterfaceResult(
                    success=True, data={"record": sample_evidence}, results=[], audit_id="AUD-001"
                ),
                InterfaceResult(
                    success=True,
                    data={
                        "record": EvidenceRecord(
                            id="EVD-TEST-002",
                            source="test",
                            acquisition_method="auto",
                            epistemic_status="OBSERVED",
                            confidence=0.8,
                            supersession_links=[],
                            integrity_hash="def456",
                        )
                    },
                    results=[],
                    audit_id="AUD-002",
                ),
            ]
        )

        package = builder.build_assessment_package(
            evidence_ids=["EVD-TEST-001", "EVD-TEST-002"],
            caller_identity="test-user",
        )

        assert package.metadata.get("evidence_package") is True
        assert package.metadata.get("total_evidence") == 2
        assert len(package.evidence_records) == 2

    def test_build_review_package(self, builder, mock_interface, sample_knowledge):
        """Test building review package."""
        mock_interface.knowledge_get = Mock(
            return_value=InterfaceResult(
                success=True,
                data=sample_knowledge,
                results=[],
                audit_id="AUD-010",
            )
        )

        package = builder.build_review_package(
            knowledge_claim_id="KCL-TEST-001",
            caller_identity="reviewer-a5",
            authority_level=5,
        )

        assert package.package_type == PackageType.REVIEW
        assert package.metadata.get("review_package") is True
        assert package.metadata.get("authority_level") == 5

    def test_build_audit_package(self, builder, mock_interface, sample_evidence):
        """Test building audit package."""
        mock_interface.evidence_get = Mock(
            return_value=InterfaceResult(
                success=True,
                data={"record": sample_evidence},
                results=[],
                audit_id="AUD-011",
            )
        )

        package = builder.build_audit_package(
            item_id="EVD-TEST-001",
            caller_identity="auditor",
            authority_level=6,
        )

        assert package.package_type == PackageType.AUDIT
        assert package.metadata.get("audit_package") is True

    def test_provenance_tracing(self, builder, mock_interface):
        """Test provenance chain tracing."""
        ev1 = EvidenceRecord(
            id="EVD-001",
            source="test",
            acquisition_method="manual",
            epistemic_status="EXPERIMENTALLY_VALIDATED",
            confidence=0.9,
            supersession_links=["EVD-002"],
            integrity_hash="hash1",
        )
        ev2 = EvidenceRecord(
            id="EVD-002",
            source="test",
            acquisition_method="manual",
            epistemic_status="OBSERVED",
            confidence=0.8,
            supersession_links=[],
            integrity_hash="hash2",
        )

        mock_interface.evidence_get = Mock(
            side_effect=[
                InterfaceResult(success=True, data={"record": ev1}, results=[], audit_id="AUD-001"),
                InterfaceResult(success=True, data={"record": ev2}, results=[], audit_id="AUD-002"),
            ]
        )

        package = builder.build_package(
            primary_item_id="EVD-001",
            package_type=PackageType.ASSESSMENT,
            caller_identity="test-user",
            max_depth=5,
        )

        assert len(package.evidence_records) == 2
        ids = {e.id for e in package.evidence_records}
        # EvidenceRecord auto-generates ID if not in EV-#### format
        assert any(e.id.startswith("EV-") for e in package.evidence_records)

    def test_integrity_hash_calculation(self, builder, mock_interface, sample_evidence):
        """Test integrity hash is calculated."""
        mock_interface.evidence_get = Mock(
            return_value=InterfaceResult(
                success=True,
                data={"record": sample_evidence},
                results=[],
                audit_id="AUD-001",
            )
        )

        package = builder.build_package(
            primary_item_id="EVD-TEST-001",
            package_type=PackageType.ASSESSMENT,
            caller_identity="test-user",
        )

        assert package.integrity_hash != ""
        assert len(package.integrity_hash) == 32  # SHA256 truncated to 32 chars


class TestEvidencePackage:
    """Tests for EvidencePackage dataclass."""

    def test_to_dict(self):
        """Test serialization to dictionary."""
        package = EvidencePackage(
            package_id="PKG-TEST-001",
            package_type=PackageType.ASSESSMENT,
            status=PackageStatus.COMPLETE,
            primary_item_id="EVD-001",
            primary_item_type="evidence",
            evidence_records=[
                EvidenceRecord(
                    id="EVD-001",
                    source="test",
                    acquisition_method="manual",
                    epistemic_status="EXPERIMENTALLY_VALIDATED",
                    confidence=0.9,
                    supersession_links=[],
                    integrity_hash="abc",
                ),
            ],
            metadata={"key": "value"},
            integrity_hash="hash123",
            created_at=datetime.now(UTC),
        )

        d = package.to_dict()

        assert d["package_id"] == "PKG-TEST-001"
        assert d["package_type"] == "ASSESSMENT"
        assert d["status"] == "COMPLETE"
        assert d["primary_item_id"] == "EVD-001"
        assert d["evidence_count"] == 1
        assert d["metadata"] == {"key": "value"}
        assert d["integrity_hash"] == "hash123"


class TestPackageTypeEnum:
    """Tests for PackageType enum."""

    def test_values(self):
        assert PackageType.ASSESSMENT.value == "ASSESSMENT"
        assert PackageType.REVIEW.value == "REVIEW"
        assert PackageType.AUDIT.value == "AUDIT"
        assert PackageType.CROSS_DOMAIN.value == "CROSS_DOMAIN"
        assert PackageType.COMPLIANCE.value == "COMPLIANCE"


class TestPackageStatusEnum:
    """Tests for PackageStatus enum."""

    def test_values(self):
        assert PackageStatus.BUILDING.value == "BUILDING"
        assert PackageStatus.COMPLETE.value == "COMPLETE"
        assert PackageStatus.FAILED.value == "FAILED"
        assert PackageStatus.INCOMPLETE.value == "INCOMPLETE"
