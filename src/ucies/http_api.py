"""Inert FastAPI adapter for authenticated UCIES record operations.

No module-level ASGI app or default identity/purpose provider is created.
Deployments must inject an authenticated application service and an approved
purpose resolver before routes can be constructed.
"""

from datetime import datetime
from typing import Annotated, Any, Protocol
from uuid import UUID

from fastapi import FastAPI, HTTPException, Request, Security
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, StrictInt

from .authorized_storage import APPEND_RECORD_ACTION, READ_LATEST_RECORD_ACTION, record_resource
from .identity import AuthorizationDenied, AuthorizationUnavailable
from .record_application import AuthenticatedRecordApplication
from .storage import RecordType, RevisionConflict, StorageError, StoredRecord, StoredRecordMetadata


class PurposeResolver(Protocol):
    """Resolve an approved purpose for an operation from trusted server policy."""

    def resolve(self, action: str, record_type: RecordType) -> str:
        """Return a non-empty approved purpose or raise to fail closed."""


class AppendRecordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    payload: dict[str, Any]
    revision: StrictInt = Field(default=1, gt=0)
    previous_digest: str | None = None


class RecordMetadataResponse(BaseModel):
    record_type: str
    record_id: str
    revision: int
    previous_digest: str | None
    payload_digest: str
    recorded_at: datetime


class StoredRecordResponse(RecordMetadataResponse):
    payload: dict[str, Any]


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    detail: ErrorDetail


_ERROR_RESPONSES = {
    401: {"model": ErrorResponse, "description": "Authentication is required."},
    403: {"model": ErrorResponse, "description": "The request is denied."},
    404: {"model": ErrorResponse, "description": "The record is not found."},
    409: {"model": ErrorResponse, "description": "The append revision conflicts."},
    422: {"model": ErrorResponse, "description": "The request is invalid."},
    500: {"model": ErrorResponse, "description": "An internal error occurred."},
    503: {"model": ErrorResponse, "description": "An authorization or storage dependency is unavailable."},
}


def create_app(
    record_application: AuthenticatedRecordApplication,
    purpose_resolver: PurposeResolver,
) -> FastAPI:
    """Build the versioned API only when trusted application dependencies exist."""
    if not callable(getattr(record_application, "append", None)) or not callable(getattr(record_application, "get_latest", None)):
        raise ValueError("an authenticated record application is required")
    if not callable(getattr(purpose_resolver, "resolve", None)):
        raise ValueError("an authority-owned purpose resolver is required")

    app = FastAPI(title="UCIES Platform API", version="0.1.0", debug=False)
    bearer = HTTPBearer(auto_error=False, scheme_name="BearerCredential")

    @app.exception_handler(RequestValidationError)
    async def invalid_request_handler(_request: Request, _error: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"detail": {"code": "invalid_request", "message": "The request is invalid."}},
        )

    def error(status_code: int, code: str, message: str, *, headers: dict[str, str] | None = None) -> HTTPException:
        return HTTPException(
            status_code=status_code,
            detail={"code": code, "message": message},
            headers=headers,
        )

    def credential_or_raise(
        credentials: HTTPAuthorizationCredentials | None,
    ) -> str:
        if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
            raise error(
                401,
                "authentication_required",
                "Valid bearer credentials are required.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return credentials.credentials

    def checked_resource(record_type: RecordType, record_id: str) -> str:
        try:
            return record_resource(record_type, record_id)
        except (TypeError, ValueError):
            raise error(422, "invalid_record_identity", "The record identity is invalid.") from None

    def purpose_for(action: str, record_type: RecordType) -> str:
        try:
            purpose = purpose_resolver.resolve(action, record_type)
        except Exception:
            raise error(503, "purpose_unavailable", "The authorized purpose policy is unavailable.") from None
        if not isinstance(purpose, str) or not purpose.strip() or purpose != purpose.strip():
            raise error(503, "purpose_unavailable", "The authorized purpose policy is unavailable.")
        return purpose

    def invoke(operation):
        try:
            return operation()
        except AuthorizationDenied:
            raise error(403, "request_denied", "The request is denied.") from None
        except AuthorizationUnavailable:
            raise error(503, "authorization_unavailable", "The authorization service is unavailable.") from None
        except RevisionConflict:
            raise error(409, "revision_conflict", "The record revision conflicts with stored state.") from None
        except ValueError:
            raise error(422, "invalid_record_request", "The record request is invalid.") from None
        except StorageError:
            raise error(503, "storage_unavailable", "The storage service is unavailable.") from None
        except Exception:
            raise error(500, "internal_error", "The request could not be completed.") from None

    @app.post(
        "/v1/tenants/{tenant_id}/records/{record_type}/{record_id}/revisions",
        response_model=RecordMetadataResponse,
        status_code=201,
        operation_id="appendRecordRevisionV1",
        responses=_ERROR_RESPONSES,
    )
    def append_record_revision(
        tenant_id: UUID,
        record_type: RecordType,
        record_id: str,
        body: AppendRecordRequest,
        credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)],
    ) -> RecordMetadataResponse:
        checked_resource(record_type, record_id)
        if body.payload.get("id") != record_id:
            raise error(422, "invalid_record_payload", "The record payload does not match its path identity.")
        credential = credential_or_raise(credentials)
        purpose = purpose_for(APPEND_RECORD_ACTION, record_type)
        metadata = invoke(lambda: record_application.append(
            credential,
            tenant_id,
            record_type,
            record_id,
            body.payload,
            purpose=purpose,
            revision=body.revision,
            previous_digest=body.previous_digest,
        ))
        return _metadata_response(metadata)

    @app.get(
        "/v1/tenants/{tenant_id}/records/{record_type}/{record_id}/latest",
        response_model=StoredRecordResponse,
        operation_id="readLatestRecordV1",
        responses=_ERROR_RESPONSES,
    )
    def read_latest_record(
        tenant_id: UUID,
        record_type: RecordType,
        record_id: str,
        credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)],
    ) -> StoredRecordResponse:
        checked_resource(record_type, record_id)
        credential = credential_or_raise(credentials)
        purpose = purpose_for(READ_LATEST_RECORD_ACTION, record_type)
        stored = invoke(lambda: record_application.get_latest(
            credential,
            tenant_id,
            record_type,
            record_id,
            purpose=purpose,
        ))
        if stored is None:
            raise error(404, "record_not_found", "The record is not found.")
        return _stored_record_response(stored)

    return app


def _metadata_response(metadata: StoredRecordMetadata) -> RecordMetadataResponse:
    return RecordMetadataResponse(
        record_type=metadata.record_type,
        record_id=metadata.record_id,
        revision=metadata.revision,
        previous_digest=metadata.previous_digest,
        payload_digest=metadata.payload_digest,
        recorded_at=metadata.recorded_at,
    )


def _stored_record_response(stored: StoredRecord) -> StoredRecordResponse:
    return StoredRecordResponse(
        record_type=stored.metadata.record_type,
        record_id=stored.metadata.record_id,
        revision=stored.metadata.revision,
        previous_digest=stored.metadata.previous_digest,
        payload_digest=stored.metadata.payload_digest,
        recorded_at=stored.metadata.recorded_at,
        payload=dict(stored.payload),
    )
