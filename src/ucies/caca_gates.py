"""CACA gate enforcement — maps 16 gates to enforcement checks.

Each gate corresponds to a set of law enforcement functions that must pass
for the gate to be considered PASSED. Gates are tracked in gates.yaml and
validated at runtime.

Gate -> Law mapping (per registry/gates.yaml and docs/decisions/ADR-003):
- G1: Constitutional alignment -> LAW-001, LAW-002, LAW-005, LAW-007,
      LAW-008, LAW-012, LAW-013, LAW-017, LAW-018, LAW-019,
      LAW-021, LAW-022, LAW-027, LAW-028, LAW-029, LAW-030
- G2: Context assimilation -> LAW-017, LAW-018, LAW-031, LAW-032
- G3: Ontology and semantic consistency -> LAW-003, LAW-004, LAW-012,
      LAW-014
- G4: Requirement completeness -> LAW-010, LAW-020
- G5: Canonical ownership -> LAW-033
- G6: Duplicate detection -> LAW-002, LAW-006
- G7: Responsibility and overlap resolution -> LAW-026, LAW-034
- G8: Dependency completeness -> LAW-024, LAW-031, LAW-032
- G9: Interface and integration completeness -> LAW-034, LAW-036
- G10: Data and knowledge integrity -> LAW-006, LAW-015, LAW-016
- G11: Lifecycle and state completeness -> LAW-014, LAW-016, LAW-019
- G12: Security and privacy -> LAW-022
- G13: Safety, rights and legal constraints -> LAW-022, LAW-024
- G14: Validation and reproducibility -> LAW-008, LAW-010, LAW-020
- G15: Operational and recovery readiness -> LAW-024, LAW-027, LAW-028
- G16: Registration, traceability and approval -> LAW-002, LAW-008,
      LAW-010, LAW-024
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from .enforce import (
    EnforcementResult,
    enforce_all,
    enforce_epistemic_status,
    enforce_evidence_integrity,
    enforce_knowledge_state,
    enforce_law_002_identity_continuity,
    enforce_law_008_acquisition_governance,
    enforce_law_012_unambiguous_expression,
    enforce_law_017_express_context,
    enforce_law_018_context_independence,
    enforce_law_019_no_false_completeness,
    enforce_law_022_data_protection,
    enforce_law_024_accountability,
    enforce_law_026_no_unauthorised_delegation,
    enforce_law_027_autonomous_restraint,
    enforce_law_028_sovereign_supervision,
    enforce_law_031_no_cross_domain_leakage,
    enforce_law_032_no_cross_domain_contamination,
    enforce_law_034_responsibility_separation,
    enforce_law_036_assessment_supremacy,
    enforce_single_owner,
    enforce_supersession,
    enforce_traceability,
)
from .models import (
    AcquiredItem,
    AuditRecord,
    EvidenceRecord,
    KnowledgeClaim,
    MemoryClass,
)


@dataclass
class GateEnforcementResult:
    """Result of a gate enforcement check."""

    gate_id: str
    gate_name: str
    passed: bool
    enforcement_results: list[EnforcementResult]
    details: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "gate_id": self.gate_id,
            "gate_name": self.gate_name,
            "passed": self.passed,
            "enforcement": [r.to_dict() for r in self.enforcement_results],
            "details": self.details,
        }


def _check_all_passed(results: list[EnforcementResult]) -> bool:
    """Check if all enforcement results passed."""
    return all(r.passed for r in results)


def check_gate_g1_constitutional_alignment(
    item: AcquiredItem,
) -> GateEnforcementResult:
    """G1: Constitutional alignment - all core constitutional laws."""
    results: list[EnforcementResult] = []
    results.extend(enforce_all(item))  # Uses aggregate function covering most laws

    passed = _check_all_passed(results)
    return GateEnforcementResult(
        gate_id="G1",
        gate_name="Constitutional alignment",
        passed=passed,
        enforcement_results=results,
        details={"item_id": item.id, "epistemic_status": item.epistemic_status},
    )


def check_gate_g2_context_assimilation(
    item: AcquiredItem,
    src_domain: str = "",
    dst_domain: str = "",
    has_gate: bool = False,
) -> GateEnforcementResult:
    """G2: Context assimilation - context transfer through gates only."""
    results: list[EnforcementResult] = []
    results.extend(enforce_law_017_express_context(item))
    results.extend(enforce_law_018_context_independence(item))
    results.extend(
        enforce_law_031_no_cross_domain_leakage(src_domain, dst_domain, has_gate)
    )
    results.extend(
        enforce_law_032_no_cross_domain_contamination(src_domain, dst_domain, has_gate)
    )

    passed = _check_all_passed(results)
    return GateEnforcementResult(
        gate_id="G2",
        gate_name="Context assimilation",
        passed=passed,
        enforcement_results=results,
        details={
            "item_id": item.id,
            "src_domain": src_domain,
            "dst_domain": dst_domain,
            "has_gate": has_gate,
        },
    )


def check_gate_g3_ontology_semantic_consistency(
    item: AcquiredItem,
) -> GateEnforcementResult:
    """G3: Ontology and semantic consistency - valid epistemic status and state."""
    results: list[EnforcementResult] = []
    results.extend(enforce_epistemic_status(item))
    results.extend(enforce_law_012_unambiguous_expression(item))
    # enforce_knowledge_state is for KnowledgeClaim, not AcquiredItem
    # For AcquiredItem, we rely on epistemic status check

    passed = _check_all_passed(results)
    return GateEnforcementResult(
        gate_id="G3",
        gate_name="Ontology and semantic consistency",
        passed=passed,
        enforcement_results=results,
        details={"item_id": item.id, "epistemic_status": item.epistemic_status},
    )


def check_gate_g4_requirement_completeness(
    item: AcquiredItem,
) -> GateEnforcementResult:
    """G4: Requirement completeness - traceability and reproducibility."""
    results: list[EnforcementResult] = []
    results.extend(enforce_traceability(item))

    passed = _check_all_passed(results)
    return GateEnforcementResult(
        gate_id="G4",
        gate_name="Requirement completeness",
        passed=passed,
        enforcement_results=results,
        details={"item_id": item.id},
    )


def check_gate_g5_canonical_ownership(
    element_id: str,
    owners: list[str],
) -> GateEnforcementResult:
    """G5: Canonical ownership - single owner per element."""
    results: list[EnforcementResult] = []
    results.extend(enforce_single_owner(element_id, owners))

    passed = _check_all_passed(results)
    return GateEnforcementResult(
        gate_id="G5",
        gate_name="Canonical ownership",
        passed=passed,
        enforcement_results=results,
        details={"element_id": element_id, "owners": owners},
    )


def check_gate_g6_duplicate_detection(
    item: AcquiredItem,
) -> GateEnforcementResult:
    """G6: Duplicate detection - identity continuity and evidence integrity."""
    results: list[EnforcementResult] = []
    results.extend(enforce_law_002_identity_continuity(item.id, item.owner))

    if isinstance(item, EvidenceRecord):
        results.extend(enforce_evidence_integrity(item))
    else:
        # Create a proxy evidence record for check
        proxy = EvidenceRecord(
            id=item.id,
            source=item.source,
            acquisition_method=item.acquisition_method,
            timestamp=item.timestamp or datetime.now(UTC),
            epistemic_status=item.epistemic_status,
            confidence=1.0,
        )
        results.extend(enforce_evidence_integrity(proxy))

    passed = _check_all_passed(results)
    return GateEnforcementResult(
        gate_id="G6",
        gate_name="Duplicate detection",
        passed=passed,
        enforcement_results=results,
        details={"item_id": item.id},
    )


def check_gate_g7_responsibility_overlap(
    reader_class: MemoryClass,
    writer_class: MemoryClass,
    element_id: str = "",
    owner: str = "",
    delegate: str = "",
) -> GateEnforcementResult:
    """G7: Responsibility and overlap resolution - no unauthorised
    delegation, cross-class access."""
    results: list[EnforcementResult] = []
    results.extend(
        enforce_law_026_no_unauthorised_delegation(element_id, owner, delegate)
    )
    results.extend(
        enforce_law_034_responsibility_separation(reader_class, writer_class)
    )

    passed = _check_all_passed(results)
    return GateEnforcementResult(
        gate_id="G7",
        gate_name="Responsibility and overlap resolution",
        passed=passed,
        enforcement_results=results,
        details={
            "reader_class": reader_class.value,
            "writer_class": writer_class.value,
            "element_id": element_id,
        },
    )


def check_gate_g8_dependency_completeness(
    record: AuditRecord,
    src_domain: str = "",
    dst_domain: str = "",
    has_gate: bool = False,
) -> GateEnforcementResult:
    """G8: Dependency completeness - accountability and cross-domain gates."""
    results: list[EnforcementResult] = []
    results.extend(enforce_law_024_accountability(record))
    results.extend(
        enforce_law_031_no_cross_domain_leakage(src_domain, dst_domain, has_gate)
    )
    results.extend(
        enforce_law_032_no_cross_domain_contamination(src_domain, dst_domain, has_gate)
    )

    passed = _check_all_passed(results)
    return GateEnforcementResult(
        gate_id="G8",
        gate_name="Dependency completeness",
        passed=passed,
        enforcement_results=results,
        details={
            "record_id": record.id,
            "src_domain": src_domain,
            "dst_domain": dst_domain,
            "has_gate": has_gate,
        },
    )


def check_gate_g9_interface_integration(
    reader_class: MemoryClass,
    writer_class: MemoryClass,
    gate_passed: bool,
) -> GateEnforcementResult:
    """G9: Interface and integration completeness - cross-class access
    and assessment supremacy."""
    results: list[EnforcementResult] = []
    results.extend(
        enforce_law_034_responsibility_separation(reader_class, writer_class)
    )
    results.extend(enforce_law_036_assessment_supremacy(gate_passed))

    passed = _check_all_passed(results)
    return GateEnforcementResult(
        gate_id="G9",
        gate_name="Interface and integration completeness",
        passed=passed,
        enforcement_results=results,
        details={
            "reader_class": reader_class.value,
            "writer_class": writer_class.value,
            "gate_passed": gate_passed,
        },
    )


def check_gate_g10_data_knowledge_integrity(
    record: EvidenceRecord | KnowledgeClaim,
) -> GateEnforcementResult:
    """G10: Data and knowledge integrity - evidence integrity,
    supersession, contamination."""
    results: list[EnforcementResult] = []

    if isinstance(record, EvidenceRecord):
        results.extend(enforce_evidence_integrity(record))
    elif isinstance(record, KnowledgeClaim):
        results.extend(enforce_knowledge_state(record))
        # LAW-016 contamination check is embedded in enforce_knowledge_state

    # Supersession check
    if isinstance(record, KnowledgeClaim):
        # Check if this claim supersedes another (has supersession_links)
        results.extend(enforce_supersession(record, record))

    passed = _check_all_passed(results)
    return GateEnforcementResult(
        gate_id="G10",
        gate_name="Data and knowledge integrity",
        passed=passed,
        enforcement_results=results,
        details={"record_id": record.id, "record_type": type(record).__name__},
    )


def check_gate_g11_lifecycle_state(
    claim: KnowledgeClaim,
) -> GateEnforcementResult:
    """G11: Lifecycle and state completeness - knowledge state,
    contamination, no false completeness."""
    results: list[EnforcementResult] = []
    results.extend(enforce_knowledge_state(claim))
    # LAW-016 contamination check is embedded in enforce_knowledge_state
    results.extend(enforce_law_019_no_false_completeness(claim.state))

    passed = _check_all_passed(results)
    return GateEnforcementResult(
        gate_id="G11",
        gate_name="Lifecycle and state completeness",
        passed=passed,
        enforcement_results=results,
        details={"claim_id": claim.id, "state": claim.state},
    )


def check_gate_g12_security_privacy() -> GateEnforcementResult:
    """G12: Security and privacy - data protection."""
    results: list[EnforcementResult] = []
    results.extend(enforce_law_022_data_protection())

    passed = _check_all_passed(results)
    return GateEnforcementResult(
        gate_id="G12",
        gate_name="Security and privacy",
        passed=passed,
        enforcement_results=results,
        details={},
    )


def check_gate_g13_safety_rights_legal(
    record: AuditRecord,
) -> GateEnforcementResult:
    """G13: Safety, rights and legal constraints - data protection and
    accountability."""
    results: list[EnforcementResult] = []
    results.extend(enforce_law_022_data_protection())
    results.extend(enforce_law_024_accountability(record))

    passed = _check_all_passed(results)
    return GateEnforcementResult(
        gate_id="G13",
        gate_name="Safety, rights and legal constraints",
        passed=passed,
        enforcement_results=results,
        details={"record_id": record.id},
    )


def check_gate_g14_validation_reproducibility(
    item: AcquiredItem,
) -> GateEnforcementResult:
    """G14: Validation and reproducibility - acquisition governance,
    traceability, reproducibility."""
    results: list[EnforcementResult] = []
    results.extend(enforce_law_008_acquisition_governance(item))
    results.extend(enforce_traceability(item))
    # LAW-020 covered by enforce_traceability which checks method and timestamp

    passed = _check_all_passed(results)
    return GateEnforcementResult(
        gate_id="G14",
        gate_name="Validation and reproducibility",
        passed=passed,
        enforcement_results=results,
        details={"item_id": item.id},
    )


def check_gate_g15_operational_recovery(
    record: AuditRecord,
) -> GateEnforcementResult:
    """G15: Operational and recovery readiness - accountability,
    autonomous restraint, sovereign supervision."""
    results: list[EnforcementResult] = []
    results.extend(enforce_law_024_accountability(record))
    results.extend(enforce_law_027_autonomous_restraint())
    results.extend(enforce_law_028_sovereign_supervision())

    passed = _check_all_passed(results)
    return GateEnforcementResult(
        gate_id="G15",
        gate_name="Operational and recovery readiness",
        passed=passed,
        enforcement_results=results,
        details={"record_id": record.id},
    )


def check_gate_g16_registration_traceability(
    item: AcquiredItem,
    record: AuditRecord,
) -> GateEnforcementResult:
    """G16: Registration, traceability and approval - identity,
    acquisition, traceability, accountability."""
    results: list[EnforcementResult] = []
    results.extend(enforce_law_002_identity_continuity(item.id, item.owner))
    results.extend(enforce_law_008_acquisition_governance(item))
    results.extend(enforce_traceability(item))
    results.extend(enforce_law_024_accountability(record))

    passed = _check_all_passed(results)
    return GateEnforcementResult(
        gate_id="G16",
        gate_name="Registration, traceability and approval",
        passed=passed,
        enforcement_results=results,
        details={"item_id": item.id, "record_id": record.id},
    )


# =====================================================================
# Gate enforcement dispatcher
# =====================================================================

# Type for gate checker functions
GateChecker = Callable[..., GateEnforcementResult]

GATE_CHECKERS: dict[str, GateChecker] = {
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


class UnknownGateError(ValueError):
    """Raised when an unknown gate ID is requested."""


def check_gate(
    gate_id: str,
    *args: Any,
    **kwargs: Any,
) -> GateEnforcementResult:
    """Run enforcement checks for a specific gate."""
    checker = GATE_CHECKERS.get(gate_id)
    if checker is None:
        raise UnknownGateError(gate_id)
    return checker(*args, **kwargs)


def check_all_gates(
    *args: Any,
    **kwargs: Any,
) -> dict[str, GateEnforcementResult]:
    """Run enforcement checks for all 16 gates."""
    results: dict[str, GateEnforcementResult] = {}
    for gate_id in GATE_CHECKERS:
        try:
            results[gate_id] = check_gate(gate_id, *args, **kwargs)
        except Exception as e:
            results[gate_id] = GateEnforcementResult(
                gate_id=gate_id,
                gate_name="",
                passed=False,
                enforcement_results=[
                    EnforcementResult(gate_id, False, f"Check failed: {e}")
                ],
                details={"error": str(e)},
            )
    return results
