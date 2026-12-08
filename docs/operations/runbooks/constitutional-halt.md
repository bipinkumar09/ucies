# Runbook: Constitutional Halt Response

**Severity**: P0 — Constitutional Emergency
**Escalation**: Immediate A5+ notification
**Runbook ID**: RB-CONST-HALT-001

---

## Overview

A **Constitutional Halt** (LAW-030) is a global suspension of all UCIES operations triggered when a critical gate fails. All pods, all domains, all assessments stop immediately. Only A5+ Constitutional Officer can lift (LAW-036).

### Critical Gates (Trigger Halt)
| Gate | Name | Law |
|------|------|-----|
| G1 | Provenance Chain Integrity | LAW-001, LAW-002 |
| G5 | Epistemic Integrity | LAW-007, LAW-008 |
| G6 | Minimum Evidence Threshold | LAW-009, LAW-010 |
| G7 | Audit Trail Completeness | LAW-011, LAW-012 |
| G11 | Knowledge State Validation | LAW-017, LAW-018 |
| G14 | Evidence Sufficiency | LAW-023, LAW-024 |
| G15 | Governance Compliance | LAW-025, LAW-026 |
| G16 | Constitutional Alignment | LAW-027, LAW-028 |

---

## Detection

### Alert
```
UCIESConstitutionalHaltActive
expr: ucies_constitutional_halt_active == 1
for: 0s
severity: critical
```

### Manual Check
```bash
# CLI
ucies halt status

# API
curl -H "Authorization: Bearer $TOKEN" \
  https://api.ucies.example.com/api/v1/constitutional-halt

# Prometheus
ucies_constitutional_halt_active == 1
```

### Expected Response
```json
{
  "active": true,
  "halted_at": "2026-01-15T10:30:00Z",
  "assessment_id": "assess-abc123",
  "assessment_type": "FULL",
  "error_type": "G1_PROVENANCE_CHAIN_BROKEN",
  "triggered_by": "gate-engine",
  "triggered_authority": "A2"
}
```

---

## Immediate Response (0–15 minutes)

### 1. Acknowledge Alert
- [ ] A5 Constitutional Officer paged (primary + secondary)
- [ ] Join war room: `#ucies-constitutional-halt` + Zoom
- [ ] Confirm halt is active across all namespaces

### 2. Assess Impact
```bash
# Check affected assessment
ucies assessment get assess-abc123 --gates

# Check gate failure details
ucies gate evaluate G1 --assessment assess-abc123 --verbose

# Check all pods see halt
kubectl exec -n ucies -l app.kubernetes.io/component=api -- \
  ucies halt status
```

### 3. Classify Root Cause
| Error Type | Likely Cause | Investigation Path |
|------------|--------------|-------------------|
| `G1_PROVENANCE_CHAIN_BROKEN` | Evidence tampering, migration error | Check MEM-E integrity, WAL |
| `G5_EPISTEMIC_INTEGRITY_VIOLATION` | Invalid epistemic status transition | Review knowledge state machine |
| `G6_INSUFFICIENT_EVIDENCE` | Evidence package incomplete | Check evidence collection pipeline |
| `G7_AUDIT_TRAIL_INCOMPLETE` | Missing audit log entries | Check MEM-P writes |
| `G11_INVALID_KNOWLEDGE_STATE` | State machine violation | Check knowledge lifecycle |
| `G14_EVIDENCE_INSUFFICIENT` | Evidence doesn't meet threshold | Review evidence criteria |
| `G15_GOVERNANCE_NON_COMPLIANT` | Authority bypass, process violation | Check review workflow |
| `G16_CONSTITUTIONAL_MISALIGNMENT` | Law violation detected | Check law enforcement results |

---

## Investigation (15–60 minutes)

### 1. Evidence Collection
```bash
# Export evidence package
ucies evidence export assess-abc123 --output /tmp/evidence-package.cbor

# Verify package integrity
ucies evidence verify /tmp/evidence-package.cbor

# Check database integrity
ucies db integrity-check --class evidence
ucies db integrity-check --class decisions
```

### 2. Forensic Analysis
- [ ] Review gate evaluation logs (MEM-P)
- [ ] Check evidence chain hashes (MEM-E)
- [ ] Verify identity of trigger (MEM-D identity registry)
- [ ] Review recent deployments/changes
- [ ] Check for concurrent incidents

### 3. Determine Resolution Path

| Path | When | Action |
|------|------|--------|
| **LIFT** | False positive, known issue, fix deployed | A5 executes lift |
| **INVESTIGATE** | Root cause unknown, needs analysis | Assign A4+ investigators, maintain halt |
| **ESCALATE** | Systemic compromise, legal order | Notify A7 Constitutional Authority |

---

## Resolution

### Option A: Lift Halt (False Positive / Fix Deployed)
**Authority Required**: A5 Constitutional Officer

```bash
# CLI
ucies halt lift \
  --halt-id halt-xyz789 \
  --reason "G1 false positive: WAL checkpoint timing issue. Fix deployed in v1.0.1. Evidence chain verified intact." \
  --authority A5

# API
curl -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"reason":"...", "authority":"A5"}' \
  https://api.ucies.example.com/api/v1/constitutional-halt/lift
```

**Verification**:
```bash
# Confirm halt lifted
ucies halt status
# Should return: {"active": false, "lifted_at": "2026-01-15T10:45:00Z", "lifted_by": "A5-officer"}

# Verify all pods resume
kubectl get pods -n ucies -l app.kubernetes.io/component=api
# All should be Running, Ready
```

### Option B: Maintain Halt + Investigate
**Authority Required**: A4+ for investigation assignment

1. Create investigation ticket
2. Assign investigators (A4+)
3. Set 4-hour check-in cadence
4. Daily status to A6 Governance Board
5. A7 briefed if >24 hours

### Option C: Emergency Escalation to A7
**Authority Required**: A5 Constitutional Officer

```bash
# Notify A7
ucies halt escalate \
  --halt-id halt-xyz789 \
  --reason "Suspected systemic evidence chain compromise across multiple domains. Requires Constitutional Authority review." \
  --authority A5
```

---

## Post-Resolution (Within 5 Days)

### 1. Postmortem
- [ ] Timeline of events
- [ ] Root cause analysis
- [ ] Impact assessment
- [ ] Corrective actions
- [ ] Preventive measures

### 2. Required Reviews
- [ ] A5 Constitutional Officer review
- [ ] A6 Governance Board review
- [ ] A7 Constitutional Authority ratification (if systemic)

### 3. Documentation Updates
- [ ] Update runbook if gaps found
- [ ] Update gate implementation if bug
- [ ] Update monitoring if detection delayed
- [ ] Update training if process gap

---

## Checklist Summary

| Phase | Action | Owner | Deadline |
|-------|--------|-------|----------|
| **Detection** | Alert fires, A5 paged | PagerDuty | 0 min |
| **Response** | Join war room, confirm halt | A5 | 5 min |
| **Assessment** | Identify trigger, assessment, gate | A5 + A4 | 15 min |
| **Investigation** | Collect evidence, analyze root cause | A4+ investigators | 60 min |
| **Decision** | LIFT / INVESTIGATE / ESCALATE | A5 | 90 min |
| **Resolution** | Execute lift or maintain halt | A5 | 120 min |
| **Verification** | Confirm all pods resume | Platform | 130 min |
| **Communication** | Status page, stakeholder update | A5 | 150 min |
| **Postmortem** | Complete within 5 days | A4+ | 5 days |

---

## Related Runbooks
- [Gate Failure](gate-failure.md) — For non-critical gate failures
- [Cross-Domain Contamination](cross-domain-contamination.md) — If G2/G8 related
- [Retention Enforcement](retention-enforcement.md) — If evidence retention related

---

## References
- LAW-030 (Constitutional Halt)
- LAW-036 (Review & Appeal)
- [ADR-007: Constitutional Halt](../../governance/adrs/ADR-007-constitutional-halt.md)
- [Architecture: Authority Levels](../../architecture/authority.md)