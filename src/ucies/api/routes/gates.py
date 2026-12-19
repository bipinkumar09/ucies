"""CACA Gates routes."""

from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Request

from ucies.api.schemas import (
    AllGatesEvaluationResponse,
    GateEvaluationRequest,
    GateEvaluationResponse,
    GateResultResponse,
)

router = APIRouter()


def _to_gate_response(result) -> GateResultResponse:
    """Convert gate result to response schema."""
    return GateResultResponse(
        gate=result.gate,
        law=result.law,
        passed=result.passed,
        score=result.score,
        details=result.details,
        timestamp=result.timestamp,
    )


@router.post("/evaluate", response_model=GateEvaluationResponse)
async def evaluate_gates(request: Request, payload: GateEvaluationRequest):
    """Evaluate specific CACA gates for an item."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    # Get the item from appropriate store based on type
    item = None
    if payload.item_type == "evidence":
        result = interface.evidence_get(payload.item_id, caller_identity=caller)
        if result.success:
            item = result.data
    elif payload.item_type == "knowledge":
        result = interface.knowledge_get(payload.item_id, caller_identity=caller)
        if result.success:
            item = result.data
    elif payload.item_type == "semantic":
        result = interface.semantic_get(payload.item_id, caller_identity=caller)
        if result.success:
            item = result.data
    elif payload.item_type == "procedural":
        result = interface.procedural_get(payload.item_id, caller_identity=caller)
        if result.success:
            item = result.data
    elif payload.item_type == "utility":
        result = interface.utility_get(payload.item_id, caller_identity=caller)
        if result.success:
            item = result.data
    elif payload.item_type == "episodic":
        # Episodic doesn't have direct get, use query
        result = interface.episodic_query(
            session_id=None,
            event_type=None,
            start_time=None,
            end_time=None,
            tags=None,
            limit=100,
            offset=0,
            caller_identity=caller,
        )
        if result.success:
            matching = [r for r in result.data if r.id == payload.item_id]
            if matching:
                item = matching[0]
    elif payload.item_type == "working":
        # Working memory uses session_id/key
        # Format: "session_id:key"
        if ":" in payload.item_id:
            session_id, key = payload.item_id.split(":", 1)
            result = interface.working_get(session_id, key, caller_identity=caller)
            if result.success:
                item = result.data

    if item is None:
        raise HTTPException(status_code=404, detail=f"Item not found: {payload.item_id}")

    # Evaluate gates
    if payload.gates:
        # Evaluate specific gates
        results = []
        for gate_num in payload.gates:
            if 1 <= gate_num <= 16:
                gate_method = getattr(interface, f"check_gate_{gate_num:02d}", None)
                if gate_method:
                    gate_result = gate_method(item, **payload.context)
                    results.append(gate_result)
    else:
        # Evaluate all gates
        results = interface.check_all_gates(item)

    gate_responses = [_to_gate_response(r) for r in results]
    overall_passed = all(r.passed for r in results)

    return GateEvaluationResponse(
        message=f"Evaluated {len(results)} gates",
        item_id=payload.item_id,
        item_type=payload.item_type,
        results=gate_responses,
        overall_passed=overall_passed,
        evaluated_at=datetime.now(UTC),
    )


@router.post("/evaluate/all", response_model=AllGatesEvaluationResponse)
async def evaluate_all_gates(request: Request, payload: GateEvaluationRequest):
    """Evaluate all 16 CACA gates for an item."""
    # This just calls the same logic but ensures all gates are evaluated
    payload.gates = None  # Force all gates
    return await evaluate_gates(request, payload)


@router.get("/list", response_model=AllGatesEvaluationResponse)
async def list_gates():
    """List all CACA gates with their laws."""
    gates_info = [
        {"gate": "G1", "law": "LAW-001", "name": "Existence Gate"},
        {"gate": "G2", "law": "LAW-002", "name": "Epistemic Status Gate"},
        {"gate": "G3", "law": "LAW-003", "name": "Confidence Gate"},
        {"gate": "G4", "law": "LAW-004", "name": "Provenance Gate"},
        {"gate": "G5", "law": "LAW-005", "name": "Dependency Gate"},
        {"gate": "G6", "law": "LAW-006", "name": "Evidence Gate"},
        {"gate": "G7", "law": "LAW-007", "name": "Domain Scope Gate"},
        {"gate": "G8", "law": "LAW-008", "name": "Cross-Domain Gate"},
        {"gate": "G9", "law": "LAW-009", "name": "Contradiction Gate"},
        {"gate": "G10", "law": "LAW-010", "name": "Recommendation Ceiling Gate"},
        {"gate": "G11", "law": "LAW-011", "name": "Retention Gate"},
        {"gate": "G12", "law": "LAW-012", "name": "Audit Gate"},
        {"gate": "G13", "law": "LAW-013", "name": "Constitutional Halt Gate"},
        {"gate": "G14", "law": "LAW-014", "name": "Review Gate"},
        {"gate": "G15", "law": "LAW-015", "name": "Identity Gate"},
        {"gate": "G16", "law": "LAW-016", "name": "Authority Gate"},
    ]

    return AllGatesEvaluationResponse(
        message="CACA Gates reference",
        item_id="",
        item_type="",
        results=[
            GateResultResponse(
                gate=g["gate"],
                law=g["law"],
                passed=True,
                details={"name": g["name"]},
                timestamp=datetime.now(UTC),
            )
            for g in gates_info
        ],
        overall_passed=True,
        evaluated_at=datetime.now(UTC),
    )
