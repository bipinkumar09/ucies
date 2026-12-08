# Runbook: Retention Enforcement Operations

**Severity**: P2 (Routine) / P1 (Legal Hold Violation)
**Escalation**: A4 for routine, A5+ for legal hold issues
**Runbook ID**: RB-RETENTION-001

---

## Overview

Automated retention enforcement runs daily via Kubernetes CronJobs per memory class (LAW-035). This runbook covers monitoring, manual intervention, and legal hold management.

### Retention Periods (LAW-035)
| Memory Class | Code | Retention | CronJob |
|--------------|------|-----------|---------|
| Evidence | MEM-E | 7 years | `ucies-retention-evidence` |
| Knowledge | MEM-K | 10 years | `ucies-retention-knowledge` |
| Decisions | MEM-D | **Permanent** | N/A (no deletion) |
| Models | MEM-M | 5 years | `ucies-retention-models` |
| Processes | MEM-P | 3 years | `ucies-retention-processes` |
| Domain | MEM-U | 1 year | `ucies-retention-domain` |
| Working | MEM-W | Session only | `ucies-retention-working` (per session) |

---

## Monitoring

### CronJob Status
```bash
# Check all retention CronJobs
kubectl get cronjobs -n ucies -l app=ucies-retention

# Check recent job runs
kubectl get jobs -n ucies -l app=ucies-retention --sort-by=.metadata.creationTimestamp

# View job logs
kubectl logs -n ucies job/ucies-retention-evidence-27891234
```

### Expected Log Output
```
INFO  Starting retention enforcement for evidence (7 years)
INFO  Legal holds active: 2 (evidence.db, evidence.db-wal)
INFO  Scanning /data/evidence/
INFO  Found 147 database files
INFO  Deleted 3 files older than 7 years
INFO  Held 2 files due to legal hold
INFO  Errors: 0
INFO  Retention report written to MEM-P
```

### Prometheus Metrics
```promql
# Retention job success
ucies_retention_job_success_total{memory_class="evidence"}

# Files deleted
ucies_retention_files_deleted_total{memory_class="evidence"}

# Files held (legal hold)
ucies_retention_files_held_total{memory_class="evidence"}

# Errors
ucies_retention_errors_total{memory_class="evidence"}
```

---

## Routine Operations

### 1. Verify Daily Run
- [ ] All 6 CronJobs show successful completion
- [ ] No error metrics > 0
- [ ] Deletion counts reasonable (compare to ingestion rate)

### 2. Check Legal Holds
```bash
# List all active legal holds
ucies legal-hold list --active

# Check specific memory class
ucies legal-hold list --class evidence --active
```

### 3. Review Retention Reports
```bash
# View latest report
ucies retention report --class evidence --latest

# View summary
ucies retention summary --last 30d
```

---

## Manual Retention Run

### Trigger On-Demand
```bash
# Dry-run (safe, default)
kubectl create job --from=cronjob/ucies-retention-evidence ucies-retention-evidence-manual-$(date +%s) -n ucies
# Then check logs with --dry-run flag

# Force run (with actual deletion)
kubectl create job --from=cronjob/ucies-retention-evidence ucies-retention-evidence-force-$(date +%s) -n ucies
# Edit job to add --no-dry-run arg
```

### Manual Deletion (Emergency)
**Requires A5+ Constitutional Officer**

```bash
# Delete specific file (with audit)
ucies retention delete \
  --class evidence \
  --file evidence_2018_001.db \
  --reason "Legal hold released, retention expired" \
  --authority A5

# Verify
ucies retention verify-deletion --class evidence --file evidence_2018_001.db
```

---

## Legal Hold Management

### Create Legal Hold
**Authority**: A5+ Constitutional Officer

```bash
# CLI
ucies legal-hold create \
  --class evidence \
  --resource evidence_2019_042.db \
  --reason "Litigation hold: Case 2024-CV-12345" \
  --authority A5

# API
curl -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"class":"evidence","resource":"evidence_2019_042.db","reason":"Litigation hold: Case 2024-CV-12345"}' \
  https://api.ucies.example.com/api/v1/legal-holds
```

### Release Legal Hold
**Authority**: A5+ Constitutional Officer

```bash
# CLI
ucies legal-hold release \
  --hold-id hold-abc123 \
  --justification "Litigation concluded, no further retention required" \
  --authority A5

# API
curl -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"justification":"Litigation concluded"}' \
  https://api.ucies.example.com/api/v1/legal-holds/hold-abc123/release
```

### Emergency Legal Hold (Verbal → Written)
```bash
# Verbal authorization from A5 → create immediately
ucies legal-hold create \
  --class decisions \
  --resource decisions.db \
  --reason "EMERGENCY: Regulatory investigation, verbal A5 auth" \
  --authority A5 \
  --emergency

# Must document written authorization within 4 hours
```

---

## Troubleshooting

### CronJob Not Running
```bash
# Check CronJob exists
kubectl get cronjob ucies-retention-evidence -n ucies

# Check schedule
kubectl describe cronjob ucies-retention-evidence -n ucies

# Check RBAC
kubectl auth can-i create jobs --as=system:serviceaccount:ucies:ucies-retention -n ucies

# Check PVC mounted
kubectl describe pod -l job-name=ucies-retention-evidence-27891234 -n ucies
```

### Job Failing
```bash
# View failure logs
kubectl logs -n ucies job/ucies-retention-evidence-27891234 --previous

# Common errors:
# 1. "database is locked" → Another process holding DB (check for active assessments)
# 2. "permission denied" → PVC uid/gid mismatch (should be 1000:1000)
# 3. "no such file" → PVC not mounted or wrong path
# 4. "encryption key not found" → Key not in env/secret
```

### Legal Hold Not Respected
```bash
# Verify hold in MEM-D
sqlite3 /data/decisions/decisions.db \
  "SELECT * FROM legal_holds WHERE resource_name='evidence_2019_042.db' AND released_at IS NULL;"

# Check retention engine queries holds correctly
ucies retention test-hold-check --class evidence --resource evidence_2019_042.db
```

### Over-Retention Detected (Audit Finding)
```bash
# Find files past retention without hold
ucies retention audit --class evidence --find-over-retained

# Emergency delete with A5
ucies retention delete --class evidence --file <file> --reason "Audit remediation" --authority A5
```

---

## Configuration Changes

### Change Retention Period
**Requires A6 Governance Board approval (LAW-035 amendment)**

```bash
# 1. Update CronJob schedule/args
kubectl patch cronjob ucies-retention-evidence -n ucies -p '{"spec":{"jobTemplate":{"spec":{"template":{"spec":{"containers":[{"name":"retention","args":["--memory-class=evidence","--retention-years=10","--data-dir=/data"]}]}}}}}'

# 2. Update documentation
# 3. Update LAW-035 reference
# 4. Communicate to stakeholders
```

### Add New Memory Class
1. Create PVC
2. Add CronJob manifest
3. Generate encryption key
4. Update retention engine config
5. Update documentation

---

## Audit & Compliance

### Quarterly Retention Audit
```bash
# Generate compliance report
ucies retention compliance-report --quarter Q1-2026

# Verify:
# - No files past retention without legal hold
# - All deletions logged with authority
# - Legal holds reviewed quarterly
# - Key rotation documented
```

### Evidence for Auditors
| Artifact | Location | Retention |
|----------|----------|-----------|
| Retention job logs | MEM-P (processes) | 3 years |
| Legal hold records | MEM-D (decisions) | Permanent |
| Deletion audit trail | MEM-D (decisions) | Permanent |
| Key rotation logs | MEM-D (decisions) | Permanent |

---

## Checklist Summary

| Frequency | Action | Owner |
|-----------|--------|-------|
| **Daily** | Verify CronJob success, check error metrics | On-call |
| **Weekly** | Review legal holds, check deletion rates | A4 |
| **Monthly** | Retention summary report, capacity planning | A4 |
| **Quarterly** | Compliance audit, legal hold review | A5 |
| **Annually** | Retention period review, key rotation | A6 |

---

## Emergency Procedures

### Legal Hold Violation (File Deleted Under Hold)
**Severity**: P0
1. **Immediate**: Notify A5, A7
2. **Forensic**: Check backup/restore capability
3. **Legal**: Engage legal counsel
4. **Remediate**: Restore from backup if possible
5. **Report**: Regulatory notification if required

### Retention Job Stuck (Blocking PVC)
**Severity**: P1
1. Kill job: `kubectl delete job <job-name> -n ucies`
2. Check for DB locks: `lsof /data/evidence/evidence.db`
3. Restart affected pods if needed
4. Re-run retention manually

---

## Related Runbooks
- [Constitutional Halt](constitutional-halt.md) — If retention affects constitutional data
- [Gate Failure](gate-failure.md) — If G6/G14 evidence gates fail due to retention

---

## References
- LAW-035 (Retention & Disposition)
- LAW-011, LAW-012 (Audit Trail)
- [ADR-013: Retention Enforcement](../../governance/adrs/ADR-013-retention-enforcement.md)
- `k8s/base/retention-cronjobs.yaml`