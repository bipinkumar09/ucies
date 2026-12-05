"""UCIES pilot enforcement predicates.

The registry currently marks all laws as draft-defined or principle-only and
the registry itself as adoption-pending. ``predicate_passed`` reports the raw
local condition; ``candidate_passed`` is exposed only for mapped partial or
internal controls. ``passed`` requires a verified implementation and adopted
law plus registry. These checks are not a production authorization.
The aggregate helpers run the checks implemented for their input type; they do
not claim complete coverage of every law.
"""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping

from .models import (
    AcquiredItem,
    EvidenceRecord,
    KnowledgeClaim,
    AuditRecord,
    MemoryClass,
    VALID_EPISTEMIC_STATUSES,
    VALID_KNOWLEDGE_STATES,
    LEGAL_TRANSITIONS,
    _freeze_json,
    _thaw_json,
)
from .gates import CACAGate
from datetime import datetime, timezone
from typing import List, Optional, Dict, Tuple

# Kept in sync with registry/laws.yaml by scripts/validate_registries.py.  The
# runtime library is installable without repository files, so it cannot safely
# discover policy state from a checkout-relative path.
_LAW_REGISTRY_ADOPTION_STATUS = "partially-specified; adoption-pending"
_INTERNAL_CONTROL_IDS = frozenset({"LAW-006-HASH", "RETENTION"})
_LAW_REGISTRY_STATUS: Mapping[str, str] = MappingProxyType({
    "LAW-001": "principle_only", "LAW-002": "principle_only", "LAW-003": "defined",
    "LAW-004": "principle_only", "LAW-005": "principle_only", "LAW-006": "defined",
    "LAW-007": "defined", "LAW-008": "principle_only", "LAW-009": "principle_only",
    "LAW-010": "defined", "LAW-011": "principle_only", "LAW-012": "principle_only",
    "LAW-013": "principle_only", "LAW-014": "principle_only", "LAW-015": "defined",
    "LAW-016": "defined", "LAW-017": "principle_only", "LAW-018": "principle_only",
    "LAW-019": "defined", "LAW-020": "defined", "LAW-021": "defined",
    "LAW-022": "principle_only", "LAW-023": "principle_only", "LAW-024": "defined",
    "LAW-025": "principle_only", "LAW-026": "principle_only", "LAW-027": "principle_only",
    "LAW-028": "principle_only", "LAW-029": "principle_only", "LAW-030": "defined",
    "LAW-031": "principle_only", "LAW-032": "principle_only", "LAW-033": "defined",
    "LAW-034": "defined", "LAW-035": "defined", "LAW-036": "defined",
})
_LAW_IMPLEMENTATION_STATUS: Mapping[str, str] = MappingProxyType({
    "LAW-001": "not_implemented", "LAW-002": "not_implemented", "LAW-003": "partial",
    "LAW-004": "not_implemented", "LAW-005": "not_implemented", "LAW-006": "partial",
    "LAW-007": "not_implemented", "LAW-008": "not_implemented", "LAW-009": "not_implemented",
    "LAW-010": "partial", "LAW-011": "not_implemented", "LAW-012": "not_implemented",
    "LAW-013": "not_implemented", "LAW-014": "not_implemented", "LAW-015": "not_implemented",
    "LAW-016": "not_implemented", "LAW-017": "not_implemented", "LAW-018": "not_implemented",
    "LAW-019": "not_implemented", "LAW-020": "not_implemented", "LAW-021": "not_implemented",
    "LAW-022": "not_implemented", "LAW-023": "not_implemented", "LAW-024": "not_implemented",
    "LAW-025": "not_implemented", "LAW-026": "not_implemented", "LAW-027": "not_implemented",
    "LAW-028": "not_implemented", "LAW-029": "not_implemented", "LAW-030": "not_implemented",
    "LAW-031": "not_implemented", "LAW-032": "not_implemented", "LAW-033": "not_implemented",
    "LAW-034": "not_implemented", "LAW-035": "not_implemented", "LAW-036": "not_implemented",
})

# =====================================================================
# Result type
# =====================================================================


@dataclass(frozen=True, slots=True, init=False)
class EnforcementResult:
    """Outcome of a predicate, its implementation coverage, and policy status."""

    law_id: str
    passed: bool
    predicate_passed: bool
    candidate_passed: bool
    registry_status: str
    implementation_status: str
    registry_adoption_status: str
    message: str
    detail: Mapping[str, Any]

    def __init__(
        self,
        law_id: str,
        passed: bool,
        message: str = "",
        detail: Optional[dict] = None,
        implementation_status: Optional[str] = None,
    ) -> None:
        if not isinstance(law_id, str) or not law_id.strip() or law_id != law_id.strip():
            raise ValueError("law/control ID must be a non-empty string")
        if not isinstance(passed, bool):
            raise ValueError("predicate result must be a bool")
        if not isinstance(message, str):
            raise ValueError("enforcement message must be a string")
        if detail is not None and not isinstance(detail, dict):
            raise ValueError("enforcement detail must be a JSON object")
        if implementation_status is not None and not isinstance(implementation_status, str):
            raise ValueError("implementation status must be a string")
        registered_law = law_id in _LAW_REGISTRY_STATUS
        known_internal_control = law_id in _INTERNAL_CONTROL_IDS
        if not registered_law and not known_internal_control:
            if implementation_status not in (None, "not_implemented"):
                raise ValueError("unregistered law/control IDs cannot be promoted to an implemented status")
            implementation = "not_implemented"
        else:
            implementation = implementation_status if implementation_status is not None else _LAW_IMPLEMENTATION_STATUS.get(
                law_id, "internal_control"
            )
        if not isinstance(implementation, str) or implementation not in {
            "not_implemented", "partial", "verified", "internal_control"
        }:
            raise ValueError(f"invalid implementation status: {implementation}")
        if registered_law:
            baseline = _LAW_IMPLEMENTATION_STATUS[law_id]
            status_rank = {"not_implemented": 0, "partial": 1, "verified": 2}
            if implementation not in status_rank or status_rank[implementation] > status_rank[baseline]:
                raise ValueError(
                    f"implementation status for {law_id} cannot exceed the registered baseline {baseline}"
                )
        elif known_internal_control and implementation != "internal_control":
            raise ValueError("internal-control status is fixed by the runtime registry")
        registry_status = _LAW_REGISTRY_STATUS.get(law_id, "not_a_registry_law")
        # A raw predicate for an unimplemented control is not a candidate pass.
        candidate_passed = (registered_law or known_internal_control) and passed and implementation in {
            "partial", "verified", "internal_control"
        }
        # A law passes only after registry adoption and control verification.
        operative_passed = (
            candidate_passed
            and implementation == "verified"
            and registry_status == "adopted"
            and _LAW_REGISTRY_ADOPTION_STATUS == "adopted"
        )
        object.__setattr__(self, "law_id", law_id)
        object.__setattr__(self, "passed", operative_passed)
        object.__setattr__(self, "predicate_passed", passed)
        object.__setattr__(self, "candidate_passed", candidate_passed)
        object.__setattr__(self, "registry_status", registry_status)
        object.__setattr__(self, "implementation_status", implementation)
        object.__setattr__(self, "registry_adoption_status", _LAW_REGISTRY_ADOPTION_STATUS)
        object.__setattr__(self, "message", message)
        object.__setattr__(self, "detail", _freeze_json(detail or {}))

    def to_dict(self) -> dict:
        return {
            "law": self.law_id,
            "passed": self.passed,
            "predicate_passed": self.predicate_passed,
            "candidate_passed": self.candidate_passed,
            "registry_status": self.registry_status,
            "implementation_status": self.implementation_status,
            "registry_adoption_status": self.registry_adoption_status,
            "message": self.message,
            "detail": _thaw_json(self.detail),
        }

    def __repr__(self) -> str:
        if self.passed:
            status = "PASS"
        elif self.candidate_passed:
            status = "CANDIDATE_PASS"
        elif self.predicate_passed and self.implementation_status == "not_implemented":
            status = "NOT_IMPLEMENTED"
        else:
            status = "FAIL"
        return f"EnforcementResult({self.law_id}: {status})"


# =====================================================================
# Retention map (plan/09, plan/11)
# =====================================================================

# -1 = permanent, 0 = session-scoped, positive = days
_RETENTION_DAYS: Dict[MemoryClass, int] = {
    MemoryClass.MEM_E: -1,   # Evidence: permanent
    MemoryClass.MEM_K: -1,   # Knowledge: permanent
    MemoryClass.MEM_D: -1,   # Decisions: permanent
    MemoryClass.MEM_M: -1,   # Models: permanent
    MemoryClass.MEM_P: -1,   # Processes: permanent
    MemoryClass.MEM_U: -1,   # Domain: until superseded (structural)
    MemoryClass.MEM_W: 0,    # Working: session-scoped
}


# =====================================================================
# 1. Epistemic status enforcement (LAW-003, LAW-004)
# =====================================================================


def enforce_epistemic_status(item: AcquiredItem) -> List[EnforcementResult]:
    """LAW-003: Every acquired item MUST carry a valid epistemic status on entry.
    LAW-004: Status is immutable once set (except by owner with audit).
    """
    results: List[EnforcementResult] = []

    status_ok = (
        isinstance(item.epistemic_status, str)
        and item.epistemic_status in VALID_EPISTEMIC_STATUSES
    )
    results.append(EnforcementResult(
        "LAW-003",
        status_ok,
        "" if status_ok else f"Invalid epistemic status: {item.epistemic_status}",
    ))

    # LAW-004: check if status is being changed without audit
    # (at acquisition time, status is set — immutable after that)
    results.append(EnforcementResult(
        "CONTROL-STATUS-IMMUTABILITY",
        True,
        "Status immutable after acquisition (architecture enforced)",
    ))

    return results


# =====================================================================
# 2. Evidence integrity (LAW-006)
# =====================================================================


def enforce_evidence_integrity(record: EvidenceRecord) -> List[EnforcementResult]:
    """LAW-006: Evidence must have source, method, timestamp, integrity hash.
    LAW-015: Supersession must not erase historical record.
    """
    results: List[EnforcementResult] = []

    has_source = isinstance(record.source, str) and bool(record.source.strip())
    has_method = isinstance(record.acquisition_method, str) and bool(record.acquisition_method.strip())
    has_timestamp = (
        isinstance(record.timestamp, datetime)
        and record.timestamp.tzinfo is not None
        and record.timestamp.utcoffset() is not None
    )
    has_hash = isinstance(record.integrity_hash, str) and bool(record.integrity_hash.strip())
    try:
        hash_matches = has_hash and record.integrity_hash == record.calculate_integrity_hash()
    except (AttributeError, TypeError, ValueError, OverflowError):
        hash_matches = False
    valid_record, validation_errors = record.validate()

    results.append(EnforcementResult(
        "LAW-006",
        valid_record and has_source and has_method and has_timestamp and has_hash and hash_matches,
        "" if (valid_record and has_source and has_method and has_timestamp and has_hash and hash_matches)
        else f"Evidence incomplete: source={has_source}, method={has_method}, "
             f"timestamp={has_timestamp}, hash={has_hash}; validation={validation_errors}",
    ))

    # Verify every field covered by the versioned canonical evidence digest.
    results.append(EnforcementResult(
        "LAW-006-HASH",
        hash_matches,
        "" if hash_matches else "Integrity hash mismatch",
    ))

    # A record object cannot prove that prior versions are durable/retrievable.
    results.append(EnforcementResult(
        "LAW-015",
        False,
        "Append-only historical retention cannot be verified by the in-memory model",
    ))

    return results


# =====================================================================
# 3. Knowledge state (LAW-014, LAW-016)
# =====================================================================


def enforce_knowledge_state(claim: KnowledgeClaim) -> List[EnforcementResult]:
    """LAW-014: Every knowledge item must be in exactly one state.
    LAW-016: No contamination from quarantined/simulated content.
    """
    results: List[EnforcementResult] = []

    state_ok = isinstance(claim.state, str) and claim.state in VALID_KNOWLEDGE_STATES
    results.append(EnforcementResult(
        "LAW-014",
        state_ok,
        "" if state_ok else f"Invalid state: {claim.state}",
    ))

    # State alone cannot establish that the linked evidence is free of
    # quarantined or simulated material. Fail closed until evidence is supplied.
    results.append(EnforcementResult(
        "LAW-016",
        False,
        "Knowledge state alone cannot establish evidence is free of quarantined or simulated content",
    ))

    return results


# =====================================================================
# 4. No cross-class access (LAW-034)
# =====================================================================


def enforce_no_cross_class_access(
    reading_class: MemoryClass, writing_class: MemoryClass
) -> List[EnforcementResult]:
    """Legacy memory-class comparison; it does not verify LAW-034 storage authorization."""
    valid_classes = isinstance(reading_class, MemoryClass) and isinstance(writing_class, MemoryClass)
    same = valid_classes and reading_class == writing_class
    return [EnforcementResult(
        "CONTROL-SAME-CLASS-ACCESS",
        bool(same),
        "" if same else (
            f"Cross-class access: {reading_class.value} -> {writing_class.value} "
            "(must use governed interface)"
            if valid_classes
            else "Reading and writing classes must be registered MemoryClass values"
        ),
    )]


# =====================================================================
# 5. Single owner (LAW-033)
# =====================================================================


def enforce_single_owner(element_id: str, owners: List[str]) -> List[EnforcementResult]:
    """Legacy ownership-count check; canonical law/control mapping is unresolved."""
    results: List[EnforcementResult] = []
    valid_owner_list = isinstance(owners, (list, tuple)) and all(
        isinstance(owner, str) and bool(owner.strip()) for owner in owners
    )
    ok = (
        isinstance(element_id, str)
        and bool(element_id.strip())
        and valid_owner_list
        and len(owners) == 1
    )
    results.append(EnforcementResult(
        "CONTROL-SINGLE-OWNER",
        ok,
        "" if ok else "Element ID and exactly one non-empty owner are required",
    ))

    return results


# =====================================================================
# 6. Traceability (LAW-010, LAW-020)
# =====================================================================


def enforce_traceability(item: AcquiredItem) -> List[EnforcementResult]:
    """LAW-010: Every item carries source, context, chain.
    LAW-020: Reproducibility — timestamp, method, reproduction data.
    """
    results: List[EnforcementResult] = []

    has_source = isinstance(item.source, str) and bool(item.source.strip())
    has_method = isinstance(item.acquisition_method, str) and bool(item.acquisition_method.strip())
    has_context = isinstance(item.context, Mapping) and all(
        isinstance(item.context.get(key), str) and bool(item.context[key].strip())
        for key in ("domain", "scope", "classification")
    )
    has_timestamp = (
        isinstance(item.timestamp, datetime)
        and item.timestamp.tzinfo is not None
        and item.timestamp.utcoffset() is not None
    )

    results.append(EnforcementResult(
        "LAW-010",
        has_source and has_context,
        "" if (has_source and has_context) else "Missing source or context",
    ))

    results.append(EnforcementResult(
        "LAW-020",
        has_method and has_timestamp,
        "Method and timestamp are present; this does not establish a reproducible pipeline record"
        if (has_method and has_timestamp) else "Missing method or timestamp",
    ))

    return results


# =====================================================================
# 7. Decision / execution separation (canonical law/control mapping pending)
# =====================================================================


def enforce_decision_execution_separation(
    action_type: str, has_authorisation: bool
) -> List[EnforcementResult]:
    """Local execution guard; its canonical law/control mapping is unresolved."""
    valid_action = isinstance(action_type, str) and bool(action_type.strip())
    valid_authorisation = isinstance(has_authorisation, bool)
    ok = valid_action and valid_authorisation and has_authorisation
    return [EnforcementResult(
        "CONTROL-DECISION-EXECUTION",
        ok,
        "" if ok else "Execution requires a non-empty action type and boolean authorisation; no registered control mapping exists",
    )]


# =====================================================================
# 8. Supersession (LAW-015)
# =====================================================================


def enforce_supersession(
    current: KnowledgeClaim, superseding: KnowledgeClaim
) -> List[EnforcementResult]:
    """LAW-015: Supersession must link to old record, not delete it."""
    results: List[EnforcementResult] = []

    has_link = current.id in superseding.supersession_links
    results.append(EnforcementResult(
        "CONTROL-SUPERSESSION-LINK",
        has_link,
        "Exact predecessor link present; durable historical retention is not verified"
        if has_link else "Supersession without link",
    ))

    return results


# =====================================================================
# 9. Retention (plan/11)
# =====================================================================


def enforce_retention(
    record_type: str, memory_class: MemoryClass, retention_days: int
) -> List[EnforcementResult]:
    """Plan 11: Retention rules per memory class."""
    valid_input = (
        isinstance(record_type, str)
        and bool(record_type.strip())
        and isinstance(memory_class, MemoryClass)
        and isinstance(retention_days, int)
        and not isinstance(retention_days, bool)
        and retention_days >= -1
    )
    expected = _RETENTION_DAYS.get(memory_class) if isinstance(memory_class, MemoryClass) else None
    ok = valid_input and retention_days == expected
    if not valid_input:
        message = "Retention requires a record type, registered memory class, and integer day value"
    elif ok and expected == -1:
        message = f"Permanent retention for {memory_class.value}"
    elif ok and expected == 0:
        message = f"Session-scoped retention for {memory_class.value}"
    else:
        message = (
            f"Retention {retention_days} days does not match configured value "
            f"{expected} for {memory_class.value}"
        )
    return [EnforcementResult("RETENTION", bool(ok), message)]


# =====================================================================
# 10-36. Law-by-law enforcement functions
# =====================================================================


def enforce_law_001_sovereign_purpose(item: AcquiredItem) -> List[EnforcementResult]:
    """Legacy owner-presence check; canonical LAW-001 mapping is unresolved.
    
    Structural check: item must be owned (owner is set).
    """
    results: List[EnforcementResult] = []
    ok = isinstance(item.owner, str) and bool(item.owner.strip())
    results.append(EnforcementResult(
        "CONTROL-OWNER-PRESENCE",
        ok,
        "" if ok else "No owner — cannot enforce sovereign purpose",
    ))
    return results


def enforce_law_002_identity_continuity(record_id: str, owner: str) -> List[EnforcementResult]:
    """Legacy identity-presence check; canonical LAW-002 mapping is unresolved."""
    results: List[EnforcementResult] = []
    ok = (
        isinstance(record_id, str) and bool(record_id.strip())
        and isinstance(owner, str) and bool(owner.strip())
    )
    results.append(EnforcementResult(
        "CONTROL-IDENTITY-PRESENCE",
        ok,
        "" if ok else "Identity or owner missing",
    ))
    return results


def enforce_law_005_domain_independence(item: AcquiredItem) -> List[EnforcementResult]:
    """Legacy domain-independence check; canonical LAW-005 mapping is unresolved."""
    return [EnforcementResult(
        "CONTROL-DOMAIN-INDEPENDENCE",
        False,
        "Cannot verify domain independence from an acquired item; architecture review is required",
    )]


def enforce_law_007_simulation_segregation(status: str) -> List[EnforcementResult]:
    """LAW-007 (principle_only): Reality Distinction — simulated content must be marked SIMULATED.
    
    Checks that simulated status is properly marked.
    """
    results: List[EnforcementResult] = []
    results.append(EnforcementResult(
        "LAW-007",
        False,
        "Status alone cannot establish whether content is simulated; provenance evidence is required",
    ))
    return results


def enforce_law_008_acquisition_governance(item: AcquiredItem) -> List[EnforcementResult]:
    """Legacy acquisition-metadata check; canonical LAW-008 mapping is unresolved."""
    results: List[EnforcementResult] = []
    has_record = (
        isinstance(item.id, str) and bool(item.id.strip())
        and isinstance(item.source, str) and bool(item.source.strip())
    )
    results.append(EnforcementResult(
        "CONTROL-ACQUISITION-METADATA",
        has_record,
        "" if has_record else "Acquisition not recorded",
    ))
    return results


def enforce_law_012_unambiguous_expression(item: AcquiredItem) -> List[EnforcementResult]:
    """Legacy expression check; canonical LAW-012 mapping is unresolved."""
    return [EnforcementResult(
        "CONTROL-UNAMBIGUOUS-EXPRESSION",
        False,
        "Cannot verify unambiguous expression from the structured data model alone",
    )]


def enforce_law_013_transparency(item: AcquiredItem) -> List[EnforcementResult]:
    """Legacy transparency check; canonical LAW-013 mapping is unresolved."""
    return [EnforcementResult(
        "CONTROL-TRANSPARENCY",
        False,
        "Audit visibility cannot be established from this item; audit evidence is required",
    )]


def enforce_law_017_express_context(item: AcquiredItem) -> List[EnforcementResult]:
    """Legacy context-presence check; canonical LAW-017 mapping is unresolved."""
    results: List[EnforcementResult] = []
    has_context = bool(item.context)
    results.append(EnforcementResult(
        "CONTROL-CONTEXT-PRESENCE",
        has_context,
        "" if has_context else "Context not explicit",
    ))
    return results


def enforce_law_018_context_independence(item: AcquiredItem) -> List[EnforcementResult]:
    """Legacy context-independence check; canonical LAW-018 mapping is unresolved."""
    return [EnforcementResult(
        "CONTROL-CONTEXT-INDEPENDENCE",
        False,
        "Cannot verify context independence from an acquired item; architecture review is required",
    )]


def enforce_law_019_no_false_completeness(status: str) -> List[EnforcementResult]:
    """Legacy completeness-label check; canonical LAW-019 mapping is unresolved."""
    results: List[EnforcementResult] = []
    results.append(EnforcementResult(
        "CONTROL-COMPLETENESS-LABEL",
        False,
        "A status label alone cannot establish completeness; source and coverage evidence are required",
    ))
    return results


def enforce_law_021_no_hidden_assumptions(item: AcquiredItem) -> List[EnforcementResult]:
    """Legacy status-presence check; canonical LAW-021 mapping is unresolved."""
    results: List[EnforcementResult] = []
    has_status = bool(item.epistemic_status)
    results.append(EnforcementResult(
        "CONTROL-STATUS-PRESENCE",
        has_status,
        "" if has_status else "Assumption not stated",
    ))
    return results


def enforce_law_022_data_protection() -> List[EnforcementResult]:
    """Legacy data-protection check; canonical LAW-022 mapping is unresolved."""
    return [EnforcementResult(
        "CONTROL-DATA-PROTECTION",
        False,
        "No data or processing context was supplied to verify data protection",
    )]


def enforce_law_024_accountability(record: AuditRecord) -> List[EnforcementResult]:
    """Check presence only; no verified principal binding is available here."""
    has_caller = isinstance(record.caller_identity, str) and bool(record.caller_identity.strip())
    has_interface = isinstance(record.authorising_interface, str) and bool(record.authorising_interface.strip())
    return [EnforcementResult(
        "LAW-024",
        False,
        "Caller/interface presence is not verified identity or authority evidence; principal binding is not implemented"
        if has_caller and has_interface
        else "Accountability evidence is missing caller identity or authorising interface",
    )]


def enforce_law_026_no_unauthorised_delegation(
    element_id: str, owner: str, delegate: str
) -> List[EnforcementResult]:
    """Legacy delegation check; canonical LAW-026 mapping is unresolved."""
    results: List[EnforcementResult] = []
    if not isinstance(element_id, str) or not element_id.strip() or not isinstance(owner, str) or not owner.strip() or not isinstance(delegate, str) or not delegate.strip():
        results.append(EnforcementResult("CONTROL-DELEGATION", False, "Element ID, owner, and delegate are required to verify delegation"))
    elif owner == delegate:
        results.append(EnforcementResult(
            "CONTROL-DELEGATION",
            True,
            "Self-delegation (no transfer of responsibility)",
        ))
    else:
        results.append(EnforcementResult(
            "CONTROL-DELEGATION",
            False,
            f"Delegation {owner} -> {delegate} for {element_id} cannot pass without verifiable authorization and audit evidence",
        ))
    return results


def enforce_law_027_autonomous_restraint() -> List[EnforcementResult]:
    """Legacy autonomous-mutation check; canonical LAW-027 mapping is unresolved."""
    return [EnforcementResult(
        "CONTROL-AUTONOMOUS-RESTRAINT",
        False,
        "Autonomous mutation controls are not verifiable from this call; runtime control evidence is required",
    )]


def enforce_law_028_sovereign_supervision() -> List[EnforcementResult]:
    """Legacy supervision check; canonical LAW-028 mapping is unresolved."""
    return [EnforcementResult(
        "CONTROL-SUPERVISION",
        False,
        "Supervision cannot be verified from this call; reviewer and execution evidence are required",
    )]


def enforce_law_029_no_hidden_data(item: AcquiredItem) -> List[EnforcementResult]:
    """Legacy owner-presence check; canonical LAW-029 mapping is unresolved."""
    results: List[EnforcementResult] = []
    ok = isinstance(item.owner, str) and bool(item.owner.strip())
    results.append(EnforcementResult(
        "CONTROL-DATA-OWNER",
        ok,
        "" if ok else "No owner set — cannot enforce data visibility",
    ))
    return results


def enforce_law_030_self_containment() -> List[EnforcementResult]:
    """Legacy self-containment check; canonical LAW-030 mapping is unresolved."""
    return [EnforcementResult(
        "CONTROL-SELF-CONTAINMENT",
        False,
        "External side effects cannot be assessed without an execution context",
    )]


def enforce_law_031_no_cross_domain_leakage(
    src_domain: str, dst_domain: str, has_gate: bool
) -> List[EnforcementResult]:
    """Legacy cross-domain gate check; canonical LAW-031 mapping is unresolved."""
    results: List[EnforcementResult] = []
    valid_domains = (
        isinstance(src_domain, str) and bool(src_domain.strip())
        and isinstance(dst_domain, str) and bool(dst_domain.strip())
        and type(has_gate) is bool
    )
    if not valid_domains:
        results.append(EnforcementResult("CONTROL-CROSS-DOMAIN-LEAKAGE", False, "Non-empty domains and an exact boolean gate result are required"))
    elif src_domain == dst_domain:
        results.append(EnforcementResult("CONTROL-CROSS-DOMAIN-LEAKAGE", True, "Same domain — no cross-domain transfer"))
    else:
        results.append(EnforcementResult(
            "CONTROL-CROSS-DOMAIN-LEAKAGE",
            has_gate,
            "" if has_gate else f"Cross-domain transfer {src_domain} -> {dst_domain} without gate",
        ))
    return results


def enforce_law_032_no_cross_domain_contamination(
    src_domain: str, dst_domain: str, has_gate: bool
) -> List[EnforcementResult]:
    """Legacy cross-domain contamination check; canonical LAW-032 mapping is unresolved."""
    results: List[EnforcementResult] = []
    valid_domains = (
        isinstance(src_domain, str) and bool(src_domain.strip())
        and isinstance(dst_domain, str) and bool(dst_domain.strip())
        and type(has_gate) is bool
    )
    if not valid_domains:
        results.append(EnforcementResult("CONTROL-CROSS-DOMAIN-CONTAMINATION", False, "Non-empty domains and an exact boolean gate result are required"))
    elif src_domain == dst_domain:
        results.append(EnforcementResult("CONTROL-CROSS-DOMAIN-CONTAMINATION", True, "Same domain — no contamination risk"))
    else:
        results.append(EnforcementResult(
            "CONTROL-CROSS-DOMAIN-CONTAMINATION",
            has_gate,
            "" if has_gate else f"Cross-domain contamination risk: {src_domain} -> {dst_domain} without validation gate",
        ))
    return results


def enforce_law_034_responsibility_separation(
    reader_class: MemoryClass, writer_class: MemoryClass
) -> List[EnforcementResult]:
    """Legacy storage-class comparison; full LAW-034 control remains unimplemented."""
    return enforce_no_cross_class_access(reader_class, writer_class)


def enforce_law_036_assessment_supremacy(gate: CACAGate) -> List[EnforcementResult]:
    """Local gate-shape check; identities/evidence are not authenticated here."""
    gate_passed = isinstance(gate, CACAGate) and gate.is_valid()
    return [EnforcementResult(
        "LAW-036",
        False,
        "Gate fields are present but reviewer identities and evidence references are unauthenticated"
        if gate_passed else "Operation attempted without a validly shaped passed CACA gate",
    )]


# =====================================================================
# Aggregate enforcement functions
# =====================================================================


def enforce_all(item: AcquiredItem) -> List[EnforcementResult]:
    """Run currently implemented candidate checks for an AcquiredItem.

    This is not complete law coverage; inspect the registry and each result's
    ``passed`` for policy decisions; ``candidate_passed`` is only a local
    predicate result and is not an authorization.
    """
    results: List[EnforcementResult] = []
    results.extend(enforce_law_001_sovereign_purpose(item))
    results.extend(enforce_law_002_identity_continuity(item.id, item.owner))
    results.extend(enforce_epistemic_status(item))
    results.extend(enforce_law_005_domain_independence(item))
    results.extend(enforce_law_007_simulation_segregation(item.epistemic_status))
    results.extend(enforce_law_008_acquisition_governance(item))
    results.extend(enforce_traceability(item))
    results.extend(enforce_law_012_unambiguous_expression(item))
    results.extend(enforce_law_013_transparency(item))
    results.extend(enforce_law_017_express_context(item))
    results.extend(enforce_law_018_context_independence(item))
    results.extend(enforce_law_019_no_false_completeness(item.epistemic_status))
    results.extend(enforce_law_021_no_hidden_assumptions(item))
    results.extend(enforce_law_022_data_protection())
    results.extend(enforce_law_027_autonomous_restraint())
    results.extend(enforce_law_028_sovereign_supervision())
    results.extend(enforce_law_029_no_hidden_data(item))
    results.extend(enforce_law_030_self_containment())
    return results


def enforce_evidence(record: EvidenceRecord) -> List[EnforcementResult]:
    """Run implemented candidate checks for an EvidenceRecord."""
    results: List[EnforcementResult] = []
    results.extend(enforce_law_002_identity_continuity(record.id, record.source))
    results.extend(enforce_evidence_integrity(record))
    results.extend(enforce_law_007_simulation_segregation(record.epistemic_status))
    has_record = (
        isinstance(record.id, str) and bool(record.id.strip())
        and isinstance(record.source, str) and bool(record.source.strip())
    )
    results.append(EnforcementResult(
        "CONTROL-ACQUISITION-METADATA",
        has_record,
        "" if has_record else "Acquisition not recorded",
        detail={"evidence_id": record.id},
    ))
    results.extend(enforce_law_027_autonomous_restraint())
    results.extend(enforce_law_028_sovereign_supervision())
    results.extend(enforce_law_030_self_containment())
    return results


def enforce_knowledge(claim: KnowledgeClaim) -> List[EnforcementResult]:
    """Run implemented candidate checks for a KnowledgeClaim."""
    results: List[EnforcementResult] = []
    results.extend(enforce_law_002_identity_continuity(claim.id, claim.owner))
    results.extend(enforce_knowledge_state(claim))
    results.extend(enforce_law_019_no_false_completeness(claim.state))
    results.extend(enforce_law_027_autonomous_restraint())
    results.extend(enforce_law_028_sovereign_supervision())
    results.extend(enforce_law_030_self_containment())
    return results
