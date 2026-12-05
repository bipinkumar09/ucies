"""CACA gate tracker — tracks status of all 16 CACA gates.

A gate can be: NOT_STARTED, IN_PROGRESS, PASSED, BLOCKED, EXPIRED.
All 16 gates are modelled per docs/decisions/ADR-003-pilot-interface-cli.md.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List, Optional, Dict
from enum import Enum


class GateStatus(Enum):
    """Status of a CACA gate."""
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    PASSED = "passed"
    BLOCKED = "blocked"
    EXPIRED = "expired"


@dataclass
class CACAGate:
    """Single CACA gate with status and metadata."""
    
    id: str  # G01, G02, ... G16
    name: str
    status: GateStatus = GateStatus.NOT_STARTED
    passed_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    blocked_by: Optional[str] = None  # issue ID or reason
    notes: str = ""
    evidence_refs: List[str] = field(default_factory=list)
    assessed_by: Optional[str] = None
    independent_reviewer_id: Optional[str] = None
    
    def __post_init__(self) -> None:
        if self.status == GateStatus.PASSED:
            valid, errors = self.validate()
            if not valid:
                raise ValueError("PASSED gate has incomplete evidence: " + "; ".join(errors))
    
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
        if not evidence_refs or not all(evidence_refs):
            raise ValueError("PASSED gate requires evidence references")
        if not assessed_by or not independent_reviewer_id:
            raise ValueError("PASSED gate requires assessor and independent reviewer identities")
        if assessed_by == independent_reviewer_id:
            raise ValueError("assessor and independent reviewer must be separate")
        now = passed_at or datetime.now(timezone.utc)
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("passed_at must be timezone-aware")
        if expires_at and (expires_at.tzinfo is None or expires_at.utcoffset() is None):
            raise ValueError("expires_at must be timezone-aware")
        if expires_at and expires_at <= now:
            raise ValueError("expires_at must be later than passed_at")
        self.status = GateStatus.PASSED
        self.passed_at = now
        self.expires_at = expires_at
        self.evidence_refs = list(evidence_refs)
        self.assessed_by = assessed_by
        self.independent_reviewer_id = independent_reviewer_id
        self.blocked_by = None
        self.notes = f"Assessment recorded at {self.passed_at.isoformat()}"
    
    def mark_blocked(self, reason: str) -> None:
        """Mark gate as blocked."""
        self.status = GateStatus.BLOCKED
        self.blocked_by = reason
        self.notes = f"Blocked: {reason}"
    
    def mark_in_progress(self) -> None:
        """Mark gate as in progress."""
        self.status = GateStatus.IN_PROGRESS
        self.notes = f"In progress at {datetime.now(timezone.utc).isoformat()}"
    
    def check_expiry(self) -> bool:
        """Check if gate has expired. Returns True if expired."""
        if self.status != GateStatus.PASSED or self.expires_at is None:
            return False
        if self.expires_at.tzinfo is None or self.expires_at.utcoffset() is None:
            return False
        if datetime.now(timezone.utc) > self.expires_at:
            self.status = GateStatus.EXPIRED
            self.notes = f"Expired at {self.expires_at.isoformat()}"
            return True
        
        return False
    
    def is_valid(self) -> bool:
        """Check if gate is currently valid (passed and not expired)."""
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
        
        if not self.id:
            errors.append("Missing gate ID")
        if not self.name:
            errors.append("Missing gate name")
        if self.status == GateStatus.PASSED and self.passed_at is None:
            errors.append("PASSED gate missing passed_at timestamp")
        if self.status == GateStatus.PASSED:
            if not self.evidence_refs:
                errors.append("PASSED gate missing evidence references")
            if not self.assessed_by:
                errors.append("PASSED gate missing assessor identity")
            if not self.independent_reviewer_id:
                errors.append("PASSED gate missing independent reviewer identity")
            elif self.assessed_by == self.independent_reviewer_id:
                errors.append("assessor and independent reviewer must be separate")
            if self.passed_at and (self.passed_at.tzinfo is None or self.passed_at.utcoffset() is None):
                errors.append("PASSED gate timestamp must be timezone-aware")
            if self.expires_at and (self.expires_at.tzinfo is None or self.expires_at.utcoffset() is None):
                errors.append("PASSED gate expiry must be timezone-aware")
            elif self.expires_at and self.passed_at and self.expires_at <= self.passed_at:
                errors.append("PASSED gate expiry must be later than passed_at")
        
        return len(errors) == 0, errors


class CACAGateTracker:
    """Tracks status of all 16 CACA gates."""
    
    def __init__(self) -> None:
        self.gates: Dict[str, CACAGate] = {}
        self._initialize_gates()
    
    def _initialize_gates(self) -> None:
        """Initialize all 16 gates."""
        gate_defs = [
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
        ]
        
        for gid, name in gate_defs:
            self.gates[gid] = CACAGate(id=gid, name=name)
    
    def get_gate(self, gate_id: str) -> Optional[CACAGate]:
        """Get gate by ID (G01..G16)."""
        return self.gates.get(gate_id)
    
    def list_gates(self) -> List[CACAGate]:
        """List all gates."""
        return list(self.gates.values())
    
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
        """Check if all 16 gates have passed."""
        return all(gate.is_valid() for gate in self.gates.values())
    
    def passed_count(self) -> int:
        """Count of gates that have passed and are not expired."""
        return sum(1 for gate in self.gates.values() if gate.is_valid())
    
    def blocked_count(self) -> int:
        """Count of gates that are blocked."""
        return sum(1 for gate in self.gates.values() if gate.status == GateStatus.BLOCKED)
    
    def validate_all(self) -> tuple[bool, List[str]]:
        """Validate all gates."""
        errors: List[str] = []
        
        for gate in self.gates.values():
            valid, gate_errors = gate.validate()
            if not valid:
                errors.extend([f"{gate.id}: {err}" for err in gate_errors])
        
        return len(errors) == 0, errors
    
    def to_dict(self) -> dict:
        return {
            "gates": {gid: gate.to_dict() for gid, gate in self.gates.items()},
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
