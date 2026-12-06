# ADR-010 — Authorized storage application service

**Status:** Proposed bounded implementation slice; not approved for production use.  
**Requirement:** `P14-06-REQ-002`.  
**Inputs:** P14-05A tenant-scoped `RecordStore` port and P14-06A `AuthorizedTenantContext` interface.

## Context

The repository has a tenant-scoped storage port and a provider-neutral authorization boundary, but the two interfaces are not connected. Passing a raw tenant ID or a caller-created `TenantContext` directly into persistence would bypass the intended request authorization boundary. The repository also has no approved identity provider, tenant-membership authority, actor-ID namespace, or policy that assigns canonical purposes to product operations.

## Decision

1. Add an application facade that accepts `AuthorizedTenantContext`, a record identity, and an explicit purpose value. It derives the tenant only from the context and refuses contexts that are expired or whose action, canonical resource, or purpose does not exactly match the storage operation. It rechecks scope and expiry after payload validation and actor mapping, immediately before calling the store.
2. Use the application action strings `ucies.record.append` and `ucies.record.read_latest`; construct resource strings as `ucies.record:{record_type}:{record_id}` after validating the record namespace and UUIDv4 shape. These are interface constants for this slice, not adopted system-wide policy identifiers; reconcile them with UCOS and the authorized action registry before production use.
3. Require an injected `ActorReferenceMapper` to map the verified principal to an opaque `StorageActorReference`. No issuer/subject concatenation, identity-to-actor namespace, or fallback is supplied here. Mapper failure or an invalid result stops before the store is called.
4. Construct the persistence `TenantContext` inside the facade only after scope, record, payload, and actor-mapping checks. Credentials and raw principal claims are not copied into persistence context.
5. Use the existing `RecordStore` port for append and latest-read operations. The store and database remain responsible for their own tenant predicates, row-level security, encryption provider, append-only history, and integrity checks.
6. Keep purpose explicit and compare it byte-for-byte with the context. The application caller must derive it from a governed use case; the facade cannot establish that a purpose is lawful, approved, or appropriate.

## Consequences and limits

- This is an in-process application boundary. Python typing, module privacy, and the context object's private issuance seal do not protect against malicious code running in the same process.
- No provider, trust root, actor mapping authority, purpose catalog, API/controller, production key provider, live PostgreSQL connection, or business-specific policy is chosen or configured.
- The automated tests use controlled in-memory doubles. They show fail-closed behavior of this facade under those doubles; they do not verify real identity, membership, database RLS, encryption, durability, or production traffic.
- No production enablement is supported. Before integration into a product path, authorized owners must reconcile action/resource/purpose identifiers, approve actor mapping and provider wiring, and complete live database, key-management, privacy, operations, and independent review requirements.
