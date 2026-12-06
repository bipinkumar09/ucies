from dataclasses import replace
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from ucies.identity import (
    AuthenticationDenied,
    AuthorizationDecision,
    AuthorizationDenied,
    AuthorizationRejected,
    AuthorizationUnavailable,
    AuthorizedTenantContext,
    AuthenticationRejected,
    IdentityClass,
    TenantAuthorizationBoundary,
    VerifiedPrincipal,
)


NOW = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
TENANT_ID = uuid4()


def principal(**overrides):
    fields = {
        "issuer": "issuer:configured-test",
        "subject": "subject:test-user",
        "identity_class": IdentityClass.HUMAN,
        "authenticated_at": NOW - timedelta(minutes=1),
        "expires_at": NOW + timedelta(minutes=10),
    }
    fields.update(overrides)
    return VerifiedPrincipal(**fields)


def decision(identity, **overrides):
    fields = {
        "allowed": True,
        "issuer": identity.issuer,
        "subject": identity.subject,
        "tenant_id": TENANT_ID,
        "action": "chart.read",
        "resource": "chart:owned",
        "purpose": "show requested chart",
        "policy_version": "policy:test-v1",
        "decision_id": "decision:test-001",
        "evaluated_at": NOW - timedelta(seconds=1),
        "valid_until": NOW + timedelta(minutes=2),
    }
    fields.update(overrides)
    return AuthorizationDecision(**fields)


class Authenticator:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.credentials = []

    def authenticate(self, credential):
        self.credentials.append(credential)
        if self.error is not None:
            raise self.error
        return self.result


class Authorizer:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.calls = []

    def authorize(self, identity, **scope):
        self.calls.append((identity, scope))
        if self.error is not None:
            raise self.error
        return self.result


def make_boundary(identity=None, auth_error=None, authorization=None, authz_error=None, clock=None):
    auth = Authenticator(identity, auth_error)
    authorizer = Authorizer(authorization, authz_error)
    boundary = TenantAuthorizationBoundary(auth, authorizer, clock=clock or (lambda: NOW))
    return boundary, auth, authorizer


def request(boundary, *, credential="opaque-test-credential", tenant_id=TENANT_ID, **overrides):
    fields = {
        "action": "chart.read",
        "resource": "chart:owned",
        "purpose": "show requested chart",
    }
    fields.update(overrides)
    return boundary.authorize(credential, tenant_id, **fields)


def test_authorized_context_requires_authenticated_identity_and_exact_scoped_decision():
    identity = principal()
    auth = Authenticator(identity)
    authorizer = Authorizer(decision(identity))
    boundary = TenantAuthorizationBoundary(auth, authorizer, clock=lambda: NOW)

    context = request(boundary)

    assert isinstance(context, AuthorizedTenantContext)
    assert context.principal == identity
    assert context.tenant_id == TENANT_ID
    assert (context.action, context.resource, context.purpose) == (
        "chart.read", "chart:owned", "show requested chart"
    )
    assert context.policy_version == "policy:test-v1"
    assert context.decision_id == "decision:test-001"
    assert context.valid_until == NOW + timedelta(minutes=2)
    assert not hasattr(context, "credential")
    assert "opaque-test-credential" not in repr(context)
    assert authorizer.calls == [(
        identity,
        {
            "tenant_id": TENANT_ID,
            "action": "chart.read",
            "resource": "chart:owned",
            "purpose": "show requested chart",
        },
    )]


@pytest.mark.parametrize(
    ("credential", "tenant_id", "overrides"),
    [
        ("", TENANT_ID, {}),
        (" token ", TENANT_ID, {}),
        ("token", None, {}),
        ("token", uuid4(), {"action": " "}),
        ("token", uuid4(), {"resource": ""}),
        ("token", uuid4(), {"purpose": "\n"}),
    ],
)
def test_malformed_request_fails_before_provider_calls(credential, tenant_id, overrides):
    boundary, auth, authorizer = make_boundary(principal(), authorization=decision(principal()))

    with pytest.raises(AuthorizationDenied, match="request authentication or authorization failed"):
        request(boundary, credential=credential, tenant_id=tenant_id, **overrides)

    assert auth.credentials == []
    assert authorizer.calls == []


def test_missing_credential_and_zero_tenant_fail_closed():
    boundary, auth, authorizer = make_boundary(principal(), authorization=decision(principal()))

    with pytest.raises(AuthorizationDenied):
        request(boundary, tenant_id=type(TENANT_ID)(int=0))

    assert auth.credentials == []
    assert authorizer.calls == []


def test_invalid_or_revoked_credential_is_denied_without_leaking_provider_detail():
    boundary, _, authorizer = make_boundary(auth_error=AuthenticationRejected("token secret detail"))

    with pytest.raises(AuthenticationDenied) as error:
        request(boundary)

    assert "token secret detail" not in str(error.value)
    assert authorizer.calls == []


def test_unexpected_authentication_provider_failure_is_unavailable_and_fail_closed():
    boundary, _, authorizer = make_boundary(auth_error=RuntimeError("credential backend secret"))

    with pytest.raises(AuthorizationUnavailable) as error:
        request(boundary)

    assert "credential backend secret" not in str(error.value)
    assert authorizer.calls == []


@pytest.mark.parametrize(
    "identity",
    [
        None,
        object(),
        principal(expires_at=NOW),
        principal(authenticated_at=NOW + timedelta(seconds=1)),
    ],
)
def test_invalid_or_expired_principal_result_is_denied(identity):
    boundary, _, authorizer = make_boundary(identity, authorization=None)

    with pytest.raises((AuthorizationDenied, AuthorizationUnavailable)):
        request(boundary)

    assert authorizer.calls == []


def test_denied_membership_or_scope_never_returns_a_context():
    identity = principal()
    boundary, _, _ = make_boundary(identity, authorization=decision(identity, allowed=False))

    with pytest.raises(AuthorizationDenied):
        request(boundary)


@pytest.mark.parametrize(
    "mismatch",
    [
        {"issuer": "issuer:other"},
        {"subject": "subject:other"},
        {"tenant_id": uuid4()},
        {"action": "chart.delete"},
        {"resource": "chart:other"},
        {"purpose": "different purpose"},
        {"evaluated_at": NOW + timedelta(seconds=1)},
        {"valid_until": NOW},
    ],
)
def test_stale_or_mismatched_authorization_decision_is_denied(mismatch):
    identity = principal()
    boundary, _, _ = make_boundary(identity, authorization=decision(identity, **mismatch))

    with pytest.raises(AuthorizationDenied):
        request(boundary)


def test_membership_denial_and_authorizer_outage_fail_closed():
    identity = principal()
    denied, _, _ = make_boundary(identity, authz_error=AuthorizationRejected("not a member"))
    unavailable, _, _ = make_boundary(identity, authz_error=RuntimeError("membership store unavailable"))

    with pytest.raises(AuthorizationDenied):
        request(denied)
    with pytest.raises(AuthorizationUnavailable):
        request(unavailable)


def test_invalid_authorizer_return_and_invalid_clock_fail_closed():
    identity = principal()
    invalid_decision, _, _ = make_boundary(identity, authorization=True)
    invalid_clock, _, _ = make_boundary(
        identity,
        authorization=decision(identity),
        clock=lambda: datetime(2026, 12, 6),
    )

    with pytest.raises(AuthorizationUnavailable):
        request(invalid_decision)
    with pytest.raises(AuthorizationUnavailable):
        request(invalid_clock)


def test_clock_provider_failure_does_not_escape_the_boundary():
    def broken_clock():
        raise RuntimeError("clock backend details")

    boundary, auth, authorizer = make_boundary(principal(), authorization=decision(principal()), clock=broken_clock)

    with pytest.raises(AuthorizationUnavailable) as error:
        request(boundary)

    assert "clock backend details" not in str(error.value)
    assert auth.credentials == ["opaque-test-credential"]
    assert authorizer.calls == []


def test_expiry_is_rechecked_after_provider_calls_before_context_is_issued():
    identity = principal(expires_at=NOW + timedelta(seconds=2))
    auth = Authenticator(identity)
    authorizer = Authorizer(decision(identity, valid_until=NOW + timedelta(minutes=1)))
    times = iter((NOW, NOW + timedelta(seconds=3)))
    boundary = TenantAuthorizationBoundary(auth, authorizer, clock=lambda: next(times))

    with pytest.raises(AuthorizationDenied):
        request(boundary)

    assert len(authorizer.calls) == 1


def test_expired_authorization_decision_is_not_issued_after_slow_authorizer():
    identity = principal()
    auth = Authenticator(identity)
    authorizer = Authorizer(decision(identity, valid_until=NOW + timedelta(seconds=2)))
    times = iter((NOW, NOW + timedelta(seconds=3)))
    boundary = TenantAuthorizationBoundary(auth, authorizer, clock=lambda: next(times))

    with pytest.raises(AuthorizationDenied):
        request(boundary)

    assert len(authorizer.calls) == 1


def test_authorized_context_cannot_be_constructed_without_boundary_seal():
    identity = principal()

    with pytest.raises(ValueError, match="issued by the authorization boundary"):
        AuthorizedTenantContext(
            principal=identity,
            tenant_id=TENANT_ID,
            action="chart.read",
            resource="chart:owned",
            purpose="show requested chart",
            policy_version="policy:test-v1",
            decision_id="decision:test-001",
            authorized_at=NOW,
            valid_until=NOW + timedelta(seconds=5),
            _seal=object(),
        )


def test_registered_identity_classes_are_separate():
    assert {kind.value for kind in IdentityClass} == {"human", "organization", "service", "ai_agent"}


def test_principal_and_decision_models_reject_malformed_claims():
    with pytest.raises(ValueError, match="identity_class"):
        principal(identity_class="human")
    with pytest.raises(ValueError, match="after authenticated_at"):
        principal(expires_at=NOW - timedelta(minutes=2))
    with pytest.raises(ValueError, match="allowed"):
        decision(principal(), allowed=1)
    with pytest.raises(ValueError, match="after evaluated_at"):
        decision(principal(), valid_until=NOW - timedelta(minutes=1))


def test_authorization_errors_do_not_expose_credentials_or_provider_details():
    boundary, _, _ = make_boundary(auth_error=RuntimeError("provider said secret-token-value"))

    with pytest.raises(AuthorizationUnavailable) as error:
        request(boundary, credential="private-bearer-secret")

    assert "private-bearer-secret" not in str(error.value)
    assert "secret-token-value" not in str(error.value)
