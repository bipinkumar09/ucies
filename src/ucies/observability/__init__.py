"""UCIES Ω∞ Observability Package.

Provides:
- Prometheus metrics collection
- Structured JSON logging with constitutional context
- OpenTelemetry distributed tracing
- Prometheus alerting rules
"""

from .alerting import (
    ALERT_RULES,
    AlertCategory,
    AlertRule,
    AlertSeverity,
    generate_prometheus_rules_yaml,
    write_prometheus_rules,
)
from .logging import (
    LogCategory,
    LogContext,
    LogLevel,
    configure_logging,
    get_logger,
    log_api_request,
    log_audit,
    log_constitutional_halt,
    log_database_operation,
    log_evidence_operation,
    log_gate_evaluation,
    log_law_enforcement,
    log_remediation,
    log_review_workflow,
    log_security_event,
)
from .metrics import (
    MetricLabels,
    MetricsConfig,
    UCIMetrics,
    get_metrics,
    init_metrics,
    metrics_middleware,
    time_gate_evaluation,
)
from .tracing import (
    TracingConfig,
    UCITracer,
    add_span_event,
    get_current_span,
    get_tracer,
    init_tracing,
    set_span_attribute,
    trace_assessment,
    trace_database_operation,
    trace_gate_evaluation,
    trace_law_enforcement,
)

__all__ = [
    # Alerting
    "ALERT_RULES",
    "AlertCategory",
    "AlertRule",
    "AlertSeverity",
    "LogCategory",
    "LogContext",
    "LogLevel",
    "MetricLabels",
    "MetricsConfig",
    "TracingConfig",
    # Metrics
    "UCIMetrics",
    # Tracing
    "UCITracer",
    "add_span_event",
    # Logging
    "configure_logging",
    "generate_prometheus_rules_yaml",
    "get_current_span",
    "get_logger",
    "get_metrics",
    "get_tracer",
    "init_metrics",
    "init_tracing",
    "log_api_request",
    "log_audit",
    "log_constitutional_halt",
    "log_database_operation",
    "log_evidence_operation",
    "log_gate_evaluation",
    "log_law_enforcement",
    "log_remediation",
    "log_review_workflow",
    "log_security_event",
    "metrics_middleware",
    "set_span_attribute",
    "time_gate_evaluation",
    "trace_assessment",
    "trace_database_operation",
    "trace_gate_evaluation",
    "trace_law_enforcement",
    "write_prometheus_rules",
]
