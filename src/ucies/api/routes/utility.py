"""Utility Memory (MEM-U) routes."""

from datetime import datetime
from typing import List, Optional, Any
from fastapi import APIRouter, Request, HTTPException, Query
from ucies.api.schemas import (
    UtilityStoreRequest,
    UtilityRecordResponse,
    UtilityStoreResponse,
    UtilityGetResponse,
    UtilityQueryRequest,
    UtilityQueryResponse,
)

router = APIRouter()


def _to_response(record) -> UtilityRecordResponse:
    """Convert model to response schema."""
    return UtilityRecordResponse(
        key=record.key,
        value=record.value,
        domain=record.domain,
        scope=record.scope,
        metadata=record.metadata,
        tags=record.tags,
        created_at=record.created_at,
        updated_at=record.updated_at,
        expires_at=record.expires_at,
    )


@router.put("/{key}", response_model=UtilityStoreResponse)
async def store_utility(request: Request, key: str, payload: UtilityStoreRequest):
    """Store utility value in MEM-U."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    if payload.key != key:
        raise HTTPException(status_code=400, detail="Key in path and body must match")

    # Build context with domain/scope for LAW-010
    context = {}
    if payload.domain:
        context["domain"] = payload.domain
    if payload.scope:
        context["scope"] = payload.scope

    result = interface.utility_store(
        key=payload.key,
        value=payload.value,
        domain=payload.domain,
        scope=payload.scope,
        metadata=payload.metadata,
        ttl_seconds=payload.ttl_seconds,
        tags=payload.tags,
        caller_identity=caller,
        context=context if context else None,
    )

    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)

    return UtilityStoreResponse(
        message="Utility value stored successfully",
        audit_id=result.audit_id,
        record=_to_response(result.data),
    )


@router.get("/{key}", response_model=UtilityGetResponse)
async def get_utility(request: Request, key: str):
    """Get utility value by key."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    result = interface.utility_get(key=key, caller_identity=caller)

    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)

    return UtilityGetResponse(
        message="Utility value retrieved successfully",
        audit_id=result.audit_id,
        record=_to_response(result.data),
    )


@router.post("/query", response_model=UtilityQueryResponse)
async def query_utility(request: Request, payload: UtilityQueryRequest):
    """Query utility memory."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    result = interface.utility_query(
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

    return UtilityQueryResponse(
        message=f"Retrieved {len(records)} utility values",
        items=[_to_response(r) for r in records],
        total=total,
        page=(payload.offset // payload.limit) + 1,
        page_size=payload.limit,
        has_next=len(records) == payload.limit,
        has_prev=payload.offset > 0,
    )


@router.delete("/{key}", response_model=UtilityStoreResponse)
async def delete_utility(request: Request, key: str):
    """Delete utility value."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    result = interface.utility_delete(key=key, caller_identity=caller)

    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)

    return UtilityStoreResponse(
        message="Utility value deleted successfully",
        audit_id=result.audit_id,
        record=_to_response(result.data),
    )