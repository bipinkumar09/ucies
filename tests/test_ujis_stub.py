"""Tests for UJIS stub to achieve full coverage."""

import warnings
from datetime import UTC, datetime, timedelta

from ucies.ujis_stub import (
    UJISAuthorisationRequest,
    UJISAuthorisationResponse,
    UJISAuthorityLevel,
    UJISClient,
    UJISIdentity,
    get_ujis_client,
    set_ujis_client,
)


class TestUJISAuthorityLevel:
    """Tests for UJISAuthorityLevel enum."""

    def test_all_values(self):
        assert UJISAuthorityLevel.A0_SYSTEM.value == "A0"
        assert UJISAuthorityLevel.A1_DOMAIN.value == "A1"
        assert UJISAuthorityLevel.A2_CAPABILITY.value == "A2"
        assert UJISAuthorityLevel.A3_SERVICE.value == "A3"
        assert UJISAuthorityLevel.A4_RECOMMENDATION.value == "A4"
        assert UJISAuthorityLevel.A5_AUTHORISATION.value == "A5"
        assert UJISAuthorityLevel.A6_EXECUTION.value == "A6"
        assert UJISAuthorityLevel.A7_EVOLUTION.value == "A7"

    def test_str_enum(self):
        assert str(UJISAuthorityLevel.A4_RECOMMENDATION) == "A4"

    def test_all_8_levels(self):
        assert len(UJISAuthorityLevel) == 8


class TestUJISIdentity:
    """Tests for UJISIdentity."""

    def test_create_stub_defaults(self):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            identity = UJISIdentity.create_stub()
            assert len(w) == 1
            assert "stub identity" in str(w[0].message)

        assert identity.subject == "stub-user"
        assert identity.authority_level == UJISAuthorityLevel.A4_RECOMMENDATION
        assert identity.domain == "ujis"
        assert isinstance(identity.issued_at, datetime)
        assert isinstance(identity.expires_at, datetime)
        assert identity.scopes == ["ujis:read", "ujis:write"]
        assert identity.expires_at > identity.issued_at

    def test_create_stub_custom_subject_domain(self):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            identity = UJISIdentity.create_stub(subject="custom-user", domain="custom-domain")
            assert len(w) == 1

        assert identity.subject == "custom-user"
        assert identity.domain == "custom-domain"

    def test_create_manual(self):
        now = datetime.now(UTC)
        identity = UJISIdentity(
            subject="manual",
            authority_level=UJISAuthorityLevel.A1_DOMAIN,
            domain="test",
            issued_at=now,
            expires_at=now + timedelta(days=30),
            scopes=["test:scope"],
        )
        assert identity.subject == "manual"
        assert identity.authority_level == UJISAuthorityLevel.A1_DOMAIN


class TestUJISAuthorisationRequest:
    """Tests for UJISAuthorisationRequest."""

    def test_create(self):
        identity = UJISIdentity.create_stub()
        request = UJISAuthorisationRequest(
            caller_identity=identity,
            resource="knowledge_base",
            action="read",
            context={"domain": "test"},
        )
        assert request.caller_identity == identity
        assert request.resource == "knowledge_base"
        assert request.action == "read"
        assert request.context == {"domain": "test"}


class TestUJISAuthorisationResponse:
    """Tests for UJISAuthorisationResponse."""

    def test_create(self):
        now = datetime.now(UTC)
        response = UJISAuthorisationResponse(
            authorised=True,
            authority_level=UJISAuthorityLevel.A4_RECOMMENDATION,
            reason="Allowed",
            conditions=["condition1"],
            expiry=now,
        )
        assert response.authorised is True
        assert response.authority_level == UJISAuthorityLevel.A4_RECOMMENDATION
        assert response.reason == "Allowed"
        assert response.conditions == ["condition1"]
        assert response.expiry == now


class TestUJISClient:
    """Tests for UJISClient."""

    def test_init_defaults(self):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            client = UJISClient()
            assert len(w) == 1
            assert "stub endpoint" in str(w[0].message)

        assert client.endpoint == "stub://ujis"
        assert client.api_key == "stub-key"

    def test_init_custom(self):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            client = UJISClient(
                endpoint="https://ujis.example.com",
                api_key="stub-real-key",  # euron: ignore-security - test value
            )
            assert len(w) == 1

        assert client.endpoint == "https://ujis.example.com"
        assert client.api_key == "stub-real-key"

    def test_verify_identity(self):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            client = UJISClient()
            identity = client.verify_identity("any-token")
            assert len(w) == 2  # warning from client init + create_stub

        assert isinstance(identity, UJISIdentity)
        assert identity.authority_level == UJISAuthorityLevel.A4_RECOMMENDATION

    def test_request_authorisation_allowed(self):
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            client = UJISClient()
            identity = UJISIdentity.create_stub()
            request = UJISAuthorisationRequest(
                caller_identity=identity,
                resource="test",
                action="read",
                context={},
            )
            response = client.request_authorisation(request)

        assert response.authorised is True
        assert response.authority_level == UJISAuthorityLevel.A4_RECOMMENDATION
        assert "pilot scope A4 ceiling" in response.reason
        assert "Replace with real UJIS" in response.conditions[0]
        assert response.expiry == identity.expires_at

    def test_request_authorisation_denied(self):
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            client = UJISClient()
            identity = UJISIdentity(
                subject="test",
                authority_level=UJISAuthorityLevel.A5_AUTHORISATION,
                domain="test",
                issued_at=datetime.now(UTC),
                expires_at=datetime.now(UTC) + timedelta(days=30),
                scopes=[],
            )
            request = UJISAuthorisationRequest(
                caller_identity=identity,
                resource="test",
                action="execute",
                context={},
            )
            response = client.request_authorisation(request)

        assert response.authorised is False
        assert response.authority_level == UJISAuthorityLevel.A5_AUTHORISATION
        assert "Exceeds pilot authority ceiling" in response.reason

    def test_get_domain_knowledge(self):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            client = UJISClient()
            result = client.get_domain_knowledge("test_domain", "test_scope")
            assert len(w) == 2  # client init warning + method warning
            assert "not implemented" in str(w[1].message)

        assert result == {
            "domain": "test_domain",
            "scope": "test_scope",
            "knowledge": [],
            "stub": True,
        }

    def test_register_knowledge(self):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            client = UJISClient()
            result = client.register_knowledge("test_domain", {"key": "value"})
            assert len(w) == 2  # client init warning + method warning
            assert "not implemented" in str(w[1].message)

        assert result.startswith("UJIS-REG-")
        assert len(result) > 10


class TestGlobalClient:
    """Tests for global client functions."""

    def test_get_ujis_client_creates_stub(self):
        # Reset global
        from ucies import ujis_stub

        ujis_stub._stub_client = None

        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            client = get_ujis_client()
            assert len(w) == 1

        assert isinstance(client, UJISClient)

    def test_get_ujis_client_returns_same(self):
        from ucies import ujis_stub

        ujis_stub._stub_client = None

        client1 = get_ujis_client()
        client2 = get_ujis_client()
        assert client1 is client2

    def test_set_ujis_client(self):
        from ucies import ujis_stub

        ujis_stub._stub_client = None

        custom_client = UJISClient(endpoint="custom://endpoint", api_key="custom")
        set_ujis_client(custom_client)

        client = get_ujis_client()
        assert client is custom_client
        assert client.endpoint == "custom://endpoint"

    def test_set_ujis_client_none(self):
        from ucies import ujis_stub

        ujis_stub._stub_client = None

        set_ujis_client(None)
        # Should create new stub on next get
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            client = get_ujis_client()
            assert len(w) == 1
        assert isinstance(client, UJISClient)
