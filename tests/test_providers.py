"""Provider regression tests: base provider contract + auth providers.

Covers src/ucies/providers/base.py (ProviderConfig, Provider, ProviderRegistry)
and src/ucies/providers/auth.py (OAuth2/OIDC/Google/GitHub/Microsoft/SAML/LDAP/Custom).

All tests are deterministic: no network. OAuth flows here are interface stubs
(documented in the source) and are asserted as such.
"""

import asyncio

import pytest

from ucies.providers.auth import (
    AuthConfig,
    AuthProvider,
    CustomAuthProvider,
    GitHubAuthProvider,
    GoogleAuthProvider,
    LDAPAuthProvider,
    MicrosoftAuthProvider,
    OIDCAuthProvider,
    SAMLAuthProvider,
)
from ucies.providers.base import (
    ProviderConfig,
    ProviderRegistry,
    ProviderType,
)

# ---------------------------------------------------------------------------
# base.py
# ---------------------------------------------------------------------------


class TestProviderConfig:
    def test_defaults_are_sane(self):
        cfg = ProviderConfig(name="test")
        assert cfg.provider_id.startswith("prov-")
        assert cfg.provider_type == ProviderType.AUTH
        assert cfg.settings == {}
        assert cfg.credentials == {}
        assert cfg.priority == 100
        assert cfg.status.value == "configured"

    def test_ids_are_unique(self):
        ids = {ProviderConfig().provider_id for _ in range(10)}
        assert len(ids) == 10


class _MinimalProvider(AuthProvider):
    def get_authorization_url(self, state, nonce=None):
        return "https://example.com/auth"

    async def exchange_code(self, code):
        return {}

    async def get_user_info(self, access_token):
        return {}

    async def refresh_token(self, refresh_token):
        return {}


class TestProviderBase:
    def test_validate_config_reports_missing_settings_and_credentials(self):
        provider = _MinimalProvider(ProviderConfig(name="p"))
        errors = provider.validate_config()
        assert any("client_id" in e for e in errors)
        assert any("redirect_uri" in e for e in errors)
        assert any("client_secret" in e for e in errors)

    def test_validate_config_passes_when_complete(self):
        cfg = ProviderConfig(
            name="p",
            settings={"client_id": "id", "redirect_uri": "https://app/cb"},
            credentials={"client_secret": "secret"},
        )
        assert _MinimalProvider(cfg).validate_config() == []

    def test_parse_config_maps_settings_and_credentials(self):
        cfg = ProviderConfig(
            name="p",
            settings={
                "client_id": "cid",
                "redirect_uri": "https://app/cb",
                "auth_url": "https://idp/auth",
                "scopes": ["openid"],
                "tenant_id": "t1",
            },
            credentials={"client_secret": "s"},
        )
        auth = _MinimalProvider(cfg).parse_config()
        assert auth.client_id == "cid"
        assert auth.client_secret == "s"
        assert auth.scopes == ["openid"]
        assert auth.tenant_id == "t1"

    def test_initialize_raises_on_invalid_config(self):
        provider = _MinimalProvider(ProviderConfig(name="p"))
        with pytest.raises(ValueError, match="Auth config invalid"):
            asyncio.run(provider.initialize())

    def test_initialize_passes_on_valid_config(self):
        cfg = ProviderConfig(
            name="p",
            settings={"client_id": "id", "redirect_uri": "https://app/cb"},
            credentials={"client_secret": "s"},
        )
        assert asyncio.run(_MinimalProvider(cfg).initialize()) is True

    def test_health_check_reports_healthy(self):
        provider = _MinimalProvider(ProviderConfig(name="p"))
        result = asyncio.run(provider.health_check())
        assert result["healthy"] is True

    def test_shutdown_clears_client(self):
        provider = _MinimalProvider(ProviderConfig(name="p"))
        provider._client = object()
        asyncio.run(provider.shutdown())
        assert provider._client is None


class TestProviderRegistry:
    def test_register_get_and_list(self):
        registry = ProviderRegistry()
        registry.register(ProviderType.AUTH, "test-minimal", _MinimalProvider)
        assert registry.get(ProviderType.AUTH, "test-minimal") is _MinimalProvider
        assert registry.get(ProviderType.AUTH, "nope") is None
        listed = registry.list_providers(ProviderType.AUTH)
        assert any(p["name"] == "test-minimal" for p in listed)
        assert registry.list_providers(ProviderType.STORAGE) == []


# ---------------------------------------------------------------------------
# auth.py
# ---------------------------------------------------------------------------


class TestAuthConfigDefaults:
    def test_default_scopes_applied(self):
        cfg = AuthConfig()
        assert cfg.scopes == ["openid", "profile", "email"]

    def test_explicit_scopes_kept(self):
        cfg = AuthConfig(scopes=["email"])
        assert cfg.scopes == ["email"]


class TestOAuth2Flow:
    def _provider(self):
        cfg = ProviderConfig(
            name="oauth",
            settings={
                "client_id": "cid",
                "redirect_uri": "https://app/cb",
                "auth_url": "https://idp/auth",
                "scopes": ["openid", "email"],
            },
            credentials={"client_secret": "s"},
        )
        from ucies.providers.auth import OAuth2Provider

        class ConcreteOAuth2(OAuth2Provider):
            pass

        return ConcreteOAuth2(cfg)

    def test_authorization_url_contains_required_params(self):
        url = self._provider().get_authorization_url("state-xyz", nonce="n-1")
        assert url.startswith("https://idp/auth?")
        assert "client_id=cid" in url
        assert "redirect_uri=https%3A%2F%2Fapp%2Fcb" in url
        assert "scope=openid+email" in url
        assert "response_type=code" in url
        assert "state=state-xyz" in url
        assert "nonce=n-1" in url

    def test_authorization_url_without_nonce(self):
        url = self._provider().get_authorization_url("s")
        assert "nonce" not in url

    def test_stub_token_exchange_and_refresh(self):
        provider = self._provider()
        tokens = asyncio.run(provider.exchange_code("code"))
        assert tokens["token_type"] == "Bearer"
        assert tokens["expires_in"] == 3600
        refreshed = asyncio.run(provider.refresh_token("rt"))
        assert refreshed["token_type"] == "Bearer"

    def test_stub_user_info_shape(self):
        info = asyncio.run(self._provider().get_user_info("tok"))
        assert {"sub", "email", "name"} <= set(info)


class TestVendorDefaults:
    def test_google_defaults_applied(self):
        provider = GoogleAuthProvider(ProviderConfig(name="g"))
        assert provider.config.settings["auth_url"] == (
            "https://accounts.google.com/o/oauth2/v2/auth"
        )
        assert provider.config.settings["scopes"] == ["openid", "profile", "email"]

    def test_google_keeps_explicit_urls(self):
        cfg = ProviderConfig(name="g", settings={"auth_url": "https://custom/auth"})
        provider = GoogleAuthProvider(cfg)
        assert provider.config.settings["auth_url"] == "https://custom/auth"

    def test_github_defaults_applied(self):
        provider = GitHubAuthProvider(ProviderConfig(name="gh"))
        assert provider.config.settings["auth_url"] == ("https://github.com/login/oauth/authorize")
        assert provider.config.settings["scopes"] == ["read:user", "user:email"]

    def test_microsoft_uses_tenant_in_urls(self):
        cfg = ProviderConfig(name="ms", settings={"tenant_id": "acme"})
        provider = MicrosoftAuthProvider(cfg)
        assert "/acme/oauth2/v2.0/authorize" in provider.config.settings["auth_url"]
        assert "/acme/oauth2/v2.0/token" in provider.config.settings["token_url"]

    def test_microsoft_defaults_to_common_tenant(self):
        provider = MicrosoftAuthProvider(ProviderConfig(name="ms"))
        assert "/common/oauth2/v2.0/authorize" in provider.config.settings["auth_url"]

    def test_oidc_requires_issuer(self):
        with pytest.raises(ValueError, match="issuer"):
            OIDCAuthProvider(ProviderConfig(name="oidc"))

    def test_oidc_accepts_issuer(self):
        provider = OIDCAuthProvider(
            ProviderConfig(name="oidc", settings={"issuer": "https://idp.example"})
        )
        assert provider.config.settings["issuer"] == "https://idp.example"


class TestSAMLProvider:
    def _provider(self):
        cfg = ProviderConfig(
            name="saml",
            settings={
                "entity_id": "sp",
                "acs_url": "https://app/acs",
                "idp_sso_url": "https://idp/sso",
                "idp_cert": "cert",
            },
            credentials={"sp_private_key": "key"},
        )
        return SAMLAuthProvider(cfg)

    def test_required_fields(self):
        provider = self._provider()
        assert provider.provider_type == ProviderType.AUTH
        assert "idp_cert" in provider.required_settings
        assert provider.required_credentials == ["sp_private_key"]

    def test_schemas_expose_required_keys(self):
        provider = self._provider()
        assert provider.settings_schema["required"] == [
            "entity_id",
            "acs_url",
            "idp_sso_url",
            "idp_cert",
        ]
        assert provider.credentials_schema["required"] == ["sp_private_key"]

    def test_authorization_url_uses_relay_state(self):
        url = self._provider().get_authorization_url("relay-1")
        assert url.startswith("https://idp/sso?SAMLRequest=")
        assert "RelayState=relay-1" in url

    def test_validate_config_complete(self):
        assert self._provider().validate_config() == []

    def test_exchange_returns_session_stub(self):
        result = asyncio.run(self._provider().exchange_code("saml-response"))
        assert "session_index" in result

    def test_refresh_not_supported(self):
        with pytest.raises(NotImplementedError, match="SAML"):
            asyncio.run(self._provider().refresh_token("rt"))


class TestLDAPProvider:
    def _provider(self):
        cfg = ProviderConfig(
            name="ldap",
            settings={
                "server_uri": "ldaps://dc.example",
                "bind_dn": "cn=svc,dc=example",
                "base_dn": "dc=example,dc=com",
                "user_filter": "(sAMAccountName={username})",
            },
            credentials={"bind_password": "pw"},
        )
        return LDAPAuthProvider(cfg)

    def test_required_fields(self):
        provider = self._provider()
        assert provider.required_settings == [
            "server_uri",
            "bind_dn",
            "base_dn",
            "user_filter",
        ]
        assert provider.required_credentials == ["bind_password"]
        assert provider.validate_config() == []

    def test_oauth_flow_not_supported(self):
        provider = self._provider()
        with pytest.raises(NotImplementedError, match="LDAP"):
            provider.get_authorization_url("state")
        with pytest.raises(NotImplementedError, match="LDAP"):
            asyncio.run(provider.exchange_code("code"))
        with pytest.raises(NotImplementedError, match="LDAP"):
            asyncio.run(provider.refresh_token("rt"))

    def test_get_user_info_returns_dn_shape(self):
        info = asyncio.run(self._provider().get_user_info("uid=1,dc=example"))
        assert info["dn"] == "uid=1,dc=example"


class TestCustomAuthProvider:
    def _provider(self, custom_params=None):
        settings = {
            "client_id": "cid",
            "redirect_uri": "https://app/cb",
            "auth_url": "https://custom/auth",
            "token_url": "https://custom/token",
            "userinfo_url": "https://custom/userinfo",
            "scopes": ["email"],
        }
        if custom_params:
            settings["custom_params"] = custom_params
        cfg = ProviderConfig(name="custom", settings=settings, credentials={"client_secret": "s"})
        return CustomAuthProvider(cfg)

    def test_required_fields_and_validation(self):
        provider = self._provider()
        assert provider.required_settings == [
            "auth_url",
            "token_url",
            "userinfo_url",
        ]
        assert provider.validate_config() == []

    def test_authorization_url_merges_custom_params(self):
        url = self._provider({"prompt": "consent"}).get_authorization_url("st-1")
        assert "client_id=cid" in url
        assert "prompt=consent" in url
        assert "scope=email" in url

    def test_stub_flows(self):
        provider = self._provider()
        tokens = asyncio.run(provider.exchange_code("c"))
        assert "access_token" in tokens
        assert asyncio.run(provider.get_user_info("t")) == {"sub": "custom_user"}
        refreshed = asyncio.run(provider.refresh_token("rt"))
        assert "access_token" in refreshed
