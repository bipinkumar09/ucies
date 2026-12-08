"""Recommendations routes."""

from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Request, HTTPException, Query
from ucies.api.schemas import (
    RecommendationRequest,
    RecommendationCreateResponse,
    RecommendationAcceptRequest,
    RecommendationAcceptResponse,
    RecommendationQueryRequest,
    RecommendationQueryResponse,
    RecommendationResponse,
)

router = APIRouter()


def _to_response(record) -> RecommendationResponse:
    """Convert model to response schema."""
    return RecommendationResponse(
        recommendation_id=record.recommendation_id,
        type=record.type,
        payload=record.payload,
        authority_level=record.authority_level,
        actor_identity=record.actor_identity,
        status=record.status,
        domain=record.domain,
        scope=record.scope,
        created_at=record.created_at,
        expires_at=record.expires_at,
        audit_id=record.audit_id,
    )


@router.post("", response_model=RecommendationCreateResponse)
async def create_recommendation(request: Request, payload: RecommendationRequest):
    """Create a recommendation (authority level 0-4, max A4)."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    # Verify authority level doesn't exceed A4 (recommendation ceiling LAW-010)
    if payload.authority_level > 4:
        raise HTTPException(
            status_code=403,
            detail="Recommendation authority level cannot exceed A4 (LAW-010)",
        )

    # Build context with domain/scope for LAW-010
    context = {}
    if payload.domain:
        context["domain"] = payload.domain
    if payload.scope:
        context["scope"] = payload.scope

    result = interface.recommendation_create(
        type=payload.type,
        payload=payload.payload,
        authority_level=payload.authority_level,
        actor_identity=payload.actor_identity,
        caller_identity=caller,
        context=context if context else None,
    )

    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)

    return RecommendationCreateResponse(
        message="Recommendation created successfully",
        recommendation=_to_response(result.data),
    )


@router.post("/accept", response_model=RecommendationAcceptResponse)
async def accept_recommendation(request: Request, payload: RecommendationAcceptRequest):
    """Accept or reject a recommendation."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    result = interface.recommendation_accept(
        recommendation_id=payload.recommendation_id,
        actor_identity=payload.actor_identity,
        accept=payload.accept,
        caller_identity=caller,
    )

    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)

    return RecommendationAcceptResponse(
        message=f"Recommendation {'accepted' if payload.accept else 'rejected'}",
        recommendation_id=payload.recommendation_id,
        accepted=payload.accept,
        actor_identity=payload.actor_identity,
        acted_at=datetime.utcnow(),
        audit_id=result.audit_id,
    )


@router.get("/{recommendation_id}", response_model=RecommendationCreateResponse)
async def get_recommendation(request: Request, recommendation_id: str):
    """Get recommendation by ID."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    result = interface.recommendation_get(
        recommendation_id=recommendation_id,
        caller_identity=caller,
    )

    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)

    return RecommendationCreateResponse(
        message="Recommendation retrieved successfully",
        recommendation=_to_response(result.data),
    )


@router.post("/query", response_model=RecommendationQueryResponse)
async def query_recommendations(request: Request, payload: RecommendationQueryRequest):
    """Query recommendations."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    result = interface.recommendation_query(
        type=payload.type,
        status=payload.status,
        actor_identity=payload.actor_identity,
        limit=payload.limit,
        offset=payload.offset,
        caller_identity=caller,
    )

    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)

    records = result.data
    total = len(records)

    return RecommendationQueryResponse(
        message=f"Retrieved {len(records)} recommendations",
        items=[_to_response(r) for r in records],
        total=total,
        page=(payload.offset // payload.limit) + 1,
        page_size=payload.limit,
        has_next=len(records) == payload.limit,
        has_prev=payload.offset > 0,
    )