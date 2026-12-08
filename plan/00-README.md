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
| `06-gap-analysis.md` | Honest gap register: 21 ISS items with owners, closure criteria, sequencing | ✅ (8 closed, 3 in progress, rest blocked) |
| `07-timeline-budget.md` | 9-phase relative timeline, budget envelopes, 6 named roles (ISS-014) | ✅ |
| `08-programme-risks.md` | Programme risk register PR-001…PR-010 (ISS-020) | ✅ |
| `09-memory-architecture.md` | 7 memory classes, storage rules, retrieval contracts, integrity rules (ISS-007) | ✅ |
| `10-pilot-test-specs.md` | T1–T10 specs: inputs, expected outputs, failure cases, automation (ISS-015) | ✅ |
| `11-retention-deletion.md` | Retention matrix, tombstone deletion procedure, migration rules (ISS-017) | ✅ |
| `12-prior-art-search.md` | Internal prior-art landscape per INV-1…INV-5 (ISS-011, in progress) | ✅ internal search done |

### Decisions & security records

| Record | Purpose | Status |
|---|---|---|
| `docs/decisions/ADR-003-pilot-interface-cli.md` | CLI-first pilot interface decision (ISS-016) | ACCEPTED |
| `docs/decisions/ADR-004-language-accessibility.md` | en-only pilot, plain-text CLI, ISO formats (ISS-018) | ACCEPTED |
| `docs/decisions/ADR-005-licensing-posture.md` | Proprietary pilot, permissive third-party only (ISS-019) | ACCEPTED |
| `docs/security/threat-model.md` | 12 TH + 4 AI threats mapped to controls/laws/tests (ISS-006) | DRAFT (needs external reviewer) |

## Planning rules (agreed baseline)

1. **Plan first, code second.** No production code until P0–P2 planning artefacts
   (context baseline, ownership registry, traceable requirement set) are approved.
2. **One canonical owner** for every requirement, registry, service and claim —
   enforced by the Requirement Registry from day one.
3. **Every requirement is traceable**: REQ → capability → layer → interface → test → release.
4. **Patent discipline**: anything patent-relevant is written down *before* public
   disclosure; inventorship and assignments are settled before filing (see doc 05).
5. **No false completeness** (Law-019): every plan document declares its scope,
   assumptions and open items.
