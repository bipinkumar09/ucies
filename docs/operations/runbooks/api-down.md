# Runbook: API Down

**Severity**: P1 — Critical Service Impact
**Escalation**: L3 within 1 hour
**Runbook ID**: RB-API-DOWN-001

---

## Overview

UCIES API pods are not responding to health checks or traffic.

---

## Detection

### Alert
```
UCIESApiDown
expr: up{job="ucies-api"} == 0
for: 1m
severity: warning
```

---

## Triage (0–15 minutes)

### 1. Check Pod Status
```bash
kubectl get pods -n ucies -l app.kubernetes.io/component=api
# Look for: CrashLoopBackOff, ImagePullBackOff, Pending, Error
```

### 2. Check Events
```bash
kubectl get events -n ucies --sort-by=.metadata.creationTimestamp | tail -20
```

### 3. Check Logs
```bash
# Current logs
kubectl logs -n ucies -l app.kubernetes.io/component=api --tail=100

# Previous container (if restarted)
kubectl logs -n ucies -l app.kubernetes.io/component=api --previous --tail=100
```

### 4. Check Resources
```bash
# Resource usage
kubectl top pods -n ucies -l app.kubernetes.io/component=api

# PVC status
kubectl get pvc -n ucies
```

---

## Common Causes & Fixes

| Cause | Symptoms | Fix |
|-------|----------|-----|
| **OOM Kill** | `OOMKilled`, memory limit reached | Increase memory limit, investigate leak |
| **Image Pull Error** | `ImagePullBackOff` | Check image registry, credentials, tag |
| **Config Error** | Crash on startup, config validation fail | Check ConfigMap/Secrets, env vars |
| **DB Locked** | SQLite "database is locked" | Kill conflicting process, check WAL |
| **PVC Full** | Disk pressure, no space | Run retention, expand PVC |
| **Dependency Down** | OTEL collector, DB connection fail | Check dependencies |

---

## Resolution

### 1. OOM Kill
```bash
# Increase memory limit
kubectl patch deployment ucies-api -n ucies -p '{"spec":{"template":{"spec":{"containers":[{"name":"ucies-api","resources":{"limits":{"memory":"2Gi"}}}]}}}}'
```

### 2. Config Error
```bash
# Check ConfigMap
kubectl get configmap ucies-config -n ucies -o yaml

# Check Secrets
kubectl get secrets -n ucies
```

### 3. DB Locked
```bash
# Find process holding lock
kubectl exec -n ucies -it <pod> -- lsof /data/evidence/evidence.db

# Kill if safe (no active assessments)
# Then restart pod
kubectl delete pod -n ucies -l app.kubernetes.io/component=api
```

### 4. PVC Full
```bash
# Check usage
kubectl exec -n ucies -it <pod> -- df -h /data

# Run retention manually
kubectl create job --from=cronjob/ucies-retention-evidence retention-manual-$(date +%s) -n ucies
```

---

## Verification

```bash
# Health checks
curl http://ucies-api.ucies:8000/health/live
curl http://ucies-api.ucies:8000/health/ready

# API test
curl -H "Authorization: Bearer $TOKEN" http://ucies-api.ucies:8000/api/v1/assessments

# Prometheus
up{job="ucies-api"} == 1
```

---

## Escalation

| Time | Action |
|------|--------|
| 15 min | L3 (A4 Lead Reviewer) |
| 1 hour | L4 (A5 Constitutional Officer) |
| 2 hours | L5 (A6 Governance Board) |

---

## Related Runbooks
- [Gate Failure](gate-failure.md)
- [Constitutional Halt](constitutional-halt.md)