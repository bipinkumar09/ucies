# 14 — Production Delivery Plan: Two Products

**Purpose:** Move the UCIES Platform and Jyotish Product from the current library/planning state to two independently releasable, inclusive, production-operated products. This is an execution baseline, not a release authorization.

## Release model

Each work packet uses the repository's allocation → execution → coordinator-release PR protocol (`docs/architecture/multi-agent-coordination.md` §9). Before execution, register a unique work ID, owner role, base SHA, non-overlapping file lease, requirements, dependencies, and evidence-based acceptance criteria. Shared registries are coordinator-owned. One PR has one bounded outcome; a product release cannot inherit another product's acceptance.

## Work sequence and pull-request packets

### Wave 0 — Resolve product and authority inputs

1. **P14-01 Product baseline:** confirm the operating organization, authorized product owner, launch jurisdictions, supported user cohorts, data controller/processor roles, age policy, supported locales, billing/support expectations, and the intended relationship between the Jyotish product and UJIS. Preserve unknowns as blockers.
2. **P14-02 Canonical requirements:** write separately versioned UCIES and Jyotish user journeys and measurable requirements; define exclusions, data classes, API contracts, SLO envelope, and regulatory/legal review questions. Link each requirement to design, implementation, test, and evidence.
3. **P14-03 Assurance appointments:** appoint independent security, architecture, accessibility, and legal/privacy reviewers with distinct scopes, conflict checks, and agreements. No author self-approves.

### Wave 1 — Harden the shared UCIES platform

4. **P14-04 Domain-core hardening:** reconcile law and ontology sources; replace predictable in-process identifiers with an injectable, concurrency-safe ID provider; validate canonical serialization/integrity behavior; correct or explicitly mark unimplemented enforcement controls; add mutation/audit boundaries.
5. **P14-05 Persistence and migrations:** implement repository ports, a PostgreSQL adapter, schema migrations, tenant-aware records, row-security policies, append-only audit/evidence storage, encryption integration, export/deletion behavior, and backup/restore exercises.
6. **P14-06 Identity and authorization:** implement verified principal context, organization/tenant membership, scoped roles, service/agent identity, delegation and revocation, account recovery, session security, and API-level authorization. No caller-supplied tenant or owner field is trusted without identity binding.
7. **P14-07 API and developer surface:** expose versioned OpenAPI contracts, request validation, idempotency, rate limits, error semantics, SDK/CLI, sandbox/test fixtures, deprecation policy, and tenant-safe API documentation.
8. **P14-08 Platform console and operations:** build the responsive platform administration interface, configuration/schema registry, audit view, access review, status/incident surface, and operator-only controls. Separate operator secrets and customer content.

### Wave 2 — Build the separate Jyotish product

9. **P14-09 Jyotish calculation foundation:** select a legally usable and verifiable ephemeris/calculation source after license and source review; version its datasets; implement deterministic calculation contracts and fixtures; expose calculation settings and provenance. Do not invent or silently change calculation conventions.
10. **P14-10 Jyotish user product:** implement user-controlled birth/chart profile, consent and sharing, saved charts, beginner/learner/practitioner modes, plain-language interpretations, export/deletion, and help/feedback. Keep interpretation content and domain knowledge owned by the Jyotish product.
11. **P14-11 Accessible and localized experience:** implement responsive browser/mobile journeys, keyboard and screen-reader paths, reflow/zoom, contrast/focus/reduced-motion, locale/time-zone/calendar/script settings, translation workflow, and assisted low-bandwidth behavior. Test with disabled users and representative language cohorts.
12. **P14-12 Practitioner/organization workflows:** add client consent, scoped sharing, tenant controls, practitioner role separation, audit, data export, and account/client deletion only after authority and legal review.

### Wave 3 — Production readiness per product

13. **P14-13 Security and reliability:** threat-model the complete deployed surfaces; run dependency/SBOM, secrets, static/dynamic, authorization/tenant isolation, abuse, privacy, accessibility, and failure testing; remediate critical/high findings; exercise rollback, backup restore, key rotation, and incident response.
14. **P14-14 Capacity and placement:** benchmark against owner-approved traffic/data/SLO/cost envelopes; test concurrency, queue saturation, provider outage, network partition, failover, and recovery; complete cloud/on-prem/edge sovereignty assessment and select a launch profile.
15. **P14-15 Independent sign-off and release:** record separate reviewer reports, signed agreements, approved requirements, operational owner/on-call, support and vulnerability channels, release/change record, rollback approval, and authorized go/no-go for each product. Build, test, and documentation status alone never equals production authorization.

## PR sequencing rules

- Parallel work is allowed only after base-branch allocation leases are merged and scopes are disjoint. Suggested independent tracks: platform core, platform API/console, Jyotish calculation, Jyotish experience, and assurance/operations.
- Dependencies flow Wave 0 → Wave 1 → Wave 2 → Wave 3, with only explicitly independent tasks parallelized.
- Cross-cutting interface/schema changes are coordinator-owned contract PRs. Consumer PRs pin the contract version and cannot edit it concurrently.
- Every PR contains: work ID, requirement IDs, base SHA, changed paths, artifact IDs, test/evidence results, explicit non-goals, limitations, and rollout/rollback effect.
- CI blocks missing mappings, unsafe tenancy, unauthorized state transitions, duplicate/overlapping claims, test failures, or invalid configuration. Independent reviews and deployment approvals remain external evidence.

## Current verified progress

- Product boundary, reference architecture, draft requirement set (16 requirements), and staged delivery plan are recorded.
- Accessibility acceptance detail: both product requirement sets now specify assistive-technology semantics, visible focus, actionable errors, zoom/reflow, reduced motion and contrast evidence; the Jyotish set also requires an accessibility feedback route and documented interface limitations. Human review and disabled-user testing remain unrun and are release blockers.
- P14-04 initial slice: generated IDs use UUIDs; evidence digests use canonical versioned JSON and detect mutated/imported mismatches; supersession checks require the exact predecessor; CACA gate IDs/names match the registry and a valid pass requires evidence references plus distinct assessor/reviewer identities. The local gate model does not authenticate those identities or evidence references, and the digest is not a source signature.
- P14-04 follow-up: runtime IDs now enforce canonical UUIDv4 plus the AIT/EV/KNO/AUD namespace; malformed imported IDs fail rather than being silently replaced. Enforcement results distinguish raw predicate, partial candidate, implementation status, and operative pass; the result and nested detail snapshot are immutable. The implementation map is validated against all 36 law IDs, and no law is marked verified. Both per-law and registry-wide adoption plus a verified implementation are required for an operative pass. Knowledge state/history is transition-only and accountable owner plus contract/interface are required for each transition. Mutated evidence records fail validation without raising on malformed confidence, timestamp, or supersession values. Audit records are immutable local snapshots with recursively immutable JSON details; persistent append-only storage remains unimplemented. Registry validation checks duplicate namespaced canonical IDs.
- P14-04 ID seam: AIT/EV/KNO/AUD constructors accept an injectable namespace-aware ID provider; the default remains UUIDv4. Supplied IDs still undergo canonical namespace/version validation, and the provider is excluded from serialized entity data. Provider concurrency safety is a caller contract; no durable/global uniqueness or registry allocation is claimed.
- P14-04 gate-state hardening: gate fields no longer accept ordinary direct reassignment after construction, evidence references are immutable tuples at runtime, and the tracker's public gate map is read-only. Evidence and assessor/reviewer strings are validated and normalized before a pass is recorded. This is an in-process integrity boundary only: identities and evidence references are not authenticated, and state is not durable.
- P14-04 enforcement-result hardening: enforcement results and recursively nested detail snapshots are immutable. Candidate passes are limited to IDs present in the law registry or the explicit internal-control set (`LAW-006-HASH`, `RETENTION`); unknown IDs remain `not_implemented`, and callers cannot promote an unknown ID by supplying an implementation label.
- P14-04 knowledge-claim hardening: claims are immutable snapshots outside their transition method; evidence and supersession link collections are copied to tuples and reject empty/malformed IDs. A new successor claim is required to revise snapshot metadata. This remains an in-memory control and does not implement durable history.
- P14-04 acquisition snapshot hardening: acquired items and nested context are immutable after construction; serialization returns a detached copy. This aligns the local object behavior with the stated acquisition-time snapshot model but does not establish source authenticity or persistence.
- P14-04 evidence snapshot hardening: evidence records and supersession links are immutable after construction, while supplied digests remain verifiable and invalid imported/tampered records still fail closed. The digest remains a change detector, not source authentication or a signature.
- P14-04 control-definition hardening: `EnforcementControl` instances validate required metadata at construction and are immutable snapshots; revised controls must be versioned/replaced rather than silently edited in place.
- P14-04 knowledge-state hardening: new claims must begin in `NEWLY_ACQUIRED`; constructor-supplied later states or histories are rejected until an import path can authenticate and validate them. The validator checks transition continuity and final-state alignment.
- P14-04 snapshot bypass hardening: snapshot and gate dataclasses use slots so they do not expose mutable instance dictionaries; the gate tracker stores its collection behind a read-only mapping and prevents replacement. This closes a direct `__dict__` mutation path, while deliberate low-level `object.__setattr__` remains outside this in-process API boundary.
- P14-04 predicate-input validation: enforcement results now reject non-boolean predicate values, malformed law/control identifiers, non-string messages, and malformed implementation statuses before calculating candidate/operative outcomes.
- P14-04 registry snapshot hardening: runtime law-definition and implementation-status tables are read-only mappings. The previous test-only path that mutated them to simulate law adoption has been removed; no current law can report an operative pass.
- P14-04 gate timestamp validation: gate assessment timestamps default only when omitted (`None`); falsey malformed values are rejected without mutating the gate.
- P14-04 predicate correctness: retention must exactly match the configured memory-class value (`-1` permanent or `0` session-scoped); unknown memory classes, bool-as-day counts, and truthy non-boolean authorization claims fail closed. Cross-class access rejects unregistered class values.
- P14-04 predicate honesty: LAW-005/007/012/013/018/019/022/027/028/030 now fail closed when their API inputs cannot establish the required architectural, provenance, clarity, transparency, privacy, supervision, or execution evidence. LAW-026 delegation across identities requires evidence not yet accepted by the API; LAW-031/032 reject malformed domains and non-boolean gate results; LAW-033 rejects malformed owner collections, blank IDs and blank owners. These outcomes reflect missing proof and must not be read as a final determination that the broader system violated a law.
- P14-04 predicate input follow-up: epistemic/knowledge states, traceability source/method/context/timestamp, evidence metadata, accountability identities, and sovereign owner checks now reject malformed, whitespace-only, or non-evidencing values. Model validators apply the same required-text checks; malformed state types fail as validation errors. LAW-016 no longer treats a non-quarantined knowledge state as proof that linked evidence is free of quarantined/simulated material; evidence-level review is still missing.
- Local verification after core hardening: `python3 -m pytest -q` — 136 passed; `python3 scripts/validate_registries.py` — 0 failures; `python3 scripts/validate_coordination.py` — passed; `git diff --check` — clean. Tests confirm none of the 36 current laws can report an operative pass and callers cannot mutate enforcement outcomes or acquired/evidence/knowledge/control snapshots through ordinary public access. This is code-level evidence only, not security or production sign-off.
- P14-04 still has open scope: durable registry-backed IDs; complete enforcement coverage and canonical law mapping; persistence, authorization, audit storage, and source-authorized law adoption.

## Definition of production-ready for a product

The product has an approved bounded user and jurisdiction scope; every mandatory requirement is implemented and traceably verified; no unresolved critical/high safety/security/accessibility defect remains; independent reviews are closed; privacy/legal and provider obligations are approved and executed; identity/authorization/tenant isolation have adversarial tests; accessibility has automated and human evidence; capacity and recovery are proven against the approved envelope; support, incident, backup/restore, deletion/export, monitoring, rollback, and release ownership are staffed; and the authorized owner records a go/no-go decision.

Until all criteria are evidenced for a specific product and launch profile, status remains **not production-ready**. No traffic, legal compliance, capacity, security posture, or availability claim is made by this plan.
