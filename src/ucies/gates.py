"""CACA gate tracker — tracks status of all 16 CACA gates.

A gate can be: NOT_STARTED, IN_PROGRESS, PASSED, BLOCKED, EXPIRED.
All 16 gates are modelled per docs/decisions/ADR-003-pilot-interface-cli.md.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List, Optional, Dict, Mapping
from types import MappingProxyType
from enum import Enum


class GateStatus(Enum):
    """Status of a CACA gate."""
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    PASSED = "passed"
    BLOCKED = "blocked"
    EXPIRED = "expired"


GATE_DEFINITIONS = (
    ("G01", "Constitutional alignment"),
    ("G02", "Context assimilation"),
    ("G03", "Ontology and semantic consistency"),
    ("G04", "Requirement completeness"),
    ("G05", "Canonical ownership"),
    ("G06", "Duplicate detection"),
    ("G07", "Responsibility and overlap resolution"),
    ("G08", "Dependency completeness"),
    ("G09", "Interface and integration completeness"),
    ("G10", "Data and knowledge integrity"),
    ("G11", "Lifecycle and state completeness"),
    ("G12", "Security and privacy"),
    ("G13", "Safety, rights and legal constraints"),
    ("G14", "Validation and reproducibility"),
    ("G15", "Operational and recovery readiness"),
    ("G16", "Registration, traceability and approval"),
)
_GATE_NAMES = dict(GATE_DEFINITIONS)


@dataclass(slots=True)
class CACAGate:
    """Single CACA gate with status and metadata."""
    
    id: str  # G01, G02, ... G16
    name: str
    status: GateStatus = GateStatus.NOT_STARTED
    passed_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    blocked_by: Optional[str] = None  # issue ID or reason
    notes: str = ""
    evidence_refs: tuple[str, ...] | List[str] = field(default_factory=tuple)
    assessed_by: Optional[str] = None
    independent_reviewer_id: Optional[str] = None

    def __setattr__(self, name: str, value: object) -> None:
        try:
            object.__getattribute__(self, name)
        except AttributeError:
            object.__setattr__(self, name, value)
            return
        raise AttributeError(f"{name} is gate-controlled; use gate transition methods")
    
    def __post_init__(self) -> None:
        if not isinstance(self.evidence_refs, (list, tuple)):
            raise ValueError("evidence_refs must be a list or tuple of non-empty strings")
        if any(not isinstance(ref, str) or not ref.strip() for ref in self.evidence_refs):
            raise ValueError("evidence_refs must be a list or tuple of non-empty strings")
        object.__setattr__(self, "evidence_refs", tuple(ref.strip() for ref in self.evidence_refs))
        valid, errors = self.validate()
        if not valid:
            raise ValueError("Invalid gate: " + "; ".join(errors))
    
    def mark_passed(
        self,
        passed_at: Optional[datetime] = None,
        *,
        evidence_refs: List[str],
        assessed_by: str,
        independent_reviewer_id: str,
        expires_at: Optional[datetime] = None,
    ) -> None:
        """Pass only with traceable evidence and a separate reviewer identity."""
        if self.status == GateStatus.PASSED:
            raise ValueError("PASSED gate must be moved back to IN_PROGRESS before reassessment")
        if not isinstance(evidence_refs, (list, tuple)) or not evidence_refs or any(
            not isinstance(ref, str) or not ref.strip() for ref in evidence_refs
        ):
            raise ValueError("PASSED gate requires evidence references")
        if not isinstance(assessed_by, str) or not assessed_by.strip() or not isinstance(independent_reviewer_id, str) or not independent_reviewer_id.strip():
            raise ValueError("PASSED gate requires assessor and independent reviewer identities")
        assessed_by = assessed_by.strip()
        independent_reviewer_id = independent_reviewer_id.strip()
        if assessed_by == independent_reviewer_id:
            raise ValueError("assessor and independent reviewer must be separate")
        now = datetime.now(timezone.utc) if passed_at is None else passed_at
        if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("passed_at must be timezone-aware")
        if now > datetime.now(timezone.utc):
            raise ValueError("passed_at cannot be in the future")
        if expires_at is not None and (
            not isinstance(expires_at, datetime)
            or expires_at.tzinfo is None
            or expires_at.utcoffset() is None
        ):
            raise ValueError("expires_at must be timezone-aware")
        if expires_at and expires_at <= now:
            raise ValueError("expires_at must be later than passed_at")
        object.__setattr__(self, "status", GateStatus.PASSED)
        object.__setattr__(self, "passed_at", now)
        object.__setattr__(self, "expires_at", expires_at)
        object.__setattr__(self, "evidence_refs", tuple(ref.strip() for ref in evidence_refs))
        object.__setattr__(self, "assessed_by", assessed_by)
        object.__setattr__(self, "independent_reviewer_id", independent_reviewer_id)
        object.__setattr__(self, "blocked_by", None)
        object.__setattr__(self, "notes", f"Assessment recorded at {now.isoformat()}")
    
    def mark_blocked(self, reason: str) -> None:
        """Mark gate as blocked."""
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("blocked gate requires a non-empty reason")
        object.__setattr__(self, "status", GateStatus.BLOCKED)
        object.__setattr__(self, "passed_at", None)
        object.__setattr__(self, "expires_at", None)
        object.__setattr__(self, "evidence_refs", ())
        object.__setattr__(self, "assessed_by", None)
        object.__setattr__(self, "independent_reviewer_id", None)
        object.__setattr__(self, "blocked_by", reason.strip())
        object.__setattr__(self, "notes", f"Blocked: {reason.strip()}")
    
    def mark_in_progress(self) -> None:
        """Mark gate as in progress."""
        object.__setattr__(self, "status", GateStatus.IN_PROGRESS)
        object.__setattr__(self, "passed_at", None)
        object.__setattr__(self, "expires_at", None)
        object.__setattr__(self, "evidence_refs", ())
        object.__setattr__(self, "assessed_by", None)
        object.__setattr__(self, "independent_reviewer_id", None)
        object.__setattr__(self, "notes", f"In progress at {datetime.now(timezone.utc).isoformat()}")
    
    def check_expiry(self) -> bool:
        """Check if gate has expired. Returns True if expired."""
        if self.status != GateStatus.PASSED or self.expires_at is None:
            return False
        if (
            not isinstance(self.expires_at, datetime)
            or self.expires_at.tzinfo is None
            or self.expires_at.utcoffset() is None
        ):
            return False
        if datetime.now(timezone.utc) >= self.expires_at:
            object.__setattr__(self, "status", GateStatus.EXPIRED)
            object.__setattr__(self, "notes", f"Expired at {self.expires_at.isoformat()}")
            return True
        
        return False
    
    def is_valid(self) -> bool:
        """Check local structure and time only; approval evidence is not authenticated."""
        valid, _ = self.validate()
        if not valid:
            return False
        self.check_expiry()
        valid, _ = self.validate()
        return self.status == GateStatus.PASSED and valid
    
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status.value,
            "passed_at": self.passed_at.isoformat() if self.passed_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "blocked_by": self.blocked_by,
            "notes": self.notes,
            "evidence_refs": list(self.evidence_refs),
            "assessed_by": self.assessed_by,
            "independent_reviewer_id": self.independent_reviewer_id,
        }
    
    def validate(self) -> tuple[bool, List[str]]:
        """Validate gate data."""
        errors: List[str] = []
        
        if not isinstance(self.id, str) or not self.id.strip():
            errors.append("Missing gate ID")
        elif self.id not in _GATE_NAMES:
            errors.append("Unknown gate ID")
        if not isinstance(self.name, str) or not self.name.strip():
            errors.append("Missing gate name")
        elif isinstance(self.id, str) and self.id in _GATE_NAMES and self.name != _GATE_NAMES[self.id]:
            errors.append("Gate name does not match the canonical registry")
        if not isinstance(self.status, GateStatus):
            errors.append("Invalid gate status")
        if self.status == GateStatus.PASSED and self.passed_at is None:
            errors.append("PASSED gate missing passed_at timestamp")
        if self.status == GateStatus.PASSED:
            if not self.evidence_refs or any(not isinstance(ref, str) or not ref.strip() for ref in self.evidence_refs):
                errors.append("PASSED gate missing evidence references")
            if not isinstance(self.assessed_by, str) or not self.assessed_by.strip():
                errors.append("PASSED gate missing assessor identity")
            if not isinstance(self.independent_reviewer_id, str) or not self.independent_reviewer_id.strip():
                errors.append("PASSED gate missing independent reviewer identity")
            elif isinstance(self.assessed_by, str) and self.assessed_by.strip() == self.independent_reviewer_id.strip():
                errors.append("assessor and independent reviewer must be separate")
            if self.passed_at is not None and (
                not isinstance(self.passed_at, datetime)
                or self.passed_at.tzinfo is None
                or self.passed_at.utcoffset() is None
            ):
                errors.append("PASSED gate timestamp must be timezone-aware")
            elif self.passed_at is not None and self.passed_at > datetime.now(timezone.utc):
                errors.append("PASSED gate timestamp cannot be in the future")
            if self.expires_at is not None and (
                not isinstance(self.expires_at, datetime)
                or self.expires_at.tzinfo is None
                or self.expires_at.utcoffset() is None
            ):
                errors.append("PASSED gate expiry must be timezone-aware")
            elif self.expires_at is not None and isinstance(self.passed_at, datetime) and self.expires_at <= self.passed_at:
                errors.append("PASSED gate expiry must be later than passed_at")
        
        return len(errors) == 0, errors


class CACAGateTracker:
    """Tracks status of all 16 CACA gates."""

    __slots__ = ("_gates",)
    
    def __init__(self) -> None:
        gates: Dict[str, CACAGate] = {}
        self._initialize_gates(gates)
        self._gates = MappingProxyType(gates)

    def __setattr__(self, name: str, value: object) -> None:
        try:
            object.__getattribute__(self, name)
        except AttributeError:
            object.__setattr__(self, name, value)
            return
        raise AttributeError(f"{name} is immutable on the gate tracker")

    @property
    def gates(self) -> Mapping[str, CACAGate]:
        """Read-only gate lookup; state changes must use tracker methods."""
        return self._gates
    
    def _initialize_gates(self, gates: Dict[str, CACAGate]) -> None:
        """Initialize all 16 gates."""
        for gid, name in GATE_DEFINITIONS:
            gates[gid] = CACAGate(id=gid, name=name)
    
    def get_gate(self, gate_id: str) -> Optional[CACAGate]:
        """Get gate by ID (G01..G16)."""
        if not isinstance(gate_id, str):
            return None
        return self._gates.get(gate_id)
    
    def list_gates(self) -> List[CACAGate]:
        """List all gates."""
        return list(self._gates.values())
    
    def mark_passed(
        self,
        gate_id: str,
        passed_at: Optional[datetime] = None,
        *,
        evidence_refs: List[str],
        assessed_by: str,
        independent_reviewer_id: str,
        expires_at: Optional[datetime] = None,
    ) -> None:
        """Record an evidence-backed gate assessment."""
        gate = self.get_gate(gate_id)
        if gate is None:
            raise ValueError(f"Unknown gate: {gate_id}")
        gate.mark_passed(passed_at, evidence_refs=evidence_refs, assessed_by=assessed_by,
                         independent_reviewer_id=independent_reviewer_id, expires_at=expires_at)
    
    def mark_blocked(self, gate_id: str, reason: str) -> None:
        """Mark a gate as blocked."""
        gate = self.get_gate(gate_id)
        if gate is None:
            raise ValueError(f"Unknown gate: {gate_id}")
        gate.mark_blocked(reason)
    
    def mark_in_progress(self, gate_id: str) -> None:
        """Mark a gate as in progress."""
        gate = self.get_gate(gate_id)
        if gate is None:
            raise ValueError(f"Unknown gate: {gate_id}")
        gate.mark_in_progress()
    
    def all_passed(self) -> bool:
        """Check all gates are locally marked PASSED; not production authorization."""
        return all(gate.is_valid() for gate in self._gates.values())
    
    def passed_count(self) -> int:
        """Count of gates that have passed and are not expired."""
        return sum(1 for gate in self._gates.values() if gate.is_valid())
    
    def blocked_count(self) -> int:
        """Count of gates that are blocked."""
        return sum(1 for gate in self._gates.values() if gate.status == GateStatus.BLOCKED)
    
    def validate_all(self) -> tuple[bool, List[str]]:
        """Validate all gates."""
        errors: List[str] = []
        
        for gate in self._gates.values():
            valid, gate_errors = gate.validate()
            if not valid:
                errors.extend([f"{gate.id}: {err}" for err in gate_errors])
        
        return len(errors) == 0, errors
    
    def to_dict(self) -> dict:
        return {
            "gates": {gid: gate.to_dict() for gid, gate in self._gates.items()},
            "all_passed": self.all_passed(),
            "passed_count": self.passed_count(),
            "blocked_count": self.blocked_count(),
        }


def check_caca_gates(tracker: CACAGateTracker) -> List[dict]:
    """Check all CACA gates and return status report."""
    report = []
    
    for gate in tracker.list_gates():
        gate.check_expiry()
        report.append({
            "id": gate.id,
            "name": gate.name,
            "status": gate.status.value,
            "valid": gate.is_valid(),
            "blocked_by": gate.blocked_by,
        })
    
    return report
