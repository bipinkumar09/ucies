"""
Provider Abstraction Layer for UCIES Ω∞.

All external integrations (Auth, Email/SMS, Payment, Storage, AI, Video, Monitoring)
are abstracted behind provider interfaces. Providers are configured through UI,
stored encrypted, and hot-swappable without code changes.
"""

from .ai import (
    AIProvider,
    ChatRequest,
    ChatResponse,
    EmbeddingRequest,
    EmbeddingResponse,
    ModelInfo,
    ModelType,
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
    EmailSmsProvider,
    Message,
    SendResult,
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
    Customer,
    PaymentMethod,
    PaymentProvider,
    PaymentRequest,
    PaymentResult,
    RefundRequest,
)
from .storage import (
    BucketConfig,
    DownloadResult,
    ListResult,
    PresignedUrlResult,
    StorageClass,
    StorageObject,
    StorageProvider,
    UploadResult,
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

# __all__ sorted per RUF022; groups (AI / Auth / Base / Email-SMS /
# Monitoring / Payment / Storage / Video) are documented by the import
# blocks above.
__all__ = [
    "AIProvider",
    "Alert",
    "AlertRule",
    "AuthConfig",
    "AuthProvider",
    "BucketConfig",
    "ChatRequest",
    "ChatResponse",
    "Customer",
    "Dashboard",
    "DownloadResult",
    "EmailSmsProvider",
    "EmbeddingRequest",
    "EmbeddingResponse",
    "ListResult",
    "LiveStream",
    "Message",
    "Metric",
    "ModelInfo",
    "ModelType",
    "MonitoringProvider",
    "NotificationChannel",
    "PaymentMethod",
    "PaymentProvider",
    "PaymentRequest",
    "PaymentResult",
    "PlaybackPolicy",
    "PresignedUrlResult",
    "Provider",
    "ProviderConfig",
    "ProviderRegistry",
    "ProviderStatus",
    "ProviderType",
    "RefundRequest",
    "SendResult",
    "StorageClass",
    "StorageObject",
    "StorageProvider",
    "UploadResult",
    "VideoAsset",
    "VideoProvider",
    "VideoUploadRequest",
    "get_provider_registry",
]
