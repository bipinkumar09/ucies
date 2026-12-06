"""Transport-neutral authenticated record operations for the UCIES core."""

from __future__ import annotations

from typing import Any, Mapping
from uuid import UUID

from .authorized_storage import (
    APPEND_RECORD_ACTION,
    READ_LATEST_RECORD_ACTION,
    AuthorizedRecordStore,
    record_resource,
)
from .identity import TenantAuthorizationBoundary
from .storage import RecordType, StoredRecord, StoredRecordMetadata


class AuthenticatedRecordApplication:
    """Compose request authorization with authorized tenant storage.

    This layer is independent of HTTP and receives credentials and tenant
    lookup values from a future trusted transport adapter. The injected
    boundary remains responsible for authentication and membership decisions.
    """

    def __init__(
        self,
        authorization: TenantAuthorizationBoundary,
        records: AuthorizedRecordStore,
    ) -> None:
        if not callable(getattr(authorization, "authorize", None)):
            raise ValueError("a tenant authorization boundary is required")
        if not callable(getattr(records, "append", None)) or not callable(getattr(records, "get_latest", None)):
            raise ValueError("an authorized record store is required")
        self._authorization = authorization
        self._records = records

    def append(
        self,
        credential: str,
        tenant_id: UUID,
        record_type: RecordType,
        record_id: str,
        payload: Mapping[str, Any],
        *,
        purpose: str,
        revision: int = 1,
        previous_digest: str | None = None,
    ) -> StoredRecordMetadata:
        resource = record_resource(record_type, record_id)
        context = self._authorization.authorize(
            credential,
            tenant_id,
            action=APPEND_RECORD_ACTION,
            resource=resource,
            purpose=purpose,
        )
        return self._records.append(
            context,
            record_type,
            record_id,
            payload,
            purpose=purpose,
            revision=revision,
            previous_digest=previous_digest,
        )

    def get_latest(
        self,
        credential: str,
        tenant_id: UUID,
        record_type: RecordType,
        record_id: str,
        *,
        purpose: str,
    ) -> StoredRecord | None:
        resource = record_resource(record_type, record_id)
        context = self._authorization.authorize(
            credential,
            tenant_id,
            action=READ_LATEST_RECORD_ACTION,
            resource=resource,
            purpose=purpose,
        )
        return self._records.get_latest(
            context,
            record_type,
            record_id,
            purpose=purpose,
        )
