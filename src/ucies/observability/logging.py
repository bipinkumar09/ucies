"""Structured JSON logging for UCIES Ω∞ Constitutional Governance Framework."""

from __future__ import annotations

import json
import logging
import sys
import traceback
from contextvars import ContextVar
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any


class LogLevel(StrEnum):
    """Log levels."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogCategory(StrEnum):
    """Log categories for filtering and routing."""

    AUDIT = "audit"  # Constitutional audit trail
    ASSESSMENT = "assessment"  # Gate evaluations, assessments
    GATE = "gate"  # Individual gate operations
    LAW = "law"  # Law enforcement
    REVIEW = "review"  # Review workflow
    REMEDIATION = "remediation"  # Remediation actions
    EVIDENCE = "evidence"  # Evidence operations
    DATABASE = "database"  # Database operations
    API = "api"  # HTTP API requests
    SECURITY = "security"  # Security events
    SYSTEM = "system"  # System events
    CONSTITUTIONAL = "constitutional"  # Constitutional halts, reviews


# Context variables for request-scoped logging
request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)
assessment_id_var: ContextVar[str | None] = ContextVar("assessment_id", default=None)
gate_id_var: ContextVar[str | None] = ContextVar("gate_id", default=None)
user_id_var: ContextVar[str | None] = ContextVar("user_id", default=None)
authority_level_var: ContextVar[str | None] = ContextVar("authority_level", default=None)
trace_id_var: ContextVar[str | None] = ContextVar("trace_id", default=None)
span_id_var: ContextVar[str | None] = ContextVar("span_id", default=None)


@dataclass
class LogRecord:
    """Structured log record."""

    timestamp: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
    level: str = "INFO"
    category: str = "system"
    message: str = ""
    logger_name: str = ""

    # Context
    request_id: str | None = None
    assessment_id: str | None = None
    gate_id: str | None = None
    user_id: str | None = None
    authority_level: str | None = None
    trace_id: str | None = None
    span_id: str | None = None

    # Event details
    event_type: str | None = None
    event_outcome: str | None = None  # success, failure, partial
    duration_ms: float | None = None

    # Constitutional context
    law_id: str | None = None
    constitutional_halt: bool = False
    review_required: bool = False

    # Extra fields
    extra: dict[str, Any] = field(default_factory=dict)

    def to_json(self) -> str:
        """Serialize to JSON."""
        data = asdict(self)
        # Remove None values for cleaner output
        return json.dumps({k: v for k, v in data.items() if v is not None}, default=str)


class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging."""

    def __init__(self, include_extra: bool = True):
        super().__init__()
        self.include_extra = include_extra

    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON."""
        log_record = LogRecord(
            timestamp=datetime.fromtimestamp(record.created, UTC).isoformat(),
            level=record.levelname,
            category=getattr(record, "category", "system"),
            message=record.getMessage(),
            logger_name=record.name,
            request_id=request_id_var.get(),
            assessment_id=assessment_id_var.get(),
            gate_id=gate_id_var.get(),
            user_id=user_id_var.get(),
            authority_level=authority_level_var.get(),
            trace_id=trace_id_var.get(),
            span_id=span_id_var.get(),
            event_type=getattr(record, "event_type", None),
            event_outcome=getattr(record, "event_outcome", None),
            duration_ms=getattr(record, "duration_ms", None),
            law_id=getattr(record, "law_id", None),
            constitutional_halt=getattr(record, "constitutional_halt", False),
            review_required=getattr(record, "review_required", False),
        )

        # Add extra fields if enabled
        if self.include_extra:
            for key, value in record.__dict__.items():
                if key not in {
                    "name",
                    "msg",
                    "args",
                    "levelname",
                    "levelno",
                    "pathname",
                    "filename",
                    "module",
                    "lineno",
                    "created",
                    "msecs",
                    "relativeCreated",
                    "thread",
                    "threadName",
                    "processName",
                    "process",
                    "message",
                    "exc_info",
                    "exc_text",
                    "stack_info",
                    "category",
                    "event_type",
                    "event_outcome",
                    "duration_ms",
                    "law_id",
                    "constitutional_halt",
                    "review_required",
                }:
                    log_record.extra[key] = value

        # Add exception info if present
        if record.exc_info:
            log_record.extra["exception"] = {
                "type": record.exc_info[0].__name__ if record.exc_info[0] else None,
                "message": str(record.exc_info[1]) if record.exc_info[1] else None,
                "traceback": traceback.format_exception(*record.exc_info)
                if record.exc_info
                else None,
            }

        return log_record.to_json()


class ContextFilter(logging.Filter):
    """Filter to inject context variables into log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get()
        record.assessment_id = assessment_id_var.get()
        record.gate_id = gate_id_var.get()
        record.user_id = user_id_var.get()
        record.authority_level = authority_level_var.get()
        record.trace_id = trace_id_var.get()
        record.span_id = span_id_var.get()
        return True


def configure_logging(
    level: LogLevel = LogLevel.INFO,
    json_format: bool = True,
    include_console: bool = True,
    log_file: str | None = None,
) -> logging.Logger:
    """Configure structured logging for UCIES."""
    root_logger = logging.getLogger()
    root_logger.setLevel(level.value)

    # Clear existing handlers
    root_logger.handlers.clear()

    # Add context filter
    context_filter = ContextFilter()
    root_logger.addFilter(context_filter)

    # Console handler
    if include_console:
        console_handler = logging.StreamHandler(sys.stdout)
        if json_format:
            console_handler.setFormatter(JSONFormatter())
        else:
            console_handler.setFormatter(
                logging.Formatter("%(asctime)s | %(levelname)-8s | %(name)s | %(message)s")
            )
        root_logger.addHandler(console_handler)

    # File handler
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(JSONFormatter())
        root_logger.addHandler(file_handler)

    # Reduce noise from third-party loggers
    logging.getLogger("uvicorn.access").setLevel(LogLevel.WARNING.value)
    logging.getLogger("uvicorn.error").setLevel(LogLevel.INFO.value)
    logging.getLogger("httpx").setLevel(LogLevel.WARNING.value)

    return root_logger


def get_logger(name: str) -> logging.Logger:
    """Get logger with UCIES configuration."""
    return logging.getLogger(f"ucies.{name}")


# Context managers for structured logging
class LogContext:
    """Context manager for setting logging context variables."""

    def __init__(
        self,
        request_id: str | None = None,
        assessment_id: str | None = None,
        gate_id: str | None = None,
        user_id: str | None = None,
        authority_level: str | None = None,
        trace_id: str | None = None,
        span_id: str | None = None,
    ):
        self.tokens = []
        self.values = {
            request_id_var: request_id,
            assessment_id_var: assessment_id,
            gate_id_var: gate_id,
            user_id_var: user_id,
            authority_level_var: authority_level,
            trace_id_var: trace_id,
            span_id_var: span_id,
        }

    def __enter__(self):
        for var, value in self.values.items():
            if value is not None:
                self.tokens.append(var.set(value))
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        for token in self.tokens:
            token.__exit__(exc_type, exc_val, exc_tb)


def log_audit(
    logger: logging.Logger,
    event_type: str,
    message: str,
    outcome: str = "success",
    law_id: str | None = None,
    constitutional_halt: bool = False,
    review_required: bool = False,
    duration_ms: float | None = None,
    **extra,
):
    """Log an audit event with constitutional context."""
    logger.info(
        message,
        extra={
            "category": LogCategory.AUDIT,
            "event_type": event_type,
            "event_outcome": outcome,
            "law_id": law_id,
            "constitutional_halt": constitutional_halt,
            "review_required": review_required,
            "duration_ms": duration_ms,
            **extra,
        },
    )


def log_gate_evaluation(
    logger: logging.Logger,
    gate_id: str,
    gate_name: str,
    passed: bool,
    duration_ms: float,
    score: float,
    violations: list[str] | None = None,
    **extra,
):
    """Log a gate evaluation."""
    logger.info(
        f"Gate {gate_id} ({gate_name}) {'passed' if passed else 'failed'}",
        extra={
            "category": LogCategory.GATE,
            "event_type": "gate_evaluation",
            "event_outcome": "success" if passed else "failure",
            "gate_id": gate_id,
            "duration_ms": duration_ms,
            "score": score,
            "violations": violations or [],
            **extra,
        },
    )


def log_law_enforcement(
    logger: logging.Logger,
    law_id: str,
    passed: bool,
    details: str,
    **extra,
):
    """Log a law enforcement check."""
    logger.info(
        f"Law {law_id} {'enforced' if passed else 'violated'}: {details}",
        extra={
            "category": LogCategory.LAW,
            "event_type": "law_enforcement",
            "event_outcome": "success" if passed else "failure",
            "law_id": law_id,
            "details": details,
            **extra,
        },
    )


def log_constitutional_halt(
    logger: logging.Logger,
    assessment_id: str,
    reason: str,
    law_id: str = "LAW-030",
    **extra,
):
    """Log a constitutional halt event."""
    logger.critical(
        f"CONSTITUTIONAL HALT: {reason}",
        extra={
            "category": LogCategory.CONSTITUTIONAL,
            "event_type": "constitutional_halt",
            "event_outcome": "halted",
            "assessment_id": assessment_id,
            "law_id": law_id,
            "constitutional_halt": True,
            "review_required": True,
            "reason": reason,
            **extra,
        },
    )


def log_review_workflow(
    logger: logging.Logger,
    review_id: str,
    assessment_id: str,
    event_type: str,
    authority_level: str,
    decision: str | None = None,
    **extra,
):
    """Log a review workflow event."""
    logger.info(
        f"Review {review_id} ({event_type}) for assessment {assessment_id}",
        extra={
            "category": LogCategory.REVIEW,
            "event_type": f"review_{event_type}",
            "review_id": review_id,
            "assessment_id": assessment_id,
            "authority_level": authority_level,
            "decision": decision,
            **extra,
        },
    )


def log_remediation(
    logger: logging.Logger,
    plan_id: str,
    assessment_id: str,
    event_type: str,
    action_id: str | None = None,
    status: str | None = None,
    **extra,
):
    """Log a remediation event."""
    logger.info(
        f"Remediation {plan_id} ({event_type}) for assessment {assessment_id}",
        extra={
            "category": LogCategory.REMEDIATION,
            "event_type": f"remediation_{event_type}",
            "plan_id": plan_id,
            "assessment_id": assessment_id,
            "action_id": action_id,
            "status": status,
            **extra,
        },
    )


def log_evidence_operation(
    logger: logging.Logger,
    operation: str,
    evidence_id: str | None,
    memory_class: str,
    success: bool,
    details: str = "",
    **extra,
):
    """Log an evidence operation."""
    logger.info(
        f"Evidence {operation} {evidence_id or 'N/A'} in {memory_class}: {'success' if success else 'failed'}",
        extra={
            "category": LogCategory.EVIDENCE,
            "event_type": f"evidence_{operation}",
            "event_outcome": "success" if success else "failure",
            "evidence_id": evidence_id,
            "memory_class": memory_class,
            "details": details,
            **extra,
        },
    )


def log_database_operation(
    logger: logging.Logger,
    operation: str,
    memory_class: str,
    success: bool,
    duration_ms: float,
    record_count: int = 0,
    **extra,
):
    """Log a database operation."""
    logger.debug(
        f"DB {operation} on {memory_class}: {'success' if success else 'failed'} ({duration_ms:.2f}ms)",
        extra={
            "category": LogCategory.DATABASE,
            "event_type": f"db_{operation}",
            "event_outcome": "success" if success else "failure",
            "memory_class": memory_class,
            "duration_ms": duration_ms,
            "record_count": record_count,
            **extra,
        },
    )


def log_api_request(
    logger: logging.Logger,
    method: str,
    path: str,
    status_code: int,
    duration_ms: float,
    user_id: str | None = None,
    **extra,
):
    """Log an API request."""
    logger.info(
        f"{method} {path} -> {status_code} ({duration_ms:.2f}ms)",
        extra={
            "category": LogCategory.API,
            "event_type": "api_request",
            "event_outcome": "success" if 200 <= status_code < 400 else "failure",
            "method": method,
            "path": path,
            "status_code": status_code,
            "duration_ms": duration_ms,
            "user_id": user_id,
            **extra,
        },
    )


def log_security_event(
    logger: logging.Logger,
    event_type: str,
    message: str,
    severity: str = "warning",
    user_id: str | None = None,
    ip_address: str | None = None,
    **extra,
):
    """Log a security event."""
    log_level = getattr(logging, severity.upper(), logging.WARNING)
    logger.log(
        log_level,
        f"SECURITY: {event_type}: {message}",
        extra={
            "category": LogCategory.SECURITY,
            "event_type": f"security_{event_type}",
            "event_outcome": "detected",
            "severity": severity,
            "user_id": user_id,
            "ip_address": ip_address,
            **extra,
        },
    )
