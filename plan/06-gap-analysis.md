# 06 — Gap Analysis & Issue Register

Honest completeness check of the planning suite (created 2026-12-05). Every gap is an
ISS item in the architecture's own issue namespace. No item is "done" until its closure
criterion is met by an artefact, not by a plan about an artefact.

Status values: `OPEN` · `IN PROGRESS` · `BLOCKED-EXTERNAL` · `CLOSED`.

## 1. Structural gaps — content that does not exist yet

| ID | Gap | Closure criterion | Owner | Priority | Deps | Status |
|---|---|---|---|---|---|---|
| ISS-001 | The 35 capabilities (CAP-001…035) are never enumerated — original spec text arrived truncated mid-Part-I; only namespaces and counts exist | All 35 entries created in `registry/capabilities/` with owner, exclusions, primary/supporting layers, inputs/outputs, per doc 02 §4 template | Founder (supplies spec) + architect | P0 — highest | — | OPEN |
| ISS-002 | The 12 service families (SVC) and 22 cross-cutting controls (XCTL) are not enumerated | All entries in `registry/services/` and `registry/cross-cutting/` | Architect | P1 | ISS-001 | OPEN |
| ISS-003 | The 36 constitutional laws (LAW-001…036) have names only, no enforceable definitions | Each law has definition, prohibited/mandatory behaviour, enforcement control or explicit `principle_only` marking (doc 02 §5.1) | Founder + counsel | P1 | ISS-001 | IN PROGRESS — 15/36 laws defined with enforcement controls (registry/laws.yaml); 21 remain principle_only pending full spec |
| ISS-004 | No interface contracts (IF-###) exist | ≥1 full contract per SVC family: schema, auth, errors, retry, idempotency, versioning, rate limits | Architect | P2 | ISS-002 | OPEN |
| ISS-005 | No data schemas or ontology entries (entity types, fields, classification levels) | Ontology Registry populated; Data Registry schemas validated by CI | Architect + data owner | P2 | ISS-002 | OPEN |
| ISS-006 | Security threat model, safety cases and policy set are filenames only | `docs/security/threat-model.md` covers all §17 controls incl. AI-specific; pilot-scope safety cases drafted | Security reviewer | P3 | ISS-003 | IN PROGRESS — threat model drafted (docs/security/threat-model.md, 12 TH + 4 AI threats); safety cases + external review pending |
| ISS-007 | Memory architecture (spec §6) has no planning document | `plan/07-memory-architecture.md`: memory classes, stores, retention, retrieval contracts | Architect | P2 | ISS-005 | CLOSED — delivered as plan/09-memory-architecture.md (doc numbering shifted): 7 memory classes, retrieval contracts, integrity rules |

## 2. Decision gaps — require the owner's input

| ID | Gap | Closure criterion | Owner | Priority | Status |
|---|---|---|---|---|---|
| ISS-008 | O-01: stakeholder identities (who are UCOS, UJIS, CACA bodies in reality) | Named owners recorded in `registry/ownership.yaml` | Founder | P0 — blocking | BLOCKED-EXTERNAL |
| ISS-009 | O-02: runtime/language choice | ADR `DEC-001` recorded with rationale | Founder + engineer | P0 | BLOCKED-EXTERNAL |
| ISS-010 | O-03: UJIS real identity/authorisation APIs vs local stub | ADR `DEC-002`; if stubbed, Exception Registry entry with expiry | Founder | P2 | BLOCKED-EXTERNAL |
| ISS-011 | Patent jurisdiction scope + prior-art search not run | Search report registered (shared with CACA §22.2 item 14); jurisdictions decided at disclosure step 6 | Counsel | P3 | IN PROGRESS — internal search report done (plan/12-prior-art-search.md); formal counsel search + jurisdiction scope pending |
| ISS-012 | No inventorship / assignment agreements | Signed agreements before P2 freeze (doc 05 §4 steps 1–2) | Founder + counsel | P2 | BLOCKED-EXTERNAL |
| ISS-013 | No independent CACA reviewer named | Reviewer recorded; otherwise G16 structurally blocked and baseline stays NOT ASSESSED | Founder | P7 | BLOCKED-EXTERNAL |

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

## 4. External gaps — unexecutable from this repo alone

| ID | Gap | Closure criterion | Owner | Priority | Status |
|---|---|---|---|---|---|
| ISS-021 | Actual UCOS/UJIS repositories do not exist; G02 and P6 unexecutable | Repos supplied and imported into context baseline | Founder | P0/P6 | BLOCKED-EXTERNAL |

## 5. Sequencing

```
CLOSED (this pass):             ISS-007 014 015 016 017 018 019 020
IN PROGRESS:                    ISS-003 (15/36 laws)  006 (threat model drafted)  011 (internal search done)
BLOCKED — need founder input:   ISS-001 (full spec)  008 (identities)  009 (runtime)  012 (agreements)  021 (UCOS/UJIS repos)
BLOCKED — need externals:       ISS-013 (independent CACA reviewer)  ISS-010 (UJIS decision, after ISS-008)
NEXT when unblocked:            ISS-001 → enumerate CAP/SVC/XCTL → ISS-002 → ISS-003 completion → ISS-004/005
```

Rule: an ISS item may only be CLOSED when its closure criterion is satisfied by a
committed artefact, verified by the CI checks of doc 02 §3 where applicable. The gap
register itself is versioned in git — closure is a commit, not an assertion.
