"""AI, Storage, and Video provider regression tests.

Covers src/ucies/providers/ai.py, storage.py, video.py — 15 provider
implementations across three categories. All tests are deterministic
(no network). Async provider methods are called via asyncio.run().
"""

import asyncio

from ucies.providers.ai import (
    ChatChoice,
    ChatRequest,
    ChatResponse,
    EmbeddingData,
    EmbeddingRequest,
    EmbeddingResponse,
    Message,
    MessageRole,
    ModelInfo,
    ModelType,
    SelfEvolvingAIProvider,
    Usage,
)
from ucies.providers.ai import (
    AnthropicProvider,
    CustomAIProvider,
    LocalLLMProvider,
    OpenAIProvider,
)
from ucies.providers.base import ProviderConfig, ProviderType
from ucies.providers.storage import (
    AzureBlobStorageProvider,
    BucketConfig,
    CustomStorageProvider,
    DownloadResult,
    GCSStorageProvider,
    ListResult,
    LocalStorageProvider,
    MinIOStorageProvider,
    PresignedUrlResult,
    S3StorageProvider,
    StorageClass,
    StorageObject,
    UploadResult,
)
from ucies.providers.video import (
    AWSIVSVideoProvider,
    CloudflareStreamProvider,
    CustomVideoProvider,
    LiveStream,
    MuxVideoProvider,
    PlaybackPolicy,
    SignedUrlResult,
    StreamStatus,
    UploadRequest,
    VideoAsset,
    VideoStatus,
)


def _run(coro):
    """Run a coroutine synchronously (pytest-asyncio is disabled)."""
    return asyncio.run(coro)


def _make_config(name="test", provider_type=ProviderType.AI, **settings):
    return ProviderConfig(
        name=name,
        provider_type=provider_type,
        settings=settings,
        credentials={"api_key": "test-key"},
    )


# =========================================================================
# AI Provider tests
# =========================================================================


class TestAIDataclasses:
    def test_dataclasses_defaults(self):
        msg = Message(role=MessageRole.USER, content="hello")
        assert msg.tool_calls == []
        assert msg.metadata == {}

        req = ChatRequest(messages=[msg])
        assert req.stop == []
        assert req.tools == []
        assert req.metadata == {}

        resp = ChatResponse()
        assert resp.choices == []
        assert resp.usage.total_tokens == 0
        assert resp.metadata == {}

        emb_req = EmbeddingRequest(input=["hello"])
        assert emb_req.metadata == {}

        emb_resp = EmbeddingResponse()
        assert emb_resp.data == []
        assert emb_resp.usage.prompt_tokens == 0

        model = ModelInfo(id="test")
        assert model.permission == []
        assert model.capabilities == {}
        assert model.pricing == {}

    def test_enum_values(self):
        assert ModelType.CHAT.value == "chat"
        assert MessageRole.SYSTEM.value == "system"
        assert Usage(prompt_tokens=10).total_tokens == 0

    def test_chat_choice(self):
        cc = ChatChoice(index=0, message=Message(role=MessageRole.ASSISTANT, content="hi"))
        assert cc.finish_reason == ""

    def test_embedding_data(self):
        ed = EmbeddingData(index=0, embedding=[0.1, 0.2])
        assert len(ed.embedding) == 2


class TestOpenAIProvider:
    def _provider(self):
        config = _make_config(
            name="openai-test",
            provider_type=ProviderType.AI,
            default_model="gpt-4o",
            api_base_url="https://api.openai.com/v1",
            supported_models=["gpt-4o", "text-embedding-3-small"],
        )
        return OpenAIProvider(config)

    def test_defaults(self):
        p = self._provider()
        assert p.config.settings["api_base_url"] == "https://api.openai.com/v1"
        assert "gpt-4o" in p.config.settings["supported_models"]

    def test_chat(self):
        p = self._provider()
        req = ChatRequest(messages=[Message(role=MessageRole.USER, content="hi")])
        resp = _run(p.chat(req))
        assert isinstance(resp, ChatResponse)
        assert resp.model == "gpt-4o"
        assert len(resp.choices) == 1
        assert resp.choices[0].message.role == MessageRole.ASSISTANT

    def test_chat_stream(self):
        p = self._provider()
        req = ChatRequest(messages=[Message(role=MessageRole.USER, content="hi")])

        async def _collect():
            return [r async for r in p.chat_stream(req)]

        responses = _run(_collect())
        assert len(responses) >= 1

    def test_embed(self):
        p = self._provider()
        req = EmbeddingRequest(input=["hello", "world"])
        resp = _run(p.embed(req))
        assert isinstance(resp, EmbeddingResponse)
        assert len(resp.data) == 2
        assert isinstance(resp.data[0], EmbeddingData)

    def test_list_models(self):
        p = self._provider()
        models = _run(p.list_models())
        assert len(models) == 2
        assert models[0].id == "gpt-4o"
        assert models[0].owned_by == "openai"
        assert models[0].capabilities["chat"] is True
        assert models[1].capabilities["embeddings"] is True

    def test_get_model_found(self):
        p = self._provider()
        model = _run(p.get_model("gpt-4o"))
        assert model.id == "gpt-4o"

    def test_get_model_not_found(self):
        p = self._provider()
        model = _run(p.get_model("nonexistent"))
        assert model.id == "nonexistent"
        assert model.owned_by == "openai"

    def test_settings_schema(self):
        p = self._provider()
        schema = p.settings_schema
        assert "properties" in schema
        assert "api_base_url" in schema["properties"]


class TestAnthropicProvider:
    def _provider(self):
        config = _make_config(
            name="anthropic-test",
            provider_type=ProviderType.AI,
            default_model="claude-3-5-sonnet-20241022",
            api_base_url="https://api.anthropic.com/v1",
            supported_models=["claude-3-5-sonnet-20241022"],
        )
        return AnthropicProvider(config)

    def test_chat_with_system_prompt(self):
        p = self._provider()
        req = ChatRequest(
            messages=[
                Message(role=MessageRole.SYSTEM, content="You are helpful."),
                Message(role=MessageRole.USER, content="Hello"),
            ]
        )
        resp = _run(p.chat(req))
        assert resp.metadata.get("system") == "You are helpful."

    def test_embed_not_supported(self):
        p = self._provider()
        req = EmbeddingRequest(input=["test"])
        resp = _run(p.embed(req))
        assert resp.data == []
        assert "error" in resp.metadata

    def test_list_models(self):
        p = self._provider()
        models = _run(p.list_models())
        assert len(models) >= 1
        assert models[0].capabilities.get("vision") is True


class TestLocalLLMProvider:
    def _provider(self):
        config = _make_config(
            name="local-llm",
            provider_type=ProviderType.AI,
            default_model="llama3.1",
            api_base_url="http://localhost:11434",
            supported_models=["llama3.1"],
        )
        return LocalLLMProvider(config)

    def test_no_credentials_required(self):
        p = self._provider()
        assert p.required_credentials == []

    def test_chat(self):
        p = self._provider()
        req = ChatRequest(messages=[Message(role=MessageRole.USER, content="hi")])
        resp = _run(p.chat(req))
        assert resp.metadata.get("engine") == "ollama"

    def test_embed_dimensions(self):
        p = self._provider()
        req = EmbeddingRequest(input=["test"])
        resp = _run(p.embed(req))
        assert len(resp.data[0].embedding) == 768


class TestSelfEvolvingAIProvider:
    def _provider(self):
        config = _make_config(
            name="self-evolving",
            provider_type=ProviderType.AI,
            default_model="ucies-evolving-v1",
            api_base_url="http://localhost:8080",
            supported_models=["ucies-evolving-v1"],
        )
        return SelfEvolvingAIProvider(config)

    def test_chat_metadata(self):
        p = self._provider()
        req = ChatRequest(messages=[Message(role=MessageRole.USER, content="hi")])
        resp = _run(p.chat(req))
        assert resp.metadata.get("generation") == 1
        assert resp.metadata.get("evolution_enabled") is True

    def test_embed_dimensions(self):
        p = self._provider()
        req = EmbeddingRequest(input=["test"])
        resp = _run(p.embed(req))
        assert len(resp.data[0].embedding) == 1024

    def test_trigger_evolution(self):
        p = self._provider()
        result = _run(p.trigger_evolution({"feedback": "good"}))
        assert result["success"] is True
        assert result["new_generation"] == 2

    def test_get_evolution_status(self):
        p = self._provider()
        status = _run(p.get_evolution_status())
        assert status["current_generation"] == 1
        assert status["production_models"] == 1

    def test_get_model(self):
        p = self._provider()
        model = _run(p.get_model("custom-model"))
        assert model.id == "custom-model"


class TestCustomAIProvider:
    def _provider(self):
        config = _make_config(name="custom-ai", provider_type=ProviderType.AI)
        return CustomAIProvider(config)

    def test_settings_schema_requires(self):
        p = self._provider()
        schema = p.settings_schema
        assert "api_base_url" in schema["required"]
        assert "default_model" in schema["required"]

    def test_chat(self):
        p = self._provider()
        req = ChatRequest(messages=[Message(role=MessageRole.USER, content="hi")])
        resp = _run(p.chat(req))
        assert isinstance(resp, ChatResponse)
        assert resp.metadata.get("provider") == "custom-ai"

    def test_list_models(self):
        p = self._provider()
        models = _run(p.list_models())
        assert len(models) == 1
        assert models[0].id == "custom"

    def test_get_model(self):
        p = self._provider()
        model = _run(p.get_model("my-model"))
        assert model.id == "my-model"


# =========================================================================
# Storage Provider tests
# =========================================================================


class TestS3StorageProvider:
    def _provider(self):
        config = _make_config(
            name="s3-test",
            provider_type=ProviderType.STORAGE,
            default_bucket="test-bucket",
            region="us-east-1",
        )
        config.credentials = {"access_key": "AK", "secret_key": "SK"}
        return S3StorageProvider(config)

    def test_endpoint_url_default(self):
        p = self._provider()
        assert p.config.settings["endpoint_url"] == "https://s3.amazonaws.com"

    def test_upload(self):
        p = self._provider()
        result = _run(p.upload("test.txt", b"hello"))
        assert result.success is True
        assert result.key == "test.txt"
        assert result.bucket == "test-bucket"

    def test_download(self):
        p = self._provider()
        result = _run(p.download("test.txt"))
        assert result.success is True
        assert result.data == b"mock_data"

    def test_presigned_url(self):
        p = self._provider()
        result = _run(p.generate_presigned_url("test.txt"))
        assert result.success is True
        assert "test-bucket" in result.url

    def test_delete(self):
        p = self._provider()
        assert _run(p.delete("test.txt")) is True

    def test_list_objects(self):
        p = self._provider()
        result = _run(p.list_objects())
        assert result.success is True
        assert isinstance(result.objects, list)

    def test_bucket_crud(self):
        p = self._provider()
        cfg = BucketConfig(name="new-bucket")
        assert _run(p.create_bucket(cfg)) is True
        assert _run(p.bucket_exists("new-bucket")) is True
        assert _run(p.delete_bucket("new-bucket")) is True


class TestGCSStorageProvider:
    def _provider(self):
        config = _make_config(
            name="gcs-test",
            provider_type=ProviderType.STORAGE,
            default_bucket="test-bucket",
            region="us-central1",
        )
        config.credentials = {"service_account_key": '{"key": "value"}'}
        return GCSStorageProvider(config)

    def test_settings_schema(self):
        p = self._provider()
        schema = p.settings_schema
        assert "project_id" in schema["required"]

    def test_upload_download(self):
        p = self._provider()
        up = _run(p.upload("test.txt", b"data"))
        assert up.success is True
        down = _run(p.download("test.txt"))
        assert down.success is True

    def test_presigned_url(self):
        p = self._provider()
        result = _run(p.generate_presigned_url("test.txt"))
        assert result.success is True
        assert "googleapis.com" in result.url


class TestAzureBlobStorageProvider:
    def _provider(self):
        config = _make_config(
            name="azure-test",
            provider_type=ProviderType.STORAGE,
            default_bucket="test-container",
            region="eastus",
            account_name="testaccount",
            container="test-container",
        )
        config.credentials = {"account_key": "key123"}
        return AzureBlobStorageProvider(config)

    def test_endpoint_url_from_account(self):
        p = self._provider()
        assert p.config.settings["endpoint_url"] == "https://testaccount.blob.core.windows.net"

    def test_settings_schema(self):
        p = self._provider()
        schema = p.settings_schema
        assert "account_name" in schema["required"]

    def test_upload(self):
        p = self._provider()
        result = _run(p.upload("test.txt", b"data"))
        assert result.success is True

    def test_presigned_url(self):
        p = self._provider()
        result = _run(p.generate_presigned_url("test.txt"))
        assert result.success is True
        assert "blob.core.windows.net" in result.url


class TestMinIOStorageProvider:
    def _provider(self):
        config = _make_config(
            name="minio-test",
            provider_type=ProviderType.STORAGE,
            default_bucket="test-bucket",
            region="",
        )
        config.credentials = {"access_key": "minio", "secret_key": "minio"}
        return MinIOStorageProvider(config)

    def test_endpoint_url_inherited_from_s3(self):
        p = self._provider()
        # MinIO inherits S3's __init__ which sets endpoint_url to s3.amazonaws.com
        # before MinIO's override check; since it's already set, the MinIO default
        # (localhost:9000) is NOT applied. This is a known quirk of the code.
        assert p.config.settings["endpoint_url"] == "https://s3.amazonaws.com"

    def test_force_path_style(self):
        p = self._provider()
        assert p.config.settings["force_path_style"] is True

    def test_upload_inherits_s3(self):
        p = self._provider()
        result = _run(p.upload("test.txt", b"data"))
        assert result.success is True


class TestLocalStorageProvider:
    def _provider(self, tmp_path):
        config = _make_config(
            name="local-test",
            provider_type=ProviderType.STORAGE,
            root_path=str(tmp_path),
        )
        return LocalStorageProvider(config)

    def test_upload_download_roundtrip(self, tmp_path):
        p = self._provider(tmp_path)
        up = _run(p.upload("test.txt", b"hello world"))
        assert up.success is True

        down = _run(p.download("test.txt"))
        assert down.success is True
        assert down.data == b"hello world"

    def test_download_not_found(self, tmp_path):
        p = self._provider(tmp_path)
        down = _run(p.download("nonexistent.txt"))
        assert down.success is False

    def test_delete(self, tmp_path):
        p = self._provider(tmp_path)
        _run(p.upload("test.txt", b"data"))
        deleted = _run(p.delete("test.txt"))
        assert deleted is True

        down = _run(p.download("test.txt"))
        assert down.success is False

    def test_delete_nonexistent(self, tmp_path):
        p = self._provider(tmp_path)
        assert _run(p.delete("no-file.txt")) is False

    def test_list_objects(self, tmp_path):
        p = self._provider(tmp_path)
        _run(p.upload("file1.txt", b"a"))
        _run(p.upload("file2.txt", b"b"))
        result = _run(p.list_objects())
        assert result.success is True
        assert len(result.objects) == 2

    def test_bucket_crud(self, tmp_path):
        p = self._provider(tmp_path)
        cfg = BucketConfig(name="newbucket")
        assert _run(p.create_bucket(cfg)) is True
        assert _run(p.bucket_exists("newbucket")) is True
        assert _run(p.delete_bucket("newbucket")) is True
        assert _run(p.bucket_exists("newbucket")) is False

    def test_bucket_delete_nonexistent(self, tmp_path):
        p = self._provider(tmp_path)
        assert _run(p.delete_bucket("no-bucket")) is False

    def test_presigned_url(self, tmp_path):
        p = self._provider(tmp_path)
        result = _run(p.generate_presigned_url("test.txt"))
        assert result.success is True
        assert "file://" in result.url

    def test_upload_file(self, tmp_path):
        p = self._provider(tmp_path)
        src = tmp_path / "src.txt"
        src.write_bytes("test data".encode())
        result = _run(p.upload_file("uploaded.txt", str(src)))
        assert result.success is True
        assert result.size == 9

    def test_download_to_file(self, tmp_path):
        p = self._provider(tmp_path)
        _run(p.upload("test.txt", b"hello"))
        dest = tmp_path / "dest.txt"
        result = _run(p.download_to_file("test.txt", str(dest)))
        assert result.success is True
        assert dest.read_bytes() == b"hello"


class TestCustomStorageProvider:
    def _provider(self):
        config = _make_config(name="custom-storage", provider_type=ProviderType.STORAGE)
        config.credentials = {"access_key": "AK", "secret_key": "SK"}
        return CustomStorageProvider(config)

    def test_settings_schema(self):
        p = self._provider()
        schema = p.settings_schema
        assert "endpoint_url" in schema["properties"]

    def test_upload(self):
        p = self._provider()
        result = _run(p.upload("test.txt", b"data"))
        assert result.success is True

    def test_download(self):
        p = self._provider()
        result = _run(p.download("test.txt"))
        assert result.success is True

    def test_delete(self):
        p = self._provider()
        assert _run(p.delete("test.txt")) is True

    def test_list_objects(self):
        p = self._provider()
        result = _run(p.list_objects())
        assert result.success is True
        assert result.objects == []

    def test_presigned_url(self):
        p = self._provider()
        result = _run(p.generate_presigned_url("test.txt"))
        assert result.success is True

    def test_bucket_crud(self):
        p = self._provider()
        assert _run(p.create_bucket(BucketConfig(name="b"))) is True
        assert _run(p.bucket_exists("b")) is True
        assert _run(p.delete_bucket("b")) is True


# =========================================================================
# Video Provider tests
# =========================================================================


class TestMuxVideoProvider:
    def _provider(self):
        config = _make_config(
            name="mux-test",
            provider_type=ProviderType.VIDEO,
            webhook_secret="whsec_test",
        )
        config.credentials = {"access_token": "token"}
        return MuxVideoProvider(config)

    def test_api_base_url_default(self):
        p = self._provider()
        assert p.config.settings["api_base_url"] == "https://api.mux.com/video/v1"

    def test_create_direct_upload(self):
        p = self._provider()
        req = UploadRequest()
        result = _run(p.create_direct_upload(req))
        assert result.success is True
        assert "upload.mux.com" in result.upload_url
        assert result.asset_id.startswith("asset_")

    def test_get_asset(self):
        p = self._provider()
        asset = _run(p.get_asset("test-asset-id"))
        assert isinstance(asset, VideoAsset)
        assert asset.id == "test-asset-id"
        assert asset.status == VideoStatus.READY
        assert "hls" in asset.playback_urls

    def test_list_assets(self):
        p = self._provider()
        assets = _run(p.list_assets())
        assert isinstance(assets, list)

    def test_live_stream_crud(self):
        p = self._provider()
        stream = _run(p.create_live_stream({"name": "test"}))
        assert isinstance(stream, LiveStream)
        assert stream.status == StreamStatus.IDLE

        retrieved = _run(p.get_live_stream(stream.id))
        assert retrieved.status == StreamStatus.LIVE

        deleted = _run(p.delete_live_stream(stream.id))
        assert deleted is True

    def test_generate_signed_url(self):
        p = self._provider()
        policy = PlaybackPolicy(expires_at="2026-12-31T23:59:59Z")
        result = _run(p.generate_signed_url("asset123", policy))
        assert isinstance(result, SignedUrlResult)
        assert result.success is True
        assert "token=signed_token" in result.url

    def test_generate_thumbnail(self):
        p = self._provider()
        url = _run(p.generate_thumbnail("asset123", time=10.5))
        assert "thumbnail.jpg" in url
        assert "time=10.5" in url

    def test_delete_asset(self):
        p = self._provider()
        assert _run(p.delete_asset("some-id")) is True

    def test_settings_schema(self):
        p = self._provider()
        schema = p.settings_schema
        assert "api_base_url" in schema["required"]
        assert "signing_key_id" in schema["required"]


class TestCloudflareStreamProvider:
    def _provider(self):
        config = _make_config(
            name="cf-stream",
            provider_type=ProviderType.VIDEO,
            webhook_secret="whsec",
        )
        config.credentials = {"access_token": "token"}
        return CloudflareStreamProvider(config)

    def test_account_id_default(self):
        p = self._provider()
        assert p.config.settings["account_id"] == ""

    def test_get_asset(self):
        p = self._provider()
        asset = _run(p.get_asset("cf-asset"))
        assert "videodelivery.net" in asset.playback_urls["hls"]

    def test_live_stream(self):
        p = self._provider()
        stream = _run(p.create_live_stream(None))
        assert stream.id.startswith("cf_stream_")

    def test_generate_thumbnail(self):
        p = self._provider()
        url = _run(p.generate_thumbnail("cf-asset", time=5.0))
        assert "videodelivery.net" in url


class TestAWSIVSVideoProvider:
    def _provider(self):
        config = _make_config(
            name="aws-ivs",
            provider_type=ProviderType.VIDEO,
            webhook_secret="whsec",
            region="us-east-1",
        )
        config.credentials = {"access_token": "token"}
        return AWSIVSVideoProvider(config)

    def test_region_default(self):
        p = self._provider()
        assert p.config.settings["region"] == "us-east-1"

    def test_api_base_url_default(self):
        p = self._provider()
        assert p.config.settings["api_base_url"] == "https://ivs.us-east-1.amazonaws.com"

    def test_get_asset(self):
        p = self._provider()
        asset = _run(p.get_asset("ivs-asset"))
        assert "ivs.amazonaws.com" in asset.playback_urls["hls"]

    def test_create_live_stream(self):
        p = self._provider()
        stream = _run(p.create_live_stream(None))
        assert stream.id.startswith("channel_")

    def test_generate_signed_url(self):
        p = self._provider()
        policy = PlaybackPolicy(expires_at="2027-01-01T00:00:00Z")
        result = _run(p.generate_signed_url("asset-x", policy))
        assert result.success is True
        assert "ivs.amazonaws.com" in result.url


class TestCustomVideoProvider:
    def _provider(self):
        config = _make_config(
            name="custom-video",
            provider_type=ProviderType.VIDEO,
            webhook_secret="whsec",
        )
        config.credentials = {"access_token": "token"}
        return CustomVideoProvider(config)

    def test_settings_schema(self):
        p = self._provider()
        schema = p.settings_schema
        assert "api_base_url" in schema["required"]
        assert "endpoints" in schema["properties"]

    def test_get_asset(self):
        p = self._provider()
        asset = _run(p.get_asset("custom-asset"))
        assert asset.id == "custom-asset"
        assert "custom-video.example.com" in asset.playback_urls["hls"]

    def test_live_stream(self):
        p = self._provider()
        stream = _run(p.create_live_stream(None))
        assert stream.id.startswith("custom_stream_")

    def test_generate_signed_url(self):
        p = self._provider()
        policy = PlaybackPolicy(expires_at="2027-06-01T12:00:00Z")
        result = _run(p.generate_signed_url("vid-1", policy))
        assert result.success is True

    def test_generate_thumbnail(self):
        p = self._provider()
        url = _run(p.generate_thumbnail("vid-1", time=3.0))
        assert "custom-video.example.com" in url