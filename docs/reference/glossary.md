# Glossary

Authoritative definitions for UCIES Ω∞ Constitutional Governance Framework terminology.

---

## A

### A0–A7 Authority Levels
Seven-tier authority hierarchy governing who can perform what actions:
- **A0** — Observer: Read-only access to assessment reports
- **A1** — Contributor: Submit evidence, trigger assessments
- **A2** — Analyst: Execute assessments, write evidence packages
- **A3** — Reviewer: Approve/conditional pass/remediate assessments
- **A4** — Lead Reviewer: Recommend constitutional decisions (highest operational authority)
- **A5** — Constitutional Officer: Lift constitutional halts, approve remediation
- **A6** — Governance Board: Policy changes, constitutional amendments
- **A7** — Constitutional Authority: Final arbiter, emergency powers

### Assessment
A complete CACA (Constitutional Assessment & Compliance Audit) evaluation run across applicable gates, producing an evidence package and governance decision.

### Assessment Type
Classification of assessment scope:
- **FULL** — All 16 gates (G1–G16)
- **TARGETED** — Specific gate subset
- **RAPID** — 8 critical gates (G1, G5, G6, G7, G11, G14, G15, G16)
- **DOMAIN** — Single domain gates
- **REMEDIATION** — Verification of remediation plan

---

## C

### CACA
**Constitutional Assessment & Compliance Audit** — The 16-gate evaluation pipeline enforcing UCIES constitutional laws.

### Conditional Pass
A gate outcome allowing provisional progression with a time-bound remediation plan (LAW-034). Requires reviewer approval and automatic re-evaluation at deadline.

### Constitutional Halt
Global suspension of all operations triggered by critical gate failure (LAW-030). Requires A5+ review to lift (LAW-036).

### Constitutional Law
One of 36 immutable laws (LAW-001 through LAW-036). 15 have mechanism enforcement; 21 are principle-only.

### Cross-Domain Contamination
Improper mixing of knowledge between domains without proper provenance tracking, violating LAW-016.

---

## D

### Domain
Logical partition of knowledge with independent gate evaluation. Domains have separate evidence chains and review workflows.

---

## E

### Epistemic Status
One of 14 classifications describing the epistemic standing of a knowledge claim:
1. `AXIOMATIC` — Self-evident foundation
2. `EMPIRICAL` — Observed/measured
3. `DERIVED` — Inferred from evidence
4. `SPECULATIVE` — Hypothesis
5. `CONJECTURAL` — Weak hypothesis
6. `ASSUMED` — Taken as given
7. `CONVENTIONAL` — Agreed standard
8. `PROVISIONAL` — Temporarily accepted
9. `CONTESTED` — Under dispute
10. `DEPRECATED` — Superseded
11. `FALSIFIED` — Proven false
12. `UNKNOWABLE` — Cannot be determined
12. `UNDEFINED` — Not yet classified
14. `RETRACTED` — Withdrawn

### Evidence Package
Cryptographically signed, immutable artifact containing all gate evaluations, evidence references, and governance metadata for an assessment.

---

## G

### Gate (G1–G16)
One of 16 evaluation checkpoints in the CACA pipeline:

| Gate | Name | Law(s) |
|------|------|--------|
| G1 | Provenance Chain Integrity | LAW-001, LAW-002 |
| G2 | Cross-Domain Consistency | LAW-016 |
| G3 | Reproducibility | LAW-003, LAW-004 |
| G4 | Falsifiability | LAW-005, LAW-006 |
| G5 | Epistemic Integrity | LAW-007, LAW-008 |
| G6 | Minimum Evidence Threshold | LAW-009, LAW-010 |
| G7 | Audit Trail Completeness | LAW-011, LAW-012 |
| G8 | Cross-Domain Coherence | LAW-013, LAW-014 |
| G9 | Context Preservation | LAW-015 |
| G10 | Domain/Scope Enforcement | LAW-016 |
| G11 | Knowledge State Validation | LAW-017, LAW-018 |
| G12 | Uncertainty Quantification | LAW-019, LAW-020 |
| G13 | Temporal Consistency | LAW-021, LAW-022 |
| G14 | Evidence Sufficiency | LAW-023, LAW-024 |
| G15 | Governance Compliance | LAW-025, LAW-026 |
| G16 | Constitutional Alignment | LAW-027, LAW-028 |

### Governed Interface
API/cli/SDK layer that enforces constitutional laws at every entry point before operations reach storage or compute.

---

## K

### Knowledge State
One of 13 lifecycle states for knowledge artifacts:
1. `INGESTED` — Raw input received
2. `VALIDATED` — Schema/format valid
3. `ENRICHED` — Metadata added
4. `EVIDENCE_LINKED` — Provenance established
5. `GATE_EVALUATED` — CACA gates run
6. `REVIEW_PENDING` — Awaiting reviewer
7. `REVIEW_APPROVED` — Reviewer passed
8. `CONDITIONAL_PASS` — Time-bound pass
9. `REMEDIATION_PENDING` — Fix in progress
10. `REMEDIATED` — Fix verified
11. `PUBLISHED` — Immutable record
12. `ARCHIVED` — Retention active
13. `RETRACTED` — Withdrawn

---

## L

### LAW-XXX
Constitutional law identifier (LAW-001 through LAW-036). Always uppercase with three-digit zero-padded number.

---

## M

### Memory Class (MEM-X)
Seven append-only SQLite stores with distinct retention and encryption:

| Class | Code | Purpose | Retention |
|-------|------|---------|-----------|
| Working | MEM-W | Ephemeral session data | Session only |
| Evidence | MEM-E | Immutable evidence records | 7 years |
| Knowledge | MEM-K | Validated knowledge artifacts | 10 years |
| Models | MEM-M | Trained model artifacts | 5 years |
| Processes | MEM-P | Assessment/process logs | 3 years |
| Decisions | MEM-D | Governance decisions, identity | Permanent |
| Domain | MEM-U | Domain-specific data | 1 year |

### MEM-D (Decisions)
Permanent storage for governance decisions, review records, remediation plans, and identity registry. Never purged.

### MEM-E (Evidence)
Immutable evidence chain storage. Append-only, cryptographically linked.

### MEM-K (Knowledge)
Validated, gate-evaluated knowledge artifacts with full provenance.

### MEM-M (Models)
Model artifacts, weights, and training provenance.

### MEM-P (Processes)
Assessment execution logs, gate evaluations, orchestrator traces.

### MEM-U (Domain)
Domain-scoped data with independent retention.

### MEM-W (Working)
Transient session data, cleared on session end.

---

## O

### Orchestrator
The CACA pipeline coordinator managing gate execution order, parallelization, evidence collection, and package assembly.

---

## P

### Provenance Chain
Cryptographically linked chain of evidence from source through every transformation, required by LAW-001/LAW-002.

---

## R

### Remediation Plan
Time-bound corrective action plan for conditional pass (LAW-034). Contains: root cause, actions, deadline, verifier, approval chain.

### Review Workflow
Governed process: assessment → evidence package → reviewer assignment → evaluation → decision (PASS/CONDITIONAL/REMEDIATE/REJECT) → publication.

---

## U

### UJIS
**Universal Jurisdictional Integration System** — Cross-system governance interoperability protocol (ISS-021). Stub implementation in UCIES.

---

## Versioning

| Term | Format |
|------|--------|
| Framework Version | `Ω∞.<major>.<minor>` (e.g., Ω∞.1.0) |
| API Version | `v<major>` in path (e.g., `/api/v1`) |
| Schema Version | Semantic version in `x-ucies-schema-version` header |
| Evidence Package | ISO 8601 timestamp + assessment ID |