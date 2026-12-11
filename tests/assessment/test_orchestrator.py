"""Tests for Assessment Orchestrator."""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import Mock

import pytest

from ucies.assessment.orchestrator import (
    AssessmentContext,
    AssessmentOrchestrator,
    AssessmentResult,
    AssessmentStatus,
    AssessmentType,
)
from ucies.caca_gates import EnforcementResult, GateEnforcementResult
from ucies.interface import GovernedInterface, InterfaceResult
from ucies.models import EvidenceRecord


class TestAssessmentOrchestrator:
    """Tests for AssessmentOrchestrator."""

    @pytest.fixture
    def mock_interface(self):
        """Create mock interface."""
        interface = Mock(spec=GovernedInterface)
        interface.evidence_get = Mock(
            return_value=InterfaceResult(
                success=True,
                data={
                    "record": EvidenceRecord(
                        id="EVD-TEST-001",
                        source="test",
                        acquisition_method="manual",
                        epistemic_status="EXPERIMENTALLY_VALIDATED",
                        confidence=0.9,
                        supersession_links=[],
                        integrity_hash="abc123",
                    )
                },
                results=[],
                audit_id="AUD-001",
            )
        )
        interface.check_gate_01 = Mock(
            return_value=GateEnforcementResult(
                gate_id="G1",
                gate_name="Constitutional alignment",
                passed=True,
                enforcement_results=[
                    EnforcementResult("LAW-001", True, "Provenance chain complete"),
                ],
                details={"provenance_complete": True},
            )
        )
        return interface

    @pytest.fixture
    def mock_halt_manager(self):
        """Create mock halt manager."""
        halt = Mock()
        halt.is_halted = False
        halt.halt_reason = None
        halt.check_and_halt = Mock()
        return halt

    @pytest.fixture
    def orchestrator(self, mock_interface, mock_halt_manager):
        """Create orchestrator with mocks."""
        return AssessmentOrchestrator(interface=mock_interface, halt_manager=mock_halt_manager)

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

    def test_assess_full(self, orchestrator, sample_evidence, mock_halt_manager):
        """Test full assessment run."""
        context = AssessmentContext(
            assessment_id="ASM-TEST-001",
            assessment_type=AssessmentType.FULL,
            target_items=[sample_evidence],
            caller_identity="test-user",
            authority_level=3,
            domain="science",
            scope="physics",
        )

        result = orchestrator.assess(context)

        assert result.assessment_id == "ASM-TEST-001"
        assert result.assessment_type == AssessmentType.FULL
        assert result.status in (
            AssessmentStatus.COMPLETED,
            AssessmentStatus.FAILED,
            AssessmentStatus.HALTED,
        )
        assert result.items_assessed == 1
        assert result.gates_evaluated >= 0
        assert result.started_at is not None
        assert result.completed_at is not None

    def test_assess_targeted_gates(self, orchestrator, sample_evidence):
        """Test targeted gate assessment."""
        context = AssessmentContext(
            assessment_id="ASM-TEST-002",
            assessment_type=AssessmentType.TARGETED,
            target_items=[sample_evidence],
            target_gates=[1, 5, 6],
            caller_identity="test-user",
        )

        result = orchestrator.assess(context)

        assert result.assessment_type == AssessmentType.TARGETED
        assert result.gates_evaluated <= 3 * 1  # 3 gates * 1 item

    def test_assess_constitutional_halt(self, orchestrator, sample_evidence, mock_halt_manager):
        """Test assessment respects constitutional halt."""
        mock_halt_manager.is_halted = True
        mock_halt_manager.halt_reason = "LAW-030 triggered"

        context = AssessmentContext(
            assessment_id="ASM-TEST-003",
            assessment_type=AssessmentType.FULL,
            target_items=[sample_evidence],
            caller_identity="test-user",
        )

        result = orchestrator.assess(context)

        assert result.status == AssessmentStatus.HALTED
        assert result.constitutional_halt_triggered is True
        assert "LAW-030 triggered" in result.error

    def test_assess_evidence_package(self, orchestrator, mock_interface):
        """Test evidence package assessment."""
        mock_interface.evidence_get = Mock(
            return_value=InterfaceResult(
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
            )
        )

        result = orchestrator.assess_evidence_package(
            evidence_ids=["EVD-TEST-001", "EVD-TEST-002"],
            caller_identity="test-user",
            authority_level=2,
        )

        assert result.assessment_type == AssessmentType.EVIDENCE
        assert "ASM-EPK-" in result.assessment_id

    def test_assess_knowledge_claim(self, orchestrator, mock_interface):
        """Test knowledge claim assessment."""
        from ucies.models import KnowledgeClaim

        mock_interface.knowledge_get = Mock(
            return_value=InterfaceResult(
                success=True,
                data=KnowledgeClaim(
                    id="KNO-TEST-001",
                    state="VERIFIED",
                    scope="physics",
                    owner="test-user",
                    evidence_ids=["EVD-TEST-001"],
                ),
                results=[],
                audit_id="AUD-003",
            )
        )

        result = orchestrator.assess_knowledge_claim(
            claim_id="KCL-TEST-001",
            caller_identity="test-user",
            authority_level=3,
        )

        assert result.assessment_type == AssessmentType.KNOWLEDGE
        assert "ASM-KCL-" in result.assessment_id

    def test_assess_cross_domain(self, orchestrator, sample_evidence):
        """Test cross-domain assessment."""
        context = AssessmentContext(
            assessment_id="ASM-TEST-004",
            assessment_type=AssessmentType.CROSS_DOMAIN,
            target_items=[sample_evidence],
            caller_identity="test-user",
        )

        result = orchestrator.assess_cross_domain(
            source_domain="science",
            target_domain="engineering",
            items=[sample_evidence],
            caller_identity="test-user",
        )

        assert result.assessment_type == AssessmentType.CROSS_DOMAIN
        assert "ASM-XDM-" in result.assessment_id
        assert result.metadata.get("source_domain") == "science"
        assert result.metadata.get("target_domain") == "engineering"

    def test_get_assessment_history(self, orchestrator, sample_evidence):
        """Test assessment history retrieval."""
        context = AssessmentContext(
            assessment_id="ASM-TEST-005",
            assessment_type=AssessmentType.FULL,
            target_items=[sample_evidence],
            caller_identity="test-user",
        )

        orchestrator.assess(context)
        orchestrator.assess(context)

        history = orchestrator.get_assessment_history(limit=10)

        assert len(history) >= 2

    def test_get_assessment(self, orchestrator, sample_evidence):
        """Test get specific assessment."""
        context = AssessmentContext(
            assessment_id="ASM-TEST-006",
            assessment_type=AssessmentType.FULL,
            target_items=[sample_evidence],
            caller_identity="test-user",
        )

        result = orchestrator.assess(context)
        retrieved = orchestrator.get_assessment(result.assessment_id)

        assert retrieved is not None
        assert retrieved.assessment_id == result.assessment_id

    def test_get_assessment_not_found(self, orchestrator):
        """Test get non-existent assessment."""
        retrieved = orchestrator.get_assessment("NONEXISTENT")
        assert retrieved is None


class TestAssessmentContext:
    """Tests for AssessmentContext dataclass."""

    def test_defaults(self):
        """Test default values."""
        context = AssessmentContext(
            assessment_id="TEST",
            assessment_type=AssessmentType.FULL,
            target_items=[],
        )

        assert context.target_gates is None
        assert context.caller_identity == ""
        assert context.authority_level == 0
        assert context.domain is None
        assert context.scope is None
        assert context.metadata == {}
        assert context.created_at is not None

    def test_with_all_fields(self):
        """Test with all fields specified."""
        now = datetime.now(UTC)
        context = AssessmentContext(
            assessment_id="TEST",
            assessment_type=AssessmentType.EVIDENCE,
            target_items=["item1"],
            target_gates=[1, 2, 3],
            caller_identity="user",
            authority_level=5,
            domain="science",
            scope="physics",
            metadata={"key": "value"},
            created_at=now,
        )

        assert context.target_gates == [1, 2, 3]
        assert context.caller_identity == "user"
        assert context.authority_level == 5
        assert context.domain == "science"
        assert context.scope == "physics"
        assert context.metadata == {"key": "value"}
        assert context.created_at == now


class TestAssessmentResult:
    """Tests for AssessmentResult dataclass."""

    def test_defaults(self):
        """Test default values."""
        result = AssessmentResult(
            assessment_id="TEST",
            assessment_type=AssessmentType.FULL,
            status=AssessmentStatus.PENDING,
            overall_passed=False,
            gate_results={},
            items_assessed=0,
            gates_evaluated=0,
            started_at=datetime.now(UTC),
        )

        assert result.completed_at is None
        assert result.error is None
        assert result.constitutional_halt_triggered is False
        assert result.review_required is False
        assert result.metadata == {}


class TestAssessmentStatusEnum:
    """Tests for AssessmentStatus enum."""

    def test_values(self):
        """Test all status values exist."""
        assert AssessmentStatus.PENDING.value == "PENDING"
        assert AssessmentStatus.RUNNING.value == "RUNNING"
        assert AssessmentStatus.COMPLETED.value == "COMPLETED"
        assert AssessmentStatus.FAILED.value == "FAILED"
        assert AssessmentStatus.HALTED.value == "HALTED"
        assert AssessmentStatus.REQUIRES_REVIEW.value == "REQUIRES_REVIEW"


class TestAssessmentTypeEnum:
    """Tests for AssessmentType enum."""

    def test_values(self):
        """Test all type values exist."""
        assert AssessmentType.FULL.value == "FULL"
        assert AssessmentType.TARGETED.value == "TARGETED"
        assert AssessmentType.EVIDENCE.value == "EVIDENCE"
        assert AssessmentType.KNOWLEDGE.value == "KNOWLEDGE"
        assert AssessmentType.CROSS_DOMAIN.value == "CROSS_DOMAIN"
        assert AssessmentType.CONTINUOUS.value == "CONTINUOUS"
