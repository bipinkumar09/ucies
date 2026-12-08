# Observability

Comprehensive observability stack for UCIES Ω∞ Constitutional Governance Framework.

## Overview

UCIES implements a full observability stack following the **three pillars**:
- **Metrics** (Prometheus) - Quantitative measurements
- **Logs** (Structured JSON) - Discrete events with context
- **Traces** (OpenTelemetry) - Request flow across services

---

## Metrics (Prometheus)

### Metrics Endpoint

```
GET /metrics
```

Exposes Prometheus-format metrics on port 9090.

### Key Metrics

#### Assessment Metrics

| Metric | Type | Description |
|--------|------|-------------|
| `ucies_assessments_total` | Counter | Total assessments by type/result |
| `ucies_assessment_duration_seconds` | Histogram | End-to-end assessment latency |
| `ucies_assessment_gates_total` | Counter | Gates evaluated per assessment |

#### Gate Metrics

| Metric | Type | Labels | Description |
|--------|------|--------|-------------|
| `ucies_gate_evaluations_total` | Counter | `gate_id`, `result` | Gate evaluations |
| `ucies_gate_evaluation_duration_seconds` | Histogram | `gate_id` | Gate latency |
| `ucies_gate_failures_total` | Counter | `gate_id`, `failure_mode` | Gate failures by mode |
| `ucies_gate_score` | Gauge | `gate_id` | Current gate score |

#### Constitutional Metrics

| Metric | Type | Labels | Description |
|--------|------|--------|-------------|
| `ucies_constitutional_halt_active` | Gauge | — | 1 if halt active |
| `ucies_constitutional_halts_total` | Counter | `trigger_reason` | Halt activations |
| `ucies_law_violations_total` | Counter | `law_id` | Law violations detected |

#### Review Metrics

| Metric | Type | Labels | Description |
|--------|------|--------|-------------|
| `ucies_reviews_total` | Counter | `priority`, `status` | Reviews by priority/status |
| `ucies_review_duration_seconds` | Histogram | `priority` | Review duration |
| `ucies_review_timeouts_total` | Counter | `priority` | Review timeouts |
| `ucies_review_escalations_total` | Counter | `from_authority`, `to_authority` | Escalations |

#### Remediation Metrics

| Metric | Type | Labels | Description |
|--------|------|--------|-------------|
| `ucies_remediation_plans_total` | Counter | `status` | Plans by status |
| `ucies_remediation_duration_seconds` | Histogram | — | Plan duration |
| `ucies_remediation_verifications_total` | Counter | `result` | Verification results |

#### Evidence Metrics

| Metric | Type | Labels | Description |
|--------|------|--------|-------------|
| `ucies_evidence_submitted_total` | Counter | `domain`, `status` | Evidence submissions |
| `ucies_evidence_verification_duration_seconds` | Histogram | — | Verification latency |
| `ucies_database_size_bytes` | Gauge | `memory_class` | DB size per class |

#### System Metrics

| Metric | Type | Description |
|--------|------|-------------|
| `ucies_http_requests_total` | Counter | HTTP requests by method/path/status |
| `ucies_http_request_duration_seconds` | Histogram | HTTP latency |
| `ucies_active_assessments` | Gauge | Currently running assessments |
| `ucies_pending_reviews` | Gauge | Reviews awaiting action |

### Prometheus Scraping

```yaml
# ServiceMonitor (k8s/base/servicemonitor.yaml)
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: ucies-api
  namespace: ucies
spec:
  selector:
    matchLabels:
      app.kubernetes.io/name: ucies
  endpoints:
    - port: metrics
      path: /metrics
      interval: 30s
  namespaceSelector:
    matchNames:
      - ucies
```

### Grafana Dashboards

Two dashboards deployed via `k8s/base/grafana-dashboards.yaml`:

#### 1. UCIES Overview
- Assessment throughput (req/s)
- Pass/fail rates
- Constitutional halt status
- Active reviews
- Gate evaluation latency (p50, p95, p99)

#### 2. UCIES Gate Deep Dive
- Per-gate pass/fail rates
- Failure mode breakdown
- Law violation trends
- Evidence submission rates
- Remediation plan status

---

## Logging (Structured JSON)

### Log Format

All logs emitted as structured JSON:

```json
{
  "timestamp": "2026-01-15T10:30:00.123Z",
  "level": "INFO",
  "logger": "ucies.assessment.orchestrator",
  "message": "Assessment started",
  "assessment_id": "asm-abc123",
  "assessment_type": "FULL",
  "caller_identity": "analyst:A2:ucies:assessment:execute",
  "trace_id": "0123456789abcdef",
  "span_id": "0123456789abcdef",
  "fields": {
    "target_type": "knowledge",
    "target_id": "kn-abc123"
  }
}
```

### Log Levels

| Level | Use Case |
|-------|----------|
| `DEBUG` | Detailed diagnostic info |
| `INFO` | General operational events |
| `WARNING` | Unexpected but handled |
| `ERROR` | Operation failed |
| `CRITICAL` | System-level failure |

### Key Log Events

| Event | Level | Context |
|-------|-------|---------|
| Assessment started | INFO | assessment_id, type, caller |
| Gate evaluation start | DEBUG | assessment_id, gate_id |
| Gate evaluation complete | INFO | assessment_id, gate_id, passed, duration |
| Constitutional halt triggered | CRITICAL | assessment_id, reason, gates |
| Review created | INFO | review_id, priority, assessment_id |
| Review decision recorded | INFO | review_id, decision, reviewer |
| Remediation plan created | INFO | plan_id, assessment_id, gates |
| Evidence submitted | INFO | evidence_id, domain, status |
| Evidence verified | DEBUG | evidence_id, valid |
| Knowledge state transition | INFO | knowledge_id, from_state, to_state |

### Log Aggregation (Loki)

```yaml
# Loki configuration for UCIES logs
scrape_configs:
  - job_name: ucies
    kubernetes_sd_configs:
      - role: pod
        namespaces:
          names:
            - ucies
    relabel_configs:
      - source_labels: [__meta_kubernetes_pod_label_app_kubernetes_io_name]
        action: keep
        regex: ucies
```

---

## Tracing (OpenTelemetry)

### Configuration

```python
# src/ucies/observability/tracing.py
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.resources import Resource

def init_tracing(service_name: str = "ucies-api"):
    resource = Resource.create({
        "service.name": service_name,
        "service.version": "1.0.0",
    })
    
    provider = TracerProvider(resource=resource)
    
    exporter = OTLPSpanExporter(
        endpoint="http://otel-collector:4317",
        insecure=True,
    )
    
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    
    return trace.get_tracer(__name__)
```

### Instrumented Operations

| Operation | Span Name | Attributes |
|-----------|-----------|------------|
| Assessment request | `ucies.assessment.run` | assessment_id, type, caller |
| Gate evaluation | `ucies.gate.evaluate` | gate_id, assessment_id |
| Evidence storage | `ucies.evidence.store` | evidence_id, domain |
| Knowledge transition | `ucies.knowledge.transition` | knowledge_id, from_state, to_state |
| Review decision | `ucies.review.decide` | review_id, decision, reviewer |
| Remediation action | `ucies.remediation.execute` | plan_id, action_id |
| Database query | `ucies.db.query` | memory_class, operation |
| HTTP request | `http.request` | method, path, status |

### Context Propagation

```python
# Automatic context propagation via middleware
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor

FastAPIInstrumentor.instrument_app(app)
HTTPXClientInstrumentor().instrument()
```

### Trace Sampling

```yaml
# Trace sampling configuration
OTEL_TRACES_SAMPLER: "parentbased_traceidratio"
OTEL_TRACES_SAMPLER_ARG: "0.1"  # 10% of traces
```

---

## Alerting

See [Alerting Runbook](alerting.md) for complete alert rules and runbooks.

### Alert Categories

| Category | Severity | Response Time |
|----------|----------|---------------|
| Constitutional | P1 (Critical) | Immediate |
| Availability | P2 (Warning) | 1 hour |
| Performance | P2 (Warning) | 1 hour |
| Capacity | P3 (Info) | 24 hours |
| Data Quality | P3 (Info) | 24 hours |
| Operational | P2/P3 | 1-24 hours |

---

## Health Checks

### Liveness Probe

```http
GET /health/live
```

Returns `{"alive": true}` if process running.

### Readiness Probe

```http
GET /health/ready
```

Returns detailed readiness:

```json
{
  "ready": true,
  "constitutional_halt_active": false,
  "components": {
    "database": "healthy",
    "gate_engine": "healthy",
    "memory_stores": "healthy",
    "evidence_store": "healthy",
    "knowledge_store": "healthy",
    "decision_store": "healthy"
  },
  "checks": {
    "db_connections": 7,
    "pending_assessments": 3,
    "pending_reviews": 1
  }
}
```

### Detailed Health

```http
GET /health/detailed
```

Returns full system health including versions, uptime, resource usage.

---

## Dashboard Panels

### Key Panels to Monitor

1. **Assessment Throughput** - req/s over time
2. **Pass Rate** - % passing assessments (target >95%)
3. **Constitutional Halt** - Binary status (0/1)
4. **Gate Latency** - p95 per gate (target <2s)
5. **Review Queue** - Pending reviews by priority
6. **Evidence Growth** - DB size per memory class
7. **Remediation Backlog** - Plans in progress >24h
8. **Error Rate** - 5xx errors (target <0.1%)
9. **Resource Usage** - CPU/Memory per pod

---

## Runbook Links

Each alert includes a `runbook` label linking to:
- `constitutional-halt-response` - [Runbook](runbooks/constitutional-halt.md)
- `api-down` - [Runbook](runbooks/api-down.md)
- `critical-gate-failures` - [Runbook](runbooks/gate-failure.md)
- `review-timeout-constitutional` - [Runbook](runbooks/review-timeout.md)
- `remediation-overdue` - [Runbook](runbooks/remediation-overdue.md)
- `cross-domain-failures` - [Runbook](runbooks/cross-domain-contamination.md)
- `disk-space-low` - [Runbook](runbooks/retention-enforcement.md)
