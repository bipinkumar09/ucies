# Alerting Rules & Runbooks

Complete alerting configuration and response procedures for UCIES.

## Alert Rules Summary

All alerts defined in `src/ucies/observability/alerting.py` and deployed via `k8s/base/prometheus-rules.yaml`.

### P1 - Critical (Immediate Response)

| Alert | Expression | Duration | Runbook |
|-------|------------|----------|---------|
| `UCIESConstitutionalHaltActive` | `ucies_constitutional_halt_active == 1` | 0s | [Constitutional Halt](#constitutional-halt-active) |
| `UCIESConstitutionalHaltRate` | `rate(ucies_constitutional_halts_total[5m]) > 0.1` | 1m | [Halt Rate](#constitutional-halt-rate) |
| `UCIESCriticalGateFailureRate` | `rate(ucies_gate_evaluations_total{result="failed",gate_id=~"G1\|G5\|G6\|G7\|G11\|G14\|G15\|G16"}[5m]) > 0.05` | 2m | [Critical Gate Failures](#critical-gate-failure-rate) |

### P2 - Warning (1 Hour Response)

| Alert | Expression | Duration | Runbook |
|-------|------------|----------|---------|
| `UCIESApiDown` | `up{job="ucies-api"} == 0` | 1m | [API Down](#api-down) |
| `UCIESApiHighErrorRate` | `rate(ucies_http_requests_total{status_code=~"5.."}[5m]) > 0.05` | 2m | [High Error Rate](#high-api-error-rate) |
| `UCIESApiHighLatency` | `histogram_quantile(0.95, rate(ucies_http_request_duration_seconds_bucket[5m])) > 2` | 5m | [High Latency](#high-api-latency) |
| `UCIESReviewTimeoutCritical` | `rate(ucies_review_timeouts_total{priority="CONSTITUTIONAL"}[10m]) > 0` | 0s | [Review Timeout](#review-timeout-constitutional) |
| `UCIESReviewTimeoutHigh` | `rate(ucies_review_timeouts_total{priority="HIGH"}[15m]) > 0.1` | 5m | [Review Timeout](#review-timeout-high) |
| `UCIESReviewBacklog` | `ucies_reviews_total{review_status="PENDING"} > 10` | 10m | [Review Backlog](#review-backlog) |
| `UCIESReviewEscalationRate` | `rate(ucies_review_escalations_total[15m]) > 0.05` | 5m | [Review Escalations](#review-escalation-rate) |
| `UCIESRemediationOverdue` | `ucies_remediation_plans_total{remediation_status="IN_PROGRESS"} and (time() - ucies_remediation_plan_started_timestamp) > 86400` | 0s | [Remediation Overdue](#remediation-overdue) |
| `UCIESRemediationFailureRate` | `rate(ucies_remediation_verifications_total{result="failed"}[1h]) > 0.1` | 10m | [Remediation Failures](#remediation-failure-rate) |
| `UCIESDiskSpaceLow` | `(kubelet_volume_stats_available_bytes / kubelet_volume_stats_capacity_bytes) < 0.15` | 5m | [Disk Space Low](#disk-space-low) |

### P3 - Info (24 Hour Response)

| Alert | Expression | Duration | Runbook |
|-------|------------|----------|---------|
| `UCIESHighMemoryUsage` | `container_memory_usage_bytes / container_spec_memory_limit_bytes > 0.85` | 10m | [High Memory](#high-memory-usage) |
| `UCIESHighCPUUsage` | `rate(container_cpu_usage_seconds_total[5m]) / container_spec_cpu_quota * container_spec_cpu_period > 0.85` | 15m | [High CPU](#high-cpu-usage) |
| `UCIESDatabaseSizeGrowth` | `rate(ucies_database_size_bytes[1h]) > 100000000` | 30m | [Database Growth](#database-size-growth) |
| `UCIESCrossDomainValidationFailures` | `rate(ucies_cross_domain_validations_total{result="failed"}[15m]) > 0.02` | 10m | [Cross-Domain Failures](#cross-domain-validation-failures) |
| `UCIESEvidencePackageFailures` | `rate(ucies_evidence_packages_total{result="failed"}[15m]) > 0.01` | 10m | [Evidence Package Failures](#evidence-package-failures) |
| `UCIESDatabaseOperationErrors` | `rate(ucies_database_operations_total{result="failed"}[5m]) > 0.01` | 5m | [Database Errors](#database-operation-errors) |
| `UCIESLawViolationTrend` | `rate(ucies_law_enforcements_total{result="failed"}[1h]) > 0.1` | 30m | [Law Violations](#law-violation-trend) |
| `UCIESAssessmentFailureRate` | `rate(ucies_assessments_total{result="failed"}[15m]) > 0.1` | 10m | [Assessment Failures](#assessment-failure-rate) |

---

## Runbooks

### Constitutional Halt Active

**Alert**: `UCIESConstitutionalHaltActive`  
**Severity**: P1 - Immediate  
**Escalation**: Immediate (A5+ required)

#### Description
LAW-030 triggered constitutional halt. All operations suspended pending A5+ review (LAW-036).

#### Diagnosis
```bash
# Check halt status
curl -H "X-Caller-Identity: ops:A5:ucies:ops" https://api.ucies.example.com/halt/status

# Get halt details
curl -H "X-Caller-Identity: ops:A5:ucies:ops" https://api.ucies.example.com/halt/status | jq .

# Check which assessment triggered it
curl -H "X-Caller-Identity: ops:A5:ucies:ops" https://api.ucies.example.com/assessments?status=FAILED | jq .
```

#### Resolution
1. **Identify failed assessment** - Check recent FAILED assessments
2. **Review gate failures** - Focus on critical gates (G1, G5, G6, G7, G11, G14, G15, G16)
3. **Initiate A5+ review** - If not auto-created:
   ```bash
   curl -X POST -H "X-Caller-Identity: governor:A5:ucies:governance" \
     https://api.ucies.example.com/reviews \
     -d '{"assessment_id": "asm-xxx", "priority": "CONSTITUTIONAL"}'
   ```
4. **Reviewer examines evidence** - Use review evidence endpoint
5. **Record decision** - APPROVE (lifts halt), CONDITIONAL_PASS, REJECT, or ESCALATE
6. **Verify halt lifted** - Check `/halt/status`

#### Prevention
- Monitor gate failure rates proactively
- Ensure evidence quality before submission
- Regular constitutional compliance checks

---

### Constitutional Halt Rate

**Alert**: `UCIESConstitutionalHaltRate`  
**Severity**: P1 - Immediate  
**Escalation**: Immediate

#### Description
Constitutional halts occurring at high rate indicating systemic governance failures.

#### Diagnosis
```bash
# Check halt history
curl -H "X-Caller-Identity: ops:A5:ucies:ops" https://api.ucies.example.com/halt/history

# Check gate failure patterns
curl -H "X-Caller-Identity: ops:A5:ucies:ops" "https://api.ucies.example.com/metrics" | grep ucies_gate_evaluations_total
```

#### Resolution
1. **Identify common failure patterns** - Which gates failing most?
2. **Check evidence quality pipeline** - Are submitters providing valid evidence?
3. **Review gate configurations** - Any recent changes to gate thresholds?
4. **Escalate to A6 (Architect)** - May need law/gate modifications
5. **Implement preventive measures** - Pre-submission validation, training

---

### Critical Gate Failure Rate

**Alert**: `UCIESCriticalGateFailureRate`  
**Severity**: P1 - Immediate  
**Escalation**: Immediate

#### Description
Critical gates (G1, G5, G6, G7, G11, G14, G15, G16) failing at high rate.

#### Diagnosis
```bash
# Per-gate failure breakdown
curl -H "X-Caller-Identity: ops:A5:ucies:ops" "https://api.ucies.example.com/metrics" | grep ucies_gate_failures_total

# Check specific gate details
curl -H "X-Caller-Identity: analyst:A2:ucies:assessment" https://api.ucies.example.com/gates/G5/evaluate -d '{"assessment_id": "asm-xxx"}'
```

#### Resolution by Gate

| Gate | Common Causes | Resolution |
|------|---------------|------------|
| G1 Provenance | Missing hashes, Merkle failure | Re-submit evidence with hashes |
| G5 Epistemic | Status propagation, hidden assumptions | Fix status chain, declare assumptions |
| G6 Min Evidence | Below threshold | Collect more evidence |
| G7 Audit Trail | Log gaps, role violations | Fix process, ensure separation |
| G11 Knowledge State | Illegal transitions, isolation breach | Fix state machine, validate imports |
| G14 Evidence Sufficiency | Collective insufficiency, role violations | Add evidence, fix responsibility separation |
| G15 Governance | Critical gate failures | Address underlying gate failures |
| G16 Alignment | Canonical violations, law violations | Fix duplicates, address law violations |

---

### API Down

**Alert**: `UCIESApiDown`  
**Severity**: P2 - 1 Hour  
**Escalation**: On-call engineer

#### Diagnosis
```bash
# Check pod status
kubectl get pods -n ucies -l app.kubernetes.io/component=api

# Check logs
kubectl logs -n ucies -l app.kubernetes.io/component=api --tail=100

# Check events
kubectl get events -n ucies --sort-by=.metadata.creationTimestamp
```

#### Resolution
1. **Pod not running** - Check CrashLoopBackOff, OOMKilled, ImagePullBackOff
2. **Service/Ingress issue** - Verify Service endpoints, Ingress configuration
3. **Dependency failure** - Check database connectivity, OTEL collector
4. **Resource exhaustion** - Check CPU/memory limits, PVC space

---

### High API Error Rate

**Alert**: `UCIESApiHighErrorRate`  
**Severity**: P2 - 1 Hour

#### Diagnosis
```bash
# Check error breakdown
curl -H "X-Caller-Identity: ops:A5:ucies:ops" "https://api.ucies.example.com/metrics" | grep ucies_http_requests_total

# Check logs for 5xx errors
kubectl logs -n ucies -l app.kubernetes.io/component=api | grep "status_code.*5"
```

#### Resolution
1. **Constitutional halt** - Check if halt active (returns 503)
2. **Gate engine errors** - Check gate evaluation logs
3. **Database errors** - Check SQLite connection issues
4. **Upstream dependencies** - OTEL, external domain sources

---

### High API Latency

**Alert**: `UCIESApiHighLatency`  
**Severity**: P2 - 1 Hour

#### Diagnosis
```bash
# Check latency percentiles
curl -H "X-Caller-Identity: ops:A5:ucies:ops" "https://api.ucies.example.com/metrics" | grep ucies_http_request_duration_seconds_bucket

# Check gate evaluation times
curl ... | grep ucies_gate_evaluation_duration_seconds
```

#### Resolution
1. **Scale pods** - HPA may need adjustment
2. **Optimize gate evaluation** - Check for slow gates
3. **Database performance** - Check SQLite contention, consider PostgreSQL
4. **Resource limits** - Increase CPU/memory if throttled

---

### Review Timeout (Constitutional)

**Alert**: `UCIESReviewTimeoutCritical`  
**Severity**: P2 - Immediate  
**Escalation**: A7 (Sovereign)

#### Description
CONSTITUTIONAL priority review timed out. Requires immediate A7 escalation per LAW-036.

#### Resolution
1. **Auto-escalation** - Should have escalated to A7 automatically
2. **Contact A7** - Sovereign must decide
3. **If no A7 available** - Emergency protocol: A6 can act with documentation
4. **Post-mortem** - Why did review timeout? Reviewer capacity? Process?

---

### Review Timeout (High)

**Alert**: `UCIESReviewTimeoutHigh`  
**Severity**: P2 - 1 Hour  
**Escalation**: A6 (Architect)

#### Resolution
1. **Check reviewer load** - `ucies_reviewer_load` metric
2. **Reassign** - Move to available reviewer
3. **Escalate to A6** - If no reviewers available
4. **Capacity planning** - Add reviewers if chronic

---

### Review Backlog

**Alert**: `UCIESReviewBacklog`  
**Severity**: P2 - 1 Hour

#### Resolution
1. **Check pending count** - `ucies_reviews_total{review_status="PENDING"}`
2. **Assign reviewers** - Use round-robin with load balancing
3. **Escalate old reviews** - >24h pending → escalate
4. **Add reviewer capacity** - If chronic backlog

---

### Review Escalation Rate

**Alert**: `UCIESReviewEscalationRate`  
**Severity**: P2 - 1 Hour

#### Resolution
1. **Analyze escalation reasons** - Authority gaps? Conflicting decisions?
2. **Review authority matrix** - Are reviewers at correct level?
3. **Training** - Reviewers may need guidance on decision criteria

---

### Remediation Overdue

**Alert**: `UCIESRemediationOverdue`  
**Severity**: P2 - Immediate

#### Resolution
1. **Check plan status** - Why stalled? Blocked on dependencies?
2. **Contact assignee** - Get status update
3. **Reassign if needed** - Different engineer
4. **Escalate** - If >72h overdue, escalate to A5

---

### Remediation Failure Rate

**Alert**: `UCIESRemediationFailureRate`  
**Severity**: P2 - 1 Hour

#### Resolution
1. **Check verification failures** - Which gates still failing?
2. **Review remediation actions** - Were correct actions taken?
3. **Root cause analysis** - Deeper issue than symptoms?
4. **Consider conditional pass** - If remediation infeasible

---

### Disk Space Low

**Alert**: `UCIESDiskSpaceLow`  
**Severity**: P2 - 1 Hour

#### Diagnosis
```bash
# Check PVC usage
kubectl exec -n ucies deployment/ucies-api -- df -h /data

# Check per-database size
kubectl exec -n ucies deployment/ucies-api -- ls -lh /data/*/*.db
```

#### Resolution
1. **Clean working memory** - `MEM-W` auto-clears on restart
2. **Enforce retention** - Run retention CronJob manually
3. **Expand PVC** - `kubectl patch pvc ucies-data-evidence -p '{"spec":{"resources":{"requests":{"storage":"100Gi"}}}}'`
4. **Archive old data** - Move to cold storage

---

### High Memory Usage

**Alert**: `UCIESHighMemoryUsage`  
**Severity**: P3 - 24 Hours

#### Resolution
1. **Check for leaks** - Monitor over time
2. **Scale HPA** - Increase max replicas
3. **Optimize queries** - Reduce memory footprint
4. **Increase limits** - If consistently high

---

### High CPU Usage

**Alert**: `UCIESHighCPUUsage`  
**Severity**: P3 - 24 Hours

#### Resolution
1. **Check gate evaluation load** - Many parallel assessments?
2. **Scale HPA** - Increase replicas
3. **Profile CPU** - Identify hot paths
4. **Optimize gate engine** - Cache, parallelize

---

### Database Size Growth

**Alert**: `UCIESDatabaseSizeGrowth`  
**Severity**: P3 - 24 Hours

#### Resolution
1. **Identify growing class** - `ucies_database_size_bytes` by `memory_class`
2. **Check retention enforcement** - CronJob running?
3. **Evidence accumulation** - Large assessments generating lots of evidence?
4. **Plan migration** - SQLite → PostgreSQL for large datasets

---

### Cross-Domain Validation Failures

**Alert**: `UCIESCrossDomainValidationFailures`  
**Severity**: P3 - 24 Hours

#### Resolution
1. **Check contamination alerts** - Which domains?
2. **Review domain sync** - External sources changed?
3. **Update contamination rules** - Thresholds may need adjustment
4. **Quarantine imports** - Prevent contaminated knowledge entering MEM-K

---

### Evidence Package Failures

**Alert**: `UCIESEvidencePackageFailures`  
**Severity**: P3 - 24 Hours

#### Resolution
1. **Check package generation logs** - Serialization errors?
2. **Verify evidence integrity** - Hash mismatches?
3. **Check Merkle tree** - Corrupted evidence store?
4. **Re-build packages** - For affected assessments

---

### Database Operation Errors

**Alert**: `UCIESDatabaseOperationErrors`  
**Severity**: P3 - 24 Hours

#### Resolution
1. **Check SQLite errors** - Locked, corrupt, disk full?
2. **Connection pooling** - Too many concurrent connections?
3. **WAL mode** - Ensure WAL enabled for concurrency
4. **Consider PostgreSQL** - For high-concurrency workloads

---

### Law Violation Trend

**Alert**: `UCIESLawViolationTrend`  
**Severity**: P3 - 24 Hours

#### Resolution
1. **Identify violated laws** - `ucies_law_violations_total` by `law_id`
2. **Check gate mappings** - Which gates enforce these laws?
3. **Root cause** - Process issue? Evidence quality? Tool bug?
4. **Remediate** - Fix underlying cause, not just symptoms

---

### Assessment Failure Rate

**Alert**: `UCIESAssessmentFailureRate`  
**Severity**: P3 - 24 Hours

#### Resolution
1. **Break down by type** - FULL, TARGETED, RAPID, DOMAIN, REMEDIATION
2. **Check gate failures** - Which gates causing failures?
3. **Review submitter quality** - Training needed?
4. **Pre-validation** - Add client-side validation

---

## Notification Channels

| Severity | Channels |
|----------|----------|
| P1 (Critical) | PagerDuty, Slack #ucies-critical, SMS, Phone |
| P2 (Warning) | Slack #ucies-alerts, Email |
| P3 (Info) | Slack #ucies-info, Email (daily digest) |

## Silencing

```bash
# Silence alert for maintenance
amtool silence add --duration=2h --author=ops --comment="Planned maintenance" alertname=UCIESApiDown

# Silence by label
amtool silence add --duration=1h alertname=UCIESHighMemoryUsage namespace=ucies
```

## Testing Alerts

```bash
# Test alert rule
promtool test rules k8s/base/prometheus-rules.yaml

# Fire test alert
curl -X POST http://alertmanager:9093/api/v1/alerts -d '[{
  "labels": {"alertname": "UCIESConstitutionalHaltActive", "severity": "critical"},
  "annotations": {"summary": "Test alert"},
  "generatorURL": "http://test"
}]'
```
