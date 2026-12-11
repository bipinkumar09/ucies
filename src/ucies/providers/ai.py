"""
AI Providers for UCIES Ω∞.

Supports multiple AI providers (OpenAI, Anthropic, Local LLMs, Self-Evolving models, custom).
All configurable through UI, credentials encrypted at rest.
"""

from abc import abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass
from enum import Enum
from typing import Any

from .base import Provider, ProviderConfig, ProviderType


class ModelType(str, Enum):
    """AI model type."""

    CHAT = "chat"
    COMPLETION = "completion"
    EMBEDDING = "embedding"
    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"
    MULTIMODAL = "multimodal"
    CUSTOM = "custom"


class MessageRole(str, Enum):
    """Message role."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"
    FUNCTION = "function"


@dataclass
class Message:
    """Chat message."""

    role: MessageRole
    content: str = ""
    name: str = ""
    tool_calls: list[dict[str, Any]] = None
    tool_call_id: str = ""
    metadata: dict[str, Any] = None

    def __post_init__(self):
        if self.tool_calls is None:
            self.tool_calls = []
        if self.metadata is None:
            self.metadata = {}


@dataclass
class ChatRequest:
    """Chat completion request."""

    messages: list[Message]
    model: str = ""
    temperature: float = 0.7
    max_tokens: int | None = None
    top_p: float = 1.0
    frequency_penalty: float = 0.0
    presence_penalty: float = 0.0
    stop: list[str] = None
    stream: bool = False
    tools: list[dict[str, Any]] = None
    tool_choice: str = "auto"
    response_format: dict[str, Any] = None
    seed: int | None = None
    metadata: dict[str, Any] = None

    def __post_init__(self):
        if self.stop is None:
            self.stop = []
        if self.tools is None:
            self.tools = []
        if self.metadata is None:
            self.metadata = {}


@dataclass
class ChatChoice:
    """Chat completion choice."""

    index: int
    message: Message
    finish_reason: str = ""
    logprobs: dict[str, Any] = None


@dataclass
class Usage:
    """Token usage."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cached_tokens: int = 0


@dataclass
class ChatResponse:
    """Chat completion response."""

    id: str = ""
    model: str = ""
    choices: list[ChatChoice] = None
    usage: Usage = None
    created: int = 0
    system_fingerprint: str = ""
    metadata: dict[str, Any] = None

    def __post_init__(self):
        if self.choices is None:
            self.choices = []
        if self.usage is None:
            self.usage = Usage()
        if self.metadata is None:
            self.metadata = {}


@dataclass
class EmbeddingRequest:
    """Embedding request."""

    input: list[str]
    model: str = ""
    encoding_format: str = "float"
    dimensions: int | None = None
    metadata: dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class EmbeddingData:
    """Single embedding."""

    index: int
    embedding: list[float]
    object: str = "embedding"


@dataclass
class EmbeddingResponse:
    """Embedding response."""

    object: str = "list"
    data: list[EmbeddingData] = None
    model: str = ""
    usage: Usage = None
    metadata: dict[str, Any] = None

    def __post_init__(self):
        if self.data is None:
            self.data = []
        if self.usage is None:
            self.usage = Usage()
        if self.metadata is None:
            self.metadata = {}


@dataclass
class ModelInfo:
    """Model information."""

    id: str
    object: str = "model"
    owned_by: str = ""
    permission: list[dict[str, Any]] = None
    root: str = ""
    parent: str = ""
    capabilities: dict[str, Any] = None
    max_tokens: int = 0
    context_window: int = 0
    pricing: dict[str, float] = None
    metadata: dict[str, Any] = None

    def __post_init__(self):
        if self.permission is None:
            self.permission = []
        if self.capabilities is None:
            self.capabilities = {}
        if self.pricing is None:
            self.pricing = {}
        if self.metadata is None:
            self.metadata = {}


class AIProvider(Provider):
    """Base class for AI providers."""

    @property
    def provider_type(self) -> ProviderType:
        return ProviderType.AI

    @property
    def required_settings(self) -> list[str]:
        return ["default_model", "api_base_url"]

    @property
    def required_credentials(self) -> list[str]:
        return ["api_key"]

    @property
    def settings_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "default_model": {"type": "string", "title": "Default Model"},
                "api_base_url": {"type": "string", "format": "uri", "title": "API Base URL"},
                "organization_id": {"type": "string", "title": "Organization ID"},
                "project_id": {"type": "string", "title": "Project ID"},
                "timeout": {"type": "integer", "title": "Timeout (seconds)", "default": 60},
                "max_retries": {"type": "integer", "title": "Max Retries", "default": 3},
                "default_temperature": {
                    "type": "number",
                    "title": "Default Temperature",
                    "default": 0.7,
                },
                "default_max_tokens": {
                    "type": "integer",
                    "title": "Default Max Tokens",
                    "default": 4096,
                },
                "supported_models": {
                    "type": "array",
                    "items": {"type": "string"},
                    "title": "Supported Models",
                },
                "supports_streaming": {
                    "type": "boolean",
                    "title": "Supports Streaming",
                    "default": True,
                },
                "supports_tools": {
                    "type": "boolean",
                    "title": "Supports Tools/Functions",
                    "default": True,
                },
                "supports_vision": {
                    "type": "boolean",
                    "title": "Supports Vision",
                    "default": False,
                },
                "supports_embeddings": {
                    "type": "boolean",
                    "title": "Supports Embeddings",
                    "default": False,
                },
                "rate_limit_rpm": {
                    "type": "integer",
                    "title": "Rate Limit (requests/min)",
                    "default": 60,
                },
                "rate_limit_tpm": {
                    "type": "integer",
                    "title": "Rate Limit (tokens/min)",
                    "default": 100000,
                },
            },
            "required": ["default_model", "api_base_url"],
        }

    @property
    def credentials_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "api_key": {"type": "string", "title": "API Key"},
                "api_secret": {"type": "string", "title": "API Secret"},
            },
            "required": ["api_key"],
        }

    @abstractmethod
    async def chat(self, request: ChatRequest) -> ChatResponse:
        """Create chat completion."""
        pass

    @abstractmethod
    async def chat_stream(self, request: ChatRequest) -> AsyncIterator[ChatResponse]:
        """Create streaming chat completion."""
        yield ChatResponse()

    @abstractmethod
    async def embed(self, request: EmbeddingRequest) -> EmbeddingResponse:
        """Create embeddings."""
        pass

    @abstractmethod
    async def list_models(self) -> list[ModelInfo]:
        """List available models."""
        pass

    @abstractmethod
    async def get_model(self, model_id: str) -> ModelInfo:
        """Get model details."""
        pass

    async def initialize(self) -> bool:
        errors = self.validate_config()
        if errors:
            raise ValueError(f"AI config invalid: {errors}")
        return True

    async def health_check(self) -> dict[str, Any]:
        try:
            models = await self.list_models()
            return {
                "healthy": len(models) > 0,
                "details": {"provider": self.config.name, "models": len(models)},
            }
        except Exception as e:
            return {"healthy": False, "error": str(e)}

    async def shutdown(self) -> None:
        self._client = None


# =========================================================================
# OpenAI Provider
# =========================================================================


class OpenAIProvider(AIProvider):
    """OpenAI API provider."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        if not config.settings.get("api_base_url"):
            config.settings["api_base_url"] = "https://api.openai.com/v1"
        if not config.settings.get("default_model"):
            config.settings["default_model"] = "gpt-4o"
        if not config.settings.get("supported_models"):
            config.settings["supported_models"] = [
                "gpt-4o",
                "gpt-4o-mini",
                "gpt-4-turbo",
                "gpt-4",
                "gpt-3.5-turbo",
                "text-embedding-3-large",
                "text-embedding-3-small",
                "text-embedding-ada-002",
                "dall-e-3",
                "dall-e-2",
                "whisper-1",
                "tts-1",
                "tts-1-hd",
            ]

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "api_base_url": {
                    "type": "string",
                    "format": "uri",
                    "title": "API Base URL",
                    "default": "https://api.openai.com/v1",
                },
                "default_model": {"type": "string", "title": "Default Model", "default": "gpt-4o"},
            }
        )
        return base

    async def chat(self, request: ChatRequest) -> ChatResponse:
        model = request.model or self.config.settings.get("default_model", "gpt-4o")
        # In real implementation: use openai-python SDK
        return ChatResponse(
            id=f"chatcmpl-{hash(str(request)) & 0xFFFFFFFF:08x}",
            model=model,
            choices=[
                ChatChoice(
                    index=0,
                    message=Message(role=MessageRole.ASSISTANT, content="Mock response"),
                    finish_reason="stop",
                )
            ],
            usage=Usage(prompt_tokens=10, completion_tokens=20, total_tokens=30),
            metadata={"provider": self.config.name},
        )

    async def chat_stream(self, request: ChatRequest) -> AsyncIterator[ChatResponse]:
        request.stream = True
        response = await self.chat(request)
        yield response

    async def embed(self, request: EmbeddingRequest) -> EmbeddingResponse:
        model = request.model or "text-embedding-3-small"
        return EmbeddingResponse(
            model=model,
            data=[
                EmbeddingData(index=i, embedding=[0.1] * 1536) for i in range(len(request.input))
            ],
            usage=Usage(
                prompt_tokens=sum(len(t) for t in request.input),
                total_tokens=sum(len(t) for t in request.input),
            ),
            metadata={"provider": self.config.name},
        )

    async def list_models(self) -> list[ModelInfo]:
        models = self.config.settings.get("supported_models", [])
        return [
            ModelInfo(
                id=m,
                owned_by="openai",
                max_tokens=128000 if "gpt-4" in m else 4096,
                context_window=128000 if "gpt-4" in m else 16384,
                capabilities={
                    "chat": True,
                    "embeddings": "embedding" in m,
                    "vision": "gpt-4o" in m or "gpt-4-vision" in m,
                },
            )
            for m in models
        ]

    async def get_model(self, model_id: str) -> ModelInfo:
        models = await self.list_models()
        for m in models:
            if m.id == model_id:
                return m
        return ModelInfo(id=model_id, owned_by="openai")


# =========================================================================
# Anthropic Provider
# =========================================================================


class AnthropicProvider(AIProvider):
    """Anthropic Claude API provider."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        if not config.settings.get("api_base_url"):
            config.settings["api_base_url"] = "https://api.anthropic.com/v1"
        if not config.settings.get("default_model"):
            config.settings["default_model"] = "claude-3-5-sonnet-20241022"
        if not config.settings.get("supported_models"):
            config.settings["supported_models"] = [
                "claude-3-5-sonnet-20241022",
                "claude-3-5-haiku-20241022",
                "claude-3-opus-20240229",
                "claude-3-sonnet-20240229",
                "claude-3-haiku-20240307",
                "claude-2.1",
                "claude-2.0",
                "claude-instant-1.2",
            ]

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "api_base_url": {
                    "type": "string",
                    "format": "uri",
                    "title": "API Base URL",
                    "default": "https://api.anthropic.com/v1",
                },
                "default_model": {
                    "type": "string",
                    "title": "Default Model",
                    "default": "claude-3-5-sonnet-20241022",
                },
                "anthropic_version": {
                    "type": "string",
                    "title": "Anthropic API Version",
                    "default": "2023-06-01",
                },
            }
        )
        return base

    async def chat(self, request: ChatRequest) -> ChatResponse:
        model = request.model or self.config.settings.get(
            "default_model", "claude-3-5-sonnet-20241022"
        )
        # In real implementation: use anthropic-python SDK
        # Convert messages to Anthropic format (system prompt separate)
        system = ""
        messages = []
        for msg in request.messages:
            if msg.role == MessageRole.SYSTEM:
                system = msg.content
            else:
                messages.append({"role": msg.role.value, "content": msg.content})
        return ChatResponse(
            id=f"msg_{hash(str(request)) & 0xFFFFFFFF:08x}",
            model=model,
            choices=[
                ChatChoice(
                    index=0,
                    message=Message(role=MessageRole.ASSISTANT, content="Mock Claude response"),
                    finish_reason="end_turn",
                )
            ],
            usage=Usage(prompt_tokens=15, completion_tokens=25, total_tokens=40),
            metadata={"provider": self.config.name, "system": system[:100]},
        )

    async def chat_stream(self, request: ChatRequest) -> AsyncIterator[ChatResponse]:
        request.stream = True
        response = await self.chat(request)
        yield response

    async def embed(self, request: EmbeddingRequest) -> EmbeddingResponse:
        # Anthropic doesn't have native embeddings API yet
        return EmbeddingResponse(
            model="",
            data=[],
            usage=Usage(),
            metadata={
                "provider": self.config.name,
                "error": "Embeddings not supported by Anthropic",
            },
        )

    async def list_models(self) -> list[ModelInfo]:
        models = self.config.settings.get("supported_models", [])
        return [
            ModelInfo(
                id=m,
                owned_by="anthropic",
                max_tokens=8192,
                context_window=200000,
                capabilities={"chat": True, "vision": "3-5" in m or "opus" in m or "sonnet" in m},
            )
            for m in models
        ]

    async def get_model(self, model_id: str) -> ModelInfo:
        models = await self.list_models()
        for m in models:
            if m.id == model_id:
                return m
        return ModelInfo(id=model_id, owned_by="anthropic")


# =========================================================================
# Local LLM Provider
# =========================================================================


class LocalLLMProvider(AIProvider):
    """Local LLM provider (Ollama, llama.cpp, vLLM, TGI, custom)."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        if not config.settings.get("api_base_url"):
            config.settings["api_base_url"] = "http://localhost:11434"  # Ollama default
        if not config.settings.get("default_model"):
            config.settings["default_model"] = "llama3.1"
        if not config.settings.get("supported_models"):
            config.settings["supported_models"] = [
                "llama3.1",
                "llama3.1:70b",
                "mistral",
                "mixtral",
                "codellama",
                "phi3",
                "gemma2",
            ]
        if not config.settings.get("inference_engine"):
            config.settings["inference_engine"] = "ollama"  # ollama, llama.cpp, vllm, tgi

    @property
    def required_credentials(self) -> list[str]:
        return []  # Local LLMs typically don't need API keys

    @property
    def credentials_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "bearer_token": {"type": "string", "title": "Bearer Token (if auth enabled)"},
            },
            "required": [],
        }

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "api_base_url": {
                    "type": "string",
                    "format": "uri",
                    "title": "API Base URL",
                    "default": "http://localhost:11434",
                },
                "default_model": {
                    "type": "string",
                    "title": "Default Model",
                    "default": "llama3.1",
                },
                "inference_engine": {
                    "type": "string",
                    "enum": ["ollama", "llamacpp", "vllm", "tgi", "custom"],
                    "title": "Inference Engine",
                    "default": "ollama",
                },
                "gpu_layers": {"type": "integer", "title": "GPU Layers", "default": -1},
                "context_window": {"type": "integer", "title": "Context Window", "default": 8192},
                "batch_size": {"type": "integer", "title": "Batch Size", "default": 512},
                "threads": {"type": "integer", "title": "CPU Threads", "default": 0},
            }
        )
        return base

    async def chat(self, request: ChatRequest) -> ChatResponse:
        model = request.model or self.config.settings.get("default_model", "llama3.1")
        return ChatResponse(
            id=f"local_{hash(str(request)) & 0xFFFFFFFF:08x}",
            model=model,
            choices=[
                ChatChoice(
                    index=0,
                    message=Message(role=MessageRole.ASSISTANT, content="Mock local LLM response"),
                    finish_reason="stop",
                )
            ],
            usage=Usage(prompt_tokens=20, completion_tokens=30, total_tokens=50),
            metadata={
                "provider": self.config.name,
                "engine": self.config.settings.get("inference_engine"),
            },
        )

    async def chat_stream(self, request: ChatRequest) -> AsyncIterator[ChatResponse]:
        request.stream = True
        response = await self.chat(request)
        yield response

    async def embed(self, request: EmbeddingRequest) -> EmbeddingResponse:
        model = request.model or "nomic-embed-text"
        return EmbeddingResponse(
            model=model,
            data=[EmbeddingData(index=i, embedding=[0.1] * 768) for i in range(len(request.input))],
            usage=Usage(
                prompt_tokens=sum(len(t) for t in request.input),
                total_tokens=sum(len(t) for t in request.input),
            ),
            metadata={"provider": self.config.name},
        )

    async def list_models(self) -> list[ModelInfo]:
        models = self.config.settings.get("supported_models", [])
        return [
            ModelInfo(
                id=m,
                owned_by="local",
                max_tokens=self.config.settings.get("context_window", 8192),
                context_window=self.config.settings.get("context_window", 8192),
                capabilities={"chat": True, "embeddings": True},
            )
            for m in models
        ]

    async def get_model(self, model_id: str) -> ModelInfo:
        models = await self.list_models()
        for m in models:
            if m.id == model_id:
                return m
        return ModelInfo(id=model_id, owned_by="local")


# =========================================================================
# Self-Evolving AI Provider
# =========================================================================


class SelfEvolvingAIProvider(AIProvider):
    """Self-evolving AI provider with continuous learning capabilities."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        if not config.settings.get("api_base_url"):
            config.settings["api_base_url"] = "http://localhost:8080"  # Custom endpoint
        if not config.settings.get("default_model"):
            config.settings["default_model"] = "ucies-evolving-v1"
        if not config.settings.get("supported_models"):
            config.settings["supported_models"] = ["ucies-evolving-v1", "ucies-evolving-v2"]

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "api_base_url": {
                    "type": "string",
                    "format": "uri",
                    "title": "Evolution Engine URL",
                    "default": "http://localhost:8080",
                },
                "default_model": {
                    "type": "string",
                    "title": "Default Model",
                    "default": "ucies-evolving-v1",
                },
                "evolution_enabled": {
                    "type": "boolean",
                    "title": "Enable Continuous Evolution",
                    "default": True,
                },
                "learning_rate": {"type": "number", "title": "Learning Rate", "default": 0.001},
                "memory_retention_days": {
                    "type": "integer",
                    "title": "Memory Retention (days)",
                    "default": 90,
                },
                "feedback_loop_enabled": {
                    "type": "boolean",
                    "title": "Enable Feedback Loop",
                    "default": True,
                },
                "auto_deploy_threshold": {
                    "type": "number",
                    "title": "Auto-deploy Performance Threshold",
                    "default": 0.95,
                },
                "sandbox_mode": {"type": "boolean", "title": "Run in Sandbox", "default": True},
            }
        )
        return base

    async def chat(self, request: ChatRequest) -> ChatResponse:
        model = request.model or self.config.settings.get("default_model", "ucies-evolving-v1")
        return ChatResponse(
            id=f"evolve_{hash(str(request)) & 0xFFFFFFFF:08x}",
            model=model,
            choices=[
                ChatChoice(
                    index=0,
                    message=Message(
                        role=MessageRole.ASSISTANT, content="Mock self-evolving AI response"
                    ),
                    finish_reason="stop",
                )
            ],
            usage=Usage(prompt_tokens=25, completion_tokens=35, total_tokens=60),
            metadata={
                "provider": self.config.name,
                "generation": 1,
                "evolution_enabled": self.config.settings.get("evolution_enabled", True),
            },
        )

    async def chat_stream(self, request: ChatRequest) -> AsyncIterator[ChatResponse]:
        request.stream = True
        response = await self.chat(request)
        yield response

    async def embed(self, request: EmbeddingRequest) -> EmbeddingResponse:
        return EmbeddingResponse(
            model="ucies-evolving-embed",
            data=[
                EmbeddingData(index=i, embedding=[0.1] * 1024) for i in range(len(request.input))
            ],
            usage=Usage(
                prompt_tokens=sum(len(t) for t in request.input),
                total_tokens=sum(len(t) for t in request.input),
            ),
            metadata={"provider": self.config.name},
        )

    async def list_models(self) -> list[ModelInfo]:
        models = self.config.settings.get("supported_models", [])
        return [
            ModelInfo(
                id=m,
                owned_by="ucies-self-evolving",
                max_tokens=128000,
                context_window=128000,
                capabilities={
                    "chat": True,
                    "embeddings": True,
                    "evolution": True,
                    "memory": True,
                    "feedback": True,
                },
            )
            for m in models
        ]

    async def get_model(self, model_id: str) -> ModelInfo:
        models = await self.list_models()
        for m in models:
            if m.id == model_id:
                return m
        return ModelInfo(id=model_id, owned_by="ucies-self-evolving")

    async def trigger_evolution(self, feedback_data: dict[str, Any]) -> dict[str, Any]:
        """Trigger model evolution based on feedback."""
        return {
            "success": True,
            "new_generation": 2,
            "performance_improvement": 0.02,
            "deployed": False,
            "details": "Evolution triggered, running in sandbox",
        }

    async def get_evolution_status(self) -> dict[str, Any]:
        return {
            "current_generation": 1,
            "last_evolution": "2026-12-09T00:00:00Z",
            "performance_metrics": {"accuracy": 0.92, "latency_ms": 150},
            "sandbox_models": 3,
            "production_models": 1,
        }


# =========================================================================
# Custom AI Provider
# =========================================================================


class CustomAIProvider(AIProvider):
    """Custom AI provider - fully configurable."""

    @property
    def settings_schema(self) -> dict[str, Any]:
        base = super().settings_schema
        base["properties"].update(
            {
                "api_base_url": {"type": "string", "format": "uri", "title": "API Base URL"},
                "default_model": {"type": "string", "title": "Default Model"},
                "api_format": {
                    "type": "string",
                    "enum": ["openai", "anthropic", "custom"],
                    "title": "API Format",
                    "default": "custom",
                },
                "custom_headers": {"type": "object", "title": "Custom Headers"},
                "request_transform": {"type": "object", "title": "Request Transform Template"},
                "response_transform": {"type": "object", "title": "Response Transform Template"},
            }
        )
        base["required"] = ["api_base_url", "default_model"]
        return base

    @property
    def credentials_schema(self) -> dict[str, Any]:
        base = super().credentials_schema
        base["properties"]["extra"] = {"type": "object", "title": "Extra Credentials"}
        return base

    async def chat(self, request: ChatRequest) -> ChatResponse:
        model = request.model or self.config.settings.get("default_model", "custom")
        return ChatResponse(
            id=f"custom_{hash(str(request)) & 0xFFFFFFFF:08x}",
            model=model,
            choices=[
                ChatChoice(
                    index=0,
                    message=Message(role=MessageRole.ASSISTANT, content="Mock custom AI response"),
                    finish_reason="stop",
                )
            ],
            usage=Usage(prompt_tokens=10, completion_tokens=20, total_tokens=30),
            metadata={"provider": self.config.name},
        )

    async def chat_stream(self, request: ChatRequest) -> AsyncIterator[ChatResponse]:
        request.stream = True
        response = await self.chat(request)
        yield response

    async def embed(self, request: EmbeddingRequest) -> EmbeddingResponse:
        return EmbeddingResponse(
            model="custom-embed",
            data=[EmbeddingData(index=i, embedding=[0.1] * 512) for i in range(len(request.input))],
            usage=Usage(
                prompt_tokens=sum(len(t) for t in request.input),
                total_tokens=sum(len(t) for t in request.input),
            ),
            metadata={"provider": self.config.name},
        )

    async def list_models(self) -> list[ModelInfo]:
        return [
            ModelInfo(
                id="custom", owned_by="custom", capabilities={"chat": True, "embeddings": True}
            )
        ]

    async def get_model(self, model_id: str) -> ModelInfo:
        return ModelInfo(id=model_id, owned_by="custom")
