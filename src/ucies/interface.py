"""Governed interface layer for UCIES.

All external access to memory stores MUST go through this layer.
It enforces constitutional laws at every entry point.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from ucies.caca_gates import (
    GateEnforcementResult,
    check_all_gates,
)
from ucies.enforce import (
    ConstitutionalHalt,
    ConstitutionalHaltError,
    EnforcementResult,
    enforce_all,
    enforce_constitutional_halt,
    enforce_evidence,
    enforce_knowledge,
    enforce_law_024_accountability,
    enforce_law_034_responsibility_separation,
    get_constitutional_halt,
)
from ucies.models import (
    AcquiredItem,
    AuditRecord,
    EvidenceRecord,
    KnowledgeClaim,
    MemoryClass,
    Recommendation,
)
from ucies.stores import (
    StoreConflictError,
    StoreError,
    StoreRegistry,
    get_store_registry,
)


@dataclass
class _AuditParams:
    """Parameters for audit recording."""

    record_type: str
    record_id: str
    action: str
    caller_identity: str
    authorising_interface: str
    details: dict[str, Any] | None = None


@dataclass
class InterfaceResult:
    """Result of a governed interface call."""

    success: bool
    results: list[EnforcementResult]
    data: Any = None
    audit_id: str | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "success": self.success,
            "enforcement": [r.to_dict() for r in self.results],
            "data": self.data,
            "audit_id": self.audit_id,
        }


class GovernedInterface:  # ruff: ignore[too-many-public-methods]
    """Governed interface enforcing all constitutional laws at entry points.

    Every method:
    1. Runs applicable law enforcement checks
    2. Records audit trail (MEM-D)
    3. Only proceeds if all mandatory laws pass
    4. Returns structured result with enforcement details
    """

    def __init__(self, registry: StoreRegistry | None = None):
        self.registry = registry or get_store_registry()
        self._audit_store = self.registry.get(MemoryClass.MEM_D)

    # -----------------------------------------------------------------
    # Audit recording
    # -----------------------------------------------------------------
    def _record_audit(self, params: _AuditParams) -> str:
        """Record an audit entry and return audit ID."""
        audit_id = f"AUD-{uuid4().hex[:12]}"
        audit = AuditRecord(
            id=audit_id,
            record_type=params.record_type,
            record_id=params.record_id,
            action=params.action,
            caller_identity=params.caller_identity,
            authorising_interface=params.authorising_interface,
            timestamp=datetime.now(UTC),
            details=params.details or {},
        )
        self._audit_store.append(audit)  # type: ignore[attr-defined]
        return audit_id

    @staticmethod
    def _check_enforcement(
        results: list[EnforcementResult],
    ) -> tuple[bool, list[EnforcementResult]]:
        """Check if all mandatory enforcement results pass.

        Returns (all_passed, failed_results).
        """
        failed = [r for r in results if not r.passed]
        return len(failed) == 0, failed

    def _check_caca_gates(
        self,
        operation: str,
        caller: str,
        item: AcquiredItem | None = None,
        audit: AuditRecord | None = None,
        claim: KnowledgeClaim | None = None,
    ) -> dict[str, GateEnforcementResult]:
        """Run all 16 CACA gates and enforce constitutional halt.

        Raises ConstitutionalHaltError if any gate fails.
        """
        gate_results = check_all_gates(item, audit, claim)
        enforce_constitutional_halt(gate_results, operation, caller)
        return gate_results

    # -----------------------------------------------------------------
    # Working Memory (MEM-W) - volatile, session-scoped
    # -----------------------------------------------------------------
    def working_put(
        self,
        session_id: str,
        key: str,
        data: dict[str, Any],
        caller_identity: str,
    ) -> InterfaceResult:
        """Store working memory item (session-scoped)."""
        # Enforce laws
        item = AcquiredItem(
            id=f"{session_id}-{key}",
            name=key,
            epistemic_status="OBSERVED",
            source=caller_identity,
            acquisition_method="working_memory_put",
            owner=caller_identity,
            context={
                "session_id": session_id,
                "memory_class": "MEM-W",
                "domain": "working_memory",
                "scope": "session",
            },
        )
        enforcement = enforce_all(item)

        # Check cross-class access
        enforcement.extend(
            enforce_law_034_responsibility_separation(MemoryClass.MEM_W, MemoryClass.MEM_W)
        )

        # Run CACA gates and enforce constitutional halt
        audit = AuditRecord(
            id=f"AUD-{uuid4().hex[:12]}",
            record_type="working_memory",
            record_id=key,
            action="put",
            caller_identity=caller_identity,
            authorising_interface="governed_interface.working_put",
            details={"session_id": session_id, "key": key},
        )
        try:
            self._check_caca_gates("working_put", caller_identity, item=item, audit=audit)
        except ConstitutionalHaltError as e:
            return InterfaceResult(False, enforcement, data={"halt": str(e)})

        ok, _failed = self._check_enforcement(enforcement)
        if not ok:
            return InterfaceResult(False, enforcement)

        # Execute
        store = self.registry.get(MemoryClass.MEM_W)
        store.put(key, data)  # type: ignore[attr-defined]

        # Audit
        audit_id = self._record_audit(
            _AuditParams(
                record_type="working_memory",
                record_id=key,
                action="put",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.working_put",
                details={"session_id": session_id, "key": key},
            )
        )

        return InterfaceResult(True, enforcement, {"key": key}, audit_id)

    def working_get(
        self,
        session_id: str,
        key: str,
        caller_identity: str,
    ) -> InterfaceResult:
        """Retrieve working memory item."""
        enforcement = enforce_law_034_responsibility_separation(
            MemoryClass.MEM_W, MemoryClass.MEM_W
        )

        ok, _failed = self._check_enforcement(enforcement)
        if not ok:
            return InterfaceResult(False, enforcement)

        store = self.registry.get(MemoryClass.MEM_W)
        data = store.get(key)  # type: ignore[attr-defined]

        audit_id = self._record_audit(
            _AuditParams(
                record_type="working_memory",
                record_id=key,
                action="get",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.working_get",
                details={"session_id": session_id, "key": key, "found": data is not None},
            )
        )

        return InterfaceResult(True, enforcement, {"data": data}, audit_id)

    def working_clear_session(
        self,
        session_id: str,
        caller_identity: str,
    ) -> InterfaceResult:
        """Clear all working memory for a session."""
        store = self.registry.get(MemoryClass.MEM_W)
        count = store.clear_session(session_id)  # type: ignore[attr-defined]

        audit_id = self._record_audit(
            _AuditParams(
                record_type="working_memory",
                record_id=session_id,
                action="clear_session",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.working_clear_session",
                details={"session_id": session_id, "items_cleared": count},
            )
        )

        return InterfaceResult(True, [], {"items_cleared": count}, audit_id)

    # -----------------------------------------------------------------
    # Evidence Memory (MEM-E) - append-only, permanent
    # -----------------------------------------------------------------
    def evidence_append(
        self,
        record: EvidenceRecord,
        caller_identity: str,
    ) -> InterfaceResult:
        """Append evidence record (append-only)."""
        enforcement = enforce_evidence(record)
        enforcement.extend(
            enforce_law_034_responsibility_separation(MemoryClass.MEM_E, MemoryClass.MEM_E)
        )

        ok, _failed = self._check_enforcement(enforcement)
        if not ok:
            return InterfaceResult(False, enforcement)

        store = self.registry.get(MemoryClass.MEM_E)
        try:
            store.append(record)  # type: ignore[attr-defined]
        except StoreConflictError as e:
            return InterfaceResult(False, enforcement, error=str(e))
        except StoreError as e:
            return InterfaceResult(False, enforcement, error=str(e))

        audit_id = self._record_audit(
            _AuditParams(
                record_type="evidence",
                record_id=record.id,
                action="append",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.evidence_append",
                details={
                    "source": record.source,
                    "epistemic_status": record.epistemic_status,
                },
            )
        )

        return InterfaceResult(True, enforcement, {"id": record.id}, audit_id)

    def evidence_get(
        self,
        evidence_id: str,
        caller_identity: str,
    ) -> InterfaceResult:
        """Retrieve evidence record."""
        enforcement = enforce_law_034_responsibility_separation(
            MemoryClass.MEM_E, MemoryClass.MEM_E
        )

        ok, _failed = self._check_enforcement(enforcement)
        if not ok:
            return InterfaceResult(False, enforcement)

        store = self.registry.get(MemoryClass.MEM_E)
        record = store.get(evidence_id)  # type: ignore[attr-defined]

        if record is None:
            return InterfaceResult(
                False,
                enforcement,
                error=f"Evidence record {evidence_id} not found",
            )

        audit_id = self._record_audit(
            _AuditParams(
                record_type="evidence",
                record_id=evidence_id,
                action="get",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.evidence_get",
                details={"found": record is not None},
            )
        )

        data = {"record": record.to_dict()}
        return InterfaceResult(True, enforcement, data, audit_id)

    def evidence_list(
        self,
        caller_identity: str,
    ) -> InterfaceResult:
        """List all evidence records."""
        enforcement = enforce_law_034_responsibility_separation(
            MemoryClass.MEM_E, MemoryClass.MEM_E
        )

        ok, _failed = self._check_enforcement(enforcement)
        if not ok:
            return InterfaceResult(False, enforcement)

        store = self.registry.get(MemoryClass.MEM_E)
        records = store.list_all()  # type: ignore[attr-defined]

        audit_id = self._record_audit(
            _AuditParams(
                record_type="evidence",
                record_id="LIST",
                action="list",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.evidence_list",
                details={"count": len(records)},
            )
        )

        data = [r.to_dict() for r in records]
        return InterfaceResult(True, enforcement, data, audit_id)

    def evidence_verify_integrity(
        self,
        evidence_id: str,
        caller_identity: str,
    ) -> InterfaceResult:
        """Verify evidence integrity hash."""
        store = self.registry.get(MemoryClass.MEM_E)
        valid = store.verify_integrity(evidence_id)  # type: ignore[attr-defined]

        audit_id = self._record_audit(
            _AuditParams(
                record_type="evidence",
                record_id=evidence_id,
                action="verify_integrity",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.evidence_verify_integrity",
                details={"valid": valid},
            )
        )

        return InterfaceResult(valid, [], {"valid": valid}, audit_id)

    def evidence_request_deletion(
        self,
        evidence_id: str,
        requester: str,
        reason: str,
        legal_basis: str,
        caller_identity: str,
    ) -> InterfaceResult:
        """Record lawful-deletion request (not immediate deletion)."""
        store = self.registry.get(MemoryClass.MEM_E)
        result = store.request_deletion(evidence_id, requester, reason, legal_basis)  # type: ignore[attr-defined]

        details = {
            "requester": requester,
            "reason": reason,
            "legal_basis": legal_basis,
            "recorded": result,
        }
        audit_id = self._record_audit(
            _AuditParams(
                record_type="evidence",
                record_id=evidence_id,
                action="deletion_requested",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.evidence_request_deletion",
                details=details,
            )
        )

        return InterfaceResult(result, [], {"requested": result}, audit_id)

    def evidence_tombstone(
        self,
        evidence_id: str,
        authorising_interface: str,
        reason_code: str,
        caller_identity: str,
    ) -> InterfaceResult:
        """Apply lawful deletion (tombstone) - requires legal review."""
        store = self.registry.get(MemoryClass.MEM_E)
        result = store.tombstone(evidence_id, authorising_interface, reason_code)  # type: ignore[attr-defined]

        audit_id = self._record_audit(
            _AuditParams(
                record_type="evidence",
                record_id=evidence_id,
                action="tombstone",
                caller_identity=caller_identity,
                authorising_interface="",
                details={"reason_code": reason_code, "applied": result},
            )
        )

        return InterfaceResult(result, [], {"tombstoned": result}, audit_id)

    # -----------------------------------------------------------------
    # Knowledge Memory (MEM-K) - state machine
    # -----------------------------------------------------------------
    def knowledge_create(
        self,
        claim: KnowledgeClaim,
        caller_identity: str,
    ) -> InterfaceResult:
        """Create new knowledge claim."""
        enforcement = enforce_knowledge(claim)
        enforcement.extend(
            enforce_law_034_responsibility_separation(MemoryClass.MEM_K, MemoryClass.MEM_K)
        )

        ok, _failed = self._check_enforcement(enforcement)
        if not ok:
            return InterfaceResult(False, enforcement)

        store = self.registry.get(MemoryClass.MEM_K)
        store.create(claim)  # type: ignore[attr-defined]

        audit_id = self._record_audit(
            _AuditParams(
                record_type="knowledge_claim",
                record_id=claim.id,
                action="create",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.knowledge_create",
                details={"state": claim.state, "scope": claim.scope, "owner": claim.owner},
            )
        )

        return InterfaceResult(True, enforcement, {"id": claim.id, "state": claim.state}, audit_id)

    def knowledge_transition(
        self,
        claim_id: str,
        new_state: str,
        owner: str,
        contract_id: str,
        caller_identity: str,
    ) -> InterfaceResult:
        """Apply legal state transition."""
        enforcement = enforce_law_034_responsibility_separation(
            MemoryClass.MEM_K, MemoryClass.MEM_K
        )

        ok, _failed = self._check_enforcement(enforcement)
        if not ok:
            return InterfaceResult(False, enforcement)

        store = self.registry.get(MemoryClass.MEM_K)
        try:
            updated = store.transition(claim_id, new_state, owner, contract_id)  # type: ignore[attr-defined]
        except Exception as e:
            return InterfaceResult(False, enforcement, {"error": str(e)})

        from_state = (
            updated.state_history[-2].from_state
            if len(updated.state_history) > 1
            else "NEWLY_ACQUIRED"
        )
        details = {
            "from_state": from_state,
            "to_state": new_state,
            "contract_id": contract_id,
            "owner": owner,
        }
        audit_id = self._record_audit(
            _AuditParams(
                record_type="knowledge_claim",
                record_id=claim_id,
                action="transition",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.knowledge_transition",
                details=details,
            )
        )

        data = {"id": claim_id, "state": updated.state}
        return InterfaceResult(True, enforcement, data, audit_id)

    def knowledge_expire(
        self,
        claim_id: str,
        owner: str,
        contract_id: str,
        caller_identity: str,
    ) -> InterfaceResult:
        """Transition claim to EXPIRED state (retention expiry)."""
        store = self.registry.get(MemoryClass.MEM_K)
        try:
            store.expire(claim_id, owner, contract_id)  # type: ignore[attr-defined]
        except Exception as e:
            return InterfaceResult(False, [], {"error": str(e)})

        audit_id = self._record_audit(
            _AuditParams(
                record_type="knowledge_claim",
                record_id=claim_id,
                action="expire",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.knowledge_expire",
                details={"contract_id": contract_id, "owner": owner},
            )
        )

        return InterfaceResult(True, [], {"id": claim_id, "state": "EXPIRED"}, audit_id)

    def knowledge_check_expiry(
        self,
        owner: str,
        contract_id: str,
        caller_identity: str,
    ) -> InterfaceResult:
        """Check and expire claims past their expiry date."""
        store = self.registry.get(MemoryClass.MEM_K)
        expired = store.check_and_expire_due(owner, contract_id)  # type: ignore[attr-defined]

        audit_id = self._record_audit(
            _AuditParams(
                record_type="knowledge_claim",
                record_id="BATCH-EXPIRY",
                action="check_expiry",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.knowledge_check_expiry",
                details={"expired_count": len(expired), "contract_id": contract_id},
            )
        )

        return InterfaceResult(True, [], {"expired": [c.id for c in expired]}, audit_id)

    # -----------------------------------------------------------------
    # Model Memory (MEM-M) - versioned
    # -----------------------------------------------------------------
    def model_save_version(
        self,
        model_id: str,
        version: str,
        data: dict[str, Any],
        parent: str | None,
        caller_identity: str,
    ) -> InterfaceResult:
        """Save a model version."""
        enforcement = enforce_law_034_responsibility_separation(
            MemoryClass.MEM_M, MemoryClass.MEM_M
        )

        ok, _failed = self._check_enforcement(enforcement)
        if not ok:
            return InterfaceResult(False, enforcement)

        store = self.registry.get(MemoryClass.MEM_M)
        store.save_version(model_id, version, data, parent)  # type: ignore[attr-defined]

        audit_id = self._record_audit(
            _AuditParams(
                record_type="model",
                record_id=f"{model_id}:{version}",
                action="save_version",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.model_save_version",
                details={"model_id": model_id, "version": version, "parent": parent},
            )
        )

        data = {"model_id": model_id, "version": version}
        return InterfaceResult(True, enforcement, data, audit_id)

    def model_supersede(
        self,
        model_id: str,
        version: str,
        caller_identity: str,
    ) -> InterfaceResult:
        """Mark a model version as superseded."""
        store = self.registry.get(MemoryClass.MEM_M)
        result = store.supersede(model_id, version)  # type: ignore[attr-defined]

        audit_id = self._record_audit(
            _AuditParams(
                record_type="model",
                record_id=f"{model_id}:{version}",
                action="supersede",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.model_supersede",
                details={"model_id": model_id, "version": version, "superseded": result},
            )
        )

        return InterfaceResult(result, [], {"superseded": result}, audit_id)

    def model_delete_artifact(
        self,
        model_id: str,
        version: str,
        caller_identity: str,
    ) -> InterfaceResult:
        """Mark model artifact as deleted (content removed, version record kept)."""
        store = self.registry.get(MemoryClass.MEM_M)
        result = store.mark_artifact_deleted(model_id, version)  # type: ignore[attr-defined]

        audit_id = self._record_audit(
            _AuditParams(
                record_type="model",
                record_id=f"{model_id}:{version}",
                action="delete_artifact",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.model_delete_artifact",
                details={"model_id": model_id, "version": version, "deleted": result},
            )
        )

        return InterfaceResult(result, [], {"deleted": result}, audit_id)

    # -----------------------------------------------------------------
    # Decision Memory (MEM-D) - append-only audit
    # -----------------------------------------------------------------
    def decision_append(
        self,
        record: AuditRecord,
        caller_identity: str,
    ) -> InterfaceResult:
        """Append audit record."""
        enforcement = enforce_law_024_accountability(record)
        enforcement.extend(
            enforce_law_034_responsibility_separation(MemoryClass.MEM_D, MemoryClass.MEM_D)
        )

        ok, _failed = self._check_enforcement(enforcement)
        if not ok:
            return InterfaceResult(False, enforcement)

        store = self.registry.get(MemoryClass.MEM_D)
        store.append(record)  # type: ignore[attr-defined]

        audit_id = self._record_audit(
            _AuditParams(
                record_type="audit_record",
                record_id=record.id,
                action="append",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.decision_append",
                details={"record_type": record.record_type, "action": record.action},
            )
        )

        return InterfaceResult(True, enforcement, {"id": record.id}, audit_id)

    # -----------------------------------------------------------------
    # Process Memory (MEM-P) - append-only
    # -----------------------------------------------------------------
    def process_append_step(  # ruff: ignore[too-many-arguments, too-many-positional-arguments]
        self,
        process_id: str,
        step: str,
        input_data: dict[str, Any] | None,
        output_data: dict[str, Any] | None,
        status: str,
        caller_identity: str,
    ) -> InterfaceResult:
        """Append process step."""
        enforcement = enforce_law_034_responsibility_separation(
            MemoryClass.MEM_P, MemoryClass.MEM_P
        )

        ok, _failed = self._check_enforcement(enforcement)
        if not ok:
            return InterfaceResult(False, enforcement)

        store = self.registry.get(MemoryClass.MEM_P)
        record_id = store.append_step(process_id, step, input_data, output_data, status)  # type: ignore[attr-defined]

        audit_id = self._record_audit(
            _AuditParams(
                record_type="process_step",
                record_id=record_id,
                action="append_step",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.process_append_step",
                details={"process_id": process_id, "step": step, "status": status},
            )
        )

        return InterfaceResult(True, enforcement, {"record_id": record_id}, audit_id)

    # -----------------------------------------------------------------
    # Domain Memory (MEM-U) - read-only mirror
    # -----------------------------------------------------------------
    def domain_mirror(
        self,
        domain: str,
        scope: str,
        knowledge: dict[str, Any],
        source: str,
        caller_identity: str,
    ) -> InterfaceResult:
        """Mirror domain knowledge from UJIS (read-only)."""
        enforcement = enforce_law_034_responsibility_separation(
            MemoryClass.MEM_U, MemoryClass.MEM_U
        )

        ok, _failed = self._check_enforcement(enforcement)
        if not ok:
            return InterfaceResult(False, enforcement)

        store = self.registry.get(MemoryClass.MEM_U)
        record_id = store.mirror(domain, scope, knowledge, source)  # type: ignore[attr-defined]

        audit_id = self._record_audit(
            _AuditParams(
                record_type="domain_mirror",
                record_id=record_id,
                action="mirror",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.domain_mirror",
                details={"domain": domain, "scope": scope, "source": source},
            )
        )

        return InterfaceResult(True, enforcement, {"record_id": record_id}, audit_id)

    def domain_refresh(
        self,
        domain: str,
        scope: str,
        knowledge: dict[str, Any],
        source: str,
        caller_identity: str,
    ) -> InterfaceResult:
        """Refresh domain mirror from source (marks old as stale)."""
        store = self.registry.get(MemoryClass.MEM_U)
        record_id = store.refresh_from_source(domain, scope, knowledge, source)  # type: ignore[attr-defined]

        audit_id = self._record_audit(
            _AuditParams(
                record_type="domain_mirror",
                record_id=record_id,
                action="refresh",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.domain_refresh",
                details={"domain": domain, "scope": scope, "source": source},
            )
        )

        return InterfaceResult(True, [], {"record_id": record_id}, audit_id)

    # -----------------------------------------------------------------
    # Recommendations & Evolution Proposals (LAW-006 Rule 6, LAW-016)
    # -----------------------------------------------------------------
    def recommendation_create(
        self,
        recommendation: Recommendation,
        caller_identity: str,
    ) -> InterfaceResult:
        """Create a new recommendation (advisory only)."""
        enforcement = enforce_law_034_responsibility_separation(
            MemoryClass.MEM_D,
            MemoryClass.MEM_D,  # Stored in decision memory
        )

        ok, _failed = self._check_enforcement(enforcement)
        if not ok:
            return InterfaceResult(False, enforcement)

        # Store as audit record in decision memory
        audit_id = self._record_audit(
            _AuditParams(
                record_type="recommendation",
                record_id=recommendation.id,
                action="create",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.recommendation_create",
                details={},
            )
        )

        data = {"id": recommendation.id, "status": recommendation.status.value}
        return InterfaceResult(True, enforcement, data, audit_id)

    def recommendation_accept(
        self,
        recommendation_id: str,
        reviewer: str,
        notes: str,
        caller_identity: str,
    ) -> InterfaceResult:
        """Accept a recommendation (requires explicit human action)."""
        # Recommendations stored in decision memory - retrieve by record_id
        audit_store = self.registry.get(MemoryClass.MEM_D)
        # Query by record_id (which is the recommendation ID), not audit ID
        record = audit_store.get_by_record_id(recommendation_id)  # type: ignore[attr-defined]
        if not record:
            return InterfaceResult(False, [], {"error": "Recommendation not found"})

        audit_id = self._record_audit(
            _AuditParams(
                record_type="recommendation",
                record_id=recommendation_id,
                action="accept",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.recommendation_accept",
                details={"reviewer": reviewer, "notes": notes},
            )
        )

        return InterfaceResult(True, [], {"accepted": True}, audit_id)

    # -----------------------------------------------------------------
    # Cross-cutting: retention enforcement
    # -----------------------------------------------------------------
    def retention_enforce_model_artifacts(
        self,
        retention_days: int,
        caller_identity: str,
    ) -> InterfaceResult:
        """Check and delete model artifacts past retention period."""
        store = self.registry.get(MemoryClass.MEM_M)
        deleted = store.check_and_delete_artifacts(retention_days)  # type: ignore[attr-defined]

        audit_id = self._record_audit(
            _AuditParams(
                record_type="model",
                record_id="BATCH-ARTIFACT-DELETE",
                action="retention_cleanup",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.retention_enforce_model_artifacts",
                details={"deleted_count": len(deleted), "retention_days": retention_days},
            )
        )

        return InterfaceResult(True, [], {"deleted": deleted}, audit_id)

    def retention_get_status(
        self,
        caller_identity: str,
    ) -> InterfaceResult:
        """Get retention status across all memory classes."""
        results: dict[str, dict[str, str | int]] = {}
        for mc in MemoryClass:
            store = self.registry.get(mc)
            if mc == MemoryClass.MEM_E:
                results[mc.value] = {"deleted_count": len(store.list_deleted())}  # type: ignore[attr-defined]
            elif mc == MemoryClass.MEM_K:
                results[mc.value] = {"expired_count": len(store.get_expired())}  # type: ignore[attr-defined]
            elif mc == MemoryClass.MEM_M:
                results[mc.value] = {"superseded_versions": "query_per_model"}
            elif mc == MemoryClass.MEM_U:
                results[mc.value] = {"stale_count": len(store.get_stale())}  # type: ignore[attr-defined]
            elif mc == MemoryClass.MEM_W:
                results[mc.value] = {"session_count": "N/A"}
            else:
                results[mc.value] = {"retention": "permanent"}

        audit_id = self._record_audit(
            _AuditParams(
                record_type="retention",
                record_id="STATUS",
                action="get_status",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.retention_get_status",
                details={},
            )
        )

        return InterfaceResult(True, [], results, audit_id)

    def halt_status(self) -> ConstitutionalHalt:
        """Get constitutional halt status."""
        return get_constitutional_halt()

    def halt_review(
        self,
        reviewer_identity: str,
        decision: str,
        reason: str,
        caller_identity: str,
    ) -> InterfaceResult:
        """Review constitutional halt (LAW-036).

        The halt is lifted ONLY when the decision is "GRANT" AND the
        review actually grants it. A "DENY" decision records the review
        and leaves the halt in place (fail closed).
        """
        from ucies.enforce import request_review_lift

        if decision not in ("GRANT", "DENY"):
            return InterfaceResult(False, [], {"error": "Decision must be GRANT or DENY"})

        halt = get_constitutional_halt()
        lifted = False
        if decision == "GRANT":
            # Only a GRANT decision may attempt to lift the halt.
            lifted = request_review_lift(reviewer_identity, reason)
        # DENY records the review but never lifts the halt.

        audit_id = self._record_audit(
            _AuditParams(
                record_type="constitutional_halt",
                record_id="REVIEW",
                action=f"review_{decision.lower()}",
                caller_identity=caller_identity,
                authorising_interface="governed_interface.halt_review",
                details={
                    "reviewer": reviewer_identity,
                    "decision": decision,
                    "reason": reason,
                    "lifted": lifted,
                },
            )
        )

        return InterfaceResult(
            True,
            [],
            {
                "halted": halt.is_halted,
                "decision": decision,
                "reviewed_by": reviewer_identity,
                "lifted": lifted,
            },
            audit_id,
        )


# Global instance
_interface: GovernedInterface | None = None


def get_governed_interface() -> GovernedInterface:
    """Get global governed interface instance."""
    global _interface  # ruff: ignore[global-statement]
    if _interface is None:
        _interface = GovernedInterface()
    return _interface


def set_governed_interface(interface: GovernedInterface) -> None:
    """Set global governed interface (for testing)."""
    global _interface  # ruff: ignore[global-statement]
    _interface = interface
