"""Semantic Memory (MEM-D) routes."""

from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Request, HTTPException, Query
from ucies.api.schemas import (
    SemanticUpsertRequest,
    SemanticRecordResponse,
    SemanticUpsertResponse,
    SemanticGetResponse,
    SemanticQueryRequest,
    SemanticQueryResponse,
)

router = APIRouter()


def _to_response(record) -> SemanticRecordResponse:
    """Convert model to response schema."""
    return SemanticRecordResponse(
        concept_id=record.concept_id,
        label=record.label,
        definition=record.definition,
        domain=record.domain,
        scope=record.scope,
        properties=record.properties,
        relationships=record.relationships,
        embeddings=record.embeddings,
        tags=record.tags,
        version=record.version,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


@router.put("/{concept_id}", response_model=SemanticUpsertResponse)
async def upsert_semantic(request: Request, concept_id: str, payload: SemanticUpsertRequest):
    """Upsert semantic concept in MEM-D."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    if payload.concept_id != concept_id:
        raise HTTPException(status_code=400, detail="Concept ID in path and body must match")

    # Build context with domain/scope for LAW-010
    context = {}
    if payload.domain:
        context["domain"] = payload.domain
    if payload.scope:
        context["scope"] = payload.scope

    result = interface.semantic_upsert(
        concept_id=payload.concept_id,
        label=payload.label,
        definition=payload.definition,
        domain=payload.domain,
        scope=payload.scope,
        properties=payload.properties,
        relationships=payload.relationships,
        embeddings=payload.embeddings,
        tags=payload.tags,
        caller_identity=caller,
        context=context if context else None,
    )

    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)

    return SemanticUpsertResponse(
        message="Semantic concept upserted successfully",
        audit_id=result.audit_id,
        record=_to_response(result.data),
    )


@router.get("/{concept_id}", response_model=SemanticGetResponse)
async def get_semantic(request: Request, concept_id: str):
    """Get semantic concept by ID."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    result = interface.semantic_get(concept_id=concept_id, caller_identity=caller)

    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)

    return SemanticGetResponse(
        message="Semantic concept retrieved successfully",
        audit_id=result.audit_id,
        record=_to_response(result.data),
    )


@router.post("/query", response_model=SemanticQueryResponse)
async def query_semantic(request: Request, payload: SemanticQueryRequest):
    """Query semantic memory."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    result = interface.semantic_query(
        domain=payload.domain,
        scope=payload.scope,
        label_contains=payload.label_contains,
        tags=payload.tags,
        limit=payload.limit,
        offset=payload.offset,
        caller_identity=caller,
    )

    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)

    records = result.data
    total = len(records)

    return SemanticQueryResponse(
        message=f"Retrieved {len(records)} semantic concepts",
        items=[_to_response(r) for r in records],
        total=total,
        page=(payload.offset // payload.limit) + 1,
        page_size=payload.limit,
        has_next=len(records) == payload.limit,
        has_prev=payload.offset > 0,
    )


@router.delete("/{concept_id}", response_model=SemanticUpsertResponse)
async def delete_semantic(request: Request, concept_id: str):
    """Delete semantic concept."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    result = interface.semantic_delete(concept_id=concept_id, caller_identity=caller)

    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)

    return SemanticUpsertResponse(
        message="Semantic concept deleted successfully",
        audit_id=result.audit_id,
        record=_to_response(result.data),
    )