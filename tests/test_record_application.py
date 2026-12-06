from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from ucies.authorized_storage import (
    APPEND_RECORD_ACTION,
    READ_LATEST_RECORD_ACTION,
    AuthorizedRecordStore,
    StorageActorReference,
)
from ucies.identity import (
    AuthorizationDecision,
    AuthorizationRejected,
    AuthorizationDenied,
    AuthorizationUnavailable,
    IdentityClass,
    TenantAuthorizationBoundary,
    VerifiedPrincipal,
)
from ucies.record_application import AuthenticatedRecordApplication
from ucies.storage import StoredRecord, StoredRecordMetadata, TenantContext


NOW = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
TENANT_ID = uuid4()
RECORD_ID = "AIT-123e4567-e89b-42d3-a456-426614174000"
PURPOSE = "bounded-record-application-test"
CREDENTIAL = "opaque-test-credential"


class Authenticator:
    def __init__(self, principal=None, error=None):
        self.principal = principal or VerifiedPrincipal(
            issuer="issuer:test",
            subject="subject:test-user",
            identity_class=IdentityClass.HUMAN,
            authenticated_at=NOW - timedelta(minutes=1),
            expires_at=NOW + timedelta(minutes=10),
        )
        self.error = error
        self.calls = []

    def authenticate(self, credential):
        self.calls.append(credential)
        if self.error is not None:
            raise self.error
        return self.principal


class Authorizer:
    def __init__(self, *, allowed=True, error=None):
        self.allowed = allowed
        self.error = error
        self.calls = []

    def authorize(self, principal, *, tenant_id, action, resource, purpose):
        self.calls.append((principal, tenant_id, action, resource, purpose))
        if self.error is not None:
            raise self.error
        return AuthorizationDecision(
            allowed=self.allowed,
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


class ActorMapper:
    def map_actor(self, _principal):
        return StorageActorReference("opaque-test-actor")


class Store:
    def __init__(self):
        self.append_calls = []
        self.read_calls = []
        self.read_result = None

    def append(self, context, record_type, record_id, payload, *, revision=1, previous_digest=None):
        self.append_calls.append((context, record_type, record_id, payload, revision, previous_digest))
        return StoredRecordMetadata(record_type, record_id, revision, previous_digest, "a" * 64, NOW)

    def get_latest(self, context, record_type, record_id):
        self.read_calls.append((context, record_type, record_id))
        return self.read_result


def build_application(*, allowed=True, auth_error=None, authz_error=None):
    authenticator = Authenticator(error=auth_error)
    authorizer = Authorizer(allowed=allowed, error=authz_error)
    boundary = TenantAuthorizationBoundary(authenticator, authorizer, clock=lambda: NOW)
    store = Store()
    records = AuthorizedRecordStore(store, ActorMapper(), clock=lambda: NOW)
    return AuthenticatedRecordApplication(boundary, records), authenticator, authorizer, store


def test_append_authorizes_exact_operation_before_storage():
    app, authenticator, authorizer, store = build_application()
    payload = {"id": RECORD_ID, "value": "example"}

    result = app.append(CREDENTIAL, TENANT_ID, "acquired_item", RECORD_ID, payload, purpose=PURPOSE)

    assert isinstance(result, StoredRecordMetadata)
    principal, tenant_id, action, resource, purpose = authorizer.calls[0]
    assert authenticator.calls == [CREDENTIAL]
    assert principal.subject == "subject:test-user"
    assert (tenant_id, action, resource, purpose) == (
        TENANT_ID,
        APPEND_RECORD_ACTION,
        f"ucies.record:acquired_item:{RECORD_ID}",
        PURPOSE,
    )
    assert store.append_calls[0][0] == TenantContext(TENANT_ID, "opaque-test-actor")
    assert store.read_calls == []


def test_read_latest_authorizes_exact_read_scope_before_storage():
    app, _authenticator, authorizer, store = build_application()
    store.read_result = StoredRecord(
        StoredRecordMetadata("acquired_item", RECORD_ID, 1, None, "a" * 64, NOW),
        {"id": RECORD_ID},
    )

    result = app.get_latest(CREDENTIAL, TENANT_ID, "acquired_item", RECORD_ID, purpose=PURPOSE)

    assert result is store.read_result
    assert authorizer.calls[0][1:] == (
        TENANT_ID,
        READ_LATEST_RECORD_ACTION,
        f"ucies.record:acquired_item:{RECORD_ID}",
        PURPOSE,
    )
    assert store.read_calls == [(TenantContext(TENANT_ID, "opaque-test-actor"), "acquired_item", RECORD_ID)]
    assert store.append_calls == []


def test_denied_membership_never_reaches_storage():
    app, _authenticator, _authorizer, store = build_application(allowed=False)

    with pytest.raises(AuthorizationDenied):
        app.get_latest(CREDENTIAL, TENANT_ID, "acquired_item", RECORD_ID, purpose=PURPOSE)

    assert store.append_calls == []
    assert store.read_calls == []


@pytest.mark.parametrize("error", [RuntimeError("provider secret detail"), AuthorizationRejected()])
def test_authorization_provider_errors_fail_closed_without_detail(error):
    app, _authenticator, _authorizer, store = build_application(authz_error=error)

    with pytest.raises((AuthorizationDenied, RuntimeError)) as raised:
        app.append(CREDENTIAL, TENANT_ID, "acquired_item", RECORD_ID, {"id": RECORD_ID}, purpose=PURPOSE)

    assert "provider secret detail" not in str(raised.value)
    assert store.append_calls == []
    assert store.read_calls == []


def test_malformed_record_id_is_rejected_before_authentication():
    app, authenticator, authorizer, store = build_application()

    with pytest.raises(ValueError, match="UUIDv4"):
        app.append(CREDENTIAL, TENANT_ID, "acquired_item", "AIT-invalid", {"id": "AIT-invalid"}, purpose=PURPOSE)

    assert authenticator.calls == []
    assert authorizer.calls == []
    assert store.append_calls == []
    assert store.read_calls == []


def test_authentication_provider_error_never_reaches_storage():
    app, _authenticator, _authorizer, store = build_application(auth_error=RuntimeError("token verifier detail"))

    with pytest.raises(AuthorizationUnavailable) as raised:
        app.get_latest(CREDENTIAL, TENANT_ID, "acquired_item", RECORD_ID, purpose=PURPOSE)

    assert "token verifier detail" not in str(raised.value)
    assert store.append_calls == []
    assert store.read_calls == []
