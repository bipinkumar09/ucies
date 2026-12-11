"""Gate Evaluation Engine - evaluates individual CACA gates with detailed analysis."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from ucies.caca_gates import (
    GateEnforcementResult,
    check_gate_g1_constitutional_alignment,
    check_gate_g2_context_assimilation,
    check_gate_g3_ontology_semantic_consistency,
    check_gate_g4_requirement_completeness,
    check_gate_g5_canonical_ownership,
    check_gate_g6_duplicate_detection,
    check_gate_g7_responsibility_overlap,
    check_gate_g8_dependency_completeness,
    check_gate_g9_interface_integration,
    check_gate_g10_data_knowledge_integrity,
    check_gate_g11_lifecycle_state,
    check_gate_g12_security_privacy,
    check_gate_g13_safety_rights_legal,
    check_gate_g14_validation_reproducibility,
    check_gate_g15_operational_recovery,
    check_gate_g16_registration_traceability,
)
from ucies.models import (
    AcquiredItem,
    EvidenceRecord,
    KnowledgeClaim,
)

# Gate-to-Law mapping (from caca_gates.py docstring)
GATE_LAWS = {
    "G1": [
        "LAW-001",
        "LAW-002",
        "LAW-005",
        "LAW-007",
        "LAW-008",
        "LAW-012",
        "LAW-013",
        "LAW-017",
        "LAW-018",
        "LAW-019",
        "LAW-021",
        "LAW-022",
        "LAW-027",
        "LAW-028",
        "LAW-029",
        "LAW-030",
    ],
    "G2": ["LAW-017", "LAW-018", "LAW-031", "LAW-032"],
    "G3": ["LAW-003", "LAW-004", "LAW-012", "LAW-014"],
    "G4": ["LAW-010", "LAW-020"],
    "G5": ["LAW-033"],
    "G6": ["LAW-002", "LAW-006"],
    "G7": ["LAW-026", "LAW-034"],
    "G8": ["LAW-024", "LAW-031", "LAW-032"],
    "G9": ["LAW-034", "LAW-036"],
    "G10": ["LAW-006", "LAW-015", "LAW-016"],
    "G11": ["LAW-014", "LAW-016", "LAW-019"],
    "G12": ["LAW-022"],
    "G13": ["LAW-022", "LAW-024"],
    "G14": ["LAW-008", "LAW-010", "LAW-020"],
    "G15": ["LAW-024", "LAW-027", "LAW-028"],
    "G16": ["LAW-002", "LAW-008", "LAW-010", "LAW-024"],
}


# Gate criticality - gates that trigger constitutional halt on failure
CRITICAL_GATES = {"G1", "G5", "G6", "G7", "G11", "G14", "G15", "G16"}


@dataclass
class GateEvaluationDetail:
    """Detailed evaluation result for a single gate."""

    gate_id: str
    gate_name: str
    laws: list[str]
    passed: bool
    score: float  # 0.0 - 1.0
    details: dict[str, Any] = field(default_factory=dict)
    violations: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    critical: bool = False
    evaluated_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass
class GateEvaluationResult:
    """Complete evaluation result for an item across specified gates."""

    item_id: str
    item_type: str
    overall_passed: bool
    overall_score: float
    gate_details: dict[str, GateEvaluationDetail] = field(default_factory=dict)
    evaluated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    evaluation_id: str = field(default_factory=lambda: f"EVAL-{uuid4().hex[:8]}")


class GateEvaluationEngine:
    """Evaluates CACA gates with detailed scoring and analysis.

    Responsibilities:
    - Run individual gate checks with detailed diagnostics
    - Score gates on 0.0-1.0 scale (not just pass/fail)
    - Map gates to constitutional laws
    - Identify critical gate failures
    - Generate detailed violation reports
    - Support both batch and single-gate evaluation
    """

    GATE_NAMES = {
        "G1": "Constitutional alignment",
        "G2": "Context assimilation",
        "G3": "Ontology and semantic consistency",
        "G4": "Requirement completeness",
        "G5": "Canonical ownership",
        "G6": "Duplicate detection",
        "G7": "Responsibility and overlap resolution",
        "G8": "Dependency completeness",
        "G9": "Interface and integration completeness",
        "G10": "Data and knowledge integrity",
        "G11": "Lifecycle and state completeness",
        "G12": "Security and privacy",
        "G13": "Safety, rights and legal constraints",
        "G14": "Validation and reproducibility",
        "G15": "Operational and recovery readiness",
        "G16": "Registration, traceability and approval",
    }

    GATE_CHECKERS = {
        "G1": check_gate_g1_constitutional_alignment,
        "G2": check_gate_g2_context_assimilation,
        "G3": check_gate_g3_ontology_semantic_consistency,
        "G4": check_gate_g4_requirement_completeness,
        "G5": check_gate_g5_canonical_ownership,
        "G6": check_gate_g6_duplicate_detection,
        "G7": check_gate_g7_responsibility_overlap,
        "G8": check_gate_g8_dependency_completeness,
        "G9": check_gate_g9_interface_integration,
        "G10": check_gate_g10_data_knowledge_integrity,
        "G11": check_gate_g11_lifecycle_state,
        "G12": check_gate_g12_security_privacy,
        "G13": check_gate_g13_safety_rights_legal,
        "G14": check_gate_g14_validation_reproducibility,
        "G15": check_gate_g15_operational_recovery,
        "G16": check_gate_g16_registration_traceability,
    }

    def __init__(self):
        self._evaluation_history: list[GateEvaluationResult] = []

    def evaluate_item(
        self,
        item: Any,
        gates: list[str] | None = None,
        context: dict[str, Any] | None = None,
    ) -> GateEvaluationResult:
        """Evaluate specified gates for a single item with detailed scoring."""
        eval_context = context or {}
        item_id = self._extract_item_id(item)
        item_type = self._determine_item_type(item)

        gates_to_evaluate = gates or list(self.GATE_CHECKERS.keys())

        gate_details: dict[str, GateEvaluationDetail] = {}

        for gate_id in gates_to_evaluate:
            if gate_id not in self.GATE_CHECKERS:
                continue

            detail = self._evaluate_single_gate(gate_id, item, eval_context)
            gate_details[gate_id] = detail

        # Calculate overall score
        if gate_details:
            overall_score = sum(d.score for d in gate_details.values()) / len(gate_details)
            overall_passed = all(d.passed for d in gate_details.values())
        else:
            overall_score = 0.0
            overall_passed = False

        result = GateEvaluationResult(
            item_id=item_id,
            item_type=item_type,
            overall_passed=overall_passed,
            overall_score=overall_score,
            gate_details=gate_details,
        )

        self._evaluation_history.append(result)
        return result

    def evaluate_batch(
        self,
        items: list[Any],
        gates: list[str] | None = None,
        context: dict[str, Any] | None = None,
    ) -> list[GateEvaluationResult]:
        """Evaluate gates for multiple items."""
        return [self.evaluate_item(item, gates, context) for item in items]

    def evaluate_gate(
        self,
        gate_id: str,
        items: list[Any],
        context: dict[str, Any] | None = None,
    ) -> list[GateEvaluationDetail]:
        """Evaluate a single gate across multiple items."""
        if gate_id not in self.GATE_CHECKERS:
            raise ValueError(f"Unknown gate: {gate_id}")

        eval_context = context or {}
        results = []

        for item in items:
            detail = self._evaluate_single_gate(gate_id, item, eval_context)
            results.append(detail)

        return results

    def _evaluate_single_gate(
        self,
        gate_id: str,
        item: Any,
        context: dict[str, Any],
    ) -> GateEvaluationDetail:
        """Evaluate a single gate with detailed scoring."""
        checker = self.GATE_CHECKERS[gate_id]

        try:
            result = checker(item, **context)

            # Convert GateEnforcementResult to detailed evaluation
            score = self._calculate_gate_score(result)
            passed = result.passed

            detail = GateEvaluationDetail(
                gate_id=gate_id,
                gate_name=self.GATE_NAMES.get(gate_id, gate_id),
                laws=GATE_LAWS.get(gate_id, []),
                passed=passed,
                score=score,
                details=result.details if hasattr(result, "details") else {},
                violations=result.violations if hasattr(result, "violations") else [],
                warnings=result.warnings if hasattr(result, "warnings") else [],
                critical=gate_id in CRITICAL_GATES,
            )

        except Exception as e:
            # Gate checker crashed - treat as failure
            detail = GateEvaluationDetail(
                gate_id=gate_id,
                gate_name=self.GATE_NAMES.get(gate_id, gate_id),
                laws=GATE_LAWS.get(gate_id, []),
                passed=False,
                score=0.0,
                details={"error": str(e)},
                violations=[f"Gate evaluation error: {e}"],
                warnings=[],
                critical=gate_id in CRITICAL_GATES,
            )

        return detail

    def _calculate_gate_score(self, result: GateEnforcementResult) -> float:
        """Calculate 0.0-1.0 score from gate enforcement result."""
        if not hasattr(result, "details") or not result.details:
            return 1.0 if result.passed else 0.0

        details = result.details

        # Gate-specific scoring based on actual caca_gates.py details
        if "item_id" in details and "epistemic_status" in details:
            # G1, G3: Constitutional alignment / Ontology consistency
            return 1.0 if result.passed else 0.0
        elif "src_domain" in details and "dst_domain" in details and "has_gate" in details:
            # G2, G8: Cross-domain checks
            return 1.0 if result.passed else 0.0
        elif "element_id" in details and "owners" in details:
            # G5: Canonical ownership
            return 1.0 if result.passed else 0.0
        elif "reader_class" in details and "writer_class" in details:
            # G7, G9: Responsibility/Interface checks
            return 1.0 if result.passed else 0.0
        elif "record_id" in details and "src_domain" in details:
            # G8, G13, G15: Audit record checks
            return 1.0 if result.passed else 0.0
        elif "record_type" in details:
            # G10: Data/knowledge integrity
            return 1.0 if result.passed else 0.0
        elif "claim_id" in details and "state" in details:
            # G11: Lifecycle state
            return 1.0 if result.passed else 0.0
        elif not details:  # G12: Security/privacy (no details)
            return 1.0 if result.passed else 0.0

        # Default: pass = 1.0, fail = 0.0
        return 1.0 if result.passed else 0.0

    def _extract_item_id(self, item: Any) -> str:
        """Extract ID from item."""
        if hasattr(item, "id"):
            return item.id
        if isinstance(item, dict) and "id" in item:
            return item["id"]
        return f"unknown_{id(item)}"

    def _determine_item_type(self, item: Any) -> str:
        """Determine item type."""
        if isinstance(item, EvidenceRecord):
            return "EvidenceRecord"
        if isinstance(item, KnowledgeClaim):
            return "KnowledgeClaim"
        if isinstance(item, AcquiredItem):
            return "AcquiredItem"
        if isinstance(item, dict):
            return item.get("type", "dict")
        return type(item).__name__

    def get_evaluation_history(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> list[GateEvaluationResult]:
        """Get evaluation history."""
        return self._evaluation_history[offset : offset + limit]

    def get_evaluation(self, evaluation_id: str) -> GateEvaluationResult | None:
        """Get specific evaluation by ID."""
        for result in self._evaluation_history:
            if result.evaluation_id == evaluation_id:
                return result
        return None

    def get_gate_statistics(self) -> dict[str, dict[str, float]]:
        """Get aggregate statistics per gate."""
        stats = {}
        for gate_id in self.GATE_CHECKERS:
            gate_results = [
                d
                for r in self._evaluation_history
                for d in r.gate_details.values()
                if d.gate_id == gate_id
            ]
            if gate_results:
                stats[gate_id] = {
                    "total": len(gate_results),
                    "passed": sum(1 for d in gate_results if d.passed),
                    "avg_score": sum(d.score for d in gate_results) / len(gate_results),
                    "critical": gate_id in CRITICAL_GATES,
                }
        return stats
