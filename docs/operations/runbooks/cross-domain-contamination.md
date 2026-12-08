# Runbook: Cross-Domain Contamination Response

**Severity**: P1 — Constitutional Integrity Threat
**Escalation**: Immediate A4+ notification, A5+ if unauthorized
**Runbook ID**: RB-XDOM-CONTAM-001

---

## Overview

**Cross-domain contamination** occurs when knowledge from one domain improperly influences another without explicit provenance-gated transfer (LAW-016 violation). This is a constitutional integrity threat requiring immediate response.

### Detection Sources
1. **G2/G8 Gate Failures** during transfer or assessment
2. **ContaminationDetector CronJob** (daily scan)
3. **Manual report** from domain owners
4. **Audit log anomalies**

---

## Detection

### Alerts
```promql
# Cross-domain validation failures
rate(ucies_cross_domain_validations_total{result="failed"}[15m]) > 0.02

# Contamination findings (from detector)
ucies_contamination_findings_total > 0
```

### Manual Discovery
```bash
# Run contamination scan
ucies domain scan-contamination --all-domains

# Check specific domain
ucies domain scan-contamination --domain finance

# View findings
ucies contamination list --status OPEN
```

### Expected Finding
```json
{
  "finding_id": "contam-abc123",
  "domain": "finance",
  "knowledge_id": "know-xyz789",
  "referenced_domain": "hr",
  "reference_type": "DIRECT_KNOWLEDGE_REF",
  "detected_at": "2026-01-15T02:00:00Z",
  "severity": "HIGH",
  "transfer_record": null  // null = unauthorized
}
```

---

## Immediate Response (0–30 minutes)

### 1. Triage
- [ ] A4 Lead Reviewer notified
- [ ] Determine: **Authorized** (has transfer record) vs **Unauthorized** (no record)

### 2. If Authorized Transfer Failing Gates
- [ ] Check G2/G8 gate results for specifics
- [ ] Coordinate with source/target domain owners
- [ ] Apply [Gate Failure Runbook](gate-failure.md) for G2/G8
- [ ] No constitutional halt needed

### 3. If Unauthorized Contamination
**→ CONSTITUTIONAL INTEGRITY INCIDENT**
- [ ] **Immediately notify A5 Constitutional Officer**
- [ ] Quarantine affected knowledge (see below)
- [ ] Begin forensic investigation

---

## Quarantine Procedure (Unauthorized Contamination)

### 1. Identify Scope
```bash
# Find all contaminated knowledge in target domain
ucies domain find-contaminated --domain finance --source hr

# Find all domains affected by source knowledge
ucies domain find-contaminated --source-knowledge know-xyz789
```

### 2. Quarantine in MEM-U
```bash
# Mark knowledge as QUARANTINED (prevents use in assessments)
ucies knowledge quarantine \
  --domain finance \
  --knowledge know-xyz789 \
  --reason "Unauthorized cross-domain reference to hr domain" \
  --authority A5

# Verify quarantine
ucies knowledge get --domain finance know-xyz789
# Should show: {"status": "QUARANTINED", "quarantined_at": "...", "quarantined_by": "A5-officer"}
```

### 3. Block New Assessments Using Contaminated Knowledge
```bash
# Add domain to contamination watchlist (blocks new assessments)
ucies domain watchlist add --domain finance --reason "Contamination investigation"
```

---

## Investigation (30 minutes – 4 hours)

### 1. Forensic Analysis
```bash
# Trace knowledge provenance
ucies provenance trace --knowledge know-xyz789 --full

# Check ingestion pipeline for this knowledge
ucies pipeline trace --knowledge know-xyz789

# Check for similar patterns (systemic)
ucies contamination scan --pattern "hr.*finance" --last 30d
```

### 2. Determine Root Cause
| Cause | Indicators | Response |
|-------|------------|----------|
| **Ingestion bug** | Multiple knowledge from same source | Fix pipeline, reprocess |
| **Domain config error** | Wrong domain_id assigned | Fix config, re-assign |
| **Malicious insertion** | Single knowledge, obfuscated | Security incident, A7 |
| **Transfer bypass** | Transfer record deleted | Audit MEM-D, check auth |

### 3. Assess Impact
- [ ] How many assessments used contaminated knowledge?
- [ ] Any evidence packages signed with contaminated knowledge?
- [ ] Any downstream knowledge derived from contaminated?
- [ ] Regulatory/reporting impact?

---

## Remediation

### 1. Remove Contamination
```bash
# Option A: Delete contaminated knowledge (if no valid provenance)
ucies knowledge delete --domain finance know-xyz789 --authority A5

# Option B: Re-assign to correct domain (if misclassified)
ucies knowledge reassign --knowledge know-xyz789 --from finance --to hr --authority A5

# Option C: Restore from clean provenance (if transfer was valid but gates failed)
ucies domain transfer execute --transfer-id transfer-abc --authority A3
```

### 2. Re-validate Affected Assessments
```bash
# List assessments using contaminated knowledge
ucies assessment list --knowledge know-xyz789

# Re-run affected assessments
for assess in $(ucies assessment list --knowledge know-xyz789 --ids); do
  ucies assessment trigger --type REMEDIATION --original $assess
done
```

### 3. Update Evidence Packages
- If evidence packages contain contaminated knowledge:
  1. Create new evidence packages with clean knowledge
  2. Revoke old packages (add to revocation list in MEM-D)
  3. Notify downstream consumers

---

## Verification

### 1. Clean Scan
```bash
ucies domain scan-contamination --domain finance
# Should return 0 findings
```

### 2. Domain Health Check
```bash
ucies domain health --domain finance
# All gates passing, no contamination
```

### 3. Assessment Pipeline Test
```bash
ucies assessment trigger --type RAPID --domain finance
# Should complete without cross-domain failures
```

---

## Post-Incident (Within 5 Days)

### 1. Postmortem
- [ ] Contamination origin and path
- [ ] Detection gap (why not caught earlier?)
- [ ] Impact radius
- [ ] Remediation effectiveness
- [ ] Prevention measures

### 2. Required Reviews
- [ ] A5 Constitutional Officer review
- [ ] A6 Governance Board review (if systemic)
- [ ] A7 Constitutional Authority (if malicious)

### 3. Prevention Updates
- [ ] Add ingestion validation for domain_id
- [ ] Enhance ContaminationDetector rules
- [ ] Update domain boundary tests
- [ ] Training for domain owners

---

## Checklist Summary

| Phase | Action | Owner | Deadline |
|-------|--------|-------|----------|
| **Detection** | Alert or scan finding | Detector/On-call | 0 min |
| **Triage** | Authorized vs Unauthorized | A4 | 15 min |
| **Unauthorized** | Notify A5, quarantine | A5 | 30 min |
| **Investigation** | Forensic trace, root cause | A4+ | 4 hours |
| **Remediation** | Remove/clean, re-validate | A5 | 24 hours |
| **Verification** | Clean scan, health check | A3+ | 24 hours |
| **Postmortem** | Complete within 5 days | A4+ | 5 days |

---

## Related Runbooks
- [Gate Failure](gate-failure.md) — For G2/G8 gate failures
- [Constitutional Halt](constitutional-halt.md) — If systemic compromise
- [Retention Enforcement](retention-enforcement.md) — If evidence retention involved

---

## References
- LAW-016 (Cross-Domain Consistency/Coherence)
- [Cross-Domain Documentation](../../assessment/cross-domain.md)
- [ADR-015: Cross-Domain Isolation](../../governance/adrs/ADR-015-cross-domain-isolation.md)
- [Gate Engine: G2, G8](../../assessment/gate-engine.md)