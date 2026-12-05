# ADR-007 — Separate UCIES and Jyotish products on a shared platform contract

**Status:** Approved planning default by product owner; implementation and launch gates remain open.
**Date:** 2026-12-05

## Context

The product owner confirmed that the UCIES platform and a Jyotish astrology product are both intended, as separate products, and asked for scalable, extensible, configurable defaults. The repository currently contains a Python governance library and no public application, API, database, identity provider, deployment environment, or Jyotish implementation. Existing ADR-003 and ADR-004 describe the bounded pilot (CLI and English); they do not meet the later production-wide product-access goal.

## Decision

1. Treat UCIES Platform and Jyotish Product as separate product/deployment/security boundaries. The Jyotish Product consumes versioned UCIES contracts; astrology-specific code, interpretation and domain data do not enter the UCIES core.
2. Use a monorepo initially for shared contracts and independent deployables. Start each backend as a modular monolith. Extract workers/services only when workload and SLO measurements justify it.
3. Use Python 3.12–3.14 as the initial compatibility target; verify the supported matrix before selecting the production interpreter. Use FastAPI for thin API transport, TypeScript/React for responsive clients, PostgreSQL 18.x for transactional data, and OpenTelemetry-compatible instrumentation. Provider selection, exact versions, and deployments remain subject to security, sovereignty, licensing, support, and cost assessment.
4. Keep APIs stateless and scale workers separately; use versioned adapter ports for storage, identity, queues, calculation engines, and telemetry. Keep configuration schema-validated, versioned, tenant-scoped, audited, and free of executable code/secrets.
5. Plan for Cloud WCAG 2.2 AA access objectives, localization, mobile/reflow, keyboard/screen-reader support, low-bandwidth mode, and distinct novice/practitioner/admin/developer workflows. This is an engineering target, not a conformance claim.
6. Treat Jyotish birth/chart data as sensitive by default; require purpose limitation, minimized collection, encryption, export/deletion, explicit sharing controls, and reviewed data flows before launch.

## Alternatives

- **One combined astrology-aware UCIES application:** rejected because it couples a domain product to the domain-independent platform and blurs authority/data boundaries.
- **Microservices for every capability from the outset:** rejected because no measured scale or operating team currently supports the additional failure and deployment surface.
- **CLI-only production:** retained for operations and developer use, rejected as the sole public interface because the owner requires broad user access.

## Consequences and conditions

The production architecture is described in `docs/architecture/production-product-architecture.md`. The product scope is distinct from the pilot. Existing capability/law/authority uncertainty, source reconciliation, user research, contracts, reviewer appointments, and runtime assessments remain open. No legal compliance, accessibility conformance, security assurance, production approval, vendor agreement, or deployment is implied.

## Primary references

- [WCAG 2.2 Recommendation](https://www.w3.org/TR/WCAG22/)
- [FastAPI documentation](https://fastapi.tiangolo.com/)
- [PostgreSQL 18 row security policies](https://www.postgresql.org/docs/18/ddl-rowsecurity.html)
- [OpenTelemetry documentation](https://opentelemetry.io/docs/)
- [Python release versions](https://www.python.org/doc/versions/)
- [Next.js documentation](https://nextjs.org/docs)
