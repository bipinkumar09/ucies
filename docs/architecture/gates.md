# CACA Gates Reference

All 16 Constitutional Assessment and Compliance Assurance (CACA) Gates.

## Gate Overview

| Gate | Name | Laws | Critical | Description |
|------|------|------|----------|-------------|
| G1 | Provenance Chain | LAW-001,002,003 | ✓ | Evidence lineage integrity |
| G2 | Cross-Domain Consistency | LAW-004,005 | ✓ | Domain alignment validation |
| G3 | Reproducibility | LAW-006,007 | ✓ | Computational reproducibility |
| G4 | Falsifiability | LAW-008,009 | | Testability verification |
| G5 | Epistemic Integrity | LAW-010,011 | ✓ | Status validity & propagation |
| G6 | Minimum Evidence | LAW-012,013 | ✓ | Evidence threshold check |
| G7 | Audit Trail | LAW-014,015 | ✓ | Accountability completeness |
| G8 | Cross-Domain Coherence | LAW-016,017 | ✓ | Import validation |
| G9 | Context Preservation | LAW-018,019 | ✓ | Context fidelity |
| G10 | Domain/Scope Enforcement | LAW-020,021 | ✓ | Boundary compliance |
| G11 | Knowledge State | LAW-022,023 | ✓ | State machine compliance |
| G12 | Uncertainty Quantification | LAW-024,025 | | Uncertainty bounds |
| G13 | Temporal Consistency | LAW-026,027 | | Time-order validation |
| G14 | Evidence Sufficiency | LAW-028,029 | ✓ | Gap analysis |
| G15 | Governance Compliance | LAW-030,031 | ✓ | Halt & review enforcement |
| G16 | Constitutional Alignment | LAW-032,033 | ✓ | Overall constitutional compliance |

---

## Gate Details

### G1: Provenance Chain
**Laws**: LAW-001, LAW-002, LAW-003  
**Critical**: Yes  
**Input**: Evidence items with hashes  
**Output**: Provenance graph validation  
**Logic**:
1. Verify all evidence has SHA-256 hash
2. Validate Merkle tree integrity
3. Check immutable identity registry (LAW-002)
4. Verify sovereign purpose declaration (LAW-001)
5. Confirm epistemic status on all claims (LAW-003)

**Failure Modes**:
- Missing evidence hash → `HASH_MISSING`
- Merkle proof failure → `INTEGRITY_FAILURE`
- Identity mismatch → `IDENTITY_BREACH`
- Purpose violation → `PURPOSE_VIOLATION`

---

### G2: Cross-Domain Consistency
**Laws**: LAW-004, LAW-005  
**Critical**: Yes  
**Input**: Cross-domain references  
**Output**: Consistency report  
**Logic**:
1. Extract all cross-domain concept references
2. Compare definitions across domains
3. Validate epistemic status propagation (LAW-004)
4. Check for status upgrades without evidence (LAW-005)

**Failure Modes**:
- Definition drift → `DEFINITION_DRIFT`
- Status inconsistency → `STATUS_MISMATCH`
- Illegal upgrade → `ILLEGAL_UPGRADE`

---

### G3: Reproducibility
**Laws**: LAW-006, LAW-007  
**Critical**: Yes  
**Input**: Computation specification + environment  
**Output**: Reproduction result  
**Logic**:
1. Pin execution environment (versions, seeds, config)
2. Execute in isolated sandbox
3. Compare outputs bit-for-bit
4. Verify evidence integrity (LAW-006)

**Failure Modes**:
- Environment drift → `ENV_DRIFT`
- Non-deterministic output → `NON_DETERMINISTIC`
- Evidence corruption → `EVIDENCE_CORRUPT`

---

### G4: Falsifiability
**Laws**: LAW-008, LAW-009  
**Critical**: No  
**Input**: Testable claims with falsification criteria  
**Output**: Falsifiability assessment  
**Logic**:
1. Verify falsification criteria specified
2. Check counter-evidence tracking (LAW-009)
3. Evaluate testability score

**Failure Modes**:
- No falsification criteria → `UNFALSIFIABLE`
- Counter-evidence ignored → `COUNTER_EVIDENCE_IGNORED`

---

### G5: Epistemic Integrity
**Laws**: LAW-010, LAW-011  
**Critical**: Yes  
**Input**: Knowledge claims with statuses  
**Output**: Integrity validation  
**Logic**:
1. Verify all claims have valid epistemic status (14 statuses)
2. Check status propagation rules (LAW-010)
3. Validate no hidden assumptions (LAW-011)
4. Enforce no false completeness (LAW-019)
5. Check canonical uniqueness (LAW-032)

**Failure Modes**:
- Invalid status → `INVALID_STATUS`
- Propagation violation → `PROPAGATION_VIOLATION`
- Hidden assumption → `HIDDEN_ASSUMPTION`
- False completeness → `FALSE_COMPLETENESS`
- Duplicate canonical → `DUPLICATE_CANONICAL`

---

### G6: Minimum Evidence
**Laws**: LAW-012, LAW-013  
**Critical**: Yes  
**Input**: Claim + evidence set  
**Output**: Sufficiency verdict  
**Logic**:
1. Count evidence items per claim
2. Compare against threshold for epistemic status (LAW-012)
3. Run gap analysis (LAW-013)

**Thresholds**:
| Status | Minimum Evidence |
|--------|------------------|
| asserted | 1 |
| inferred | 2 |
| hypothesized | 3 |
| simulated | 2 |
| observed | 1 |
| measured | 1 |
| computed | 1 |
| derived | 2 |
| projected | 3 |
| extrapolated | 3 |
| interpolated | 2 |
| hallucinated | 0 |
| unknown | 0 |

**Failure Modes**:
- Below threshold → `INSUFFICIENT_EVIDENCE`
- Evidence gaps → `EVIDENCE_GAPS`

---

### G7: Audit Trail
**Laws**: LAW-014, LAW-015  
**Critical**: Yes  
**Input**: Operation logs  
**Output**: Audit completeness  
**Logic**:
1. Verify append-only audit log (LAW-014)
2. Check supersession links (LAW-015)
3. Validate responsibility separation (LAW-028)
4. Confirm escalation path exists (LAW-029)

**Failure Modes**:
- Log gap → `AUDIT_GAP`
- Missing supersession → `MISSING_SUPERSESSION`
- Role violation → `ROLE_VIOLATION`
- No escalation → `NO_ESCALATION_PATH`

---

### G8: Cross-Domain Coherence
**Laws**: LAW-016, LAW-017  
**Critical**: Yes  
**Input**: Domain knowledge imports  
**Output**: Coherence validation  
**Logic**:
1. Run contamination check on imports (LAW-016)
2. Verify knowledge provenance (LAW-017)
3. Validate domain boundary enforcement (LAW-020)

**Failure Modes**:
- Contamination detected → `CONTAMINATION_DETECTED`
- Provenance broken → `PROVENANCE_BROKEN`
- Boundary violation → `BOUNDARY_VIOLATION`

---

### G9: Context Preservation
**Laws**: LAW-018, LAW-019  
**Critical**: Yes  
**Input**: Knowledge with context snapshots  
**Output**: Context fidelity score  
**Logic**:
1. Verify context snapshots present (LAW-018)
2. Check no false completeness (LAW-019)
3. Validate scope limitation (LAW-021)

**Failure Modes**:
- Context missing → `CONTEXT_MISSING`
- Scope exceeded → `SCOPE_EXCEEDED`

---

### G10: Domain/Scope Enforcement
**Laws**: LAW-020, LAW-021  
**Critical**: Yes  
**Input**: Operation with caller identity  
**Output**: Boundary compliance  
**Logic**:
1. Extract caller scope from identity (LAW-024)
2. Verify operation within declared scope (LAW-021)
3. Check domain boundary enforcement (LAW-020)
4. Validate supersession links (LAW-015)

**Failure Modes**:
- Scope exceeded → `SCOPE_EXCEEDED`
- Cross-domain without gate → `UNAUTHORIZED_CROSS_DOMAIN`

---

### G11: Knowledge State
**Laws**: LAW-022, LAW-023  
**Critical**: Yes  
**Input**: Knowledge items with states  
**Output**: State machine compliance  
**Logic**:
1. Verify state is one of 13 valid states
2. Check transition legality (LAW-014)
3. Validate cross-domain consistency (LAW-022)
4. Enforce domain isolation (LAW-023)

**Failure Modes**:
- Invalid state → `INVALID_STATE`
- Illegal transition → `ILLEGAL_TRANSITION`
- Cross-domain inconsistency → `INCONSISTENT`
- Isolation breach → `ISOLATION_BREACH`

---

### G12: Uncertainty Quantification
**Laws**: LAW-024, LAW-025  
**Critical**: No  
**Input**: Claims with uncertainty bounds  
**Output**: Uncertainty validation  
**Logic**:
1. Verify uncertainty bounds specified
2. Check bounds are well-formed
3. Validate propagation through derivations

**Failure Modes**:
- Missing bounds → `NO_UNCERTAINTY`
- Malformed bounds → `MALFORMED_BOUNDS`
- Propagation error → `PROPAGATION_ERROR`

---

### G13: Temporal Consistency
**Laws**: LAW-026, LAW-027  
**Critical**: No  
**Input**: Time-ordered operations  
**Output**: Temporal validity  
**Logic**:
1. Verify chronological ordering
2. Check retention policies (LAW-035)
3. Validate no future-dating

**Failure Modes**:
- Order violation → `TEMPORAL_ORDER_VIOLATION`
- Retention violation → `RETENTION_VIOLATION`
- Future-dated → `FUTURE_DATED`

---

### G14: Evidence Sufficiency
**Laws**: LAW-028, LAW-029  
**Critical**: Yes  
**Input**: Complete evidence package  
**Output**: Sufficiency verdict  
**Logic**:
1. Aggregate all evidence for assessment
2. Check collective sufficiency (LAW-013)
3. Verify responsibility separation (LAW-028)
4. Confirm escalation path (LAW-029)

**Failure Modes**:
- Collective insufficiency → `COLLECTIVE_INSUFFICIENCY`
- Role violation → `ROLE_VIOLATION`

---

### G15: Governance Compliance
**Laws**: LAW-030, LAW-031  
**Critical**: Yes  
**Input**: Assessment result + halt state  
**Output**: Compliance verdict  
**Logic**:
1. Check critical gate failures
2. If critical failure → trigger constitutional halt (LAW-030)
3. Verify halt transparency (LAW-031)
4. Enforce review requirement (LAW-036)

**Critical Gates**: G1, G5, G6, G7, G11, G14, G15, G16

**Failure Modes**:
- Constitutional halt → `CONSTITUTIONAL_HALT`
- Halt not transparent → `HALT_OPAQUE`
- Review bypassed → `REVIEW_BYPASSED`

---

### G16: Constitutional Alignment
**Laws**: LAW-032, LAW-033  
**Critical**: Yes  
**Input**: Full assessment result  
**Output**: Alignment verdict  
**Logic**:
1. Verify canonical uniqueness (LAW-032)
2. Check assessment supremacy (LAW-033)
3. Validate all laws satisfied
4. Confirm memory class isolation (LAW-034)

**Failure Modes**:
- Canonical violation → `CANONICAL_VIOLATION`
- Supremacy violation → `SUPREMACY_VIOLATION`
- Law violation → `LAW_VIOLATION`
- Isolation breach → `ISOLATION_BREACH`

---

## Gate Evaluation Flow

```
┌─────────────────────────────────────────────────────────────┐
│                    Assessment Request                       │
└─────────────────────────┬───────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────────┐
│              Governed Interface Layer                       │
│  • Caller Identity (LAW-024)                                │
│  • Constitutional Halt Check (LAW-030/031)                 │
│  • Authority Level Validation (LAW-025)                    │
└─────────────────────────┬───────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────────┐
│              Gate Evaluation Engine (Parallel)              │
│  ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐  │
│  │ G1  │ │ G2  │ │ G3  │ │ G4  │ │ G5  │ │ G6  │ │ G7  │  │
│  └─────┘ └─────┘ └─────┘ └─────┘ └─────┘ └─────┘ └─────┘  │
│  ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐  │
│  │ G8  │ │ G9  │ │ G10 │ │ G11 │ │ G12 │ │ G13 │ │ G14 │  │
│  └─────┘ └─────┘ └─────┘ └─────┘ └─────┘ └─────┘ └─────┘  │
│  ┌─────┐ ┌─────┐                                           │
│  │ G15 │ │ G16 │                                           │
│  └─────┘ └─────┘                                           │
└─────────────────────────┬───────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────────┐
│              Results Aggregation                            │
│  • Overall PASS/FAIL                                        │
│  • Critical gate failures → Constitutional Halt            │
│  • Review requirement determination                        │
└─────────────────────────┬───────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────────┐
│              Post-Assessment Actions                        │
│  • Evidence Package Creation (G1, G14)                     │
│  • Report Generation (G7)                                   │
│  • Review Workflow (G7, G15)                                │
│  • Conditional Pass (G15)                                   │
│  • Remediation Plan (G15)                                   │
└─────────────────────────────────────────────────────────────┘
```

---

## Gate Registry Configuration

Gates are configured in `registry/gates.yaml`:

```yaml
gates:
  G1:
    name: "Provenance Chain"
    laws: ["LAW-001", "LAW-002", "LAW-003"]
    critical: true
    timeout_seconds: 30
    weight: 1.0
  # ... (all 16 gates)
```

---

## Metrics

Each gate emits Prometheus metrics:

| Metric | Type | Labels |
|--------|------|--------|
| `ucies_gate_evaluations_total` | Counter | `gate_id`, `result` |
| `ucies_gate_evaluation_duration_seconds` | Histogram | `gate_id` |
| `ucies_gate_failures_total` | Counter | `gate_id`, `failure_mode` |
