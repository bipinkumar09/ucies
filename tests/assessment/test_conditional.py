"""Tests for Conditional Pass Handler."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from ucies.assessment.conditional import (
    ConditionalPass,
    ConditionalPassHandler,
    ConditionalStatus,
    ConditionType,
    RemediationCondition,
)
from ucies.caca_gates import GateEnforcementResult
from ucies.models import AuthorityLevel


class TestConditionalPassHandler:
    """Tests for ConditionalPassHandler."""

    @pytest.fixture
    def handler(self):
        """Create handler instance."""
        return ConditionalPassHandler()

    def test_create_from_review(self, handler):
        """Test creating conditional pass from review decision."""
        conditions = [
            {
                "type": "EVIDENCE_REQUIRED",
                "description": "Add missing provenance evidence",
                "gate_id": "G1",
                "law_refs": ["LAW-001"],
                "required_evidence": ["EVD-NEW-001"],
                "success_criteria": "Provenance chain complete",
            },
            {
                "type": "GATE_RE_EVALUATION",
                "description": "Re-evaluate G1 after evidence added",
                "gate_id": "G1",
                "law_refs": ["LAW-001"],
                "success_criteria": "G1 passes",
            },
        ]

        cp = handler.create_from_review(
            review_id="REV-TEST-001",
            assessment_id="ASM-TEST-001",
            reviewer_id="reviewer-a5",
            reviewer_authority=AuthorityLevel.A5,
            rationale="Evidence gaps identified",
            conditions=conditions,
            original_failures=["G1"],
            priority="HIGH",
        )

        assert isinstance(cp, ConditionalPass)
        assert cp.assessment_id == "ASM-TEST-001"
        assert cp.review_id == "REV-TEST-001"
        assert cp.reviewer_id == "reviewer-a5"
        assert cp.reviewer_authority == AuthorityLevel.A5
        assert cp.status == ConditionalStatus.ACTIVE
        assert len(cp.conditions) == 2
        assert cp.original_failures == ["G1"]
        assert cp.rationale == "Evidence gaps identified"
        assert cp.expires_at is not None

    def test_create_from_review_critical_priority(self, handler):
        """Test conditional pass with critical priority has shorter expiry."""
        conditions = [{"type": "EVIDENCE_REQUIRED", "description": "Test"}]

        cp = handler.create_from_review(
            review_id="REV-TEST",
            assessment_id="ASM-TEST",
            reviewer_id="reviewer-a5",
            reviewer_authority=AuthorityLevel.A5,
            rationale="Test",
            conditions=conditions,
            original_failures=["G1"],
            priority="CONSTITUTIONAL",
        )

        # Critical/constitutional should have 7 day expiry
        assert cp.expires_at is not None
        days_diff = (cp.expires_at - datetime.now(UTC)).days
        assert days_diff <= 7

    def test_update_condition_status(self, handler):
        """Test updating condition status."""
        conditions = [
            {"type": "EVIDENCE_REQUIRED", "description": "Add evidence", "gate_id": "G1"},
        ]

        cp = handler.create_from_review(
            review_id="REV-TEST",
            assessment_id="ASM-TEST",
            reviewer_id="reviewer-a5",
            reviewer_authority=AuthorityLevel.A5,
            rationale="Test",
            conditions=conditions,
            original_failures=["G1"],
        )

        condition_id = cp.conditions[0].condition_id

        success, msg = handler.update_condition_status(
            pass_id=cp.pass_id,
            condition_id=condition_id,
            status=ConditionalStatus.SATISFIED,
            satisfaction_evidence=["EVD-NEW-001"],
        )

        assert success is True
        condition = next(c for c in cp.conditions if c.condition_id == condition_id)
        assert condition.status == ConditionalStatus.SATISFIED
        assert condition.satisfaction_evidence == ["EVD-NEW-001"]
        assert condition.satisfied_at is not None
        assert cp.status == ConditionalStatus.SATISFIED  # All conditions satisfied
        assert cp.completed_at is not None

    def test_update_condition_status_not_found(self, handler):
        """Test updating non-existent condition."""
        success, msg = handler.update_condition_status(
            pass_id="NONEXISTENT",
            condition_id="COND-TEST",
            status=ConditionalStatus.SATISFIED,
        )

        assert success is False
        assert "not found" in msg.lower()

    def test_submit_evidence(self, handler):
        """Test submitting evidence for condition."""
        conditions = [
            {
                "type": "EVIDENCE_REQUIRED",
                "description": "Add evidence",
                "gate_id": "G1",
                "required_evidence": ["EVD-001", "EVD-002"],
            },
        ]

        cp = handler.create_from_review(
            review_id="REV-TEST",
            assessment_id="ASM-TEST",
            reviewer_id="reviewer-a5",
            reviewer_authority=AuthorityLevel.A5,
            rationale="Test",
            conditions=conditions,
            original_failures=["G1"],
        )

        condition_id = cp.conditions[0].condition_id

        success, msg = handler.submit_evidence(
            pass_id=cp.pass_id,
            condition_id=condition_id,
            evidence_ids=["EVD-001", "EVD-002"],
            submitted_by="user",
        )

        assert success is True
        condition = next(c for c in cp.conditions if c.condition_id == condition_id)
        assert condition.satisfaction_evidence == ["EVD-001", "EVD-002"]
        assert condition.status == ConditionalStatus.IN_PROGRESS

    def test_submit_evidence_missing_required(self, handler):
        """Test submitting incomplete evidence."""
        conditions = [
            {
                "type": "EVIDENCE_REQUIRED",
                "description": "Add evidence",
                "gate_id": "G1",
                "required_evidence": ["EVD-001", "EVD-002"],
            },
        ]

        cp = handler.create_from_review(
            review_id="REV-TEST",
            assessment_id="ASM-TEST",
            reviewer_id="reviewer-a5",
            reviewer_authority=AuthorityLevel.A5,
            rationale="Test",
            conditions=conditions,
            original_failures=["G1"],
        )

        condition_id = cp.conditions[0].condition_id

        success, msg = handler.submit_evidence(
            pass_id=cp.pass_id,
            condition_id=condition_id,
            evidence_ids=["EVD-001"],  # Missing EVD-002
            submitted_by="user",
        )

        assert success is False
        assert "missing" in msg.lower()

    def test_evaluate_satisfaction_gate_passed(self, handler):
        """Test evaluating satisfaction when gate passes."""
        conditions = [
            {"type": "GATE_RE_EVALUATION", "description": "Re-eval G1", "gate_id": "G1"},
        ]

        cp = handler.create_from_review(
            review_id="REV-TEST",
            assessment_id="ASM-TEST",
            reviewer_id="reviewer-a5",
            reviewer_authority=AuthorityLevel.A5,
            rationale="Test",
            conditions=conditions,
            original_failures=["G1"],
        )

        gate_results = {
            "G1": GateEnforcementResult(
                gate_id="G1", gate_name="Test", passed=True, enforcement_results=[], details={}
            ),
        }

        satisfied, msg = handler.evaluate_satisfaction(cp.pass_id, gate_results)

        assert satisfied is True
        assert cp.status == ConditionalStatus.SATISFIED

    def test_evaluate_satisfaction_gate_failed(self, handler):
        """Test evaluating satisfaction when gate still fails."""
        conditions = [
            {"type": "GATE_RE_EVALUATION", "description": "Re-eval G1", "gate_id": "G1"},
        ]

        cp = handler.create_from_review(
            review_id="REV-TEST",
            assessment_id="ASM-TEST",
            reviewer_id="reviewer-a5",
            reviewer_authority=AuthorityLevel.A5,
            rationale="Test",
            conditions=conditions,
            original_failures=["G1"],
        )

        gate_results = {
            "G1": GateEnforcementResult(
                gate_id="G1", gate_name="Test", passed=False, enforcement_results=[], details={}
            ),
        }

        satisfied, msg = handler.evaluate_satisfaction(cp.pass_id, gate_results)

        assert satisfied is False
        assert cp.status != ConditionalStatus.SATISFIED

    def test_waive_condition(self, handler):
        """Test waiving condition with A6+ authority."""
        conditions = [
            {"type": "EVIDENCE_REQUIRED", "description": "Add evidence", "gate_id": "G1"},
        ]

        cp = handler.create_from_review(
            review_id="REV-TEST",
            assessment_id="ASM-TEST",
            reviewer_id="reviewer-a6",  # A6 authority
            reviewer_authority=AuthorityLevel.A6,
            rationale="Test",
            conditions=conditions,
            original_failures=["G1"],
        )

        condition_id = cp.conditions[0].condition_id

        success, msg = handler.waive_condition(
            pass_id=cp.pass_id,
            condition_id=condition_id,
            waived_by="reviewer-a6",
            rationale="Risk accepted",
        )

        assert success is True
        condition = next(c for c in cp.conditions if c.condition_id == condition_id)
        assert condition.status == ConditionalStatus.WAIVED
        assert condition.metadata["waived_by"] == "reviewer-a6"
        assert cp.status == ConditionalStatus.SATISFIED  # All conditions satisfied/waived

    def test_waive_condition_insufficient_authority(self, handler):
        """Test waiving condition with insufficient authority (A5)."""
        conditions = [
            {"type": "EVIDENCE_REQUIRED", "description": "Add evidence", "gate_id": "G1"},
        ]

        cp = handler.create_from_review(
            review_id="REV-TEST",
            assessment_id="ASM-TEST",
            reviewer_id="reviewer-a5",  # A5 authority - insufficient
            reviewer_authority=AuthorityLevel.A5,
            rationale="Test",
            conditions=conditions,
            original_failures=["G1"],
        )

        condition_id = cp.conditions[0].condition_id

        success, msg = handler.waive_condition(
            pass_id=cp.pass_id,
            condition_id=condition_id,
            waived_by="reviewer-a5",
            rationale="Risk accepted",
        )

        assert success is False
        assert "insufficient authority" in msg.lower()

    def test_check_expirations(self, handler):
        """Test checking for expired conditional passes."""
        conditions = [
            {"type": "EVIDENCE_REQUIRED", "description": "Add evidence", "gate_id": "G1"},
        ]

        cp = handler.create_from_review(
            review_id="REV-TEST",
            assessment_id="ASM-TEST",
            reviewer_id="reviewer-a5",
            reviewer_authority=AuthorityLevel.A5,
            rationale="Test",
            conditions=conditions,
            original_failures=["G1"],
            priority="NORMAL",
        )

        # Manually expire
        cp.expires_at = datetime.now(UTC) - timedelta(days=1)
        for c in cp.conditions:
            c.due_at = datetime.now(UTC) - timedelta(days=1)

        expired = handler.check_expirations()

        assert cp.pass_id in expired
        assert cp.status == ConditionalStatus.EXPIRED

    def test_get_conditional_pass(self, handler):
        """Test getting conditional pass by ID."""
        conditions = [{"type": "EVIDENCE_REQUIRED", "description": "Test"}]

        cp = handler.create_from_review(
            review_id="REV-TEST",
            assessment_id="ASM-TEST",
            reviewer_id="reviewer-a5",
            reviewer_authority=AuthorityLevel.A5,
            rationale="Test",
            conditions=conditions,
            original_failures=["G1"],
        )

        retrieved = handler.get_conditional_pass(cp.pass_id)

        assert retrieved is not None
        assert retrieved.pass_id == cp.pass_id

    def test_get_by_assessment(self, handler):
        """Test getting passes by assessment."""
        conditions = [{"type": "EVIDENCE_REQUIRED", "description": "Test"}]

        handler.create_from_review(
            "REV-1", "ASM-TEST", "reviewer-a5", AuthorityLevel.A5, "Test", conditions, ["G1"]
        )
        handler.create_from_review(
            "REV-2", "ASM-TEST", "reviewer-a5", AuthorityLevel.A5, "Test", conditions, ["G2"]
        )
        handler.create_from_review(
            "REV-3", "ASM-OTHER", "reviewer-a5", AuthorityLevel.A5, "Test", conditions, ["G1"]
        )

        passes = handler.get_by_assessment("ASM-TEST")

        assert len(passes) == 2

    def test_get_by_status(self, handler):
        """Test getting passes by status."""
        conditions = [{"type": "EVIDENCE_REQUIRED", "description": "Test"}]

        handler.create_from_review(
            "REV-1", "ASM-1", "reviewer-a5", AuthorityLevel.A5, "Test", conditions, ["G1"]
        )
        handler.create_from_review(
            "REV-2", "ASM-2", "reviewer-a5", AuthorityLevel.A5, "Test", conditions, ["G1"]
        )

        active = handler.get_by_status(ConditionalStatus.ACTIVE)
        assert len(active) == 2

    def test_get_active_conditions(self, handler):
        """Test getting all active conditions."""
        conditions = [
            {"type": "EVIDENCE_REQUIRED", "description": "Test 1", "gate_id": "G1"},
            {"type": "GATE_RE_EVALUATION", "description": "Test 2", "gate_id": "G2"},
        ]

        handler.create_from_review(
            "REV-1", "ASM-1", "reviewer-a5", AuthorityLevel.A5, "Test", conditions, ["G1", "G2"]
        )

        active = handler.get_active_conditions()

        assert len(active) == 2
        for pass_id, condition in active:
            assert condition.status in (ConditionalStatus.ACTIVE, ConditionalStatus.IN_PROGRESS)

    def test_get_statistics(self, handler):
        """Test handler statistics."""
        conditions = [{"type": "EVIDENCE_REQUIRED", "description": "Test"}]

        handler.create_from_review(
            "REV-1", "ASM-1", "reviewer-a5", AuthorityLevel.A5, "Test", conditions, ["G1"]
        )
        handler.create_from_review(
            "REV-2", "ASM-2", "reviewer-a5", AuthorityLevel.A5, "Test", conditions, ["G1"]
        )

        stats = handler.get_statistics()

        assert stats["total_passes"] == 2
        assert stats["total_conditions"] == 2
        assert "by_status" in stats


class TestConditionalPass:
    """Tests for ConditionalPass dataclass."""

    def test_to_dict(self):
        """Test serialization to dictionary."""
        cp = ConditionalPass(
            pass_id="CP-TEST",
            assessment_id="ASM-TEST",
            review_id="REV-TEST",
            reviewer_id="reviewer-a5",
            reviewer_authority=AuthorityLevel.A5,
            status=ConditionalStatus.ACTIVE,
            conditions=[
                RemediationCondition(
                    condition_id="CP-TEST-C01",
                    condition_type=ConditionType.EVIDENCE_REQUIRED,
                    description="Test",
                    gate_id="G1",
                ),
            ],
            original_failures=["G1"],
            rationale="Test rationale",
            created_at=datetime.now(UTC),
        )

        d = cp.to_dict()

        assert d["pass_id"] == "CP-TEST"
        assert d["assessment_id"] == "ASM-TEST"
        assert d["reviewer_authority"] == "A5"
        assert d["status"] == "ACTIVE"
        assert len(d["conditions"]) == 1
        assert d["original_failures"] == ["G1"]


class TestRemediationCondition:
    """Tests for RemediationCondition dataclass."""

    def test_defaults(self):
        """Test default values."""
        condition = RemediationCondition(
            condition_id="COND-TEST",
            condition_type=ConditionType.EVIDENCE_REQUIRED,
            description="Test",
        )

        assert condition.gate_id is None
        assert condition.law_refs == []
        assert condition.required_evidence == []
        assert condition.success_criteria == ""
        assert condition.status == ConditionalStatus.ACTIVE
        assert condition.assigned_to is None
        assert condition.due_at is None
        assert condition.satisfied_at is None
        assert condition.satisfaction_evidence == []
        assert condition.metadata == {}


class TestEnums:
    """Tests for enums."""

    def test_conditional_status(self):
        assert ConditionalStatus.ACTIVE.value == "ACTIVE"
        assert ConditionalStatus.IN_PROGRESS.value == "IN_PROGRESS"
        assert ConditionalStatus.SATISFIED.value == "SATISFIED"
        assert ConditionalStatus.FAILED.value == "FAILED"
        assert ConditionalStatus.EXPIRED.value == "EXPIRED"
        assert ConditionalStatus.WAIVED.value == "WAIVED"

    def test_condition_type(self):
        assert ConditionType.EVIDENCE_REQUIRED.value == "EVIDENCE_REQUIRED"
        assert ConditionType.GATE_RE_EVALUATION.value == "GATE_RE_EVALUATION"
        assert ConditionType.CROSS_DOMAIN_VALIDATION.value == "CROSS_DOMAIN_VALIDATION"
        assert ConditionType.DOCUMENTATION_UPDATE.value == "DOCUMENTATION_UPDATE"
        assert ConditionType.PROCESS_CHANGE.value == "PROCESS_CHANGE"
        assert ConditionType.AUTHORITY_APPROVAL.value == "AUTHORITY_APPROVAL"
        assert ConditionType.CUSTOM.value == "CUSTOM"
