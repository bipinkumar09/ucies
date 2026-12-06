# ADR-011 — Authenticated record application service

**Status:** Proposed transport-neutral implementation slice; not approved for production use.  
**Requirement:** `P14-06-REQ-003`.  
**Inputs:** P14-06A `TenantAuthorizationBoundary` and P14-06B `AuthorizedRecordStore`.

## Context

The repository now has a provider-neutral identity boundary and a storage facade that accepts only its authorized tenant context. A caller still has to compose those components correctly for each operation. Duplicated controller code could accidentally authorize a different action/resource/purpose or pass raw tenant context directly to persistence.

No identity provider, tenant membership authority, credential policy, governed purpose catalog, API contract, or provider agreement has been selected. Product API requirements, data rights, and launch envelope also remain unresolved.

## Decision

1. Provide a transport-neutral application class with append and latest-read entrypoints. Each entrypoint validates the record type/ID and constructs the canonical resource string before invoking authentication providers.
2. For each operation, call `TenantAuthorizationBoundary.authorize` with the credential and tenant lookup input plus the fixed operation action, canonical record resource, and explicit purpose.
3. Pass only the returned `AuthorizedTenantContext` to `AuthorizedRecordStore`. Do not construct `TenantContext`, bypass actor mapping, or perform a storage operation if authentication or authorization denies or is unavailable.
4. Let the boundary return its generic failure outcomes. Do not expose credentials, raw principal claims, or provider exception details through this application result or persistence context.
5. Keep transport behavior outside this slice. A future HTTP adapter must inject a configured boundary and derive purpose from a governed use case rather than trusting an arbitrary client-supplied purpose.

## Consequences and limits

- This composes interfaces only. It does not create users, sessions, credentials, memberships, roles, or provider trust.
- No HTTP framework, OpenAPI contract, rate limiting, idempotency rules, response schema, API versioning, or public endpoints are introduced.
- Tests use fake identity authorities, actor mapping, and in-memory storage. They do not establish production authentication, membership, tenant isolation, database security, or provider correctness.
- Product traffic remains blocked until identity and purpose authorities, agreements, live database/key controls, API policy, security review, operational controls, and release authorization are supplied by the proper owners.
