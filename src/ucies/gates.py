"""CACA gate tracker — tracks status of all 16 CACA gates.

A gate can be: NOT_STARTED, IN_PROGRESS, PASSED, BLOCKED, EXPIRED.
All 16 gates are modelled per docs/decisions/ADR-003-pilot-interface-cli.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any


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

    id: str  # G1, G2, ... G16
    name: str
    status: GateStatus = GateStatus.NOT_STARTED
    passed_at: datetime | None = None
    expires_at: datetime | None = None
    blocked_by: str | None = None  # issue ID or reason
    notes: str = ""

    def __post_init__(self) -> None:
        if self.status == GateStatus.PASSED and self.passed_at is None:
            raise ValueError("PASSED gate requires passed_at")

    def mark_passed(self, passed_at: datetime | None = None) -> None:
        """Mark gate as passed."""
        self.status = GateStatus.PASSED
        self.passed_at = passed_at or datetime.now(UTC)
        self.expires_at = self.passed_at + timedelta(days=365)  # 1 year validity
        self.blocked_by = None
        self.notes = f"Passed at {self.passed_at.isoformat()}"

    def mark_blocked(self, reason: str) -> None:
        """Mark gate as blocked."""
        self.status = GateStatus.BLOCKED
        self.blocked_by = reason
        self.notes = f"Blocked: {reason}"

    def mark_in_progress(self) -> None:
        """Mark gate as in progress."""
        self.status = GateStatus.IN_PROGRESS
        self.notes = f"In progress at {datetime.now(UTC).isoformat()}"

    def check_expiry(self) -> bool:
        """Check if gate has expired. Returns True if expired."""
        if self.status != GateStatus.PASSED or self.expires_at is None:
            return False

        if datetime.now(UTC) > self.expires_at:
            self.status = GateStatus.EXPIRED
            self.notes = f"Expired at {self.expires_at.isoformat()}"
            return True

        return False

    def is_valid(self) -> bool:
        """Check if gate is currently valid (passed and not expired)."""
        self.check_expiry()
        return self.status == GateStatus.PASSED

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status.value,
            "passed_at": self.passed_at.isoformat() if self.passed_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "blocked_by": self.blocked_by,
            "notes": self.notes,
        }

    def validate(self) -> tuple[bool, list[str]]:
        """Validate gate data."""
        errors: list[str] = []

        if not self.id:
            errors.append("Missing gate ID")
        if not self.name:
            errors.append("Missing gate name")
        if self.status == GateStatus.PASSED and self.passed_at is None:
            errors.append("PASSED gate missing passed_at timestamp")

        return len(errors) == 0, errors


class CACAGateTracker:
    """Tracks status of all 16 CACA gates."""

    def __init__(self) -> None:
        self.gates: dict[str, CACAGate] = {}
        self._initialize_gates()

    def _initialize_gates(self) -> None:
        """Initialize all 16 gates per registry/gates.yaml (canonical)."""
        gate_defs = [
            ("G1", "Constitutional alignment"),
            ("G2", "Context assimilation"),
            ("G3", "Ontology and semantic consistency"),
            ("G4", "Requirement completeness"),
            ("G5", "Canonical ownership"),
            ("G6", "Duplicate detection"),
            ("G7", "Responsibility and overlap resolution"),
            ("G8", "Dependency completeness"),
            ("G9", "Interface and integration completeness"),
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

    def get_gate(self, gate_id: str) -> CACAGate | None:
        """Get gate by ID (G1..G16)."""
        return self.gates.get(gate_id)

    def list_gates(self) -> list[CACAGate]:
        """List all gates."""
        return list(self.gates.values())

    def mark_passed(self, gate_id: str, passed_at: datetime | None = None) -> None:
        """Mark a gate as passed."""
        gate = self.get_gate(gate_id)
        if gate is None:
            raise ValueError(f"Unknown gate: {gate_id!r}")
        gate.mark_passed(passed_at)

    def mark_blocked(self, gate_id: str, reason: str) -> None:
        """Mark a gate as blocked."""
        gate = self.get_gate(gate_id)
        if gate is None:
            raise ValueError(f"Unknown gate: {gate_id!r}")
        gate.mark_blocked(reason)

    def mark_in_progress(self, gate_id: str) -> None:
        """Mark a gate as in progress."""
        gate = self.get_gate(gate_id)
        if gate is None:
            raise ValueError(f"Unknown gate: {gate_id!r}")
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

    def validate_all(self) -> tuple[bool, list[str]]:
        """Validate all gates."""
        errors: list[str] = []

        for gate in self.gates.values():
            valid, gate_errors = gate.validate()
            if not valid:
                errors.extend([f"{gate.id}: {err}" for err in gate_errors])

        return len(errors) == 0, errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "gates": {gid: gate.to_dict() for gid, gate in self.gates.items()},
            "all_passed": self.all_passed(),
            "passed_count": self.passed_count(),
            "blocked_count": self.blocked_count(),
        }


def check_caca_gates(tracker: CACAGateTracker) -> list[dict[str, Any]]:
    """Check all CACA gates and return status report."""
    report = []

    for gate in tracker.list_gates():
        gate.check_expiry()
        report.append(
            {
                "id": gate.id,
                "name": gate.name,
                "status": gate.status.value,
                "valid": gate.is_valid(),
                "blocked_by": gate.blocked_by,
            }
        )

    return report
