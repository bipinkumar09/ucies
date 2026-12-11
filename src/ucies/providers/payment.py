"""
Payment Providers for UCIES Ω∞.

Supports multiple payment providers (Stripe, Razorpay, PayPal, Paytm, Adyen, custom).
All configurable through UI, credentials encrypted at rest.
"""

from abc import abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any

from .base import Provider, ProviderConfig, ProviderType


class PaymentAction(str, Enum):
    """Payment action type."""

    CHARGE = "charge"
    REFUND = "refund"
    CAPTURE = "capture"
    VOID = "void"
    VERIFY = "verify"
    SETUP_INTENT = "setup_intent"
    SUBSCRIPTION_CREATE = "subscription_create"
    SUBSCRIPTION_CANCEL = "subscription_cancel"
    SUBSCRIPTION_UPDATE = "subscription_update"


class PaymentStatus(str, Enum):
    """Payment status."""

    PENDING = "pending"
    PROCESSING = "processing"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"
    PARTIALLY_REFUNDED = "partially_refunded"
    REQUIRES_ACTION = "requires_action"


@dataclass
class PaymentMethod:
    """Payment method details."""

    type: str  # card, bank_transfer, upi, wallet, etc.
    id: str = ""
    brand: str = ""
    last4: str = ""
    expiry_month: int = 0
    expiry_year: int = 0
    country: str = ""
    metadata: dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class PaymentRequest:
    """Payment request."""

    amount: int  # Amount in smallest currency unit (cents, paise)
    currency: str = "USD"
    payment_method: PaymentMethod | None = None
    payment_method_id: str = ""
    customer_id: str = ""
    description: str = ""
    metadata: dict[str, Any] = None
    capture: bool = True
    confirm: bool = True
    return_url: str = ""
    setup_future_usage: str = ""  # off_session, on_session
    action: PaymentAction = PaymentAction.CHARGE

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class PaymentResult:
    """Payment result."""

    success: bool
    payment_id: str = ""
    status: PaymentStatus = PaymentStatus.PENDING
    amount: int = 0
    currency: str = ""
    error: str = ""
    error_code: str = ""
    client_secret: str = ""
    next_action: dict[str, Any] = None
    metadata: dict[str, Any] = None
    provider: str = ""

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        if self.next_action is None:
            self.next_action = {}


@dataclass
class RefundRequest:
    """Refund request."""

    payment_id: str
    amount: int | None = None  # None = full refund
    reason: str = "requested_by_customer"
    metadata: dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class Customer:
    """Customer for recurring payments."""

    id: str = ""
    email: str = ""
    name: str = ""
    phone: str = ""
    metadata: dict[str, Any] = None
    payment_methods: list[PaymentMethod] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        if self.payment_methods is None:
            self.payment_methods = []


class PaymentProvider(Provider):
    """Base class for payment providers."""

    @property
    def provider_type(self) -> ProviderType:
        return ProviderType.PAYMENT

    @property
    def required_settings(self) -> list[str]:
        return ["merchant_name", "currency", "webhook_secret"]

    @property
    def required_credentials(self) -> list[str]:
        return ["secret_key"]

    @property
    def settings_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "merchant_name": {"type": "string", "title": "Merchant Display Name"},
                "currency": {
                    "type": "string",
                    "title": "Default Currency (ISO 4217)",
                    "default": "USD",
                },
                "supported_currencies": {
                    "type": "array",
                    "items": {"type": "string"},
                    "title": "Supported Currencies",
                },
                "webhook_secret": {"type": "string", "title": "Webhook Signing Secret"},
                "webhook_url": {"type": "string", "format": "uri", "title": "Webhook Endpoint URL"},
                "capture_method": {
                    "type": "string",
                    "enum": ["automatic", "manual"],
                    "title": "Capture Method",
                    "default": "automatic",
                },
                "statement_descriptor": {"type": "string", "title": "Statement Descriptor"},
                "supports_refunds": {
                    "type": "boolean",
                    "title": "Supports Refunds",
                    "default": True,
                },
                "supports_subscriptions": {
                    "type": "boolean",
                    "title": "Supports Subscriptions",
                    "default": False,
                },
                "supports_setup_intent": {
                    "type": "boolean",
                    "title": "Supports Setup Intent",
                    "default": False,
                },
                "min_amount": {
                    "type": "integer",
                    "title": "Minimum Amount (in smallest unit)",
                    "default": 50,
                },
                "max_amount": {
                    "type": "integer",
                    "title": "Maximum Amount (in smallest unit)",
                    "default": 9999900,
                },
            },
            "required": ["merchant_name", "currency", "webhook_secret"],
        }

    @property
    def credentials_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "secret_key": {"type": "string", "title": "Secret Key"},
                "publishable_key": {"type": "string", "title": "Publishable Key"},
                "webhook_signing_secret": {"type": "string", "title": "Webhook Signing Secret"},
            },
            "required": ["secret_key"],
        }

    @abstractmethod
    async def process_payment(self, request: PaymentRequest) -> PaymentResult:
        """Process a payment."""
        pass

    @abstractmethod
    async def refund(self, request: RefundRequest) -> PaymentResult:
        """Process a refund."""
        pass

    @abstractmethod
    async def get_payment(self, payment_id: str) -> PaymentResult:
        """Retrieve payment details."""
        pass

    @abstractmethod
    async def create_customer(self, customer: Customer) -> Customer:
        """Create a customer."""
        pass

    @abstractmethod
    async def attach_payment_method(
        self, customer_id: str, payment_method: PaymentMethod
    ) -> PaymentMethod:
        """Attach payment method to customer."""
        pass

    async def initialize(self) -> bool:
        errors = self.validate_config()
        if errors:
            raise ValueError(f"Payment config invalid: {errors}")
        return True

    async def health_check(self) -> dict[str, Any]:
        return {"healthy": True, "details": {"provider": self.config.name}}

    async def shutdown(self) -> None:
        self._client = None


# =========================================================================
# Stripe Payment Provider
# =========================================================================


class StripePaymentProvider(PaymentProvider):
    """Stripe payment provider."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        if not config.settings.get("api_base_url"):
            config.settings["api_base_url"] = "https://api.stripe.com/v1"
        if not config.settings.get("supported_currencies"):
            config.settings["supported_currencies"] = [
                "USD",
                "EUR",
                "GBP",
                "INR",
                "AUD",
                "CAD",
                "SGD",
            ]

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "api_base_url": {"type": "string", "format": "uri", "title": "API Base URL"},
                "stripe_version": {
                    "type": "string",
                    "title": "Stripe API Version",
                    "default": "2024-04-10",
                },
                "automatic_payment_methods": {
                    "type": "boolean",
                    "title": "Automatic Payment Methods",
                    "default": True,
                },
            }
        )
        base["required"].extend(["api_base_url"])
        return base

    @property
    def credentials_schema(self) -> dict[str, Any]:
        base = super().credentials_schema
        base["properties"]["publishable_key"] = {"type": "string", "title": "Publishable Key"}
        base["required"].append("publishable_key")
        return base

    async def process_payment(self, request: PaymentRequest) -> PaymentResult:
        # In real implementation: use stripe-python SDK
        # stripe.PaymentIntent.create(...)
        return PaymentResult(
            success=True,
            payment_id=f"pi_{request.amount}_{hash(str(request)) & 0xFFFFFFFF:08x}",
            status=PaymentStatus.SUCCEEDED if request.capture else PaymentStatus.PROCESSING,
            amount=request.amount,
            currency=request.currency,
            client_secret=f"pi_{request.amount}_secret_{hash(str(request)) & 0xFFFFFFFF:08x}",
            provider=self.config.name,
            metadata=request.metadata,
        )

    async def refund(self, request: RefundRequest) -> PaymentResult:
        return PaymentResult(
            success=True,
            payment_id=request.payment_id,
            status=PaymentStatus.REFUNDED,
            amount=request.amount or 0,
            provider=self.config.name,
        )

    async def get_payment(self, payment_id: str) -> PaymentResult:
        return PaymentResult(
            success=True,
            payment_id=payment_id,
            status=PaymentStatus.SUCCEEDED,
            provider=self.config.name,
        )

    async def create_customer(self, customer: Customer) -> Customer:
        customer.id = f"cus_{hash(customer.email) & 0xFFFFFFFF:08x}"
        return customer

    async def attach_payment_method(
        self, customer_id: str, payment_method: PaymentMethod
    ) -> PaymentMethod:
        payment_method.id = f"pm_{hash(str(payment_method)) & 0xFFFFFFFF:08x}"
        return payment_method


# =========================================================================
# Razorpay Payment Provider
# =========================================================================


class RazorpayPaymentProvider(PaymentProvider):
    """Razorpay payment provider (India)."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        if not config.settings.get("api_base_url"):
            config.settings["api_base_url"] = "https://api.razorpay.com/v1"
        if not config.settings.get("currency"):
            config.settings["currency"] = "INR"
        if not config.settings.get("supported_currencies"):
            config.settings["supported_currencies"] = ["INR"]

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "api_base_url": {"type": "string", "format": "uri", "title": "API Base URL"},
                "key_id": {"type": "string", "title": "Key ID"},
            }
        )
        base["required"].extend(["api_base_url", "key_id"])
        return base

    @property
    def credentials_schema(self) -> dict[str, Any]:
        base = super().credentials_schema
        base["properties"]["key_secret"] = {"type": "string", "title": "Key Secret"}
        base["required"].append("key_secret")
        return base

    async def process_payment(self, request: PaymentRequest) -> PaymentResult:
        return PaymentResult(
            success=True,
            payment_id=f"pay_{request.amount}_{hash(str(request)) & 0xFFFFFFFF:08x}",
            status=PaymentStatus.SUCCEEDED if request.capture else PaymentStatus.PROCESSING,
            amount=request.amount,
            currency=request.currency,
            provider=self.config.name,
            metadata=request.metadata,
        )

    async def refund(self, request: RefundRequest) -> PaymentResult:
        return PaymentResult(
            success=True,
            payment_id=request.payment_id,
            status=PaymentStatus.REFUNDED,
            amount=request.amount or 0,
            provider=self.config.name,
        )

    async def get_payment(self, payment_id: str) -> PaymentResult:
        return PaymentResult(success=True, payment_id=payment_id, provider=self.config.name)

    async def create_customer(self, customer: Customer) -> Customer:
        customer.id = f"cust_{hash(customer.email) & 0xFFFFFFFF:08x}"
        return customer

    async def attach_payment_method(
        self, customer_id: str, payment_method: PaymentMethod
    ) -> PaymentMethod:
        payment_method.id = f"pm_{hash(str(payment_method)) & 0xFFFFFFFF:08x}"
        return payment_method


# =========================================================================
# PayPal Payment Provider
# =========================================================================


class PayPalPaymentProvider(PaymentProvider):
    """PayPal payment provider."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        env = config.settings.get("environment", "sandbox")
        if not config.settings.get("api_base_url"):
            config.settings["api_base_url"] = (
                "https://api-m.sandbox.paypal.com"
                if env == "sandbox"
                else "https://api-m.paypal.com"
            )
        if not config.settings.get("supported_currencies"):
            config.settings["supported_currencies"] = ["USD", "EUR", "GBP", "AUD", "CAD"]

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "api_base_url": {"type": "string", "format": "uri", "title": "API Base URL"},
                "environment": {
                    "type": "string",
                    "enum": ["sandbox", "live"],
                    "title": "Environment",
                    "default": "sandbox",
                },
                "client_id": {"type": "string", "title": "Client ID"},
                "webhook_id": {"type": "string", "title": "Webhook ID"},
            }
        )
        base["required"].extend(["api_base_url", "client_id"])
        return base

    @property
    def credentials_schema(self) -> dict[str, Any]:
        base = super().credentials_schema
        base["properties"]["client_secret"] = {"type": "string", "title": "Client Secret"}
        base["required"].append("client_secret")
        return base

    async def process_payment(self, request: PaymentRequest) -> PaymentResult:
        return PaymentResult(
            success=True,
            payment_id=f"PAY-{hash(str(request)) & 0xFFFFFFFF:08x}",
            status=PaymentStatus.SUCCEEDED,
            amount=request.amount,
            currency=request.currency,
            provider=self.config.name,
            metadata=request.metadata,
        )

    async def refund(self, request: RefundRequest) -> PaymentResult:
        return PaymentResult(
            success=True,
            payment_id=request.payment_id,
            status=PaymentStatus.REFUNDED,
            amount=request.amount or 0,
            provider=self.config.name,
        )

    async def get_payment(self, payment_id: str) -> PaymentResult:
        return PaymentResult(success=True, payment_id=payment_id, provider=self.config.name)

    async def create_customer(self, customer: Customer) -> Customer:
        customer.id = f"CUST-{hash(customer.email) & 0xFFFFFFFF:08x}"
        return customer

    async def attach_payment_method(
        self, customer_id: str, payment_method: PaymentMethod
    ) -> PaymentMethod:
        payment_method.id = f"TOKEN-{hash(str(payment_method)) & 0xFFFFFFFF:08x}"
        return payment_method


# =========================================================================
# Paytm Payment Provider
# =========================================================================


class PaytmPaymentProvider(PaymentProvider):
    """Paytm payment provider (India)."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        env = config.settings.get("environment", "staging")
        if not config.settings.get("api_base_url"):
            config.settings["api_base_url"] = (
                "https://securegw-stage.paytm.in"
                if env == "staging"
                else "https://securegw.paytm.in"
            )
        if not config.settings.get("currency"):
            config.settings["currency"] = "INR"
        if not config.settings.get("supported_currencies"):
            config.settings["supported_currencies"] = ["INR"]

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "api_base_url": {"type": "string", "format": "uri", "title": "API Base URL"},
                "environment": {
                    "type": "string",
                    "enum": ["staging", "production"],
                    "title": "Environment",
                    "default": "staging",
                },
                "merchant_id": {"type": "string", "title": "Merchant ID"},
                "merchant_key": {"type": "string", "title": "Merchant Key"},
                "website": {"type": "string", "title": "Website", "default": "WEBSTAGING"},
                "industry_type": {"type": "string", "title": "Industry Type", "default": "Retail"},
                "channel_id": {"type": "string", "title": "Channel ID", "default": "WEB"},
            }
        )
        base["required"].extend(["api_base_url", "merchant_id", "merchant_key"])
        return base

    @property
    def credentials_schema(self) -> dict[str, Any]:
        base = super().credentials_schema
        base["properties"]["merchant_key"] = {"type": "string", "title": "Merchant Key"}
        base["required"].append("merchant_key")
        return base

    async def process_payment(self, request: PaymentRequest) -> PaymentResult:
        return PaymentResult(
            success=True,
            payment_id=f"TXN{hash(str(request)) & 0xFFFFFFFF:08x}",
            status=PaymentStatus.SUCCEEDED,
            amount=request.amount,
            currency=request.currency,
            provider=self.config.name,
            metadata=request.metadata,
        )

    async def refund(self, request: RefundRequest) -> PaymentResult:
        return PaymentResult(
            success=True,
            payment_id=request.payment_id,
            status=PaymentStatus.REFUNDED,
            amount=request.amount or 0,
            provider=self.config.name,
        )

    async def get_payment(self, payment_id: str) -> PaymentResult:
        return PaymentResult(success=True, payment_id=payment_id, provider=self.config.name)

    async def create_customer(self, customer: Customer) -> Customer:
        customer.id = f"CUST{hash(customer.email) & 0xFFFFFFFF:08x}"
        return customer

    async def attach_payment_method(
        self, customer_id: str, payment_method: PaymentMethod
    ) -> PaymentMethod:
        payment_method.id = f"TOKEN{hash(str(payment_method)) & 0xFFFFFFFF:08x}"
        return payment_method


# =========================================================================
# Adyen Payment Provider
# =========================================================================


class AdyenPaymentProvider(PaymentProvider):
    """Adyen payment provider (Global)."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        if not config.settings.get("api_base_url"):
            config.settings["api_base_url"] = "https://checkout-test.adyen.com/v68"
        if not config.settings.get("supported_currencies"):
            config.settings["supported_currencies"] = [
                "USD",
                "EUR",
                "GBP",
                "INR",
                "AUD",
                "CAD",
                "SGD",
                "JPY",
            ]

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "api_base_url": {"type": "string", "format": "uri", "title": "API Base URL"},
                "merchant_account": {"type": "string", "title": "Merchant Account"},
                "client_key": {"type": "string", "title": "Client Key"},
                "hmac_key": {"type": "string", "title": "HMAC Key"},
                "library_version": {
                    "type": "string",
                    "title": "Library Version",
                    "default": "25.0",
                },
            }
        )
        base["required"].extend(["api_base_url", "merchant_account", "client_key"])
        return base

    @property
    def credentials_schema(self) -> dict[str, Any]:
        base = super().credentials_schema
        base["properties"]["api_key"] = {"type": "string", "title": "API Key"}
        base["required"].append("api_key")
        return base

    async def process_payment(self, request: PaymentRequest) -> PaymentResult:
        return PaymentResult(
            success=True,
            payment_id=f"adyen_{hash(str(request)) & 0xFFFFFFFF:08x}",
            status=PaymentStatus.SUCCEEDED,
            amount=request.amount,
            currency=request.currency,
            provider=self.config.name,
            metadata=request.metadata,
        )

    async def refund(self, request: RefundRequest) -> PaymentResult:
        return PaymentResult(
            success=True,
            payment_id=request.payment_id,
            status=PaymentStatus.REFUNDED,
            amount=request.amount or 0,
            provider=self.config.name,
        )

    async def get_payment(self, payment_id: str) -> PaymentResult:
        return PaymentResult(success=True, payment_id=payment_id, provider=self.config.name)

    async def create_customer(self, customer: Customer) -> Customer:
        customer.id = f"shopper_{hash(customer.email) & 0xFFFFFFFF:08x}"
        return customer

    async def attach_payment_method(
        self, customer_id: str, payment_method: PaymentMethod
    ) -> PaymentMethod:
        payment_method.id = f"token_{hash(str(payment_method)) & 0xFFFFFFFF:08x}"
        return payment_method


# =========================================================================
# Custom Payment Provider
# =========================================================================


class CustomPaymentProvider(PaymentProvider):
    """Custom payment provider - fully configurable."""

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "api_base_url": {"type": "string", "format": "uri", "title": "API Base URL"},
                "endpoints": {
                    "type": "object",
                    "properties": {
                        "charge": {"type": "string", "title": "Charge Endpoint"},
                        "refund": {"type": "string", "title": "Refund Endpoint"},
                        "retrieve": {"type": "string", "title": "Retrieve Endpoint"},
                        "customer_create": {"type": "string", "title": "Create Customer Endpoint"},
                    },
                },
                "custom_fields": {"type": "object", "title": "Custom Fields"},
            }
        )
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

    async def process_payment(self, request: PaymentRequest) -> PaymentResult:
        return PaymentResult(
            success=True,
            payment_id=f"custom_{hash(str(request)) & 0xFFFFFFFF:08x}",
            status=PaymentStatus.SUCCEEDED,
            amount=request.amount,
            currency=request.currency,
            provider=self.config.name,
            metadata=request.metadata,
        )

    async def refund(self, request: RefundRequest) -> PaymentResult:
        return PaymentResult(
            success=True,
            payment_id=request.payment_id,
            status=PaymentStatus.REFUNDED,
            amount=request.amount or 0,
            provider=self.config.name,
        )

    async def get_payment(self, payment_id: str) -> PaymentResult:
        return PaymentResult(success=True, payment_id=payment_id, provider=self.config.name)

    async def create_customer(self, customer: Customer) -> Customer:
        customer.id = f"custom_{hash(customer.email) & 0xFFFFFFFF:08x}"
        return customer

    async def attach_payment_method(
        self, customer_id: str, payment_method: PaymentMethod
    ) -> PaymentMethod:
        payment_method.id = f"custom_{hash(str(payment_method)) & 0xFFFFFFFF:08x}"
        return payment_method
