"""Procedural Memory (MEM-M) routes."""

from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Request, HTTPException, Query
from ucies.api.schemas import (
    ProceduralStoreRequest,
    ProceduralRecordResponse,
    ProceduralStoreResponse,
    ProceduralGetResponse,
    ProceduralQueryRequest,
    ProceduralQueryResponse,
)

router = APIRouter()


def _to_response(record) -> ProceduralRecordResponse:
    """Convert model to response schema."""
    return ProceduralRecordResponse(
        procedure_id=record.procedure_id,
        name=record.name,
        description=record.description,
        steps=record.steps,
        domain=record.domain,
        scope=record.scope,
        preconditions=record.preconditions,
        postconditions=record.postconditions,
        version=record.version,
        tags=record.tags,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


@router.post("/store", response_model=ProceduralStoreResponse)
async def store_procedural(request: Request, payload: ProceduralStoreRequest):
    """Store procedure in MEM-M."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    # Build context with domain/scope for LAW-010
    context = {}
    if payload.domain:
        context["domain"] = payload.domain
    if payload.scope:
        context["scope"] = payload.scope

    result = interface.procedural_store(
        procedure_id=payload.procedure_id,
        name=payload.name,
        description=payload.description,
        steps=payload.steps,
        domain=payload.domain,
        scope=payload.scope,
        preconditions=payload.preconditions,
        postconditions=payload.postconditions,
        version=payload.version,
        tags=payload.tags,
        caller_identity=caller,
        context=context if context else None,
    )

    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)

    return ProceduralStoreResponse(
        message="Procedure stored successfully",
        audit_id=result.audit_id,
        record=_to_response(result.data),
    )


@router.get("/{procedure_id}", response_model=ProceduralGetResponse)
async def get_procedural(request: Request, procedure_id: str):
    """Get procedure by ID."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    result = interface.procedural_get(procedure_id=procedure_id, caller_identity=caller)

    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)

    return ProceduralGetResponse(
        message="Procedure retrieved successfully",
        audit_id=result.audit_id,
        record=_to_response(result.data),
    )


@router.post("/query", response_model=ProceduralQueryResponse)
async def query_procedural(request: Request, payload: ProceduralQueryRequest):
    """Query procedural memory."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    result = interface.procedural_query(
        domain=payload.domain,
        scope=payload.scope,
        tags=payload.tags,
        limit=payload.limit,
        offset=payload.offset,
        caller_identity=caller,
    )

    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)

    records = result.data
    total = len(records)

    return ProceduralQueryResponse(
        message=f"Retrieved {len(records)} procedures",
        items=[_to_response(r) for r in records],
        total=total,
        page=(payload.offset // payload.limit) + 1,
        page_size=payload.limit,
        has_next=len(records) == payload.limit,
        has_prev=payload.offset > 0,
    )


@router.delete("/{procedure_id}", response_model=ProceduralStoreResponse)
async def delete_procedural(request: Request, procedure_id: str):
    """Delete procedure."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    result = interface.procedural_delete(procedure_id=procedure_id, caller_identity=caller)

    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)

    return ProceduralStoreResponse(
        message="Procedure deleted successfully",
        audit_id=result.audit_id,
        record=_to_response(result.data),
    )