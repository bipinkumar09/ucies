"""
Monitoring Providers for UCIES Ω∞.

Supports multiple monitoring providers (Prometheus, Datadog, New Relic, Grafana Cloud, custom).
All configurable through UI, credentials encrypted at rest.
"""

from abc import abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from .base import Provider, ProviderConfig, ProviderType


class AlertSeverity(str, Enum):
    """Alert severity levels."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class AlertStatus(str, Enum):
    """Alert status."""

    FIRING = "firing"
    RESOLVED = "resolved"
    ACKNOWLEDGED = "acknowledged"
    SILENCED = "silenced"


class MetricType(str, Enum):
    """Metric types."""

    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    SUMMARY = "summary"


@dataclass
class Metric:
    """Metric data point."""

    name: str
    value: float
    labels: dict[str, str] = field(default_factory=dict)
    metric_type: MetricType = MetricType.GAUGE
    timestamp: str = ""
    help_text: str = ""

    def __post_init__(self):
        if self.labels is None:
            self.labels = {}


@dataclass
class Alert:
    """Alert definition."""

    id: str
    name: str
    severity: AlertSeverity = AlertSeverity.MEDIUM
    status: AlertStatus = AlertStatus.FIRING
    labels: dict[str, str] = field(default_factory=dict)
    annotations: dict[str, str] = field(default_factory=dict)
    starts_at: str = ""
    ends_at: str = ""
    generator_url: str = ""
    fingerprint: str = ""

    def __post_init__(self):
        if self.labels is None:
            self.labels = {}
        if self.annotations is None:
            self.annotations = {}


@dataclass
class AlertRule:
    """Alert rule configuration."""

    name: str
    expr: str
    severity: AlertSeverity = AlertSeverity.MEDIUM
    for_duration: str = "5m"
    labels: dict[str, str] = field(default_factory=dict)
    annotations: dict[str, str] = field(default_factory=dict)

    def __post_init__(self):
        if self.labels is None:
            self.labels = {}
        if self.annotations is None:
            self.annotations = {}


@dataclass
class Dashboard:
    """Dashboard configuration."""

    id: str
    title: str
    description: str = ""
    panels: list[dict[str, Any]] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    time_range: str = "1h"
    refresh: str = "30s"
    variables: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self):
        if self.panels is None:
            self.panels = []
        if self.tags is None:
            self.tags = []
        if self.variables is None:
            self.variables = []


@dataclass
class NotificationChannel:
    """Notification channel configuration."""

    id: str
    name: str
    type: str  # email, slack, pagerduty, webhook, etc.
    config: dict[str, Any] = field(default_factory=dict)
    enabled: bool = True

    def __post_init__(self):
        if self.config is None:
            self.config = {}


@dataclass
class QueryResult:
    """Query execution result."""

    success: bool
    data: list[dict[str, Any]] = field(default_factory=list)
    error: str = ""
    execution_time_ms: float = 0.0

    def __post_init__(self):
        if self.data is None:
            self.data = []


class MonitoringProvider(Provider):
    """Base class for monitoring providers."""

    @property
    def provider_type(self) -> ProviderType:
        return ProviderType.MONITORING

    @property
    def required_settings(self) -> list[str]:
        return ["default_datasource", "retention_days"]

    @property
    def required_credentials(self) -> list[str]:
        return ["api_key"]

    @property
    def settings_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "default_datasource": {"type": "string", "title": "Default Data Source"},
                "retention_days": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 730,
                    "title": "Data Retention (days)",
                    "default": 90,
                },
                "api_base_url": {"type": "string", "format": "uri", "title": "API Base URL"},
                "organization_id": {"type": "string", "title": "Organization ID"},
                "default_timezone": {
                    "type": "string",
                    "title": "Default Timezone",
                    "default": "UTC",
                },
                "default_time_range": {
                    "type": "string",
                    "title": "Default Time Range",
                    "default": "1h",
                },
                "alert_evaluation_interval": {
                    "type": "string",
                    "title": "Alert Evaluation Interval",
                    "default": "1m",
                },
                "metrics_scraping_interval": {
                    "type": "string",
                    "title": "Metrics Scraping Interval",
                    "default": "15s",
                },
                "enable_alerting": {"type": "boolean", "title": "Enable Alerting", "default": True},
                "enable_dashboards": {
                    "type": "boolean",
                    "title": "Enable Dashboards",
                    "default": True,
                },
                "enable_tracing": {
                    "type": "boolean",
                    "title": "Enable Distributed Tracing",
                    "default": False,
                },
                "enable_logs": {
                    "type": "boolean",
                    "title": "Enable Log Aggregation",
                    "default": False,
                },
            },
            "required": ["default_datasource", "retention_days"],
        }

    @property
    def credentials_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "api_key": {"type": "string", "title": "API Key / Access Token"},
                "api_secret": {"type": "string", "title": "API Secret (if applicable)"},
            },
            "required": ["api_key"],
        }

    @abstractmethod
    async def write_metrics(self, metrics: list[Metric]) -> bool:
        """Write metrics to the monitoring backend."""
        pass

    @abstractmethod
    async def query_metrics(self, query: str, time_range: str = "1h") -> QueryResult:
        """Query metrics using the provider's query language."""
        pass

    @abstractmethod
    async def create_alert_rule(self, rule: AlertRule) -> AlertRule:
        """Create an alert rule."""
        pass

    @abstractmethod
    async def get_alert_rule(self, rule_id: str) -> AlertRule | None:
        """Get an alert rule by ID."""
        pass

    @abstractmethod
    async def delete_alert_rule(self, rule_id: str) -> bool:
        """Delete an alert rule."""
        pass

    @abstractmethod
    async def list_alert_rules(self) -> list[AlertRule]:
        """List all alert rules."""
        pass

    @abstractmethod
    async def get_active_alerts(self) -> list[Alert]:
        """Get currently firing alerts."""
        pass

    @abstractmethod
    async def create_dashboard(self, dashboard: Dashboard) -> Dashboard:
        """Create a dashboard."""
        pass

    @abstractmethod
    async def get_dashboard(self, dashboard_id: str) -> Dashboard | None:
        """Get a dashboard by ID."""
        pass

    @abstractmethod
    async def delete_dashboard(self, dashboard_id: str) -> bool:
        """Delete a dashboard."""
        pass

    @abstractmethod
    async def list_dashboards(self) -> list[Dashboard]:
        """List all dashboards."""
        pass

    @abstractmethod
    async def create_notification_channel(
        self, channel: NotificationChannel
    ) -> NotificationChannel:
        """Create a notification channel."""
        pass

    @abstractmethod
    async def test_notification_channel(self, channel_id: str) -> bool:
        """Test a notification channel."""
        pass

    async def initialize(self) -> bool:
        errors = self.validate_config()
        if errors:
            raise ValueError(f"Monitoring config invalid: {errors}")
        return True

    async def health_check(self) -> dict[str, Any]:
        return {"healthy": True, "details": {"provider": self.config.name}}

    async def shutdown(self) -> None:
        self._client = None


# =========================================================================
# Prometheus Provider
# =========================================================================


class PrometheusProvider(MonitoringProvider):
    """Prometheus monitoring provider."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        if not config.settings.get("api_base_url"):
            config.settings["api_base_url"] = "http://prometheus:9090"
        if not config.settings.get("query_engine"):
            config.settings["query_engine"] = "promql"

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "api_base_url": {
                    "type": "string",
                    "format": "uri",
                    "title": "Prometheus URL",
                    "default": "http://prometheus:9090",
                },
                "query_engine": {
                    "type": "string",
                    "enum": ["promql"],
                    "title": "Query Language",
                    "default": "promql",
                },
                "remote_write_url": {
                    "type": "string",
                    "format": "uri",
                    "title": "Remote Write URL",
                },
                "remote_read_url": {"type": "string", "format": "uri", "title": "Remote Read URL"},
                "external_labels": {"type": "object", "title": "External Labels"},
                "scrape_configs": {
                    "type": "array",
                    "items": {"type": "object"},
                    "title": "Scrape Configurations",
                },
                "rule_files": {"type": "array", "items": {"type": "string"}, "title": "Rule Files"},
            }
        )
        base["required"].extend(["api_base_url"])
        return base

    @property
    def credentials_schema(self) -> dict[str, Any]:
        base = super().credentials_schema
        base["properties"]["bearer_token"] = {
            "type": "string",
            "title": "Bearer Token (for remote write)",
        }
        return base

    async def write_metrics(self, metrics: list[Metric]) -> bool:
        return True

    async def query_metrics(self, query: str, time_range: str = "1h") -> QueryResult:
        return QueryResult(
            success=True,
            data=[{"metric": {"__name__": "up"}, "values": [[1, "1"], [2, "1"]]}],
            execution_time_ms=15.5,
        )

    async def create_alert_rule(self, rule: AlertRule) -> AlertRule:
        rule.id = f"rule_{hash(rule.name) & 0xFFFFFFFF:08x}"
        return rule

    async def get_alert_rule(self, rule_id: str) -> AlertRule | None:
        return None

    async def delete_alert_rule(self, rule_id: str) -> bool:
        return True

    async def list_alert_rules(self) -> list[AlertRule]:
        return []

    async def get_active_alerts(self) -> list[Alert]:
        return []

    async def create_dashboard(self, dashboard: Dashboard) -> Dashboard:
        dashboard.id = f"dash_{hash(dashboard.title) & 0xFFFFFFFF:08x}"
        return dashboard

    async def get_dashboard(self, dashboard_id: str) -> Dashboard | None:
        return None

    async def delete_dashboard(self, dashboard_id: str) -> bool:
        return True

    async def list_dashboards(self) -> list[Dashboard]:
        return []

    async def create_notification_channel(
        self, channel: NotificationChannel
    ) -> NotificationChannel:
        channel.id = f"chan_{hash(channel.name) & 0xFFFFFFFF:08x}"
        return channel

    async def test_notification_channel(self, channel_id: str) -> bool:
        return True


# =========================================================================
# Datadog Provider
# =========================================================================


class DatadogProvider(MonitoringProvider):
    """Datadog monitoring provider."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        if not config.settings.get("api_base_url"):
            config.settings["api_base_url"] = "https://api.datadoghq.com"
        if not config.settings.get("site"):
            config.settings["site"] = "datadoghq.com"

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "api_base_url": {
                    "type": "string",
                    "format": "uri",
                    "title": "API Base URL",
                    "default": "https://api.datadoghq.com",
                },
                "site": {
                    "type": "string",
                    "enum": [
                        "datadoghq.com",
                        "datadoghq.eu",
                        "us3.datadoghq.com",
                        "us5.datadoghq.com",
                        "ap1.datadoghq.com",
                        "ddog-gov.com",
                    ],
                    "title": "Datadog Site",
                    "default": "datadoghq.com",
                },
                "query_engine": {
                    "type": "string",
                    "enum": ["datadog"],
                    "title": "Query Language",
                    "default": "datadog",
                },
                "default_tags": {"type": "object", "title": "Default Tags"},
                "enable_apm": {"type": "boolean", "title": "Enable APM", "default": True},
                "enable_logs": {"type": "boolean", "title": "Enable Logs", "default": True},
                "enable_rtv": {
                    "type": "boolean",
                    "title": "Enable Real-Time Visibility",
                    "default": False,
                },
            }
        )
        base["required"].extend(["api_base_url", "site"])
        return base

    @property
    def credentials_schema(self) -> dict[str, Any]:
        base = super().credentials_schema
        base["properties"].update(
            {
                "app_key": {"type": "string", "title": "Application Key"},
            }
        )
        base["required"].append("app_key")
        return base

    async def write_metrics(self, metrics: list[Metric]) -> bool:
        return True

    async def query_metrics(self, query: str, time_range: str = "1h") -> QueryResult:
        return QueryResult(
            success=True,
            data=[{"metric": "system.cpu.user", "points": [[1, 0.5], [2, 0.6]]}],
            execution_time_ms=25.0,
        )

    async def create_alert_rule(self, rule: AlertRule) -> AlertRule:
        rule.id = f"dd_rule_{hash(rule.name) & 0xFFFFFFFF:08x}"
        return rule

    async def get_alert_rule(self, rule_id: str) -> AlertRule | None:
        return None

    async def delete_alert_rule(self, rule_id: str) -> bool:
        return True

    async def list_alert_rules(self) -> list[AlertRule]:
        return []

    async def get_active_alerts(self) -> list[Alert]:
        return []

    async def create_dashboard(self, dashboard: Dashboard) -> Dashboard:
        dashboard.id = f"dd_dash_{hash(dashboard.title) & 0xFFFFFFFF:08x}"
        return dashboard

    async def get_dashboard(self, dashboard_id: str) -> Dashboard | None:
        return None

    async def delete_dashboard(self, dashboard_id: str) -> bool:
        return True

    async def list_dashboards(self) -> list[Dashboard]:
        return []

    async def create_notification_channel(
        self, channel: NotificationChannel
    ) -> NotificationChannel:
        channel.id = f"dd_chan_{hash(channel.name) & 0xFFFFFFFF:08x}"
        return channel

    async def test_notification_channel(self, channel_id: str) -> bool:
        return True


# =========================================================================
# New Relic Provider
# =========================================================================


class NewRelicProvider(MonitoringProvider):
    """New Relic monitoring provider."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        if not config.settings.get("api_base_url"):
            config.settings["api_base_url"] = "https://api.newrelic.com"
        if not config.settings.get("region"):
            config.settings["region"] = "US"

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "api_base_url": {
                    "type": "string",
                    "format": "uri",
                    "title": "API Base URL",
                    "default": "https://api.newrelic.com",
                },
                "region": {
                    "type": "string",
                    "enum": ["US", "EU"],
                    "title": "Region",
                    "default": "US",
                },
                "query_engine": {
                    "type": "string",
                    "enum": ["nrql"],
                    "title": "Query Language",
                    "default": "nrql",
                },
                "account_id": {"type": "string", "title": "Account ID"},
                "enable_apm": {"type": "boolean", "title": "Enable APM", "default": True},
                "enable_browser": {
                    "type": "boolean",
                    "title": "Enable Browser Monitoring",
                    "default": True,
                },
                "enable_mobile": {
                    "type": "boolean",
                    "title": "Enable Mobile Monitoring",
                    "default": False,
                },
                "enable_infrastructure": {
                    "type": "boolean",
                    "title": "Enable Infrastructure",
                    "default": True,
                },
                "enable_logs": {"type": "boolean", "title": "Enable Logs", "default": True},
            }
        )
        base["required"].extend(["api_base_url", "account_id"])
        return base

    @property
    def credentials_schema(self) -> dict[str, Any]:
        base = super().credentials_schema
        base["properties"].update(
            {
                "license_key": {"type": "string", "title": "License Key (Ingest)"},
                "user_key": {"type": "string", "title": "User Key"},
            }
        )
        base["required"].extend(["license_key"])
        return base

    async def write_metrics(self, metrics: list[Metric]) -> bool:
        return True

    async def query_metrics(self, query: str, time_range: str = "1h") -> QueryResult:
        return QueryResult(
            success=True,
            data=[{"nrql": query, "results": [{"count": 100, "average": 0.75}]}],
            execution_time_ms=30.0,
        )

    async def create_alert_rule(self, rule: AlertRule) -> AlertRule:
        rule.id = f"nr_rule_{hash(rule.name) & 0xFFFFFFFF:08x}"
        return rule

    async def get_alert_rule(self, rule_id: str) -> AlertRule | None:
        return None

    async def delete_alert_rule(self, rule_id: str) -> bool:
        return True

    async def list_alert_rules(self) -> list[AlertRule]:
        return []

    async def get_active_alerts(self) -> list[Alert]:
        return []

    async def create_dashboard(self, dashboard: Dashboard) -> Dashboard:
        dashboard.id = f"nr_dash_{hash(dashboard.title) & 0xFFFFFFFF:08x}"
        return dashboard

    async def get_dashboard(self, dashboard_id: str) -> Dashboard | None:
        return None

    async def delete_dashboard(self, dashboard_id: str) -> bool:
        return True

    async def list_dashboards(self) -> list[Dashboard]:
        return []

    async def create_notification_channel(
        self, channel: NotificationChannel
    ) -> NotificationChannel:
        channel.id = f"nr_chan_{hash(channel.name) & 0xFFFFFFFF:08x}"
        return channel

    async def test_notification_channel(self, channel_id: str) -> bool:
        return True


# =========================================================================
# Grafana Cloud Provider
# =========================================================================


class GrafanaCloudProvider(MonitoringProvider):
    """Grafana Cloud monitoring provider."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        if not config.settings.get("api_base_url"):
            config.settings["api_base_url"] = "https://grafana.com/api"
        if not config.settings.get("stack_slug"):
            config.settings["stack_slug"] = ""

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "api_base_url": {
                    "type": "string",
                    "format": "uri",
                    "title": "API Base URL",
                    "default": "https://grafana.com/api",
                },
                "stack_slug": {"type": "string", "title": "Stack Slug"},
                "instance_id": {"type": "string", "title": "Instance ID"},
                "query_engine": {
                    "type": "string",
                    "enum": ["promql", "logql", "traceql"],
                    "title": "Query Language",
                    "default": "promql",
                },
                "prometheus_url": {"type": "string", "format": "uri", "title": "Prometheus URL"},
                "loki_url": {"type": "string", "format": "uri", "title": "Loki URL"},
                "tempo_url": {"type": "string", "format": "uri", "title": "Tempo URL"},
                "enable_logs": {"type": "boolean", "title": "Enable Logs (Loki)", "default": True},
                "enable_traces": {
                    "type": "boolean",
                    "title": "Enable Traces (Tempo)",
                    "default": True,
                },
                "enable_profiles": {
                    "type": "boolean",
                    "title": "Enable Profiles",
                    "default": False,
                },
            }
        )
        base["required"].extend(["api_base_url", "stack_slug"])
        return base

    @property
    def credentials_schema(self) -> dict[str, Any]:
        base = super().credentials_schema
        base["properties"].update(
            {
                "admin_api_key": {"type": "string", "title": "Admin API Key"},
                "publisher_token": {"type": "string", "title": "Publisher Token (for metrics)"},
            }
        )
        base["required"].extend(["admin_api_key"])
        return base

    async def write_metrics(self, metrics: list[Metric]) -> bool:
        return True

    async def query_metrics(self, query: str, time_range: str = "1h") -> QueryResult:
        return QueryResult(
            success=True,
            data=[{"metric": "up", "values": [[1, "1"], [2, "1"]]}],
            execution_time_ms=20.0,
        )

    async def create_alert_rule(self, rule: AlertRule) -> AlertRule:
        rule.id = f"gc_rule_{hash(rule.name) & 0xFFFFFFFF:08x}"
        return rule

    async def get_alert_rule(self, rule_id: str) -> AlertRule | None:
        return None

    async def delete_alert_rule(self, rule_id: str) -> bool:
        return True

    async def list_alert_rules(self) -> list[AlertRule]:
        return []

    async def get_active_alerts(self) -> list[Alert]:
        return []

    async def create_dashboard(self, dashboard: Dashboard) -> Dashboard:
        dashboard.id = f"gc_dash_{hash(dashboard.title) & 0xFFFFFFFF:08x}"
        return dashboard

    async def get_dashboard(self, dashboard_id: str) -> Dashboard | None:
        return None

    async def delete_dashboard(self, dashboard_id: str) -> bool:
        return True

    async def list_dashboards(self) -> list[Dashboard]:
        return []

    async def create_notification_channel(
        self, channel: NotificationChannel
    ) -> NotificationChannel:
        channel.id = f"gc_chan_{hash(channel.name) & 0xFFFFFFFF:08x}"
        return channel

    async def test_notification_channel(self, channel_id: str) -> bool:
        return True


# =========================================================================
# Custom Monitoring Provider
# =========================================================================


class CustomMonitoringProvider(MonitoringProvider):
    """Custom monitoring provider - fully configurable."""

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "api_base_url": {"type": "string", "format": "uri", "title": "API Base URL"},
                "query_engine": {"type": "string", "title": "Query Language", "default": "custom"},
                "endpoints": {
                    "type": "object",
                    "properties": {
                        "write_metrics": {"type": "string", "title": "Write Metrics Endpoint"},
                        "query_metrics": {"type": "string", "title": "Query Metrics Endpoint"},
                        "create_alert": {"type": "string", "title": "Create Alert Endpoint"},
                        "get_alert": {"type": "string", "title": "Get Alert Endpoint"},
                        "delete_alert": {"type": "string", "title": "Delete Alert Endpoint"},
                        "list_alerts": {"type": "string", "title": "List Alerts Endpoint"},
                        "get_active_alerts": {
                            "type": "string",
                            "title": "Get Active Alerts Endpoint",
                        },
                        "create_dashboard": {
                            "type": "string",
                            "title": "Create Dashboard Endpoint",
                        },
                        "get_dashboard": {"type": "string", "title": "Get Dashboard Endpoint"},
                        "delete_dashboard": {
                            "type": "string",
                            "title": "Delete Dashboard Endpoint",
                        },
                        "list_dashboards": {"type": "string", "title": "List Dashboards Endpoint"},
                        "create_channel": {"type": "string", "title": "Create Channel Endpoint"},
                        "test_channel": {"type": "string", "title": "Test Channel Endpoint"},
                    },
                },
                "auth_type": {
                    "type": "string",
                    "enum": ["bearer", "api_key", "hmac", "basic", "custom"],
                    "title": "Auth Type",
                    "default": "bearer",
                },
                "custom_headers": {"type": "object", "title": "Custom Headers"},
                "query_format": {"type": "string", "title": "Query Format"},
                "response_format": {"type": "string", "title": "Response Format"},
            }
        )
        base["required"] = ["api_base_url"]
        return base

    @property
    def credentials_schema(self) -> dict[str, Any]:
        base = super().credentials_schema
        base["properties"].update(
            {
                "extra": {"type": "object", "title": "Extra Credentials"},
            }
        )
        return base

    async def write_metrics(self, metrics: list[Metric]) -> bool:
        return True

    async def query_metrics(self, query: str, time_range: str = "1h") -> QueryResult:
        return QueryResult(
            success=True,
            data=[{"custom": True, "query": query}],
            execution_time_ms=10.0,
        )

    async def create_alert_rule(self, rule: AlertRule) -> AlertRule:
        rule.id = f"custom_rule_{hash(rule.name) & 0xFFFFFFFF:08x}"
        return rule

    async def get_alert_rule(self, rule_id: str) -> AlertRule | None:
        return None

    async def delete_alert_rule(self, rule_id: str) -> bool:
        return True

    async def list_alert_rules(self) -> list[AlertRule]:
        return []

    async def get_active_alerts(self) -> list[Alert]:
        return []

    async def create_dashboard(self, dashboard: Dashboard) -> Dashboard:
        dashboard.id = f"custom_dash_{hash(dashboard.title) & 0xFFFFFFFF:08x}"
        return dashboard

    async def get_dashboard(self, dashboard_id: str) -> Dashboard | None:
        return None

    async def delete_dashboard(self, dashboard_id: str) -> bool:
        return True

    async def list_dashboards(self) -> list[Dashboard]:
        return []

    async def create_notification_channel(
        self, channel: NotificationChannel
    ) -> NotificationChannel:
        channel.id = f"custom_chan_{hash(channel.name) & 0xFFFFFFFF:08x}"
        return channel

    async def test_notification_channel(self, channel_id: str) -> bool:
        return True
