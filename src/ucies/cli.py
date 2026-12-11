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

from ucies.dpa import (
    DataSubjectRequestStatus,
    DataSubjectRequestType,
    get_dpa_service,
)
from ucies.enforce import get_constitutional_halt
from ucies.interface import (
    GovernedInterface,
    InterfaceResult,
    get_governed_interface,
)
from ucies.legal import (
    LegalExecutionPriority,
    LegalExecutionStatus,
    LegalExecutionType,
    get_legal_tracking_service,
    get_reminder_scheduler,
)
from ucies.license import (
    GenerationOptions,
    LicenseGenerator,
    LicenseTier,
)
from ucies.models import (
    AuditRecord,
    EvidenceRecord,
    KnowledgeClaim,
    Recommendation,
    RecommendationType,
)

# ---------------------------------------------------------------------------
# CLI context and helpers
# ---------------------------------------------------------------------------


class CLIContext:
    """CLI execution context."""

    def __init__(
        self, caller_identity: str = "cli-user", interface: GovernedInterface | None = None
    ):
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
    result = ctx_obj.interface.knowledge_expire(
        claim_id, owner, contract_id, ctx_obj.caller_identity
    )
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
def model_save(
    ctx: Context, model_id: str, version: str, data_json: str, parent: str | None
) -> int:
    """Save a model version."""
    data = json.loads(data_json)
    ctx_obj = get_ctx(ctx)
    result = ctx_obj.interface.model_save_version(
        model_id, version, data, parent, ctx_obj.caller_identity
    )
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
    result = ctx_obj.interface.domain_mirror(
        domain, scope, knowledge, source, ctx_obj.caller_identity
    )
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
    result = ctx_obj.interface.domain_refresh(
        domain, scope, knowledge, source, ctx_obj.caller_identity
    )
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
    result = ctx_obj.interface.retention_enforce_model_artifacts(
        retention_days, ctx_obj.caller_identity
    )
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


# =========================================================================
# License commands
# =========================================================================


@cli.group()
def license() -> None:
    """License key management for commercial licensing."""
    pass


@license.command("validate")
@click.argument("key_string")
@click.pass_context
def license_validate(ctx: Context, key_string: str) -> int:
    """Validate a commercial license key."""
    from ucies.license import get_validator

    validator = get_validator()
    result = validator.validate(key_string)
    print_json(
        {
            "valid": result.valid,
            "license_key": result.license_key.to_string() if result.license_key else None,
            "error": result.error,
            "warnings": result.warnings,
            "entitlements": validator.get_entitlements(result.license_key)
            if result.license_key and result.valid
            else None,
        }
    )
    return 0 if result.valid else 1


@license.command("generate")
@click.option(
    "--tier", type=click.Choice(["enterprise", "oem", "msp", "government"]), default="enterprise"
)
@click.option("--customer-name", required=True)
@click.option("--customer-email", required=True)
@click.option("--customer-id")
@click.option("--validity-days", type=int, default=365)
@click.option("--max-domains", type=int, default=10)
@click.option("--max-nodes", type=int, default=100)
@click.option("--output", type=click.Path(), help="Output file path")
@click.pass_context
def license_generate(
    ctx: Context,
    tier: str,
    customer_name: str,
    customer_email: str,
    customer_id: str | None,
    validity_days: int,
    max_domains: int,
    max_nodes: int,
    output: str | None,
) -> int:
    """Generate a new commercial license key (requires private key)."""

    options = GenerationOptions(
        tier=LicenseTier(tier),
        customer_name=customer_name,
        customer_email=customer_email,
        customer_id=customer_id,
        validity_days=validity_days,
        max_domains=max_domains,
        max_nodes=max_nodes,
    )

    generator = LicenseGenerator()
    key_string = generator.generate_string(options)

    if output:
        from pathlib import Path

        Path(output).write_text(key_string + "\n")
        click.echo(f"License key saved to {output}")

    print_json({"license_key": key_string, "tier": tier, "customer": customer_name})
    return 0


@license.command("public-key")
@click.option("--output", type=click.Path(), help="Output file path")
@click.pass_context
def license_public_key(ctx: Context, output: str | None) -> int:
    """Get public key for license validation (distribute to customers)."""

    generator = LicenseGenerator()
    pem = generator.get_public_key_pem()

    if output:
        from pathlib import Path

        Path(output).write_text(pem)
        click.echo(f"Public key saved to {output}")

    print_json({"public_key_pem": pem})
    return 0


# =========================================================================
# DPA commands
# =========================================================================


@cli.group()
def dpa() -> None:
    """Data Processing Addendum (DPA) onboarding and compliance."""
    pass


@dpa.command("start-onboarding")
@click.argument("customer_id")
@click.argument("customer_email")
@click.pass_context
def dpa_start_onboarding(ctx: Context, customer_id: str, customer_email: str) -> int:
    """Start DPA onboarding flow for a new customer."""
    service = get_dpa_service()
    flow = service.start_onboarding(customer_id, customer_email)
    print_json(
        {
            "customer_id": flow.customer_id,
            "current_step": flow.current_step,
            "total_steps": flow.total_steps,
            "progress": flow.get_progress(),
        }
    )
    return 0


@dpa.command("onboarding-status")
@click.argument("customer_id")
@click.pass_context
def dpa_onboarding_status(ctx: Context, customer_id: str) -> int:
    """Get current DPA onboarding status."""
    service = get_dpa_service()
    flow = service.get_onboarding_flow(customer_id)
    if not flow:
        click.echo(f"No onboarding flow for customer {customer_id}", err=True)
        return 1
    print_json(
        {
            "customer_id": flow.customer_id,
            "customer_email": flow.customer_email,
            "current_step": flow.current_step,
            "total_steps": flow.total_steps,
            "completed_steps": flow.completed_steps,
            "progress": flow.get_progress(),
            "organization_name": flow.organization_name,
            "jurisdiction": flow.jurisdiction,
            "data_residency_region": flow.data_residency_region,
        }
    )
    return 0


@dpa.command("update-onboarding")
@click.argument("customer_id")
@click.argument("step", type=int)
@click.argument("data_json")
@click.pass_context
def dpa_update_onboarding(ctx: Context, customer_id: str, step: int, data_json: str) -> int:
    """Update DPA onboarding flow with step data."""
    import json

    service = get_dpa_service()
    data = json.loads(data_json)
    flow = service.update_onboarding_step(customer_id, step, data)
    print_json(
        {
            "customer_id": flow.customer_id,
            "current_step": flow.current_step,
            "progress": flow.get_progress(),
        }
    )
    return 0


@dpa.command("complete-onboarding")
@click.argument("customer_id")
@click.option("--accepted-by", required=True)
@click.option("--ip-address", default="")
@click.option("--user-agent", default="")
@click.pass_context
def dpa_complete_onboarding(
    ctx: Context, customer_id: str, accepted_by: str, ip_address: str, user_agent: str
) -> int:
    """Complete DPA onboarding and record acceptance."""
    service = get_dpa_service()
    acceptance = service.complete_onboarding(customer_id, accepted_by, ip_address, user_agent)
    print_json(
        {
            "acceptance_id": acceptance.acceptance_id,
            "customer_id": acceptance.customer_id,
            "status": acceptance.status.value,
            "accepted_at": acceptance.accepted_at.isoformat() if acceptance.accepted_at else None,
            "data_residency_region": acceptance.data_residency_region,
        }
    )
    return 0


@dpa.command("get-acceptance")
@click.argument("customer_id")
@click.pass_context
def dpa_get_acceptance(ctx: Context, customer_id: str) -> int:
    """Get active DPA acceptance for a customer."""
    service = get_dpa_service()
    acceptance = service.get_acceptance_by_customer(customer_id)
    if not acceptance:
        click.echo(f"No valid DPA acceptance for customer {customer_id}", err=True)
        return 1
    print_json(
        {
            "acceptance_id": acceptance.acceptance_id,
            "customer_id": acceptance.customer_id,
            "customer_name": acceptance.customer_name,
            "status": acceptance.status.value
            if hasattr(acceptance.status, "value")
            else acceptance.status,
            "dpa_version": acceptance.dpa_version,
            "accepted_at": acceptance.accepted_at.isoformat() if acceptance.accepted_at else None,
            "accepted_by": acceptance.accepted_by,
            "jurisdiction": acceptance.controller_jurisdiction,
            "data_residency_region": acceptance.data_residency_region,
            "sub_processors_accepted": acceptance.sub_processors_accepted,
        }
    )
    return 0


@dpa.command("submit-request")
@click.argument("customer_id")
@click.argument("subject_identifier")
@click.argument(
    "request_type",
    type=click.Choice(
        [
            "access",
            "rectification",
            "erasure",
            "restriction",
            "portability",
            "objection",
            "automated_decision",
        ]
    ),
)
@click.option("--description", default="")
@click.option("--scope-json", default="{}")
@click.option("--identifier-type", default="email")
@click.pass_context
def dpa_submit_request(
    ctx: Context,
    customer_id: str,
    subject_identifier: str,
    request_type: str,
    description: str,
    scope_json: str,
    identifier_type: str,
) -> int:
    """Submit a data subject request (GDPR Art. 15-22)."""
    import json

    service = get_dpa_service()
    request = service.submit_data_subject_request(
        customer_id=customer_id,
        subject_identifier=subject_identifier,
        request_type=DataSubjectRequestType(request_type),
        description=description,
        scope=json.loads(scope_json),
        subject_identifier_type=identifier_type,
    )
    print_json(
        {
            "request_id": request.request_id,
            "customer_id": request.customer_id,
            "subject_identifier": request.subject_identifier,
            "request_type": request.request_type.value,
            "status": request.status.value,
            "submitted_at": request.submitted_at.isoformat(),
        }
    )
    return 0


@dpa.command("process-request")
@click.argument("request_id")
@click.argument("processed_by")
@click.option("--result-json", default="{}")
@click.option("--format", "result_format", default="json")
@click.option("--location", default="")
@click.option("--error", default="")
@click.pass_context
def dpa_process_request(
    ctx: Context,
    request_id: str,
    processed_by: str,
    result_json: str,
    result_format: str,
    location: str,
    error: str,
) -> int:
    """Process a data subject request (complete or reject)."""
    import json

    service = get_dpa_service()
    request = service.process_request(
        request_id=request_id,
        processed_by=processed_by,
        result_data=json.loads(result_json) if result_json != "{}" else None,
        result_format=result_format,
        result_location=location,
        error_message=error,
    )
    print_json(
        {
            "request_id": request.request_id,
            "status": request.status.value,
            "completed_at": request.completed_at.isoformat() if request.completed_at else None,
            "result_location": request.result_location,
            "error_message": request.error_message,
        }
    )
    return 0


@dpa.command("list-requests")
@click.option("--customer-id")
@click.option(
    "--status",
    type=click.Choice(["submitted", "verified", "in_progress", "completed", "rejected", "failed"]),
)
@click.option(
    "--type",
    "request_type",
    type=click.Choice(
        [
            "access",
            "rectification",
            "erasure",
            "restriction",
            "portability",
            "objection",
            "automated_decision",
        ]
    ),
)
@click.pass_context
def dpa_list_requests(
    ctx: Context, customer_id: str | None, status: str | None, request_type: str | None
) -> int:
    """List data subject requests."""

    service = get_dpa_service()
    requests = service.list_requests(
        customer_id=customer_id,
        status=DataSubjectRequestStatus(status) if status else None,
        request_type=DataSubjectRequestType(request_type) if request_type else None,
    )
    print_json(
        [
            {
                "request_id": r.request_id,
                "customer_id": r.customer_id,
                "subject_identifier": r.subject_identifier,
                "request_type": r.request_type.value,
                "status": r.status.value,
                "submitted_at": r.submitted_at.isoformat(),
                "completed_at": r.completed_at.isoformat() if r.completed_at else None,
            }
            for r in requests
        ]
    )
    return 0


@dpa.command("document")
@click.pass_context
def dpa_document(ctx: Context) -> int:
    """Get DPA document information for presentation."""
    service = get_dpa_service()
    doc = service.get_dpa_document()
    print_json(doc)
    return 0


@dpa.command("onboarding-steps")
@click.pass_context
def dpa_onboarding_steps(ctx: Context) -> int:
    """Get DPA onboarding step definitions."""
    service = get_dpa_service()
    steps = service.get_onboarding_steps()
    print_json(steps)
    return 0


# =========================================================================
# Legal tracking commands
# =========================================================================


@cli.group()
def legal() -> None:
    """Legal execution tracking (patents, trademarks, CCATS, etc.)."""
    pass


@legal.command("list")
@click.option(
    "--status",
    type=click.Choice(
        [
            "planning",
            "attorney_engaged",
            "drafting",
            "internal_review",
            "finalizing",
            "filed",
            "pending_examination",
            "office_action",
            "responding",
            "allowed",
            "registered",
            "abandoned",
            "rejected",
            "on_hold",
        ]
    ),
)
@click.option(
    "--type",
    "exec_type",
    type=click.Choice(
        [
            "patent_provisional",
            "patent_non_provisional",
            "patent_ep",
            "patent_international",
            "trademark_us",
            "trademark_eu",
            "trademark_international",
            "ccats_classification",
            "export_license",
            "copyright_registration",
        ]
    ),
)
@click.option("--priority", type=click.Choice(["critical", "high", "medium", "low"]))
@click.option("--owner")
@click.option("--assignee")
@click.option("--include-completed/--no-include-completed", default=False)
@click.pass_context
def legal_list(
    ctx: Context,
    status: str | None,
    exec_type: str | None,
    priority: str | None,
    owner: str | None,
    assignee: str | None,
    include_completed: bool,
) -> int:
    """List legal execution items."""
    service = get_legal_tracking_service()

    items = service.list_items(
        status=LegalExecutionStatus(status) if status else None,
        execution_type=LegalExecutionType(exec_type) if exec_type else None,
        priority=LegalExecutionPriority(priority) if priority else None,
        owner=owner,
        assignee=assignee,
        include_completed=include_completed,
    )

    print_json(
        [
            {
                "item_id": item.item_id,
                "title": item.title,
                "type": item.execution_type.value,
                "status": item.status.value,
                "priority": item.priority.value,
                "owner": item.owner,
                "assignee": item.assignee,
                "target_filing_date": item.target_filing_date.isoformat()
                if item.target_filing_date
                else None,
                "next_action": item.next_action_description,
                "next_action_date": item.next_action_date.isoformat()
                if item.next_action_date
                else None,
                "days_until_next_action": item.days_until_next_action(),
                "overdue": item.is_overdue(),
                "estimated_cost": item.estimated_cost,
                "actual_cost": item.actual_cost,
                "tags": item.tags,
            }
            for item in items
        ]
    )
    return 0


@legal.command("get")
@click.argument("item_id")
@click.pass_context
def legal_get(ctx: Context, item_id: str) -> int:
    """Get details of a legal execution item."""
    service = get_legal_tracking_service()
    item = service.get_item(item_id)
    if not item:
        click.echo(f"Legal item {item_id} not found", err=True)
        return 1

    print_json(
        {
            "item_id": item.item_id,
            "title": item.title,
            "description": item.description,
            "type": item.execution_type.value,
            "status": item.status.value,
            "priority": item.priority.value,
            "owner": item.owner,
            "assignee": item.assignee,
            "attorney": {
                "firm_name": item.attorney.firm_name,
                "attorney_name": item.attorney.attorney_name,
                "email": item.attorney.email,
                "phone": item.attorney.phone,
                "engagement_letter_date": item.attorney.engagement_letter_date.isoformat()
                if item.attorney.engagement_letter_date
                else None,
                "billing_rate": item.attorney.billing_rate,
                "retainer_paid": item.attorney.retainer_paid,
                "retainer_amount": item.attorney.retainer_amount,
            },
            "filing": {
                "application_number": item.filing.application_number,
                "filing_date": item.filing.filing_date.isoformat()
                if item.filing.filing_date
                else None,
                "authority": item.filing.authority,
                "docket_number": item.filing.docket_number,
                "examiner_name": item.filing.examiner_name,
                "publication_date": item.filing.publication_date.isoformat()
                if item.filing.publication_date
                else None,
                "grant_date": item.filing.grant_date.isoformat()
                if item.filing.grant_date
                else None,
                "registration_number": item.filing.registration_number,
            },
            "target_filing_date": item.target_filing_date.isoformat()
            if item.target_filing_date
            else None,
            "actual_filing_date": item.actual_filing_date.isoformat()
            if item.actual_filing_date
            else None,
            "estimated_completion": item.estimated_completion.isoformat()
            if item.estimated_completion
            else None,
            "actual_completion": item.actual_completion.isoformat()
            if item.actual_completion
            else None,
            "next_action_description": item.next_action_description,
            "next_action_date": item.next_action_date.isoformat()
            if item.next_action_date
            else None,
            "response_deadline": item.response_deadline.isoformat()
            if item.response_deadline
            else None,
            "estimated_cost": item.estimated_cost,
            "actual_cost": item.actual_cost,
            "budget_approved": item.budget_approved,
            "budget_approval_date": item.budget_approval_date.isoformat()
            if item.budget_approval_date
            else None,
            "invoices": item.invoices,
            "depends_on": item.depends_on,
            "blocks": item.blocks,
            "document_paths": item.document_paths,
            "tags": item.tags,
            "created_at": item.created_at.isoformat(),
            "updated_at": item.updated_at.isoformat(),
            "created_by": item.created_by,
            "last_modified_by": item.last_modified_by,
            "days_until_next_action": item.days_until_next_action(),
            "overdue": item.is_overdue(),
        }
    )
    return 0


@legal.command("create")
@click.option(
    "--type",
    "exec_type",
    type=click.Choice(
        [
            "patent_provisional",
            "patent_non_provisional",
            "patent_ep",
            "patent_international",
            "trademark_us",
            "trademark_eu",
            "trademark_international",
            "ccats_classification",
            "export_license",
            "copyright_registration",
        ]
    ),
    required=True,
)
@click.option("--title", required=True)
@click.option("--description", required=True)
@click.option(
    "--priority", type=click.Choice(["critical", "high", "medium", "low"]), default="medium"
)
@click.option("--owner", default="")
@click.option("--assignee", default="")
@click.option("--target-filing-date", help="ISO format date")
@click.option("--estimated-cost", type=float, default=0.0)
@click.option("--tags", multiple=True)
@click.option("--created-by", default="cli")
@click.pass_context
def legal_create(
    ctx: Context,
    exec_type: str,
    title: str,
    description: str,
    priority: str,
    owner: str,
    assignee: str,
    target_filing_date: str | None,
    estimated_cost: float,
    tags: tuple[str, ...],
    created_by: str,
) -> int:
    """Create a new legal execution item."""
    service = get_legal_tracking_service()

    target_date = None
    if target_filing_date:
        from datetime import datetime

        target_date = datetime.fromisoformat(target_filing_date)

    item = service.create_item(
        execution_type=LegalExecutionType(exec_type),
        title=title,
        description=description,
        priority=LegalExecutionPriority(priority),
        owner=owner,
        assignee=assignee,
        target_filing_date=target_date,
        estimated_cost=estimated_cost,
        tags=list(tags),
        created_by=created_by,
    )

    print_json(
        {
            "item_id": item.item_id,
            "title": item.title,
            "type": item.execution_type.value,
            "status": item.status.value,
        }
    )
    return 0


@legal.command("update-status")
@click.argument("item_id")
@click.argument(
    "status",
    type=click.Choice(
        [
            "planning",
            "attorney_engaged",
            "drafting",
            "internal_review",
            "finalizing",
            "filed",
            "pending_examination",
            "office_action",
            "responding",
            "allowed",
            "registered",
            "abandoned",
            "rejected",
            "on_hold",
        ]
    ),
)
@click.option("--modified-by", default="cli")
@click.pass_context
def legal_update_status(ctx: Context, item_id: str, status: str, modified_by: str) -> int:
    """Update legal item status."""
    service = get_legal_tracking_service()
    item = service.update_status(item_id, LegalExecutionStatus(status), modified_by)
    print_json(
        {
            "item_id": item.item_id,
            "title": item.title,
            "status": item.status.value,
            "updated_at": item.updated_at.isoformat(),
        }
    )
    return 0


@legal.command("set-next-action")
@click.argument("item_id")
@click.argument("description")
@click.argument("due_date")
@click.option("--modified-by", default="cli")
@click.pass_context
def legal_set_next_action(
    ctx: Context, item_id: str, description: str, due_date: str, modified_by: str
) -> int:
    """Set next action for a legal item."""
    from datetime import datetime

    service = get_legal_tracking_service()
    due = datetime.fromisoformat(due_date)
    item = service.set_next_action(item_id, description, due, modified_by)
    print_json(
        {
            "item_id": item.item_id,
            "title": item.title,
            "next_action": item.next_action_description,
            "next_action_date": item.next_action_date.isoformat()
            if item.next_action_date
            else None,
        }
    )
    return 0


@legal.command("add-invoice")
@click.argument("item_id")
@click.argument("amount", type=float)
@click.argument("date")
@click.argument("description")
@click.option("--invoice-number", default="")
@click.pass_context
def legal_add_invoice(
    ctx: Context, item_id: str, amount: float, date: str, description: str, invoice_number: str
) -> int:
    """Add invoice to legal item."""
    from datetime import datetime

    service = get_legal_tracking_service()
    item = service.add_invoice(
        item_id, amount, datetime.fromisoformat(date), description, invoice_number
    )
    print_json(
        {
            "item_id": item.item_id,
            "title": item.title,
            "actual_cost": item.actual_cost,
        }
    )
    return 0


@legal.command("add-document")
@click.argument("item_id")
@click.argument("document_path")
@click.pass_context
def legal_add_document(ctx: Context, item_id: str, document_path: str) -> int:
    """Add document path to legal item."""
    service = get_legal_tracking_service()
    item = service.add_document(item_id, document_path)
    print_json(
        {
            "item_id": item.item_id,
            "title": item.title,
            "documents": item.document_paths,
        }
    )
    return 0


@legal.command("dashboard")
@click.pass_context
def legal_dashboard(ctx: Context) -> int:
    """Show legal execution dashboard."""
    service = get_legal_tracking_service()
    dashboard = service.get_dashboard_data()
    print_json(dashboard)
    return 0


@legal.command("timeline")
@click.argument("item_id")
@click.pass_context
def legal_timeline(ctx: Context, item_id: str) -> int:
    """Get timeline for a legal item."""
    service = get_legal_tracking_service()
    timeline = service.get_item_timeline(item_id)
    print_json(timeline)
    return 0


@legal.command("export")
@click.option("--format", type=click.Choice(["json", "csv"]), default="json")
@click.option("--output", type=click.Path(), help="Output file path")
@click.pass_context
def legal_export(ctx: Context, format: str, output: str | None) -> int:
    """Export all legal items."""
    service = get_legal_tracking_service()
    data = service.export_items(format)
    if output:
        from pathlib import Path

        Path(output).write_text(data)
        click.echo(f"Exported to {output}")
    else:
        click.echo(data)
    return 0


@legal.command("check-reminders")
@click.pass_context
def legal_check_reminders(ctx: Context) -> int:
    """Check and send due reminders (run via cron)."""
    scheduler = get_reminder_scheduler()
    results = scheduler.check_and_send_reminders()
    print_json(results)
    return 0


@legal.command("reminder-schedule")
@click.pass_context
def legal_reminder_schedule(ctx: Context) -> int:
    """Show upcoming reminder schedule."""
    scheduler = get_reminder_scheduler()
    schedule = scheduler.get_reminder_schedule()
    print_json(schedule)
    return 0


@legal.command("send-reminder")
@click.argument("item_id")
@click.option("--message", default="")
@click.option("--recipients", multiple=True)
@click.pass_context
def legal_send_reminder(
    ctx: Context, item_id: str, message: str, recipients: tuple[str, ...]
) -> int:
    """Send manual reminder for an item."""
    scheduler = get_reminder_scheduler()
    success = scheduler.send_manual_reminder(
        item_id, message, list(recipients) if recipients else None
    )
    print_json({"success": success})
    return 0 if success else 1


def main() -> int:
    """Entry point for console script."""
    return cli()  # type: ignore[no-any-return]


if __name__ == "__main__":
    sys.exit(main())
