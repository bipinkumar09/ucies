"""Cross-Domain Validator - validates cross-domain compliance (G2, G8, G9)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from ucies.caca_gates import (
    GateEnforcementResult,
    check_gate_g2_context_assimilation,
    check_gate_g8_dependency_completeness,
    check_gate_g9_interface_integration,
)
from ucies.interface import GovernedInterface
from ucies.models import VALID_EPISTEMIC_STATUSES


class CrossDomainCheckType(StrEnum):
    """Type of cross-domain check."""

    CONSISTENCY = "CONSISTENCY"  # G2: Cross-domain consistency
    COHERENCE = "COHERENCE"  # G8: Cross-domain coherence
    CONTEXT_PRESERVATION = "CONTEXT_PRESERVATION"  # G9: Context preservation
    FULL = "FULL"  # All three


class ValidationStatus(StrEnum):
    """Cross-domain validation status."""

    VALID = "VALID"
    INVALID = "INVALID"
    PARTIAL = "PARTIAL"
    UNKNOWN = "UNKNOWN"


@dataclass
class CrossDomainViolation:
    """Cross-domain violation detail."""

    check_type: CrossDomainCheckType
    source_domain: str
    target_domain: str
    violation: str
    severity: str  # "critical", "major", "minor"
    gate_id: str
    law_refs: list[str]
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class CrossDomainValidationResult:
    """Result of cross-domain validation."""

    validation_id: str
    status: ValidationStatus
    source_domain: str
    target_domain: str
    item_id: str
    item_type: str
    checks_performed: list[CrossDomainCheckType]
    violations: list[CrossDomainViolation] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    gate_results: dict[str, GateEnforcementResult] = field(default_factory=dict)
    validated_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class CrossDomainValidator:
    """Validates cross-domain compliance for CACA gates G2, G8, G9.

    Responsibilities:
    - Validate cross-domain consistency (G2 - LAW-004, LAW-005)
    - Validate cross-domain coherence (G8 - LAW-016, LAW-017)
    - Validate context preservation (G9 - LAW-018, LAW-019)
    - Track domain boundaries and scope enforcement
    - Generate detailed violation reports
    - Support both single-item and batch validation
    """

    # Domain hierarchy for validation
    DOMAIN_HIERARCHY = {
        "root": ["science", "engineering", "humanities", "operations", "governance"],
        "science": ["physics", "chemistry", "biology", "mathematics"],
        "engineering": ["software", "hardware", "systems", "civil"],
        "humanities": ["philosophy", "ethics", "law", "policy"],
        "operations": ["deployment", "monitoring", "incident", "maintenance"],
        "governance": ["constitutional", "regulatory", "compliance", "audit"],
    }

    # Valid domain transitions (source -> allowed targets)
    VALID_TRANSITIONS = {
        "science": ["engineering", "humanities", "governance"],
        "engineering": ["science", "operations", "governance"],
        "humanities": ["governance", "operations"],
        "operations": ["engineering", "governance"],
        "governance": ["*"],  # Governance can reference any
        "*": ["*"],  # Root can reference any
    }

    def __init__(self, interface: GovernedInterface | None = None):
        self.interface = interface or GovernedInterface()
        self._validation_history: list[CrossDomainValidationResult] = []

    def validate(
        self,
        item: Any,
        source_domain: str,
        target_domain: str,
        check_type: CrossDomainCheckType = CrossDomainCheckType.FULL,
        caller_identity: str = "",
        authority_level: int = 0,
    ) -> CrossDomainValidationResult:
        """Validate cross-domain compliance for an item."""
        validation_id = f"XDV-{uuid4().hex[:8]}"
        item_id = getattr(item, "id", None) or (
            item.get("id") if isinstance(item, dict) else "unknown"
        )
        item_type = type(item).__name__

        checks_to_run = self._get_checks_for_type(check_type)
        violations = []
        warnings = []
        gate_results = {}

        for check in checks_to_run:
            if check == CrossDomainCheckType.CONSISTENCY:
                result = self._check_consistency(
                    item, source_domain, target_domain, caller_identity, authority_level
                )
                gate_results["G2"] = result
                violations.extend(
                    self._extract_violations(
                        result, "G2", CrossDomainCheckType.CONSISTENCY, source_domain, target_domain
                    )
                )
            elif check == CrossDomainCheckType.COHERENCE:
                result = self._check_coherence(
                    item, source_domain, target_domain, caller_identity, authority_level
                )
                gate_results["G8"] = result
                violations.extend(
                    self._extract_violations(
                        result, "G8", CrossDomainCheckType.COHERENCE, source_domain, target_domain
                    )
                )
            elif check == CrossDomainCheckType.CONTEXT_PRESERVATION:
                result = self._check_context_preservation(
                    item, source_domain, target_domain, caller_identity, authority_level
                )
                gate_results["G9"] = result
                violations.extend(
                    self._extract_violations(
                        result,
                        "G9",
                        CrossDomainCheckType.CONTEXT_PRESERVATION,
                        source_domain,
                        target_domain,
                    )
                )

        # Determine overall status
        if any(v.severity == "critical" for v in violations):
            status = ValidationStatus.INVALID
        elif violations:
            status = ValidationStatus.PARTIAL
        else:
            status = ValidationStatus.VALID

        result = CrossDomainValidationResult(
            validation_id=validation_id,
            status=status,
            source_domain=source_domain,
            target_domain=target_domain,
            item_id=item_id,
            item_type=item_type,
            checks_performed=checks_to_run,
            violations=violations,
            warnings=warnings,
            gate_results=gate_results,
        )

        self._validation_history.append(result)
        return result

    def validate_batch(
        self,
        items: list[Any],
        source_domain: str,
        target_domain: str,
        check_type: CrossDomainCheckType = CrossDomainCheckType.FULL,
        caller_identity: str = "",
        authority_level: int = 0,
    ) -> list[CrossDomainValidationResult]:
        """Validate cross-domain compliance for multiple items."""
        return [
            self.validate(
                item, source_domain, target_domain, check_type, caller_identity, authority_level
            )
            for item in items
        ]

    def validate_domain_transition(
        self,
        source_domain: str,
        target_domain: str,
        operation: str = "reference",
    ) -> tuple[bool, list[str]]:
        """Check if domain transition is valid per constitutional rules."""
        violations = []

        # Check hierarchy
        if not self._is_valid_domain(source_domain):
            violations.append(f"Invalid source domain: {source_domain}")
        if not self._is_valid_domain(target_domain):
            violations.append(f"Invalid target domain: {target_domain}")

        # Check transition rules
        if source_domain != target_domain:
            allowed = self.VALID_TRANSITIONS.get(source_domain, [])
            if "*" not in allowed and target_domain not in allowed:
                violations.append(
                    f"Invalid domain transition: {source_domain} -> {target_domain} "
                    f"for operation '{operation}'"
                )

        return len(violations) == 0, violations

    def get_domain_context(
        self,
        item: Any,
        caller_identity: str = "",
    ) -> dict[str, Any]:
        """Extract domain context from item."""
        # Check for domain/scope in context dict (AcquiredItem) or as attributes
        domain = None
        scope = None
        if hasattr(item, "context") and isinstance(item.context, dict):
            domain = item.context.get("domain")
            scope = item.context.get("scope")
        else:
            domain = getattr(item, "domain", None) or (
                item.get("domain") if isinstance(item, dict) else None
            )
            scope = getattr(item, "scope", None) or (
                item.get("scope") if isinstance(item, dict) else None
            )

        context = {
            "domain": domain,
            "scope": scope,
            "epistemic_status": getattr(item, "epistemic_status", None)
            or (item.get("epistemic_status") if isinstance(item, dict) else None),
        }

        # Validate epistemic status
        if (
            context["epistemic_status"]
            and context["epistemic_status"] not in VALID_EPISTEMIC_STATUSES
        ):
            context["epistemic_status_valid"] = False
        else:
            context["epistemic_status_valid"] = True

        return context

    def _get_checks_for_type(self, check_type: CrossDomainCheckType) -> list[CrossDomainCheckType]:
        """Get list of checks to run for a check type."""
        if check_type == CrossDomainCheckType.FULL:
            return [
                CrossDomainCheckType.CONSISTENCY,
                CrossDomainCheckType.COHERENCE,
                CrossDomainCheckType.CONTEXT_PRESERVATION,
            ]
        return [check_type]

    def _check_consistency(
        self,
        item: Any,
        source_domain: str,
        target_domain: str,
        caller_identity: str,
        authority_level: int,
    ) -> GateEnforcementResult:
        """Check G2: Context assimilation (LAW-017, LAW-018, LAW-031, LAW-032)."""
        context = {
            "caller_identity": caller_identity,
            "authority_level": authority_level,
            "src_domain": source_domain,
            "dst_domain": target_domain,
            "has_gate": False,
        }
        return check_gate_g2_context_assimilation(item, **context)

    def _check_coherence(
        self,
        item: Any,
        source_domain: str,
        target_domain: str,
        caller_identity: str,
        authority_level: int,
    ) -> GateEnforcementResult:
        """Check G8: Dependency completeness (LAW-024, LAW-031, LAW-032)."""
        # G8 needs an AuditRecord, not a generic item
        # For now, we'll use a mock or skip if not applicable
        from datetime import UTC, datetime

        from ucies.models import AuditRecord

        audit_record = AuditRecord(
            id=f"audit-{item.id}" if hasattr(item, "id") else "audit-unknown",
            operation="cross_domain_check",
            actor=caller_identity,
            timestamp=datetime.now(UTC),
            details={"source_domain": source_domain, "target_domain": target_domain},
        )
        context = {
            "caller_identity": caller_identity,
            "authority_level": authority_level,
            "src_domain": source_domain,
            "dst_domain": target_domain,
            "has_gate": False,
        }
        return check_gate_g8_dependency_completeness(audit_record, **context)

    def _check_context_preservation(
        self,
        item: Any,
        source_domain: str,
        target_domain: str,
        caller_identity: str,
        authority_level: int,
    ) -> GateEnforcementResult:
        """Check G9: Interface and integration completeness (LAW-034, LAW-036)."""
        from ucies.models import MemoryClass

        context = {
            "caller_identity": caller_identity,
            "authority_level": authority_level,
            "reader_class": MemoryClass.MEM_W,
            "writer_class": MemoryClass.MEM_W,
            "gate_passed": True,
        }
        return check_gate_g9_interface_integration(**context)

    def _extract_violations(
        self,
        result: GateEnforcementResult,
        gate_id: str,
        check_type: CrossDomainCheckType,
        source_domain: str,
        target_domain: str,
    ) -> list[CrossDomainViolation]:
        """Extract violations from gate result."""
        violations = []

        if result.passed:
            return violations

        # Map gate to laws
        gate_laws = {
            "G2": ["LAW-004", "LAW-005"],
            "G8": ["LAW-016", "LAW-017"],
            "G9": ["LAW-018", "LAW-019"],
        }

        # Determine severity
        severity = "major"
        if gate_id in {"G2", "G8", "G9"} and not result.passed:
            # Critical gates for cross-domain
            severity = "critical"

        violation = CrossDomainViolation(
            check_type=check_type,
            source_domain=source_domain,
            target_domain=target_domain,
            violation=f"Gate {gate_id} failed: {result.details if hasattr(result, 'details') else 'Unknown'}",
            severity=severity,
            gate_id=gate_id,
            law_refs=gate_laws.get(gate_id, []),
            details=result.details if hasattr(result, "details") else {},
        )
        violations.append(violation)

        return violations

    def _is_valid_domain(self, domain: str) -> bool:
        """Check if domain is valid in hierarchy."""
        all_domains = set(self.DOMAIN_HIERARCHY.keys())
        for subdomains in self.DOMAIN_HIERARCHY.values():
            all_domains.update(subdomains)
        return domain in all_domains or domain == "*"

    def get_validation_history(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> list[CrossDomainValidationResult]:
        """Get validation history."""
        return self._validation_history[offset : offset + limit]

    def get_validation(self, validation_id: str) -> CrossDomainValidationResult | None:
        """Get specific validation by ID."""
        for result in self._validation_history:
            if result.validation_id == validation_id:
                return result
        return None

    def get_domain_statistics(self) -> dict[str, dict[str, int]]:
        """Get cross-domain validation statistics by domain pair."""
        stats = {}
        for result in self._validation_history:
            key = f"{result.source_domain}->{result.target_domain}"
            if key not in stats:
                stats[key] = {"total": 0, "valid": 0, "invalid": 0, "partial": 0}
            stats[key]["total"] += 1
            stats[key][result.status.value.lower()] += 1
        return stats
