# UCIES Ω∞ — Implementation & Patent Planning Suite

Planning set created **before** any implementation code, as required by the architecture
itself (Law-006 architecture-before-implementation, Law-010 traceability).

## Document set

| Doc | Purpose | Status |
|---|---|---|
| `00-README.md` | This index; planning rules | ✅ |
| `01-vision-scope-constitution.md` | Product vision, in/out of scope, constitution & ownership model | ✅ |
| `02-requirements-registries.md` | Requirements engineering, 18 registries, identifier scheme, templates | ✅ |
| `03-implementation-roadmap.md` | P0–P9 phases mapped to concrete engineering work, pilot, CI/CD, acceptance | ✅ |
| `04-caca-assessment-plan.md` | How the 16 CACA gates will actually be executed, evidence per gate | ✅ |
| `05-patent-strategy.md` | Patentability, claim strategy, prosecution plan, disclosure, alternatives | ✅ |
| `06-gap-analysis.md` | Honest gap register: 22 ISS items with owners, closure criteria, sequencing | Updated: requested workstreams in progress or externally blocked; statuses are evidence-based |
| `07-timeline-budget.md` | 9-phase relative timeline, budget envelopes, 6 named roles (ISS-014) | ✅ |
| `08-programme-risks.md` | Programme risk register PR-001…PR-010 (ISS-020) | ✅ |
| `09-memory-architecture.md` | 7 memory classes, storage rules, retrieval contracts, integrity rules (ISS-007) | ✅ |
| `10-pilot-test-specs.md` | T1–T10 specs: inputs, expected outputs, failure cases, automation (ISS-015) | ✅ |
| `11-retention-deletion.md` | Retention matrix, tombstone deletion procedure, migration rules (ISS-017) | ✅ |
| `12-prior-art-search.md` | Internal prior-art landscape narrative per INV-1…INV-5 (ISS-011) | Internal landscape only; reproducible search log and formal counsel search/assessment pending |
| `13-patent-counsel-handoff.md` | Counsel handoff, invention-family slots A–H, search and legal questions (ISS-011) | Draft; counsel engagement and assessment pending |

### Decisions & security records

| Record | Purpose | Status |
|---|---|---|
| `docs/decisions/ADR-003-pilot-interface-cli.md` | CLI-first pilot interface decision (ISS-016) | ACCEPTED |
| `docs/decisions/ADR-004-language-accessibility.md` | en-only pilot, plain-text CLI, ISO formats (ISS-018) | ACCEPTED |
| `docs/decisions/ADR-005-licensing-posture.md` | Proprietary pilot, permissive third-party only (ISS-019) | ACCEPTED |
| `docs/security/threat-model.md` | 12 TH + 4 AI threats mapped to controls/laws/tests (ISS-006) | DRAFT (needs external reviewer) |
| `docs/security/review-package.md` | Threat/control/test coverage, evidence index, residual risks and G12 boundary (ISS-006) | Prepared; execution evidence and independent review pending |
| `docs/laws/21-proposed-law-specifications.md` + `docs/laws/specification-audit.md` | 21 draft law specifications and audit of all 36 entries (ISS-003) | Draft; law authority review, tests, adoption and registration pending |
| `docs/architecture/identity-and-authority.md` | Separate human, organizational, service and AI-agent identity model (ISS-008) | Proposed; actual assignments pending |
| `docs/architecture/ucos-ujis-dependency-status.md` | Repository provenance, UJIS identity conflict and reconciliation protocol (ISS-021) | Blocked pending source-owner inputs |
| `docs/decisions/ADR-006-hybrid-runtime.md` | Owner-approved hybrid runtime design default with conditional placement assessments (ISS-009) | Planning decision recorded; deployment baseline pending |
| `docs/decisions/ADR-007-two-product-production-architecture.md` | Separate UCIES Platform and Jyotish Product, scalable/configurable defaults | Approved planning default; implementation, assessment and launch gates pending |
| `docs/architecture/production-product-architecture.md` | Production architecture for platform, Jyotish app, inclusive access, tenancy, runtime and operations | Proposed production target; user, jurisdiction, reviewer, and deployment evidence pending |
| `plan/14-production-delivery-plan.md` | Pull execution sequence to productize and independently release both products | Execution baseline; all implementation and external acceptance remain pending |
| `registry/requirements/product-requirements.json` | Draft UCIES/Jyotish production requirements with acceptance and verification plans | Draft only; owners, authorities, test IDs, evidence and approval remain pending |
| `docs/agreements/README.md` | Required external agreement categories and workflow (ISS-012) | Template/process prepared; counterparties and execution pending |
| `docs/reviews/independent-review-charters.md` | Separate security, architecture and legal review scopes (ISS-013) | Charters prepared; appointments and reports pending |
| `docs/architecture/multi-agent-coordination.md` | Exclusive work ownership, isolated branches, deduplication, completeness and merge gates | Proposed coordination design; reviewer and source reconciliation pending |
| `registry/coordination.json` + `scripts/validate_coordination.py` | Machine-readable agent/task/artifact registry and path-lease validation | Proposed; PR workflow check added; runtime evidence pending |

## Planning rules (agreed baseline)

1. **Plan first, code second.** No production code until P0–P2 planning artefacts
   (context baseline, ownership registry, traceable requirement set) are approved.
2. **One canonical owner** for every requirement, registry, service and claim —
   enforced by the Requirement Registry from day one.
3. **Every requirement is traceable**: REQ → capability → layer → interface → test → release. Proposed catalogue entries do not satisfy missing mappings or test evidence.
4. **Patent discipline**: anything patent-relevant is written down *before* public
   disclosure; inventorship and assignments are settled before filing (see doc 05).
5. **No false completeness** (Law-019): every plan document declares its scope,
   assumptions and open items.
