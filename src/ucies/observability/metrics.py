"""Prometheus metrics for UCIES Ω∞ Constitutional Governance Framework."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from functools import wraps
import time

try:
    from prometheus_client import (
        Counter,
        Gauge,
        Histogram,
        Summary,
        CollectorRegistry,
        generate_latest,
        CONTENT_TYPE_LATEST,
        REGISTRY,
    )
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    Counter = Gauge = Histogram = Summary = CollectorRegistry = object


class MetricLabels(StrEnum):
    """Standard metric label names."""
    GATE_ID = "gate_id"
    GATE_NAME = "gate_name"
    LAW_ID = "law_id"
    ASSESSMENT_ID = "assessment_id"
    ASSESSMENT_TYPE = "assessment_type"
    RESULT = "result"  # passed, failed, halted
    AUTHORITY_LEVEL = "authority_level"
    REVIEW_STATUS = "review_status"
    REVIEW_DECISION = "review_decision"
    REMEDIATION_STATUS = "remediation_status"
    PRIORITY = "priority"
    MEMORY_CLASS = "memory_class"
    OPERATION = "operation"  # read, write, delete
    ERROR_TYPE = "error_type"


@dataclass
class MetricsConfig:
    """Configuration for metrics collection."""
    enabled: bool = True
    prefix: str = "ucies"
    include_default_metrics: bool = True
    bucket_boundaries: list[float] = field(default_factory=lambda: [
        0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0
    ])


class UCIMetrics:
    """Prometheus metrics collector for UCIES."""

    def __init__(self, config: MetricsConfig | None = None):
        self.config = config or MetricsConfig()
        self._enabled = self.config.enabled and PROMETHEUS_AVAILABLE
        self._registry = CollectorRegistry() if self._enabled else None
        self._metrics: dict[str, Any] = {}

        if self._enabled:
            self._init_metrics()

    def _init_metrics(self):
        """Initialize all metrics."""
        prefix = self.config.prefix

        # Gate evaluation metrics
        self._metrics["gate_evaluations_total"] = Counter(
            f"{prefix}_gate_evaluations_total",
            "Total number of gate evaluations",
            [MetricLabels.GATE_ID, MetricLabels.GATE_NAME, MetricLabels.RESULT],
            registry=self._registry,
        )

        self._metrics["gate_evaluation_duration_seconds"] = Histogram(
            f"{prefix}_gate_evaluation_duration_seconds",
            "Duration of gate evaluations in seconds",
            [MetricLabels.GATE_ID, MetricLabels.GATE_NAME],
            buckets=self.config.bucket_boundaries,
            registry=self._registry,
        )

        self._metrics["gate_evaluation_score"] = Gauge(
            f"{prefix}_gate_evaluation_score",
            "Gate evaluation score (0.0-1.0)",
            [MetricLabels.GATE_ID, MetricLabels.GATE_NAME],
            registry=self._registry,
        )

        # Law enforcement metrics
        self._metrics["law_enforcements_total"] = Counter(
            f"{prefix}_law_enforcements_total",
            "Total number of law enforcement checks",
            [MetricLabels.LAW_ID, MetricLabels.RESULT],
            registry=self._registry,
        )

        # Constitutional halt metrics
        self._metrics["constitutional_halts_total"] = Counter(
            f"{prefix}_constitutional_halts_total",
            "Total number of constitutional halts triggered (LAW-030)",
            [MetricLabels.ASSESSMENT_ID, MetricLabels.ASSESSMENT_TYPE, MetricLabels.ERROR_TYPE],
            registry=self._registry,
        )

        self._metrics["constitutional_halt_active"] = Gauge(
            f"{prefix}_constitutional_halt_active",
            "Whether a constitutional halt is currently active",
            [MetricLabels.ASSESSMENT_ID],
            registry=self._registry,
        )

        # Assessment metrics
        self._metrics["assessments_total"] = Counter(
            f"{prefix}_assessments_total",
            "Total number of assessments",
            [MetricLabels.ASSESSMENT_TYPE, MetricLabels.RESULT],
            registry=self._registry,
        )

        self._metrics["assessment_duration_seconds"] = Histogram(
            f"{prefix}_assessment_duration_seconds",
            "Duration of assessments in seconds",
            [MetricLabels.ASSESSMENT_TYPE],
            buckets=self.config.bucket_boundaries,
            registry=self._registry,
        )

        self._metrics["assessment_items_count"] = Histogram(
            f"{prefix}_assessment_items_count",
            "Number of items assessed per assessment",
            [MetricLabels.ASSESSMENT_TYPE],
            buckets=[1, 5, 10, 25, 50, 100, 250, 500, 1000],
            registry=self._registry,
        )

        # Review workflow metrics
        self._metrics["reviews_total"] = Counter(
            f"{prefix}_reviews_total",
            "Total number of reviews triggered",
            [MetricLabels.PRIORITY, MetricLabels.REVIEW_STATUS],
            registry=self._registry,
        )

        self._metrics["review_duration_seconds"] = Histogram(
            f"{prefix}_review_duration_seconds",
            "Duration of reviews in seconds",
            [MetricLabels.PRIORITY],
            buckets=[60, 300, 900, 1800, 3600, 7200, 14400, 28800, 86400],
            registry=self._registry,
        )

        self._metrics["review_decisions_total"] = Counter(
            f"{prefix}_review_decisions_total",
            "Total number of review decisions",
            [MetricLabels.REVIEW_DECISION, MetricLabels.AUTHORITY_LEVEL],
            registry=self._registry,
        )

        self._metrics["review_escalations_total"] = Counter(
            f"{prefix}_review_escalations_total",
            "Total number of review escalations",
            [MetricLabels.AUTHORITY_LEVEL],
            registry=self._registry,
        )

        self._metrics["review_timeouts_total"] = Counter(
            f"{prefix}_review_timeouts_total",
            "Total number of review timeouts",
            [MetricLabels.PRIORITY],
            registry=self._registry,
        )

        # Conditional pass metrics
        self._metrics["conditional_passes_total"] = Counter(
            f"{prefix}_conditional_passes_total",
            "Total number of conditional passes issued",
            [MetricLabels.ASSESSMENT_ID, MetricLabels.AUTHORITY_LEVEL],
            registry=self._registry,
        )

        self._metrics["conditional_pass_conditions_total"] = Counter(
            f"{prefix}_conditional_pass_conditions_total",
            "Total number of conditions in conditional passes",
            [MetricLabels.ASSESSMENT_ID],
            registry=self._registry,
        )

        self._metrics["conditional_pass_status"] = Gauge(
            f"{prefix}_conditional_pass_status",
            "Status of conditional pass (0=pending, 1=active, 2=satisfied, 3=expired, 4=waived, 5=failed)",
            [MetricLabels.ASSESSMENT_ID],
            registry=self._registry,
        )

        # Remediation metrics
        self._metrics["remediation_plans_total"] = Counter(
            f"{prefix}_remediation_plans_total",
            "Total number of remediation plans created",
            [MetricLabels.PRIORITY, MetricLabels.REMEDIATION_STATUS],
            registry=self._registry,
        )

        self._metrics["remediation_actions_total"] = Counter(
            f"{prefix}_remediation_actions_total",
            "Total number of remediation actions",
            [MetricLabels.REMEDIATION_STATUS],
            registry=self._registry,
        )

        self._metrics["remediation_duration_seconds"] = Histogram(
            f"{prefix}_remediation_duration_seconds",
            "Duration of remediation plans in seconds",
            [MetricLabels.PRIORITY],
            buckets=[3600, 86400, 604800, 2592000],
            registry=self._registry,
        )

        self._metrics["remediation_verifications_total"] = Counter(
            f"{prefix}_remediation_verifications_total",
            "Total number of remediation verifications",
            [MetricLabels.RESULT],
            registry=self._registry,
        )

        # Evidence package metrics
        self._metrics["evidence_packages_total"] = Counter(
            f"{prefix}_evidence_packages_total",
            "Total number of evidence packages created",
            [MetricLabels.RESULT],  # created, completed, failed
            registry=self._registry,
        )

        self._metrics["evidence_package_size_bytes"] = Histogram(
            f"{prefix}_evidence_package_size_bytes",
            "Size of evidence packages in bytes",
            buckets=[1024, 10240, 102400, 1048576, 10485760, 104857600],
            registry=self._registry,
        )

        self._metrics["evidence_records_total"] = Counter(
            f"{prefix}_evidence_records_total",
            "Total number of evidence records",
            [MetricLabels.MEMORY_CLASS, MetricLabels.OPERATION, MetricLabels.RESULT],
            registry=self._registry,
        )

        # Cross-domain validation metrics
        self._metrics["cross_domain_validations_total"] = Counter(
            f"{prefix}_cross_domain_validations_total",
            "Total number of cross-domain validations",
            [MetricLabels.RESULT],
            registry=self._registry,
        )

        self._metrics["cross_domain_validation_duration_seconds"] = Histogram(
            f"{prefix}_cross_domain_validation_duration_seconds",
            "Duration of cross-domain validations in seconds",
            buckets=self.config.bucket_boundaries,
            registry=self._registry,
        )

        # Database metrics
        self._metrics["database_operations_total"] = Counter(
            f"{prefix}_database_operations_total",
            "Total number of database operations",
            [MetricLabels.MEMORY_CLASS, MetricLabels.OPERATION, MetricLabels.RESULT],
            registry=self._registry,
        )

        self._metrics["database_operation_duration_seconds"] = Histogram(
            f"{prefix}_database_operation_duration_seconds",
            "Duration of database operations in seconds",
            [MetricLabels.MEMORY_CLASS, MetricLabels.OPERATION],
            buckets=self.config.bucket_boundaries,
            registry=self._registry,
        )

        self._metrics["database_size_bytes"] = Gauge(
            f"{prefix}_database_size_bytes",
            "Size of SQLite databases in bytes",
            [MetricLabels.MEMORY_CLASS],
            registry=self._registry,
        )

        # API metrics
        self._metrics["http_requests_total"] = Counter(
            f"{prefix}_http_requests_total",
            "Total number of HTTP requests",
            ["method", "endpoint", "status_code"],
            registry=self._registry,
        )

        self._metrics["http_request_duration_seconds"] = Histogram(
            f"{prefix}_http_request_duration_seconds",
            "Duration of HTTP requests in seconds",
            ["method", "endpoint"],
            buckets=self.config.bucket_boundaries,
            registry=self._registry,
        )

        self._metrics["active_connections"] = Gauge(
            f"{prefix}_active_connections",
            "Number of active connections",
            registry=self._registry,
        )

        # System metrics
        self._metrics["process_uptime_seconds"] = Gauge(
            f"{prefix}_process_uptime_seconds",
            "Process uptime in seconds",
            registry=self._registry,
        )

        self._metrics["process_start_time"] = Gauge(
            f"{prefix}_process_start_time_seconds",
            "Process start time as unix timestamp",
            registry=self._registry,
        )

        # Store start time for uptime
        self._start_time = time.time()
        self._metrics["process_start_time"].set(self._start_time)

    def record_gate_evaluation(
        self,
        gate_id: str,
        gate_name: str,
        passed: bool,
        duration_seconds: float,
        score: float = 0.0,
    ):
        """Record gate evaluation metrics."""
        if not self._enabled:
            return

        result = "passed" if passed else "failed"
        self._metrics["gate_evaluations_total"].labels(
            gate_id=gate_id,
            gate_name=gate_name,
            result=result,
        ).inc()

        self._metrics["gate_evaluation_duration_seconds"].labels(
            gate_id=gate_id,
            gate_name=gate_name,
        ).observe(duration_seconds)

        self._metrics["gate_evaluation_score"].labels(
            gate_id=gate_id,
            gate_name=gate_name,
        ).set(score)

    def record_law_enforcement(self, law_id: str, passed: bool):
        """Record law enforcement check."""
        if not self._enabled:
            return

        result = "passed" if passed else "failed"
        self._metrics["law_enforcements_total"].labels(
            law_id=law_id,
            result=result,
        ).inc()

    def record_constitutional_halt(
        self,
        assessment_id: str,
        assessment_type: str,
        error_type: str,
        active: bool = True,
    ):
        """Record constitutional halt."""
        if not self._enabled:
            return

        self._metrics["constitutional_halts_total"].labels(
            assessment_id=assessment_id,
            assessment_type=assessment_type,
            error_type=error_type,
        ).inc()

        self._metrics["constitutional_halt_active"].labels(
            assessment_id=assessment_id,
        ).set(1 if active else 0)

    def record_assessment(
        self,
        assessment_type: str,
        passed: bool,
        duration_seconds: float,
        items_count: int,
    ):
        """Record assessment metrics."""
        if not self._enabled:
            return

        result = "passed" if passed else "failed"
        self._metrics["assessments_total"].labels(
            assessment_type=assessment_type,
            result=result,
        ).inc()

        self._metrics["assessment_duration_seconds"].labels(
            assessment_type=assessment_type,
        ).observe(duration_seconds)

        self._metrics["assessment_items_count"].labels(
            assessment_type=assessment_type,
        ).observe(items_count)

    def record_review(
        self,
        priority: str,
        status: str,
        duration_seconds: float | None = None,
    ):
        """Record review metrics."""
        if not self._enabled:
            return

        self._metrics["reviews_total"].labels(
            priority=priority,
            review_status=status,
        ).inc()

        if duration_seconds is not None:
            self._metrics["review_duration_seconds"].labels(
                priority=priority,
            ).observe(duration_seconds)

    def record_review_decision(self, decision: str, authority_level: str):
        """Record review decision."""
        if not self._enabled:
            return

        self._metrics["review_decisions_total"].labels(
            review_decision=decision,
            authority_level=authority_level,
        ).inc()

    def record_review_escalation(self, from_authority: str):
        """Record review escalation."""
        if not self._enabled:
            return

        self._metrics["review_escalations_total"].labels(
            authority_level=from_authority,
        ).inc()

    def record_review_timeout(self, priority: str):
        """Record review timeout."""
        if not self._enabled:
            return

        self._metrics["review_timeouts_total"].labels(
            priority=priority,
        ).inc()

    def record_conditional_pass(
        self,
        assessment_id: str,
        authority_level: str,
        conditions_count: int,
        status: int,
    ):
        """Record conditional pass metrics."""
        if not self._enabled:
            return

        self._metrics["conditional_passes_total"].labels(
            assessment_id=assessment_id,
            authority_level=authority_level,
        ).inc()

        self._metrics["conditional_pass_conditions_total"].labels(
            assessment_id=assessment_id,
        ).inc(conditions_count)

        self._metrics["conditional_pass_status"].labels(
            assessment_id=assessment_id,
        ).set(status)

    def record_remediation_plan(
        self,
        priority: str,
        status: str,
        duration_seconds: float | None = None,
    ):
        """Record remediation plan metrics."""
        if not self._enabled:
            return

        self._metrics["remediation_plans_total"].labels(
            priority=priority,
            remediation_status=status,
        ).inc()

        if duration_seconds is not None:
            self._metrics["remediation_duration_seconds"].labels(
                priority=priority,
            ).observe(duration_seconds)

    def record_remediation_action(self, status: str):
        """Record remediation action."""
        if not self._enabled:
            return

        self._metrics["remediation_actions_total"].labels(
            remediation_status=status,
        ).inc()

    def record_remediation_verification(self, passed: bool):
        """Record remediation verification."""
        if not self._enabled:
            return

        result = "passed" if passed else "failed"
        self._metrics["remediation_verifications_total"].labels(
            result=result,
        ).inc()

    def record_evidence_package(self, status: str, size_bytes: int | None = None):
        """Record evidence package metrics."""
        if not self._enabled:
            return

        self._metrics["evidence_packages_total"].labels(
            result=status,
        ).inc()

        if size_bytes is not None:
            self._metrics["evidence_package_size_bytes"].observe(size_bytes)

    def record_evidence_record(
        self,
        memory_class: str,
        operation: str,
        success: bool,
    ):
        """Record evidence record operation."""
        if not self._enabled:
            return

        result = "success" if success else "failed"
        self._metrics["evidence_records_total"].labels(
            memory_class=memory_class,
            operation=operation,
            result=result,
        ).inc()

    def record_cross_domain_validation(self, passed: bool, duration_seconds: float):
        """Record cross-domain validation metrics."""
        if not self._enabled:
            return

        result = "passed" if passed else "failed"
        self._metrics["cross_domain_validations_total"].labels(
            result=result,
        ).inc()

        self._metrics["cross_domain_validation_duration_seconds"].observe(duration_seconds)

    def record_database_operation(
        self,
        memory_class: str,
        operation: str,
        success: bool,
        duration_seconds: float,
    ):
        """Record database operation metrics."""
        if not self._enabled:
            return

        result = "success" if success else "failed"
        self._metrics["database_operations_total"].labels(
            memory_class=memory_class,
            operation=operation,
            result=result,
        ).inc()

        self._metrics["database_operation_duration_seconds"].labels(
            memory_class=memory_class,
            operation=operation,
        ).observe(duration_seconds)

    def record_database_size(self, memory_class: str, size_bytes: int):
        """Record database size."""
        if not self._enabled:
            return

        self._metrics["database_size_bytes"].labels(
            memory_class=memory_class,
        ).set(size_bytes)

    def record_http_request(
        self,
        method: str,
        endpoint: str,
        status_code: int,
        duration_seconds: float,
    ):
        """Record HTTP request metrics."""
        if not self._enabled:
            return

        self._metrics["http_requests_total"].labels(
            method=method,
            endpoint=endpoint,
            status_code=str(status_code),
        ).inc()

        self._metrics["http_request_duration_seconds"].labels(
            method=method,
            endpoint=endpoint,
        ).observe(duration_seconds)

    def set_active_connections(self, count: int):
        """Set active connections gauge."""
        if not self._enabled:
            return

        self._metrics["active_connections"].set(count)

    def update_uptime(self):
        """Update process uptime."""
        if not self._enabled:
            return

        uptime = time.time() - self._start_time
        self._metrics["process_uptime_seconds"].set(uptime)

    def get_metrics(self) -> bytes:
        """Get metrics in Prometheus format."""
        if not self._enabled:
            return b""
        self.update_uptime()
        return generate_latest(self._registry)

    def get_content_type(self) -> str:
        """Get content type for metrics endpoint."""
        return CONTENT_TYPE_LATEST if self._enabled else "text/plain"

    def is_enabled(self) -> bool:
        """Check if metrics are enabled."""
        return self._enabled


# Global metrics instance
_metrics_instance: UCIMetrics | None = None


def get_metrics(config: MetricsConfig | None = None) -> UCIMetrics:
    """Get or create global metrics instance."""
    global _metrics_instance
    if _metrics_instance is None:
        _metrics_instance = UCIMetrics(config)
    return _metrics_instance


def init_metrics(config: MetricsConfig | None = None) -> UCIMetrics:
    """Initialize global metrics instance."""
    global _metrics_instance
    _metrics_instance = UCIMetrics(config)
    return _metrics_instance


def metrics_middleware(metrics: UCIMetrics):
    """Create FastAPI middleware for HTTP metrics."""
    async def middleware(request, call_next):
        start_time = time.time()
        response = await call_next(request)
        duration = time.time() - start_time
        metrics.record_http_request(
            method=request.method,
            endpoint=request.url.path,
            status_code=response.status_code,
            duration_seconds=duration,
        )
        return response
    return middleware


def time_gate_evaluation(metrics: UCIMetrics, gate_id: str, gate_name: str):
    """Decorator to time gate evaluation."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start
                passed = getattr(result, 'passed', False)
                score = getattr(result, 'score', 0.0)
                metrics.record_gate_evaluation(gate_id, gate_name, passed, duration, score)
                return result
            except Exception as e:
                duration = time.time() - start
                metrics.record_gate_evaluation(gate_id, gate_name, False, duration, 0.0)
                raise
        return wrapper
    return decorator
