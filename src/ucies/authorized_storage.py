"""Tenant-authorized application facade for the UCIES record-store port.

This module consumes an in-process authorization result. It does not validate
credentials, create tenant memberships, select an identity provider, or make
Python module boundaries a security sandbox.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Mapping, Protocol

from .identity import AuthorizedTenantContext, VerifiedPrincipal
from .storage import (
    RecordStore,
    RecordType,
    StoredRecord,
    StoredRecordMetadata,
    TenantContext,
    canonical_payload_bytes,
    validate_record_identity,
)


APPEND_RECORD_ACTION = "ucies.record.append"
READ_LATEST_RECORD_ACTION = "ucies.record.read_latest"


class AuthorizedStorageError(RuntimeError):
    """Base class for fail-closed application-boundary errors."""


class StorageAuthorizationDenied(AuthorizedStorageError):
    """The supplied authorization context does not cover this operation."""


class ActorReferenceUnavailable(AuthorizedStorageError):
    """The injected actor mapper failed or returned an invalid reference."""


@dataclass(frozen=True, slots=True)
class StorageActorReference:
    """Opaque, authority-mapped actor identifier accepted by persistence."""

    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not self.value.strip() or self.value != self.value.strip():
            raise ValueError("storage actor reference must be non-empty trimmed text")


class ActorReferenceMapper(Protocol):
    """Deployment-owned mapping from principal claims to a storage actor ID."""

    def map_actor(self, principal: VerifiedPrincipal) -> StorageActorReference:
        """Return an opaque ID in the authority's approved storage namespace."""


def record_resource(record_type: RecordType, record_id: str) -> str:
    """Return the canonical resource string used by the authorization decision."""
    validate_record_identity(record_type, record_id)
    return f"ucies.record:{record_type}:{record_id}"


class AuthorizedRecordStore:
    """Scope-check authorized contexts before calling a tenant-scoped store.

    Callers must supply the same purpose string that was passed to the
    authorization boundary. Production wiring must derive it from a governed
    use case, not accept an arbitrary browser/client value as the authority.
    """

    def __init__(
        self,
        store: RecordStore,
        actor_mapper: ActorReferenceMapper,
        *,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        if not callable(getattr(store, "append", None)) or not callable(getattr(store, "get_latest", None)):
            raise ValueError("a record-store provider is required")
        if not callable(getattr(actor_mapper, "map_actor", None)):
            raise ValueError("an authority-owned actor-reference mapper is required")
        self._store = store
        self._actor_mapper = actor_mapper
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def append(
        self,
        context: AuthorizedTenantContext,
        record_type: RecordType,
        record_id: str,
        payload: Mapping[str, Any],
        *,
        purpose: str,
        revision: int = 1,
        previous_digest: str | None = None,
    ) -> StoredRecordMetadata:
        resource = record_resource(record_type, record_id)
        self._check_scope(context, APPEND_RECORD_ACTION, resource, purpose)
        # Validate before invoking the actor mapper or store. The store repeats
        # these checks at its own boundary as defense in depth.
        detached_payload = json.loads(canonical_payload_bytes(payload, record_id=record_id).decode("utf-8"))
        tenant_context = self._tenant_context(context)
        # Payload validation and the injected mapper may take time. Recheck
        # freshness immediately before crossing into the storage provider.
        self._check_scope(context, APPEND_RECORD_ACTION, resource, purpose)
        return self._store.append(
            tenant_context,
            record_type,
            record_id,
            detached_payload,
            revision=revision,
            previous_digest=previous_digest,
        )

    def get_latest(
        self,
        context: AuthorizedTenantContext,
        record_type: RecordType,
        record_id: str,
        *,
        purpose: str,
    ) -> StoredRecord | None:
        resource = record_resource(record_type, record_id)
        self._check_scope(context, READ_LATEST_RECORD_ACTION, resource, purpose)
        tenant_context = self._tenant_context(context)
        self._check_scope(context, READ_LATEST_RECORD_ACTION, resource, purpose)
        return self._store.get_latest(tenant_context, record_type, record_id)

    def _check_scope(
        self,
        context: AuthorizedTenantContext,
        action: str,
        resource: str,
        purpose: str,
    ) -> None:
        if not isinstance(context, AuthorizedTenantContext):
            raise StorageAuthorizationDenied("authorized tenant context is required")
        if not isinstance(purpose, str) or not purpose.strip() or purpose != purpose.strip():
            raise StorageAuthorizationDenied("request authorization does not cover this storage operation")
        now = self._now()
        principal = context.principal
        if (
            not isinstance(principal, VerifiedPrincipal)
            or context.authorized_at > now
            or context.valid_until <= now
            or principal.authenticated_at > now
            or principal.expires_at <= now
            or context.action != action
            or context.resource != resource
            or context.purpose != purpose
        ):
            raise StorageAuthorizationDenied("request authorization does not cover this storage operation")

    def _tenant_context(self, context: AuthorizedTenantContext) -> TenantContext:
        try:
            actor = self._actor_mapper.map_actor(context.principal)
        except Exception:
            raise ActorReferenceUnavailable("storage actor mapping is unavailable") from None
        if not isinstance(actor, StorageActorReference):
            raise ActorReferenceUnavailable("storage actor mapper returned an invalid reference")
        try:
            return TenantContext(context.tenant_id, actor.value)
        except (TypeError, ValueError):
            raise ActorReferenceUnavailable("storage actor mapper returned an invalid reference") from None

    def _now(self) -> datetime:
        try:
            now = self._clock()
        except Exception:
            raise StorageAuthorizationDenied("request authorization does not cover this storage operation") from None
        if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
            raise StorageAuthorizationDenied("request authorization does not cover this storage operation")
        return now
