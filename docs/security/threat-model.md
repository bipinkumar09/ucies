# Security Threat Model (ISS-006 draft, pilot scope)

Status: DRAFT — requires security reviewer (external, ISS-008/013) before G12 can pass.
This draft covers the §17 mandatory controls and the AI-specific threats the spec
implies. It is a planning artefact, not a certified security assessment.

## 1. Scope & assets

**In scope (pilot):** CLI interface, evidence/knowledge/model registries, memory classes
(plan/09), pipeline stages, audit trail, CI validation.

**Assets ranked by impact:**
1. Audit trail (MEM-D, MEM-P) — integrity is the accountability backbone (Law-024).
2. Knowledge memory (MEM-K) — contamination here propagates to all downstream output.
3. Evidence memory (MEM-E) — source integrity; falsification here invalidates everything.
4. Model memory (MEM-M) — simulation contamination risk (LAW-007/019).
5. Registries & ownership — canonical uniqueness (LAW-033); duplicate IDs break traceability.

## 2. Threats (STRIDE-mapped)

| ID | Threat | Vector | Control (enforced) | Law |
|---|---|---|---|---|
| TH-01 | Epistemic status forgery | Acquirer claims OBSERVED for simulated/assumed content | Acquisition gate rejects missing status; SIMULATED marking enforced (EC-003/007) | 003, 007 |
| TH-02 | Evidence tampering | Overwrite source/method fields of existing evidence | Append-only MEM-E; corrections create new records with supersession (EC-006/015) | 006, 015 |
| TH-03 | Knowledge contamination | Simulated/unvalidated content reaches ACCEPTED_WITHIN_SCOPE | State machine rejects illegal transitions; quarantine is a state not a bypass (T3) | 016, 019 |
| TH-04 | Unauthorised execution | Recommendation triggers state mutation directly | Decision/execution separation; execution requires authorisation record (T4) | 034 |
| TH-05 | Audit truncation | Supersession/deletion erases lineage | Lineage never truncated; tombstones preserve deletion fact (T6) | 015, 024 |
| TH-06 | Cross-class leakage | Direct storage join bypasses governance | No cross-class joins; interface-only access with caller identity (T5) | 034 |
| TH-07 | Duplicate registration | Two records claim same ID | CI uniqueness check (T9); runtime rejects duplicates | 033 |
| TH-08 | Ungated operation | Capability operates without passed gate | Gate-mapping check blocks operation; halt on violation (T10) | 030, 036 |
| TH-09 | Context detachment | Output reused as domain-independent truth | Context inheritance enforced; reuse without context fails (T8) | 010 |
| TH-10 | Reproducibility loss | Run record missing reproduction fields | Field-completeness validation at write (T7) | 020 |
| TH-11 | Identity spoofing | Caller claims another owner's identity | Every interface call carries caller identity; writes rejected without it (EC-024) | 024 |
| TH-12 | Secrets exposure | Keys/tokens in records or logs | No secrets in registry/audit content; CI scan; .env never committed | 022 |

## 3. AI-specific threats (spec-implied)

| ID | Threat | Control |
|---|---|---|
| AI-01 | Model output laundered as observed knowledge | SIMULATED marker + MEM-M isolation + retrieval-by-scope exclusion (EC-019) |
| AI-02 | Confidence inflation across stages | Confidence carried immutably; no stage may raise it without a validation record |
| AI-03 | Training-data provenance loss | Model memory records training-data refs; provenance chain required (EC-020) |
| AI-04 | Autonomous over-reach | Autonomous restraint principle (LAW-028); execution requires authorisation (TH-04) |

## 4. Out of scope (pilot)

- Network perimeter / firewall (single-node, no exposed services in pilot).
- Multi-tenant isolation (single domain in pilot; second tenant is P9).
- Physical security.
- Full data-protection law compliance (counsel dependency, plan/11 §4).

## 5. Verification mapping

Every control above maps to a pilot test (plan/10) or a CI check (scripts/validate_registries.py).
G12 passes only when: this model is reviewed by the external security reviewer AND every
TH/AI control has a passing test or CI check. Until then G12 = NOT_ASSESSED.
