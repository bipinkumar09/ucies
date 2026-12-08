# Runbook: Gate Failure Remediation

**Severity**: P1 (Critical Gate) / P2 (Non-Critical Gate)
**Escalation**: A3+ for critical, A2+ for non-critical
**Runbook ID**: RB-GATE-FAIL-001

---

## Overview

Gate failures in the CACA pipeline require different responses based on gate criticality:

| Gate | Critical? | Halt? | Response |
|------|-----------|-------|----------|
| G1, G5, G6, G7, G11, G14, G15, G16 | Yes | Yes (LAW-030) | [Constitutional Halt Runbook](constitutional-halt.md) |
| G2, G3, G4, G8, G9, G10, G12, G13 | No | No | This runbook |

---

## Detection

### Alerts
```promql
# Critical gate failure rate
rate(ucies_gate_evaluations_total{result="failed",gate_id=~"G1|G5|G6|G7|G11|G14|G15|G16"}[5m]) > 0.05

# Non-critical gate failure rate
rate(ucies_gate_evaluations_total{result="failed",gate_id=~"G2|G3|G4|G8|G9|G10|G12|G13"}[15m]) > 0.1

# Specific gate failure
ucies_gate_evaluations_total{gate_id="G3",result="failed"} > 0
```

### Manual Check
```bash
# Get assessment with failed gates
ucies assessment get assess-abc123 --gates

# Gate-specific details
ucies gate evaluate G3 --assessment assess-abc123 --verbose
```

---

## Triage (0–30 minutes)

### 1. Identify Failed Gate(s)
```bash
# List all failed gates for assessment
ucies assessment get assess-abc123 --gates --failed-only
```

### 2. Classify Failure Type
| Failure Type | Indicators | Typical Cause |
|--------------|------------|---------------|
| **Transient** | Single occurrence, retries succeed | Network blip, resource contention |
| **Data Issue** | Consistent failure, specific evidence | Missing/invalid evidence, schema drift |
| **Code Bug** | Consistent failure, all assessments | Gate logic error, dependency issue |
| **Config Issue** | New deployments, specific env | Wrong thresholds, missing config |
| **Constitutional** | Critical gate, evidence chain issue | Real violation, requires halt response |

### 3. Check Assessment Type Impact
- **FULL**: All gates must pass (or conditional pass)
- **RAPID**: Only critical gates run — non-critical skipped
- **TARGETED**: Only specified gates — adjust scope if needed
- **REMEDIATION**: Verification of specific remediation

---

## Remediation by Gate

### G2: Cross-Domain Consistency
**Laws**: LAW-016
**Common Causes**: Domain knowledge contradiction, unauthorized transfer
**Remediation**:
1. Check `domain_transfers` table for recent transfers
2. Run contamination detector: `ucies domain scan-contamination`
3. If unauthorized: quarantine knowledge, notify A5
4. If authorized but failing: coordinate domain owners for alignment

### G3: Reproducibility
**Laws**: LAW-003, LAW-004
**Common Causes**: Non-deterministic code, environment drift, missing seeds
**Remediation**:
1. Check `reproducibility_seeds` in evidence package
2. Re-run in clean environment: `ucies assessment rerun --clean`
3. Pin dependencies, set random seeds
4. Document non-determinism if inherent (quantum, etc.)

### G4: Falsifiability
**Laws**: LAW-005, LAW-006
**Common Causes**: Unfalsifiable claims, missing null hypothesis
**Remediation**:
1. Review knowledge epistemic status — must not be AXIOMATIC without proof
2. Add falsification criteria to evidence package
3. If genuinely unfalsifiable: mark SPECULATIVE/CONJECTURAL

### G8: Cross-Domain Coherence
**Laws**: LAW-013, LAW-014
**Common Causes**: Domain model drift, schema mismatch
**Remediation**:
1. Compare domain schemas: `ucies domain diff-schemas`
2. Run coherence check: `ucies gate evaluate G8 --verbose`
3. Align domain ontologies via governance process

### G9: Context Preservation
**Laws**: LAW-015
**Common Causes**: Evidence truncation, metadata loss in pipeline
**Remediation**:
1. Check evidence package for complete context fields
2. Verify pipeline stages preserve metadata
3. Add context validation to ingestion

### G10: Domain/Scope Enforcement
**Laws**: LAW-016
**Common Causes**: Knowledge leaking across domain boundaries
**Remediation**:
1. Check domain boundaries in evidence
2. Verify domain_id on all knowledge records
3. Run domain isolation audit

### G12: Uncertainty Quantification
**Laws**: LAW-019, LAW-020
**Common Causes**: Missing confidence intervals, point estimates only
**Remediation**:
1. Require uncertainty bounds on all measurements
2. Add uncertainty propagation to gate logic
3. Reject evidence without quantification

### G13: Temporal Consistency
**Laws**: LAW-021, LAW-022
**Common Causes**: Timestamp conflicts, causality violations
**Remediation**:
1. Check temporal ordering in evidence chain
2. Verify clock synchronization (NTP/PTP)
3. Add temporal validation to ingestion

---

## Conditional Pass (LAW-034)

For non-critical gates, A3+ Reviewer can grant **Conditional Pass**:

### Requirements
- Active remediation plan in MEM-D
- Deadline ≤30 days (configurable)
- Max 1 extension (30 days total)
- **Not allowed** on critical gates

### Process
```bash
# Grant conditional pass (A3+)
ucies conditional-pass grant \
  --assessment assess-abc123 \
  --gate G3 \
  --plan-id plan-xyz789 \
  --deadline 2026-02-15T00:00:00Z \
  --authority A3

# Auto-reevaluation runs every 15min via CronJob
# At deadline: triggers REMEDIATION assessment
```

### Monitoring
```promql
# Overdue conditional passes
ucies_conditional_passes_total{status="ACTIVE"} and (time() - deadline) > 0

# Conditional pass rate
rate(ucies_conditional_passes_granted_total[1h])
```

---

## Verification

### 1. Re-run Assessment
```bash
# Full re-evaluation
ucies assessment trigger --type FULL --original assess-abc123

# Targeted re-evaluation (remediation)
ucies assessment trigger --type REMEDIATION --gate G3 --plan plan-xyz789
```

### 2. Verify Gate Passes
```bash
ucies assessment get assess-new --gates
# Confirm previously failed gate now PASSED
```

### 3. Close Remediation
```bash
ucies remediation close --plan plan-xyz789 --verified-by A3-reviewer
```

---

## Escalation

| Scenario | Escalate To | Timeline |
|----------|-------------|----------|
| Critical gate failure | A5 (Constitutional Halt) | Immediate |
| Non-critical gate >1h unresolved | A4 (Lead Reviewer) | 1 hour |
| Recurring same gate failure | A5 (Pattern analysis) | 4 hours |
| Multiple gates failing | A5 (Systemic issue) | 30 min |
| Conditional pass expired | A5 (Constitutional review) | Immediate |

---

## Prevention

### Gate Health Monitoring
```promql
# Gate success rate (target >99.5%)
rate(ucies_gate_evaluations_total{result="passed"}[1h]) / rate(ucies_gate_evaluations_total[1h])

# Gate latency (target p95 <10s)
histogram_quantile(0.95, rate(ucies_gate_evaluation_duration_seconds_bucket[5m]))
```

### Regular Reviews
- **Weekly**: Gate failure trends (A3+)
- **Monthly**: Gate effectiveness, false positive rate (A4)
- **Quarterly**: Gate law mapping review (A6)

---

## Checklist Summary

| Phase | Action | Owner | Deadline |
|-------|--------|-------|----------|
| **Detection** | Alert or manual discovery | On-call | 0 min |
| **Triage** | Identify gate, type, assessment | A2+ | 15 min |
| **Classification** | Transient/Data/Code/Config/Constitutional | A3+ | 30 min |
| **Remediation** | Apply gate-specific fix | A2+ | Varies |
| **Conditional Pass** | If needed, grant with plan | A3+ | 60 min |
| **Verification** | Re-run assessment, confirm pass | A2+ | After fix |
| **Closure** | Close remediation, update docs | A3+ | 24h |
| **Review** | Weekly trend analysis | A3+ | Weekly |

---

## Related Runbooks
- [Constitutional Halt](constitutional-halt.md) — For critical gate failures
- [Cross-Domain Contamination](cross-domain-contamination.md) — For G2/G8
- [Retention Enforcement](retention-enforcement.md) — For evidence-related gates

---

## References
- [Gate Engine Documentation](../../assessment/gate-engine.md)
- [Architecture: Gates](../../architecture/gates.md)
- [Conditional Passes](../../assessment/conditional-passes.md)
- [Remediation](../../assessment/remediation.md)
- LAW-001 through LAW-028 (gate-to-law mapping)