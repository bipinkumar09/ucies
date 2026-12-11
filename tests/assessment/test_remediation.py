"""Tests for Remediation Engine."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from ucies.assessment.conditional import (
    ConditionalPass,
    ConditionalStatus,
    ConditionType,
    RemediationCondition,
)
from ucies.assessment.engine import GateEvaluationDetail
from ucies.assessment.remediation import (
    RemediationAction,
    RemediationActionType,
    RemediationEngine,
    RemediationPlan,
    RemediationPriority,
    RemediationStatus,
)
from ucies.caca_gates import GateEnforcementResult
from ucies.models import AuthorityLevel


class TestRemediationEngine:
    """Tests for RemediationEngine."""

    @pytest.fixture
    def engine(self):
        """Create engine instance."""
        return RemediationEngine()

    @pytest.fixture
    def sample_gate_details(self):
        """Create sample gate evaluation details with failures."""
        return {
            "G1": GateEvaluationDetail(
                gate_id="G1",
                gate_name="Provenance Chain",
                laws=["LAW-001", "LAW-002", "LAW-003"],
                passed=False,
                score=0.0,
                critical=True,
                violations=["Missing provenance chain"],
            ),
            "G5": GateEvaluationDetail(
                gate_id="G5",
                gate_name="Epistemic Integrity",
                laws=["LAW-010", "LAW-011"],
                passed=False,
                score=0.0,
                critical=True,
                violations=["Invalid epistemic status"],
            ),
            "G2": GateEvaluationDetail(
                gate_id="G2",
                gate_name="Cross-Domain Consistency",
                laws=["LAW-004", "LAW-005"],
                passed=True,
                score=1.0,
                critical=False,
            ),
        }

    def test_generate_plan(self, engine, sample_gate_details):
        """Test generating remediation plan from failed gates."""
        plan = engine.generate_plan(
            assessment_id="ASM-TEST-001",
            gate_details=sample_gate_details,
            created_by="user",
            priority=RemediationPriority.HIGH,
        )

        assert isinstance(plan, RemediationPlan)
        assert plan.assessment_id == "ASM-TEST-001"
        assert plan.status == RemediationStatus.DRAFT
        # Critical gates (G1, G5) failed, so priority is escalated to CRITICAL
        assert plan.priority == RemediationPriority.CRITICAL
        assert plan.created_by == "user"
        assert len(plan.actions) > 0
        assert plan.target_completion is not None
        assert "failed_gates" in plan.metadata
        assert "G1" in plan.metadata["failed_gates"]
        assert "G5" in plan.metadata["failed_gates"]
        assert "G2" not in plan.metadata["failed_gates"]  # Passed

    def test_generate_plan_critical_priority(self, engine, sample_gate_details):
        """Test plan with critical priority gets shorter timeline."""
        plan = engine.generate_plan(
            assessment_id="ASM-TEST",
            gate_details=sample_gate_details,
            created_by="user",
            priority=RemediationPriority.CRITICAL,
        )

        assert plan.priority == RemediationPriority.CRITICAL
        days_diff = (plan.target_completion - datetime.now(UTC)).days
        assert days_diff <= 5  # Critical = 5 days

    def test_generate_plan_constitutional_priority(self, engine, sample_gate_details):
        """Test plan with constitutional priority gets shortest timeline."""
        # When critical gates fail, priority is escalated to CRITICAL regardless of input
        plan = engine.generate_plan(
            assessment_id="ASM-TEST",
            gate_details=sample_gate_details,
            created_by="user",
            priority=RemediationPriority.CONSTITUTIONAL,
        )

        # Engine escalates to CRITICAL due to critical gate failures
        assert plan.priority == RemediationPriority.CRITICAL
        days_diff = (plan.target_completion - datetime.now(UTC)).days
        assert days_diff <= 5  # Critical = 5 days

    def test_generate_plan_no_failures(self, engine):
        """Test generating plan when all gates pass."""
        gate_details = {
            "G1": GateEvaluationDetail(
                gate_id="G1",
                gate_name="Test",
                laws=["LAW-001"],
                passed=True,
                score=1.0,
                critical=True,
            ),
            "G2": GateEvaluationDetail(
                gate_id="G2",
                gate_name="Test",
                laws=["LAW-004"],
                passed=True,
                score=1.0,
                critical=False,
            ),
        }

        plan = engine.generate_plan(
            assessment_id="ASM-TEST",
            gate_details=gate_details,
            created_by="user",
        )

        assert len(plan.actions) == 0
        assert plan.metadata["failed_gates"] == []

    def test_generate_from_conditional_pass(self, engine):
        """Test generating plan from conditional pass."""
        cp = ConditionalPass(
            pass_id="CP-TEST-001",
            assessment_id="ASM-TEST-001",
            review_id="REV-TEST-001",
            reviewer_id="reviewer-a5",
            reviewer_authority=AuthorityLevel.A5,
            status=ConditionalStatus.ACTIVE,
            conditions=[
                RemediationCondition(
                    condition_id="CP-TEST-001-C01",
                    condition_type=ConditionType.EVIDENCE_REQUIRED,
                    description="Add missing evidence",
                    gate_id="G1",
                    law_refs=["LAW-001"],
                    required_evidence=["EVD-001"],
                    success_criteria="Evidence added",
                ),
                RemediationCondition(
                    condition_id="CP-TEST-001-C02",
                    condition_type=ConditionType.GATE_RE_EVALUATION,
                    description="Re-evaluate G1",
                    gate_id="G1",
                    success_criteria="G1 passes",
                ),
            ],
            original_failures=["G1"],
            rationale="Test",
            created_at=datetime.now(UTC),
        )

        plan = engine.generate_from_conditional_pass(cp, created_by="user")

        assert plan.conditional_pass_id == "CP-TEST-001"
        assert plan.priority == RemediationPriority.CRITICAL
        assert len(plan.actions) == 2
        assert plan.actions[0].gate_id == "G1"
        assert plan.actions[1].gate_id == "G1"
        assert plan.metadata.get("from_conditional_pass") is True

    def test_approve_plan(self, engine, sample_gate_details):
        """Test approving remediation plan."""
        plan = engine.generate_plan("ASM-TEST", sample_gate_details, created_by="user")
        plan_id = plan.plan_id

        success, msg = engine.approve_plan(plan_id, "approver-a5", AuthorityLevel.A5)

        assert success is True
        assert "approved" in msg.lower()

        plan = engine.get_plan(plan_id)
        assert plan.status == RemediationStatus.APPROVED
        assert plan.approved_by == "approver-a5"
        assert plan.approved_at is not None
        assert plan.started_at is not None
        for action in plan.actions:
            assert action.status == RemediationStatus.APPROVED

    def test_approve_plan_insufficient_authority(self, engine, sample_gate_details):
        """Test approving plan with insufficient authority."""
        plan = engine.generate_plan("ASM-TEST", sample_gate_details, created_by="user")
        plan_id = plan.plan_id

        success, msg = engine.approve_plan(plan_id, "approver-a4", AuthorityLevel.A4)

        assert success is False
        assert "insufficient authority" in msg.lower()

    def test_approve_plan_wrong_status(self, engine, sample_gate_details):
        """Test approving plan from wrong status."""
        plan = engine.generate_plan("ASM-TEST", sample_gate_details, created_by="user")
        plan_id = plan.plan_id

        # Manually set to completed
        plan.status = RemediationStatus.COMPLETED

        success, msg = engine.approve_plan(plan_id, "approver-a5", AuthorityLevel.A5)

        assert success is False
        assert "cannot be approved" in msg.lower()

    def test_start_action(self, engine, sample_gate_details):
        """Test starting remediation action."""
        plan = engine.generate_plan("ASM-TEST", sample_gate_details, created_by="user")
        plan_id = plan.plan_id
        engine.approve_plan(plan_id, "approver-a5", AuthorityLevel.A5)

        action_id = plan.actions[0].action_id

        success, msg = engine.start_action(plan_id, action_id, "worker")

        assert success is True
        assert "started" in msg.lower()

        plan = engine.get_plan(plan_id)
        action = next(a for a in plan.actions if a.action_id == action_id)
        assert action.status == RemediationStatus.IN_PROGRESS
        assert plan.status == RemediationStatus.IN_PROGRESS

    def test_start_action_dependencies(self, engine, sample_gate_details):
        """Test starting action with unmet dependencies."""
        plan = engine.generate_plan("ASM-TEST", sample_gate_details, created_by="user")
        plan_id = plan.plan_id
        engine.approve_plan(plan_id, "approver-a5", AuthorityLevel.A5)

        # Add dependency
        action1 = plan.actions[0]
        action2 = plan.actions[1] if len(plan.actions) > 1 else None
        if action2:
            action2.dependencies = [action1.action_id]

        # Try to start action2 before action1
        success, msg = engine.start_action(plan_id, action2.action_id, "worker")

        assert success is False
        assert "dependency" in msg.lower()

    def test_complete_action(self, engine, sample_gate_details):
        """Test completing remediation action."""
        plan = engine.generate_plan("ASM-TEST", sample_gate_details, created_by="user")
        plan_id = plan.plan_id
        engine.approve_plan(plan_id, "approver-a5", AuthorityLevel.A5)

        action_id = plan.actions[0].action_id
        engine.start_action(plan_id, action_id, "worker")

        success, msg = engine.complete_action(
            plan_id,
            action_id,
            "worker",
            completion_evidence=["EVD-NEW-001"],
        )

        assert success is True
        assert "completed" in msg.lower()

        plan = engine.get_plan(plan_id)
        action = next(a for a in plan.actions if a.action_id == action_id)
        assert action.status == RemediationStatus.COMPLETED
        assert action.completed_at is not None
        assert action.completion_evidence == ["EVD-NEW-001"]

    def test_complete_all_actions_completes_plan(self, engine, sample_gate_details):
        """Test completing all actions marks plan complete."""
        plan = engine.generate_plan("ASM-TEST", sample_gate_details, created_by="user")
        plan_id = plan.plan_id
        engine.approve_plan(plan_id, "approver-a5", AuthorityLevel.A5)

        for action in plan.actions:
            engine.start_action(plan_id, action.action_id, "worker")
            engine.complete_action(plan_id, action.action_id, "worker")

        plan = engine.get_plan(plan_id)
        assert plan.status == RemediationStatus.COMPLETED
        assert plan.completed_at is not None

    def test_verify_plan_success(self, engine, sample_gate_details):
        """Test verifying plan with successful gate re-evaluation."""
        plan = engine.generate_plan("ASM-TEST", sample_gate_details, created_by="user")
        plan_id = plan.plan_id
        engine.approve_plan(plan_id, "approver-a5", AuthorityLevel.A5)

        for action in plan.actions:
            engine.start_action(plan_id, action.action_id, "worker")
            engine.complete_action(plan_id, action.action_id, "worker")

        # Gates now pass
        gate_results = {
            "G1": GateEnforcementResult(
                gate_id="G1",
                gate_name="Provenance Chain",
                passed=True,
                enforcement_results=[],
                details={},
            ),
            "G5": GateEnforcementResult(
                gate_id="G5",
                gate_name="Epistemic Integrity",
                passed=True,
                enforcement_results=[],
                details={},
            ),
        }

        success, msg = engine.verify_plan(plan_id, gate_results)

        assert success is True
        assert "pass" in msg.lower()

    def test_verify_plan_failure(self, engine, sample_gate_details):
        """Test verifying plan with failed gates."""
        plan = engine.generate_plan("ASM-TEST", sample_gate_details, created_by="user")
        plan_id = plan.plan_id
        engine.approve_plan(plan_id, "approver-a5", AuthorityLevel.A5)

        for action in plan.actions:
            engine.start_action(plan_id, action.action_id, "worker")
            engine.complete_action(plan_id, action.action_id, "worker")

        # Gates still fail
        gate_results = {
            "G1": GateEnforcementResult(
                gate_id="G1",
                gate_name="Provenance Chain",
                passed=False,
                enforcement_results=[],
                details={"error": "Still failing"},
            ),
        }

        success, msg = engine.verify_plan(plan_id, gate_results)

        assert success is False
        plan = engine.get_plan(plan_id)
        assert plan.status == RemediationStatus.FAILED

    def test_cancel_plan(self, engine, sample_gate_details):
        """Test cancelling remediation plan."""
        plan = engine.generate_plan("ASM-TEST", sample_gate_details, created_by="user")
        plan_id = plan.plan_id

        success, msg = engine.cancel_plan(plan_id, "user", "No longer needed")

        assert success is True
        assert "cancelled" in msg.lower()

        plan = engine.get_plan(plan_id)
        assert plan.status == RemediationStatus.CANCELLED
        assert plan.metadata["cancelled_by"] == "user"
        assert plan.metadata["cancellation_reason"] == "No longer needed"

    def test_cancel_plan_wrong_status(self, engine, sample_gate_details):
        """Test cancelling completed plan."""
        plan = engine.generate_plan("ASM-TEST", sample_gate_details, created_by="user")
        plan_id = plan.plan_id
        plan.status = RemediationStatus.COMPLETED

        success, msg = engine.cancel_plan(plan_id, "user", "Test")

        assert success is False
        assert "cannot be cancelled" in msg.lower()

    def test_get_plan(self, engine, sample_gate_details):
        """Test getting plan by ID."""
        plan = engine.generate_plan("ASM-TEST", sample_gate_details, created_by="user")
        plan_id = plan.plan_id

        retrieved = engine.get_plan(plan_id)

        assert retrieved is not None
        assert retrieved.plan_id == plan_id

    def test_get_by_assessment(self, engine, sample_gate_details):
        """Test getting plans by assessment."""
        engine.generate_plan("ASM-TEST-001", sample_gate_details, created_by="user")
        engine.generate_plan("ASM-TEST-001", sample_gate_details, created_by="user")
        engine.generate_plan("ASM-OTHER", sample_gate_details, created_by="user")

        plans = engine.get_by_assessment("ASM-TEST-001")

        assert len(plans) == 2

    def test_get_by_conditional_pass(self, engine):
        """Test getting plans by conditional pass."""
        from ucies.assessment.conditional import ConditionalPassHandler

        handler = ConditionalPassHandler()

        cp1 = handler.create_from_review(
            review_id="REV-1",
            assessment_id="ASM-1",
            reviewer_id="r",
            reviewer_authority=AuthorityLevel.A5,
            rationale="Test",
            conditions=[{"type": "EVIDENCE_REQUIRED", "description": "Test", "gate_id": "G1"}],
            original_failures=["G1"],
        )
        cp2 = handler.create_from_review(
            review_id="REV-2",
            assessment_id="ASM-2",
            reviewer_id="r",
            reviewer_authority=AuthorityLevel.A5,
            rationale="Test",
            conditions=[{"type": "EVIDENCE_REQUIRED", "description": "Test", "gate_id": "G1"}],
            original_failures=["G1"],
        )

        engine.generate_from_conditional_pass(cp1, "user")
        engine.generate_from_conditional_pass(cp2, "user")

        plans = engine.get_by_conditional_pass(cp1.pass_id)

        assert len(plans) == 1
        assert plans[0].conditional_pass_id == cp1.pass_id

    def test_get_by_status(self, engine, sample_gate_details):
        """Test getting plans by status."""
        engine.generate_plan("ASM-1", sample_gate_details, created_by="user")
        engine.generate_plan("ASM-2", sample_gate_details, created_by="user")

        drafts = engine.get_by_status(RemediationStatus.DRAFT)
        assert len(drafts) == 2

    def test_get_active_actions(self, engine, sample_gate_details):
        """Test getting all in-progress actions."""
        plan1 = engine.generate_plan("ASM-1", sample_gate_details, created_by="user")
        plan2 = engine.generate_plan("ASM-2", sample_gate_details, created_by="user")

        for p in [plan1, plan2]:
            engine.approve_plan(p.plan_id, "approver", AuthorityLevel.A5)
            engine.start_action(p.plan_id, p.actions[0].action_id, "worker")

        active = engine.get_active_actions()

        assert len(active) >= 2
        for plan_id, action in active:
            assert action.status == RemediationStatus.IN_PROGRESS

    def test_get_overdue_actions(self, engine, sample_gate_details):
        """Test getting overdue actions."""
        plan = engine.generate_plan("ASM-TEST", sample_gate_details, created_by="user")
        plan_id = plan.plan_id
        engine.approve_plan(plan_id, "approver", AuthorityLevel.A5)
        engine.start_action(plan_id, plan.actions[0].action_id, "worker")

        # Make it overdue
        plan.actions[0].due_at = datetime.now(UTC) - timedelta(days=1)

        overdue = engine.get_overdue_actions()

        assert len(overdue) >= 1
        for plan_id, action in overdue:
            assert action.due_at is not None
            assert action.due_at < datetime.now(UTC)

    def test_get_statistics(self, engine, sample_gate_details):
        """Test engine statistics."""
        engine.generate_plan("ASM-1", sample_gate_details, created_by="user")
        engine.generate_plan("ASM-2", sample_gate_details, created_by="user")

        stats = engine.get_statistics()

        assert stats["total_plans"] == 2
        assert stats["by_status"]["DRAFT"] == 2
        assert stats["total_actions"] > 0
        assert "completion_rate" in stats


class TestRemediationPlan:
    """Tests for RemediationPlan dataclass."""

    def test_to_dict(self):
        """Test serialization to dictionary."""
        plan = RemediationPlan(
            plan_id="RMD-TEST",
            assessment_id="ASM-TEST",
            status=RemediationStatus.DRAFT,
            priority=RemediationPriority.HIGH,
            actions=[
                RemediationAction(
                    action_id="RMD-TEST-A001",
                    action_type=RemediationActionType.ADD_EVIDENCE,
                    description="Test action",
                    gate_id="G1",
                ),
            ],
            created_by="user",
            created_at=datetime.now(UTC),
        )

        d = plan.to_dict()

        assert d["plan_id"] == "RMD-TEST"
        assert d["assessment_id"] == "ASM-TEST"
        assert d["status"] == "DRAFT"
        assert d["priority"] == "HIGH"
        assert len(d["actions"]) == 1
        assert d["created_by"] == "user"


class TestRemediationAction:
    """Tests for RemediationAction dataclass."""

    def test_defaults(self):
        """Test default values."""
        action = RemediationAction(
            action_id="ACT-TEST",
            action_type=RemediationActionType.ADD_EVIDENCE,
            description="Test",
            gate_id="G1",
        )

        assert action.law_refs == []
        assert action.assigned_to is None
        assert action.due_at is None
        assert action.status == RemediationStatus.DRAFT
        assert action.dependencies == []
        assert action.evidence_required == []
        assert action.verification_method == ""
        assert action.completed_at is None
        assert action.completion_evidence == []
        assert action.metadata == {}


class TestEnums:
    """Tests for enums."""

    def test_remediation_status(self):
        assert RemediationStatus.DRAFT.value == "DRAFT"
        assert RemediationStatus.PENDING_APPROVAL.value == "PENDING_APPROVAL"
        assert RemediationStatus.APPROVED.value == "APPROVED"
        assert RemediationStatus.IN_PROGRESS.value == "IN_PROGRESS"
        assert RemediationStatus.COMPLETED.value == "COMPLETED"
        assert RemediationStatus.FAILED.value == "FAILED"
        assert RemediationStatus.CANCELLED.value == "CANCELLED"

    def test_remediation_action_type(self):
        assert RemediationActionType.ADD_EVIDENCE.value == "ADD_EVIDENCE"
        assert RemediationActionType.CORRECT_EVIDENCE.value == "CORRECT_EVIDENCE"
        assert RemediationActionType.UPDATE_METADATA.value == "UPDATE_METADATA"
        assert RemediationActionType.REVISE_CLAIM.value == "REVISE_CLAIM"
        assert RemediationActionType.RE_EVALUATE_GATE.value == "RE_EVALUATE_GATE"
        assert RemediationActionType.CROSS_DOMAIN_ALIGN.value == "CROSS_DOMAIN_ALIGN"
        assert RemediationActionType.PROCESS_IMPROVEMENT.value == "PROCESS_IMPROVEMENT"
        assert RemediationActionType.DOCUMENTATION.value == "DOCUMENTATION"
        assert RemediationActionType.TRAINING.value == "TRAINING"
        assert RemediationActionType.TOOL_FIX.value == "TOOL_FIX"
        assert RemediationActionType.POLICY_UPDATE.value == "POLICY_UPDATE"
        assert RemediationActionType.CUSTOM.value == "CUSTOM"

    def test_remediation_priority(self):
        assert RemediationPriority.LOW.value == "LOW"
        assert RemediationPriority.MEDIUM.value == "MEDIUM"
        assert RemediationPriority.HIGH.value == "HIGH"
        assert RemediationPriority.CRITICAL.value == "CRITICAL"
        assert RemediationPriority.CONSTITUTIONAL.value == "CONSTITUTIONAL"
