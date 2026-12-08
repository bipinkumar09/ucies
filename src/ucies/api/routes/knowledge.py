"""Knowledge Memory (MEM-K) routes."""

from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Request, HTTPException, Query
from ucies.api.schemas import (
    KnowledgeProposeRequest,
    KnowledgeRecordResponse,
    KnowledgeProposeResponse,
    KnowledgeTransitionRequest,
    KnowledgeTransitionResponse,
    KnowledgeQueryRequest,
    KnowledgeQueryResponse,
    KnowledgeStateStr,
)

router = APIRouter()


def _to_response(record) -> KnowledgeRecordResponse:
    """Convert model to response schema."""
    return KnowledgeRecordResponse(
        id=record.id,
        content=record.content,
        domain=record.domain,
        scope=record.scope,
        state=record.state,
        evidence_ids=record.evidence_ids,
        confidence=record.confidence,
        tags=record.tags,
        proposed_by=record.proposed_by,
        vetted_by=record.vetted_by,
        vetoed_by=record.vetoed_by,
        veto_reason=record.veto_reason,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


@router.post("/propose", response_model=KnowledgeProposeResponse)
async def propose_knowledge(request: Request, payload: KnowledgeProposeRequest):
    """Propose knowledge item to MEM-K."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    result = interface.knowledge_propose(
        knowledge_id=payload.id,
        content=payload.content,
        domain=payload.domain,
        scope=payload.scope,
        evidence_ids=payload.evidence_ids,
        confidence=payload.confidence,
        tags=payload.tags,
        proposed_by=payload.proposed_by,
        caller_identity=caller,
    )

    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)

    return KnowledgeProposeResponse(
        message="Knowledge item proposed successfully",
        audit_id=result.audit_id,
        record=_to_response(result.data),
    )


@router.post("/{knowledge_id}/transition", response_model=KnowledgeTransitionResponse)
async def transition_knowledge(request: Request, knowledge_id: str, payload: KnowledgeTransitionRequest):
    """Transition knowledge state."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    # Interface expects string state
    result = interface.knowledge_transition(
        claim_id=knowledge_id,
        new_state=payload.target_state,
        owner=payload.actor_identity,
        contract_id=payload.reason or "api-transition",
        caller_identity=caller,
    )

    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)

    return KnowledgeTransitionResponse(
        message=f"Knowledge transitioned to {payload.target_state}",
        audit_id=result.audit_id,
        record=_to_response(result.data),
    )


@router.get("/{knowledge_id}", response_model=KnowledgeProposeResponse)
async def get_knowledge(request: Request, knowledge_id: str):
    """Get knowledge item by ID."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    result = interface.knowledge_get(knowledge_id=knowledge_id, caller_identity=caller)

    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)

    return KnowledgeProposeResponse(
        message="Knowledge item retrieved successfully",
        audit_id=result.audit_id,
        record=_to_response(result.data),
    )


@router.post("/query", response_model=KnowledgeQueryResponse)
async def query_knowledge(request: Request, payload: KnowledgeQueryRequest):
    """Query knowledge memory."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    result = interface.knowledge_query(
        domain=payload.domain,
        scope=payload.scope,
        state=payload.state if payload.state else None,
        tags=payload.tags,
        limit=payload.limit,
        offset=payload.offset,
        caller_identity=caller,
    )

    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)

    records = result.data
    total = len(records)

    return KnowledgeQueryResponse(
        message=f"Retrieved {len(records)} knowledge items",
        items=[_to_response(r) for r in records],
        total=total,
        page=(payload.offset // payload.limit) + 1,
        page_size=payload.limit,
        has_next=len(records) == payload.limit,
        has_prev=payload.offset > 0,
    )