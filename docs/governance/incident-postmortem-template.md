# Incident Postmortem Template

Standard template for UCIES Ω∞ incident postmortems.

---

## Postmortem Metadata

| Field | Value |
|-------|-------|
| **Incident ID** | INC-YYYY-MM-DD-XXX |
| **Date** | YYYY-MM-DD |
| **Duration** | Xh Ym (detection to resolution) |
| **Severity** | P0 / P1 / P2 / P3 |
| **Type** | Constitutional Halt / Gate Failure / Contamination / Retention / Other |
| **Author** | Name, Authority Level |
| **Reviewers** | A4+, A5+, A6 (as required) |
| **Status** | Draft / Under Review / Approved / Published |

---

## Executive Summary

**One paragraph summary** (2-3 sentences):
- What happened
- Customer/user impact
- Root cause (high level)
- Resolution

---

## Timeline

All times in **UTC**.

| Time (UTC) | Event | Details |
|------------|-------|---------|
| YYYY-MM-DD HH:MM | Detection | How discovered (alert, report, manual) |
| YYYY-MM-DD HH:MM | Triage | Initial assessment, severity assigned |
| YYYY-MM-DD HH:MM | Response | Team assembled, war room started |
| YYYY-MM-DD HH:MM | Investigation | Key findings, root cause identified |
| YYYY-MM-DD HH:MM | Mitigation | Actions taken to reduce impact |
| YYYY-MM-DD HH:MM | Resolution | Full service restored |
| YYYY-MM-DD HH:MM | Postmortem | This document started |

---

## Impact Assessment

### User/Customer Impact
- [ ] Assessments delayed/failed: **X** assessments
- [ ] Reviews blocked: **X** reviews
- [ ] Constitutional halt duration: **X** minutes/hours
- [ ] Data integrity concerns: **Yes/No**
- [ ] Regulatory/reporting impact: **Yes/No**

### System Impact
- [ ] API availability: **X%** during incident
- [ ] Assessment pipeline: **Degraded/Stopped**
- [ ] Storage: **Affected/Unaffected**
- [ ] Observability: **Affected/Unaffected**

### Constitutional Impact
- [ ] Laws violated: **LAW-XXX** (if any)
- [ ] Gates failed: **G1-G16**
- [ ] Authority bypass attempted: **Yes/No**
- [ ] Evidence chain integrity: **Maintained/Compromised**

---

## Root Cause Analysis

### Primary Root Cause
**Technical description** of the fundamental cause.

### Contributing Factors
1. Factor 1
2. Factor 2
3. Factor 3

### Why Wasn't It Caught Earlier?
- Missing test coverage?
- Monitoring gap?
- Process gap?
- Knowledge gap?

---

## Resolution Details

### What Fixed It
Step-by-step resolution actions.

### Workarounds Applied
Temporary measures during incident.

### Time to Resolution
- Detection → Mitigation: **X** minutes
- Mitigation → Resolution: **X** minutes
- Total: **X** hours **Y** minutes

---

## Corrective Actions

| # | Action | Owner | Target Date | Status | Tracking |
|---|--------|-------|-------------|--------|----------|
| 1 | | | | | |
| 2 | | | | | |
| 3 | | | | | |

### Prevention (Must-Fix)
- [ ] Code fix deployed
- [ ] Test added
- [ ] Monitoring/alert added
- [ ] Runbook updated
- [ ] Documentation updated

### Mitigation (Should-Fix)
- [ ] Process improvement
- [ ] Training
- [ ] Tooling improvement

### Detection (Nice-to-Have)
- [ ] Earlier detection capability
- [ ] Automated remediation

---

## Lessons Learned

### What Went Well
- 

### What Didn't Go Well
- 

### What We Got Lucky On
- 

---

## Appendices

### A. Related Alerts/Metrics
Links to Grafana dashboards, Prometheus queries, alert histories.

### B. Chat/Communication Logs
Slack thread links, Zoom recording, email threads.

### C. Code Changes
PR links, commit hashes, deployment tags.

### D. Evidence
Evidence package IDs, assessment IDs, gate results.

---

## Review & Approval

| Role | Name | Authority | Signature | Date |
|------|------|-----------|-----------|------|
| **Author** | | | | |
| **A4 Review** | | A4+ | | |
| **A5 Review** | | A5+ | | |
| **A6 Ratification** | | A6 | | |
| **A7 Ratification** | | A7 | | (P0 only) |

---

## Distribution

- [ ] Posted to internal wiki
- [ ] Shared with affected customers (if applicable)
- [ ] Added to incident database
- [ ] Metrics updated in SLO dashboard

---

## Template Usage

1. Copy this template for each incident
2. Fill within **24 hours** of resolution (P0/P1) or **5 days** (P2)
3. Schedule review meeting within **5 days** (P0) or **10 days** (P1)
4. Publish after A6 approval (P0/P1) or A4 approval (P2)

---

## Severity-Specific Requirements

| Severity | Postmortem Deadline | Review Deadline | Approval |
|----------|---------------------|-----------------|----------|
| **P0** | 24 hours | 5 days | A6 + A7 |
| **P1** | 48 hours | 10 days | A5 |
| **P2** | 5 days | 14 days | A4 |
| **P3** | Optional | N/A | N/A |