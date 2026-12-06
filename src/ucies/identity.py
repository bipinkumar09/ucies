"""Provider-neutral identity and tenant-authorization boundary contracts.

No identity provider, credential verifier, membership database, session store,
or organizational trust root is implemented here. A deployment must inject
those authorities before this boundary can represent a real authentication
decision. The returned context is an in-process result, not a signed credential
or proof that the injected provider is trustworthy.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from typing import Callable, Protocol
from uuid import UUID


class IdentityClass(StrEnum):
    HUMAN = "human"
    ORGANIZATION = "organization"
    SERVICE = "service"
    AI_AGENT = "ai_agent"


class IdentityBoundaryError(RuntimeError):
    """Base class for identity-boundary outcomes."""


class AuthorizationDenied(IdentityBoundaryError):
    """The request did not establish an authenticated, authorized scope."""


class AuthenticationDenied(AuthorizationDenied):
    """Credentials are missing, malformed, rejected, or expired.

    The exception category is available to transport adapters while the
    message remains generic so provider details and account state stay hidden.
    """


class AuthorizationUnavailable(IdentityBoundaryError):
    """A trusted authentication or authorization provider failed closed."""


class AuthenticationRejected(Exception):
    """Provider signal for absent, invalid, revoked, or expired credentials."""


class AuthorizationRejected(Exception):
    """Provider signal that tenant membership or requested scope is denied."""


def _required_text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"{name} must be non-empty text without surrounding whitespace")
    return value


def _aware_datetime(value: object, name: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} must be a timezone-aware datetime")
    return value


def _tenant_uuid(value: object) -> UUID:
    if not isinstance(value, UUID) or value.int == 0:
        raise ValueError("tenant_id must be a non-zero UUID")
    return value


@dataclass(frozen=True, slots=True)
class VerifiedPrincipal:
    """Identity claims returned by an injected authenticator.

    Constructing this value directly does not verify a credential. Only a
    separately reviewed provider adapter can make the claims trustworthy.
    """

    issuer: str
    subject: str
    identity_class: IdentityClass
    authenticated_at: datetime
    expires_at: datetime

    def __post_init__(self) -> None:
        _required_text(self.issuer, "issuer")
        _required_text(self.subject, "subject")
        if not isinstance(self.identity_class, IdentityClass):
            raise ValueError("identity_class must be a registered IdentityClass")
        authenticated_at = _aware_datetime(self.authenticated_at, "authenticated_at")
        expires_at = _aware_datetime(self.expires_at, "expires_at")
        if expires_at <= authenticated_at:
            raise ValueError("expires_at must be after authenticated_at")


class PrincipalAuthenticator(Protocol):
    """Trusted adapter that validates credentials and returns verified claims."""

    def authenticate(self, credential: str) -> VerifiedPrincipal:
        """Reject invalid/revoked credentials; never return unverified claims."""


@dataclass(frozen=True, slots=True)
class AuthorizationDecision:
    """A provider's scoped membership/permission decision for one request."""

    allowed: bool
    issuer: str
    subject: str
    tenant_id: UUID
    action: str
    resource: str
    purpose: str
    policy_version: str
    decision_id: str
    evaluated_at: datetime
    valid_until: datetime

    def __post_init__(self) -> None:
        if type(self.allowed) is not bool:
            raise ValueError("allowed must be a boolean")
        for name in ("issuer", "subject", "action", "resource", "purpose", "policy_version", "decision_id"):
            _required_text(getattr(self, name), name)
        _tenant_uuid(self.tenant_id)
        evaluated_at = _aware_datetime(self.evaluated_at, "evaluated_at")
        valid_until = _aware_datetime(self.valid_until, "valid_until")
        if valid_until <= evaluated_at:
            raise ValueError("valid_until must be after evaluated_at")


class TenantAuthorizer(Protocol):
    """Trusted adapter that verifies membership and requested scope."""

    def authorize(
        self,
        principal: VerifiedPrincipal,
        *,
        tenant_id: UUID,
        action: str,
        resource: str,
        purpose: str,
    ) -> AuthorizationDecision:
        """Return a decision bound to every supplied principal/request field."""


_CONTEXT_SEAL = object()


@dataclass(frozen=True, slots=True)
class AuthorizedTenantContext:
    """Ephemeral, scope-bound result created by :class:`TenantAuthorizationBoundary`.

    This value contains no bearer credential and is not safe to serialize as
    authentication evidence. Python module boundaries are not a sandbox; the
    real authority remains the injected, verified provider and application
    wiring.
    """

    principal: VerifiedPrincipal
    tenant_id: UUID
    action: str
    resource: str
    purpose: str
    policy_version: str
    decision_id: str
    authorized_at: datetime
    valid_until: datetime
    _seal: object = field(repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _CONTEXT_SEAL:
            raise ValueError("authorized context must be issued by the authorization boundary")
        _tenant_uuid(self.tenant_id)
        for name in ("action", "resource", "purpose", "policy_version", "decision_id"):
            _required_text(getattr(self, name), name)
        authorized_at = _aware_datetime(self.authorized_at, "authorized_at")
        valid_until = _aware_datetime(self.valid_until, "valid_until")
        if valid_until <= authorized_at:
            raise ValueError("valid_until must be after authorized_at")


class TenantAuthorizationBoundary:
    """Authenticate, check tenant membership and scope, then fail closed.

    Provider exceptions are reduced to stable boundary errors; raw credentials
    and provider error strings are never included in raised messages.
    """

    def __init__(
        self,
        authenticator: PrincipalAuthenticator,
        authorizer: TenantAuthorizer,
        *,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        if not callable(getattr(authenticator, "authenticate", None)):
            raise ValueError("an authenticator provider is required")
        if not callable(getattr(authorizer, "authorize", None)):
            raise ValueError("a tenant authorizer provider is required")
        self._authenticator = authenticator
        self._authorizer = authorizer
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def authorize(
        self,
        credential: str,
        tenant_id: UUID,
        *,
        action: str,
        resource: str,
        purpose: str,
    ) -> AuthorizedTenantContext:
        if not isinstance(credential, str) or not credential.strip() or credential != credential.strip():
            raise AuthenticationDenied("request authentication or authorization failed")
        try:
            tenant_id = _tenant_uuid(tenant_id)
            action = _required_text(action, "action")
            resource = _required_text(resource, "resource")
            purpose = _required_text(purpose, "purpose")
        except (TypeError, ValueError) as exc:
            raise AuthorizationDenied("request authentication or authorization failed") from None

        try:
            principal = self._authenticator.authenticate(credential)
        except AuthenticationRejected:
            raise AuthenticationDenied("request authentication or authorization failed") from None
        except Exception:
            raise AuthorizationUnavailable("identity provider is unavailable") from None
        if not isinstance(principal, VerifiedPrincipal):
            raise AuthorizationUnavailable("identity provider returned an invalid principal result")
        now = self._now()
        if principal.authenticated_at > now or principal.expires_at <= now:
            raise AuthenticationDenied("request authentication or authorization failed")

        try:
            decision = self._authorizer.authorize(
                principal,
                tenant_id=tenant_id,
                action=action,
                resource=resource,
                purpose=purpose,
            )
        except AuthorizationRejected:
            raise AuthorizationDenied("request authentication or authorization failed") from None
        except Exception:
            raise AuthorizationUnavailable("tenant authorization provider is unavailable") from None
        if not isinstance(decision, AuthorizationDecision):
            raise AuthorizationUnavailable("tenant authorization provider returned an invalid decision")
        now = self._now()
        if not decision.allowed:
            raise AuthorizationDenied("request authentication or authorization failed")
        if (
            principal.authenticated_at > now
            or principal.expires_at <= now
            or decision.evaluated_at > now
            or decision.issuer != principal.issuer
            or decision.subject != principal.subject
            or decision.tenant_id != tenant_id
            or decision.action != action
            or decision.resource != resource
            or decision.purpose != purpose
            or decision.valid_until <= now
        ):
            if principal.authenticated_at > now or principal.expires_at <= now:
                raise AuthenticationDenied("request authentication or authorization failed")
            raise AuthorizationDenied("request authentication or authorization failed")

        return AuthorizedTenantContext(
            principal=principal,
            tenant_id=tenant_id,
            action=action,
            resource=resource,
            purpose=purpose,
            policy_version=decision.policy_version,
            decision_id=decision.decision_id,
            authorized_at=now,
            valid_until=min(principal.expires_at, decision.valid_until),
            _seal=_CONTEXT_SEAL,
        )

    def _now(self) -> datetime:
        try:
            now = self._clock()
        except Exception:
            raise AuthorizationUnavailable("authorization clock is unavailable") from None
        if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
            raise AuthorizationUnavailable("authorization clock returned an invalid timestamp")
        return now
