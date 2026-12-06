from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from ucies.authorized_storage import (
    APPEND_RECORD_ACTION,
    READ_LATEST_RECORD_ACTION,
    ActorReferenceUnavailable,
    AuthorizedRecordStore,
    StorageActorReference,
    StorageAuthorizationDenied,
    record_resource,
)
from ucies.identity import (
    AuthorizationDecision,
    IdentityClass,
    TenantAuthorizationBoundary,
    VerifiedPrincipal,
)
from ucies.storage import StoredRecord, StoredRecordMetadata, TenantContext


NOW = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
TENANT_ID = uuid4()
RECORD_ID = "AIT-123e4567-e89b-42d3-a456-426614174000"
PURPOSE = "bounded-authorized-storage-test"


class Authenticator:
    def __init__(self, principal):
        self.principal = principal

    def authenticate(self, _credential):
        return self.principal


class Authorizer:
    def authorize(self, principal, *, tenant_id, action, resource, purpose):
        return AuthorizationDecision(
            allowed=True,
            issuer=principal.issuer,
            subject=principal.subject,
            tenant_id=tenant_id,
            action=action,
            resource=resource,
            purpose=purpose,
            policy_version="test-policy-v1",
            decision_id="test-decision-1",
            evaluated_at=NOW - timedelta(seconds=1),
            valid_until=NOW + timedelta(minutes=2),
        )


class Mapper:
    DEFAULT = object()

    def __init__(self, result=DEFAULT, error=None, during_map=None):
        self.result = StorageActorReference("opaque-test-actor") if result is self.DEFAULT else result
        self.error = error
        self.during_map = during_map
        self.calls = []

    def map_actor(self, principal):
        self.calls.append(principal)
        if self.during_map is not None:
            self.during_map()
        if self.error is not None:
            raise self.error
        return self.result


class Store:
    def __init__(self):
        self.append_calls = []
        self.read_calls = []
        self.read_result = None

    def append(self, context, record_type, record_id, payload, *, revision=1, previous_digest=None):
        self.append_calls.append((context, record_type, record_id, payload, revision, previous_digest))
        return StoredRecordMetadata(
            record_type, record_id, revision, previous_digest, "a" * 64, NOW,
        )

    def get_latest(self, context, record_type, record_id):
        self.read_calls.append((context, record_type, record_id))
        return self.read_result


def principal():
    return VerifiedPrincipal(
        issuer="issuer:test",
        subject="subject:test-user",
        identity_class=IdentityClass.HUMAN,
        authenticated_at=NOW - timedelta(minutes=1),
        expires_at=NOW + timedelta(minutes=10),
    )


def context_for(action, resource=None, *, purpose=PURPOSE):
    identity = principal()
    boundary = TenantAuthorizationBoundary(
        Authenticator(identity), Authorizer(), clock=lambda: NOW,
    )
    return boundary.authorize(
        "opaque-test-credential",
        TENANT_ID,
        action=action,
        resource=resource or record_resource("acquired_item", RECORD_ID),
        purpose=purpose,
    )


def test_append_uses_authorized_tenant_and_injected_actor_reference():
    store = Store()
    mapper = Mapper()
    service = AuthorizedRecordStore(store, mapper, clock=lambda: NOW)
    context = context_for(APPEND_RECORD_ACTION)
    payload = {"id": RECORD_ID, "nested": {"value": "test"}}

    result = service.append(
        context, "acquired_item", RECORD_ID, payload, purpose=PURPOSE,
        revision=1, previous_digest=None,
    )

    assert isinstance(result, StoredRecordMetadata)
    tenant_context, record_type, record_id, passed_payload, revision, previous = store.append_calls[0]
    assert tenant_context == TenantContext(TENANT_ID, "opaque-test-actor")
    assert (record_type, record_id, passed_payload, revision, previous) == (
        "acquired_item", RECORD_ID, {"id": RECORD_ID, "nested": {"value": "test"}}, 1, None,
    )
    payload["nested"]["value"] = "mutated after call"
    assert store.append_calls[0][3]["nested"]["value"] == "test"
    assert mapper.calls == [context.principal]


def test_read_latest_uses_read_scope_and_authorized_tenant():
    store = Store()
    metadata = StoredRecordMetadata("acquired_item", RECORD_ID, 1, None, "a" * 64, NOW)
    store.read_result = StoredRecord(metadata=metadata, payload={"id": RECORD_ID})
    mapper = Mapper()
    service = AuthorizedRecordStore(store, mapper, clock=lambda: NOW)
    context = context_for(READ_LATEST_RECORD_ACTION)

    result = service.get_latest(context, "acquired_item", RECORD_ID, purpose=PURPOSE)

    assert result is store.read_result
    assert store.read_calls == [(TenantContext(TENANT_ID, "opaque-test-actor"), "acquired_item", RECORD_ID)]


@pytest.mark.parametrize(
    ("action", "resource", "context_purpose", "call_purpose"),
    [
        ("ucies.record.delete", None, PURPOSE, PURPOSE),
        (APPEND_RECORD_ACTION, "ucies.record:acquired_item:AIT-other", PURPOSE, PURPOSE),
        (APPEND_RECORD_ACTION, None, "another-purpose", PURPOSE),
        (APPEND_RECORD_ACTION, None, PURPOSE, "another-purpose"),
    ],
)
def test_scope_mismatch_stops_before_mapping_or_storage(action, resource, context_purpose, call_purpose):
    store = Store()
    mapper = Mapper()
    service = AuthorizedRecordStore(store, mapper, clock=lambda: NOW)
    context = context_for(action, resource, purpose=context_purpose)

    with pytest.raises(StorageAuthorizationDenied):
        service.append(context, "acquired_item", RECORD_ID, {"id": RECORD_ID}, purpose=call_purpose)

    assert mapper.calls == []
    assert store.append_calls == []


def test_expired_context_stops_before_mapping_or_storage():
    store = Store()
    mapper = Mapper()
    service = AuthorizedRecordStore(store, mapper, clock=lambda: NOW + timedelta(minutes=3))
    context = context_for(APPEND_RECORD_ACTION)

    with pytest.raises(StorageAuthorizationDenied):
        service.append(context, "acquired_item", RECORD_ID, {"id": RECORD_ID}, purpose=PURPOSE)

    assert mapper.calls == []
    assert store.append_calls == []


@pytest.mark.parametrize("action", [APPEND_RECORD_ACTION, READ_LATEST_RECORD_ACTION])
def test_context_expiring_during_actor_mapping_stops_before_storage(action):
    now = {"value": NOW}
    store = Store()
    mapper = Mapper(during_map=lambda: now.__setitem__("value", NOW + timedelta(minutes=3)))
    service = AuthorizedRecordStore(store, mapper, clock=lambda: now["value"])
    context = context_for(action)

    with pytest.raises(StorageAuthorizationDenied):
        if action == APPEND_RECORD_ACTION:
            service.append(context, "acquired_item", RECORD_ID, {"id": RECORD_ID}, purpose=PURPOSE)
        else:
            service.get_latest(context, "acquired_item", RECORD_ID, purpose=PURPOSE)

    assert mapper.calls == [context.principal]
    assert store.append_calls == []
    assert store.read_calls == []


def test_non_boundary_context_is_rejected_before_storage():
    store = Store()
    mapper = Mapper()
    service = AuthorizedRecordStore(store, mapper, clock=lambda: NOW)

    with pytest.raises(StorageAuthorizationDenied):
        service.append(None, "acquired_item", RECORD_ID, {"id": RECORD_ID}, purpose=PURPOSE)

    assert mapper.calls == []
    assert store.append_calls == []


@pytest.mark.parametrize("mapper", [
    Mapper(error=RuntimeError("provider detail must not escape")),
    Mapper(result="invented-actor-id"),
    Mapper(result=None),
])
def test_actor_mapping_failure_is_redacted_and_stops_before_storage(mapper):
    store = Store()
    service = AuthorizedRecordStore(store, mapper, clock=lambda: NOW)
    context = context_for(APPEND_RECORD_ACTION)

    with pytest.raises(ActorReferenceUnavailable) as error:
        service.append(context, "acquired_item", RECORD_ID, {"id": RECORD_ID}, purpose=PURPOSE)

    assert "provider detail" not in str(error.value)
    assert store.append_calls == []


def test_invalid_record_or_payload_stops_before_mapping_and_storage():
    store = Store()
    mapper = Mapper()
    service = AuthorizedRecordStore(store, mapper, clock=lambda: NOW)
    context = context_for(APPEND_RECORD_ACTION)

    with pytest.raises(ValueError, match="UUIDv4"):
        service.append(
            context, "acquired_item", "AIT-invalid", {"id": "AIT-invalid"}, purpose=PURPOSE,
        )
    with pytest.raises(ValueError, match="payload id"):
        service.append(
            context, "acquired_item", RECORD_ID, {"id": "AIT-other"}, purpose=PURPOSE,
        )

    assert mapper.calls == []
    assert store.append_calls == []


def test_record_resource_uses_validated_runtime_record_identity():
    assert record_resource("acquired_item", RECORD_ID) == f"ucies.record:acquired_item:{RECORD_ID}"
    with pytest.raises(ValueError, match="namespace"):
        record_resource("acquired_item", "EV-123e4567-e89b-42d3-a456-426614174000")
