# ADR-011: OpenTelemetry + Prometheus + Grafana Stack

**Status**: Accepted
**Date**: 2025-07-01
**Deciders**: A6 Governance Board
**Consulted**: A5 Constitutional Officers, Platform Team, SRE Team

## Context

UCIES requires comprehensive observability for:
- **Constitutional metrics**: Halt status, gate results, law enforcement
- **Operational metrics**: API latency, error rates, throughput
- **Business metrics**: Assessment volumes, review times, remediation rates
- **Distributed traces**: Assessment execution, gate evaluation, review workflow
- **Logs**: Structured, correlated with traces

Options considered:
1. **Datadog** (SaaS, expensive, vendor lock-in)
2. **New Relic** (SaaS, similar concerns)
3. **OpenTelemetry + Prometheus + Grafana** (open source, CNCF)
4. **Elastic Stack** (ELK, resource intensive)
5. **Custom** (not recommended)

## Decision

**OpenTelemetry (OTEL) + Prometheus + Grafana** as the standard observability stack.

### Rationale

| Factor | OTEL+Prom+Grafana | Datadog | New Relic | Elastic | Custom |
|--------|-------------------|---------|-----------|---------|--------|
| **Cost** | Infrastructure only | High per-host | High per-host | High | Dev time |
| **Standards** | CNCF, OTEL native | Proprietary | Proprietary | Open | N/A |
| **Constitutional fit** | Full control | Limited | Limited | Medium | Full |
| **K8s native** | Yes (Operator) | Yes | Yes | Yes | Manual |
| **Trace + Metrics + Logs** | Unified | Unified | Unified | Separate | Custom |
| **Long-term storage** | Thanos/Cortex | Built-in | Built-in | Built-in | Custom |
| **Vendor lock-in** | None | High | High | Medium | None |

## Consequences

### Positive
- **Zero vendor lock-in**: Full data ownership
- **Constitutional audit**: Complete control over metric definitions
- **K8s native**: Prometheus Operator, Grafana Operator
- **Standard instrumentation**: OTEL SDKs, auto-instrumentation
- **Cost predictable**: Infrastructure only

### Negative
- **Operational burden**: Self-managed stack
- **Scaling complexity**: Thanos/Cortex for long-term storage
- **Expertise required**: PromQL, OTEL, Grafana

### Neutral
- **Sampling**: 10% trace sampling default (configurable)
- **Retention**: 30d hot (Prometheus), 1y cold (Thanos/S3)

## Implementation

### Metrics (Prometheus)
```python
# src/ucies/observability/metrics.py
from prometheus_client import Counter, Histogram, Gauge, Info

# Constitutional
ucies_constitutional_halt_active = Gauge(
    "ucies_constitutional_halt_active",
    "Whether constitutional halt is active (1=active, 0=inactive)",
    ["assessment_id", "assessment_type", "error_type"]
)
ucies_constitutional_halts_total = Counter(
    "ucies_constitutional_halts_total",
    "Total constitutional halts triggered",
    ["reason", "authority_level"]
)
ucies_gate_evaluations_total = Counter(
    "ucies_gate_evaluations_total",
    "Gate evaluation results",
    ["gate_id", "result", "assessment_type"]
)
ucies_law_enforcements_total = Counter(
    "ucies_law_enforcements_total",
    "Law enforcement results",
    ["law_id", "result"]
)

# Operational
ucies_http_requests_total = Counter(
    "ucies_http_requests_total",
    "HTTP requests",
    ["method", "endpoint", "status_code"]
)
ucies_http_request_duration_seconds = Histogram(
    "ucies_http_request_duration_seconds",
    "HTTP request latency",
    ["method", "endpoint"],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)
)
ucies_assessments_total = Counter(
    "ucies_assessments_total",
    "Assessment completions",
    ["assessment_type", "result"]
)
ucies_review_timeouts_total = Counter(
    "ucies_review_timeouts_total",
    "Review timeouts",
    ["priority"]
)
```

### Traces (OpenTelemetry)
```python
# src/ucies/observability/tracing.py
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

def setup_tracing(service_name: str = "ucies-api"):
    provider = TracerProvider()
    provider.add_span_processor(
        BatchSpanProcessor(OTLPSpanExporter(endpoint=os.getenv("UCIES_OTEL_EXPORTER_OTLP_ENDPOINT")))
    )
    trace.set_tracer_provider(provider)
    return trace.get_tracer(__name__)

# Usage in gate engine
tracer = setup_tracing()

async def evaluate_gate(gate_id: str, ctx: EvidenceContext) -> GateResult:
    with tracer.start_as_current_span(f"gate.{gate_id}") as span:
        span.set_attribute("ucies.gate_id", gate_id)
        span.set_attribute("ucies.assessment_id", ctx.assessment_id)
        span.set_attribute("ucies.assessment_type", ctx.assessment_type.value)
        # ... evaluation logic
        span.set_attribute("ucies.gate_result", result.status.value)
        return result
```

### Logs (Structured JSON)
```python
# src/ucies/observability/logging.py
import structlog

structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer(),
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# Usage with trace correlation
logger.info(
    "gate_evaluation_started",
    gate_id="G1",
    assessment_id=ctx.assessment_id,
    trace_id=trace.get_current_span().get_span_context().trace_id,
)
```

### Grafana Dashboards
Provisioned via ConfigMap (see `k8s/base/grafana-dashboards.yaml`):
- **UCIES Constitutional**: Halt status, gate pass rates, law enforcement
- **UCIES API**: Latency, errors, throughput, rate limits
- **UCIES Assessment**: Volume, duration, type breakdown, results
- **UCIES Review**: Queue depth, timeout rates, escalation rates
- **UCIES Remediation**: Overdue rate, verification success, extensions
- **UCIES Capacity**: Memory, CPU, disk, database size

## References
- [Observability Operations](../../operations/observability.md)
- [Alerting Rules](../../operations/alerting.md)
- [Prometheus Rules](../../operations/observability.md#prometheus-rules)
- `k8s/base/servicemonitor.yaml`, `k8s/base/prometheus-rules.yaml`, `k8s/base/grafana-dashboards.yaml`