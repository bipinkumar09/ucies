# Runbook: Review Timeout

**Severity**: P1 (Constitutional) / P2 (High) / P3 (Standard)
**Escalation**: Per priority
**Runbook ID**: RB-REVIEW-TIMEOUT-001

---

## Overview

Review workflow timeouts based on priority:
- **CONSTITUTIONAL**: 2 hours (LAW-036) — Immediate A7 escalation
- **HIGH**: 24 hours — A4 escalation
- **STANDARD**: 72 hours — A3 reassignment

---

## Detection

### Alerts
```promql
# Constitutional priority
rate(ucies_review_timeouts_total{priority="CONSTITUTIONAL"}[10m]) > 0

# High priority
rate(ucies_review_timeouts_total{priority="HIGH"}[15m]) > 0.1

# Review backlog
ucies_reviews_total{review_status="PENDING"} > 10
```

---

## Triage

### 1. Identify Timed-Out Reviews
```bash
# List all pending reviews
ucies review list --status PENDING --verbose

# Filter by priority
ucies review list --status PENDING --priority CONSTITUTIONAL
```

### 2. Check Reviewer Capacity
```bash
# Available reviewers
ucies reviewer list --available

# Reviewer workload
ucies reviewer workload --all
```

---

## Resolution by Priority

### CONSTITUTIONAL (2 hours) — P1
**Escalation**: Immediate A7 notification

```bash
# 1. Assign to A5+ immediately
ucies review assign --review-id rev-abc123 --reviewer A5-officer

# 2. If no A5 available, escalate to A7
ucies review escalate --review-id rev-abc123 --to A7-authority

# 3. Track in war room
```

### HIGH (24 hours) — P2
**Escalation**: A4 within 2 hours

```bash
# 1. Reassign to available A3+
ucies review reassign --review-id rev-abc123 --from busy-reviewer --to available-reviewer

# 2. If complex, add co-reviewer
ucies review add-co-reviewer --review-id rev-abc123 --reviewer senior-reviewer
```

### STANDARD (72 hours) — P3
**Escalation**: A3 reassignment within 4 hours

```bash
# Auto-reassignment via queue
ucies review queue rebalance
```

---

## Prevention

### Reviewer Management
```bash
# Add reviewer
ucies reviewer add --identity reviewer-id --authority A3 --domains finance,hr

# Set availability
ucies reviewer availability --identity reviewer-id --hours "9-17" --timezone UTC
```

### Monitoring
```promql
# Review queue depth
ucies_reviews_total{review_status="PENDING"}

# Reviewer utilization
ucies_reviewer_utilization{reviewer="..."}
```

---

## Related Runbooks
- [Constitutional Halt](constitutional-halt.md)
- [Gate Failure](gate-failure.md)