"""UCIES Ω∞ Observability Package.

Provides:
- Prometheus metrics collection
- Structured JSON logging with constitutional context
- OpenTelemetry distributed tracing
- Prometheus alerting rules
"""

from .metrics import (
    UCIMetrics,
    MetricsConfig,
    MetricLabels,
    get_metrics,
    init_metrics,
    metrics_middleware,
    time_gate_evaluation,
)

from .logging import (
    configure_logging,
    get_logger,
    LogContext,
    LogLevel,
    LogCategory,
    log_audit,
    log_gate_evaluation,
    log_law_enforcement,
    log_constitutional_halt,
    log_review_workflow,
    log_remediation,
    log_evidence_operation,
    log_database_operation,
    log_api_request,
    log_security_event,
)

from .tracing import (
    UCITracer,
    TracingConfig,
    get_tracer,
    init_tracing,
    trace_assessment,
    trace_gate_evaluation,
    trace_law_enforcement,
    trace_database_operation,
    get_current_span,
    add_span_event,
    set_span_attribute,
)

from .alerting import (
    ALERT_RULES,
    AlertRule,
    AlertSeverity,
    AlertCategory,
    generate_prometheus_rules_yaml,
    write_prometheus_rules,
)

__all__ = [
    # Metrics
    "UCIMetrics",
    "MetricsConfig",
    "MetricLabels",
    "get_metrics",
    "init_metrics",
    "metrics_middleware",
    "time_gate_evaluation",
    # Logging
    "configure_logging",
    "get_logger",
    "LogContext",
    "LogLevel",
    "LogCategory",
    "log_audit",
    "log_gate_evaluation",
    "log_law_enforcement",
    "log_constitutional_halt",
    "log_review_workflow",
    "log_remediation",
    "log_evidence_operation",
    "log_database_operation",
    "log_api_request",
    "log_security_event",
    # Tracing
    "UCITracer",
    "TracingConfig",
    "get_tracer",
    "init_tracing",
    "trace_assessment",
    "trace_gate_evaluation",
    "trace_law_enforcement",
    "trace_database_operation",
    "get_current_span",
    "add_span_event",
    "set_span_attribute",
    # Alerting
    "ALERT_RULES",
    "AlertRule",
    "AlertSeverity",
    "AlertCategory",
    "generate_prometheus_rules_yaml",
    "write_prometheus_rules",
]
