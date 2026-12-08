"""Prometheus alerting rules for UCIES Ω∞ Constitutional Governance Framework."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class AlertSeverity(StrEnum):
    """Alert severity levels."""
    CRITICAL = "critical"    # P1 - Immediate response required
    WARNING = "warning"      # P2 - Response within 1 hour
    INFO = "info"            # P3 - Response within 24 hours


class AlertCategory(StrEnum):
    """Alert categories."""
    CONSTITUTIONAL = "constitutional"  # Constitutional halts, law violations
    AVAILABILITY = "availability"      # Service uptime, health
    PERFORMANCE = "performance"        # Latency, throughput
    CAPACITY = "capacity"              # Resource usage, disk, memory
    SECURITY = "security"              # Security events
    DATA_QUALITY = "data_quality"      # Evidence, validation issues
    OPERATIONAL = "operational"        # Review timeouts, remediation delays


@dataclass
class AlertRule:
    """Prometheus alert rule definition."""
    name: str
    expr: str
    for_duration: str
    severity: AlertSeverity
    category: AlertCategory
    summary: str
    description: str
    labels: dict[str, str] = field(default_factory=dict)
    annotations: dict[str, str] = field(default_factory=dict)

    def to_yaml(self) -> str:
        """Convert to PrometheusRule YAML format."""
        lines = [
            f"        - alert: {self.name}",
            f"          expr: {self.expr}",
            f"          for: {self.for_duration}",
            "          labels:",
        ]
        for k, v in {**{"severity": self.severity.value, "category": self.category.value}, **self.labels}.items():
            # Quote values that contain colons or special chars
            if ":" in v or "{" in v or "}" in v or "|" in v:
                lines.append(f'            {k}: "{v}"')
            else:
                lines.append(f"            {k}: {v}")
        lines.append("          annotations:")
        for k, v in {**{"summary": self.summary, "description": self.description}, **self.annotations}.items():
            # Quote values that contain colons or special chars
            if ":" in v or "{" in v or "}" in v or "|" in v:
                lines.append(f'            {k}: "{v}"')
            else:
                lines.append(f"            {k}: {v}")
        return "\n".join(lines)


# Alert Rules for UCIES
ALERT_RULES: list[AlertRule] = [
    # ========================================================================
    # P1 - CRITICAL: Constitutional Alerts (Immediate Response)
    # ========================================================================

    AlertRule(
        name="UCIESConstitutionalHaltActive",
        expr='ucies_constitutional_halt_active == 1',
        for_duration="0s",  # Immediate - constitutional halts require instant action
        severity=AlertSeverity.CRITICAL,
        category=AlertCategory.CONSTITUTIONAL,
        summary="Constitutional halt active for assessment {{ $labels.assessment_id }}",
        description=(
            "LAW-030 triggered constitutional halt. Assessment {{ $labels.assessment_id }} "
            "({{ $labels.assessment_type }}) halted due to: {{ $labels.error_type }}. "
            "All operations suspended pending A5+ review (LAW-036)."
        ),
        labels={
            "runbook": "constitutional-halt-response",
            "escalation": "immediate",
        },
    ),

    AlertRule(
        name="UCIESConstitutionalHaltRate",
        expr='rate(ucies_constitutional_halts_total[5m]) > 0.1',
        for_duration="1m",
        severity=AlertSeverity.CRITICAL,
        category=AlertCategory.CONSTITUTIONAL,
        summary="High rate of constitutional halts detected",
        description=(
            "Constitutional halts occurring at {{ $value | humanizeRate }}/s. "
            "This indicates systemic governance failures requiring immediate investigation."
        ),
        labels={
            "runbook": "constitutional-halt-rate",
            "escalation": "immediate",
        },
    ),

    AlertRule(
        name="UCIESCriticalGateFailureRate",
        expr='rate(ucies_gate_evaluations_total{result="failed",gate_id=~"G1|G5|G6|G7|G11|G14|G15|G16"}[5m]) > 0.05',
        for_duration="2m",
        severity=AlertSeverity.CRITICAL,
        category=AlertCategory.CONSTITUTIONAL,
        summary="High critical gate failure rate",
        description=(
            "Critical gates (G1, G5, G6, G7, G11, G14, G15, G16) failing at {{ $value | humanizeRate }}/s. "
            "Constitutional compliance at risk."
        ),
        labels={
            "runbook": "critical-gate-failures",
            "escalation": "immediate",
        },
    ),

    # ========================================================================
    # P2 - WARNING: Availability & Health
    # ========================================================================

    AlertRule(
        name="UCIESApiDown",
        expr='up{job="ucies-api"} == 0',
        for_duration="1m",
        severity=AlertSeverity.WARNING,
        category=AlertCategory.AVAILABILITY,
        summary="UCIES API instance down",
        description="UCIES API pod {{ $labels.pod }} has been down for 1 minute.",
        labels={"runbook": "api-down"},
    ),

    AlertRule(
        name="UCIESApiHighErrorRate",
        expr='rate(ucies_http_requests_total{status_code=~"5.."}[5m]) > 0.05',
        for_duration="2m",
        severity=AlertSeverity.WARNING,
        category=AlertCategory.AVAILABILITY,
        summary="High API error rate (5xx)",
        description="API returning {{ $value | humanizePercentage }} 5xx errors. Check logs and dependencies.",
        labels={"runbook": "api-high-errors"},
    ),

    AlertRule(
        name="UCIESApiHighLatency",
        expr='histogram_quantile(0.95, rate(ucies_http_request_duration_seconds_bucket[5m])) > 2',
        for_duration="5m",
        severity=AlertSeverity.WARNING,
        category=AlertCategory.PERFORMANCE,
        summary="High API latency (p95 > 2s)",
        description="API p95 latency is {{ $value | humanizeDuration }}. Investigate slow endpoints.",
        labels={"runbook": "api-high-latency"},
    ),

    # ========================================================================
    # P2 - WARNING: Review Workflow Alerts
    # ========================================================================

    AlertRule(
        name="UCIESReviewTimeoutCritical",
        expr='rate(ucies_review_timeouts_total{priority="CONSTITUTIONAL"}[10m]) > 0',
        for_duration="0s",
        severity=AlertSeverity.WARNING,
        category=AlertCategory.OPERATIONAL,
        summary="Constitutional priority review timeout",
        description=(
            "A CONSTITUTIONAL priority review has timed out. This requires immediate A7 escalation "
            "per LAW-036. Review {{ $labels.review_id }} for assessment {{ $labels.assessment_id }}."
        ),
        labels={"runbook": "review-timeout-constitutional", "escalation": "A7"},
    ),

    AlertRule(
        name="UCIESReviewTimeoutHigh",
        expr='rate(ucies_review_timeouts_total{priority="HIGH"}[15m]) > 0.1',
        for_duration="5m",
        severity=AlertSeverity.WARNING,
        category=AlertCategory.OPERATIONAL,
        summary="High priority review timeouts",
        description=(
            "HIGH priority reviews timing out at {{ $value | humanizeRate }}/min. "
            "Reviewer capacity may be insufficient."
        ),
        labels={"runbook": "review-timeout-high"},
    ),

    AlertRule(
        name="UCIESReviewBacklog",
        expr='ucies_reviews_total{review_status="PENDING"} > 10',
        for_duration="10m",
        severity=AlertSeverity.WARNING,
        category=AlertCategory.OPERATIONAL,
        summary="Review backlog building",
        description="{{ $value }} reviews pending assignment. Consider adding reviewers or escalating.",
        labels={"runbook": "review-backlog"},
    ),

    AlertRule(
        name="UCIESReviewEscalationRate",
        expr='rate(ucies_review_escalations_total[15m]) > 0.05',
        for_duration="5m",
        severity=AlertSeverity.WARNING,
        category=AlertCategory.OPERATIONAL,
        summary="High review escalation rate",
        description="Reviews escalating at {{ $value | humanizeRate }}/min. Reviewer authority gaps detected.",
        labels={"runbook": "review-escalations"},
    ),

    # ========================================================================
    # P2 - WARNING: Remediation Alerts
    # ========================================================================

    AlertRule(
        name="UCIESRemediationOverdue",
        expr='ucies_remediation_plans_total{remediation_status="IN_PROGRESS"} and (time() - ucies_remediation_plan_started_timestamp) > 86400',
        for_duration="0s",
        severity=AlertSeverity.WARNING,
        category=AlertCategory.OPERATIONAL,
        summary="Remediation plan overdue",
        description=(
            "Remediation plan {{ $labels.plan_id }} for assessment {{ $labels.assessment_id }} "
            "has been in progress for >24h without completion."
        ),
        labels={"runbook": "remediation-overdue"},
    ),

    AlertRule(
        name="UCIESRemediationFailureRate",
        expr='rate(ucies_remediation_verifications_total{result="failed"}[1h]) > 0.1',
        for_duration="10m",
        severity=AlertSeverity.WARNING,
        category=AlertCategory.OPERATIONAL,
        summary="High remediation verification failure rate",
        description="Remediation verifications failing at {{ $value | humanizeRate }}/min. Root cause analysis needed.",
        labels={"runbook": "remediation-failures"},
    ),

    # ========================================================================
    # P3 - INFO: Capacity & Performance
    # ========================================================================

    AlertRule(
        name="UCIESHighMemoryUsage",
        expr='(container_memory_usage_bytes{pod=~"ucies-api-.*"} / container_spec_memory_limit_bytes{pod=~"ucies-api-.*"}) > 0.85',
        for_duration="10m",
        severity=AlertSeverity.INFO,
        category=AlertCategory.CAPACITY,
        summary="High memory usage on UCIES API",
        description="Pod {{ $labels.pod }} memory usage at {{ $value | humanizePercentage }} of limit.",
        labels={"runbook": "high-memory"},
    ),

    AlertRule(
        name="UCIESHighCPUUsage",
        expr='(rate(container_cpu_usage_seconds_total{pod=~"ucies-api-.*"}[5m]) / container_spec_cpu_quota{pod=~"ucies-api-.*"} * container_spec_cpu_period{pod=~"ucies-api-.*"}) > 0.85',
        for_duration="15m",
        severity=AlertSeverity.INFO,
        category=AlertCategory.CAPACITY,
        summary="High CPU usage on UCIES API",
        description="Pod {{ $labels.pod }} CPU usage at {{ $value | humanizePercentage }} of limit.",
        labels={"runbook": "high-cpu"},
    ),

    AlertRule(
        name="UCIESDatabaseSizeGrowth",
        expr='rate(ucies_database_size_bytes[1h]) > 100000000',  # >100MB/hour
        for_duration="30m",
        severity=AlertSeverity.INFO,
        category=AlertCategory.CAPACITY,
        summary="Rapid database growth detected",
        description="Database {{ $labels.memory_class }} growing at {{ $value | humanize }}/h. Check for evidence accumulation.",
        labels={"runbook": "database-growth"},
    ),

    AlertRule(
        name="UCIESDiskSpaceLow",
        expr='(kubelet_volume_stats_available_bytes{persistentvolumeclaim=~"ucies-data-.*"} / kubelet_volume_stats_capacity_bytes{persistentvolumeclaim=~"ucies-data-.*"}) < 0.15',
        for_duration="5m",
        severity=AlertSeverity.WARNING,
        category=AlertCategory.CAPACITY,
        summary="Low disk space on UCIES PVC",
        description="PVC {{ $labels.persistentvolumeclaim }} has {{ $value | humanizePercentage }} free space remaining.",
        labels={"runbook": "disk-space-low"},
    ),

    # ========================================================================
    # P3 - INFO: Data Quality
    # ========================================================================

    AlertRule(
        name="UCIESCrossDomainValidationFailures",
        expr='rate(ucies_cross_domain_validations_total{result="failed"}[15m]) > 0.02',
        for_duration="10m",
        severity=AlertSeverity.INFO,
        category=AlertCategory.DATA_QUALITY,
        summary="Cross-domain validation failures",
        description="Cross-domain validations failing at {{ $value | humanizeRate }}/min. Domain alignment issues detected.",
        labels={"runbook": "cross-domain-failures"},
    ),

    AlertRule(
        name="UCIESEvidencePackageFailures",
        expr='rate(ucies_evidence_packages_total{result="failed"}[15m]) > 0.01',
        for_duration="10m",
        severity=AlertSeverity.INFO,
        category=AlertCategory.DATA_QUALITY,
        summary="Evidence package creation failures",
        description="Evidence packages failing at {{ $value | humanizeRate }}/min. Check evidence integrity.",
        labels={"runbook": "evidence-package-failures"},
    ),

    AlertRule(
        name="UCIESDatabaseOperationErrors",
        expr='rate(ucies_database_operations_total{result="failed"}[5m]) > 0.01',
        for_duration="5m",
        severity=AlertSeverity.INFO,
        category=AlertCategory.DATA_QUALITY,
        summary="Database operation errors",
        description="Database operations failing at {{ $value | humanizeRate }}/min on {{ $labels.memory_class }}.",
        labels={"runbook": "database-errors"},
    ),

    # ========================================================================
    # P3 - INFO: Constitutional Compliance Trends
    # ========================================================================

    AlertRule(
        name="UCIESLawViolationTrend",
        expr='rate(ucies_law_enforcements_total{result="failed"}[1h]) > 0.1',
        for_duration="30m",
        severity=AlertSeverity.INFO,
        category=AlertCategory.CONSTITUTIONAL,
        summary="Increasing law violation trend",
        description="Law enforcement failures at {{ $value | humanizeRate }}/min. Law {{ $labels.law_id }} showing violations.",
        labels={"runbook": "law-violations"},
    ),

    AlertRule(
        name="UCIESAssessmentFailureRate",
        expr='rate(ucies_assessments_total{result="failed"}[15m]) > 0.1',
        for_duration="10m",
        severity=AlertSeverity.INFO,
        category=AlertCategory.OPERATIONAL,
        summary="High assessment failure rate",
        description="Assessments failing at {{ $value | humanizeRate }}/min. Type: {{ $labels.assessment_type }}.",
        labels={"runbook": "assessment-failures"},
    ),
]


def generate_prometheus_rules_yaml() -> str:
    """Generate PrometheusRule YAML for all alert rules."""
    lines = [
        "apiVersion: monitoring.coreos.com/v1",
        "kind: PrometheusRule",
        "metadata:",
        "  name: ucies-alerts",
        "  namespace: ucies",
        "  labels:",
        "    app.kubernetes.io/name: ucies",
        "    prometheus: k8s",
        "    role: alert-rules",
        "spec:",
        "  groups:",
    ]

    # Group by category
    categories = {
        "constitutional": [],
        "availability": [],
        "performance": [],
        "capacity": [],
        "operational": [],
        "data_quality": [],
        "security": [],
    }

    for rule in ALERT_RULES:
        cat = rule.category.value
        if cat in categories:
            categories[cat].append(rule)

    # Output rules grouped by category
    for cat_name, rules in categories.items():
        if not rules:
            continue
        lines.append(f"    - name: ucies-{cat_name}")
        lines.append("      interval: 30s")
        lines.append("      rules:")
        for rule in rules:
            lines.append(rule.to_yaml())

    return "\n".join(lines)


def write_prometheus_rules(file_path: str):
    """Write PrometheusRule to file."""
    with open(file_path, "w") as f:
        f.write(generate_prometheus_rules_yaml())


if __name__ == "__main__":
    import sys
    output = sys.argv[1] if len(sys.argv) > 1 else "k8s/base/prometheus-rules.yaml"
    write_prometheus_rules(output)
    print(f"Generated PrometheusRule at {output}")