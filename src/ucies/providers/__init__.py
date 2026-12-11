"""
Provider Abstraction Layer for UCIES Ω∞.

All external integrations (Auth, Email/SMS, Payment, Storage, AI, Video, Monitoring)
are abstracted behind provider interfaces. Providers are configured through UI,
stored encrypted, and hot-swappable without code changes.
"""

from .ai import (
    AIConfig,
    AIProvider,
    ChatRequest,
    CompletionRequest,
    EmbeddingRequest,
)
from .auth import (
    AuthConfig,
    AuthProvider,
)
from .base import (
    Provider,
    ProviderConfig,
    ProviderRegistry,
    ProviderStatus,
    ProviderType,
    get_provider_registry,
)
from .email_sms import (
    EmailConfig,
    EmailSmsProvider,
    SMSConfig,
)
from .monitoring import (
    Alert,
    AlertRule,
    Dashboard,
    Metric,
    MonitoringProvider,
    NotificationChannel,
)
from .payment import (
    ChargeRequest,
    PaymentConfig,
    PaymentProvider,
    PayoutRequest,
    RefundRequest,
    WebhookEvent,
)
from .storage import (
    DownloadRequest,
    SignedUrlRequest,
    StorageConfig,
    StorageProvider,
    UploadRequest,
)
from .video import (
    LiveStream,
    PlaybackPolicy,
    VideoAsset,
    VideoProvider,
)
from .video import (
    UploadRequest as VideoUploadRequest,
)

__all__ = [
    "AIConfig",
    # AI
    "AIProvider",
    "Alert",
    "AlertRule",
    "AuthConfig",
    # Auth
    "AuthProvider",
    "ChargeRequest",
    "ChatRequest",
    "CompletionRequest",
    "Dashboard",
    "DownloadRequest",
    "EmailConfig",
    # Email/SMS
    "EmailSmsProvider",
    "EmbeddingRequest",
    "LiveStream",
    "Metric",
    # Monitoring
    "MonitoringProvider",
    "NotificationChannel",
    "PaymentConfig",
    # Payment
    "PaymentProvider",
    "PayoutRequest",
    "PlaybackPolicy",
    # Base
    "Provider",
    "ProviderConfig",
    "ProviderRegistry",
    "ProviderStatus",
    "ProviderType",
    "RefundRequest",
    "SMSConfig",
    "SignedUrlRequest",
    "StorageConfig",
    # Storage
    "StorageProvider",
    "UploadRequest",
    "VideoAsset",
    # Video
    "VideoProvider",
    "VideoUploadRequest",
    "WebhookEvent",
    "get_provider_registry",
]
