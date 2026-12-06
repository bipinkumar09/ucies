# ADR-008 — Tenant-scoped PostgreSQL persistence foundation

**Status:** Proposed implementation slice; not approved for production use.
**Scope:** P14-05A, the first persistence foundation only.
**Source baseline:** `docs/architecture/production-product-architecture.md` and ADR-007.

## Context

The current UCIES package keeps acquired items, evidence, knowledge claims, and audit records in memory. The production architecture proposes PostgreSQL 18 as the default transactional store, tenant identifiers on tenant-owned rows, PostgreSQL row-level security (RLS) as defense in depth, and encrypted object/evidence storage behind an adapter.

The repository does not yet implement authenticated principal/tenant resolution (P14-06), an approved key-management provider, a live PostgreSQL deployment, product jurisdiction/retention policy, tenant export/deletion, or backup/restore operations. This slice therefore builds an inert persistence boundary and schema without asserting that those controls exist.

## Decision

1. Define an append-only `RecordStore` port with an explicit tenant/actor context. Product callers must obtain that context from verified identity and membership checks; the value object itself is not an authenticator.
2. Provide a PostgreSQL adapter using Psycopg 3 connection and transaction semantics. It sets a transaction-local tenant setting and also supplies an explicit tenant predicate; database RLS remains defense in depth.
3. Persist canonical JSON only after a caller-injected `PayloadProtector` returns authenticated ciphertext and a non-secret key reference. There is no plaintext fallback or bundled key provider.
4. Keep entity snapshots, evidence records, and audit records separately addressable. All are append-only with per-record revisions, payload digests, tenant IDs, and recorded timestamps.
5. Use versioned forward and guarded reverse SQL migrations. The reverse migration refuses to drop the schema if any tenant or record exists.
6. Keep Psycopg optional. The adapter factory fails clearly when the PostgreSQL extra is absent; in-memory users do not install database dependencies. `postgres-binary` is a convenience extra, not a production deployment decision; production builds must select the client-library packaging policy through their supply-chain review.

## Security and operational boundaries

- The runtime database role must not own these tables and must not have `SUPERUSER` or `BYPASSRLS`. Role grants and tenant provisioning are deployment tasks and are not created by this migration.
- A PostgreSQL custom setting is caller-controlled by itself. RLS does not authenticate the tenant identity. P14-06 must bind a verified principal and authorized membership to the scope before product use.
- The schema's append-only triggers reject row updates, deletes, and truncates. They do not prove that the inserting application is authorized or that the payload source is authentic.
- Application-level payload encryption requires a separately approved key provider, rotation/recovery policy, and authenticated encryption implementation. At-rest disk/database encryption is still a deployment responsibility.
- The down migration is destructive only for an empty schema. Retention, export, and deletion behavior require the product owner and applicable legal/data authority decisions.

## Verification and open work

Automated tests use controlled connection and encryption doubles. They do not exercise PostgreSQL parsing, RLS with the actual runtime role, concurrent transactions, migrations against a live server, key rotation, export/deletion, backup, or restore. Those remain explicit P14-05/P14-13/P14-14 blockers. The persistence adapter must not receive product traffic until those controls and the P14-06 identity boundary are implemented and verified.
