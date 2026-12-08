# SLO/SLA Definitions

Service Level Objectives and Agreements for UCIES Ω∞ Constitutional Governance Framework.

---

## Definitions

| Term | Definition |
|------|------------|
| **SLI** | Service Level Indicator — measurable metric |
| **SLO** | Service Level Objective — target for SLI |
| **SLA** | Service Level Agreement — contractual commitment with consequences |
| **Error Budget** | Inverse of SLO (100% - SLO) — spend on releases, risk |

---

## Service Tiers

| Tier | Description | SLA Target | Customer |
|------|-------------|------------|----------|
| **Constitutional** | Core governance (halts, reviews, decisions) | 99.99% | All |
| **Assessment** | CACA pipeline execution | 99.9% | All |
| **API** | REST/gRPC interface | 99.95% | All |
| **Observability** | Metrics, logs, traces | 99.9% | Internal |
| **Storage** | MEM-* databases | 99.99% | All |

---

## Constitutional Tier SLOs (Highest Priority)

### Constitutional Halt Detection
| SLI | SLO | Measurement |
|-----|-----|-------------|
| Halt detection latency | ≤1 second | Time from gate failure to `ucies_constitutional_halt_active=1` |
| Halt propagation | ≤5 seconds | Time to all pods seeing halt |
| Halt lift execution | ≤30 seconds | Time from A5 lift command to `halt_active=0` |

### Review Workflow
| SLI | SLO | Measurement |
|-----|-----|-------------|
| Review assignment | ≤5 min | Time from evidence package to reviewer assigned |
| Constitutional review start | ≤2 hours | Time from assignment to A5+ review start |
| Constitutional review decision | ≤24 hours | Time from start to decision (PASS/LIFT/REMEDIATE) |

### Evidence Integrity
| SLI | SLO | Measurement |
|-----|-----|-------------|
| Evidence write durability | 100% | fsync on every append (WAL) |
| Evidence verification | 100% | Merkle root verification on read |
| Signature verification | 100% | COSE signature verify on every package read |

---

## Assessment Tier SLOs

### Assessment Execution
| SLI | SLO (RAPID) | SLO (FULL) | Measurement |
|-----|-------------|------------|-------------|
| Assessment latency (p95) | ≤30 seconds | ≤180 seconds | Gate pipeline completion |
| Assessment success rate | ≥99.5% | ≥99% | `result != FAILED` (excl. constitutional halts) |
| Gate evaluation latency (p95) | ≤5 seconds | ≤10 seconds | Per-gate evaluation time |
| Concurrent assessments | ≥10 | ≥5 | Max parallel without degradation |

### Evidence Package
| SLI | SLO | Measurement |
|-----|-----|-------------|
| Package creation latency | ≤2 seconds | Evidence assembly + signing |
| Package verification | ≤500ms | Offline COSE verify |
| Package storage durability | 99.999999999% (11 9s) | SQLite WAL + PVC backup |

---

## API Tier SLOs

### REST API
| SLI | SLO | Measurement |
|-----|-----|-------------|
| Availability | 99.95% | `up{job="ucies-api"} == 1` over 30d |
| Latency (p50) | ≤100ms | `/health/ready`, `/api/v1/assessments` |
| Latency (p95) | ≤500ms | All endpoints |
| Latency (p99) | ≤1s | All endpoints |
| Error rate (5xx) | ≤0.1% | `rate(5xx)/rate(total) < 0.001` |
| Rate limit accuracy | 100% | No false positives/negatives |

### Authentication/Authorization
| SLI | SLO | Measurement |
|-----|-----|-------------|
| Auth decision latency | ≤10ms | Authority check + identity resolution |
| Authority enforcement | 100% | No unauthorized access in audit logs |

---

## Storage Tier SLOs

### Database Operations
| SLI | SLO | Measurement |
|-----|-----|-------------|
| Read latency (p95) | ≤50ms | SQLite SELECT with WAL |
| Write latency (p95) | ≤100ms | SQLite INSERT with fsync |
| Backup completion | 100% daily | CronJob success rate |
| Backup restore (RTO) | ≤4 hours | Full restore test quarterly |
| Backup restore (RPO) | ≤24 hours | Daily snapshots |

### Retention Compliance
| SLI | SLO | Measurement |
|-----|-----|-------------|
| Retention enforcement | 100% | No over-retention detected in audit |
| Legal hold compliance | 100% | No deletion of held resources |
| Disposition audit | 100% | Every deletion logged with authority |

---

## Observability Tier SLOs

| SLI | SLO | Measurement |
|-----|-----|-------------|
| Metric availability | 99.9% | Prometheus scrape success |
| Trace ingestion | 99.9% | OTEL collector acceptance |
| Log ingestion | 99.9% | Loki/Elastic acceptance |
| Alert delivery | 99.9% | Alertmanager → PagerDuty/Slack |
| Dashboard availability | 99.9% | Grafana reachable |

---

## Error Budgets

| Tier | SLO | Monthly Error Budget | Quarterly Error Budget |
|------|-----|---------------------|------------------------|
| Constitutional Halt Detection | 99.99% (≤1s) | 4.3 min | 13 min |
| Review Assignment | 99.9% (≤5min) | 43 min | 2.2 hours |
| Constitutional Review Decision | 99% (≤24h) | 7.2 hours | 21.6 hours |
| Assessment Latency (RAPID) | 99.5% (≤30s) | 3.6 hours | 10.8 hours |
| Assessment Latency (FULL) | 99% (≤180s) | 7.2 hours | 21.6 hours |
| API Availability | 99.95% | 21.6 min | 65 min |
| API Latency (p95) | 99% (≤500ms) | 7.2 hours | 21.6 hours |
| Storage Read Latency | 99.9% (≤50ms) | 43 min | 2.2 hours |

### Error Budget Policy
- **>50% budget remaining**: Normal releases, feature work
- **25-50% budget**: Release freeze for non-critical; focus on reliability
- **<25% budget**: All-hands reliability sprint; no non-emergency changes
- **Budget exhausted**: Incident review, A6 governance decision required

---

## SLA Commitments (Contractual)

### Enterprise SLA
| Metric | Target | Credit |
|--------|--------|--------|
| Constitutional API Availability | 99.99% | 10% per 0.01% below |
| Assessment Pipeline Availability | 99.9% | 5% per 0.01% below |
| Review SLA (Constitutional) | 24 hours | 10% per hour over |
| Data Durability | 11 9s | Full refund + damages |

### Standard SLA
| Metric | Target | Credit |
|--------|--------|--------|
| API Availability | 99.95% | 5% per 0.01% below |
| Assessment Latency (p95) | Per tier | Service credits per tier |

---

## Measurement & Reporting

### Data Sources
- **Prometheus**: All latency, availability, error rate SLIs
- **MEM-D**: Constitutional events, review timestamps
- **MEM-P**: Assessment execution traces
- **Grafana**: Dashboard for real-time SLO burn rate

### Reporting Cadence
| Report | Frequency | Audience |
|--------|-----------|----------|
| SLO Dashboard | Real-time | All engineers |
| SLO Burn Alert | Continuous | On-call |
| Weekly SLO Review | Weekly | A4+, Platform |
| Monthly SLA Report | Monthly | A6, Customers |
| Quarterly Business Review | Quarterly | A7, Executives |

### Burn Rate Alerting
```promql
# Fast burn (2% of budget in 1h) - Page
(
  (1 - slo_target) * 0.02 / 1h
) < rate(sli_bad_events[1h])

# Slow burn (5% of budget in 6h) - Ticket
(
  (1 - slo_target) * 0.05 / 6h
) < rate(sli_bad_events[6h])
```

---

## Consequences of Breach

### Internal (Error Budget)
| Budget State | Action |
|--------------|--------|
| <50% | Reliability sprint prioritized |
| <25% | Feature freeze, all-hands reliability |
| Exhausted | A6 review, architectural changes mandated |

### External (SLA)
| Breach | Remedy |
|--------|--------|
| Monthly availability < target | Service credits per contract |
| Consecutive months < target | Contract renegotiation |
| Data loss | Full liability per DPA |

---

## Continuous Improvement

### SLO Review Process
1. **Monthly**: A4 reviews burn rates, adjusts if needed
2. **Quarterly**: A6 reviews SLO targets against business needs
3. **Annually**: A7 ratifies SLA commitments

### Historical Targets
| Period | Constitutional API | Assessment RAPID | Assessment FULL |
|--------|-------------------|------------------|-----------------|
| 2025 Q1 | 99.9% | 99% / 60s | 98% / 300s |
| 2025 Q2 | 99.95% | 99.5% / 30s | 99% / 180s |
| 2025 Q3 | 99.99% | 99.5% / 30s | 99% / 180s |
| 2025 Q4 (target) | 99.99% | 99.9% / 30s | 99.5% / 180s |

---

## Related Documents
- [Escalation Matrix](escalation-matrix.md)
- [Observability Operations](../operations/observability.md)
- [Alerting Rules](../operations/alerting.md)
- [Incident Postmortem Template](../governance/incident-postmortem-template.md)