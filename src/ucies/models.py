"""UCIES core domain model — pilot scope.

Every class here is a first-class entity in the governed interfaces.  IDs follow
the namespace rules in plan/02 (col 2).  All 14 epistemic statuses are taken from
registry/ontology/epistemic-statuses.yaml; all 12 knowledge states from
registry/ontology/knowledge-states.yaml; memory classes from plan/09.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import InitVar, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from math import isfinite
from types import MappingProxyType
from typing import Any, Callable, Mapping
from uuid import UUID, uuid4


# ---------------------------------------------------------------------------
# Ontology constants  (source of truth: registry YAML files)
# ---------------------------------------------------------------------------

VALID_EPISTEMIC_STATUSES: frozenset[str] = frozenset({
    "OBSERVED", "REPORTED", "RECORDED", "INFERRED", "HYPOTHESISED",
    "ASSUMED", "SIMULATED", "EXPERIMENTALLY_VALIDATED",
    "INDEPENDENTLY_VERIFIED", "DISPUTED", "UNKNOWN", "INACCESSIBLE",
    "UNOBSERVABLE", "INAPPLICABLE",
})

VALID_KNOWLEDGE_STATES: frozenset[str] = frozenset({
    "NEWLY_ACQUIRED", "UNDER_ASSESSMENT", "VERIFIED",
    "CONDITIONALLY_ACCEPTED", "ACCEPTED_WITHIN_SCOPE", "DISPUTED",
    "REJECTED", "QUARANTINED", "SUPERSEDED", "EXPIRED",
    "RETRACTED", "WITHDRAWN",
})

# Legal transitions:  from_state -> set of allowed to_states
# Source: plan/02 requirements, spec §10
LEGAL_TRANSITIONS: dict[str, frozenset[str]] = {
    "NEWLY_ACQUIRED":          frozenset({"UNDER_ASSESSMENT", "REJECTED", "WITHDRAWN"}),
    "UNDER_ASSESSMENT":        frozenset({"VERIFIED", "CONDITIONALLY_ACCEPTED", "DISPUTED", "REJECTED", "WITHDRAWN"}),
    "VERIFIED":                frozenset({"ACCEPTED_WITHIN_SCOPE", "CONDITIONALLY_ACCEPTED", "SUPERSEDED", "RETRACTED"}),
    "CONDITIONALLY_ACCEPTED":  frozenset({"ACCEPTED_WITHIN_SCOPE", "SUPERSEDED", "RETRACTED", "EXPIRED"}),
    "ACCEPTED_WITHIN_SCOPE":   frozenset({"SUPERSEDED", "RETRACTED", "EXPIRED"}),
    "DISPUTED":                frozenset({"UNDER_ASSESSMENT", "REJECTED", "SUPERSEDED"}),
    "REJECTED":                frozenset({"SUPERSEDED"}),
    "QUARANTINED":             frozenset({"UNDER_ASSESSMENT", "SUPERSEDED", "RETRACTED"}),
    "SUPERSEDED":              frozenset(),
    "EXPIRED":                 frozenset(),
    "RETRACTED":               frozenset(),
    "WITHDRAWN":               frozenset(),
}

VALID_ENFORCEMENT_POINTS: frozenset[str] = frozenset({
    "acquisition", "transition", "write", "read", "pipeline",
})


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _set_once(instance: object, name: str, value: Any, message: str) -> None:
    """Assign an uninitialized slotted snapshot field exactly once."""
    try:
        object.__getattribute__(instance, name)
    except AttributeError:
        object.__setattr__(instance, name, value)
        return
    raise AttributeError(message)


IdProvider = Callable[[str], str]
_ID_UNSET = object()


def _generate_id(prefix: str, provider: IdProvider | None = None) -> str:
    """Generate a collision-resistant, process-independent provisional ID.

    Providers must be concurrency-safe and return a canonical UUIDv4 in the
    requested namespace. The default avoids a shared counter that collides
    across threads/processes. This does not provide durable registry guarantees.
    """
    if provider is not None:
        return provider(prefix)
    return f"{prefix}-{uuid4()}"


def _validate_id(value: str, prefix: str) -> None:
    """Reject malformed imported IDs instead of silently replacing identity."""
    namespace = f"{prefix}-"
    if not isinstance(value, str) or not value.startswith(namespace):
        raise ValueError(f"id must use the {namespace}<UUIDv4> namespace")
    suffix = value[len(namespace):]
    try:
        parsed = UUID(suffix)
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError(f"id must contain a canonical UUIDv4 after {namespace}") from exc
    if parsed.version != 4 or str(parsed) != suffix:
        raise ValueError(f"id must contain a canonical UUIDv4 after {namespace}")


def _compute_hash(payload: dict[str, Any]) -> str:
    """Hash a deterministic JSON representation rather than delimiter-joined text."""
    canonical = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _freeze_json(value: Any) -> Any:
    """Copy JSON data into immutable containers for local audit-record safety."""
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not isfinite(value):
            raise ValueError("audit details must not contain non-finite numbers")
        return value
    if isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            raise ValueError("audit detail object keys must be strings")
        return MappingProxyType({key: _freeze_json(child) for key, child in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_json(child) for child in value)
    raise ValueError(f"audit details must contain JSON values, got {type(value).__name__}")


def _thaw_json(value: Any) -> Any:
    """Return a detached JSON-compatible copy of immutable audit details."""
    if isinstance(value, dict) or isinstance(value, MappingProxyType):
        return {key: _thaw_json(child) for key, child in value.items()}
    if isinstance(value, tuple):
        return [_thaw_json(child) for child in value]
    return value


# ---------------------------------------------------------------------------
# AcquiredItem  (Law-003: Epistemic Integrity)
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class AcquiredItem:
    """Any item entering the system — must carry an epistemic status (LAW-003)."""

    id: str = field(default=_ID_UNSET)  # type: ignore[assignment]
    id_provider: InitVar[IdProvider | None] = None
    name: str = ""
    epistemic_status: str = ""
    source: str = ""
    acquisition_method: str = ""
    timestamp: datetime = field(default_factory=_utc_now)
    owner: str = ""
    context: dict[str, Any] = field(default_factory=lambda: {
        "domain": "", "scope": "", "classification": "",
    })

    def __setattr__(self, name: str, value: Any) -> None:
        _set_once(self, name, value, f"{name} is immutable on an acquired-item snapshot")

    def __post_init__(self, id_provider: IdProvider | None) -> None:
        if self.id is _ID_UNSET:
            object.__setattr__(self, "id", _generate_id("AIT", id_provider))
        _validate_id(self.id, "AIT")
        if not isinstance(self.epistemic_status, str) or self.epistemic_status not in VALID_EPISTEMIC_STATUSES:
            raise ValueError(
                f"epistemic_status must be one of {sorted(VALID_EPISTEMIC_STATUSES)}, "
                f"got {self.epistemic_status!r}"
            )
        if not isinstance(self.context, dict):
            raise ValueError("context must be a JSON object")
        object.__setattr__(self, "context", _freeze_json(self.context))

    def validate(self) -> tuple[bool, list[str]]:
        errors: list[str] = []
        if not isinstance(self.id, str) or not self.id.strip():
            errors.append("id is required")
        if not isinstance(self.name, str) or not self.name.strip():
            errors.append("name is required")
        if not isinstance(self.epistemic_status, str) or not self.epistemic_status:
            errors.append("epistemic_status is required")
        elif self.epistemic_status not in VALID_EPISTEMIC_STATUSES:
            errors.append(f"invalid epistemic_status: {self.epistemic_status!r}")
        if not isinstance(self.source, str) or not self.source.strip():
            errors.append("source is required")
        if not isinstance(self.acquisition_method, str) or not self.acquisition_method.strip():
            errors.append("acquisition_method is required")
        if not isinstance(self.owner, str) or not self.owner.strip():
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
            "context": _thaw_json(self.context),
        }


# ---------------------------------------------------------------------------
# EvidenceRecord  (Law-006: Evidence Integrity)
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class EvidenceRecord:
    """Provenance record — LAW-006 enforcement (source, method, timestamp, status)."""

    id: str = field(default=_ID_UNSET)  # type: ignore[assignment]
    id_provider: InitVar[IdProvider | None] = None
    source: str = ""
    acquisition_method: str = ""
    timestamp: datetime = field(default_factory=_utc_now)
    epistemic_status: str = ""
    confidence: float = 0.5
    supersession_links: tuple[str, ...] | list[str] = field(default_factory=list)
    integrity_hash: str = ""

    def __setattr__(self, name: str, value: Any) -> None:
        _set_once(self, name, value, f"{name} is immutable on an evidence snapshot")

    def __post_init__(self, id_provider: IdProvider | None) -> None:
        if self.id is _ID_UNSET:
            object.__setattr__(self, "id", _generate_id("EV", id_provider))
        _validate_id(self.id, "EV")
        if not isinstance(self.epistemic_status, str) or self.epistemic_status not in VALID_EPISTEMIC_STATUSES:
            raise ValueError(
                f"epistemic_status must be one of {sorted(VALID_EPISTEMIC_STATUSES)}, "
                f"got {self.epistemic_status!r}"
            )
        if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)) or not 0 <= self.confidence <= 1:
            raise ValueError(f"confidence must be 0-1, got {self.confidence}")
        if not isinstance(self.timestamp, datetime) or self.timestamp.tzinfo is None or self.timestamp.utcoffset() is None:
            raise ValueError("timestamp must include a timezone")
        if not isinstance(self.supersession_links, (list, tuple)) or any(
            not isinstance(link, str) or not link.strip()
            for link in self.supersession_links
        ):
            raise ValueError("supersession_links must be a list or tuple of non-empty record IDs")
        object.__setattr__(
            self, "supersession_links", tuple(link.strip() for link in self.supersession_links)
        )
        # Preserve a supplied digest so validate() can detect altered imports.
        if not self.integrity_hash:
            object.__setattr__(self, "integrity_hash", self.calculate_integrity_hash())

    def integrity_payload(self) -> dict[str, Any]:
        return {
            "schema": "ucies-evidence-v1",
            "id": self.id,
            "source": self.source,
            "acquisition_method": self.acquisition_method,
            "timestamp": self.timestamp.isoformat(),
            "epistemic_status": self.epistemic_status,
            "confidence": self.confidence,
            "supersession_links": list(self.supersession_links),
        }

    def calculate_integrity_hash(self) -> str:
        """Return a change-detection digest, not a signature or source-authenticity proof."""
        return _compute_hash(self.integrity_payload())

    def validate(self) -> tuple[bool, list[str]]:
        errors: list[str] = []
        if not isinstance(self.id, str) or not self.id.strip():
            errors.append("id is required")
        if not isinstance(self.source, str) or not self.source.strip():
            errors.append("source is required")
        if not isinstance(self.acquisition_method, str) or not self.acquisition_method.strip():
            errors.append("acquisition_method is required")
        if not isinstance(self.epistemic_status, str) or not self.epistemic_status:
            errors.append("epistemic_status is required")
        elif self.epistemic_status not in VALID_EPISTEMIC_STATUSES:
            errors.append(f"invalid epistemic_status: {self.epistemic_status!r}")
        if (
            isinstance(self.confidence, bool)
            or not isinstance(self.confidence, (int, float))
            or not 0 <= self.confidence <= 1
        ):
            errors.append("confidence must be between 0 and 1")
        if not isinstance(self.supersession_links, tuple) or any(
            not isinstance(link, str) or not link.strip()
            for link in self.supersession_links
        ):
            errors.append("supersession_links must be an immutable tuple of non-empty record IDs")
        if not isinstance(self.timestamp, datetime) or self.timestamp.tzinfo is None or self.timestamp.utcoffset() is None:
            errors.append("timestamp must include a timezone")
        if not self.integrity_hash:
            errors.append("integrity_hash is required")
        else:
            try:
                if self.integrity_hash != self.calculate_integrity_hash():
                    errors.append("integrity_hash does not match canonical evidence fields")
            except (AttributeError, TypeError, ValueError, OverflowError):
                errors.append("canonical evidence fields cannot be serialized")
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

@dataclass(frozen=True, slots=True)
class _TransitionRecord:
    from_state: str
    to_state: str
    timestamp: datetime
    owner: str
    contract_id: str


@dataclass(slots=True)
class KnowledgeClaim:
    """Knowledge item with 12-state machine and full transition history.

    LAW-015: superseded/expired/retracted/withdrawn items remain retrievable.
    LAW-024: every transition carries owner + authorising interface.
    """

    id: str = field(default=_ID_UNSET)  # type: ignore[assignment]
    id_provider: InitVar[IdProvider | None] = None
    state: str = "NEWLY_ACQUIRED"
    scope: str = ""
    owner: str = ""
    evidence_ids: tuple[str, ...] | list[str] = field(default_factory=list)
    supersession_links: tuple[str, ...] | list[str] = field(default_factory=list)
    expiry: datetime | None = None
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)
    state_history: tuple[_TransitionRecord, ...] = field(default_factory=tuple)

    def __setattr__(self, name: str, value: Any) -> None:
        _set_once(
            self,
            name,
            value,
            f"{name} is immutable on a claim snapshot; create a successor or use transition()",
        )

    def __post_init__(self, id_provider: IdProvider | None) -> None:
        if self.id is _ID_UNSET:
            object.__setattr__(self, "id", _generate_id("KNO", id_provider))
        _validate_id(self.id, "KNO")
        if not isinstance(self.state, str) or self.state not in VALID_KNOWLEDGE_STATES:
            raise ValueError(
                f"state must be one of {sorted(VALID_KNOWLEDGE_STATES)}, got {self.state!r}"
            )
        if self.state != "NEWLY_ACQUIRED":
            raise ValueError("new knowledge claims must start in NEWLY_ACQUIRED and advance through transition()")
        if not isinstance(self.state_history, (list, tuple)) or self.state_history:
            raise ValueError("new knowledge claims cannot import unverified state history")
        for field_name in ("evidence_ids", "supersession_links"):
            values = getattr(self, field_name)
            if not isinstance(values, (list, tuple)) or any(
                not isinstance(value, str) or not value.strip() for value in values
            ):
                raise ValueError(f"{field_name} must be a list or tuple of non-empty IDs")
            object.__setattr__(self, field_name, tuple(value.strip() for value in values))
        object.__setattr__(self, "state_history", tuple(self.state_history))
        for field_name in ("created_at", "updated_at"):
            value = getattr(self, field_name)
            if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
                raise ValueError(f"{field_name} must include a timezone")
        if self.expiry is not None and (
            not isinstance(self.expiry, datetime)
            or self.expiry.tzinfo is None
            or self.expiry.utcoffset() is None
        ):
            raise ValueError("expiry must include a timezone")

    def transition(self, new_state: str, owner: str, contract_id: str) -> None:
        """Apply a legal state transition.  Raises ValueError on illegal moves."""
        if not isinstance(owner, str) or not owner.strip():
            raise ValueError("transition owner is required")
        if not isinstance(contract_id, str) or not contract_id.strip():
            raise ValueError("authorising contract/interface ID is required")
        owner = owner.strip()
        contract_id = contract_id.strip()
        if not isinstance(new_state, str) or new_state not in VALID_KNOWLEDGE_STATES:
            raise ValueError(f"Invalid state: {new_state!r}")
        allowed = LEGAL_TRANSITIONS.get(self.state, frozenset())
        if new_state not in allowed:
            raise ValueError(
                f"Illegal transition {self.state} -> {new_state}; "
                f"allowed: {sorted(allowed)}"
            )
        record = _TransitionRecord(
            from_state=self.state,
            to_state=new_state,
            timestamp=_utc_now(),
            owner=owner,
            contract_id=contract_id,
        )
        object.__setattr__(self, "state_history", (*self.state_history, record))
        object.__setattr__(self, "state", new_state)
        object.__setattr__(self, "updated_at", record.timestamp)

    def validate(self) -> tuple[bool, list[str]]:
        errors: list[str] = []
        if not isinstance(self.id, str) or not self.id.strip():
            errors.append("id is required")
        if not isinstance(self.state, str) or self.state not in VALID_KNOWLEDGE_STATES:
            errors.append(f"invalid state: {self.state!r}")
        if not isinstance(self.scope, str) or not self.scope.strip():
            errors.append("scope is required")
        if not isinstance(self.owner, str) or not self.owner.strip():
            errors.append("owner is required")
        for field_name in ("created_at", "updated_at"):
            value = getattr(self, field_name)
            if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
                errors.append(f"{field_name} must include a timezone")
        if self.expiry is not None and (
            not isinstance(self.expiry, datetime)
            or self.expiry.tzinfo is None
            or self.expiry.utcoffset() is None
        ):
            errors.append("expiry must include a timezone")
        for field_name in ("evidence_ids", "supersession_links"):
            values = getattr(self, field_name)
            if not isinstance(values, tuple) or any(not isinstance(value, str) or not value.strip() for value in values):
                errors.append(f"{field_name} must be an immutable tuple of non-empty IDs")
        if not isinstance(self.state_history, tuple):
            errors.append("state_history must be an immutable tuple")
        else:
            history_state = "NEWLY_ACQUIRED"
            for entry in self.state_history:
                if not isinstance(entry, _TransitionRecord):
                    errors.append("state_history contains an invalid transition record")
                    break
                if (
                    not isinstance(entry.from_state, str)
                    or not isinstance(entry.to_state, str)
                    or entry.from_state != history_state
                    or entry.to_state not in LEGAL_TRANSITIONS.get(history_state, frozenset())
                ):
                    errors.append("state_history contains an illegal or discontinuous transition")
                    break
                if (
                    not isinstance(entry.timestamp, datetime)
                    or entry.timestamp.tzinfo is None
                    or entry.timestamp.utcoffset() is None
                    or not isinstance(entry.owner, str)
                    or not entry.owner.strip()
                    or not isinstance(entry.contract_id, str)
                    or not entry.contract_id.strip()
                ):
                    errors.append("state_history contains an incomplete transition record")
                    break
                history_state = entry.to_state
            if history_state != self.state:
                errors.append("state does not match its recorded transition history")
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

@dataclass(frozen=True, slots=True)
class AuditRecord:
    """Immutable audit-entry for every write / transition / authorisation."""

    id: str = field(default=_ID_UNSET)  # type: ignore[assignment]
    id_provider: InitVar[IdProvider | None] = None
    record_type: str = ""
    record_id: str = ""
    action: str = ""
    caller_identity: str = ""
    authorising_interface: str = ""
    timestamp: datetime = field(default_factory=_utc_now)
    details: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self, id_provider: IdProvider | None) -> None:
        if self.id is _ID_UNSET:
            object.__setattr__(self, "id", _generate_id("AUD", id_provider))
        _validate_id(self.id, "AUD")
        if not isinstance(self.timestamp, datetime) or self.timestamp.tzinfo is None or self.timestamp.utcoffset() is None:
            raise ValueError("timestamp must include a timezone")
        if not isinstance(self.details, dict):
            raise ValueError("audit details must be an object")
        object.__setattr__(self, "details", _freeze_json(self.details))

    def validate(self) -> tuple[bool, list[str]]:
        errors: list[str] = []
        if not isinstance(self.id, str) or not self.id.strip():
            errors.append("id is required")
        if not isinstance(self.record_type, str) or not self.record_type.strip():
            errors.append("record_type is required")
        if not isinstance(self.record_id, str) or not self.record_id.strip():
            errors.append("record_id is required")
        if not isinstance(self.action, str) or not self.action.strip():
            errors.append("action is required")
        if not isinstance(self.caller_identity, str) or not self.caller_identity.strip():
            errors.append("caller_identity is required")
        if not isinstance(self.authorising_interface, str) or not self.authorising_interface.strip():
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
            "details": _thaw_json(self.details),
        }


# ---------------------------------------------------------------------------
# MemoryClass  (plan/09: 7 memory classes)
# ---------------------------------------------------------------------------

class MemoryClass(str, Enum):
    """The 7 memory classes defined in plan/09.

    Each class is a separate logical store; no cross-class joins at storage layer
    (LAW-034 responsibility separation).
    """

    MEM_W = "MEM-W"   # Working memory — volatile, per-process
    MEM_E = "MEM-E"   # Evidence memory — append-only
    MEM_K = "MEM-K"   # Knowledge memory — state transitions only
    MEM_M = "MEM-M"   # Model memory — versioned
    MEM_D = "MEM-D"   # Decision memory — append-only audit
    MEM_P = "MEM-P"   # Process memory — append-only
    MEM_U = "MEM-U"   # Domain memory (UJIS) — read-only mirror


# ---------------------------------------------------------------------------
# EnforcementControl  (maps LAW to enforcement point)
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class EnforcementControl:
    """An enforceable control tied to a specific law (LAW-###).

    enforcement_point values: acquisition | transition | write | read | pipeline
    """

    id: str = ""
    law_id: str = ""
    description: str = ""
    enforcement_point: str = "write"

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not self.id.strip():
            raise ValueError("id is required")
        if not isinstance(self.law_id, str) or not self.law_id.strip():
            raise ValueError("law_id is required")
        if not isinstance(self.description, str) or not self.description.strip():
            raise ValueError("description is required")
        if not isinstance(self.enforcement_point, str):
            raise ValueError("enforcement_point must be a string")
        if self.enforcement_point not in VALID_ENFORCEMENT_POINTS:
            raise ValueError(
                f"enforcement_point must be one of {sorted(VALID_ENFORCEMENT_POINTS)}, "
                f"got {self.enforcement_point!r}"
            )

    def validate(self) -> tuple[bool, list[str]]:
        errors: list[str] = []
        if not isinstance(self.id, str) or not self.id.strip():
            errors.append("id is required")
        if not isinstance(self.law_id, str) or not self.law_id.strip():
            errors.append("law_id is required")
        if not isinstance(self.description, str) or not self.description.strip():
            errors.append("description is required")
        if not isinstance(self.enforcement_point, str) or self.enforcement_point not in VALID_ENFORCEMENT_POINTS:
            errors.append(f"invalid enforcement_point: {self.enforcement_point!r}")
        return (len(errors) == 0, errors)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "law_id": self.law_id,
            "description": self.description,
            "enforcement_point": self.enforcement_point,
        }
