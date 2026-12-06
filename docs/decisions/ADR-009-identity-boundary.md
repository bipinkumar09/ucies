# ADR-009 — Provider-neutral identity and tenant-authorization boundary

**Status:** Proposed implementation slice; not approved for production use.
**Scope:** P14-06A interface and fail-closed boundary only.
**Requirement:** `P14-06-REQ-001`, a bounded slice of `REQ-UCIES-001`.
**Source baseline:** `docs/architecture/identity-and-authority.md` and `docs/architecture/production-product-architecture.md`.

## Context

The production requirements state that every tenant-owned API operation must be authorized against a verified principal and tenant membership. The user-approved identity classes are named human, organizational, service, and AI-agent identities; no actual identity or owner assignment is provided. The repository does not identify an approved identity provider, tenant membership authority, trust root, credential/session policy, or formal provider agreement. UCOS canonical identity and authority rules also remain to be reconciled.

This slice defines an adapter boundary that can be connected after those decisions. It does not authenticate credentials by itself and cannot turn a caller-supplied tenant identifier into authority.

## Decision

1. Represent the four identity classes explicitly and carry opaque issuer and subject references from an injected authentication provider.
2. Require a provider to authenticate the supplied credential before returning `VerifiedPrincipal`. The value object validates shape and time bounds only; constructing it directly does not verify a credential.
3. Require a tenant authorizer to return a decision explicitly bound to the principal, tenant, action, resource, purpose, policy version, decision ID, and validity window.
4. Return an ephemeral authorized context only if the principal is current, the authorization decision is affirmative and unexpired, and every decision field matches the request.
5. Deny malformed, missing, expired, cross-tenant, mismatched, or negative decisions. Return a generic unavailable outcome when an injected provider fails; do not expose credentials or provider error text.
6. Keep credentials out of result objects and persistence. The context is a process-local application result, not a signed token or portable proof.
7. Use controlled doubles to verify boundary behavior. These tests establish behavior of the boundary and doubles only, not provider correctness or production identity assurance.

## Security and operational boundaries

- A requested tenant identifier is only a lookup input. The membership/authorization provider must bind it to the verified principal and requested purpose and scope.
- Python objects and module-private constructors are not a security boundary against malicious code running in the process. Provider wiring and application service placement must be controlled and reviewed.
- No provider, issuer, audience, key, trust root, organizational owner, person, tenant membership, role policy, agreement, service identity, or AI-agent identity is selected or registered here.
- Account creation/recovery, MFA or step-up authentication, sessions, service credentials, AI delegation, revocation, lifecycle events, and API middleware are not implemented.
- The result is not yet integrated with P14-05A's `TenantContext` or PostgreSQL adapter. No actual API or storage operation is authorized by this module alone.
- Authentication rejection and authorization denial use distinct exception subclasses with the same generic message, so a transport may apply the appropriate 401/403 semantics without learning provider details or account state.
- Provider-backed tests, cross-tenant API tests, live PostgreSQL RLS tests, key lifecycle, threat review, privacy/jurisdiction decisions, and independent review remain separate gates.

## Verification and open work

Local automated tests use fake providers and a fixed test clock to cover missing and malformed inputs, invalid/expired principals, denied or mismatched tenant decisions, provider errors, clock errors, and credential non-disclosure. They do not establish a verified identity or membership source. Product traffic remains blocked until the canonical identity authority, provider, trust roots, membership source, agreements, application wiring, storage integration, and required assurance evidence exist and are approved by the appropriate owner.
