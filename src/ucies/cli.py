"""UCIES CLI — Pilot interface per ADR-003.

CLI commands map 1:1 to governed interface calls with caller identity,
authorisation check, and audit record.
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from typing import Any

import click
from click import Context

from ucies.enforce import ConstitutionalHaltError, get_constitutional_halt
from ucies.interface import (
    GovernedInterface,
    InterfaceResult,
    get_governed_interface,
    set_governed_interface,
)
from ucies.models import (
    AcquiredItem,
    AuditRecord,
    EvidenceRecord,
    KnowledgeClaim,
    MemoryClass,
    Recommendation,
    RecommendationStatus,
    RecommendationType,
)
from ucies.stores import get_store_registry


# ---------------------------------------------------------------------------
# CLI context and helpers
# ---------------------------------------------------------------------------


class CLIContext:
    """CLI execution context."""

    def __init__(self, caller_identity: str = "cli-user", interface: GovernedInterface | None = None):
        self.caller_identity = caller_identity
        self.interface = interface or get_governed_interface()


def get_ctx(ctx: Context) -> CLIContext:
    """Get CLI context from click context."""
    if ctx.obj is None:
        ctx.obj = CLIContext()
    return ctx.obj  # type: ignore[no-any-return]


def print_json(data: Any) -> None:
    """Print data as formatted JSON."""
    click.echo(json.dumps(data, indent=2, default=str))


def handle_result(result: InterfaceResult) -> int:
    """Handle interface result, print JSON, return exit code."""
    print_json(result.to_dict())
    return 0 if result.success else 1


# ---------------------------------------------------------------------------
# CLI commands
# ---------------------------------------------------------------------------


@click.group()
@click.option("--caller", default="cli-user", help="Caller identity for audit trail")
@click.pass_context
def cli(ctx: Context, caller: str) -> None:
    """UCIES Governed Interface CLI — pilot scope (ADR-003)."""
    ctx.obj = CLIContext(caller_identity=caller)


@cli.group()
def working() -> None:
    """Working memory (MEM-W) operations — volatile, session-scoped."""
    pass


@working.command("put")
@click.argument("session_id")
@click.argument("key")
@click.argument("data_json")
@click.pass_context
def working_put(ctx: Context, session_id: str, key: str, data_json: str) -> int:
    """Store working memory item."""
    data = json.loads(data_json)
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.working_put(session_id, key, data, ctx_obj.caller_identity)
    return handle_result(result)


@working.command("get")
@click.argument("session_id")
@click.argument("key")
@click.pass_context
def working_get(ctx: Context, session_id: str, key: str) -> int:
    """Retrieve working memory item."""
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.working_get(session_id, key, ctx_obj.caller_identity)
    return handle_result(result)


@working.command("clear-session")
@click.argument("session_id")
@click.pass_context
def working_clear_session(ctx: Context, session_id: str) -> int:
    """Clear all working memory for a session."""
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.working_clear_session(session_id, ctx_obj.caller_identity)
    return handle_result(result)


@cli.group()
def evidence() -> None:
    """Evidence memory (MEM-E) operations — append-only, permanent."""
    pass


@evidence.command("append")
@click.argument("source")
@click.argument("method")
@click.argument("epistemic_status")
@click.argument("confidence", type=float)
@click.option("--id", "evidence_id", help="Custom evidence ID")
@click.option("--supersedes", multiple=True, help="Supersession links")
@click.pass_context
def evidence_append(
    ctx: Context,
    source: str,
    method: str,
    epistemic_status: str,
    confidence: float,
    evidence_id: str | None,
    supersedes: tuple[str, ...],
) -> int:
    """Append evidence record."""
    record = EvidenceRecord(
        id=evidence_id or "",
        source=source,
        acquisition_method=method,
        epistemic_status=epistemic_status,
        confidence=confidence,
        supersession_links=list(supersedes),
    )
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.evidence_append(record, ctx_obj.caller_identity)
    return handle_result(result)


@evidence.command("get")
@click.argument("evidence_id")
@click.pass_context
def evidence_get(ctx: Context, evidence_id: str) -> int:
    """Retrieve evidence record."""
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.evidence_get(evidence_id, ctx_obj.caller_identity)
    return handle_result(result)


@evidence.command("verify")
@click.argument("evidence_id")
@click.pass_context
def evidence_verify(ctx: Context, evidence_id: str) -> int:
    """Verify evidence integrity hash."""
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.evidence_verify_integrity(evidence_id, ctx_obj.caller_identity)
    return handle_result(result)


@evidence.command("request-deletion")
@click.argument("evidence_id")
@click.argument("requester")
@click.argument("reason")
@click.argument("legal_basis")
@click.pass_context
def evidence_request_deletion(
    ctx: Context, evidence_id: str, requester: str, reason: str, legal_basis: str
) -> int:
    """Record lawful deletion request."""
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.evidence_request_deletion(
        evidence_id, requester, reason, legal_basis, ctx_obj.caller_identity
    )
    return handle_result(result)


@evidence.command("tombstone")
@click.argument("evidence_id")
@click.argument("authorising_interface")
@click.argument("reason_code")
@click.pass_context
def evidence_tombstone(
    ctx: Context, evidence_id: str, authorising_interface: str, reason_code: str
) -> int:
    """Apply lawful deletion (tombstone)."""
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.evidence_tombstone(
        evidence_id, authorising_interface, reason_code, ctx_obj.caller_identity
    )
    return handle_result(result)


@cli.group()
def knowledge() -> None:
    """Knowledge memory (MEM-K) operations — 12-state machine."""
    pass


@knowledge.command("create")
@click.argument("scope")
@click.argument("owner")
@click.option("--id", "claim_id", help="Custom claim ID")
@click.option("--state", default="NEWLY_ACQUIRED", help="Initial state")
@click.option("--evidence", multiple=True, help="Evidence IDs")
@click.option("--supersedes", multiple=True, help="Supersession links")
@click.option("--expiry-days", type=int, help="Expiry in days")
@click.pass_context
def knowledge_create(
    ctx: Context,
    scope: str,
    owner: str,
    claim_id: str | None,
    state: str,
    evidence: tuple[str, ...],
    supersedes: tuple[str, ...],
    expiry_days: int | None,
) -> int:
    """Create new knowledge claim."""
    expiry = None
    if expiry_days:
        expiry = datetime.now(UTC).replace(day=datetime.now(UTC).day + expiry_days)
    claim = KnowledgeClaim(
        id=claim_id or "",
        state=state,
        scope=scope,
        owner=owner,
        evidence_ids=list(evidence),
        supersession_links=list(supersedes),
        expiry=expiry,
    )
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.knowledge_create(claim, ctx_obj.caller_identity)
    return handle_result(result)


@knowledge.command("transition")
@click.argument("claim_id")
@click.argument("new_state")
@click.argument("owner")
@click.argument("contract_id")
@click.pass_context
def knowledge_transition(
    ctx: Context, claim_id: str, new_state: str, owner: str, contract_id: str
) -> int:
    """Apply legal state transition."""
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.knowledge_transition(
        claim_id, new_state, owner, contract_id, ctx_obj.caller_identity
    )
    return handle_result(result)


@knowledge.command("expire")
@click.argument("claim_id")
@click.argument("owner")
@click.argument("contract_id")
@click.pass_context
def knowledge_expire(ctx: Context, claim_id: str, owner: str, contract_id: str) -> int:
    """Transition claim to EXPIRED state."""
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.knowledge_expire(claim_id, owner, contract_id, ctx_obj.caller_identity)
    return handle_result(result)


@knowledge.command("check-expiry")
@click.argument("owner")
@click.argument("contract_id")
@click.pass_context
def knowledge_check_expiry(ctx: Context, owner: str, contract_id: str) -> int:
    """Check and expire claims past their expiry date."""
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.knowledge_check_expiry(owner, contract_id, ctx_obj.caller_identity)
    return handle_result(result)


@cli.group()
def model() -> None:
    """Model memory (MEM-M) operations — versioned artifacts."""
    pass


@model.command("save")
@click.argument("model_id")
@click.argument("version")
@click.argument("data_json")
@click.option("--parent", help="Parent version")
@click.pass_context
def model_save(ctx: Context, model_id: str, version: str, data_json: str, parent: str | None) -> int:
    """Save a model version."""
    data = json.loads(data_json)
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.model_save_version(model_id, version, data, parent, ctx_obj.caller_identity)
    return handle_result(result)


@model.command("supersede")
@click.argument("model_id")
@click.argument("version")
@click.pass_context
def model_supersede(ctx: Context, model_id: str, version: str) -> int:
    """Mark a model version as superseded."""
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.model_supersede(model_id, version, ctx_obj.caller_identity)
    return handle_result(result)


@model.command("delete-artifact")
@click.argument("model_id")
@click.argument("version")
@click.pass_context
def model_delete_artifact(ctx: Context, model_id: str, version: str) -> int:
    """Mark model artifact as deleted (content removed, version record kept)."""
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.model_delete_artifact(model_id, version, ctx_obj.caller_identity)
    return handle_result(result)


@cli.group()
def process() -> None:
    """Process memory (MEM-P) operations — append-only steps."""
    pass


@process.command("append-step")
@click.argument("process_id")
@click.argument("step")
@click.argument("status")
@click.option("--input", "input_json", help="Input data as JSON")
@click.option("--output", "output_json", help="Output data as JSON")
@click.pass_context
def process_append_step(
    ctx: Context,
    process_id: str,
    step: str,
    status: str,
    input_json: str | None,
    output_json: str | None,
) -> int:
    """Append process step."""
    input_data = json.loads(input_json) if input_json else None
    output_data = json.loads(output_json) if output_json else None
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.process_append_step(
        process_id, step, input_data, output_data, status, ctx_obj.caller_identity
    )
    return handle_result(result)


@cli.group()
def domain() -> None:
    """Domain memory (MEM-U) operations — read-only UJIS mirror."""
    pass


@domain.command("mirror")
@click.argument("domain")
@click.argument("scope")
@click.argument("knowledge_json")
@click.argument("source")
@click.pass_context
def domain_mirror(ctx: Context, domain: str, scope: str, knowledge_json: str, source: str) -> int:
    """Mirror domain knowledge from UJIS."""
    knowledge = json.loads(knowledge_json)
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.domain_mirror(domain, scope, knowledge, source, ctx_obj.caller_identity)
    return handle_result(result)


@domain.command("refresh")
@click.argument("domain")
@click.argument("scope")
@click.argument("knowledge_json")
@click.argument("source")
@click.pass_context
def domain_refresh(ctx: Context, domain: str, scope: str, knowledge_json: str, source: str) -> int:
    """Refresh domain mirror from source."""
    knowledge = json.loads(knowledge_json)
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.domain_refresh(domain, scope, knowledge, source, ctx_obj.caller_identity)
    return handle_result(result)


@cli.group()
def recommendation() -> None:
    """Recommendation operations (LAW-006 Rule 6 — advisory only)."""
    pass


@recommendation.command("create")
@click.argument("target_id")
@click.argument("target_type")
@click.argument("rationale")
@click.option("--type", "rec_type", default="acquire", help="Recommendation type")
@click.option("--authority", default="A4", help="Authority level required")
@click.option("--id", "rec_id", help="Custom recommendation ID")
@click.pass_context
def recommendation_create(
    ctx: Context,
    target_id: str,
    target_type: str,
    rationale: str,
    rec_type: str,
    authority: str,
    rec_id: str | None,
) -> int:
    """Create a new recommendation (advisory only)."""
    try:
        rec_type_enum = RecommendationType(rec_type)
    except ValueError:
        click.echo(f"Invalid recommendation type: {rec_type}", err=True)
        return 1
    rec = Recommendation(
        id=rec_id or "",
        recommendation_type=rec_type_enum,
        target_id=target_id,
        target_type=target_type,
        proposed_by=ctx.obj.caller_identity,
        rationale=rationale,
        authority_level_required=authority,
    )
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.recommendation_create(rec, ctx_obj.caller_identity)
    return handle_result(result)


@recommendation.command("accept")
@click.argument("recommendation_id")
@click.argument("reviewer")
@click.argument("notes")
@click.pass_context
def recommendation_accept(ctx: Context, recommendation_id: str, reviewer: str, notes: str) -> int:
    """Accept a recommendation (requires explicit human action)."""
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.recommendation_accept(
        recommendation_id, reviewer, notes, ctx_obj.caller_identity
    )
    return handle_result(result)


@cli.group()
def decision() -> None:
    """Decision memory (MEM-D) operations — append-only audit."""
    pass


@decision.command("append")
@click.argument("record_type")
@click.argument("record_id")
@click.argument("action")
@click.argument("caller_identity")
@click.argument("authorising_interface")
@click.option("--details", "details_json", help="Details as JSON")
@click.pass_context
def decision_append(
    ctx: Context,
    record_type: str,
    record_id: str,
    action: str,
    caller_identity: str,
    authorising_interface: str,
    details_json: str | None,
) -> int:
    """Append audit record."""
    details = json.loads(details_json) if details_json else {}
    record = AuditRecord(
        record_type=record_type,
        record_id=record_id,
        action=action,
        caller_identity=caller_identity,
        authorising_interface=authorising_interface,
        details=details,
    )
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.decision_append(record, ctx_obj.caller_identity)
    return handle_result(result)


@cli.command()
@click.pass_context
def retention_status(ctx: Context) -> int:
    """Get retention status across all memory classes."""
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.retention_get_status(ctx_obj.caller_identity)
    return handle_result(result)


@cli.command()
@click.argument("retention_days", type=int)
@click.pass_context
def retention_cleanup(ctx: Context, retention_days: int) -> int:
    """Check and delete model artifacts past retention period."""
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.retention_enforce_model_artifacts(retention_days, ctx_obj.caller_identity)
    return handle_result(result)


@cli.command()
@click.pass_context
def halt_status(ctx: Context) -> int:
    """Get constitutional halt status."""
    halt = get_constitutional_halt()
    data = {
        "is_halted": halt.is_halted,
        "halt_reason": halt.halt_reason,
        "halt_gate": halt.halt_gate,
        "halt_timestamp": halt.halt_timestamp.isoformat() if halt.halt_timestamp else None,
        "review_log": halt.get_review_log(),
    }
    print_json(data)
    return 0


@cli.command()
@click.argument("reviewer")
@click.argument("justification")
@click.pass_context
def request_review_lift(ctx: Context, reviewer: str, justification: str) -> int:
    """Request review lift for constitutional halt."""
    from ucies.enforce import request_review_lift as rrl
    granted = rrl(reviewer, justification)
    print_json({"granted": granted})
    return 0 if granted else 1


@cli.command()
@click.pass_context
def version(ctx: Context) -> int:
    """Show UCIES version."""
    from importlib.metadata import version as pkg_version
    try:
        v = pkg_version("ucies")
    except Exception:
        v = "0.1.0"
    print_json({"version": v, "component": "cli"})
    return 0


def main() -> int:
    """Entry point for console script."""
    return cli()  # type: ignore[no-any-return]


if __name__ == "__main__":
    sys.exit(main())