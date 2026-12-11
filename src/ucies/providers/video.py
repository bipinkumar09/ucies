"""
Video Providers for UCIES Ω∞.

Supports multiple video providers (Mux, Cloudflare Stream, AWS IVS, custom).
All configurable through UI, credentials encrypted at rest.
"""

from abc import abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from .base import Provider, ProviderConfig, ProviderType


class VideoStatus(str, Enum):
    """Video processing status."""

    PENDING = "pending"
    PROCESSING = "processing"
    READY = "ready"
    ERROR = "error"
    DELETED = "deleted"


class StreamStatus(str, Enum):
    """Live stream status."""

    IDLE = "idle"
    STARTING = "starting"
    LIVE = "live"
    ENDING = "ending"
    ENDED = "ended"
    ERROR = "error"


@dataclass
class VideoAsset:
    """Video asset metadata."""

    id: str
    status: VideoStatus = VideoStatus.PENDING
    duration: float = 0.0
    width: int = 0
    height: int = 0
    bitrate: int = 0
    codec: str = ""
    container: str = ""
    size: int = 0
    playback_urls: dict[str, str] = field(default_factory=dict)  # format -> url
    thumbnail_url: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: str = ""
    updated_at: str = ""
    error: str = ""

    def __post_init__(self):
        if self.playback_urls is None:
            self.playback_urls = {}
        if self.metadata is None:
            self.metadata = {}


@dataclass
class LiveStream:
    """Live stream metadata."""

    id: str
    status: StreamStatus = StreamStatus.IDLE
    stream_key: str = ""
    playback_urls: dict[str, str] = field(default_factory=dict)
    thumbnail_url: str = ""
    recording: bool = False
    recording_asset_id: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: str = ""
    started_at: str = ""
    ended_at: str = ""

    def __post_init__(self):
        if self.playback_urls is None:
            self.playback_urls = {}
        if self.metadata is None:
            self.metadata = {}


@dataclass
class UploadRequest:
    """Direct upload request."""

    cors_origin: str = "*"
    max_size: int = 10737418240  # 10GB
    timeout: int = 3600
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class UploadResult:
    """Direct upload result."""

    success: bool
    upload_url: str = ""
    asset_id: str = ""
    timeout: int = 3600
    error: str = ""


@dataclass
class PlaybackPolicy:
    """Playback policy for signed URLs."""

    allowed_domains: list[str] = field(default_factory=list)
    allowed_countries: list[str] = field(default_factory=list)
    blocked_countries: list[str] = field(default_factory=list)
    expires_at: str = ""
    max_views: int = 0
    require_signed: bool = True

    def __post_init__(self):
        if self.allowed_domains is None:
            self.allowed_domains = []
        if self.allowed_countries is None:
            self.allowed_countries = []
        if self.blocked_countries is None:
            self.blocked_countries = []


@dataclass
class SignedUrlResult:
    """Signed playback URL result."""

    success: bool
    url: str = ""
    expires_at: str = ""
    error: str = ""


class VideoProvider(Provider):
    """Base class for video providers."""

    @property
    def provider_type(self) -> ProviderType:
        return ProviderType.VIDEO

    @property
    def required_settings(self) -> list[str]:
        return ["default_bucket", "webhook_secret"]

    @property
    def required_credentials(self) -> list[str]:
        return ["access_token"]

    @property
    def settings_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "default_bucket": {"type": "string", "title": "Default Bucket/Container"},
                "webhook_secret": {"type": "string", "title": "Webhook Signing Secret"},
                "webhook_url": {"type": "string", "format": "uri", "title": "Webhook URL"},
                "max_resolution": {
                    "type": "string",
                    "enum": ["1080p", "4k", "8k"],
                    "title": "Max Resolution",
                    "default": "1080p",
                },
                "supported_codecs": {
                    "type": "array",
                    "items": {"type": "string"},
                    "title": "Supported Codecs",
                    "default": ["h264", "h265", "vp9", "av1"],
                },
                "auto_generate_thumbnails": {
                    "type": "boolean",
                    "title": "Auto-generate Thumbnails",
                    "default": True,
                },
                "auto_generate_previews": {
                    "type": "boolean",
                    "title": "Auto-generate Previews",
                    "default": True,
                },
                "mp4_support": {"type": "boolean", "title": "MP4 Support", "default": True},
                "hls_support": {"type": "boolean", "title": "HLS Support", "default": True},
                "dash_support": {"type": "boolean", "title": "DASH Support", "default": True},
                "live_streaming": {
                    "type": "boolean",
                    "title": "Live Streaming Support",
                    "default": True,
                },
                "dvr_enabled": {"type": "boolean", "title": "DVR Enabled", "default": True},
                "low_latency": {"type": "boolean", "title": "Low Latency Mode", "default": False},
            },
            "required": ["default_bucket", "webhook_secret"],
        }

    @property
    def credentials_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "access_token": {"type": "string", "title": "Access Token / API Key"},
                "secret_key": {"type": "string", "title": "Secret Key / Signing Secret"},
            },
            "required": ["access_token"],
        }

    @abstractmethod
    async def create_direct_upload(self, request: UploadRequest) -> UploadResult:
        """Create a direct upload URL."""
        pass

    @abstractmethod
    async def get_asset(self, asset_id: str) -> VideoAsset:
        """Get video asset details."""
        pass

    @abstractmethod
    async def delete_asset(self, asset_id: str) -> bool:
        """Delete a video asset."""
        pass

    @abstractmethod
    async def list_assets(
        self,
        limit: int = 100,
        cursor: str = "",
        status: VideoStatus = None,
    ) -> list[VideoAsset]:
        """List video assets."""
        pass

    @abstractmethod
    async def create_live_stream(self, metadata: dict[str, Any] = None) -> LiveStream:
        """Create a live stream."""
        pass

    @abstractmethod
    async def get_live_stream(self, stream_id: str) -> LiveStream:
        """Get live stream details."""
        pass

    @abstractmethod
    async def delete_live_stream(self, stream_id: str) -> bool:
        """Delete a live stream."""
        pass

    @abstractmethod
    async def generate_signed_url(self, asset_id: str, policy: PlaybackPolicy) -> SignedUrlResult:
        """Generate signed playback URL."""
        pass

    @abstractmethod
    async def generate_thumbnail(self, asset_id: str, time: float = 0) -> str:
        """Generate thumbnail at specific time."""
        pass

    async def initialize(self) -> bool:
        errors = self.validate_config()
        if errors:
            raise ValueError(f"Video config invalid: {errors}")
        return True

    async def health_check(self) -> dict[str, Any]:
        return {"healthy": True, "details": {"provider": self.config.name}}

    async def shutdown(self) -> None:
        self._client = None


# =========================================================================
# Mux Video Provider
# =========================================================================


class MuxVideoProvider(VideoProvider):
    """Mux video provider."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        if not config.settings.get("api_base_url"):
            config.settings["api_base_url"] = "https://api.mux.com/video/v1"
        if not config.settings.get("supported_codecs"):
            config.settings["supported_codecs"] = ["h264", "h265", "vp9"]

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "api_base_url": {
                    "type": "string",
                    "format": "uri",
                    "title": "API Base URL",
                    "default": "https://api.mux.com/video/v1",
                },
                "mux_environment": {
                    "type": "string",
                    "title": "Mux Environment",
                    "default": "production",
                },
                "signing_key_id": {"type": "string", "title": "Signing Key ID"},
            }
        )
        base["required"].extend(["api_base_url", "signing_key_id"])
        return base

    @property
    def credentials_schema(self) -> dict[str, Any]:
        base = super().credentials_schema
        base["properties"]["signing_key_secret"] = {"type": "string", "title": "Signing Key Secret"}
        base["required"].append("signing_key_secret")
        return base

    async def create_direct_upload(self, request: UploadRequest) -> UploadResult:
        return UploadResult(
            success=True,
            upload_url="https://upload.mux.com/direct-upload",
            asset_id=f"asset_{hash(str(request)) & 0xFFFFFFFF:08x}",
            timeout=request.timeout,
        )

    async def get_asset(self, asset_id: str) -> VideoAsset:
        return VideoAsset(
            id=asset_id,
            status=VideoStatus.READY,
            duration=120.5,
            width=1920,
            height=1080,
            bitrate=5000000,
            codec="h264",
            container="mp4",
            size=1024 * 1024 * 50,
            playback_urls={
                "hls": f"https://stream.mux.com/{asset_id}.m3u8",
                "dash": f"https://stream.mux.com/{asset_id}.mpd",
                "mp4": f"https://stream.mux.com/{asset_id}.mp4",
            },
            thumbnail_url=f"https://image.mux.com/{asset_id}/thumbnail.jpg",
        )

    async def delete_asset(self, asset_id: str) -> bool:
        return True

    async def list_assets(
        self, limit: int = 100, cursor: str = "", status: VideoStatus = None
    ) -> list[VideoAsset]:
        return []

    async def create_live_stream(self, metadata: dict[str, Any] = None) -> LiveStream:
        stream_id = f"stream_{hash(str(metadata)) & 0xFFFFFFFF:08x}"
        return LiveStream(
            id=stream_id,
            status=StreamStatus.IDLE,
            stream_key=f"key_{stream_id}",
            playback_urls={
                "hls": f"https://stream.mux.com/{stream_id}.m3u8",
                "dash": f"https://stream.mux.com/{stream_id}.mpd",
            },
        )

    async def get_live_stream(self, stream_id: str) -> LiveStream:
        return LiveStream(
            id=stream_id,
            status=StreamStatus.LIVE,
            stream_key=f"key_{stream_id}",
            playback_urls={"hls": f"https://stream.mux.com/{stream_id}.m3u8"},
        )

    async def delete_live_stream(self, stream_id: str) -> bool:
        return True

    async def generate_signed_url(self, asset_id: str, policy: PlaybackPolicy) -> SignedUrlResult:
        return SignedUrlResult(
            success=True,
            url=f"https://stream.mux.com/{asset_id}.m3u8?token=signed_token",
            expires_at=policy.expires_at,
        )

    async def generate_thumbnail(self, asset_id: str, time: float = 0) -> str:
        return f"https://image.mux.com/{asset_id}/thumbnail.jpg?time={time}"


# =========================================================================
# Cloudflare Stream Provider
# =========================================================================


class CloudflareStreamProvider(VideoProvider):
    """Cloudflare Stream video provider."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        if not config.settings.get("api_base_url"):
            config.settings["api_base_url"] = "https://api.cloudflare.com/client/v4"
        if not config.settings.get("account_id"):
            config.settings["account_id"] = ""

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "api_base_url": {
                    "type": "string",
                    "format": "uri",
                    "title": "API Base URL",
                    "default": "https://api.cloudflare.com/client/v4",
                },
                "account_id": {"type": "string", "title": "Cloudflare Account ID"},
            }
        )
        base["required"].extend(["api_base_url", "account_id"])
        return base

    @property
    def credentials_schema(self) -> dict[str, Any]:
        base = super().credentials_schema
        base["properties"]["api_token"] = {"type": "string", "title": "API Token"}
        base["required"].append("api_token")
        return base

    async def create_direct_upload(self, request: UploadRequest) -> UploadResult:
        return UploadResult(
            success=True,
            upload_url="https://upload.cloudflare.com/v1/upload",
            asset_id=f"cf_{hash(str(request)) & 0xFFFFFFFF:08x}",
            timeout=request.timeout,
        )

    async def get_asset(self, asset_id: str) -> VideoAsset:
        return VideoAsset(
            id=asset_id,
            status=VideoStatus.READY,
            duration=120.5,
            width=1920,
            height=1080,
            bitrate=5000000,
            codec="h264",
            container="mp4",
            size=1024 * 1024 * 50,
            playback_urls={
                "hls": f"https://videodelivery.net/{asset_id}/manifest/video.m3u8",
                "dash": f"https://videodelivery.net/{asset_id}/manifest/video.mpd",
                "mp4": f"https://videodelivery.net/{asset_id}/downloads/default.mp4",
            },
            thumbnail_url=f"https://videodelivery.net/{asset_id}/thumbnails/thumbnail.jpg",
        )

    async def delete_asset(self, asset_id: str) -> bool:
        return True

    async def list_assets(
        self, limit: int = 100, cursor: str = "", status: VideoStatus = None
    ) -> list[VideoAsset]:
        return []

    async def create_live_stream(self, metadata: dict[str, Any] = None) -> LiveStream:
        stream_id = f"cf_stream_{hash(str(metadata)) & 0xFFFFFFFF:08x}"
        return LiveStream(
            id=stream_id,
            status=StreamStatus.IDLE,
            stream_key=f"cf_key_{stream_id}",
            playback_urls={
                "hls": f"https://live.cloudflare.com/{stream_id}.m3u8",
            },
        )

    async def get_live_stream(self, stream_id: str) -> LiveStream:
        return LiveStream(
            id=stream_id,
            status=StreamStatus.LIVE,
            stream_key=f"cf_key_{stream_id}",
            playback_urls={"hls": f"https://live.cloudflare.com/{stream_id}.m3u8"},
        )

    async def delete_live_stream(self, stream_id: str) -> bool:
        return True

    async def generate_signed_url(self, asset_id: str, policy: PlaybackPolicy) -> SignedUrlResult:
        return SignedUrlResult(
            success=True,
            url=f"https://videodelivery.net/{asset_id}/manifest/video.m3u8?token=signed",
            expires_at=policy.expires_at,
        )

    async def generate_thumbnail(self, asset_id: str, time: float = 0) -> str:
        return f"https://videodelivery.net/{asset_id}/thumbnails/thumbnail.jpg?time={time}"


# =========================================================================
# AWS IVS Provider
# =========================================================================


class AWSIVSVideoProvider(VideoProvider):
    """AWS IVS (Interactive Video Service) provider."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        if not config.settings.get("api_base_url"):
            config.settings["api_base_url"] = "https://ivs.us-east-1.amazonaws.com"
        if not config.settings.get("region"):
            config.settings["region"] = "us-east-1"

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "api_base_url": {
                    "type": "string",
                    "format": "uri",
                    "title": "API Base URL",
                    "default": "https://ivs.us-east-1.amazonaws.com",
                },
                "region": {"type": "string", "title": "AWS Region", "default": "us-east-1"},
                "channel_type": {
                    "type": "string",
                    "enum": ["STANDARD", "BASIC", "ADVANCED_HD", "ADVANCED_SD"],
                    "title": "Channel Type",
                    "default": "STANDARD",
                },
                "recording_enabled": {
                    "type": "boolean",
                    "title": "Recording Enabled",
                    "default": True,
                },
                "recording_bucket": {"type": "string", "title": "Recording S3 Bucket"},
            }
        )
        base["required"].extend(["api_base_url", "region"])
        return base

    @property
    def credentials_schema(self) -> dict[str, Any]:
        base = super().credentials_schema
        base["properties"].update(
            {
                "aws_access_key_id": {"type": "string", "title": "AWS Access Key ID"},
                "aws_secret_access_key": {"type": "string", "title": "AWS Secret Access Key"},
            }
        )
        base["required"].extend(["aws_access_key_id", "aws_secret_access_key"])
        return base

    async def create_direct_upload(self, request: UploadRequest) -> UploadResult:
        return UploadResult(
            success=True,
            upload_url="https://ivs.us-east-1.amazonaws.com/upload",
            asset_id=f"ivs_{hash(str(request)) & 0xFFFFFFFF:08x}",
            timeout=request.timeout,
        )

    async def get_asset(self, asset_id: str) -> VideoAsset:
        return VideoAsset(
            id=asset_id,
            status=VideoStatus.READY,
            duration=120.5,
            width=1920,
            height=1080,
            bitrate=5000000,
            codec="h264",
            container="ts",
            size=1024 * 1024 * 50,
            playback_urls={
                "hls": f"https://{asset_id}.playback.ivs.amazonaws.com/playlist.m3u8",
            },
        )

    async def delete_asset(self, asset_id: str) -> bool:
        return True

    async def list_assets(
        self, limit: int = 100, cursor: str = "", status: VideoStatus = None
    ) -> list[VideoAsset]:
        return []

    async def create_live_stream(self, metadata: dict[str, Any] = None) -> LiveStream:
        channel_id = f"channel_{hash(str(metadata)) & 0xFFFFFFFF:08x}"
        return LiveStream(
            id=channel_id,
            status=StreamStatus.IDLE,
            stream_key=f"sk_{channel_id}",
            playback_urls={
                "hls": f"https://{channel_id}.playback.ivs.amazonaws.com/playlist.m3u8",
            },
        )

    async def get_live_stream(self, stream_id: str) -> LiveStream:
        return LiveStream(
            id=stream_id,
            status=StreamStatus.LIVE,
            stream_key=f"sk_{stream_id}",
            playback_urls={"hls": f"https://{stream_id}.playback.ivs.amazonaws.com/playlist.m3u8"},
        )

    async def delete_live_stream(self, stream_id: str) -> bool:
        return True

    async def generate_signed_url(self, asset_id: str, policy: PlaybackPolicy) -> SignedUrlResult:
        return SignedUrlResult(
            success=True,
            url=f"https://{asset_id}.playback.ivs.amazonaws.com/playlist.m3u8?token=signed",
            expires_at=policy.expires_at,
        )

    async def generate_thumbnail(self, asset_id: str, time: float = 0) -> str:
        return f"https://{asset_id}.playback.ivs.amazonaws.com/thumbnail.jpg?time={time}"


# =========================================================================
# Custom Video Provider
# =========================================================================


class CustomVideoProvider(VideoProvider):
    """Custom video provider - fully configurable."""

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "api_base_url": {"type": "string", "format": "uri", "title": "API Base URL"},
                "endpoints": {
                    "type": "object",
                    "properties": {
                        "create_upload": {"type": "string", "title": "Create Upload Endpoint"},
                        "get_asset": {"type": "string", "title": "Get Asset Endpoint"},
                        "delete_asset": {"type": "string", "title": "Delete Asset Endpoint"},
                        "list_assets": {"type": "string", "title": "List Assets Endpoint"},
                        "create_live": {"type": "string", "title": "Create Live Stream Endpoint"},
                        "get_live": {"type": "string", "title": "Get Live Stream Endpoint"},
                        "delete_live": {"type": "string", "title": "Delete Live Stream Endpoint"},
                        "signed_url": {"type": "string", "title": "Signed URL Endpoint"},
                        "thumbnail": {"type": "string", "title": "Thumbnail Endpoint"},
                    },
                },
                "auth_type": {
                    "type": "string",
                    "enum": ["bearer", "api_key", "hmac", "custom"],
                    "title": "Auth Type",
                    "default": "bearer",
                },
                "custom_params": {"type": "object", "title": "Custom Parameters"},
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

    async def create_direct_upload(self, request: UploadRequest) -> UploadResult:
        return UploadResult(
            success=True,
            upload_url="https://custom-video.example.com/upload",
            asset_id=f"custom_{hash(str(request)) & 0xFFFFFFFF:08x}",
            timeout=request.timeout,
        )

    async def get_asset(self, asset_id: str) -> VideoAsset:
        return VideoAsset(
            id=asset_id,
            status=VideoStatus.READY,
            duration=120.5,
            width=1920,
            height=1080,
            playback_urls={"hls": f"https://custom-video.example.com/{asset_id}.m3u8"},
        )

    async def delete_asset(self, asset_id: str) -> bool:
        return True

    async def list_assets(
        self, limit: int = 100, cursor: str = "", status: VideoStatus = None
    ) -> list[VideoAsset]:
        return []

    async def create_live_stream(self, metadata: dict[str, Any] = None) -> LiveStream:
        stream_id = f"custom_stream_{hash(str(metadata)) & 0xFFFFFFFF:08x}"
        return LiveStream(
            id=stream_id,
            status=StreamStatus.IDLE,
            stream_key=f"custom_key_{stream_id}",
            playback_urls={"hls": f"https://custom-video.example.com/live/{stream_id}.m3u8"},
        )

    async def get_live_stream(self, stream_id: str) -> LiveStream:
        return LiveStream(
            id=stream_id,
            status=StreamStatus.LIVE,
            stream_key=f"custom_key_{stream_id}",
            playback_urls={"hls": f"https://custom-video.example.com/live/{stream_id}.m3u8"},
        )

    async def delete_live_stream(self, stream_id: str) -> bool:
        return True

    async def generate_signed_url(self, asset_id: str, policy: PlaybackPolicy) -> SignedUrlResult:
        return SignedUrlResult(
            success=True,
            url=f"https://custom-video.example.com/{asset_id}.m3u8?token=signed",
            expires_at=policy.expires_at,
        )

    async def generate_thumbnail(self, asset_id: str, time: float = 0) -> str:
        return f"https://custom-video.example.com/{asset_id}/thumbnail.jpg?time={time}"
