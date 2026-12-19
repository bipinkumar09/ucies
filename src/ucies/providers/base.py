"""
Base provider classes and interfaces for UCIES Ω∞.

All providers implement the Provider interface and are configured via
ProviderConfig which is stored encrypted in the database.
"""

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any


class ProviderType(str, Enum):
    """Types of external providers supported."""

    AUTH = "auth"  # Authentication (OAuth, SAML, OIDC, LDAP, custom)
    EMAIL_SMS = "email_sms"  # Email (SMTP, SendGrid, SES, Mailgun) + SMS (Twilio, Plivo, Vonage)
    PAYMENT = "payment"  # Stripe, Razorpay, PayPal, Paytm, Adyen, custom
    STORAGE = "storage"  # S3, GCS, Azure Blob, MinIO, local, custom
    AI = "ai"  # OpenAI, Anthropic, local LLMs, self-evolving models, custom
    VIDEO = "video"  # Mux, Cloudflare Stream, AWS IVS, custom
    MONITORING = "monitoring"  # Prometheus, Datadog, New Relic, Grafana Cloud, custom


class ProviderStatus(str, Enum):
    """Provider instance status."""

    CONFIGURED = "configured"  # Config saved, not tested
    ACTIVE = "active"  # Tested and working
    DEGRADED = "degraded"  # Partial functionality
    FAILED = "failed"  # Last health check failed
    DISABLED = "disabled"  # Manually disabled
    ROTATING = "rotating"  # Credentials being rotated


@dataclass
class ProviderConfig:
    """
    Universal provider configuration.

    Stored encrypted in database. All sensitive fields are encrypted at rest.
    """

    # Identification
    provider_id: str = field(default_factory=lambda: f"prov-{uuid.uuid4().hex[:12]}")
    provider_type: ProviderType = ProviderType.AUTH
    name: str = ""  # Human-readable name (e.g., "Production Stripe")
    description: str = ""

    # Provider-specific settings (JSON, validated against provider schema)
    settings: dict[str, Any] = field(default_factory=dict)

    # Credentials (encrypted at rest)
    credentials: dict[str, str] = field(default_factory=dict)  # Encrypted key-value

    # Metadata
    is_default: bool = False  # Default provider for this type
    priority: int = 100  # Lower = higher priority for failover
    tags: list[str] = field(default_factory=list)

    # Status
    status: ProviderStatus = ProviderStatus.CONFIGURED
    last_health_check: datetime | None = None
    health_check_error: str = ""
    consecutive_failures: int = 0

    # Audit
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    created_by: str = ""
    updated_by: str = ""

    # Encryption metadata
    encryption_version: int = 1
    key_rotation_at: datetime | None = None


class Provider(ABC):
    """
    Abstract base class for all providers.

    Each provider type implements its own interface extending this base.
    Providers are stateless - all config comes from ProviderConfig.
    """

    def __init__(self, config: ProviderConfig):
        self.config = config
        self._client: Any = None

    @property
    @abstractmethod
    def provider_type(self) -> ProviderType:
        """Return the provider type this implementation handles."""
        pass

    @property
    @abstractmethod
    def required_settings(self) -> list[str]:
        """List of required settings keys for this provider."""
        pass

    @property
    @abstractmethod
    def required_credentials(self) -> list[str]:
        """List of required credential keys for this provider."""
        pass

    @property
    @abstractmethod
    def settings_schema(self) -> dict[str, Any]:
        """JSON Schema for validating settings."""
        pass

    @property
    @abstractmethod
    def credentials_schema(self) -> dict[str, Any]:
        """JSON Schema for validating credentials."""
        pass

    @abstractmethod
    async def initialize(self) -> bool:
        """
        Initialize the provider (create connections, validate credentials).
        Returns True if successful.
        """
        pass

    @abstractmethod
    async def health_check(self) -> dict[str, Any]:
        """
        Perform health check.
        Returns dict with 'healthy': bool, 'details': dict, 'error': str (optional).
        """
        pass

    @abstractmethod
    async def shutdown(self) -> None:
        """Clean up resources (close connections, etc.)."""
        pass

    def validate_config(self) -> list[str]:
        """Validate config against schemas. Returns list of errors (empty if valid)."""
        errors = []
        for key in self.required_settings:
            if key not in self.config.settings:
                errors.append(f"Missing required setting: {key}")
        for key in self.required_credentials:
            if key not in self.config.credentials:
                errors.append(f"Missing required credential: {key}")
        return errors

    def get_decrypted_credentials(self) -> dict[str, str]:
        """Get decrypted credentials. Override in subclasses if using custom decryption."""
        # In production, this would decrypt using the encryption service
        return self.config.credentials


class ProviderRegistry:
    """
    Registry for provider implementations.

    Maps provider type + provider name (e.g., "auth:google") to implementation class.
    """

    def __init__(self):
        self._providers: dict[str, type[Provider]] = {}
        self._schemas: dict[str, dict[str, Any]] = {}

    def register(
        self, provider_type: ProviderType, name: str, provider_class: type[Provider]
    ) -> None:
        """Register a provider implementation."""
        key = f"{provider_type.value}:{name}"
        self._providers[key] = provider_class

        # Store schemas for UI form generation
        instance = provider_class(ProviderConfig(provider_type=provider_type))
        self._schemas[key] = {
            "settings": instance.settings_schema,
            "credentials": instance.credentials_schema,
            "required_settings": instance.required_settings,
            "required_credentials": instance.required_credentials,
        }

    def get(self, provider_type: ProviderType, name: str) -> type[Provider] | None:
        """Get provider class by type and name."""
        return self._providers.get(f"{provider_type.value}:{name}")

    def list_providers(self, provider_type: ProviderType | None = None) -> list[dict[str, Any]]:
        """List all registered providers, optionally filtered by type."""
        result = []
        for key, provider_class in self._providers.items():
            ptype, name = key.split(":", 1)
            if provider_type and ptype != provider_type.value:
                continue
            schema = self._schemas.get(key, {})
            result.append(
                {
                    "type": ptype,
                    "name": name,
                    "key": key,
                    "description": provider_class.__doc__ or "",
                    "schemas": schema,
                }
            )
        return result

    def get_schema(self, provider_type: ProviderType, name: str) -> dict[str, Any] | None:
        """Get JSON schemas for a provider."""
        return self._schemas.get(f"{provider_type.value}:{name}")

    def create_instance(self, config: ProviderConfig) -> Provider:
        """Create provider instance from config."""
        provider_class = self.get(config.provider_type, config.name)
        if not provider_class:
            raise ValueError(f"Unknown provider: {config.provider_type.value}:{config.name}")
        return provider_class(config)


# Global registry instance
_provider_registry: ProviderRegistry | None = None


def get_provider_registry() -> ProviderRegistry:
    """Get or create global provider registry."""
    global _provider_registry
    if _provider_registry is None:
        _provider_registry = ProviderRegistry()
        _register_builtin_providers(_provider_registry)
    return _provider_registry


def _register_builtin_providers(registry: ProviderRegistry) -> None:
    """Register built-in provider implementations."""
    # Import here to avoid circular imports
    from .ai import (
        AnthropicProvider,
        CustomAIProvider,
        LocalLLMProvider,
        OpenAIProvider,
        SelfEvolvingAIProvider,
    )
    from .auth import (
        CustomAuthProvider,
        GitHubAuthProvider,
        GoogleAuthProvider,
        LDAPAuthProvider,
        MicrosoftAuthProvider,
        OIDCAuthProvider,
        SAMLAuthProvider,
    )
    from .email_sms import (
        MailgunEmailProvider,
        PlivoSMSProvider,
        SendGridEmailProvider,
        SESEmailProvider,
        SMTPEmailProvider,
        TwilioSMSProvider,
        VonageSMSProvider,
    )
    from .monitoring import (
        CustomMonitoringProvider,
        DatadogMonitoringProvider,
        GrafanaCloudMonitoringProvider,
        NewRelicMonitoringProvider,
        PrometheusMonitoringProvider,
    )
    from .payment import (
        AdyenPaymentProvider,
        CustomPaymentProvider,
        PayPalPaymentProvider,
        PaytmPaymentProvider,
        RazorpayPaymentProvider,
        StripePaymentProvider,
    )
    from .storage import (
        AzureBlobStorageProvider,
        GCSStorageProvider,
        LocalStorageProvider,
        MinIOStorageProvider,
        S3StorageProvider,
    )
    from .video import (
        AWSIVSVideoProvider,
        CloudflareStreamProvider,
        CustomVideoProvider,
        MuxVideoProvider,
    )

    # Auth providers
    registry.register(ProviderType.AUTH, "google", GoogleAuthProvider)
    registry.register(ProviderType.AUTH, "github", GitHubAuthProvider)
    registry.register(ProviderType.AUTH, "microsoft", MicrosoftAuthProvider)
    registry.register(ProviderType.AUTH, "oidc", OIDCAuthProvider)
    registry.register(ProviderType.AUTH, "saml", SAMLAuthProvider)
    registry.register(ProviderType.AUTH, "ldap", LDAPAuthProvider)
    registry.register(ProviderType.AUTH, "custom", CustomAuthProvider)

    # Email/SMS providers
    registry.register(ProviderType.EMAIL_SMS, "smtp", SMTPEmailProvider)
    registry.register(ProviderType.EMAIL_SMS, "sendgrid", SendGridEmailProvider)
    registry.register(ProviderType.EMAIL_SMS, "ses", SESEmailProvider)
    registry.register(ProviderType.EMAIL_SMS, "mailgun", MailgunEmailProvider)
    registry.register(ProviderType.EMAIL_SMS, "twilio", TwilioSMSProvider)
    registry.register(ProviderType.EMAIL_SMS, "plivo", PlivoSMSProvider)
    registry.register(ProviderType.EMAIL_SMS, "vonage", VonageSMSProvider)

    # Payment providers
    registry.register(ProviderType.PAYMENT, "stripe", StripePaymentProvider)
    registry.register(ProviderType.PAYMENT, "razorpay", RazorpayPaymentProvider)
    registry.register(ProviderType.PAYMENT, "paypal", PayPalPaymentProvider)
    registry.register(ProviderType.PAYMENT, "paytm", PaytmPaymentProvider)
    registry.register(ProviderType.PAYMENT, "adyen", AdyenPaymentProvider)
    registry.register(ProviderType.PAYMENT, "custom", CustomPaymentProvider)

    # Storage providers
    registry.register(ProviderType.STORAGE, "s3", S3StorageProvider)
    registry.register(ProviderType.STORAGE, "gcs", GCSStorageProvider)
    registry.register(ProviderType.STORAGE, "azure_blob", AzureBlobStorageProvider)
    registry.register(ProviderType.STORAGE, "minio", MinIOStorageProvider)
    registry.register(ProviderType.STORAGE, "local", LocalStorageProvider)

    # AI providers
    registry.register(ProviderType.AI, "openai", OpenAIProvider)
    registry.register(ProviderType.AI, "anthropic", AnthropicProvider)
    registry.register(ProviderType.AI, "local_llm", LocalLLMProvider)
    registry.register(ProviderType.AI, "self_evolving", SelfEvolvingAIProvider)
    registry.register(ProviderType.AI, "custom", CustomAIProvider)

    # Video providers
    registry.register(ProviderType.VIDEO, "mux", MuxVideoProvider)
    registry.register(ProviderType.VIDEO, "cloudflare_stream", CloudflareStreamProvider)
    registry.register(ProviderType.VIDEO, "aws_ivs", AWSIVSVideoProvider)
    registry.register(ProviderType.VIDEO, "custom", CustomVideoProvider)

    # Monitoring providers
    registry.register(ProviderType.MONITORING, "prometheus", PrometheusMonitoringProvider)
    registry.register(ProviderType.MONITORING, "datadog", DatadogMonitoringProvider)
    registry.register(ProviderType.MONITORING, "new_relic", NewRelicMonitoringProvider)
    registry.register(ProviderType.MONITORING, "grafana_cloud", GrafanaCloudMonitoringProvider)
    registry.register(ProviderType.MONITORING, "custom", CustomMonitoringProvider)
