# ADR-012 — Versioned record HTTP adapter

**Status:** Proposed bounded transport slice; not a public API release.  
**Requirement:** `P14-07-REQ-001`, a slice of draft `REQ-UCIES-002`.  
**Application contract:** P14-06C `AuthenticatedRecordApplication`.

## Context

The UCIES Platform architecture proposes a thin FastAPI transport around application services. P14-06C now provides a transport-neutral authorization-to-storage service. No owner-approved public API journey, identity provider, membership authority, actor mapping authority, purpose catalog, idempotency policy, or deployment envelope has been supplied. `pyproject.toml` is held by a separate active work-item lease and cannot be modified by this slice.

## Decision

1. Add an inert `create_app` factory requiring an authenticated record application and a server-side `PurposeResolver`. No module-level app, fallback provider, default purpose, or production credential exists.
2. Expose proposed v1 operations: append a record revision at `POST /v1/tenants/{tenant_id}/records/{record_type}/{record_id}/revisions`, and read the latest revision at `GET /v1/tenants/{tenant_id}/records/{record_type}/{record_id}/latest`.
3. Require bearer credentials and pass them as opaque credentials to the application service. The tenant ID in the URL is only a lookup input; authorization remains the injected boundary's responsibility.
4. Resolve purpose from server-owned configuration using the fixed action and record type. Never accept a client-supplied purpose. Missing, malformed, or unavailable policy fails closed before application access.
5. Validate record IDs before policy/authentication calls. Use typed request and response models, reject extra top-level append fields, and filter responses to declared schemas.
6. Map failures to stable generic error codes for missing credentials, denied/unavailable authorization, missing records, revision conflicts, invalid input, storage unavailability, and internal failures. Do not return provider or database exception text.
7. Pin direct FastAPI runtime and TestClient dependencies in separate requirements files because the shared packaging manifest is under an active lease. FastAPI is pinned to `0.165.2`; the compatible TestClient transport `httpx2` is pinned to `2.18.0`. Transitive dependency locking/SBOM and migration into package metadata remain follow-up work.

## Proposed request and response shapes

Append request body:

```json
{
  "payload": { "id": "AIT-<UUIDv4>" },
  "revision": 1,
  "previous_digest": null
}
```

Append returns metadata only. Latest-read returns metadata and the stored payload. Purpose is server-resolved, never accepted in the body. The exact paths and schemas are draft implementation contracts until product owner requirements, versioning, compatibility, idempotency, and security review are completed.

## Consequences and limits

- API tests use FastAPI `TestClient`, HTTPX, fake application services, and controlled purpose resolvers. They establish adapter behavior only.
- This slice does not implement idempotency keys, rate limiting, request-body size limits, TLS termination, trusted proxy policy, sessions, OAuth/OIDC configuration, audit telemetry, or a running ASGI deployment. Deployment access logs and traces must also redact bearer credentials and tenant/record identifiers before any production traffic is enabled.
- No provider is selected, no external agreement is executed, and no product traffic is authorized. The API must remain unconfigured and unavailable to users until the stated authorities and deployment controls are approved.
