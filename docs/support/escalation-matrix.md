# Support Escalation Matrix

Escalation procedures for UCIES Ω∞ Constitutional Governance Framework.

---

## Escalation Levels

| Level | Authority | Response Target | Resolution Target | Contact |
|-------|-----------|-----------------|-------------------|---------|
| **L1** | A2 Analyst | 15 min | 4 hours | #ucies-support |
| **L2** | A3 Reviewer | 30 min | 8 hours | #ucies-support-escalation |
| **L3** | A4 Lead Reviewer | 1 hour | 24 hours | escalation-l3@echelonx-ventures.com |
| **L4** | A5 Constitutional Officer | 15 min | 4 hours | escalation-l4@echelonx-ventures.com |
| **L5** | A6 Governance Board | 1 hour | 24 hours | escalation-l5@echelonx-ventures.com |
| **L6** | A7 Constitutional Authority | Immediate | N/A | constitutional@echelonx-ventures.com |

---

## Incident Classification

### P0 - Constitutional Emergency
**Triggers**: Constitutional halt active, evidence chain break, identity registry compromise
**Response**: Immediate L4 (A5+) notification, constitutional halt procedures
**Communication**: War room (Slack + Zoom), A7 notified within 15 min
**Examples**:
- `ucies_constitutional_halt_active == 1`
- `ucies_database_integrity_check == 0`
- Unauthorized `legal_holds` modification

### P1 - Critical Service Impact
**Triggers**: API down, assessment pipeline stopped, review workflow blocked
**Response**: L3 within 1 hour, L4 within 4 hours if unresolved
**Communication**: #ucies-incidents, status page update
**Examples**:
- `up{job="ucies-api"} == 0` for >1 min
- `rate(ucies_assessments_total{result="failed"}[15m]) > 0.5`
- All reviewers at capacity (`ucies_reviews_total{review_status="PENDING"} > 20`)

### P2 - Degraded Service
**Triggers**: High latency, elevated error rate, review backlog
**Response**: L2 within 30 min, L3 within 2 hours
**Communication**: #ucies-support-escalation
**Examples**:
- `histogram_quantile(0.95, ...) > 2s` for >5 min
- `rate(ucies_http_requests_total{status_code=~"5.."}[5m]) > 0.05`
- `ucies_reviews_total{review_status="PENDING"} > 10` for >10 min

### P3 - Minor Issue
**Triggers**: Non-critical alerts, capacity warnings, documentation issues
**Response**: L1 within 15 min, L2 within 4 hours
**Communication**: #ucies-support
**Examples**:
- `container_memory_usage > 85%` for >10 min
- `ucies_database_size_growth > 100MB/h`
- Single gate intermittent failures

### P4 - Low Priority / Enhancement
**Triggers**: Feature requests, cosmetic issues, non-urgent improvements
**Response**: Next business day
**Communication**: GitHub Issues

---

## Escalation Procedures

### Constitutional Halt (P0)
```
1. Alert fires: UCIESConstitutionalHaltActive
2. PagerDuty → A5 Constitutional Officer (primary + secondary)
3. A5 joins war room (Slack #ucies-constitutional-halt + Zoom)
4. A5 assesses: trigger reason, assessment_id, error_type
5. A5 decision: 
   a) LIFT → Execute halt lift via CLI/API (LAW-036)
   b) INVESTIGATE → Assign A4+ investigators, maintain halt
   c) ESCALATE → Notify A7 Constitutional Authority
6. All actions logged to MEM-D with authority level
7. Postmortem within 5 days (A6 review)
```

### Review Timeout (P1/P2)
```
1. Alert: UCIESReviewTimeoutCritical (CONSTITUTIONAL) or UCIESReviewTimeoutHigh
2. L2/L3 notified → Check reviewer capacity
3. If capacity issue: Reassign reviews (A3+ can reassign)
4. If complexity issue: Escalate to A4 for reviewer guidance
5. If systemic: Escalate to A5 for process review
6. Track in review backlog dashboard
```

### Remediation Overdue (P1/P2)
```
1. Alert: UCIESRemediationOverdue
2. L2 notified → Contact plan owner
3. If no response in 2h: Escalate to L3 (A4)
4. A4 can: Grant extension (max 30 days), Reassign verifier, Escalate to A5
5. If >48h overdue: Auto-escalate to A5
```

### Cross-Domain Contamination (P1)
```
1. Alert: UCIESCrossDomainValidationFailures or ContaminationDetector finding
2. L3 notified → Immediate investigation
3. Identify source domain, target domain, knowledge IDs
4. Check transfer_registry for authorized transfers
5. If unauthorized: 
   a) Quarantine affected knowledge (MEM-U)
   b) Notify A5 Constitutional Officer
   c) Initiate forensic analysis
6. If authorized but failing gates: Work with domain owners on remediation
```

---

## Contact Matrix

| Role | Slack | Email | Phone (Emergency) | Authority |
|------|-------|-------|-------------------|-----------|
| **Primary A5** | @a5-primary | a5-primary@echelonx-ventures.com | +1-XXX-XXX-XXXX | A5 |
| **Secondary A5** | @a5-secondary | a5-secondary@echelonx-ventures.com | +1-XXX-XXX-XXXX | A5 |
| **A4 Lead Reviewer** | @a4-lead | a4-lead@echelonx-ventures.com | — | A4 |
| **A6 Governance** | @a6-board | governance@echelonx-ventures.com | — | A6 |
| **A7 Constitutional** | @a7-authority | constitutional@echelonx-ventures.com | +1-XXX-XXX-XXXX | A7 |
| **Platform/SRE** | @sre-lead | sre@echelonx-ventures.com | +1-XXX-XXX-XXXX | — |
| **Security** | @sec-lead | security@echelonx-ventures.com | +1-XXX-XXX-XXXX | A5 |

---

## Communication Channels

| Channel | Purpose | Access |
|---------|---------|--------|
| `#ucies-support` | L1/L2 triage, general questions | All A2+ |
| `#ucies-support-escalation` | L2/L3 escalation | All A3+ |
| `#ucies-incidents` | P1/P2 incident coordination | All A2+ |
| `#ucies-constitutional-halt` | P0 constitutional emergencies | A4+ only |
| `#ucies-governance` | Policy, process, constitutional matters | A4+ only |
| `escalation-l3@` | L3 email escalation | A4+ |
| `escalation-l4@` | L4 email escalation | A5+ |
| `constitutional@` | A7 direct line | A7 only |

---

## Status Page

- **Public**: status.echelonx-ventures.com
- **Internal**: grafana.echelonx-ventures.com/d/ucies-status
- **Update SLA**: 
  - P0: Within 5 min of detection
  - P1: Within 15 min
  - P2: Within 1 hour

---

## Post-Incident Process

| Severity | Postmortem | Timeline | Reviewer |
|----------|------------|----------|----------|
| P0 | Required | 5 days | A6 |
| P1 | Required | 10 days | A5 |
| P2 | Optional | 14 days | A4 |
| P3 | No | — | — |

Postmortem template: [Incident Postmortem Template](../governance/incident-postmortem-template.md)

---

## On-Call Rotation

| Week | Primary (A5) | Secondary (A5) | L3 Backup (A4) |
|------|--------------|----------------|----------------|
| 1 | @a5-primary | @a5-secondary | @a4-lead |
| 2 | @a5-secondary | @a5-primary | @a4-alt |
| ... | Rotates bi-weekly | | |

Schedule maintained in PagerDuty / Opsgenie.