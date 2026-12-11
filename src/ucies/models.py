"""UCIES core domain model — pilot scope.

Every class here is a first-class entity in the governed interfaces.  IDs follow
the namespace rules in plan/02 (col 2).  All 14 epistemic statuses are taken from
registry/ontology/epistemic-statuses.yaml; all 13 knowledge states from
registry/ontology/knowledge-states.yaml; memory classes from plan/09.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

# ---------------------------------------------------------------------------
# Ontology constants  (source of truth: registry YAML files)
# ---------------------------------------------------------------------------

VALID_EPISTEMIC_STATUSES: frozenset[str] = frozenset(
    {
        "OBSERVED",
        "REPORTED",
        "RECORDED",
        "INFERRED",
        "HYPOTHESISED",
        "ASSUMED",
        "SIMULATED",
        "EXPERIMENTALLY_VALIDATED",
        "INDEPENDENTLY_VERIFIED",
        "DISPUTED",
        "UNKNOWN",
        "INACCESSIBLE",
        "UNOBSERVABLE",
        "INAPPLICABLE",
    }
)

VALID_KNOWLEDGE_STATES: frozenset[str] = frozenset(
    {
        "NEWLY_ACQUIRED",
        "UNDER_ASSESSMENT",
        "VERIFIED",
        "DISPUTED",
        "ACCEPTED_WITHIN_SCOPE",
        "CONTRADICTED",
        "DEPRECATED",
        "SUPERSEDED",
        "EXPIRED",
        "RETRACTED",
        "WITHDRAWN",
        "REJECTED",
        "NOT_APPLICABLE",
    }
)

# Legal transitions:  from_state -> set of allowed to_states
LEGAL_TRANSITIONS: dict[str, frozenset[str]] = {
    "NEWLY_ACQUIRED": frozenset({"UNDER_ASSESSMENT"}),
    "UNDER_ASSESSMENT": frozenset({"VERIFIED", "DISPUTED", "REJECTED"}),
    "VERIFIED": frozenset({"ACCEPTED_WITHIN_SCOPE", "DISPUTED", "CONTRADICTED"}),
    "DISPUTED": frozenset({"UNDER_ASSESSMENT", "CONTRADICTED"}),
    "ACCEPTED_WITHIN_SCOPE": frozenset({"DEPRECATED", "CONTRADICTED", "EXPIRED"}),
    "CONTRADICTED": frozenset({"UNDER_ASSESSMENT"}),
    "DEPRECATED": frozenset({"SUPERSEDED", "WITHDRAWN", "EXPIRED"}),
    "SUPERSEDED": frozenset({"RETRACTED"}),
    "EXPIRED": frozenset({"RETRACTED"}),
    "RETRACTED": frozenset(),
    "WITHDRAWN": frozenset(),
    "REJECTED": frozenset(),
    "NOT_APPLICABLE": frozenset(),
}

VALID_ENFORCEMENT_POINTS: frozenset[str] = frozenset(
    {
        "acquisition",
        "transition",
        "write",
        "read",
        "pipeline",
    }
)


class AuthorityLevel(StrEnum):
    """Constitutional authority levels (A0–A7).

    A0: Constitutional authority (system)
    A1: Domain owner
    A2: Capability owner
    A3: Service owner
    A4: Recommendation only (pilot ceiling)
    A5: Can authorise execution
    A6: Can execute
    A7: Can propose evolution
    """

    # Primary names (short form for easy access)
    A0 = "A0"
    A1 = "A1"
    A2 = "A2"
    A3 = "A3"
    A4 = "A4"
    A5 = "A5"
    A6 = "A6"
    A7 = "A7"

    # Aliases for clarity
    A0_SYSTEM = "A0"
    A1_DOMAIN = "A1"
    A2_CAPABILITY = "A2"
    A3_SERVICE = "A3"
    A4_RECOMMENDATION = "A4"
    A5_AUTHORISATION = "A5"
    A6_EXECUTION = "A6"
    A7_EVOLUTION = "A7"

    def __ge__(self, other: AuthorityLevel) -> bool:
        """Compare authority levels."""
        order = ["A0", "A1", "A2", "A3", "A4", "A5", "A6", "A7"]
        return order.index(self.value) >= order.index(other.value)

    def __gt__(self, other: AuthorityLevel) -> bool:
        order = ["A0", "A1", "A2", "A3", "A4", "A5", "A6", "A7"]
        return order.index(self.value) > order.index(other.value)

    def __le__(self, other: AuthorityLevel) -> bool:
        order = ["A0", "A1", "A2", "A3", "A4", "A5", "A6", "A7"]
        return order.index(self.value) <= order.index(other.value)

    def __lt__(self, other: AuthorityLevel) -> bool:
        order = ["A0", "A1", "A2", "A3", "A4", "A5", "A6", "A7"]
        return order.index(self.value) < order.index(other.value)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _utc_now() -> datetime:
    return datetime.now(UTC)


_generate_id_counters: dict[str, int] = {}


def _generate_id(prefix: str, start: int = 1000) -> str:
    """Return a predictable-looking ID *prefix-####* using a counter.

    In production this is replaced by the Data Registry's assignment service
    (plan/02 col 2).  The counter is per-prefix, module-level.
    """
    _generate_id_counters.setdefault(prefix, start)
    num = _generate_id_counters[prefix]
    _generate_id_counters[prefix] = num + 1
    return f"{prefix}-{num:04d}"


def _compute_hash(*parts: str) -> str:
    return hashlib.sha256(".".join(parts).encode()).hexdigest()


# ---------------------------------------------------------------------------
# AcquiredItem  (Law-003: Epistemic Integrity)
# ---------------------------------------------------------------------------


@dataclass
class AcquiredItem:
    """Any item entering the system — must carry an epistemic status (LAW-003)."""

    id: str = field(default_factory=lambda: _generate_id("AIT"))
    name: str = ""
    epistemic_status: str = ""
    source: str = ""
    acquisition_method: str = ""
    timestamp: datetime = field(default_factory=_utc_now)
    owner: str = ""
    context: dict[str, Any] = field(
        default_factory=lambda: {
            "domain": "",
            "scope": "",
            "classification": "",
        }
    )

    def __post_init__(self) -> None:
        if not self.id or not self.id.startswith("AIT-"):
            self.id = _generate_id("AIT")
        if self.epistemic_status not in VALID_EPISTEMIC_STATUSES:
            raise ValueError(f"Invalid epistemic_status: {self.epistemic_status!r}")

    def validate(self) -> tuple[bool, list[str]]:
        errors: list[str] = []
        if not self.id:
            errors.append("id is required")
        if not self.name:
            errors.append("name is required")
        if not self.epistemic_status:
            errors.append("epistemic_status is required")
        elif self.epistemic_status not in VALID_EPISTEMIC_STATUSES:
            errors.append(f"invalid epistemic_status: {self.epistemic_status!r}")
        if not self.source:
            errors.append("source is required")
        if not self.acquisition_method:
            errors.append("acquisition_method is required")
        if not self.owner:
            errors.append("owner is required")
        return (len(errors) == 0, errors)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "epistemic_status": self.epistemic_status,
            "source": self.source,
            "acquisition_method": self.acquisition_method,
            "timestamp": self.timestamp.isoformat(),
            "owner": self.owner,
            "context": dict(self.context),
        }


# ---------------------------------------------------------------------------
# EvidenceRecord  (Law-006: Evidence Integrity)
# ---------------------------------------------------------------------------


@dataclass
class EvidenceRecord:
    """Provenance record — LAW-006 enforcement (source, method, timestamp, status)."""

    id: str = field(default_factory=lambda: _generate_id("EV"))
    source: str = ""
    acquisition_method: str = ""
    timestamp: datetime = field(default_factory=_utc_now)
    epistemic_status: str = ""
    confidence: float = 0.5
    supersession_links: list[str] = field(default_factory=list)
    integrity_hash: str = ""

    def __post_init__(self) -> None:
        if not self.id or not self.id.startswith("EV-"):
            self.id = _generate_id("EV")
        if self.epistemic_status not in VALID_EPISTEMIC_STATUSES:
            raise ValueError(f"Invalid epistemic_status: {self.epistemic_status!r}")
        if not 0 <= self.confidence <= 1:
            raise ValueError(f"Confidence out of range: {self.confidence}")
        # Compute integrity hash from immutable fields
        self.integrity_hash = _compute_hash(
            self.id,
            self.source,
            self.acquisition_method,
            self.timestamp.isoformat(),
            self.epistemic_status,
        )

    def validate(self) -> tuple[bool, list[str]]:
        errors: list[str] = []
        if not self.id:
            errors.append("id is required")
        if not self.source:
            errors.append("source is required")
        if not self.acquisition_method:
            errors.append("acquisition_method is required")
        if not self.epistemic_status:
            errors.append("epistemic_status is required")
        elif self.epistemic_status not in VALID_EPISTEMIC_STATUSES:
            errors.append(f"invalid epistemic_status: {self.epistemic_status!r}")
        if not 0 <= self.confidence <= 1:
            errors.append("confidence must be between 0 and 1")
        if not self.integrity_hash:
            errors.append("integrity_hash is required")
        return (len(errors) == 0, errors)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "source": self.source,
            "acquisition_method": self.acquisition_method,
            "timestamp": self.timestamp.isoformat(),
            "epistemic_status": self.epistemic_status,
            "confidence": self.confidence,
            "supersession_links": list(self.supersession_links),
            "integrity_hash": self.integrity_hash,
        }


# ---------------------------------------------------------------------------
# KnowledgeClaim  (12-state machine, spec §10)
# ---------------------------------------------------------------------------


@dataclass
class _TransitionRecord:
    from_state: str
    to_state: str
    timestamp: datetime
    owner: str
    contract_id: str


@dataclass
class KnowledgeClaim:
    """Knowledge item with 12-state machine and full transition history.

    LAW-015: superseded/expired/retracted/withdrawn items remain retrievable.
    LAW-024: every transition carries owner + authorising interface.
    """

    id: str = field(default_factory=lambda: _generate_id("KNO"))
    state: str = "NEWLY_ACQUIRED"
    scope: str = ""
    owner: str = ""
    evidence_ids: list[str] = field(default_factory=list)
    supersession_links: list[str] = field(default_factory=list)
    expiry: datetime | None = None
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)
    state_history: list[_TransitionRecord] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.id or not self.id.startswith("KNO-"):
            self.id = _generate_id("KNO")
        if self.state not in VALID_KNOWLEDGE_STATES:
            raise ValueError(f"Invalid state: {self.state!r}")

    def transition(self, new_state: str, owner: str, contract_id: str) -> None:
        """Apply a legal state transition.  Raises ValueError on illegal moves."""
        if new_state not in VALID_KNOWLEDGE_STATES:
            raise ValueError(f"Invalid state: {new_state!r}")
        allowed = LEGAL_TRANSITIONS.get(self.state, frozenset())
        if new_state not in allowed:
            raise ValueError(f"Illegal transition: {self.state} -> {new_state}")
        record = _TransitionRecord(
            from_state=self.state,
            to_state=new_state,
            timestamp=_utc_now(),
            owner=owner,
            contract_id=contract_id,
        )
        self.state_history.append(record)
        self.state = new_state
        self.updated_at = record.timestamp

    def validate(self) -> tuple[bool, list[str]]:
        errors: list[str] = []
        if not self.id:
            errors.append("id is required")
        if self.state not in VALID_KNOWLEDGE_STATES:
            errors.append(f"invalid state: {self.state!r}")
        if not self.scope:
            errors.append("scope is required")
        if not self.owner:
            errors.append("owner is required")
        return (len(errors) == 0, errors)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "state": self.state,
            "scope": self.scope,
            "owner": self.owner,
            "evidence_ids": list(self.evidence_ids),
            "supersession_links": list(self.supersession_links),
            "expiry": self.expiry.isoformat() if self.expiry else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "state_history": [
                {
                    "from_state": r.from_state,
                    "to_state": r.to_state,
                    "timestamp": r.timestamp.isoformat(),
                    "owner": r.owner,
                    "contract_id": r.contract_id,
                }
                for r in self.state_history
            ],
        }


# ---------------------------------------------------------------------------
# AuditRecord  (append-only audit log, LAW-024 Accountability)
# ---------------------------------------------------------------------------


@dataclass
class AuditRecord:
    """Immutable audit-entry for every write / transition / authorisation."""

    id: str = field(default_factory=lambda: str(uuid4()))
    record_type: str = ""
    record_id: str = ""
    action: str = ""
    caller_identity: str = ""
    authorising_interface: str = ""
    timestamp: datetime = field(default_factory=_utc_now)
    details: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> tuple[bool, list[str]]:
        errors: list[str] = []
        if not self.id:
            errors.append("id is required")
        if not self.record_type:
            errors.append("record_type is required")
        if not self.record_id:
            errors.append("record_id is required")
        if not self.action:
            errors.append("action is required")
        if not self.caller_identity:
            errors.append("caller_identity is required")
        if not self.authorising_interface:
            errors.append("authorising_interface is required")
        return (len(errors) == 0, errors)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "record_type": self.record_type,
            "record_id": self.record_id,
            "action": self.action,
            "caller_identity": self.caller_identity,
            "authorising_interface": self.authorising_interface,
            "timestamp": self.timestamp.isoformat(),
            "details": dict(self.details),
        }


# ---------------------------------------------------------------------------
# MemoryClass  (plan/09: 7 memory classes)
# ---------------------------------------------------------------------------


class MemoryClass(StrEnum):
    """The 7 memory classes defined in plan/09.

    Each class is a separate logical store; no cross-class joins at storage layer
    (LAW-034 responsibility separation).
    """

    MEM_W = "MEM-W"  # Working memory — volatile, per-process
    MEM_E = "MEM-E"  # Evidence memory — append-only
    MEM_K = "MEM-K"  # Knowledge memory — state transitions only
    MEM_M = "MEM-M"  # Model memory — versioned
    MEM_D = "MEM-D"  # Decision memory — append-only audit
    MEM_P = "MEM-P"  # Process memory — append-only
    MEM_U = "MEM-U"  # Domain memory (UJIS) — read-only mirror


# ---------------------------------------------------------------------------
# EnforcementControl  (maps LAW to enforcement point)
# ---------------------------------------------------------------------------


@dataclass
class EnforcementControl:
    """An enforceable control tied to a specific law (LAW-###).

    enforcement_point values: acquisition | transition | write | read | pipeline
    """

    id: str = ""
    law_id: str = ""
    description: str = ""
    enforcement_point: str = "write"

    def __post_init__(self) -> None:
        if self.enforcement_point not in VALID_ENFORCEMENT_POINTS:
            raise ValueError(f"Invalid enforcement_point: {self.enforcement_point!r}")

    def validate(self) -> tuple[bool, list[str]]:
        errors: list[str] = []
        if not self.id:
            errors.append("id is required")
        if not self.law_id:
            errors.append("law_id is required")
        if not self.description:
            errors.append("description is required")
        if self.enforcement_point not in VALID_ENFORCEMENT_POINTS:
            errors.append(f"invalid enforcement_point: {self.enforcement_point!r}")
        return (len(errors) == 0, errors)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "law_id": self.law_id,
            "description": self.description,
            "enforcement_point": self.enforcement_point,
        }


# ---------------------------------------------------------------------------
# Recommendation & EvolutionProposal  (LAW-006 Rule 6, LAW-016)
# ---------------------------------------------------------------------------


class RecommendationType(StrEnum):
    """Types of recommendations that can be made."""

    ACQUIRE = "acquire"  # Recommend acquiring new knowledge/evidence
    TRANSITION = "transition"  # Recommend state transition
    SUPERSEDE = "supersede"  # Recommend superseding existing knowledge
    RETRACT = "retract"  # Recommend retracting knowledge
    EVOLVE = "evolve"  # Recommend evolution of schema/process
    COMPLIANCE = "compliance"  # Recommend compliance action


class RecommendationStatus(StrEnum):
    """Status of a recommendation."""

    PROPOSED = "proposed"
    UNDER_REVIEW = "under_review"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    IMPLEMENTED = "implemented"
    EXPIRED = "expired"


@dataclass
class Recommendation:
    """A recommendation for action (LAW-006 Rule 6: recommendations are advisory only).

    Recommendations NEVER directly mutate state. They must be reviewed and
    explicitly accepted before any state change occurs. Pilot ceiling: A4.
    """

    id: str = field(default_factory=lambda: _generate_id("REC"))
    recommendation_type: RecommendationType = RecommendationType.ACQUIRE
    target_id: str = ""  # ID of item being recommended for action
    target_type: str = ""  # "knowledge_claim", "evidence", etc.
    proposed_by: str = ""
    proposed_at: datetime = field(default_factory=_utc_now)
    rationale: str = ""
    status: RecommendationStatus = RecommendationStatus.PROPOSED
    reviewed_by: str | None = None
    reviewed_at: datetime | None = None
    review_notes: str = ""
    authority_level_required: str = "A4"  # Minimum authority to act on this
    expiry: datetime | None = None

    def __post_init__(self) -> None:
        if not self.id or not self.id.startswith("REC-"):
            self.id = _generate_id("REC")
        if isinstance(self.recommendation_type, str):
            self.recommendation_type = RecommendationType(self.recommendation_type)
        if isinstance(self.status, str):
            self.status = RecommendationStatus(self.status)

    def validate(self) -> tuple[bool, list[str]]:
        errors: list[str] = []
        if not self.id:
            errors.append("id is required")
        if not self.target_id:
            errors.append("target_id is required")
        if not self.target_type:
            errors.append("target_type is required")
        if not self.proposed_by:
            errors.append("proposed_by is required")
        if not self.rationale:
            errors.append("rationale is required")
        if self.recommendation_type not in RecommendationType:
            errors.append(f"invalid recommendation_type: {self.recommendation_type!r}")
        if self.status not in RecommendationStatus:
            errors.append(f"invalid status: {self.status!r}")
        return (len(errors) == 0, errors)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "recommendation_type": self.recommendation_type.value,
            "target_id": self.target_id,
            "target_type": self.target_type,
            "proposed_by": self.proposed_by,
            "proposed_at": self.proposed_at.isoformat(),
            "rationale": self.rationale,
            "status": self.status.value,
            "reviewed_by": self.reviewed_by,
            "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None,
            "review_notes": self.review_notes,
            "authority_level_required": self.authority_level_required,
            "expiry": self.expiry.isoformat() if self.expiry else None,
        }

    def accept(self, reviewer: str, notes: str = "") -> None:
        """Mark recommendation as accepted (requires explicit human action)."""
        self.status = RecommendationStatus.ACCEPTED
        self.reviewed_by = reviewer
        self.reviewed_at = _utc_now()
        self.review_notes = notes

    def reject(self, reviewer: str, notes: str = "") -> None:
        """Mark recommendation as rejected."""
        self.status = RecommendationStatus.REJECTED
        self.reviewed_by = reviewer
        self.reviewed_at = _utc_now()
        self.review_notes = notes

    def mark_implemented(self) -> None:
        """Mark as implemented after acceptance."""
        if self.status != RecommendationStatus.ACCEPTED:
            raise ValueError("Only accepted recommendations can be implemented")
        self.status = RecommendationStatus.IMPLEMENTED


class EvolutionProposalStatus(StrEnum):
    """Status of an evolution proposal."""

    DRAFT = "draft"
    SUBMITTED = "submitted"
    UNDER_ASSESSMENT = "under_assessment"
    APPROVED = "approved"
    REJECTED = "rejected"
    IMPLEMENTED = "implemented"
    ROLLED_BACK = "rolled_back"


@dataclass
class EvolutionProposal:
    """Proposal for evolving the system (schema, laws, processes, interfaces).

    LAW-016: Evolution proposals are governed by CACA gates.
    LAW-006 Rule 6: Proposals are advisory until approved and implemented.
    Authority ceiling for pilot: A4 (recommendation only).
    """

    id: str = field(default_factory=lambda: _generate_id("EVO"))
    title: str = ""
    description: str = ""
    proposed_by: str = ""
    proposed_at: datetime = field(default_factory=_utc_now)
    affects: list[str] = field(default_factory=list)  # Laws, schemas, interfaces affected
    migration_plan: str = ""
    rollback_plan: str = ""
    risk_assessment: str = ""
    status: EvolutionProposalStatus = EvolutionProposalStatus.DRAFT
    assessed_by: str | None = None
    assessed_at: datetime | None = None
    assessment_notes: str = ""
    required_gates: list[str] = field(default_factory=list)  # CACA gates required
    authority_level_required: str = "A7"  # A7 = can propose evolution
    implemented_at: datetime | None = None
    rolled_back_at: datetime | None = None

    def __post_init__(self) -> None:
        if not self.id or not self.id.startswith("EVO-"):
            self.id = _generate_id("EVO")
        if isinstance(self.status, str):
            self.status = EvolutionProposalStatus(self.status)

    def validate(self) -> tuple[bool, list[str]]:
        errors: list[str] = []
        if not self.id:
            errors.append("id is required")
        if not self.title:
            errors.append("title is required")
        if not self.description:
            errors.append("description is required")
        if not self.proposed_by:
            errors.append("proposed_by is required")
        if not self.migration_plan:
            errors.append("migration_plan is required")
        if not self.rollback_plan:
            errors.append("rollback_plan is required")
        if not self.risk_assessment:
            errors.append("risk_assessment is required")
        if self.status not in EvolutionProposalStatus:
            errors.append(f"invalid status: {self.status!r}")
        return (len(errors) == 0, errors)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "proposed_by": self.proposed_by,
            "proposed_at": self.proposed_at.isoformat(),
            "affects": list(self.affects),
            "migration_plan": self.migration_plan,
            "rollback_plan": self.rollback_plan,
            "risk_assessment": self.risk_assessment,
            "status": self.status.value,
            "assessed_by": self.assessed_by,
            "assessed_at": self.assessed_at.isoformat() if self.assessed_at else None,
            "assessment_notes": self.assessment_notes,
            "required_gates": list(self.required_gates),
            "authority_level_required": self.authority_level_required,
            "implemented_at": self.implemented_at.isoformat() if self.implemented_at else None,
            "rolled_back_at": self.rolled_back_at.isoformat() if self.rolled_back_at else None,
        }

    def submit(self) -> None:
        """Submit proposal for assessment."""
        if self.status != EvolutionProposalStatus.DRAFT:
            raise ValueError("Only draft proposals can be submitted")
        self.status = EvolutionProposalStatus.SUBMITTED

    def start_assessment(self, assessor: str) -> None:
        """Begin CACA assessment."""
        if self.status != EvolutionProposalStatus.SUBMITTED:
            raise ValueError("Only submitted proposals can be assessed")
        self.status = EvolutionProposalStatus.UNDER_ASSESSMENT
        self.assessed_by = assessor
        self.assessed_at = _utc_now()

    def approve(self, notes: str = "") -> None:
        """Approve after assessment."""
        if self.status != EvolutionProposalStatus.UNDER_ASSESSMENT:
            raise ValueError("Only assessed proposals can be approved")
        self.status = EvolutionProposalStatus.APPROVED
        self.assessment_notes = notes

    def reject(self, notes: str = "") -> None:
        """Reject after assessment."""
        if self.status != EvolutionProposalStatus.UNDER_ASSESSMENT:
            raise ValueError("Only assessed proposals can be rejected")
        self.status = EvolutionProposalStatus.REJECTED
        self.assessment_notes = notes

    def implement(self) -> None:
        """Mark as implemented."""
        if self.status != EvolutionProposalStatus.APPROVED:
            raise ValueError("Only approved proposals can be implemented")
        self.status = EvolutionProposalStatus.IMPLEMENTED
        self.implemented_at = _utc_now()

    def rollback(self, reason: str = "") -> None:
        """Roll back implementation."""
        if self.status != EvolutionProposalStatus.IMPLEMENTED:
            raise ValueError("Only implemented proposals can be rolled back")
        self.status = EvolutionProposalStatus.ROLLED_BACK
        self.rolled_back_at = _utc_now()
        self.assessment_notes = reason
