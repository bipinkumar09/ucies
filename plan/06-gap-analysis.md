# 06 — Gap Analysis & Issue Register

Honest completeness check of the planning suite (created 2026-12-05). Every gap is an
ISS item in the architecture's own issue namespace. No item is "done" until its closure
criterion is met by an artefact, not by a plan about an artefact.

Status values: `OPEN` · `IN PROGRESS` · `BLOCKED-EXTERNAL` · `CLOSED`.

## 1. Structural gaps — content that does not exist yet

| ID | Gap | Closure criterion | Owner | Priority | Deps | Status |
|---|---|---|---|---|---|---|
| ISS-001 | Capability catalogue and requirements are not fully mapped to the 20-layer architecture; detailed contracts/criteria remain incomplete | All 35 entries reconciled to the complete source, with canonical owner, exclusions, primary/supporting layers, inputs/outputs, authority, lifecycle, interfaces and acceptance tests per index.html §20 and doc 02 §4 | Founder (source/authority) + architect | P0 — highest | ISS-021 | IN PROGRESS — source catalogue exists in index.html §4; 35 proposed registry entries and provisional primary layers added; owners, layer validation, requirements, contracts, acceptance tests and full-source reconciliation remain open |
| ISS-002 | The 12 service families and 22 cross-cutting controls were not machine-readable | All entries registered with canonical owner, contracts, dependencies, boundaries, controls and verification | Architect | P1 | ISS-001 | IN PROGRESS — 12 service families and 22 controls transcribed from index.html §§5, 7 into proposed registries; ownership, full contracts, control specs and verification remain open |
| ISS-003 | The 36 constitutional laws are not fully specified or adopted | Each law has definition, applicability, authority, mandatory/prohibited behaviour, enforcement, evidence/audit, test criteria, exceptions, conflict precedence, violation handling, review/amendment (index.html §21) | Founder + constitutional authority + specialist reviewers | P1 | ISS-001 | IN PROGRESS — 15 entries have initial definitions/controls in registry/laws.yaml; 21 candidate specifications drafted in docs/laws/21-proposed-law-specifications.md; authority/security/privacy/safety review, registry promotion, controls, tests, adoption and registration remain pending |
| ISS-004 | No interface contracts (IF-###) exist | ≥1 full contract per SVC family: schema, auth, errors, retry, idempotency, versioning, rate limits | Architect | P2 | ISS-002 | OPEN |
| ISS-005 | No data schemas or ontology entries (entity types, fields, classification levels) | Ontology Registry populated; Data Registry schemas validated by CI | Architect + data owner | P2 | ISS-002 | OPEN |
| ISS-006 | Security threat model, safety cases and policy set need evidence and independent review | Threat model covers applicable §17 controls and AI-specific threats; bounded safety cases, verified control/test evidence, residual risks and independent review are recorded | Security authority + independent security reviewer | P3 | ISS-003 | IN PROGRESS — threat model has 12 TH + 4 AI threats; reviewer packet and coverage gaps in docs/security/review-package.md; tests are plans, no execution evidence; safety cases and independent review pending |
| ISS-007 | Memory architecture (spec §6) has no planning document | `plan/07-memory-architecture.md`: memory classes, stores, retention, retrieval contracts | Architect | P2 | ISS-005 | CLOSED — delivered as plan/09-memory-architecture.md (doc numbering shifted): 7 memory classes, retrieval contracts, integrity rules |

## 2. Decision gaps — require the owner's input

| ID | Gap | Closure criterion | Owner | Priority | Status |
|---|---|---|---|---|---|
| ISS-008 | O-01: actual human/organizational authority identities and service/AI principals are not assigned | Separate named-human, organisational, service and AI-agent identity classes; verified owners/authority scopes and controls recorded without invented identities | Founder/authorized organization | P0 — blocking | IN PROGRESS — approved identity classes and role schema recorded in docs/architecture/identity-and-authority.md and registry/ownership.yaml; actual authority sources and assignments remain pending |
| ISS-009 | O-02: deployment-specific runtime and language decision | Technology-independent hybrid runtime ADR and verified workload deployment baseline | Founder + engineer + security/architecture authority | P0 | IN PROGRESS — owner-approved hybrid default recorded in ADR-006; workload, sovereignty, security, operating stack and deployment baseline assessments remain pending |
| ISS-010 | O-03: UJIS real identity/authorisation APIs vs local stub | ADR `DEC-002`; if stubbed, Exception Registry entry with expiry | Founder | P2 | BLOCKED-EXTERNAL |
| ISS-011 | Patent scope and formal prior-art search require qualified counsel | Verified invention disclosure, reproducible formal search and written counsel assessment; jurisdiction and filing decisions documented by authorized parties | Inventors + counsel | P3 | IN PROGRESS — internal landscape narrative exists but source-by-source search log is absent; counsel handoff in plan/13-patent-counsel-handoff.md; counsel engagement/search/assessment pending |
| ISS-012 | External relationship, IP/inventorship and assignment agreements are not executed | Applicable agreements identify parties, scope, authority, terms, restrictions, duration and execution evidence | Founder + authorized legal reviewer | P2 | IN PROGRESS — empty register/template and workflow prepared in registry/external-agreements.csv and docs/agreements/; counterparties, legal terms, approvals and executed instruments remain absent |
| ISS-013 | No independent CACA/security/architecture/legal reviewer has been appointed | Separate qualified independent reviewer appointment, conflict review, agreement, scoped report and authorized disposition for each review | Founder/authorized organization | P7 | IN PROGRESS — three separate charters prepared in docs/reviews/independent-review-charters.md; no reviewer appointed or report received; G16 remains NOT_ASSESSED |

## 3. Depth gaps — planned at shape level, not minute level

| ID | Gap | Closure criterion | Owner | Priority | Status |
|---|---|---|---|---|---|
| ISS-014 | No dated timeline, budget or resourcing plan | `plan/08-timeline-budget.md` with dates, per-phase budget, named roles | Founder | P1 | CLOSED — delivered as plan/07-timeline-budget.md (numbering shifted): 9-phase relative timeline, budget envelopes, 6 roles |
| ISS-015 | Pilot tests T1–T10 have no test data, expected outputs, or automation design | Test specs in Test Registry: inputs, expected results, automation method each | Engineer | P4 | CLOSED — plan/10-pilot-test-specs.md: 10 specs with data, expected outputs, failure cases, automation |
| ISS-016 | No pilot UI/UX plan | Minimal pilot interface spec (CLI acceptable for pilot; document the decision) | Architect | P4 | CLOSED — ADR-003 (docs/decisions/ADR-003-pilot-interface-cli.md): CLI-first decision |
| ISS-017 | No retention/deletion/data-migration plan | Retention matrix per data class; lawful-deletion procedure | Founder + counsel | P3 | CLOSED — plan/11-retention-deletion.md: retention matrix, tombstone procedure, migration rules |
| ISS-018 | No i18n/accessibility decision | Decision recorded (pilot likely en-only; must be explicit, not silent) | Founder | P4 | CLOSED — ADR-004 (docs/decisions/ADR-004-language-accessibility.md): en-only, plain-text CLI, ISO formats |
| ISS-019 | No open-source/licensing decision | ADR: proprietary / OSS / mixed, per component | Founder + counsel | P3 | CLOSED — ADR-005 (docs/decisions/ADR-005-licensing-posture.md): proprietary pilot, permissive third-party only |
| ISS-020 | No programme-level risk register (project risks, distinct from capability Risk Registry) | `plan/09-programme-risks.md`: risks, likelihood, impact, mitigation, owner | Founder | P1 | CLOSED — delivered as plan/08-programme-risks.md (numbering shifted): 10 programme risks PR-001…010 |
| ISS-022 | Concurrent human/AI-agent work can conflict, duplicate artifacts, omit scope, or merge partial work without a shared allocation/evidence mechanism | Unique work IDs, exclusive path leases, isolated branches, dependency/artifact registry, duplicate/conflict/completeness checks, independent integration and gate evidence | Architecture authority + coordinator | P1 | IN PROGRESS — coordination policy, registry, validator and PR workflow prepared; independent architecture review and post-merge workflow verification pending |
| ISS-023 | Production architecture and requirements do not define two independently releasable products or a measurable scale/configuration model | Approved UCIES Platform and separate Jyotish Product scopes; versioned contracts; tenancy, configuration, capacity, deployment and product-specific release gates traced to requirements | Product owner + architecture authority | P0 | IN PROGRESS — owner selected separate products; ADR-007 and production-product architecture/plan added; user, legal, operating, workload and authority inputs remain open |
| ISS-024 | Production user experience is not defined for diverse users, devices, languages, assistive technologies, or practitioner workflows | Bounded personas/journeys, WCAG 2.2 AA target, user research, localized content, manual assistive-technology evidence, privacy controls and supported-locale matrix | Product owner + accessibility authority | P0/P11 | IN PROGRESS — inclusive design target and user modes recorded; no UI, research, translations, human accessibility review or conformance evidence yet |
| ISS-025 | Current Python implementation is not a durable multi-tenant platform service | Versioned API, authenticated/authorized principals, tenant isolation, persistent repositories, migrations, retention/export/deletion, observability, incident and recovery controls with tests | Platform engineering + security authority | P0/P10 | IN PROGRESS — 16 draft production requirements and a tested core-hardening slice exist; API, persistence, verified identity, tenant boundaries, complete laws, and production operations remain unbuilt |
| ISS-026 | No independently deployable Jyotish product or validated calculation/content sources exist in this repository | Separate application/API, licensed and reproducible calculation provider, versioned conventions, provenance, accessible journeys, consent and user-controlled records | Jyotish product owner + domain authority | P0/P11 | IN PROGRESS — separate product architecture and draft requirements recorded; app, source/license review, calculation engine, content authority, user validation and deployment remain pending |

## 4. External gaps — unexecutable from this repo alone

| ID | Gap | Closure criterion | Owner | Priority | Status |
|---|---|---|---|---|---|
| ISS-021 | Canonical UCOS/UJIS source repositories and intended UJIS identity are unverified; G02 and P6 unexecutable | Exact canonical repositories/revisions supplied and reconciled into context baseline; UJIS identity conflict resolved | Founder/source owners | P0/P6 | BLOCKED-EXTERNAL — supplied URL is UCIES only; no UCOS/UJIS links or submodules found, owner repo list has no UCOS/UJIS repo; index.html calls UJIS jurisdictional/legal/judicial while referenced chat calls it Jyotish; see docs/architecture/ucos-ujis-dependency-status.md |

## 5. Sequencing

```
IN PROGRESS:                    ISS-001 (catalogues enumerated; mapping/spec detail pending)  ISS-002 (catalogues enumerated; contracts pending)  ISS-003 (15 initial definitions + 21 draft proposals)  006 (review packet prepared; evidence/review pending)  008 (identity model)  009 (hybrid ADR)  011 (counsel handoff)  012 (register/template)  013 (three charters)  023 (two-product production architecture)  024 (inclusive production UX target)
IN PROGRESS:                    ISS-025 (core hardening; platform API, persistence, tenancy, identity, operations remain)  ISS-026 (product architecture/requirements; Jyotish implementation and domain sources remain)
BLOCKED-EXTERNAL:               ISS-021 (canonical UCOS/UJIS refs and UJIS identity confirmation)
EXTERNAL ACCEPTANCE PENDING:    ISS-006 (security review/G12)  ISS-011 (counsel search/opinion)  ISS-012 (executed agreements)  ISS-013 (independent reports)
BLOCKED — need externals:       ISS-013 (independent CACA reviewer)  ISS-010 (UJIS decision, after ISS-008)
NEXT:                           Assign real authority roles; reconcile source refs; review proposed registries/laws; define controls/contracts/tests; obtain external reviews and agreements; then run bounded CACA and update only evidence-backed statuses.
```

Rule: an ISS item may only be CLOSED when its closure criterion is satisfied by a
committed artefact, verified by the CI checks of doc 02 §3 where applicable. The gap
register itself is versioned in git — closure is a commit, not an assertion.
