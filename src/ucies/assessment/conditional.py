"""Conditional Pass Handler - manages conditional pass decisions with remediation tracking."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from ucies.caca_gates import GateEnforcementResult
from ucies.models import AuthorityLevel


class ConditionalStatus(StrEnum):
    """Conditional pass status."""

    ACTIVE = "ACTIVE"
    IN_PROGRESS = "IN_PROGRESS"
    SATISFIED = "SATISFIED"
    FAILED = "FAILED"
    EXPIRED = "EXPIRED"
    WAIVED = "WAIVED"


class ConditionType(StrEnum):
    """Type of remediation condition."""

    EVIDENCE_REQUIRED = "EVIDENCE_REQUIRED"
    GATE_RE_EVALUATION = "GATE_RE_EVALUATION"
    CROSS_DOMAIN_VALIDATION = "CROSS_DOMAIN_VALIDATION"
    DOCUMENTATION_UPDATE = "DOCUMENTATION_UPDATE"
    PROCESS_CHANGE = "PROCESS_CHANGE"
    AUTHORITY_APPROVAL = "AUTHORITY_APPROVAL"
    CUSTOM = "CUSTOM"


@dataclass
class RemediationCondition:
    """Single remediation condition."""

    condition_id: str
    condition_type: ConditionType
    description: str
    gate_id: str | None = None
    law_refs: list[str] = field(default_factory=list)
    required_evidence: list[str] = field(default_factory=list)  # Evidence IDs needed
    success_criteria: str = ""
    status: ConditionalStatus = ConditionalStatus.ACTIVE
    assigned_to: str | None = None
    due_at: datetime | None = None
    satisfied_at: datetime | None = None
    satisfaction_evidence: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ConditionalPass:
    """Conditional pass record linking review decision to remediation."""

    pass_id: str
    assessment_id: str
    review_id: str
    reviewer_id: str
    reviewer_authority: AuthorityLevel
    status: ConditionalStatus
    conditions: list[RemediationCondition] = field(default_factory=list)
    original_failures: list[str] = field(default_factory=list)  # Gate IDs that failed
    rationale: str = ""
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None
    expires_at: datetime | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "pass_id": self.pass_id,
            "assessment_id": self.assessment_id,
            "review_id": self.review_id,
            "reviewer_id": self.reviewer_id,
            "reviewer_authority": self.reviewer_authority.value,
            "status": self.status.value,
            "conditions": [
                {
                    "condition_id": c.condition_id,
                    "condition_type": c.condition_type.value,
                    "description": c.description,
                    "gate_id": c.gate_id,
                    "law_refs": c.law_refs,
                    "required_evidence": c.required_evidence,
                    "success_criteria": c.success_criteria,
                    "status": c.status.value,
                    "assigned_to": c.assigned_to,
                    "due_at": c.due_at.isoformat() if c.due_at else None,
                    "satisfied_at": c.satisfied_at.isoformat() if c.satisfied_at else None,
                    "satisfaction_evidence": c.satisfaction_evidence,
                }
                for c in self.conditions
            ],
            "original_failures": self.original_failures,
            "rationale": self.rationale,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
        }


class ConditionalPassHandler:
    """Manages conditional passes from reviewer decisions.

    Responsibilities:
    - Create conditional pass records from CONDITIONAL_PASS decisions
    - Track remediation condition progress
    - Validate condition satisfaction with evidence
    - Handle expiration and escalation
    - Coordinate with remediation engine
    - Maintain audit trail
    """

    DEFAULT_EXPIRY_DAYS = 30
    CRITICAL_EXPIRY_DAYS = 7

    def __init__(self):
        self._conditional_passes: dict[str, ConditionalPass] = {}

    def create_from_review(
        self,
        review_id: str,
        assessment_id: str,
        reviewer_id: str,
        reviewer_authority: AuthorityLevel,
        rationale: str,
        conditions: list[dict[str, Any]],
        original_failures: list[str],
        priority: str = "NORMAL",
    ) -> ConditionalPass:
        """Create conditional pass from review decision."""
        pass_id = f"CP-{uuid4().hex[:8]}"

        # Determine expiry based on priority
        from datetime import timedelta

        if priority in {"CONSTITUTIONAL", "CRITICAL"}:
            expires_at = datetime.now(UTC) + timedelta(days=self.CRITICAL_EXPIRY_DAYS)
        else:
            expires_at = datetime.now(UTC) + timedelta(days=self.DEFAULT_EXPIRY_DAYS)

        # Build remediation conditions
        remediation_conditions = []
        for i, cond in enumerate(conditions):
            condition_id = f"{pass_id}-C{i + 1:02d}"
            remediation_conditions.append(
                RemediationCondition(
                    condition_id=condition_id,
                    condition_type=ConditionType(cond.get("type", "CUSTOM")),
                    description=cond.get("description", ""),
                    gate_id=cond.get("gate_id"),
                    law_refs=cond.get("law_refs", []),
                    required_evidence=cond.get("required_evidence", []),
                    success_criteria=cond.get("success_criteria", ""),
                    assigned_to=cond.get("assigned_to"),
                    due_at=datetime.fromisoformat(cond["due_at"])
                    if cond.get("due_at")
                    else expires_at,
                )
            )

        conditional_pass = ConditionalPass(
            pass_id=pass_id,
            assessment_id=assessment_id,
            review_id=review_id,
            reviewer_id=reviewer_id,
            reviewer_authority=reviewer_authority,
            status=ConditionalStatus.ACTIVE,
            conditions=remediation_conditions,
            original_failures=original_failures,
            rationale=rationale,
            expires_at=expires_at,
        )

        self._conditional_passes[pass_id] = conditional_pass
        return conditional_pass

    def update_condition_status(
        self,
        pass_id: str,
        condition_id: str,
        status: ConditionalStatus,
        satisfaction_evidence: list[str] | None = None,
        updated_by: str = "",
    ) -> tuple[bool, str]:
        """Update status of a remediation condition."""
        cp = self._conditional_passes.get(pass_id)
        if not cp:
            return False, "Conditional pass not found"

        condition = next((c for c in cp.conditions if c.condition_id == condition_id), None)
        if not condition:
            return False, "Condition not found"

        condition.status = status
        if satisfaction_evidence:
            condition.satisfaction_evidence = satisfaction_evidence

        if status == ConditionalStatus.SATISFIED:
            condition.satisfied_at = datetime.now(UTC)

        # Update overall status
        self._recalculate_status(cp)
        cp.updated_at = datetime.now(UTC)

        return True, f"Condition {condition_id} updated to {status.value}"

    def submit_evidence(
        self,
        pass_id: str,
        condition_id: str,
        evidence_ids: list[str],
        submitted_by: str,
    ) -> tuple[bool, str]:
        """Submit evidence for condition satisfaction."""
        cp = self._conditional_passes.get(pass_id)
        if not cp:
            return False, "Conditional pass not found"

        condition = next((c for c in cp.conditions if c.condition_id == condition_id), None)
        if not condition:
            return False, "Condition not found"

        # Verify evidence IDs match required
        missing = set(condition.required_evidence) - set(evidence_ids)
        if missing:
            return False, f"Missing required evidence: {missing}"

        condition.satisfaction_evidence = evidence_ids
        condition.status = ConditionalStatus.IN_PROGRESS
        cp.updated_at = datetime.now(UTC)

        # Check if all conditions now have evidence
        all_have_evidence = all(
            c.satisfaction_evidence
            for c in cp.conditions
            if c.status != ConditionalStatus.SATISFIED
        )

        if all_have_evidence:
            # Trigger re-evaluation
            self._recalculate_status(cp)

        return True, f"Evidence submitted for {condition_id}"

    def evaluate_satisfaction(
        self,
        pass_id: str,
        gate_results: dict[str, GateEnforcementResult],
    ) -> tuple[bool, str]:
        """Evaluate if conditions are satisfied based on new gate results."""
        cp = self._conditional_passes.get(pass_id)
        if not cp:
            return False, "Conditional pass not found"

        all_satisfied = True
        for condition in cp.conditions:
            if condition.status in (ConditionalStatus.SATISFIED, ConditionalStatus.WAIVED):
                continue

            if condition.gate_id and condition.gate_id in gate_results:
                result = gate_results[condition.gate_id]
                if result.passed:
                    condition.status = ConditionalStatus.SATISFIED
                    condition.satisfied_at = datetime.now(UTC)
                else:
                    all_satisfied = False
            elif condition.required_evidence:
                # Check if evidence was submitted
                if condition.satisfaction_evidence:
                    # Evidence submitted - would need actual verification
                    condition.status = ConditionalStatus.IN_PROGRESS
                else:
                    all_satisfied = False
            else:
                all_satisfied = False

        self._recalculate_status(cp)
        cp.updated_at = datetime.now(UTC)

        return cp.status == ConditionalStatus.SATISFIED, f"Status: {cp.status.value}"

    def waive_condition(
        self,
        pass_id: str,
        condition_id: str,
        waived_by: str,
        rationale: str,
    ) -> tuple[bool, str]:
        """Waive a condition (requires A6+ authority)."""
        cp = self._conditional_passes.get(pass_id)
        if not cp:
            return False, "Conditional pass not found"

        # Verify authority (A6+ for waivers)
        if cp.reviewer_authority < AuthorityLevel.A6:
            return False, "Insufficient authority to waive conditions (requires A6+)"

        condition = next((c for c in cp.conditions if c.condition_id == condition_id), None)
        if not condition:
            return False, "Condition not found"

        condition.status = ConditionalStatus.WAIVED
        condition.satisfied_at = datetime.now(UTC)
        condition.metadata["waived_by"] = waived_by
        condition.metadata["waiver_rationale"] = rationale

        self._recalculate_status(cp)
        cp.updated_at = datetime.now(UTC)

        return True, f"Condition {condition_id} waived"

    def check_expirations(self) -> list[str]:
        """Check for expired conditional passes."""
        now = datetime.now(UTC)
        expired = []

        for cp in self._conditional_passes.values():
            if cp.status in (ConditionalStatus.ACTIVE, ConditionalStatus.IN_PROGRESS):
                if cp.expires_at and cp.expires_at < now:
                    cp.status = ConditionalStatus.EXPIRED
                    cp.updated_at = now
                    expired.append(cp.pass_id)

                # Also check individual condition due dates
                for condition in cp.conditions:
                    if condition.status in (
                        ConditionalStatus.ACTIVE,
                        ConditionalStatus.IN_PROGRESS,
                    ):
                        if condition.due_at and condition.due_at < now:
                            condition.status = ConditionalStatus.EXPIRED
                            cp.updated_at = now

        return expired

    def _recalculate_status(self, cp: ConditionalPass) -> None:
        """Recalculate overall conditional pass status."""
        if cp.status in (
            ConditionalStatus.SATISFIED,
            ConditionalStatus.FAILED,
            ConditionalStatus.EXPIRED,
            ConditionalStatus.WAIVED,
        ):
            return  # Terminal states

        active_conditions = [
            c
            for c in cp.conditions
            if c.status
            not in (
                ConditionalStatus.SATISFIED,
                ConditionalStatus.WAIVED,
                ConditionalStatus.EXPIRED,
                ConditionalStatus.FAILED,
            )
        ]

        if not active_conditions:
            # All conditions satisfied or waived
            cp.status = ConditionalStatus.SATISFIED
            cp.completed_at = datetime.now(UTC)
        elif any(c.status == ConditionalStatus.EXPIRED for c in cp.conditions):
            cp.status = ConditionalStatus.EXPIRED
        elif any(c.status == ConditionalStatus.FAILED for c in cp.conditions):
            cp.status = ConditionalStatus.FAILED
        elif any(c.status == ConditionalStatus.IN_PROGRESS for c in cp.conditions):
            cp.status = ConditionalStatus.IN_PROGRESS
        else:
            cp.status = ConditionalStatus.ACTIVE

    def get_conditional_pass(self, pass_id: str) -> ConditionalPass | None:
        """Get conditional pass by ID."""
        return self._conditional_passes.get(pass_id)

    def get_by_assessment(self, assessment_id: str) -> list[ConditionalPass]:
        """Get all conditional passes for an assessment."""
        return [cp for cp in self._conditional_passes.values() if cp.assessment_id == assessment_id]

    def get_by_review(self, review_id: str) -> list[ConditionalPass]:
        """Get all conditional passes for a review."""
        return [cp for cp in self._conditional_passes.values() if cp.review_id == review_id]

    def get_by_status(self, status: ConditionalStatus) -> list[ConditionalPass]:
        """Get all conditional passes with a specific status."""
        return [cp for cp in self._conditional_passes.values() if cp.status == status]

    def get_active_conditions(self) -> list[tuple[str, RemediationCondition]]:
        """Get all active conditions across all passes."""
        active = []
        for cp in self._conditional_passes.values():
            for condition in cp.conditions:
                if condition.status in (ConditionalStatus.ACTIVE, ConditionalStatus.IN_PROGRESS):
                    active.append((cp.pass_id, condition))
        return active

    def get_statistics(self) -> dict[str, Any]:
        """Get conditional pass statistics."""
        total = len(self._conditional_passes)
        by_status = {}
        for status in ConditionalStatus:
            by_status[status.value] = sum(
                1 for cp in self._conditional_passes.values() if cp.status == status
            )

        total_conditions = sum(len(cp.conditions) for cp in self._conditional_passes.values())
        satisfied_conditions = sum(
            1
            for cp in self._conditional_passes.values()
            for c in cp.conditions
            if c.status == ConditionalStatus.SATISFIED
        )

        return {
            "total_passes": total,
            "by_status": by_status,
            "total_conditions": total_conditions,
            "satisfied_conditions": satisfied_conditions,
            "completion_rate": satisfied_conditions / total_conditions
            if total_conditions > 0
            else 0,
        }
