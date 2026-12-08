"""Episodic Memory (MEM-P) routes."""

from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Request, HTTPException, Query
from ucies.api.schemas import (
    EpisodicAppendRequest,
    EpisodicRecordResponse,
    EpisodicAppendResponse,
    EpisodicQueryRequest,
    EpisodicQueryResponse,
)

router = APIRouter()


def _to_response(record) -> EpisodicRecordResponse:
    """Convert model to response schema."""
    return EpisodicRecordResponse(
        id=record.id,
        session_id=record.session_id,
        event_type=record.event_type,
        payload=record.payload,
        timestamp=record.timestamp,
        tags=record.tags,
        domain=record.domain,
        scope=record.scope,
        created_at=record.created_at,
    )


@router.post("/append", response_model=EpisodicAppendResponse)
async def append_episodic(request: Request, payload: EpisodicAppendRequest):
    """Append episodic record to MEM-P."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    timestamp = payload.timestamp or datetime.utcnow()

    # Build context with domain/scope for LAW-010
    context = {}
    if payload.domain:
        context["domain"] = payload.domain
    if payload.scope:
        context["scope"] = payload.scope

    result = interface.episodic_append(
        episode_id=payload.id,
        session_id=payload.session_id,
        event_type=payload.event_type,
        payload=payload.payload,
        timestamp=timestamp,
        caller_identity=caller,
        tags=payload.tags,
        context=context if context else None,
    )

    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)

    return EpisodicAppendResponse(
        message="Episodic record appended successfully",
        audit_id=result.audit_id,
        record=_to_response(result.data),
    )


@router.post("/query", response_model=EpisodicQueryResponse)
async def query_episodic(request: Request, payload: EpisodicQueryRequest):
    """Query episodic memory."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    result = interface.episodic_query(
        session_id=payload.session_id,
        event_type=payload.event_type,
        start_time=payload.start_time,
        end_time=payload.end_time,
        tags=payload.tags,
        limit=payload.limit,
        offset=payload.offset,
        caller_identity=caller,
    )

    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)

    records = result.data
    total = len(records)  # Store doesn't return total, approximate

    return EpisodicQueryResponse(
        message=f"Retrieved {len(records)} episodic records",
        items=[_to_response(r) for r in records],
        total=total,
        page=(payload.offset // payload.limit) + 1,
        page_size=payload.limit,
        has_next=len(records) == payload.limit,
        has_prev=payload.offset > 0,
    )


@router.get("/{episode_id}", response_model=EpisodicAppendResponse)
async def get_episodic(request: Request, episode_id: str):
    """Get single episodic record by ID."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    # Use query with specific ID - store may not have direct get
    result = interface.episodic_query(
        session_id=None,
        event_type=None,
        start_time=None,
        end_time=None,
        tags=None,
        limit=1,
        offset=0,
        caller_identity=caller,
    )

    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)

    # Filter by ID
    matching = [r for r in result.data if r.id == episode_id]
    if not matching:
        raise HTTPException(status_code=404, detail="Episode not found")

    return EpisodicAppendResponse(
        message="Episodic record retrieved successfully",
        audit_id=result.audit_id,
        record=_to_response(matching[0]),
    )