"""Tests for Reviewer Workflow."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from ucies.assessment.orchestrator import AssessmentResult, AssessmentStatus, AssessmentType
from ucies.assessment.workflow import (
    ReviewDecision,
    ReviewerWorkflow,
    ReviewPriority,
    ReviewRecord,
    ReviewStatus,
)
from ucies.caca_gates import EnforcementResult, GateEnforcementResult
from ucies.models import AuthorityLevel


class TestReviewerWorkflow:
    """Tests for ReviewerWorkflow."""

    @pytest.fixture
    def workflow(self):
        """Create workflow instance."""
        return ReviewerWorkflow()

    @pytest.fixture
    def sample_assessment_result(self):
        """Create sample assessment result."""
        return AssessmentResult(
            assessment_id="ASM-TEST-001",
            assessment_type=AssessmentType.FULL,
            status=AssessmentStatus.FAILED,
            overall_passed=False,
            gate_results={
                "G1": GateEnforcementResult(
                    gate_id="G1",
                    gate_name="Constitutional alignment",
                    passed=False,
                    enforcement_results=[EnforcementResult("LAW-001", False, "Prov missing")],
                    details={},
                ),
            },
            items_assessed=1,
            gates_evaluated=16,
            started_at=datetime.now(UTC),
            completed_at=datetime.now(UTC),
        )

    def test_register_reviewer(self, workflow):
        """Test registering reviewers."""
        workflow.register_reviewer("reviewer-a5", AuthorityLevel.A5)
        workflow.register_reviewer("reviewer-a6", AuthorityLevel.A6)
        workflow.register_reviewer("reviewer-a7", AuthorityLevel.A7)

        assert "reviewer-a5" in workflow._reviewer_pool[AuthorityLevel.A5]
        assert "reviewer-a6" in workflow._reviewer_pool[AuthorityLevel.A6]
        assert "reviewer-a7" in workflow._reviewer_pool[AuthorityLevel.A7]

    def test_unregister_reviewer(self, workflow):
        """Test unregistering reviewer."""
        workflow.register_reviewer("reviewer-a5", AuthorityLevel.A5)
        workflow.unregister_reviewer("reviewer-a5")

        assert "reviewer-a5" not in workflow._reviewer_pool[AuthorityLevel.A5]

    def test_trigger_review_normal(self, workflow, sample_assessment_result):
        """Test triggering normal priority review."""
        workflow.register_reviewer("reviewer-a5", AuthorityLevel.A5)

        record = workflow.trigger_review(
            assessment_result=sample_assessment_result,
            trigger_reason="Critical gate failure",
        )

        assert isinstance(record, ReviewRecord)
        assert record.assessment_id == "ASM-TEST-001"
        assert record.status == ReviewStatus.ASSIGNED
        assert record.priority == ReviewPriority.HIGH  # Failed assessment -> HIGH
        assert len(record.assignments) == 1
        assert record.assignments[0].reviewer_id == "reviewer-a5"

    def test_trigger_review_constitutional_halt(self, workflow):
        """Test triggering review for constitutional halt."""
        workflow.register_reviewer("reviewer-a5", AuthorityLevel.A5)

        halted_result = AssessmentResult(
            assessment_id="ASM-TEST-002",
            assessment_type=AssessmentType.FULL,
            status=AssessmentStatus.HALTED,
            overall_passed=False,
            gate_results={},
            items_assessed=1,
            gates_evaluated=16,
            started_at=datetime.now(UTC),
            completed_at=datetime.now(UTC),
            constitutional_halt_triggered=True,
            error="LAW-030 triggered",
        )

        record = workflow.trigger_review(
            assessment_result=halted_result,
            trigger_reason="Constitutional halt",
        )

        assert record.priority == ReviewPriority.CONSTITUTIONAL
        assert record.trigger_reason == "Constitutional halt"

    def test_trigger_review_no_reviewers(self, workflow, sample_assessment_result):
        """Test triggering review with no available reviewers."""
        # Don't register any reviewers

        record = workflow.trigger_review(
            assessment_result=sample_assessment_result,
            trigger_reason="Test",
        )

        assert record.status == ReviewStatus.ESCALATED

    def test_acknowledge_review(self, workflow, sample_assessment_result):
        """Test acknowledging review assignment."""
        workflow.register_reviewer("reviewer-a5", AuthorityLevel.A5)

        record = workflow.trigger_review(sample_assessment_result, "Test")
        review_id = record.review_id

        success, msg = workflow.acknowledge_review(review_id, "reviewer-a5")

        assert success is True
        assert msg == "Acknowledged"

        record = workflow.get_review(review_id)
        assert record.status == ReviewStatus.IN_REVIEW
        assert record.assignments[0].acknowledged_at is not None

    def test_acknowledge_review_not_assigned(self, workflow):
        """Test acknowledging review not assigned to reviewer."""
        success, msg = workflow.acknowledge_review("NONEXISTENT", "reviewer-a5")

        assert success is False
        assert "not found" in msg.lower()

    def test_submit_decision_approve(self, workflow, sample_assessment_result):
        """Test submitting approve decision."""
        workflow.register_reviewer("reviewer-a5", AuthorityLevel.A5)

        record = workflow.trigger_review(sample_assessment_result, "Test")
        review_id = record.review_id
        workflow.acknowledge_review(review_id, "reviewer-a5")

        success, msg = workflow.submit_decision(
            review_id=review_id,
            reviewer_id="reviewer-a5",
            decision=ReviewDecision.APPROVE,
            rationale="All issues resolved",
        )

        assert success is True
        assert "APPROVE" in msg

        record = workflow.get_review(review_id)
        assert record.status == ReviewStatus.APPROVED
        assert record.final_decision == ReviewDecision.APPROVE
        assert record.decision_rationale == "All issues resolved"
        assert record.completed_at is not None

    def test_submit_decision_reject(self, workflow, sample_assessment_result):
        """Test submitting reject decision."""
        workflow.register_reviewer("reviewer-a5", AuthorityLevel.A5)

        record = workflow.trigger_review(sample_assessment_result, "Test")
        review_id = record.review_id
        workflow.acknowledge_review(review_id, "reviewer-a5")

        success, msg = workflow.submit_decision(
            review_id=review_id,
            reviewer_id="reviewer-a5",
            decision=ReviewDecision.REJECT,
            rationale="Fundamental issues remain",
        )

        assert success is True
        record = workflow.get_review(review_id)
        assert record.status == ReviewStatus.REJECTED
        assert record.final_decision == ReviewDecision.REJECT

    def test_submit_decision_conditional_pass(self, workflow, sample_assessment_result):
        """Test submitting conditional pass decision."""
        workflow.register_reviewer("reviewer-a5", AuthorityLevel.A5)

        record = workflow.trigger_review(sample_assessment_result, "Test")
        review_id = record.review_id
        workflow.acknowledge_review(review_id, "reviewer-a5")

        success, msg = workflow.submit_decision(
            review_id=review_id,
            reviewer_id="reviewer-a5",
            decision=ReviewDecision.CONDITIONAL_PASS,
            rationale="Fix evidence then re-evaluate",
            conditions=["Add missing evidence", "Re-run G1"],
        )

        assert success is True
        record = workflow.get_review(review_id)
        assert record.status == ReviewStatus.CONDITIONAL
        assert record.final_decision == ReviewDecision.CONDITIONAL_PASS
        assert record.conditions == ["Add missing evidence", "Re-run G1"]

    def test_submit_decision_escalate(self, workflow, sample_assessment_result):
        """Test submitting escalate decision."""
        workflow.register_reviewer("reviewer-a5", AuthorityLevel.A5)
        # Don't register A6 so A5 gets assigned as primary

        record = workflow.trigger_review(sample_assessment_result, "Test")
        review_id = record.review_id
        # Get the assigned reviewer
        assigned_reviewer = record.assignments[0].reviewer_id
        workflow.acknowledge_review(review_id, assigned_reviewer)

        success, msg = workflow.submit_decision(
            review_id=review_id,
            reviewer_id=assigned_reviewer,
            decision=ReviewDecision.ESCALATE,
            rationale="Requires higher authority",
        )

        assert success is True
        record = workflow.get_review(review_id)
        # No higher authority reviewer available, so status stays ESCALATED
        assert record.status == ReviewStatus.ESCALATED
        assert len(record.assignments) >= 1

    def test_submit_decision_insufficient_authority(self, workflow, sample_assessment_result):
        """Test submitting decision with insufficient authority."""
        workflow.register_reviewer("reviewer-a5", AuthorityLevel.A5)

        record = workflow.trigger_review(
            sample_assessment_result, "Test", required_authority=AuthorityLevel.A5
        )
        review_id = record.review_id

        # Try to submit decision with a reviewer who wasn't assigned
        success, msg = workflow.submit_decision(
            review_id=review_id,
            reviewer_id="reviewer-a4",
            decision=ReviewDecision.APPROVE,
            rationale="Test",
        )

        assert success is False
        assert "not assigned" in msg.lower()

    def test_add_comment(self, workflow, sample_assessment_result):
        """Test adding comment to review."""
        workflow.register_reviewer("reviewer-a5", AuthorityLevel.A5)

        record = workflow.trigger_review(sample_assessment_result, "Test")
        review_id = record.review_id
        workflow.acknowledge_review(review_id, "reviewer-a5")

        success, msg = workflow.add_comment(
            review_id=review_id,
            reviewer_id="reviewer-a5",
            content="Need clarification on evidence",
        )

        assert success is True
        record = workflow.get_review(review_id)
        assert len(record.comments) == 1
        assert record.comments[0].content == "Need clarification on evidence"

    def test_check_timeouts(self, workflow, sample_assessment_result):
        """Test timeout checking and escalation."""
        workflow.register_reviewer("reviewer-a5", AuthorityLevel.A5)
        workflow.register_reviewer("reviewer-a6", AuthorityLevel.A6)

        record = workflow.trigger_review(
            sample_assessment_result, "Test", priority=ReviewPriority.CRITICAL
        )
        review_id = record.review_id

        # Acknowledge the review first
        workflow.acknowledge_review(review_id, record.assignments[0].reviewer_id)

        # Manually set due date to past
        record.assignments[0].due_at = datetime.now(UTC) - timedelta(hours=1)

        escalated = workflow.check_timeouts()

        assert review_id in escalated
        record = workflow.get_review(review_id)
        assert record.status == ReviewStatus.ESCALATED

    def test_get_reviews_by_assessment(self, workflow, sample_assessment_result):
        """Test getting reviews by assessment."""
        workflow.register_reviewer("reviewer-a5", AuthorityLevel.A5)

        workflow.trigger_review(sample_assessment_result, "Test 1")
        workflow.trigger_review(sample_assessment_result, "Test 2")

        reviews = workflow.get_reviews_by_assessment("ASM-TEST-001")

        assert len(reviews) == 2

    def test_get_reviews_by_reviewer(self, workflow, sample_assessment_result):
        """Test getting reviews by reviewer."""
        workflow.register_reviewer("reviewer-a5", AuthorityLevel.A5)
        workflow.register_reviewer("reviewer-a6", AuthorityLevel.A6)

        record = workflow.trigger_review(sample_assessment_result, "Test")
        assigned_reviewer = record.assignments[0].reviewer_id

        reviews = workflow.get_reviews_by_reviewer(assigned_reviewer)
        assert len(reviews) == 1

    def test_get_reviews_by_status(self, workflow, sample_assessment_result):
        """Test getting reviews by status."""
        workflow.register_reviewer("reviewer-a5", AuthorityLevel.A5)

        workflow.trigger_review(sample_assessment_result, "Test")

        pending = workflow.get_reviews_by_status(ReviewStatus.ASSIGNED)
        assert len(pending) == 1

        completed = workflow.get_reviews_by_status(ReviewStatus.APPROVED)
        assert len(completed) == 0

    def test_get_pending_reviews(self, workflow, sample_assessment_result):
        """Test getting pending reviews."""
        workflow.register_reviewer("reviewer-a5", AuthorityLevel.A5)

        workflow.trigger_review(sample_assessment_result, "Test")

        pending = workflow.get_pending_reviews()

        assert len(pending) == 1
        assert pending[0].status in (
            ReviewStatus.PENDING,
            ReviewStatus.ASSIGNED,
            ReviewStatus.IN_REVIEW,
        )

    def test_get_statistics(self, workflow, sample_assessment_result):
        """Test workflow statistics."""
        workflow.register_reviewer("reviewer-a5", AuthorityLevel.A5)
        workflow.register_reviewer("reviewer-a6", AuthorityLevel.A6)

        workflow.trigger_review(sample_assessment_result, "Test")

        stats = workflow.get_statistics()

        assert stats["total_reviews"] == 1
        assert "by_status" in stats
        assert "by_priority" in stats
        assert stats["reviewer_pool"]["A5"] == 1
        assert stats["reviewer_pool"]["A6"] == 1
        assert stats["reviewer_pool"]["A7"] == 0


class TestReviewRecord:
    """Tests for ReviewRecord dataclass."""

    def test_defaults(self):
        """Test default values."""
        record = ReviewRecord(
            review_id="REV-TEST",
            assessment_id="ASM-TEST",
            status=ReviewStatus.PENDING,
            priority=ReviewPriority.NORMAL,
            trigger_reason="Test",
            required_authority=AuthorityLevel.A5,
        )

        assert record.assignments == []
        assert record.comments == []
        assert record.final_decision is None
        assert record.decision_rationale == ""
        assert record.conditions == []
        assert record.metadata == {}


class TestEnums:
    """Tests for enums."""

    def test_review_status(self):
        assert ReviewStatus.PENDING.value == "PENDING"
        assert ReviewStatus.ASSIGNED.value == "ASSIGNED"
        assert ReviewStatus.IN_REVIEW.value == "IN_REVIEW"
        assert ReviewStatus.APPROVED.value == "APPROVED"
        assert ReviewStatus.REJECTED.value == "REJECTED"
        assert ReviewStatus.CONDITIONAL.value == "CONDITIONAL"
        assert ReviewStatus.ESCALATED.value == "ESCALATED"
        assert ReviewStatus.EXPIRED.value == "EXPIRED"

    def test_review_decision(self):
        assert ReviewDecision.APPROVE.value == "APPROVE"
        assert ReviewDecision.REJECT.value == "REJECT"
        assert ReviewDecision.CONDITIONAL_PASS.value == "CONDITIONAL_PASS"
        assert ReviewDecision.ESCALATE.value == "ESCALATE"
        assert ReviewDecision.REQUEST_INFO.value == "REQUEST_INFO"

    def test_review_priority(self):
        assert ReviewPriority.LOW.value == "LOW"
        assert ReviewPriority.NORMAL.value == "NORMAL"
        assert ReviewPriority.HIGH.value == "HIGH"
        assert ReviewPriority.CRITICAL.value == "CRITICAL"
        assert ReviewPriority.CONSTITUTIONAL.value == "CONSTITUTIONAL"
