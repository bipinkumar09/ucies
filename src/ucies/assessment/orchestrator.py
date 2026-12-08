"""Assessment Orchestrator - coordinates CACA assessment pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from ucies.caca_gates import check_all_gates, GateEnforcementResult
from ucies.enforce import ConstitutionalHalt, get_constitutional_halt
from ucies.interface import GovernedInterface
from ucies.models import MemoryClass, EvidenceRecord, KnowledgeClaim


class AssessmentStatus(StrEnum):
    """Assessment execution status."""
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    HALTED = "HALTED"
    REQUIRES_REVIEW = "REQUIRES_REVIEW"


class AssessmentType(StrEnum):
    """Type of assessment being performed."""
    FULL = "FULL"                    # All 16 gates
    TARGETED = "TARGETED"            # Specific gates only
    EVIDENCE = "EVIDENCE"            # Evidence package assessment
    KNOWLEDGE = "KNOWLEDGE"          # Knowledge claim assessment
    CROSS_DOMAIN = "CROSS_DOMAIN"    # Cross-domain validation
    CONTINUOUS = "CONTINUOUS"        # Continuous monitoring


@dataclass
class AssessmentContext:
    """Context for an assessment run."""
    assessment_id: str
    assessment_type: AssessmentType
    target_items: list[Any]           # Items to assess (evidence, knowledge, etc.)
    target_gates: list[int] | None = None  # Specific gates (1-16), None = all
    caller_identity: str = ""
    authority_level: int = 0
    domain: str | None = None
    scope: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass
class AssessmentResult:
    """Result of an assessment run."""
    assessment_id: str
    assessment_type: AssessmentType
    status: AssessmentStatus
    overall_passed: bool
    gate_results: dict[str, GateEnforcementResult]
    items_assessed: int
    gates_evaluated: int
    started_at: datetime
    completed_at: datetime | None = None
    error: str | None = None
    constitutional_halt_triggered: bool = False
    review_required: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)


class AssessmentOrchestrator:
    """Orchestrates CACA assessment pipeline execution.

    Responsibilities:
    - Coordinate gate evaluation across all 16 CACA gates
    - Manage assessment lifecycle (pending -> running -> completed/failed/halted)
    - Handle constitutional halt integration (LAW-030, LAW-036)
    - Generate assessment context and collect results
    - Trigger reviewer workflow when required (A5+)
    """

    def __init__(
        self,
        interface: GovernedInterface | None = None,
        halt_manager: ConstitutionalHalt | None = None,
    ):
        self.interface = interface or GovernedInterface()
        self.halt_manager = halt_manager or get_constitutional_halt()
        self._assessment_history: list[AssessmentResult] = []

    def assess(
        self,
        context: AssessmentContext,
    ) -> AssessmentResult:
        """Run a complete assessment based on context."""
        assessment_id = context.assessment_id or f"ASM-{uuid4().hex[:8]}"
        started_at = datetime.now(UTC)

        result = AssessmentResult(
            assessment_id=assessment_id,
            assessment_type=context.assessment_type,
            status=AssessmentStatus.RUNNING,
            overall_passed=False,
            gate_results={},
            items_assessed=len(context.target_items),
            gates_evaluated=0,
            started_at=started_at,
            metadata=context.metadata.copy() if context.metadata else {},
        )

        try:
            # Check constitutional halt BEFORE running gates
            if self.halt_manager.is_halted:
                result.status = AssessmentStatus.HALTED
                result.constitutional_halt_triggered = True
                result.error = f"Constitutional halt active: {self.halt_manager.halt_reason}"
                return result

            # Run gate evaluations for each item
            all_gate_results: dict[str, GateEnforcementResult] = {}
            total_gates = 0

            for item in context.target_items:
                # Determine which gates to evaluate
                if context.target_gates:
                    gates_to_run = context.target_gates
                else:
                    gates_to_run = list(range(1, 17))  # All 16 gates

                # Evaluate gates for this item
                item_results = self._evaluate_item_gates(
                    item=item,
                    gates=gates_to_run,
                    context=context,
                )

                # Aggregate results (prefix with item ID for uniqueness)
                for gate_id, gate_result in item_results.items():
                    key = f"{assessment_id}_{id(item)}_{gate_id}"
                    all_gate_results[key] = gate_result
                    total_gates += 1

            result.gate_results = all_gate_results
            result.gates_evaluated = total_gates

            # Determine overall pass/fail
            all_passed = all(r.passed for r in all_gate_results.values())
            result.overall_passed = all_passed

            if not all_passed:
                # Check if any critical gates failed (trigger halt)
                self.halt_manager.check_and_halt(
                    gate_results=all_gate_results,
                    operation=f"assessment_{context.assessment_type.value}",
                    caller=context.caller_identity,
                )
                if self.halt_manager.is_halted:
                    result.status = AssessmentStatus.HALTED
                    result.constitutional_halt_triggered = True
                    result.review_required = True
                else:
                    result.status = AssessmentStatus.FAILED
            else:
                result.status = AssessmentStatus.COMPLETED

        except Exception as e:
            result.status = AssessmentStatus.FAILED
            result.error = str(e)

        finally:
            result.completed_at = datetime.now(UTC)
            self._assessment_history.append(result)

        return result

    def _evaluate_item_gates(
        self,
        item: Any,
        gates: list[int],
        context: AssessmentContext,
    ) -> dict[str, GateEnforcementResult]:
        """Evaluate specific gates for a single item."""
        # Build evaluation context
        eval_context = {
            "caller_identity": context.caller_identity,
            "authority_level": context.authority_level,
            "domain": context.domain,
            "scope": context.scope,
            "assessment_id": context.assessment_id,
        }

        if gates and len(gates) < 16:
            # Targeted gate evaluation
            results = {}
            for gate_num in gates:
                if 1 <= gate_num <= 16:
                    gate_method = getattr(self.interface, f"check_gate_{gate_num:02d}", None)
                    if gate_method:
                        results[f"G{gate_num}"] = gate_method(item, **eval_context)
            return results
        else:
            # Full gate evaluation
            return check_all_gates(item, **eval_context)

    def assess_evidence_package(
        self,
        evidence_ids: list[str],
        caller_identity: str,
        authority_level: int = 0,
        domain: str | None = None,
        scope: str | None = None,
    ) -> AssessmentResult:
        """Assess a package of evidence records."""
        items = []
        for eid in evidence_ids:
            result = self.interface.evidence_get(eid, caller_identity)
            if result.success and result.data:
                items.append(result.data.get("record"))

        context = AssessmentContext(
            assessment_id=f"ASM-EPK-{uuid4().hex[:8]}",
            assessment_type=AssessmentType.EVIDENCE,
            target_items=items,
            caller_identity=caller_identity,
            authority_level=authority_level,
            domain=domain,
            scope=scope,
        )
        return self.assess(context)

    def assess_knowledge_claim(
        self,
        claim_id: str,
        caller_identity: str,
        authority_level: int = 0,
        domain: str | None = None,
        scope: str | None = None,
        target_gates: list[int] | None = None,
    ) -> AssessmentResult:
        """Assess a knowledge claim."""
        result = self.interface.knowledge_get(claim_id, caller_identity)
        if not result.success:
            raise ValueError(f"Knowledge claim not found: {claim_id}")

        item = result.data

        context = AssessmentContext(
            assessment_id=f"ASM-KCL-{uuid4().hex[:8]}",
            assessment_type=AssessmentType.KNOWLEDGE,
            target_items=[item],
            target_gates=target_gates,
            caller_identity=caller_identity,
            authority_level=authority_level,
            domain=domain,
            scope=scope,
        )
        return self.assess(context)

    def assess_cross_domain(
        self,
        source_domain: str,
        target_domain: str,
        items: list[Any],
        caller_identity: str,
        authority_level: int = 0,
    ) -> AssessmentResult:
        """Assess cross-domain compliance (G2, G8, G9)."""
        context = AssessmentContext(
            assessment_id=f"ASM-XDM-{uuid4().hex[:8]}",
            assessment_type=AssessmentType.CROSS_DOMAIN,
            target_items=items,
            target_gates=[2, 8, 9],  # Cross-domain relevant gates
            caller_identity=caller_identity,
            authority_level=authority_level,
            domain=source_domain,
            scope=target_domain,
            metadata={"source_domain": source_domain, "target_domain": target_domain},
        )
        return self.assess(context)

    def get_assessment_history(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AssessmentResult]:
        """Get assessment history."""
        return self._assessment_history[offset:offset + limit]

    def get_assessment(self, assessment_id: str) -> AssessmentResult | None:
        """Get specific assessment by ID."""
        for result in self._assessment_history:
            if result.assessment_id == assessment_id:
                return result
        return None