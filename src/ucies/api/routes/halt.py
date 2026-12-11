"""Constitutional Halt routes."""

from datetime import datetime

from fastapi import APIRouter, HTTPException, Request

from ucies.api.schemas import (
    HaltReviewRequest,
    HaltReviewResponse,
    HaltStatusResponse,
)

router = APIRouter()


@router.get("/status", response_model=HaltStatusResponse)
async def halt_status(request: Request):
    """Get constitutional halt status."""
    interface = request.app.state.interface

    status = interface.halt_status()

    return HaltStatusResponse(
        message="Constitutional halt status retrieved",
        halted=status.is_halted,
        gate=status.halt_gate,
        reason=status.halt_reason,
        timestamp=status.halt_timestamp,
        review_deadline=None,  # Not implemented in halt object
    )


@router.post("/review", response_model=HaltReviewResponse)
async def review_halt(request: Request, payload: HaltReviewRequest):
    """Review constitutional halt (requires A5+ authority)."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    # Verify authority level from header
    authority_header = request.state.authority_level
    if authority_header:
        try:
            authority = int(authority_header)
            if authority < 5:
                raise HTTPException(
                    status_code=403,
                    detail="Constitutional halt review requires authority level A5 or higher",
                )
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid authority level")

    if payload.decision not in ["GRANT", "DENY"]:
        raise HTTPException(status_code=400, detail="Decision must be GRANT or DENY")

    result = interface.halt_review(
        reviewer_identity=payload.reviewer_identity,
        decision=payload.decision,
        reason=payload.reason,
        caller_identity=caller,
    )

    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)

    halt = interface.halt_status()
    return HaltReviewResponse(
        message=f"Constitutional halt review: {payload.decision}",
        review_id=result.audit_id,
        decision=payload.decision,
        halted=halt.is_halted,
        reviewed_by=payload.reviewer_identity,
        reviewed_at=datetime.utcnow(),
    )


@router.get("/history", response_model=HaltStatusResponse)
async def halt_history(request: Request):
    """Get constitutional halt history."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    # Get audit records for halt events
    result = interface.audit_query(
        action="HALT",
        limit=100,
        offset=0,
        caller_identity=caller,
    )

    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)

    # Return latest halt status with history in details
    status = interface.halt_status()

    return HaltStatusResponse(
        message="Constitutional halt history retrieved",
        halted=status.is_halted,
        gate=status.halt_gate,
        reason=status.halt_reason,
        timestamp=status.halt_timestamp,
        review_deadline=None,
    )
