"""Tests for UJIS integration API routes (ISS-021 stub).

Routes covered: POST /ujis/publish, POST /ujis/subscribe,
GET /ujis/client/status, POST /ujis/client/configure.

The routes operate on the module-global UJIS client singleton
(``ucies.ujis_stub``), not the interface mock, so these tests reset the
singleton to a known stub client after each test (fixture ``restore_ujis``)
to keep them deterministic and order-independent. The A5-gated configure
route is also covered in depth by test_authority_fail_closed.py.
"""

import pytest
from fastapi.testclient import TestClient

from ucies import ujis_stub

AUTH = {"X-Caller-Identity": "test-user@example.com"}
A5 = {"X-Caller-Identity": "sovereign@example.com", "X-Authority-Level": "5"}


@pytest.fixture(autouse=True)
def restore_ujis():
    """Reset the global UJIS client to the default stub after each test."""
    yield
    ujis_stub.set_ujis_client(ujis_stub.UJISClient())


# --- POST /ujis/publish ---


def test_publish_success(client_with_mock: TestClient):
    r = client_with_mock.post(
        "/ujis/publish",
        json={"topic": "events.test", "payload": {"k": "v"}},
        headers=AUTH,
    )
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    assert "events.test" in body["message"]
    assert body["topic"] == "events.test"
    assert body["message_id"].startswith("UJIS-MSG-")
    assert body["published_at"] is not None


def test_publish_missing_topic(client_with_mock: TestClient):
    r = client_with_mock.post(
        "/ujis/publish", json={"payload": {"k": "v"}}, headers=AUTH
    )
    assert r.status_code == 422


def test_publish_missing_caller_identity(client_with_mock: TestClient):
    r = client_with_mock.post(
        "/ujis/publish",
        json={"topic": "t", "payload": {}},
    )
    assert r.status_code == 401


# --- POST /ujis/subscribe ---


def test_subscribe_success(client_with_mock: TestClient):
    r = client_with_mock.post(
        "/ujis/subscribe",
        json={"topic": "events.test", "callback_url": "https://example.com/hook"},
        headers=AUTH,
    )
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    assert body["topic"] == "events.test"
    assert body["callback_url"] == "https://example.com/hook"
    assert body["subscription_id"].startswith("UJIS-SUB-")
    assert body["created_at"] is not None


def test_subscribe_missing_callback_url(client_with_mock: TestClient):
    r = client_with_mock.post(
        "/ujis/subscribe", json={"topic": "t"}, headers=AUTH
    )
    assert r.status_code == 422


def test_subscribe_missing_caller_identity(client_with_mock: TestClient):
    r = client_with_mock.post(
        "/ujis/subscribe",
        json={"topic": "t", "callback_url": "https://example.com/hook"},
    )
    assert r.status_code == 401


# --- GET /ujis/client/status ---


def test_client_status_stub_mode(client_with_mock: TestClient):
    r = client_with_mock.get("/ujis/client/status", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["mode"] == "stub"
    assert body["api_key_configured"] is False
    assert "ISS-021" in body["stub_warning"]


def test_client_status_production_mode(client_with_mock: TestClient):
    ujis_stub.set_ujis_client(
        ujis_stub.UJISClient(endpoint="https://ujis.example.com", api_key="real-key")
    )
    r = client_with_mock.get("/ujis/client/status", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["mode"] == "production"
    assert body["endpoint"] == "https://ujis.example.com"
    assert body["api_key_configured"] is True


def test_client_status_missing_caller_identity(client_with_mock: TestClient):
    r = client_with_mock.get("/ujis/client/status")
    assert r.status_code == 401


# --- POST /ujis/client/configure (A5+ gated) ---


def test_configure_requires_a5(client_with_mock: TestClient):
    r = client_with_mock.post(
        "/ujis/client/configure",
        params={"endpoint": "https://ujis.example.com", "api_key": "k"},
        headers=AUTH,
    )
    assert r.status_code == 403


def test_configure_success_with_a5(client_with_mock: TestClient):
    r = client_with_mock.post(
        "/ujis/client/configure",
        params={"endpoint": "https://ujis.example.com", "api_key": "real-key"},
        headers=A5,
    )
    assert r.status_code == 200
    body = r.json()
    assert body["message"] == "UJIS client configured"
    assert body["endpoint"] == "https://ujis.example.com"
    assert body["mode"] == "production"
    # The global client must have been replaced.
    assert ujis_stub.get_ujis_client().endpoint == "https://ujis.example.com"


def test_configure_stub_endpoint_reports_stub_mode(client_with_mock: TestClient):
    r = client_with_mock.post(
        "/ujis/client/configure",
        params={"endpoint": "stub://ujis", "api_key": "stub-key"},
        headers=A5,
    )
    assert r.status_code == 200
    assert r.json()["mode"] == "stub"
