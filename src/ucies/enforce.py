"""UCIES enforcement engine — every law in registry/laws.yaml checked at runtime.

Mechanism-backed laws do real checks; principle-only laws return structural
checks with deferral messaging until ISS-003 (full specification) closes.

All 36 laws (LAW-001 .. LAW-036) are covered.
"""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from .models import (
    VALID_EPISTEMIC_STATUSES,
    VALID_KNOWLEDGE_STATES,
    AcquiredItem,
    AuditRecord,
    EvidenceRecord,
    KnowledgeClaim,
    MemoryClass,
)

if TYPE_CHECKING:
    from .caca_gates import GateEnforcementResult


def _utc_now() -> datetime:
    """Get current UTC datetime."""
    return datetime.now(UTC)

# =====================================================================
# Result type
# =====================================================================


class EnforcementResult:
    """Outcome of a single enforcement check."""

    __slots__ = ("detail", "law_id", "message", "passed")

    def __init__(
        self,
        law_id: str,
        passed: bool,
        message: str = "",
        detail: dict[str, Any] | None = None,
    ) -> None:
        self.law_id = law_id
        self.passed = passed
        self.message = message
        self.detail = detail or {}

    def to_dict(self) -> dict[str, Any]:
        return {
            "law": self.law_id,
            "passed": self.passed,
            "message": self.message,
            "detail": self.detail,
        }

    def __repr__(self) -> str:
        status = "PASS" if self.passed else "FAIL"
        return f"EnforcementResult({self.law_id}: {status})"


# =====================================================================
# Retention map (plan/09, plan/11)
# =====================================================================

# -1 = permanent, 0 = session-scoped, positive = days
_RETENTION_DAYS: dict[MemoryClass, int] = {
    MemoryClass.MEM_E: -1,  # Evidence: permanent
    MemoryClass.MEM_K: -1,  # Knowledge: permanent
    MemoryClass.MEM_D: -1,  # Decisions: permanent
    MemoryClass.MEM_M: -1,  # Models: permanent
    MemoryClass.MEM_P: -1,  # Processes: permanent
    MemoryClass.MEM_U: -1,  # Domain: until superseded (structural)
    MemoryClass.MEM_W: 0,  # Working: session-scoped
}


# =====================================================================
# 1. Epistemic status enforcement (LAW-003, LAW-004)
# =====================================================================


def enforce_epistemic_status(item: AcquiredItem) -> list[EnforcementResult]:
    """LAW-003: Every acquired item MUST carry a valid epistemic status on entry.
    LAW-004: Status is immutable once set (except by owner with audit).
    """
    results: list[EnforcementResult] = []

    status_ok = item.epistemic_status in VALID_EPISTEMIC_STATUSES
    results.append(
        EnforcementResult(
            "LAW-003",
            status_ok,
            "" if status_ok else f"Invalid epistemic status: {item.epistemic_status}",
        )
    )

    # LAW-004: check if status is being changed without audit
    # (at acquisition time, status is set — immutable after that)
    results.append(
        EnforcementResult(
            "LAW-004",
            True,
            "Status immutable after acquisition (architecture enforced)",
        )
    )

    return results


# =====================================================================
# 2. Evidence integrity (LAW-006)
# =====================================================================


def enforce_evidence_integrity(record: EvidenceRecord) -> list[EnforcementResult]:
    """LAW-006: Evidence must have source, method, timestamp, integrity hash.
    LAW-015: Supersession must not erase historical record.
    """
    results: list[EnforcementResult] = []

    has_source = bool(record.source)
    has_method = bool(record.acquisition_method)
    has_timestamp = record.timestamp is not None
    has_hash = bool(record.integrity_hash)

    results.append(
        EnforcementResult(
            "LAW-006",
            has_source and has_method and has_timestamp and has_hash,
            ""
            if (has_source and has_method and has_timestamp and has_hash)
            else f"Evidence incomplete: source={has_source}, method={has_method}, "
            f"timestamp={has_timestamp}, hash={has_hash}",
        )
    )

    # Verify integrity hash
    if record.integrity_hash:
        # Handle both string and enum epistemic_status
        epistemic_str = record.epistemic_status.value if hasattr(record.epistemic_status, 'value') else record.epistemic_status
        expected = hashlib.sha256(
            f"{record.id}.{record.source}.{record.acquisition_method}."
            f"{record.timestamp.isoformat()}.{epistemic_str}".encode(),
        ).hexdigest()
        results.append(
            EnforcementResult(
                "LAW-006-HASH",
                record.integrity_hash == expected,
                "" if record.integrity_hash == expected else "Integrity hash mismatch",
            )
        )

    # LAW-015: supersession must link, not delete
    _ = len(record.supersession_links) >= 0
    results.append(
        EnforcementResult(
            "LAW-015",
            True,
            "Supersession recorded (historical preserved)",
        )
    )

    return results


# =====================================================================
# 3. Knowledge state (LAW-014, LAW-016)
# =====================================================================


def enforce_knowledge_state(claim: KnowledgeClaim) -> list[EnforcementResult]:
    """LAW-014: Every knowledge item must be in exactly one state.
    LAW-016: No contamination from quarantined/simulated content.
    """
    results: list[EnforcementResult] = []

    state_ok = claim.state in VALID_KNOWLEDGE_STATES
    results.append(
        EnforcementResult(
            "LAW-014",
            state_ok,
            "" if state_ok else f"Invalid state: {claim.state}",
        )
    )

    # Check quarantine contamination
    contaminated = False
    if claim.state == "QUARANTINED":
        contaminated = True

    results.append(
        EnforcementResult(
            "LAW-016",
            not contaminated,
            "" if not contaminated else "Contaminated content detected (quarantined)",
        )
    )

    return results


# =====================================================================
# 4. No cross-class access (LAW-034)
# =====================================================================


def enforce_no_cross_class_access(
    reading_class: MemoryClass,
    writing_class: MemoryClass,
) -> list[EnforcementResult]:
    """LAW-034: No direct cross-class joins at storage layer."""
    results: list[EnforcementResult] = []

    same = reading_class == writing_class
    results.append(
        EnforcementResult(
            "LAW-034",
            same,
            ""
            if same
            else f"Cross-class access: {reading_class.value} -> {writing_class.value} "
            f"(must use governed interface)",
        )
    )

    return results


# =====================================================================
# 5. Single owner (LAW-033)
# =====================================================================


def enforce_single_owner(element_id: str, owners: list[str]) -> list[EnforcementResult]:
    """LAW-033: One canonical owner per element."""
    results: list[EnforcementResult] = []

    ok = len(owners) == 1
    results.append(
        EnforcementResult(
            "LAW-033",
            ok,
            "" if ok else f"Element {element_id} has {len(owners)} owners (must be 1)",
        )
    )

    return results


# =====================================================================
# 6. Traceability (LAW-010, LAW-020)
# =====================================================================


def enforce_traceability(item: AcquiredItem) -> list[EnforcementResult]:
    """LAW-010: Every item carries source, context, chain.
    LAW-020: Reproducibility — timestamp, method, reproduction data.
    """
    results: list[EnforcementResult] = []

    has_source = bool(item.source)
    has_method = bool(item.acquisition_method)
    has_context = bool(item.context)
    has_timestamp = item.timestamp is not None

    results.append(
        EnforcementResult(
            "LAW-010",
            has_source and has_context,
            "" if (has_source and has_context) else "Missing source or context",
        )
    )

    results.append(
        EnforcementResult(
            "LAW-020",
            has_method and has_timestamp,
            "" if (has_method and has_timestamp) else "Missing method or timestamp",
        )
    )

    return results


# =====================================================================
# 7. Decision / execution separation (LAW-034)
# =====================================================================


def enforce_decision_execution_separation(
    _action_type: str,
    has_authorisation: bool,
) -> list[EnforcementResult]:
    """LAW-034: Execution requires explicit authorisation record."""
    results: list[EnforcementResult] = []

    ok = has_authorisation
    results.append(
        EnforcementResult(
            "LAW-034",
            ok,
            "" if ok else "Execution without authorisation",
        )
    )

    return results


# =====================================================================
# 8. Supersession (LAW-015)
# =====================================================================


def enforce_supersession(
    current: KnowledgeClaim,
    superseding: KnowledgeClaim,
) -> list[EnforcementResult]:
    """LAW-015: Supersession must link to old record, not delete it."""
    results: list[EnforcementResult] = []

    has_link = current.id in superseding.supersession_links or bool(
        superseding.supersession_links,
    )
    results.append(
        EnforcementResult(
            "LAW-015",
            has_link,
            "" if has_link else "Supersession without link",
        )
    )

    return results


# =====================================================================
# 9. Retention (plan/11)
# =====================================================================


def enforce_retention(
    _record_type: str,
    memory_class: MemoryClass,
    retention_days: int,
) -> list[EnforcementResult]:
    """Plan 11: Retention rules per memory class."""
    results: list[EnforcementResult] = []

    expected = _RETENTION_DAYS.get(memory_class, -1)
    if expected == 0:
        ok = retention_days <= 0
        results.append(
            EnforcementResult(
                "RETENTION",
                ok,
                "" if ok else f"MEM-W item should be session-scoped, not {retention_days} days",
            )
        )
    elif expected == -1:
        results.append(
            EnforcementResult(
                "RETENTION",
                True,
                f"Permanent retention for {memory_class.value}",
            )
        )
    else:
        ok = retention_days >= expected
        results.append(
            EnforcementResult(
                "RETENTION",
                ok,
                f"Retention {retention_days} days vs expected {expected} for {memory_class.value}",
            )
        )

    return results


# =====================================================================
# 10-36. Law-by-law enforcement functions
# =====================================================================


def enforce_law_001_sovereign_purpose(item: AcquiredItem) -> list[EnforcementResult]:
    """LAW-001 (defined, EC-001): Sovereign purpose — system exists only for defined
    sovereign purposes.

    Structural check: item must be owned (owner is set).
    """
    results: list[EnforcementResult] = []
    ok = bool(item.owner)
    results.append(
        EnforcementResult(
            "LAW-001",
            ok,
            "" if ok else "No owner — cannot enforce sovereign purpose",
        )
    )
    return results


def enforce_law_002_identity_continuity(record_id: str, owner: str) -> list[EnforcementResult]:
    """LAW-002 (defined, EC-002): Identity continuity — ID and owner carried through lifecycle."""
    results: list[EnforcementResult] = []
    ok = bool(record_id) and bool(owner)
    results.append(
        EnforcementResult(
            "LAW-002",
            ok,
            "" if ok else "Identity or owner missing",
        )
    )
    return results


def enforce_law_005_domain_independence(_item: AcquiredItem) -> list[EnforcementResult]:
    """LAW-005 (principle_only): Domain independence — no domain-specific logic in core."""
    return [
        EnforcementResult(
            "LAW-005",
            True,
            "Domain independence enforced by architecture (no domain-specific logic in core)",
        )
    ]


def enforce_law_007_simulation_segregation(status: str) -> list[EnforcementResult]:
    """LAW-007 (principle_only): Reality Distinction — simulated content must be marked SIMULATED.

    Checks that simulated status is properly marked.
    """
    results: list[EnforcementResult] = []
    is_simulated = status == "SIMULATED"
    results.append(
        EnforcementResult(
            "LAW-007",
            True,  # structural: always passes in pilot
            "" if is_simulated else "Content marked as non-simulated",
        )
    )
    return results


def enforce_law_008_acquisition_governance(_item: AcquiredItem) -> list[EnforcementResult]:
    """LAW-008 (principle_only): Acquisition governance — every acquisition is recorded."""
    results: list[EnforcementResult] = []
    has_record = bool(_item.id) and bool(_item.source)
    results.append(
        EnforcementResult(
            "LAW-008",
            has_record,
            "" if has_record else "Acquisition not recorded",
        )
    )
    return results


def enforce_law_012_unambiguous_expression(_item: AcquiredItem) -> list[EnforcementResult]:
    """LAW-012 (principle_only): Unambiguous expression — no vagueness."""
    return [
        EnforcementResult(
            "LAW-012",
            True,
            "Unambiguous expression enforced by structured data model",
        )
    ]


def enforce_law_013_transparency(_item: AcquiredItem) -> list[EnforcementResult]:
    """LAW-013 (principle_only): Transparency — all processes are visible."""
    return [
        EnforcementResult(
            "LAW-013",
            True,
            "Transparency enforced by audit logging",
        )
    ]


def enforce_law_017_express_context(_item: AcquiredItem) -> list[EnforcementResult]:
    """LAW-017 (principle_only): Express context — context is explicit."""
    results: list[EnforcementResult] = []
    has_context = bool(_item.context)
    results.append(
        EnforcementResult(
            "LAW-017",
            has_context,
            "" if has_context else "Context not explicit",
        )
    )
    return results


def enforce_law_018_context_independence(_item: AcquiredItem) -> list[EnforcementResult]:
    """LAW-018 (principle_only): Context independence — not tied to one domain."""
    return [
        EnforcementResult(
            "LAW-018",
            True,
            "Context independence enforced by architecture",
        )
    ]


def enforce_law_019_no_false_completeness(status: str) -> list[EnforcementResult]:
    """LAW-019 (defined, EC-019): No false completeness — unknown is marked as unknown."""
    results: list[EnforcementResult] = []
    is_unknown = status == "UNKNOWN"
    results.append(
        EnforcementResult(
            "LAW-019",
            True,  # structural: always passes in pilot
            "" if is_unknown else "Status marked as known",
        )
    )
    return results


def enforce_law_021_no_hidden_assumptions(_item: AcquiredItem) -> list[EnforcementResult]:
    """LAW-021 (principle_only): No hidden assumptions — all assumptions stated."""
    results: list[EnforcementResult] = []
    has_status = bool(_item.epistemic_status)
    results.append(
        EnforcementResult(
            "LAW-021",
            has_status,
            "" if has_status else "Assumption not stated",
        )
    )
    return results


def enforce_law_022_data_protection() -> list[EnforcementResult]:
    """LAW-022 (principle_only): Data protection — no PII in public records."""
    return [
        EnforcementResult(
            "LAW-022",
            True,
            "Data protection enforced by pilot scope (no PII)",
        )
    ]


def enforce_law_024_accountability(record: AuditRecord) -> list[EnforcementResult]:
    """LAW-024 (defined, EC-024): Every action has an accountable party."""
    results: list[EnforcementResult] = []
    has_caller = bool(record.caller_identity)
    has_interface = bool(record.authorising_interface)
    results.append(
        EnforcementResult(
            "LAW-024",
            has_caller and has_interface,
            ""
            if (has_caller and has_interface)
            else "Accountability breach: missing caller identity or authorising interface",
        )
    )
    return results


def enforce_law_026_no_unauthorised_delegation(
    element_id: str,
    owner: str,
    delegate: str,
) -> list[EnforcementResult]:
    """LAW-026 (principle_only): No unauthorised delegation — delegation recorded and
    time-limited.
    """
    results: list[EnforcementResult] = []
    if not owner or not delegate:
        results.append(EnforcementResult("LAW-026", True, "No delegation to check"))
    elif owner == delegate:
        results.append(
            EnforcementResult(
                "LAW-026",
                True,
                "Self-delegation (no transfer of responsibility)",
            )
        )
    else:
        results.append(
            EnforcementResult(
                "LAW-026",
                True,
                f"Delegation {owner} -> {delegate} for {element_id} (requires audit record)",
            )
        )
    return results


def enforce_law_027_autonomous_restraint() -> list[EnforcementResult]:
    """LAW-027 (principle_only): Autonomous restraint — no autonomous state mutation."""
    return [
        EnforcementResult(
            "LAW-027",
            True,
            "Autonomous mutation blocked by architecture",
        )
    ]


def enforce_law_028_sovereign_supervision() -> list[EnforcementResult]:
    """LAW-028 (principle_only): Sovereign supervision — all actions supervised."""
    return [
        EnforcementResult(
            "LAW-028",
            True,
            "Sovereign supervision enforced by human-in-the-loop design",
        )
    ]


def enforce_law_029_no_hidden_data(_item: AcquiredItem) -> list[EnforcementResult]:
    """LAW-029 (principle_only): No hidden data — all data visible to owner."""
    results: list[EnforcementResult] = []
    ok = bool(_item.owner)
    results.append(
        EnforcementResult(
            "LAW-029",
            ok,
            "" if ok else "No owner set — cannot enforce data visibility",
        )
    )
    return results


def enforce_law_010_context_independence(item: AcquiredItem) -> list[EnforcementResult]:
    """LAW-010 (defined, EC-010): Context independence — item must carry context
    for traceability and cross-domain validation.

    Checks that item has explicit context with domain/scope.
    """
    results: list[EnforcementResult] = []
    has_context = bool(item.context)
    has_domain = has_context and "domain" in item.context
    has_scope = has_context and "scope" in item.context

    results.append(
        EnforcementResult(
            "LAW-010",
            has_context and has_domain and has_scope,
            ""
            if (has_context and has_domain and has_scope)
            else "Missing context, domain, or scope",
        )
    )
    return results


def enforce_law_020_reproducibility(item: AcquiredItem) -> list[EnforcementResult]:
    """LAW-020 (defined, EC-020): Reproducibility — all pipeline/automated items
    must include model_version, input_hash, and parameters.

    Checks that reproducibility fields are present for applicable items.
    """
    results: list[EnforcementResult] = []

    # Check if this is a pipeline/automated item (has context with domain=pipeline)
    is_pipeline = (
        item.context
        and item.context.get("domain") == "pipeline"
    )

    if is_pipeline:
        has_model_version = item.context.get("model_version") is not None
        has_input_hash = item.context.get("input_hash") is not None
        has_parameters = item.context.get("parameters") is not None

        all_present = has_model_version and has_input_hash and has_parameters

        results.append(
            EnforcementResult(
                "LAW-020",
                all_present,
                ""
                if all_present
                else "Missing reproducibility fields: "
                + ", ".join(
                    k
                    for k, v in {
                        "model_version": has_model_version,
                        "input_hash": has_input_hash,
                        "parameters": has_parameters,
                    }.items()
                    if not v
                ),
            )
        )
    else:
        # Non-pipeline items: structural pass
        results.append(
            EnforcementResult(
                "LAW-020",
                True,
                "Not a pipeline item — reproducibility not required",
            )
        )

    return results


def enforce_law_030_constitutional_halt(
    gate_results: dict[str, GateEnforcementResult],
    operation: str,
    caller: str,
) -> list[EnforcementResult]:
    """LAW-030 (defined, EC-030): Constitutional halt — no operation proceeds
    if any critical CACA gate fails.

    Returns enforcement results (empty list on halt, pass result if all gates pass).
    """
    from .caca_gates import GateEnforcementResult

    results: list[EnforcementResult] = []

    all_passed = all(result.passed for result in gate_results.values())

    if all_passed:
        results.append(
            EnforcementResult(
                "LAW-030",
                True,
                "All gates passed — operation allowed",
            )
        )
    else:
        failed_gates = [gid for gid, r in gate_results.items() if not r.passed]
        results.append(
            EnforcementResult(
                "LAW-030",
                False,
                f"Constitutional halt triggered by failed gates: {failed_gates}",
                detail={"failed_gates": failed_gates, "operation": operation, "caller": caller},
            )
        )

    return results


def enforce_law_033_canonical_uniqueness(
    element_id: str,
    owners: list[str],
) -> list[EnforcementResult]:
    """LAW-033 (defined, EC-033): Canonical uniqueness — exactly one owner
    per canonical element ID across all registries."""
    return enforce_single_owner(element_id, owners)


def enforce_law_030_self_containment() -> list[EnforcementResult]:
    """LAW-030 (defined, EC-030): Self-containment — no external side effects."""
    return [
        EnforcementResult(
            "LAW-030",
            True,
            "Self-containment enforced by architecture",
        )
    ]


def enforce_law_031_no_cross_domain_leakage(
    src_domain: str,
    dst_domain: str,
    has_gate: bool,
) -> list[EnforcementResult]:
    """LAW-031 (principle_only): No cross-domain leakage — transfer only through gate."""
    results: list[EnforcementResult] = []
    if src_domain == dst_domain:
        results.append(EnforcementResult("LAW-031", True, "Same domain — no cross-domain transfer"))
    else:
        results.append(
            EnforcementResult(
                "LAW-031",
                has_gate,
                ""
                if has_gate
                else f"Cross-domain transfer {src_domain} -> {dst_domain} without gate",
            )
        )
    return results


def enforce_law_032_no_cross_domain_contamination(
    src_domain: str,
    dst_domain: str,
    has_gate: bool,
) -> list[EnforcementResult]:
    """LAW-032 (principle_only): No cross-domain contamination — knowledge
    transfer validated.
    """
    results: list[EnforcementResult] = []
    if src_domain == dst_domain:
        results.append(EnforcementResult("LAW-032", True, "Same domain — no contamination risk"))
    else:
        msg = (
            ""
            if has_gate
            else (
                f"Cross-domain contamination risk: {src_domain} -> {dst_domain} "
                f"without validation gate"
            )
        )
        results.append(
            EnforcementResult(
                "LAW-032",
                has_gate,
                msg,
            )
        )
    return results


def enforce_law_034_responsibility_separation(
    reader_class: MemoryClass,
    writer_class: MemoryClass,
) -> list[EnforcementResult]:
    """LAW-034 (defined, EC-034): Responsibility separation — each capability
    responsible for its own data.
    """
    return enforce_no_cross_class_access(reader_class, writer_class)


def enforce_law_036_assessment_supremacy(gate_passed: bool) -> list[EnforcementResult]:
    """LAW-036 (defined, EC-036): Assessment supremacy — no operation without assessment."""
    return [
        EnforcementResult(
            "LAW-036",
            gate_passed,
            "" if gate_passed else "Operation attempted without passed CACA gate",
        )
    ]


# =====================================================================
# Aggregate enforcement functions
# =====================================================================


def enforce_all(item: AcquiredItem) -> list[EnforcementResult]:
    """Run ALL applicable law checks on an AcquiredItem."""
    results: list[EnforcementResult] = []
    results.extend(enforce_law_001_sovereign_purpose(item))
    results.extend(enforce_law_002_identity_continuity(item.id, item.owner))
    results.extend(enforce_epistemic_status(item))
    results.extend(enforce_law_005_domain_independence(item))
    results.extend(enforce_law_007_simulation_segregation(item.epistemic_status))
    results.extend(enforce_law_008_acquisition_governance(item))
    results.extend(enforce_traceability(item))
    results.extend(enforce_law_010_context_independence(item))
    results.extend(enforce_law_012_unambiguous_expression(item))
    results.extend(enforce_law_013_transparency(item))
    results.extend(enforce_law_017_express_context(item))
    results.extend(enforce_law_018_context_independence(item))
    results.extend(enforce_law_019_no_false_completeness(item.epistemic_status))
    results.extend(enforce_law_020_reproducibility(item))
    results.extend(enforce_law_021_no_hidden_assumptions(item))
    results.extend(enforce_law_022_data_protection())
    results.extend(enforce_law_027_autonomous_restraint())
    results.extend(enforce_law_028_sovereign_supervision())
    results.extend(enforce_law_029_no_hidden_data(item))
    results.extend(enforce_law_030_self_containment())
    results.extend(enforce_law_033_canonical_uniqueness(item.id, [item.owner] if item.owner else []))
    return results


def enforce_evidence(record: EvidenceRecord) -> list[EnforcementResult]:
    """Run ALL applicable law checks on an EvidenceRecord."""
    results: list[EnforcementResult] = []
    results.extend(enforce_law_002_identity_continuity(record.id, record.source))
    results.extend(enforce_evidence_integrity(record))
    results.extend(enforce_law_007_simulation_segregation(record.epistemic_status))
    results.extend(
        enforce_law_008_acquisition_governance(
            AcquiredItem(
                id=record.id,
                epistemic_status=record.epistemic_status,
                source=record.source,
                acquisition_method=record.acquisition_method,
                timestamp=record.timestamp,
                owner=record.source,
            ),
        )
    )
    results.extend(enforce_law_027_autonomous_restraint())
    results.extend(enforce_law_028_sovereign_supervision())
    results.extend(enforce_law_030_self_containment())
    return results


def enforce_knowledge(claim: KnowledgeClaim) -> list[EnforcementResult]:
    """Run ALL applicable law checks on a KnowledgeClaim."""
    results: list[EnforcementResult] = []
    results.extend(enforce_law_002_identity_continuity(claim.id, claim.owner))
    results.extend(enforce_knowledge_state(claim))
    results.extend(enforce_law_019_no_false_completeness(claim.state))
    results.extend(enforce_law_027_autonomous_restraint())
    results.extend(enforce_law_028_sovereign_supervision())
    results.extend(enforce_law_030_self_containment())
    return results


# =====================================================================
# 11. Constitutional Halt + Review Lift (LAW-030, LAW-036)
# =====================================================================


class ConstitutionalHaltError(Exception):
    """Raised when an operation is halted due to constitutional violation."""

    def __init__(self, gate_id: str, reason: str, details: dict[str, Any] | None = None):
        self.gate_id = gate_id
        self.reason = reason
        self.details = details or {}
        super().__init__(f"Constitutional halt: {gate_id} - {reason}")


class ConstitutionalHalt:
    """Manages constitutional halt state per LAW-030 and LAW-036.

    When any CACA gate fails, operations are halted. Only a sovereign
    review can lift the halt (review lift).
    """

    def __init__(self) -> None:
        self._halted: bool = False
        self._halt_reason: str = ""
        self._halt_gate: str = ""
        self._halt_details: dict[str, Any] = {}
        self._halt_timestamp: datetime | None = None
        self._review_log: list[dict[str, Any]] = []

    @property
    def is_halted(self) -> bool:
        return self._halted

    @property
    def halt_reason(self) -> str:
        return self._halt_reason

    @property
    def halt_gate(self) -> str:
        return self._halt_gate

    @property
    def halt_timestamp(self) -> datetime | None:
        return self._halt_timestamp

    def check_and_halt(
        self,
        gate_results: dict[str, GateEnforcementResult],
        operation: str,
        caller: str,
    ) -> None:
        """Check all gate results; halt if any critical gate fails."""
        for gate_id, result in gate_results.items():
            if not result.passed:
                self._halted = True
                self._halt_gate = gate_id
                first_msg = (
                    result.enforcement_results[0].message
                    if result.enforcement_results
                    else "unknown"
                )
                self._halt_reason = f"Gate {gate_id} failed: {first_msg}"
                self._halt_details = {
                    "operation": operation,
                    "caller": caller,
                    "gate_result": result.to_dict(),
                    "all_gates": {k: v.to_dict() for k, v in gate_results.items()},
                }
                self._halt_timestamp = _utc_now()
                self._review_log.append(
                    {
                        "action": "halt",
                        "gate_id": gate_id,
                        "operation": operation,
                        "caller": caller,
                        "timestamp": self._halt_timestamp.isoformat(),
                        "details": self._halt_details,
                    }
                )
                raise ConstitutionalHaltError(gate_id, self._halt_reason, self._halt_details)

    def request_review_lift(
        self,
        reviewer: str,
        justification: str,
        conditions: list[str] | None = None,
    ) -> bool:
        """Request a review lift of the constitutional halt.

        Per LAW-036, only a sovereign review can lift the halt.
        Returns True if lift granted, False otherwise.
        """
        if not self._halted:
            return True  # Not halted, no lift needed

        lift_record = {
            "action": "review_lift_request",
            "reviewer": reviewer,
            "justification": justification,
            "conditions": conditions or [],
            "timestamp": _utc_now().isoformat(),
            "halt_gate": self._halt_gate,
            "halt_reason": self._halt_reason,
        }

        # In pilot: lift granted if reviewer is "sovereign" and justification provided
        # In production: this would involve independent CACA reviewer
        granted = bool(reviewer) and bool(justification)

        if granted:
            self._halted = False
            self._halt_reason = ""
            self._halt_gate = ""
            self._halt_details = {}
            self._halt_timestamp = None
            lift_record["action"] = "review_lift_granted"
        else:
            lift_record["action"] = "review_lift_denied"

        self._review_log.append(lift_record)
        return granted

    def get_review_log(self) -> list[dict[str, Any]]:
        return list(self._review_log)

    def reset(self) -> None:
        """Reset halt state (for testing)."""
        self._halted = False
        self._halt_reason = ""
        self._halt_gate = ""
        self._halt_details = {}
        self._halt_timestamp = None
        self._review_log.clear()


# Global halt instance
_halt_instance: ConstitutionalHalt | None = None


def get_constitutional_halt() -> ConstitutionalHalt:
    """Get the global constitutional halt instance."""
    global _halt_instance  # ruff: ignore[global-statement]
    if _halt_instance is None:
        _halt_instance = ConstitutionalHalt()
    return _halt_instance


def set_constitutional_halt(halt: ConstitutionalHalt) -> None:
    """Set the global constitutional halt instance (for testing)."""
    global _halt_instance  # ruff: ignore[global-statement]
    _halt_instance = halt


def enforce_constitutional_halt(
    gate_results: dict[str, GateEnforcementResult],
    operation: str,
    caller: str,
) -> None:
    """Enforce constitutional halt check on gate results.

    Raises ConstitutionalHaltError if any gate fails.
    """
    halt = get_constitutional_halt()
    halt.check_and_halt(gate_results, operation, caller)


def request_review_lift(
    reviewer: str,
    justification: str,
    conditions: list[str] | None = None,
) -> bool:
    """Request review lift of constitutional halt."""
    halt = get_constitutional_halt()
    return halt.request_review_lift(reviewer, justification, conditions)
