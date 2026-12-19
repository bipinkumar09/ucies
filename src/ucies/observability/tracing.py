"""OpenTelemetry distributed tracing for UCIES Ω∞ Constitutional Governance Framework."""

from __future__ import annotations

import os
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from functools import wraps
from typing import Any

try:
    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
        OTLPSpanExporter as OTLPHTTPExporter,
    )
    from opentelemetry.propagate import set_global_textmap
    from opentelemetry.propagators.composite import CompositeHTTPPropagator
    from opentelemetry.sdk.resources import SERVICE_NAME, SERVICE_VERSION, Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
    from opentelemetry.sdk.trace.sampling import ParentBasedTraceIdRatio
    from opentelemetry.trace import SpanKind, Status, StatusCode

    OTEL_AVAILABLE = True
except ImportError:
    OTEL_AVAILABLE = False
    trace = None
    TracerProvider = None
    SpanKind = None
    Status = None
    StatusCode = None
    CompositeHTTPPropagator = None
    set_global_textmap = None

# Optional propagator formats are separate extras; missing one must not
# disable core tracing (propagation just falls back to the default).
try:
    from opentelemetry.propagators.b3 import B3MultiFormat
except ImportError:
    B3MultiFormat = None

try:
    from opentelemetry.propagators.jaeger import JaegerPropagator
except ImportError:
    JaegerPropagator = None

# Optional auto-instrumentation packages are separate extras; missing one
# must not disable core tracing (they are used in _auto_instrument, which
# already suppresses failures).
try:
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
except ImportError:
    FastAPIInstrumentor = None

try:
    from opentelemetry.instrumentation.requests import RequestsInstrumentor
except ImportError:
    RequestsInstrumentor = None

try:
    from opentelemetry.instrumentation.sqlite3 import SQLite3Instrumentor
except ImportError:
    SQLite3Instrumentor = None


class _MockSpanKind:
    """Mock SpanKind when OTEL not available."""

    INTERNAL = "INTERNAL"
    SERVER = "SERVER"
    CLIENT = "CLIENT"
    PRODUCER = "PRODUCER"
    CONSUMER = "CONSUMER"


class _MockStatusCode:
    """Mock StatusCode when OTEL not available."""

    OK = "OK"
    ERROR = "ERROR"


class _MockStatus:
    """Mock Status when OTEL not available."""

    def __init__(self, code, description=""):
        self.code = code
        self.description = description


# Use real or mock classes
_SpanKind = SpanKind if OTEL_AVAILABLE else _MockSpanKind
_StatusCode = StatusCode if OTEL_AVAILABLE else _MockStatusCode
_Status = Status if OTEL_AVAILABLE else _MockStatus


@dataclass
class TracingConfig:
    """Configuration for distributed tracing."""

    enabled: bool = True
    service_name: str = "ucies-api"
    service_version: str = "1.0.0"
    otlp_endpoint: str = "http://otel-collector:4317"
    otlp_protocol: str = "grpc"  # grpc or http
    console_export: bool = False
    sample_rate: float = 1.0
    propagate_headers: bool = True


class UCITracer:
    """Wrapper for OpenTelemetry tracing with UCIES-specific helpers."""

    def __init__(self, config: TracingConfig | None = None):
        self.config = config or TracingConfig()
        self._enabled = self.config.enabled and OTEL_AVAILABLE
        self._tracer_provider: TracerProvider | None = None
        self._tracer = None

        if self._enabled:
            self._init_tracing()

    def _init_tracing(self):
        """Initialize OpenTelemetry tracing."""
        # Create resource
        resource = Resource.create(
            {
                SERVICE_NAME: self.config.service_name,
                SERVICE_VERSION: self.config.service_version,
                "deployment.environment": os.getenv("UCIES_ENVIRONMENT", "production"),
            }
        )

        # Create tracer provider
        self._tracer_provider = TracerProvider(
            resource=resource,
            sampler=ParentBasedTraceIdRatio(self.config.sample_rate),
        )

        # Configure exporters
        if self.config.otlp_protocol == "grpc":
            otlp_exporter = OTLPSpanExporter(
                endpoint=self.config.otlp_endpoint,
                insecure=True,
            )
        else:
            otlp_exporter = OTLPHTTPExporter(
                endpoint=self.config.otlp_endpoint.replace("4317", "4318") + "/v1/traces",
            )

        self._tracer_provider.add_span_processor(BatchSpanProcessor(otlp_exporter))

        if self.config.console_export:
            self._tracer_provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))

        # Set global tracer provider
        trace.set_tracer_provider(self._tracer_provider)

        # Configure propagators (only the formats actually installed)
        if self.config.propagate_headers and CompositeHTTPPropagator is not None:
            formats = [p for p in (B3MultiFormat, JaegerPropagator) if p is not None]
            if formats:
                propagator = CompositeHTTPPropagator([p() for p in formats])
                set_global_textmap(propagator)

        # Get tracer
        self._tracer = trace.get_tracer(self.config.service_name)

        # Auto-instrument
        self._auto_instrument()

    def _auto_instrument(self):
        """Auto-instrument common libraries (each optional)."""
        if FastAPIInstrumentor is not None:
            with suppress(Exception):
                FastAPIInstrumentor.instrument()
        if RequestsInstrumentor is not None:
            with suppress(Exception):
                RequestsInstrumentor.instrument()
        if SQLite3Instrumentor is not None:
            with suppress(Exception):
                SQLite3Instrumentor.instrument()

    def get_tracer(self):
        """Get the tracer instance."""
        return self._tracer

    def is_enabled(self) -> bool:
        """Check if tracing is enabled."""
        return self._enabled

    @contextmanager
    def start_span(
        self,
        name: str,
        kind: Any = None,
        attributes: dict[str, Any] | None = None,
        links: list[Any] | None = None,
    ):
        """Start a new span as context manager."""
        if not self._enabled or not self._tracer:
            yield None
            return

        span_kind = kind or _SpanKind.INTERNAL
        with self._tracer.start_as_current_span(
            name,
            kind=span_kind,
            attributes=attributes or {},
            links=links or [],
        ) as span:
            yield span

    def start_assessment_span(
        self,
        assessment_id: str,
        assessment_type: str,
        item_count: int,
    ):
        """Start span for assessment."""
        return self.start_span(
            name=f"assessment.{assessment_type}",
            kind=_SpanKind.SERVER,
            attributes={
                "ucies.assessment_id": assessment_id,
                "ucies.assessment_type": assessment_type,
                "ucies.item_count": item_count,
            },
        )

    def start_gate_span(
        self,
        gate_id: str,
        gate_name: str,
        assessment_id: str,
        laws: list[str],
    ):
        """Start span for gate evaluation."""
        return self.start_span(
            name=f"gate.{gate_id}",
            kind=_SpanKind.INTERNAL,
            attributes={
                "ucies.gate_id": gate_id,
                "ucies.gate_name": gate_name,
                "ucies.assessment_id": assessment_id,
                "ucies.laws": ",".join(laws),
            },
        )

    def start_law_span(
        self,
        law_id: str,
        gate_id: str,
        assessment_id: str,
    ):
        """Start span for law enforcement."""
        return self.start_span(
            name=f"law.{law_id}",
            kind=_SpanKind.INTERNAL,
            attributes={
                "ucies.law_id": law_id,
                "ucies.gate_id": gate_id,
                "ucies.assessment_id": assessment_id,
            },
        )

    def start_review_span(
        self,
        review_id: str,
        assessment_id: str,
        priority: str,
        authority_level: str,
    ):
        """Start span for review workflow."""
        return self.start_span(
            name="review.workflow",
            kind=_SpanKind.SERVER,
            attributes={
                "ucies.review_id": review_id,
                "ucies.assessment_id": assessment_id,
                "ucies.priority": priority,
                "ucies.authority_level": authority_level,
            },
        )

    def start_remediation_span(
        self,
        plan_id: str,
        assessment_id: str,
        priority: str,
    ):
        """Start span for remediation."""
        return self.start_span(
            name="remediation.plan",
            kind=_SpanKind.INTERNAL,
            attributes={
                "ucies.plan_id": plan_id,
                "ucies.assessment_id": assessment_id,
                "ucies.priority": priority,
            },
        )

    def start_database_span(
        self,
        operation: str,
        memory_class: str,
        query: str | None = None,
    ):
        """Start span for database operation."""
        return self.start_span(
            name=f"db.{operation}",
            kind=_SpanKind.CLIENT,
            attributes={
                "db.operation": operation,
                "ucies.memory_class": memory_class,
                "db.statement": query or "",
            },
        )

    def start_cross_domain_span(
        self,
        validation_id: str,
        source_domain: str,
        target_domain: str,
        item_id: str,
    ):
        """Start span for cross-domain validation."""
        return self.start_span(
            name="cross_domain.validation",
            kind=_SpanKind.INTERNAL,
            attributes={
                "ucies.validation_id": validation_id,
                "ucies.source_domain": source_domain,
                "ucies.target_domain": target_domain,
                "ucies.item_id": item_id,
            },
        )

    def record_gate_result(
        self, span, gate_id: str, passed: bool, score: float, violations: list[str] | None = None
    ):
        """Record gate evaluation result on span."""
        if not span or not self._enabled:
            return

        span.set_attribute("ucies.gate_id", gate_id)
        span.set_attribute("ucies.gate_passed", passed)
        span.set_attribute("ucies.gate_score", score)
        if violations:
            span.set_attribute("ucies.gate_violations", ",".join(violations))

        if not passed:
            span.set_status(_Status(_StatusCode.ERROR, f"Gate {gate_id} failed"))
        else:
            span.set_status(_Status(_StatusCode.OK))

    def record_law_result(self, span, law_id: str, passed: bool, details: str = ""):
        """Record law enforcement result on span."""
        if not span or not self._enabled:
            return

        span.set_attribute("ucies.law_id", law_id)
        span.set_attribute("ucies.law_passed", passed)
        if details:
            span.set_attribute("ucies.law_details", details)

        if not passed:
            span.set_status(_Status(_StatusCode.ERROR, f"Law {law_id} violated: {details}"))

    def record_constitutional_halt(
        self, span, assessment_id: str, reason: str, law_id: str = "LAW-030"
    ):
        """Record constitutional halt on span."""
        if not span or not self._enabled:
            return

        span.set_attribute("ucies.constitutional_halt", True)
        span.set_attribute("ucies.halt_reason", reason)
        span.set_attribute("ucies.halt_law", law_id)
        span.set_attribute("ucies.assessment_id", assessment_id)
        span.set_status(_Status(_StatusCode.ERROR, f"Constitutional halt: {reason}"))
        span.add_event(
            "constitutional_halt",
            {
                "assessment_id": assessment_id,
                "reason": reason,
                "law_id": law_id,
            },
        )

    def record_review_decision(self, span, review_id: str, decision: str, authority_level: str):
        """Record review decision on span."""
        if not span or not self._enabled:
            return

        span.set_attribute("ucies.review_id", review_id)
        span.set_attribute("ucies.review_decision", decision)
        span.set_attribute("ucies.review_authority", authority_level)
        span.add_event(
            "review_decision",
            {
                "review_id": review_id,
                "decision": decision,
                "authority_level": authority_level,
            },
        )

    def record_remediation_action(self, span, action_id: str, action_type: str, status: str):
        """Record remediation action on span."""
        if not span or not self._enabled:
            return

        span.set_attribute("ucies.action_id", action_id)
        span.set_attribute("ucies.action_type", action_type)
        span.set_attribute("ucies.action_status", status)
        span.add_event(
            "remediation_action",
            {
                "action_id": action_id,
                "action_type": action_type,
                "status": status,
            },
        )

    def record_error(self, span, error: Exception, message: str = ""):
        """Record error on span."""
        if not span or not self._enabled:
            return

        if hasattr(span, "record_exception"):
            span.record_exception(error)
        span.set_status(_Status(_StatusCode.ERROR, message or str(error)))

    def shutdown(self):
        """Shutdown tracer provider."""
        if self._tracer_provider:
            self._tracer_provider.shutdown()


# Global tracer instance
_tracer_instance: UCITracer | None = None


def get_tracer(config: TracingConfig | None = None) -> UCITracer:
    """Get or create global tracer instance."""
    global _tracer_instance
    if _tracer_instance is None:
        _tracer_instance = UCITracer(config)
    return _tracer_instance


def init_tracing(config: TracingConfig | None = None) -> UCITracer:
    """Initialize global tracer instance."""
    global _tracer_instance
    _tracer_instance = UCITracer(config)
    return _tracer_instance


# Decorators for automatic tracing
def trace_assessment(assessment_type: str):
    """Decorator to trace assessment function."""

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            tracer = get_tracer()
            if not tracer.is_enabled():
                return func(*args, **kwargs)

            assessment_id = kwargs.get("assessment_id") or args[0] if args else "unknown"
            item_count = kwargs.get("item_count") or 1

            with tracer.start_assessment_span(assessment_id, assessment_type, item_count) as span:
                try:
                    result = func(*args, **kwargs)
                    if span:
                        passed = getattr(result, "overall_passed", False)
                        span.set_attribute("ucies.assessment_passed", passed)
                        span.set_status(_Status(_StatusCode.OK if passed else _StatusCode.ERROR))
                    return result
                except Exception as e:
                    tracer.record_error(span, e, "Assessment failed")
                    raise

        return wrapper

    return decorator


def trace_gate_evaluation(gate_id: str, gate_name: str, laws: list[str]):
    """Decorator to trace gate evaluation."""

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            tracer = get_tracer()
            if not tracer.is_enabled():
                return func(*args, **kwargs)

            assessment_id = kwargs.get("assessment_id") or "unknown"

            with tracer.start_gate_span(gate_id, gate_name, assessment_id, laws) as span:
                try:
                    result = func(*args, **kwargs)
                    tracer.record_gate_result(
                        span,
                        gate_id,
                        getattr(result, "passed", False),
                        getattr(result, "score", 0.0),
                        getattr(result, "violations", None),
                    )
                    return result
                except Exception as e:
                    tracer.record_error(span, e, f"Gate {gate_id} evaluation failed")
                    raise

        return wrapper

    return decorator


def trace_law_enforcement(law_id: str):
    """Decorator to trace law enforcement."""

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            tracer = get_tracer()
            if not tracer.is_enabled():
                return func(*args, **kwargs)

            gate_id = kwargs.get("gate_id") or "unknown"
            assessment_id = kwargs.get("assessment_id") or "unknown"

            with tracer.start_law_span(law_id, gate_id, assessment_id) as span:
                try:
                    result = func(*args, **kwargs)
                    tracer.record_law_result(
                        span,
                        law_id,
                        getattr(result, "passed", False),
                        getattr(result, "details", ""),
                    )
                    return result
                except Exception as e:
                    tracer.record_error(span, e, f"Law {law_id} enforcement failed")
                    raise

        return wrapper

    return decorator


def trace_database_operation(operation: str, memory_class: str):
    """Decorator to trace database operation."""

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            tracer = get_tracer()
            if not tracer.is_enabled():
                return func(*args, **kwargs)

            with tracer.start_database_span(operation, memory_class) as span:
                try:
                    result = func(*args, **kwargs)
                    if span:
                        span.set_attribute("ucies.db_success", True)
                    return result
                except Exception as e:
                    if span:
                        span.set_attribute("ucies.db_success", False)
                    tracer.record_error(span, e, f"Database {operation} failed")
                    raise

        return wrapper

    return decorator


# Current span accessor
def get_current_span():
    """Get current active span."""
    if not OTEL_AVAILABLE:
        return None
    return trace.get_current_span()


def add_span_event(name: str, attributes: dict[str, Any] | None = None):
    """Add event to current span."""
    span = get_current_span()
    if span and OTEL_AVAILABLE:
        span.add_event(name, attributes or {})


def set_span_attribute(key: str, value: Any):
    """Set attribute on current span."""
    span = get_current_span()
    if span and OTEL_AVAILABLE:
        span.set_attribute(key, value)
