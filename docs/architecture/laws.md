# Constitutional Laws Reference

All 36 Constitutional Laws of UCIES Ω∞ Constitutional Governance Framework.

## Law Categories

| Category | Laws | Count |
|----------|------|-------|
| **Sovereignty & Identity** | LAW-001, LAW-002 | 2 |
| **Epistemic Integrity** | LAW-003–LAW-013 | 11 |
| **Knowledge & State** | LAW-014–LAW-019 | 6 |
| **Domain & Scope** | LAW-020–LAW-023 | 4 |
| **Accountability & Governance** | LAW-024–LAW-036 | 13 |

---

## Sovereignty & Identity

### LAW-001: Sovereign Purpose
**Statement**: Every intelligence system must declare and serve a sovereign purpose that cannot be overridden by external directives.

**Gate Mapping**: G1, G16  
**Enforcement**: Purpose declaration required at system initialization. Violations trigger constitutional halt (LAW-030).

### LAW-002: Identity Continuity
**Statement**: System identity must persist across restarts, deployments, and architectural changes.

**Gate Mapping**: G1, G16  
**Enforcement**: Immutable identity registry. Identity changes require A6+ approval.

---

## Epistemic Integrity

### LAW-003: Epistemic Status Declaration
**Statement**: Every knowledge claim must carry an explicit epistemic status from the 14-status taxonomy.

**Gate Mapping**: G5  
**Statuses**: `asserted`, `inferred`, `hypothesized`, `simulated`, `remembered`, `observed`, `measured`, `computed`, `derived`, `projected`, `extrapolated`, `interpolated`, `hallucinated`, `unknown`

### LAW-004: Epistemic Status Propagation
**Statement**: Derived claims inherit the weakest epistemic status in their dependency chain.

**Gate Mapping**: G5  
**Enforcement**: Automatic propagation at evaluation time.

### LAW-005: Epistemic Status Immutability
**Statement**: Once recorded, an epistemic status cannot be upgraded without new evidence.

**Gate Mapping**: G5  
**Enforcement**: Append-only evidence store (MEM-E).

### LAW-006: Evidence Integrity
**Statement**: All evidence must be cryptographically hashed and stored append-only.

**Gate Mapping**: G1, G14  
**Enforcement**: SHA-256 hashing, Merkle tree integrity proofs.

### LAW-007: Reproducibility Mandate
**Statement**: Every computational result must be reproducible from its evidence package.

**Gate Mapping**: G3  
**Enforcement**: Deterministic execution, environment pinning, seed recording.

### LAW-008: Falsifiability Requirement
**Statement**: Every testable claim must specify conditions under which it would be falsified.

**Gate Mapping**: G4  
**Enforcement**: Falsification criteria required in evidence packages.

### LAW-009: Counter-Evidence Tracking
**Statement**: Evidence contradicting a claim must be tracked and accessible.

**Gate Mapping**: G4  
**Enforcement**: Counter-evidence links in MEM-E.

### LAW-010: Context Independence
**Statement**: Knowledge must be evaluatable independent of the context that produced it.

**Gate Mapping**: G2, G10  
**Enforcement**: Self-contained evidence packages with full provenance.

### LAW-011: No Hidden Assumptions
**Statement**: All assumptions must be explicit and versioned.

**Gate Mapping**: G5  
**Enforcement**: Assumption registry in MEM-K.

### LAW-012: Minimum Evidence Threshold
**Statement**: Claims require minimum evidence proportional to their epistemic status.

**Gate Mapping**: G6  
**Thresholds**: `asserted`=1, `inferred`=2, `hypothesized`=3, `simulated`=2, `observed`=1, `measured`=1, `computed`=1, `derived`=2, `projected`=3, `extrapolated`=3, `interpolated`=2, `hallucinated`=0, `unknown`=0

### LAW-013: Evidence Sufficiency
**Statement**: Evidence must collectively support the claim without gaps.

**Gate Mapping**: G14  
**Enforcement**: Gap analysis in gate evaluation.

---

## Knowledge & State

### LAW-014: Knowledge State Machine
**Statement**: Knowledge progresses through exactly 13 states with legal transitions only.

**Gate Mapping**: G11  
**States**: `DRAFT`, `PROPOSED`, `VALIDATING`, `VALIDATED`, `PUBLISHED`, `SUPERSEDED`, `DEPRECATED`, `RETRACTED`, `QUARANTINED`, `ARCHIVED`, `EXTERNAL`, `INTERNAL`, `SYNTHETIC`

**Legal Transitions**:
```
DRAFT → PROPOSED
PROPOSED → VALIDATING
VALIDATING → VALIDATED | QUARANTINED
VALIDATED → PUBLISHED | SUPERSEDED
PUBLISHED → SUPERSEDED | DEPRECATED | RETRACTED
SUPERSEDED → ARCHIVED
DEPRECATED → ARCHIVED
RETRACTED → ARCHIVED
QUARANTINED → RETRACTED | VALIDATING
ARCHIVED → (terminal)
EXTERNAL → INTERNAL
INTERNAL → EXTERNAL
SYNTHETIC → INTERNAL
```

### LAW-015: Supersession Links
**Statement**: Every supersession must link to its predecessor with reason.

**Gate Mapping**: G10  
**Enforcement**: Supersession chain in MEM-M.

### LAW-016: Contamination Check
**Statement**: Cross-domain knowledge imports require contamination validation.

**Gate Mapping**: G11  
**Enforcement**: G8/G9 validation before MEM-U → MEM-K import.

### LAW-017: Knowledge Provenance
**Statement**: Full lineage from raw evidence to published knowledge.

**Gate Mapping**: G1, G11  
**Enforcement**: Provenance graph in MEM-K.

### LAW-018: Context Preservation
**Statement**: Original context must be preserved with knowledge.

**Gate Mapping**: G9  
**Enforcement**: Context snapshots in evidence packages.

### LAW-019: No False Completeness
**Statement**: Absence of evidence is not evidence of absence.

**Gate Mapping**: G5  
**Enforcement**: Explicit unknown status, no silent defaults.

---

## Domain & Scope

### LAW-020: Domain Boundary Enforcement
**Statement**: Operations must not cross domain boundaries without explicit gate validation.

**Gate Mapping**: G10  
**Enforcement**: Domain-scoped memory classes (MEM-U).

### LAW-021: Scope Limitation
**Statement**: Authority is limited to declared scope.

**Gate Mapping**: G10  
**Enforcement**: Scope claims in caller identity.

### LAW-022: Cross-Domain Consistency
**Statement**: Shared concepts across domains must be consistent.

**Gate Mapping**: G2, G8  
**Enforcement**: Cross-domain validator (G8).

### LAW-023: Domain Knowledge Isolation
**Statement**: Domain knowledge (MEM-U) cannot directly influence core knowledge (MEM-K).

**Gate Mapping**: G2, G8, G9  
**Enforcement**: Physical isolation, separate PVCs, import gates.

---

## Accountability & Governance

### LAW-024: Caller Identity
**Statement**: Every operation must identify its caller with authority level.

**Gate Mapping**: All gates  
**Enforcement**: `X-Caller-Identity` header mandatory. Format: `identity:authority:scope`

### LAW-025: Authority Levels
**Statement**: Seven authority levels A0–A7 with defined capabilities.

**Gate Mapping**: All gates  
**Levels**:
| Level | Title | Capabilities |
|-------|-------|--------------|
| A0 | Observer | Read-only access |
| A1 | Operator | Execute assessments |
| A2 | Analyst | Create evidence, manage knowledge |
| A3 | Engineer | Modify processes, models |
| A4 | Steward | Approve recommendations (ceiling) |
| A5 | Governor | Lift constitutional halts |
| A6 | Architect | Modify laws, gates, ontology |
| A7 | Sovereign | Constitutional amendment |

### LAW-026: Audit Trail
**Statement**: All operations must produce immutable audit records.

**Gate Mapping**: G7  
**Enforcement**: Append-only audit log in MEM-D.

### LAW-027: Decision Authority Ceiling
**Statement**: A4 is the maximum authority for recommendations.

**Gate Mapping**: G7, G15  
**Enforcement**: A5+ required for binding decisions.

### LAW-028: Responsibility Separation
**Statement**: Proposer, validator, and decider must be distinct roles.

**Gate Mapping**: G7  
**Enforcement**: Workflow engine enforces role separation.

### LAW-029: Escalation Path
**Statement**: Every decision path must have defined escalation.

**Gate Mapping**: G7, G15  
**Enforcement**: Escalation matrix in workflow engine.

### LAW-030: Constitutional Halt
**Statement**: Critical gate failures trigger immediate global halt.

**Gate Mapping**: G15  
**Critical Gates**: G1, G5, G6, G7, G11, G14, G15, G16  
**Effect**: All operations return 503. Only A5+ review can lift.

### LAW-031: Halt Transparency
**Statement**: Halt state must be visible to all callers.

**Gate Mapping**: G15  
**Enforcement**: `/health/ready` returns halt status, `X-Constitutional-Halt` header.

### LAW-032: Canonical Uniqueness
**Statement**: One canonical version per knowledge item per scope.

**Gate Mapping**: G5  
**Enforcement**: Deduplication in MEM-K with scope keys.

### LAW-033: Assessment Supremacy
**Statement**: Assessment results supersede all prior state.

**Gate Mapping**: G15  
**Enforcement**: Assessment results written atomically.

### LAW-034: Memory Class Isolation
**Statement**: The 7 memory classes are physically and logically isolated.

**Gate Mapping**: All  
**Classes**: MEM-W, MEM-E, MEM-K, MEM-M, MEM-D, MEM-P, MEM-U  
**Enforcement**: Separate SQLite databases, separate PVCs, no cross-class transactions.

### LAW-035: Retention Enforcement
**Statement**: Retention policies are mandatory and non-waivable.

**Gate Mapping**: G13  
**Policies**: Evidence=7y, Knowledge=10y, Decisions=permanent, Models=5y, Processes=3y, Domain=1y, Working=session

### LAW-036: Review Supremacy
**Statement**: A5+ review can lift constitutional halt; A6+ can amend laws.

**Gate Mapping**: G15  
**Review Types**: `CONSTITUTIONAL` (A7), `HIGH` (A6), `STANDARD` (A5)  
**Decisions**: `APPROVE`, `CONDITIONAL_PASS`, `REJECT`, `ESCALATE`

---

## Quick Reference Matrix

| Law | Gate | Severity | Auto-Enforced |
|-----|------|----------|---------------|
| LAW-001 | G1, G16 | CRITICAL | ✓ |
| LAW-002 | G1, G16 | CRITICAL | ✓ |
| LAW-003 | G5 | CRITICAL | ✓ |
| LAW-004 | G5 | CRITICAL | ✓ |
| LAW-005 | G5 | HIGH | ✓ |
| LAW-006 | G1, G14 | CRITICAL | ✓ |
| LAW-007 | G3 | HIGH | ✓ |
| LAW-008 | G4 | HIGH | ✓ |
| LAW-009 | G4 | MEDIUM | ✓ |
| LAW-010 | G2, G10 | HIGH | ✓ |
| LAW-011 | G5 | MEDIUM | ✓ |
| LAW-012 | G6 | HIGH | ✓ |
| LAW-013 | G14 | HIGH | ✓ |
| LAW-014 | G11 | CRITICAL | ✓ |
| LAW-015 | G10 | HIGH | ✓ |
| LAW-016 | G11 | HIGH | ✓ |
| LAW-017 | G1, G11 | HIGH | ✓ |
| LAW-018 | G9 | MEDIUM | ✓ |
| LAW-019 | G5 | HIGH | ✓ |
| LAW-020 | G10 | HIGH | ✓ |
| LAW-021 | G10 | MEDIUM | ✓ |
| LAW-022 | G2, G8 | HIGH | ✓ |
| LAW-023 | G2, G8, G9 | CRITICAL | ✓ |
| LAW-024 | All | CRITICAL | ✓ |
| LAW-025 | All | CRITICAL | ✓ |
| LAW-026 | G7 | HIGH | ✓ |
| LAW-027 | G7, G15 | CRITICAL | ✓ |
| LAW-028 | G7 | HIGH | ✓ |
| LAW-029 | G7, G15 | HIGH | ✓ |
| LAW-030 | G15 | CRITICAL | ✓ |
| LAW-031 | G15 | HIGH | ✓ |
| LAW-032 | G5 | HIGH | ✓ |
| LAW-033 | G15 | CRITICAL | ✓ |
| LAW-034 | All | CRITICAL | ✓ |
| LAW-035 | G13 | HIGH | ✓ |
| LAW-036 | G15 | CRITICAL | ✓ |
