"""Evidence (MEM-E) routes."""

from datetime import datetime

from fastapi import APIRouter, HTTPException, Query, Request

from ucies.api.schemas import (
    EvidenceAppendResponse,
    EvidenceGetResponse,
    EvidenceListResponse,
    EvidenceRecordRequest,
    EvidenceRecordResponse,
)
from ucies.models import EvidenceRecord

router = APIRouter()


def _to_response(record: EvidenceRecord | dict) -> EvidenceRecordResponse:
    """Convert model or dict to response schema."""
    if isinstance(record, dict):
        return EvidenceRecordResponse(
            id=record["id"],
            source=record["source"],
            acquisition_method=record["acquisition_method"],
            timestamp=datetime.fromisoformat(record["timestamp"])
            if isinstance(record["timestamp"], str)
            else record["timestamp"],
            epistemic_status=record["epistemic_status"],
            confidence=record["confidence"],
            supersession_links=record["supersession_links"],
            integrity_hash=record["integrity_hash"],
        )
    return EvidenceRecordResponse(
        id=record.id,
        source=record.source,
        acquisition_method=record.acquisition_method,
        timestamp=record.timestamp,
        epistemic_status=record.epistemic_status,
        confidence=record.confidence,
        supersession_links=record.supersession_links,
        integrity_hash=record.integrity_hash,
    )


def _get_error_detail(result) -> str:
    """Extract error detail from InterfaceResult."""
    if result.success:
        return ""
    if result.error:
        return result.error
    return "; ".join(r.message for r in result.results if not r.passed)


@router.post("/append", response_model=EvidenceAppendResponse)
async def append_evidence(request: Request, payload: EvidenceRecordRequest):
    """Append evidence record to MEM-E."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    # Convert to model - epistemic_status is already validated by schema
    record = EvidenceRecord(
        id=payload.id,
        source=payload.source,
        acquisition_method=payload.acquisition_method,
        epistemic_status=payload.epistemic_status,
        confidence=payload.confidence,
        supersession_links=payload.supersession_links,
    )

    result = interface.evidence_append(record, caller_identity=caller)

    if not result.success:
        raise HTTPException(status_code=400, detail=_get_error_detail(result))

    return EvidenceAppendResponse(
        message="Evidence record appended successfully",
        audit_id=result.audit_id,
        record=_to_response(record),
    )


@router.get("/{evidence_id}", response_model=EvidenceGetResponse)
async def get_evidence(request: Request, evidence_id: str):
    """Get evidence record by ID."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    result = interface.evidence_get(evidence_id, caller_identity=caller)

    if not result.success:
        raise HTTPException(status_code=404, detail=_get_error_detail(result))

    # evidence_get returns {"record": {...}}
    record_data = result.data.get("record") if isinstance(result.data, dict) else result.data

    return EvidenceGetResponse(
        message="Evidence record retrieved successfully",
        audit_id=result.audit_id,
        record=_to_response(record_data),
    )


@router.get("", response_model=EvidenceListResponse)
@router.get("/", response_model=EvidenceListResponse)
async def list_evidence(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    source: str | None = None,
    epistemic_status: str | None = None,
):
    """List evidence records with pagination and filters."""
    interface = request.app.state.interface
    caller = request.state.caller_identity

    # Get all evidence (store doesn't have built-in pagination, so we do it here)
    result = interface.evidence_list(caller_identity=caller)

    if not result.success:
        raise HTTPException(status_code=400, detail=_get_error_detail(result))

    records = result.data

    # Apply filters (records are dicts from interface)
    if source:
        records = [r for r in records if r["source"] == source]
    if epistemic_status:
        records = [r for r in records if r["epistemic_status"] == epistemic_status]

    # Paginate
    total = len(records)
    start = (page - 1) * page_size
    end = start + page_size
    paginated = records[start:end]

    return EvidenceListResponse(
        message=f"Retrieved {len(paginated)} of {total} evidence records",
        items=[_to_response(r) for r in paginated],
        total=total,
        page=page,
        page_size=page_size,
        has_next=end < total,
        has_prev=page > 1,
    )
