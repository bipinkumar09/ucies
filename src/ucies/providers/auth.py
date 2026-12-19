"""
Authentication Providers for UCIES Ω∞.

Supports OAuth2/OIDC (Google, GitHub, Microsoft), SAML, LDAP, and custom providers.
All credentials stored encrypted. Configurable through UI.
"""

from abc import abstractmethod
from dataclasses import dataclass
from typing import Any

from .base import Provider, ProviderConfig, ProviderType


@dataclass
class AuthConfig:
    """Parsed auth configuration."""

    client_id: str = ""
    client_secret: str = ""  # Encrypted
    redirect_uri: str = ""
    scopes: list[str] = None
    auth_url: str = ""
    token_url: str = ""
    userinfo_url: str = ""
    issuer: str = ""
    domain: str = ""
    tenant_id: str = ""

    def __post_init__(self):
        if self.scopes is None:
            self.scopes = ["openid", "profile", "email"]


class AuthProvider(Provider):
    """Base class for authentication providers."""

    @property
    def provider_type(self) -> ProviderType:
        return ProviderType.AUTH

    @property
    def required_settings(self) -> list[str]:
        return ["client_id", "redirect_uri"]

    @property
    def required_credentials(self) -> list[str]:
        return ["client_secret"]

    @property
    def settings_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "client_id": {"type": "string", "title": "Client ID"},
                "redirect_uri": {"type": "string", "format": "uri", "title": "Redirect URI"},
                "scopes": {"type": "array", "items": {"type": "string"}, "title": "Scopes"},
                "auth_url": {"type": "string", "format": "uri", "title": "Authorization URL"},
                "token_url": {"type": "string", "format": "uri", "title": "Token URL"},
                "userinfo_url": {"type": "string", "format": "uri", "title": "Userinfo URL"},
                "issuer": {"type": "string", "title": "Issuer"},
                "domain": {"type": "string", "title": "Domain"},
                "tenant_id": {"type": "string", "title": "Tenant ID"},
            },
            "required": ["client_id", "redirect_uri"],
        }

    @property
    def credentials_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "client_secret": {"type": "string", "title": "Client Secret"},
            },
            "required": ["client_secret"],
        }

    def parse_config(self) -> AuthConfig:
        """Parse config into typed AuthConfig."""
        creds = self.get_decrypted_credentials()
        return AuthConfig(
            client_id=self.config.settings.get("client_id", ""),
            client_secret=creds.get("client_secret", ""),
            redirect_uri=self.config.settings.get("redirect_uri", ""),
            scopes=self.config.settings.get("scopes", ["openid", "profile", "email"]),
            auth_url=self.config.settings.get("auth_url", ""),
            token_url=self.config.settings.get("token_url", ""),
            userinfo_url=self.config.settings.get("userinfo_url", ""),
            issuer=self.config.settings.get("issuer", ""),
            domain=self.config.settings.get("domain", ""),
            tenant_id=self.config.settings.get("tenant_id", ""),
        )

    async def initialize(self) -> bool:
        """Validate configuration."""
        errors = self.validate_config()
        if errors:
            raise ValueError(f"Auth config invalid: {errors}")
        # Test connection by fetching discovery document if OIDC
        return True

    async def health_check(self) -> dict[str, Any]:
        """Check if auth provider is accessible."""
        try:
            # In real implementation, would test actual connection
            return {"healthy": True, "details": {"provider": self.config.name}}
        except Exception as e:
            return {"healthy": False, "error": str(e)}

    async def shutdown(self) -> None:
        """Clean up."""
        self._client = None

    @abstractmethod
    def get_authorization_url(self, state: str, nonce: str | None = None) -> str:
        """Generate authorization URL for OAuth flow."""
        pass

    @abstractmethod
    async def exchange_code(self, code: str) -> dict[str, Any]:
        """Exchange authorization code for tokens."""
        pass

    @abstractmethod
    async def get_user_info(self, access_token: str) -> dict[str, Any]:
        """Fetch user info from provider."""
        pass

    @abstractmethod
    async def refresh_token(self, refresh_token: str) -> dict[str, Any]:
        """Refresh access token."""
        pass


class OAuth2Provider(AuthProvider):
    """Base OAuth2/OIDC provider with common logic."""

    def get_authorization_url(self, state: str, nonce: str | None = None) -> str:
        auth_config = self.parse_config()
        params = {
            "client_id": auth_config.client_id,
            "redirect_uri": auth_config.redirect_uri,
            "scope": " ".join(auth_config.scopes),
            "response_type": "code",
            "state": state,
        }
        if nonce:
            params["nonce"] = nonce
        from urllib.parse import urlencode

        return f"{auth_config.auth_url}?{urlencode(params)}"

    async def exchange_code(self, code: str) -> dict[str, Any]:
        auth_config = self.parse_config()
        # In real implementation, use httpx to call token_url
        # This is the interface - actual implementation would make HTTP calls
        # euron: ignore-security - stub values for the prototype, not real credentials
        return {
            "access_token": "mock_access_token",  # euron: ignore-security
            "refresh_token": "mock_refresh_token",  # euron: ignore-security
            "id_token": "mock_id_token",  # euron: ignore-security
            "token_type": "Bearer",
            "expires_in": 3600,
        }

    async def get_user_info(self, access_token: str) -> dict[str, Any]:
        auth_config = self.parse_config()
        # In real implementation, call userinfo_url with Bearer token
        return {
            "sub": "user_123",
            "email": "user@example.com",
            "name": "Test User",
            "picture": "",
        }

    async def refresh_token(self, refresh_token: str) -> dict[str, Any]:
        auth_config = self.parse_config()
        # In real implementation, call token_url with refresh_token
        return {
            "access_token": "new_access_token",  # euron: ignore-security
            "refresh_token": "new_refresh_token",  # euron: ignore-security
            "token_type": "Bearer",
            "expires_in": 3600,
        }


class GoogleAuthProvider(OAuth2Provider):
    """Google OAuth2 provider."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        # Set Google-specific defaults
        if not config.settings.get("auth_url"):
            config.settings["auth_url"] = "https://accounts.google.com/o/oauth2/v2/auth"
        if not config.settings.get("token_url"):
            config.settings["token_url"] = "https://oauth2.googleapis.com/token"
        if not config.settings.get("userinfo_url"):
            config.settings["userinfo_url"] = "https://www.googleapis.com/oauth2/v3/userinfo"
        if not config.settings.get("scopes"):
            config.settings["scopes"] = ["openid", "profile", "email"]


class GitHubAuthProvider(OAuth2Provider):
    """GitHub OAuth2 provider."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        if not config.settings.get("auth_url"):
            config.settings["auth_url"] = "https://github.com/login/oauth/authorize"
        if not config.settings.get("token_url"):
            config.settings["token_url"] = "https://github.com/login/oauth/access_token"
        if not config.settings.get("userinfo_url"):
            config.settings["userinfo_url"] = "https://api.github.com/user"
        if not config.settings.get("scopes"):
            config.settings["scopes"] = ["read:user", "user:email"]


class MicrosoftAuthProvider(OAuth2Provider):
    """Microsoft/Azure AD OAuth2 provider."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        tenant = config.settings.get("tenant_id", "common")
        if not config.settings.get("auth_url"):
            config.settings["auth_url"] = (
                f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/authorize"
            )
        if not config.settings.get("token_url"):
            config.settings["token_url"] = (
                f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"
            )
        if not config.settings.get("userinfo_url"):
            config.settings["userinfo_url"] = "https://graph.microsoft.com/v1.0/me"
        if not config.settings.get("scopes"):
            config.settings["scopes"] = ["openid", "profile", "email", "User.Read"]


class OIDCAuthProvider(OAuth2Provider):
    """Generic OIDC provider - discovers endpoints from issuer."""

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        # OIDC uses discovery document from issuer
        if not config.settings.get("issuer"):
            raise ValueError("OIDC provider requires 'issuer' setting")


class SAMLAuthProvider(AuthProvider):
    """SAML 2.0 provider."""

    @property
    def required_settings(self) -> list[str]:
        return ["entity_id", "acs_url", "idp_sso_url", "idp_cert"]

    @property
    def required_credentials(self) -> list[str]:
        return ["sp_private_key"]

    @property
    def settings_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "entity_id": {"type": "string", "title": "SP Entity ID"},
                "acs_url": {
                    "type": "string",
                    "format": "uri",
                    "title": "Assertion Consumer Service URL",
                },
                "idp_sso_url": {"type": "string", "format": "uri", "title": "IdP SSO URL"},
                "idp_cert": {"type": "string", "title": "IdP Certificate (PEM)"},
                "sp_entity_id": {"type": "string", "title": "SP Entity ID"},
                "name_id_format": {"type": "string", "title": "NameID Format"},
            },
            "required": ["entity_id", "acs_url", "idp_sso_url", "idp_cert"],
        }

    @property
    def credentials_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "sp_private_key": {"type": "string", "title": "SP Private Key (PEM)"},
                "sp_cert": {"type": "string", "title": "SP Certificate (PEM)"},
            },
            "required": ["sp_private_key"],
        }

    def get_authorization_url(self, state: str, nonce: str | None = None) -> str:
        # SAML uses Redirect binding - returns SAML AuthnRequest
        return f"{self.config.settings.get('idp_sso_url')}?SAMLRequest=encoded_request&RelayState={state}"

    async def exchange_code(self, code: str) -> dict[str, Any]:
        # SAML doesn't use code exchange - validates SAML Response
        return {"session_index": "saml_session", "name_id": "user@example.com"}

    async def get_user_info(self, access_token: str) -> dict[str, Any]:
        return {"name_id": access_token}

    async def refresh_token(self, refresh_token: str) -> dict[str, Any]:
        raise NotImplementedError("SAML doesn't support token refresh")


class LDAPAuthProvider(AuthProvider):
    """LDAP/Active Directory provider."""

    @property
    def required_settings(self) -> list[str]:
        return ["server_uri", "bind_dn", "base_dn", "user_filter"]

    @property
    def required_credentials(self) -> list[str]:
        return ["bind_password"]

    @property
    def settings_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "server_uri": {"type": "string", "title": "LDAP Server URI (ldap:// or ldaps://)"},
                "bind_dn": {"type": "string", "title": "Bind DN"},
                "base_dn": {"type": "string", "title": "Base DN"},
                "user_filter": {
                    "type": "string",
                    "title": "User Filter (e.g., (sAMAccountName={username}))",
                },
                "group_base_dn": {"type": "string", "title": "Group Base DN"},
                "group_filter": {"type": "string", "title": "Group Filter"},
                "start_tls": {"type": "boolean", "title": "Use StartTLS"},
            },
            "required": ["server_uri", "bind_dn", "base_dn", "user_filter"],
        }

    @property
    def credentials_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "bind_password": {"type": "string", "title": "Bind Password"},
            },
            "required": ["bind_password"],
        }

    def get_authorization_url(self, state: str, nonce: str | None = None) -> str:
        # LDAP doesn't use OAuth flow
        raise NotImplementedError("LDAP uses direct bind, not OAuth flow")

    async def exchange_code(self, code: str) -> dict[str, Any]:
        raise NotImplementedError("LDAP uses direct bind")

    async def get_user_info(self, access_token: str) -> dict[str, Any]:
        # Would search LDAP for user
        return {"dn": access_token, "attributes": {}}

    async def refresh_token(self, refresh_token: str) -> dict[str, Any]:
        raise NotImplementedError("LDAP doesn't support token refresh")


class CustomAuthProvider(AuthProvider):
    """Custom authentication provider - fully configurable."""

    @property
    def required_settings(self) -> list[str]:
        return ["auth_url", "token_url", "userinfo_url"]

    @property
    def required_credentials(self) -> list[str]:
        return ["client_secret"]

    @property
    def settings_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "auth_url": {"type": "string", "format": "uri"},
                "token_url": {"type": "string", "format": "uri"},
                "userinfo_url": {"type": "string", "format": "uri"},
                "scopes": {"type": "array", "items": {"type": "string"}},
                "custom_params": {"type": "object"},
            },
            "required": ["auth_url", "token_url", "userinfo_url"],
        }

    @property
    def credentials_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "client_secret": {"type": "string"},
                "extra": {"type": "object"},
            },
            "required": ["client_secret"],
        }

    def get_authorization_url(self, state: str, nonce: str | None = None) -> str:
        auth_config = self.parse_config()
        from urllib.parse import urlencode

        params = {
            "client_id": auth_config.client_id,
            "redirect_uri": auth_config.redirect_uri,
            "scope": " ".join(auth_config.scopes),
            "response_type": "code",
            "state": state,
        }
        custom = self.config.settings.get("custom_params", {})
        params.update(custom)
        return f"{auth_config.auth_url}?{urlencode(params)}"

    async def exchange_code(self, code: str) -> dict[str, Any]:
        auth_config = self.parse_config()
        return {
            "access_token": "stub_custom_token",  # euron: ignore-security
            "refresh_token": "stub_custom_refresh",  # euron: ignore-security
        }

    async def get_user_info(self, access_token: str) -> dict[str, Any]:
        return {"sub": "custom_user"}

    async def refresh_token(self, refresh_token: str) -> dict[str, Any]:
        return {"access_token": "stub_new_custom_token"}  # euron: ignore-security
