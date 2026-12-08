# Runbook: Remediation Plan Overdue

**Severity**: P2 — Operational Degradation
**Escalation**: L2 within 2 hours, L3 within 4 hours
**Runbook ID**: RB-REMED-OVERDUE-001

---

## Overview

Remediation plans (LAW-034) have a maximum 24-hour in-progress window before considered overdue. Maximum 30-day deadline with 1 extension.

---

## Detection

### Alert
```promql
# Overdue remediation plans
ucies_remediation_plans_total{remediation_status="IN_PROGRESS"} and (time() - ucies_remediation_plan_started_timestamp) > 86400
```

### Manual Check
```bash
# List overdue plans
ucies remediation list --status IN_PROGRESS --overdue

# All remediation plans
ucies remediation list --all
```

---

## Triage

### 1. Identify Overdue Plans
```bash
ucies remediation get --plan-id plan-abc123 --verbose
```

### 2. Contact Plan Owner
```bash
# Notify owner
ucies notify --identity <owner-id> --message "Remediation plan plan-abc123 overdue"
```

---

## Resolution

### 1. If Owner Responding
- [ ] Assess progress
- [ ] Grant extension if justified (max 30 days total)
- [ ] Update deadline in MEM-D

### 2. If Owner Unresponsive (>4 hours)
```bash
# Reassign verifier
ucies remediation reassign --plan-id plan-abc123 --new-verifier <new-verifier-id>

# Escalate to A4
ucies remediation escalate --plan-id plan-abc123 --to A4
```

### 3. If >48 Hours Overdue
```bash
# Auto-escalate to A5
ucies remediation escalate --plan-id plan-abc123 --to A5

# Consider conditional pass expiration
ucies conditional-pass check --plan-id plan-abc123
```

---

## Extension Process

```bash
# Grant 30-day extension (A4+)
ucies remediation extend --plan-id plan-abc123 --days 30 --authority A4

# Verify
ucies remediation get --plan-id plan-abc123
# New deadline should be +30 days
```

---

## Verification

```bash
# Trigger verification assessment
ucies assessment trigger --type REMEDIATION --plan plan-abc123

# Check results
ucies assessment get <new-assessment-id> --gates
```

---

## Escalation

| Time Overdue | Action | Owner |
|--------------|--------|-------|
| 24 hours | Notify owner, L2 | On-call |
| 4 hours no response | Reassign, L3 | A4 |
| 48 hours | L4 (A5) | A5 |
| Expired deadline | Conditional pass fails, constitutional review | A5 |

---

## Related Runbooks
- [Gate Failure](gate-failure.md) — For remediation verification failures
- [Conditional Passes](../assessment/conditional-passes.md)