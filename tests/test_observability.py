"""Observability regression tests: metrics, tracing, logging, alerting.

Covers the four modules that previously had 0% test coverage:
- ucies.observability.metrics  (Prometheus collector + middleware/decorator)
- ucies.observability.tracing  (OpenTelemetry wrapper + span helpers)
- ucies.observability.logging  (structured JSON logging + context vars)
- ucies.observability.alerting (Prometheus alert rule generation)

All tests are deterministic: no network, no sleeps, no real exporters.
"""

import json
import logging

import pytest
import yaml

from ucies.observability.alerting import (
    ALERT_RULES,
    AlertCategory,
    AlertRule,
    AlertSeverity,
    generate_prometheus_rules_yaml,
    write_prometheus_rules,
)
from ucies.observability.logging import (
    ContextFilter,
    JSONFormatter,
    LogCategory,
    LogContext,
    LogRecord,
    configure_logging,
    get_logger,
    log_audit,
    log_security_event,
    request_id_var,
)
from ucies.observability.metrics import (
    MetricsConfig,
    UCIMetrics,
    get_metrics,
    init_metrics,
    metrics_middleware,
    time_gate_evaluation,
)
from ucies.observability.tracing import (
    TracingConfig,
    UCITracer,
    get_current_span,
    get_tracer,
    init_tracing,
)

# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------


class TestMetricsCollection:
    def test_disabled_metrics_are_inert(self):
        metrics = UCIMetrics(MetricsConfig(enabled=False))
        assert metrics.is_enabled() is False
        metrics.record_gate_evaluation("G1", "Constitutional alignment", True, 0.1, 1.0)
        metrics.record_law_enforcement("LAW-001", True)
        assert metrics.get_metrics() == b""
        assert metrics.get_content_type() == "text/plain"

    def test_enabled_metrics_render_prometheus_format(self):
        metrics = UCIMetrics(MetricsConfig(enabled=True, prefix="ucies"))
        assert metrics.is_enabled() is True
        metrics.record_gate_evaluation("G1", "Constitutional alignment", True, 0.05, 0.9)
        metrics.record_law_enforcement("LAW-001", False)
        metrics.set_active_connections(3)
        payload = metrics.get_metrics().decode()
        assert "ucies_gate_evaluations_total" in payload
        assert 'result="passed"' in payload
        assert 'law_id="LAW-001"' in payload
        assert 'result="failed"' in payload
        assert "ucies_active_connections" in payload
        assert metrics.get_content_type().startswith("text/plain")

    def test_custom_prefix_is_applied(self):
        metrics = UCIMetrics(MetricsConfig(enabled=True, prefix="custom"))
        metrics.record_law_enforcement("LAW-002", True)
        assert "custom_law_enforcements_total" in metrics.get_metrics().decode()

    def test_global_instance_is_cached_and_resettable(self):
        first = get_metrics(MetricsConfig(enabled=False))
        second = get_metrics()
        assert first is second
        fresh = init_metrics(MetricsConfig(enabled=False))
        assert fresh is not first
        assert get_metrics() is fresh


class _GateResult:
    """Minimal stand-in for a gate evaluation result."""

    def __init__(self, passed: bool, score: float):
        self.passed = passed
        self.score = score


class TestMetricsHelpers:
    def test_time_gate_evaluation_decorator_records_result(self):
        metrics = UCIMetrics(MetricsConfig(enabled=True))

        @time_gate_evaluation(metrics, "G3", "Epistemic quality")
        def evaluate():
            return _GateResult(passed=True, score=0.8)

        result = evaluate()
        assert result.passed is True
        payload = metrics.get_metrics().decode()
        assert 'gate_id="G3"' in payload
        assert "ucies_gate_evaluation_duration_seconds_count" in payload

    def test_time_gate_evaluation_decorator_records_failure_on_exception(self):
        metrics = UCIMetrics(MetricsConfig(enabled=True))

        @time_gate_evaluation(metrics, "G4", "Safety")
        def evaluate():
            raise RuntimeError("boom")

        with pytest.raises(RuntimeError, match="boom"):
            evaluate()
        payload = metrics.get_metrics().decode()
        assert 'gate_id="G4"' in payload
        assert 'result="failed"' in payload

    def test_metrics_middleware_records_http_request(self):
        import asyncio

        metrics = UCIMetrics(MetricsConfig(enabled=True))

        class _Request:
            method = "GET"

            class url:
                path = "/health"

        class _Response:
            status_code = 200

        async def call_next(request):
            return _Response()

        middleware = metrics_middleware(metrics)
        response = asyncio.run(middleware(_Request(), call_next))
        assert response.status_code == 200
        payload = metrics.get_metrics().decode()
        assert 'method="GET"' in payload
        assert 'endpoint="/health"' in payload


# ---------------------------------------------------------------------------
# Tracing
# ---------------------------------------------------------------------------


class TestTracing:
    def test_disabled_tracer_yields_no_span(self):
        tracer = UCITracer(TracingConfig(enabled=False))
        assert tracer.is_enabled() is False
        with tracer.start_span("test") as span:
            assert span is None
        # record_* helpers must be no-ops on None spans
        tracer.record_gate_result(None, "G1", True, 1.0)
        tracer.record_error(None, RuntimeError("x"))
        tracer.shutdown()

    def test_enabled_tracer_creates_spans(self):
        tracer = UCITracer(TracingConfig(enabled=True, service_name="test-svc"))
        assert tracer.is_enabled() is True
        assert tracer.get_tracer() is not None
        with tracer.start_span("unit-test-span") as span:
            assert span is not None
        tracer.shutdown()

    def test_global_tracer_instance_is_cached_and_resettable(self):
        first = get_tracer(TracingConfig(enabled=False))
        assert get_tracer() is first
        fresh = init_tracing(TracingConfig(enabled=False))
        assert fresh is not first
        assert get_tracer() is fresh

    def test_get_current_span_outside_span_context(self):
        # Outside any span context this must not raise and returns a span object.
        assert get_current_span() is not None


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------


class TestStructuredLogging:
    def test_log_record_serialises_to_json_without_nones(self):
        record = LogRecord(level="INFO", message="hello", law_id="LAW-001")
        data = json.loads(record.to_json())
        assert data["message"] == "hello"
        assert data["law_id"] == "LAW-001"
        assert "request_id" not in data  # None values are dropped

    def test_json_formatter_emits_valid_json(self):
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name="ucies.test",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg="formatted",
            args=None,
            exc_info=None,
        )
        record.category = LogCategory.AUDIT
        data = json.loads(formatter.format(record))
        assert data["message"] == "formatted"
        assert data["category"] == "audit"
        assert data["level"] == "INFO"

    def test_log_context_sets_and_restores_context_vars(self):
        assert request_id_var.get() is None
        with LogContext(request_id="req-123"):
            assert request_id_var.get() == "req-123"
        assert request_id_var.get() is None

    def test_context_filter_injects_context_vars(self):
        filt = ContextFilter()
        record = logging.LogRecord(
            name="t",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg="m",
            args=None,
            exc_info=None,
        )
        with LogContext(request_id="req-9"):
            assert filt.filter(record) is True
            assert record.request_id == "req-9"

    def test_log_audit_carries_constitutional_fields(self):
        captured = []

        class _Capture(logging.Handler):
            def emit(self, record):
                captured.append(record)

        logger = logging.getLogger("ucies.test.audit")
        logger.handlers = [_Capture()]
        logger.setLevel(logging.INFO)
        logger.propagate = False
        log_audit(
            logger,
            event_type="gate.evaluated",
            message="G1 evaluated",
            outcome="failure",
            law_id="LAW-030",
            constitutional_halt=True,
        )
        assert len(captured) == 1
        rec = captured[0]
        assert rec.category == LogCategory.AUDIT
        assert rec.law_id == "LAW-030"
        assert rec.constitutional_halt is True
        assert rec.event_outcome == "failure"

    def test_log_security_event_uses_severity_level(self):
        captured = []

        class _Capture(logging.Handler):
            def emit(self, record):
                captured.append(record)

        logger = logging.getLogger("ucies.test.security")
        logger.handlers = [_Capture()]
        logger.setLevel(logging.DEBUG)
        logger.propagate = False
        log_security_event(logger, "auth.failure", "bad token", severity="error")
        assert len(captured) == 1
        assert captured[0].levelname == "ERROR"
        assert captured[0].category == LogCategory.SECURITY

    def test_configure_logging_sets_level_and_handler(self):
        logger = configure_logging(
            level=__import__("ucies.observability.logging", fromlist=["LogLevel"]).LogLevel.ERROR,
            json_format=True,
            include_console=False,
        )
        assert logger.level == logging.ERROR
        assert logger.handlers == []  # console disabled, no file given

    def test_get_logger_namespaces_under_ucies(self):
        assert get_logger("api").name == "ucies.api"


# ---------------------------------------------------------------------------
# Alerting
# ---------------------------------------------------------------------------


class TestAlerting:
    def test_alert_rules_have_required_fields(self):
        assert len(ALERT_RULES) >= 10
        for rule in ALERT_RULES:
            assert rule.name
            assert rule.expr
            assert rule.for_duration
            assert isinstance(rule.severity, AlertSeverity)
            assert isinstance(rule.category, AlertCategory)

    def test_generated_yaml_is_valid_yaml(self):
        text = generate_prometheus_rules_yaml()
        doc = yaml.safe_load(text)
        assert doc["kind"] == "PrometheusRule"
        groups = doc["spec"]["groups"]
        assert len(groups) >= 1
        rule_names = {r["alert"] for g in groups for r in g["rules"]}
        assert "UCIESConstitutionalHaltActive" in rule_names

    def test_write_prometheus_rules_writes_file(self, tmp_path):
        out = tmp_path / "rules.yaml"
        write_prometheus_rules(str(out))
        doc = yaml.safe_load(out.read_text())
        assert doc["metadata"]["name"] == "ucies-alerts"

    def test_alert_rule_yaml_quotes_special_characters(self):
        rule = AlertRule(
            name="TestRule",
            expr="up == 0",
            for_duration="5m",
            severity=AlertSeverity.WARNING,
            category=AlertCategory.AVAILABILITY,
            summary="has: colon and {brace}",
            description="plain description",
        )
        text = rule.to_yaml()
        assert 'summary: "has: colon and {brace}"' in text
        assert "description: plain description" in text
