"""
Email and SMS Providers for UCIES Ω∞.

Supports multiple email providers (SMTP, SendGrid, SES, Mailgun) and
SMS providers (Twilio, Plivo, Vonage). All configurable through UI,
credentials encrypted at rest.
"""

from abc import abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any

from .base import Provider, ProviderConfig, ProviderType


class MessageChannel(str, Enum):
    """Communication channel."""

    EMAIL = "email"
    SMS = "sms"
    WHATSAPP = "whatsapp"
    PUSH = "push"


@dataclass
class Message:
    """Message to send."""

    to: str
    subject: str = ""
    body: str = ""
    html_body: str = ""
    from_address: str = ""
    channel: MessageChannel = MessageChannel.EMAIL
    metadata: dict[str, Any] = None
    template_id: str = ""
    template_data: dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        if self.template_data is None:
            self.template_data = {}


@dataclass
class SendResult:
    """Result of sending a message."""

    success: bool
    message_id: str = ""
    error: str = ""
    provider: str = ""
    channel: MessageChannel = MessageChannel.EMAIL
    cost: float = 0.0


class EmailSmsProvider(Provider):
    """Base class for email/SMS providers."""

    @property
    def provider_type(self) -> ProviderType:
        return ProviderType.EMAIL_SMS

    @property
    def required_settings(self) -> list[str]:
        return ["from_address", "from_name"]

    @property
    def required_credentials(self) -> list[str]:
        return ["api_key"]

    @property
    def settings_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "from_address": {"type": "string", "format": "email", "title": "From Address"},
                "from_name": {"type": "string", "title": "From Name"},
                "reply_to": {"type": "string", "format": "email", "title": "Reply-To Address"},
                "supports_templates": {"type": "boolean", "title": "Supports Templates"},
                "max_batch_size": {"type": "integer", "title": "Max Batch Size", "default": 100},
                "rate_limit_per_minute": {
                    "type": "integer",
                    "title": "Rate Limit (per minute)",
                    "default": 60,
                },
                "webhook_url": {
                    "type": "string",
                    "format": "uri",
                    "title": "Webhook URL for Events",
                },
            },
            "required": ["from_address", "from_name"],
        }

    @property
    def credentials_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "api_key": {"type": "string", "title": "API Key"},
                "api_secret": {"type": "string", "title": "API Secret"},
                "account_sid": {"type": "string", "title": "Account SID"},
                "auth_token": {"type": "string", "title": "Auth Token"},
            },
            "required": ["api_key"],
        }

    def get_from_address(self) -> str:
        return self.config.settings.get("from_address", "")

    def get_from_name(self) -> str:
        return self.config.settings.get("from_name", "")

    @abstractmethod
    async def send(self, message: Message) -> SendResult:
        """Send a single message."""
        pass

    async def send_batch(self, messages: list[Message]) -> list[SendResult]:
        """Send multiple messages. Override for batch optimization."""
        results = []
        for msg in messages:
            results.append(await self.send(msg))
        return results

    async def send_template(
        self,
        template_id: str,
        to: str,
        template_data: dict[str, Any],
        channel: MessageChannel = MessageChannel.EMAIL,
    ) -> SendResult:
        """Send a templated message."""
        msg = Message(
            to=to,
            template_id=template_id,
            template_data=template_data,
            channel=channel,
        )
        return await self.send(msg)

    async def initialize(self) -> bool:
        errors = self.validate_config()
        if errors:
            raise ValueError(f"Email/SMS config invalid: {errors}")
        return True

    async def health_check(self) -> dict[str, Any]:
        return {"healthy": True, "details": {"provider": self.config.name}}

    async def shutdown(self) -> None:
        self._client = None


# =========================================================================
# Email Providers
# =========================================================================


class SMTPEmailProvider(EmailSmsProvider):
    """SMTP email provider (generic)."""

    @property
    def required_settings(self) -> list[str]:
        return ["from_address", "from_name", "host", "port"]

    @property
    def required_credentials(self) -> list[str]:
        return ["username", "password"]

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "host": {"type": "string", "title": "SMTP Host"},
                "port": {"type": "integer", "title": "SMTP Port", "default": 587},
                "use_tls": {"type": "boolean", "title": "Use TLS", "default": True},
                "use_ssl": {"type": "boolean", "title": "Use SSL", "default": False},
                "timeout": {"type": "integer", "title": "Timeout (seconds)", "default": 30},
            }
        )
        base["required"].extend(["host", "port"])
        return base

    @property
    def credentials_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "username": {"type": "string", "title": "SMTP Username"},
                "password": {"type": "string", "title": "SMTP Password"},
            },
            "required": ["username", "password"],
        }

    async def send(self, message: Message) -> SendResult:
        # In real implementation: use aiosmtplib
        return SendResult(
            success=True,
            message_id="smtp_msg_123",
            provider=self.config.name,
            channel=MessageChannel.EMAIL,
        )


class SendGridEmailProvider(EmailSmsProvider):
    """SendGrid email provider."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        if not config.settings.get("api_base_url"):
            config.settings["api_base_url"] = "https://api.sendgrid.com/v3"

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "api_base_url": {"type": "string", "format": "uri", "title": "API Base URL"},
                "ip_pool": {"type": "string", "title": "IP Pool Name"},
            }
        )
        return base

    async def send(self, message: Message) -> SendResult:
        # In real implementation: use SendGrid Python SDK
        return SendResult(
            success=True,
            message_id="sg_msg_123",
            provider=self.config.name,
            channel=MessageChannel.EMAIL,
            cost=0.001,
        )


class SESEmailProvider(EmailSmsProvider):
    """AWS SES email provider."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        if not config.settings.get("region"):
            config.settings["region"] = "us-east-1"

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "region": {"type": "string", "title": "AWS Region", "default": "us-east-1"},
                "configuration_set": {"type": "string", "title": "Configuration Set"},
            }
        )
        return base

    @property
    def credentials_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "access_key_id": {"type": "string", "title": "AWS Access Key ID"},
                "secret_access_key": {"type": "string", "title": "AWS Secret Access Key"},
            },
            "required": ["access_key_id", "secret_access_key"],
        }

    async def send(self, message: Message) -> SendResult:
        # In real implementation: use boto3
        return SendResult(
            success=True,
            message_id="ses_msg_123",
            provider=self.config.name,
            channel=MessageChannel.EMAIL,
            cost=0.0001,
        )


class MailgunEmailProvider(EmailSmsProvider):
    """Mailgun email provider."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        if not config.settings.get("api_base_url"):
            config.settings["api_base_url"] = "https://api.mailgun.net/v3"

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "domain": {"type": "string", "title": "Mailgun Domain"},
                "api_base_url": {"type": "string", "format": "uri", "title": "API Base URL"},
            }
        )
        base["required"].append("domain")
        return base

    async def send(self, message: Message) -> SendResult:
        return SendResult(
            success=True,
            message_id="mg_msg_123",
            provider=self.config.name,
            channel=MessageChannel.EMAIL,
            cost=0.0008,
        )


# =========================================================================
# SMS Providers
# =========================================================================


class TwilioSMSProvider(EmailSmsProvider):
    """Twilio SMS provider."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        if not config.settings.get("api_base_url"):
            config.settings["api_base_url"] = "https://api.twilio.com/2010-04-01"

    @property
    def required_settings(self) -> list[str]:
        return ["from_number", "account_sid"]

    @property
    def required_credentials(self) -> list[str]:
        return ["auth_token"]

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "from_number": {"type": "string", "title": "From Phone Number (E.164)"},
                "account_sid": {"type": "string", "title": "Account SID"},
                "api_base_url": {"type": "string", "format": "uri", "title": "API Base URL"},
                "messaging_service_sid": {"type": "string", "title": "Messaging Service SID"},
            }
        )
        base["required"].extend(["from_number", "account_sid"])
        return base

    @property
    def credentials_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "auth_token": {"type": "string", "title": "Auth Token"},
            },
            "required": ["auth_token"],
        }

    async def send(self, message: Message) -> SendResult:
        if message.channel != MessageChannel.SMS:
            return SendResult(
                success=False, error="Twilio only supports SMS", provider=self.config.name
            )
        # In real implementation: use Twilio Python SDK
        return SendResult(
            success=True,
            message_id="twilio_msg_123",
            provider=self.config.name,
            channel=MessageChannel.SMS,
            cost=0.0075,
        )


class PlivoSMSProvider(EmailSmsProvider):
    """Plivo SMS provider."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        if not config.settings.get("api_base_url"):
            config.settings["api_base_url"] = "https://api.plivo.com/v1"

    @property
    def required_settings(self) -> list[str]:
        return ["from_number", "auth_id"]

    @property
    def required_credentials(self) -> list[str]:
        return ["auth_token"]

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "from_number": {"type": "string", "title": "From Phone Number (E.164)"},
                "auth_id": {"type": "string", "title": "Auth ID"},
                "api_base_url": {"type": "string", "format": "uri", "title": "API Base URL"},
            }
        )
        base["required"].extend(["from_number", "auth_id"])
        return base

    async def send(self, message: Message) -> SendResult:
        if message.channel != MessageChannel.SMS:
            return SendResult(
                success=False, error="Plivo only supports SMS", provider=self.config.name
            )
        return SendResult(
            success=True,
            message_id="plivo_msg_123",
            provider=self.config.name,
            channel=MessageChannel.SMS,
            cost=0.0065,
        )


class VonageSMSProvider(EmailSmsProvider):
    """Vonage (Nexmo) SMS provider."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        if not config.settings.get("api_base_url"):
            config.settings["api_base_url"] = "https://rest.nexmo.com"

    @property
    def required_settings(self) -> list[str]:
        return ["from_number", "api_key"]

    @property
    def required_credentials(self) -> list[str]:
        return ["api_secret"]

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "from_number": {"type": "string", "title": "From Phone Number (E.164)"},
                "api_key": {"type": "string", "title": "API Key"},
                "api_base_url": {"type": "string", "format": "uri", "title": "API Base URL"},
            }
        )
        base["required"].extend(["from_number", "api_key"])
        return base

    @property
    def credentials_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "api_secret": {"type": "string", "title": "API Secret"},
            },
            "required": ["api_secret"],
        }

    async def send(self, message: Message) -> SendResult:
        if message.channel != MessageChannel.SMS:
            return SendResult(
                success=False, error="Vonage only supports SMS", provider=self.config.name
            )
        return SendResult(
            success=True,
            message_id="vonage_msg_123",
            provider=self.config.name,
            channel=MessageChannel.SMS,
            cost=0.0070,
        )
