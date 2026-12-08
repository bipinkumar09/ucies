"""Working Memory (MEM-W) routes."""

from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Request, HTTPException, Query
from ucies.api.schemas import (
    WorkingPutRequest,
    WorkingGetResponse,
    WorkingDeleteResponse,
    WorkingSessionResponse,
)

router = APIRouter()


@router.put("/{session_id}/{key}", response_model=WorkingGetResponse)
async def put_working(request: Request, session_id: str, key: str, payload: WorkingPutRequest):
    """Put item in working memory."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    # Validate session_id and key match path
    if payload.session_id != session_id:
        raise HTTPException(status_code=400, detail="Session ID in path and body must match")
    if payload.key != key:
        raise HTTPException(status_code=400, detail="Key in path and body must match")

    # Build context with domain/scope for LAW-010
    context = {}
    if payload.domain:
        context["domain"] = payload.domain
    if payload.scope:
        context["scope"] = payload.scope

    result = interface.working_put(
        session_id=session_id,
        key=key,
        data=payload.data,
        caller_identity=caller,
        ttl_seconds=payload.ttl_seconds,
        context=context if context else None,
    )

    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)

    return WorkingGetResponse(
        message="Working memory item stored successfully",
        session_id=session_id,
        key=key,
        data=payload.data,
        created_at=datetime.utcnow(),  # Store doesn't return this, approximate
        expires_at=None,  # Would need to compute from TTL
        audit_id=result.audit_id,
    )


@router.get("/{session_id}/{key}", response_model=WorkingGetResponse)
async def get_working(request: Request, session_id: str, key: str):
    """Get item from working memory."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    result = interface.working_get(session_id=session_id, key=key, caller_identity=caller)

    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)

    return WorkingGetResponse(
        message="Working memory item retrieved successfully",
        session_id=session_id,
        key=key,
        data=result.data,
        created_at=datetime.utcnow(),
        expires_at=None,
        audit_id=result.audit_id,
    )


@router.delete("/{session_id}/{key}", response_model=WorkingDeleteResponse)
async def delete_working(request: Request, session_id: str, key: str):
    """Delete item from working memory."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    result = interface.working_delete(session_id=session_id, key=key, caller_identity=caller)

    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)

    return WorkingDeleteResponse(
        message="Working memory item deleted successfully",
        session_id=session_id,
        key=key,
        deleted=True,
        audit_id=result.audit_id,
    )


@router.get("/{session_id}", response_model=WorkingSessionResponse)
async def get_session(request: Request, session_id: str):
    """Get all items in a working memory session."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    result = interface.working_get_session(session_id=session_id, caller_identity=caller)

    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)

    return WorkingSessionResponse(
        message="Session retrieved successfully",
        session_id=session_id,
        items=result.data,
        created_at=datetime.utcnow(),
        expires_at=None,
    )


@router.delete("/{session_id}", response_model=WorkingDeleteResponse)
async def clear_session(request: Request, session_id: str):
    """Clear entire working memory session."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    result = interface.working_clear_session(session_id=session_id, caller_identity=caller)

    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)

    return WorkingDeleteResponse(
        message="Session cleared successfully",
        session_id=session_id,
        key="*",
        deleted=True,
        audit_id=result.audit_id,
    )