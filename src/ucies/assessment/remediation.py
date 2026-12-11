"""Remediation Engine - generates and tracks remediation plans for failed gates."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any
from uuid import uuid4

from ucies.assessment.conditional import ConditionalPass, ConditionType
from ucies.assessment.engine import GateEvaluationDetail
from ucies.caca_gates import GateEnforcementResult
from ucies.models import AuthorityLevel


class RemediationStatus(StrEnum):
    """Remediation plan status."""

    DRAFT = "DRAFT"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    APPROVED = "APPROVED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class RemediationActionType(StrEnum):
    """Type of remediation action."""

    ADD_EVIDENCE = "ADD_EVIDENCE"
    CORRECT_EVIDENCE = "CORRECT_EVIDENCE"
    UPDATE_METADATA = "UPDATE_METADATA"
    REVISE_CLAIM = "REVISE_CLAIM"
    RE_EVALUATE_GATE = "RE_EVALUATE_GATE"
    CROSS_DOMAIN_ALIGN = "CROSS_DOMAIN_ALIGN"
    PROCESS_IMPROVEMENT = "PROCESS_IMPROVEMENT"
    DOCUMENTATION = "DOCUMENTATION"
    TRAINING = "TRAINING"
    TOOL_FIX = "TOOL_FIX"
    POLICY_UPDATE = "POLICY_UPDATE"
    CUSTOM = "CUSTOM"


class RemediationPriority(StrEnum):
    """Remediation priority."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"
    CONSTITUTIONAL = "CONSTITUTIONAL"


@dataclass
class RemediationAction:
    """Single remediation action."""

    action_id: str
    action_type: RemediationActionType
    description: str
    gate_id: str
    law_refs: list[str] = field(default_factory=list)
    assigned_to: str | None = None
    due_at: datetime | None = None
    status: RemediationStatus = RemediationStatus.DRAFT
    dependencies: list[str] = field(default_factory=list)  # Other action IDs
    evidence_required: list[str] = field(default_factory=list)
    verification_method: str = ""
    completed_at: datetime | None = None
    completion_evidence: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class RemediationPlan:
    """Complete remediation plan for failed gates."""

    plan_id: str
    assessment_id: str
    conditional_pass_id: str | None = None
    status: RemediationStatus = RemediationStatus.DRAFT
    priority: RemediationPriority = RemediationPriority.MEDIUM
    actions: list[RemediationAction] = field(default_factory=list)
    created_by: str = ""
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    approved_by: str | None = None
    approved_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    target_completion: datetime | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "plan_id": self.plan_id,
            "assessment_id": self.assessment_id,
            "conditional_pass_id": self.conditional_pass_id,
            "status": self.status.value,
            "priority": self.priority.value,
            "actions": [
                {
                    "action_id": a.action_id,
                    "action_type": a.action_type.value,
                    "description": a.description,
                    "gate_id": a.gate_id,
                    "law_refs": a.law_refs,
                    "assigned_to": a.assigned_to,
                    "due_at": a.due_at.isoformat() if a.due_at else None,
                    "status": a.status.value,
                    "dependencies": a.dependencies,
                    "evidence_required": a.evidence_required,
                    "verification_method": a.verification_method,
                    "completed_at": a.completed_at.isoformat() if a.completed_at else None,
                    "completion_evidence": a.completion_evidence,
                }
                for a in self.actions
            ],
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat(),
            "approved_by": self.approved_by,
            "approved_at": self.approved_at.isoformat() if self.approved_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "target_completion": self.target_completion.isoformat()
            if self.target_completion
            else None,
        }


class RemediationEngine:
    """Generates and manages remediation plans for failed CACA gates.

    Responsibilities:
    - Generate remediation plans from failed gate evaluations
    - Create actionable remediation steps per gate/law
    - Track remediation progress and dependencies
    - Coordinate with conditional pass system
    - Verify remediation completion
    - Generate remediation reports
    """

    # Gate-specific remediation templates
    GATE_REMEDIATION_TEMPLATES = {
        "G1": {  # Provenance Chain - LAW-001, LAW-002, LAW-003
            "actions": [
                {
                    "type": RemediationActionType.ADD_EVIDENCE,
                    "description": "Add missing provenance chain evidence for item",
                    "verification": "Verify complete provenance chain exists in MEM-E",
                },
                {
                    "type": RemediationActionType.CORRECT_EVIDENCE,
                    "description": "Correct invalid supersession links in evidence records",
                    "verification": "All supersession_links reference valid evidence IDs",
                },
            ]
        },
        "G2": {  # Cross-Domain Consistency - LAW-004, LAW-005
            "actions": [
                {
                    "type": RemediationActionType.CROSS_DOMAIN_ALIGN,
                    "description": "Align cross-domain references with valid domain transitions",
                    "verification": "All cross-domain references pass G2 validation",
                },
                {
                    "type": RemediationActionType.UPDATE_METADATA,
                    "description": "Update domain/scope metadata to valid values",
                    "verification": "Domain and scope fields valid per registry",
                },
            ]
        },
        "G3": {  # Reproducibility - LAW-006, LAW-007
            "actions": [
                {
                    "type": RemediationActionType.ADD_EVIDENCE,
                    "description": "Provide reproduction artifacts (scripts, data, environment)",
                    "verification": "Independent reproduction successful",
                },
                {
                    "type": RemediationActionType.DOCUMENTATION,
                    "description": "Document reproduction procedure and requirements",
                    "verification": "Reproduction documentation complete and accessible",
                },
            ]
        },
        "G4": {  # Falsifiability - LAW-008, LAW-009
            "actions": [
                {
                    "type": RemediationActionType.REVISE_CLAIM,
                    "description": "Revise claim to include falsifiable criteria",
                    "verification": "Claim has explicit falsification conditions",
                },
                {
                    "type": RemediationActionType.ADD_EVIDENCE,
                    "description": "Add evidence of falsification testing",
                    "verification": "Falsification test results recorded",
                },
            ]
        },
        "G5": {  # Epistemic Integrity - LAW-010, LAW-011
            "actions": [
                {
                    "type": RemediationActionType.CORRECT_EVIDENCE,
                    "description": "Correct epistemic status to valid value from registry",
                    "verification": "Epistemic status in VALID_EPISTEMIC_STATUSES",
                },
                {
                    "type": RemediationActionType.UPDATE_METADATA,
                    "description": "Ensure confidence scores align with epistemic status",
                    "verification": "Confidence-epistemic status mapping valid",
                },
            ]
        },
        "G6": {  # Minimum Evidence Threshold - LAW-012, LAW-013
            "actions": [
                {
                    "type": RemediationActionType.ADD_EVIDENCE,
                    "description": "Add required minimum evidence items for claim",
                    "verification": "Evidence count meets threshold for claim type",
                },
            ]
        },
        "G7": {  # Audit Trail Completeness - LAW-014, LAW-015
            "actions": [
                {
                    "type": RemediationActionType.ADD_EVIDENCE,
                    "description": "Complete audit trail entries for all operations",
                    "verification": "Audit log shows complete operation history",
                },
                {
                    "type": RemediationActionType.TOOL_FIX,
                    "description": "Fix audit logging in interface layer",
                    "verification": "All interface operations generate audit entries",
                },
            ]
        },
        "G8": {  # Cross-Domain Coherence - LAW-016, LAW-017
            "actions": [
                {
                    "type": RemediationActionType.CROSS_DOMAIN_ALIGN,
                    "description": "Resolve cross-domain coherence violations",
                    "verification": "Cross-domain validation passes for all domains",
                },
            ]
        },
        "G9": {  # Context Preservation - LAW-018, LAW-019
            "actions": [
                {
                    "type": RemediationActionType.UPDATE_METADATA,
                    "description": "Preserve original context in derived items",
                    "verification": "Context fields maintained through transformations",
                },
            ]
        },
        "G10": {  # Domain/Scope Enforcement - LAW-020, LAW-021
            "actions": [
                {
                    "type": RemediationActionType.UPDATE_METADATA,
                    "description": "Add required domain and scope to all items",
                    "verification": "All items have valid domain and scope",
                },
            ]
        },
        "G11": {  # Knowledge State Integrity - LAW-022, LAW-023
            "actions": [
                {
                    "type": RemediationActionType.REVISE_CLAIM,
                    "description": "Correct invalid knowledge state transitions",
                    "verification": "All state transitions follow valid paths",
                },
            ]
        },
        "G12": {  # Uncertainty Quantification - LAW-024, LAW-025
            "actions": [
                {
                    "type": RemediationActionType.ADD_EVIDENCE,
                    "description": "Add uncertainty quantification to claims",
                    "verification": "All claims have uncertainty bounds",
                },
            ]
        },
        "G13": {  # Temporal Consistency - LAW-026, LAW-027
            "actions": [
                {
                    "type": RemediationActionType.CORRECT_EVIDENCE,
                    "description": "Resolve temporal inconsistencies in evidence chain",
                    "verification": "Timestamps follow causal ordering",
                },
            ]
        },
        "G14": {  # Evidence Sufficiency - LAW-028, LAW-029
            "actions": [
                {
                    "type": RemediationActionType.ADD_EVIDENCE,
                    "description": "Add sufficient evidence for claim strength",
                    "verification": "Evidence meets sufficiency criteria for claim",
                },
            ]
        },
        "G15": {  # Governance Compliance - LAW-030, LAW-031
            "actions": [
                {
                    "type": RemediationActionType.PROCESS_IMPROVEMENT,
                    "description": "Implement governance compliance measures",
                    "verification": "Governance checks pass for all operations",
                },
                {
                    "type": RemediationActionType.POLICY_UPDATE,
                    "description": "Update policies to align with constitutional requirements",
                    "verification": "Policies reviewed and approved by A5+",
                },
            ]
        },
        "G16": {  # Constitutional Alignment - LAW-032, LAW-033
            "actions": [
                {
                    "type": RemediationActionType.PROCESS_IMPROVEMENT,
                    "description": "Align processes with constitutional principles",
                    "verification": "All 36 laws compliance verified",
                },
                {
                    "type": RemediationActionType.TRAINING,
                    "description": "Constitutional compliance training for operators",
                    "verification": "Training completed and documented",
                },
            ]
        },
    }

    def __init__(self):
        self._plans: dict[str, RemediationPlan] = {}

    def generate_plan(
        self,
        assessment_id: str,
        gate_details: dict[str, GateEvaluationDetail],
        conditional_pass: ConditionalPass | None = None,
        created_by: str = "",
        priority: RemediationPriority = RemediationPriority.MEDIUM,
    ) -> RemediationPlan:
        """Generate remediation plan from failed gate evaluations."""
        plan_id = f"RMD-{uuid4().hex[:8]}"

        # Determine priority from gate failures
        if conditional_pass:
            priority = RemediationPriority.CRITICAL
        else:
            critical_gates = {"G1", "G5", "G6", "G7", "G11", "G14", "G15", "G16"}
            failed_critical = [
                gate_id
                for gate_id, detail in gate_details.items()
                if not detail.passed and gate_id in critical_gates
            ]
            if failed_critical:
                priority = RemediationPriority.CRITICAL
            elif any(not d.passed for d in gate_details.values()):
                priority = RemediationPriority.HIGH

        # Generate actions for each failed gate
        actions = []
        action_counter = 0

        for gate_id, detail in gate_details.items():
            if detail.passed:
                continue

            template = self.GATE_REMEDIATION_TEMPLATES.get(gate_id, {})
            gate_actions = template.get("actions", [])

            # Add default action if no template
            if not gate_actions:
                gate_actions = [
                    {
                        "type": RemediationActionType.CUSTOM,
                        "description": f"Remediate {detail.gate_name} failure: {detail.violations[0] if detail.violations else 'Unknown'}",
                        "verification": f"Gate {gate_id} passes on re-evaluation",
                    }
                ]

            for action_template in gate_actions:
                action_counter += 1
                action_id = f"{plan_id}-A{action_counter:03d}"

                # Determine due date based on priority
                due_days = {
                    RemediationPriority.CONSTITUTIONAL: 1,
                    RemediationPriority.CRITICAL: 3,
                    RemediationPriority.HIGH: 7,
                    RemediationPriority.MEDIUM: 14,
                    RemediationPriority.LOW: 30,
                }.get(priority, 14)

                due_at = datetime.now(UTC) + timedelta(days=due_days)

                action = RemediationAction(
                    action_id=action_id,
                    action_type=action_template["type"],
                    description=action_template["description"],
                    gate_id=gate_id,
                    law_refs=detail.laws,
                    due_at=due_at,
                    verification_method=action_template.get("verification", ""),
                )
                actions.append(action)

        # Set target completion
        target_days = {
            RemediationPriority.CONSTITUTIONAL: 2,
            RemediationPriority.CRITICAL: 5,
            RemediationPriority.HIGH: 10,
            RemediationPriority.MEDIUM: 21,
            RemediationPriority.LOW: 45,
        }.get(priority, 21)

        target_completion = datetime.now(UTC) + timedelta(days=target_days)

        plan = RemediationPlan(
            plan_id=plan_id,
            assessment_id=assessment_id,
            conditional_pass_id=conditional_pass.pass_id if conditional_pass else None,
            priority=priority,
            actions=actions,
            created_by=created_by,
            target_completion=target_completion,
            metadata={
                "total_actions": len(actions),
                "failed_gates": [g for g, d in gate_details.items() if not d.passed],
            },
        )

        self._plans[plan_id] = plan
        return plan

    def generate_from_conditional_pass(
        self,
        conditional_pass: ConditionalPass,
        created_by: str = "",
    ) -> RemediationPlan:
        """Generate remediation plan from conditional pass conditions."""
        plan_id = f"RMD-{uuid4().hex[:8]}"

        actions = []
        for i, condition in enumerate(conditional_pass.conditions):
            if condition.status in (condition.status.SATISFIED, condition.status.WAIVED):
                continue

            action_id = f"{plan_id}-A{i + 1:03d}"

            # Map condition type to action type
            action_type_map = {
                ConditionType.EVIDENCE_REQUIRED: RemediationActionType.ADD_EVIDENCE,
                ConditionType.GATE_RE_EVALUATION: RemediationActionType.RE_EVALUATE_GATE,
                ConditionType.CROSS_DOMAIN_VALIDATION: RemediationActionType.CROSS_DOMAIN_ALIGN,
                ConditionType.DOCUMENTATION_UPDATE: RemediationActionType.DOCUMENTATION,
                ConditionType.PROCESS_CHANGE: RemediationActionType.PROCESS_IMPROVEMENT,
                ConditionType.AUTHORITY_APPROVAL: RemediationActionType.CUSTOM,
                ConditionType.CUSTOM: RemediationActionType.CUSTOM,
            }

            action = RemediationAction(
                action_id=action_id,
                action_type=action_type_map.get(
                    condition.condition_type, RemediationActionType.CUSTOM
                ),
                description=condition.description,
                gate_id=condition.gate_id,
                law_refs=condition.law_refs,
                assigned_to=condition.assigned_to,
                due_at=condition.due_at,
                evidence_required=condition.required_evidence,
                verification_method=condition.success_criteria,
            )
            actions.append(action)

        plan = RemediationPlan(
            plan_id=plan_id,
            assessment_id=conditional_pass.assessment_id,
            conditional_pass_id=conditional_pass.pass_id,
            priority=RemediationPriority.CRITICAL,
            actions=actions,
            created_by=created_by,
            target_completion=conditional_pass.expires_at or datetime.now(UTC),
            metadata={"from_conditional_pass": True},
        )

        self._plans[plan_id] = plan
        return plan

    def approve_plan(
        self,
        plan_id: str,
        approved_by: str,
        authority: AuthorityLevel,
    ) -> tuple[bool, str]:
        """Approve remediation plan (requires A5+)."""
        plan = self._plans.get(plan_id)
        if not plan:
            return False, "Plan not found"

        if authority < AuthorityLevel.A5:
            return False, "Insufficient authority to approve plan (requires A5+)"

        if plan.status not in (RemediationStatus.DRAFT, RemediationStatus.PENDING_APPROVAL):
            return False, f"Plan cannot be approved from status: {plan.status.value}"

        plan.status = RemediationStatus.APPROVED
        plan.approved_by = approved_by
        plan.approved_at = datetime.now(UTC)
        plan.started_at = datetime.now(UTC)

        # Update action statuses
        for action in plan.actions:
            if action.status == RemediationStatus.DRAFT:
                action.status = RemediationStatus.APPROVED

        return True, "Plan approved"

    def start_action(
        self,
        plan_id: str,
        action_id: str,
        started_by: str,
    ) -> tuple[bool, str]:
        """Start work on a remediation action."""
        plan = self._plans.get(plan_id)
        if not plan:
            return False, "Plan not found"

        action = next((a for a in plan.actions if a.action_id == action_id), None)
        if not action:
            return False, "Action not found"

        if action.status not in (RemediationStatus.APPROVED, RemediationStatus.DRAFT):
            return False, f"Action cannot be started from status: {action.status.value}"

        # Check dependencies
        for dep_id in action.dependencies:
            dep_action = next((a for a in plan.actions if a.action_id == dep_id), None)
            if dep_action and dep_action.status != RemediationStatus.COMPLETED:
                return False, f"Dependency {dep_id} not completed"

        action.status = RemediationStatus.IN_PROGRESS
        plan.status = RemediationStatus.IN_PROGRESS
        if not plan.started_at:
            plan.started_at = datetime.now(UTC)

        return True, "Action started"

    def complete_action(
        self,
        plan_id: str,
        action_id: str,
        completed_by: str,
        completion_evidence: list[str] | None = None,
    ) -> tuple[bool, str]:
        """Mark remediation action as completed."""
        plan = self._plans.get(plan_id)
        if not plan:
            return False, "Plan not found"

        action = next((a for a in plan.actions if a.action_id == action_id), None)
        if not action:
            return False, "Action not found"

        if action.status != RemediationStatus.IN_PROGRESS:
            return False, f"Action not in progress: {action.status.value}"

        action.status = RemediationStatus.COMPLETED
        action.completed_at = datetime.now(UTC)
        if completion_evidence:
            action.completion_evidence = completion_evidence

        # Check if all actions completed
        if all(a.status == RemediationStatus.COMPLETED for a in plan.actions):
            plan.status = RemediationStatus.COMPLETED
            plan.completed_at = datetime.now(UTC)

        return True, "Action completed"

    def verify_plan(
        self,
        plan_id: str,
        gate_results: dict[str, GateEnforcementResult],
    ) -> tuple[bool, str]:
        """Verify remediation plan by re-evaluating gates."""
        plan = self._plans.get(plan_id)
        if not plan:
            return False, "Plan not found"

        if plan.status != RemediationStatus.COMPLETED:
            return False, "Plan not completed"

        # Check if all originally failed gates now pass
        failed_gates = plan.metadata.get("failed_gates", [])
        all_passed = True

        for gate_id in failed_gates:
            # Find matching gate result
            matched = False
            for key, result in gate_results.items():
                if key.endswith(f"_{gate_id}") or key == gate_id:
                    if not result.passed:
                        all_passed = False
                    matched = True
                    break

            if not matched:
                all_passed = False

        if all_passed:
            return True, "All remediated gates now pass"
        else:
            plan.status = RemediationStatus.FAILED
            return False, "Some gates still fail after remediation"

    def cancel_plan(self, plan_id: str, cancelled_by: str, reason: str) -> tuple[bool, str]:
        """Cancel remediation plan."""
        plan = self._plans.get(plan_id)
        if not plan:
            return False, "Plan not found"

        if plan.status in (RemediationStatus.COMPLETED, RemediationStatus.CANCELLED):
            return False, f"Plan cannot be cancelled from status: {plan.status.value}"

        plan.status = RemediationStatus.CANCELLED
        plan.metadata["cancelled_by"] = cancelled_by
        plan.metadata["cancellation_reason"] = reason
        plan.metadata["cancelled_at"] = datetime.now(UTC).isoformat()

        return True, "Plan cancelled"

    def get_plan(self, plan_id: str) -> RemediationPlan | None:
        """Get remediation plan by ID."""
        return self._plans.get(plan_id)

    def get_by_assessment(self, assessment_id: str) -> list[RemediationPlan]:
        """Get all plans for an assessment."""
        return [p for p in self._plans.values() if p.assessment_id == assessment_id]

    def get_by_conditional_pass(self, conditional_pass_id: str) -> list[RemediationPlan]:
        """Get all plans for a conditional pass."""
        return [p for p in self._plans.values() if p.conditional_pass_id == conditional_pass_id]

    def get_by_status(self, status: RemediationStatus) -> list[RemediationPlan]:
        """Get all plans with a specific status."""
        return [p for p in self._plans.values() if p.status == status]

    def get_active_actions(self) -> list[tuple[str, RemediationAction]]:
        """Get all in-progress actions across all plans."""
        active = []
        for plan in self._plans.values():
            for action in plan.actions:
                if action.status == RemediationStatus.IN_PROGRESS:
                    active.append((plan.plan_id, action))
        return active

    def get_overdue_actions(self) -> list[tuple[str, RemediationAction]]:
        """Get all overdue actions."""
        now = datetime.now(UTC)
        overdue = []
        for plan in self._plans.values():
            for action in plan.actions:
                if action.status == RemediationStatus.IN_PROGRESS:
                    if action.due_at and action.due_at < now:
                        overdue.append((plan.plan_id, action))
        return overdue

    def get_statistics(self) -> dict[str, Any]:
        """Get remediation engine statistics."""
        total = len(self._plans)
        by_status = {}
        for status in RemediationStatus:
            by_status[status.value] = sum(1 for p in self._plans.values() if p.status == status)

        by_priority = {}
        for priority in RemediationPriority:
            by_priority[priority.value] = sum(
                1 for p in self._plans.values() if p.priority == priority
            )

        total_actions = sum(len(p.actions) for p in self._plans.values())
        completed_actions = sum(
            1
            for p in self._plans.values()
            for a in p.actions
            if a.status == RemediationStatus.COMPLETED
        )

        return {
            "total_plans": total,
            "by_status": by_status,
            "by_priority": by_priority,
            "total_actions": total_actions,
            "completed_actions": completed_actions,
            "completion_rate": completed_actions / total_actions if total_actions > 0 else 0,
        }
