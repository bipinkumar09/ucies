"""Reviewer Workflow - handles A5+ authority review process for assessments."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from ucies.models import AuthorityLevel
from ucies.assessment.orchestrator import AssessmentResult
from ucies.assessment.report import AssessmentReport


class ReviewStatus(StrEnum):
    """Review workflow status."""
    PENDING = "PENDING"
    ASSIGNED = "ASSIGNED"
    IN_REVIEW = "IN_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    CONDITIONAL = "CONDITIONAL"
    ESCALATED = "ESCALATED"
    EXPIRED = "EXPIRED"


class ReviewDecision(StrEnum):
    """Review decision outcome."""
    APPROVE = "APPROVE"
    REJECT = "REJECT"
    CONDITIONAL_PASS = "CONDITIONAL_PASS"
    ESCALATE = "ESCALATE"
    REQUEST_INFO = "REQUEST_INFO"


class ReviewPriority(StrEnum):
    """Review priority level."""
    LOW = "LOW"
    NORMAL = "NORMAL"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"
    CONSTITUTIONAL = "CONSTITUTIONAL"  # LAW-030 triggered


@dataclass
class ReviewAssignment:
    """Reviewer assignment details."""
    reviewer_id: str
    reviewer_authority: AuthorityLevel
    assigned_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    due_at: datetime | None = None
    acknowledged_at: datetime | None = None


@dataclass
class ReviewComment:
    """Reviewer comment."""
    comment_id: str
    reviewer_id: str
    reviewer_authority: AuthorityLevel
    content: str
    decision: ReviewDecision | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass
class ReviewRecord:
    """Complete review record for an assessment."""
    review_id: str
    assessment_id: str
    status: ReviewStatus
    priority: ReviewPriority
    trigger_reason: str
    required_authority: AuthorityLevel
    assignments: list[ReviewAssignment] = field(default_factory=list)
    comments: list[ReviewComment] = field(default_factory=list)
    final_decision: ReviewDecision | None = None
    decision_rationale: str = ""
    conditions: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class ReviewerWorkflow:
    """Manages A5+ authority review workflow for assessments.

    Responsibilities:
    - Trigger reviews when constitutional halt or critical failures occur
    - Assign reviewers based on authority levels (A5+)
    - Track review progress and deadlines
    - Record decisions and rationale
    - Handle conditional passes with remediation requirements
    - Escalate when reviewers don't respond
    - Maintain audit trail of all review activities
    """

    # Authority level requirements for review
    MIN_REVIEW_AUTHORITY = AuthorityLevel.A5
    ESCALATION_AUTHORITY = AuthorityLevel.A6
    FINAL_AUTHORITY = AuthorityLevel.A7

    # Review timeouts (in hours)
    REVIEW_TIMEOUTS = {
        ReviewPriority.CONSTITUTIONAL: 4,   # 4 hours for constitutional halt
        ReviewPriority.CRITICAL: 24,         # 24 hours
        ReviewPriority.HIGH: 72,             # 3 days
        ReviewPriority.NORMAL: 168,          # 7 days
        ReviewPriority.LOW: 336,             # 14 days
    }

    def __init__(self):
        self._reviews: dict[str, ReviewRecord] = {}
        self._reviewer_pool: dict[AuthorityLevel, list[str]] = {
            AuthorityLevel.A5: [],
            AuthorityLevel.A6: [],
            AuthorityLevel.A7: [],
        }

    def register_reviewer(
        self,
        reviewer_id: str,
        authority: AuthorityLevel,
    ) -> None:
        """Register a reviewer in the pool."""
        if authority in self._reviewer_pool:
            if reviewer_id not in self._reviewer_pool[authority]:
                self._reviewer_pool[authority].append(reviewer_id)

    def unregister_reviewer(self, reviewer_id: str) -> None:
        """Remove reviewer from pool."""
        for pool in self._reviewer_pool.values():
            if reviewer_id in pool:
                pool.remove(reviewer_id)

    def trigger_review(
        self,
        assessment_result: AssessmentResult,
        trigger_reason: str,
        priority: ReviewPriority = ReviewPriority.NORMAL,
        required_authority: AuthorityLevel = AuthorityLevel.A5,
    ) -> ReviewRecord:
        """Trigger a review for an assessment result."""
        review_id = f"REV-{uuid4().hex[:8]}"

        # Determine priority from assessment
        if assessment_result.constitutional_halt_triggered:
            priority = ReviewPriority.CONSTITUTIONAL
        elif not assessment_result.overall_passed:
            critical_failures = sum(
                1 for r in assessment_result.gate_results.values()
                if not r.passed and hasattr(r, 'details') and r.details.get('critical', False)
            )
            if critical_failures > 0:
                priority = ReviewPriority.CRITICAL
            else:
                priority = ReviewPriority.HIGH

        record = ReviewRecord(
            review_id=review_id,
            assessment_id=assessment_result.assessment_id,
            status=ReviewStatus.PENDING,
            priority=priority,
            trigger_reason=trigger_reason,
            required_authority=required_authority,
            metadata={
                "assessment_type": assessment_result.assessment_type.value,
                "overall_passed": assessment_result.overall_passed,
                "constitutional_halt": assessment_result.constitutional_halt_triggered,
            },
        )

        # Assign reviewers
        self._assign_reviewers(record)

        self._reviews[review_id] = record
        return record

    def _assign_reviewers(self, record: ReviewRecord) -> None:
        """Assign reviewers based on authority requirements."""
        # Find eligible reviewers
        eligible = []
        for authority in [AuthorityLevel.A5, AuthorityLevel.A6, AuthorityLevel.A7]:
            if authority >= record.required_authority:
                eligible.extend(self._reviewer_pool.get(authority, []))

        if not eligible:
            # No reviewers available - escalate
            record.status = ReviewStatus.ESCALATED
            return

        # Assign primary reviewer (highest authority available)
        primary_authority = max(
            (a for a in [AuthorityLevel.A7, AuthorityLevel.A6, AuthorityLevel.A5]
             if a >= record.required_authority and self._reviewer_pool.get(a)),
            default=record.required_authority,
        )

        primary_pool = self._reviewer_pool.get(primary_authority, [])
        if primary_pool:
            reviewer_id = primary_pool[0]  # Round-robin would be better
            assignment = ReviewAssignment(
                reviewer_id=reviewer_id,
                reviewer_authority=primary_authority,
                due_at=self._calculate_due_date(record.priority),
            )
            record.assignments.append(assignment)
            record.status = ReviewStatus.ASSIGNED

    def _calculate_due_date(self, priority: ReviewPriority) -> datetime:
        """Calculate review due date based on priority."""
        from datetime import timedelta
        hours = self.REVIEW_TIMEOUTS.get(priority, 168)
        return datetime.now(UTC) + timedelta(hours=hours)

    def acknowledge_review(
        self,
        review_id: str,
        reviewer_id: str,
    ) -> tuple[bool, str]:
        """Reviewer acknowledges assignment."""
        record = self._reviews.get(review_id)
        if not record:
            return False, "Review not found"

        assignment = next(
            (a for a in record.assignments if a.reviewer_id == reviewer_id),
            None
        )
        if not assignment:
            return False, "Reviewer not assigned to this review"

        if assignment.acknowledged_at:
            return False, "Already acknowledged"

        assignment.acknowledged_at = datetime.now(UTC)
        record.status = ReviewStatus.IN_REVIEW
        record.updated_at = datetime.now(UTC)
        return True, "Acknowledged"

    def submit_decision(
        self,
        review_id: str,
        reviewer_id: str,
        decision: ReviewDecision,
        rationale: str,
        conditions: list[str] | None = None,
    ) -> tuple[bool, str]:
        """Submit review decision."""
        record = self._reviews.get(review_id)
        if not record:
            return False, "Review not found"

        assignment = next(
            (a for a in record.assignments if a.reviewer_id == reviewer_id),
            None
        )
        if not assignment:
            return False, "Reviewer not assigned to this review"

        # Verify authority
        if assignment.reviewer_authority < record.required_authority:
            return False, f"Insufficient authority: {assignment.reviewer_authority} < {record.required_authority}"

        # Record decision
        comment = ReviewComment(
            comment_id=f"CMT-{uuid4().hex[:8]}",
            reviewer_id=reviewer_id,
            reviewer_authority=assignment.reviewer_authority,
            content=rationale,
            decision=decision,
        )
        record.comments.append(comment)

        # Apply decision
        if decision == ReviewDecision.APPROVE:
            record.status = ReviewStatus.APPROVED
            record.final_decision = ReviewDecision.APPROVE
            record.decision_rationale = rationale
        elif decision == ReviewDecision.REJECT:
            record.status = ReviewStatus.REJECTED
            record.final_decision = ReviewDecision.REJECT
            record.decision_rationale = rationale
        elif decision == ReviewDecision.CONDITIONAL_PASS:
            record.status = ReviewStatus.CONDITIONAL
            record.final_decision = ReviewDecision.CONDITIONAL_PASS
            record.decision_rationale = rationale
            record.conditions = conditions or []
        elif decision == ReviewDecision.ESCALATE:
            record.status = ReviewStatus.ESCALATED
            # Re-assign to higher authority
            self._escalate_review(record)
        elif decision == ReviewDecision.REQUEST_INFO:
            # Keep in review, request more info
            record.status = ReviewStatus.IN_REVIEW

        record.updated_at = datetime.now(UTC)
        if record.status in (ReviewStatus.APPROVED, ReviewStatus.REJECTED, ReviewStatus.CONDITIONAL):
            record.completed_at = datetime.now(UTC)

        return True, f"Decision recorded: {decision.value}"

    def _escalate_review(self, record: ReviewRecord) -> None:
        """Escalate review to higher authority."""
        current_max = max(
            (a.reviewer_authority for a in record.assignments),
            default=AuthorityLevel.A5
        )

        next_authority = AuthorityLevel.A7
        if current_max == AuthorityLevel.A5:
            next_authority = AuthorityLevel.A6
        elif current_max == AuthorityLevel.A6:
            next_authority = AuthorityLevel.A7

        pool = self._reviewer_pool.get(next_authority, [])
        if pool:
            reviewer_id = pool[0]
            assignment = ReviewAssignment(
                reviewer_id=reviewer_id,
                reviewer_authority=next_authority,
                due_at=self._calculate_due_date(record.priority),
            )
            record.assignments.append(assignment)
            record.status = ReviewStatus.ASSIGNED
        else:
            record.status = ReviewStatus.ESCALATED

    def add_comment(
        self,
        review_id: str,
        reviewer_id: str,
        content: str,
        decision: ReviewDecision | None = None,
    ) -> tuple[bool, str]:
        """Add comment to review without final decision."""
        record = self._reviews.get(review_id)
        if not record:
            return False, "Review not found"

        assignment = next(
            (a for a in record.assignments if a.reviewer_id == reviewer_id),
            None
        )
        if not assignment:
            return False, "Reviewer not assigned"

        comment = ReviewComment(
            comment_id=f"CMT-{uuid4().hex[:8]}",
            reviewer_id=reviewer_id,
            reviewer_authority=assignment.reviewer_authority,
            content=content,
            decision=decision,
        )
        record.comments.append(comment)
        record.updated_at = datetime.now(UTC)

        return True, "Comment added"

    def check_timeouts(self) -> list[str]:
        """Check for timed-out reviews and escalate."""
        now = datetime.now(UTC)
        escalated = []

        for record in self._reviews.values():
            if record.status in (ReviewStatus.ASSIGNED, ReviewStatus.IN_REVIEW):
                for assignment in record.assignments:
                    if assignment.due_at and assignment.due_at < now:
                        if assignment.acknowledged_at:
                            # In review but overdue
                            record.status = ReviewStatus.ESCALATED
                            self._escalate_review(record)
                        else:
                            # Never acknowledged - reassign
                            record.status = ReviewStatus.ESCALATED
                            self._assign_reviewers(record)
                        escalated.append(record.review_id)
                        break

        return escalated

    def get_review(self, review_id: str) -> ReviewRecord | None:
        """Get review by ID."""
        return self._reviews.get(review_id)

    def get_reviews_by_assessment(self, assessment_id: str) -> list[ReviewRecord]:
        """Get all reviews for an assessment."""
        return [r for r in self._reviews.values() if r.assessment_id == assessment_id]

    def get_reviews_by_reviewer(self, reviewer_id: str) -> list[ReviewRecord]:
        """Get all reviews assigned to a reviewer."""
        return [
            r for r in self._reviews.values()
            if any(a.reviewer_id == reviewer_id for a in r.assignments)
        ]

    def get_reviews_by_status(self, status: ReviewStatus) -> list[ReviewRecord]:
        """Get all reviews with a specific status."""
        return [r for r in self._reviews.values() if r.status == status]

    def get_pending_reviews(self) -> list[ReviewRecord]:
        """Get all pending reviews."""
        return [
            r for r in self._reviews.values()
            if r.status in (ReviewStatus.PENDING, ReviewStatus.ASSIGNED, ReviewStatus.IN_REVIEW)
        ]

    def get_statistics(self) -> dict[str, Any]:
        """Get workflow statistics."""
        total = len(self._reviews)
        by_status = {}
        for status in ReviewStatus:
            by_status[status.value] = sum(1 for r in self._reviews.values() if r.status == status)

        by_priority = {}
        for priority in ReviewPriority:
            by_priority[priority.value] = sum(1 for r in self._reviews.values() if r.priority == priority)

        return {
            "total_reviews": total,
            "by_status": by_status,
            "by_priority": by_priority,
            "reviewer_pool": {
                auth.value: len(pool) for auth, pool in self._reviewer_pool.items()
            },
        }