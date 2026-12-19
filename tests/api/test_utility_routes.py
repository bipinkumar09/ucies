"""Tests for utility memory (MEM-U) API routes.

The utility route handlers call interface methods (``utility_store`` /
``utility_get`` / ``utility_query`` / ``utility_delete``) that are not
implemented on the real ``GovernedInterface``, so these tests use the
``client_with_mock`` fixture and configure the mock's return value.

The store route takes ``key`` from both the path and the body and requires
them to match.
"""

from datetime import UTC, datetime
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

AUTH = {"X-Caller-Identity": "test-user@example.com"}
TS = datetime(2020, 1, 1, tzinfo=UTC)


def _utility(key="u1"):
    rec = MagicMock()
    rec.key = key
    rec.value = {"data": 1}
    rec.domain = "finance"
    rec.scope = "global"
    rec.metadata = {"m": 1}
    rec.tags = ["t"]
    rec.created_at = TS
    rec.updated_at = TS
    rec.expires_at = None
    return rec


def _ok(data, audit_id="A1"):
    return MagicMock(success=True, audit_id=audit_id, data=data)


def _fail(error="nope"):
    return MagicMock(success=False, error=error, audit_id="", data=None)


def _store_payload(key="u1"):
    return {"key": key, "value": {"data": 1}, "domain": "finance", "scope": "global"}


# --- PUT /utility/{key} ---


def test_store_utility_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.utility_store.return_value = _ok(_utility())
    r = client_with_mock.put("/utility/u1", json=_store_payload(), headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["message"] == "Utility value stored successfully"
    assert body["audit_id"] == "A1"
    assert body["record"]["key"] == "u1"
    iface.utility_store.assert_called_once()


def test_store_utility_with_domain_scope_context(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.utility_store.return_value = _ok(_utility())
    r = client_with_mock.put("/utility/u1", json=_store_payload(), headers=AUTH)
    assert r.status_code == 200
    _, kwargs = iface.utility_store.call_args
    assert kwargs["context"] == {"domain": "finance", "scope": "global"}


def test_store_utility_with_ttl(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.utility_store.return_value = _ok(_utility())
    payload = {**_store_payload(), "ttl_seconds": 3600}
    r = client_with_mock.put("/utility/u1", json=payload, headers=AUTH)
    assert r.status_code == 200
    _, kwargs = iface.utility_store.call_args
    assert kwargs["ttl_seconds"] == 3600


def test_store_utility_key_mismatch(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.utility_store.return_value = _ok(_utility())
    r = client_with_mock.put("/utility/u1", json=_store_payload("OTHER"), headers=AUTH)
    assert r.status_code == 400
    assert "Key in path and body must match" in r.json()["detail"]


def test_store_utility_failure(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.utility_store.return_value = _fail("store error")
    r = client_with_mock.put("/utility/u1", json=_store_payload(), headers=AUTH)
    assert r.status_code == 400


def test_store_utility_missing_required(client_with_mock: TestClient):
    r = client_with_mock.put("/utility/u1", json={"key": "u1"}, headers=AUTH)
    assert r.status_code == 422


# --- GET /utility/{key} ---


def test_get_utility_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.utility_get.return_value = _ok(_utility(), audit_id="A2")
    r = client_with_mock.get("/utility/u1", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["message"] == "Utility value retrieved successfully"
    assert body["record"]["key"] == "u1"


def test_get_utility_not_found(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.utility_get.return_value = _fail("not found")
    r = client_with_mock.get("/utility/MISSING", headers=AUTH)
    assert r.status_code == 404


# --- POST /utility/query ---


def test_query_utility_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.utility_query.return_value = _ok([_utility("u1"), _utility("u2")])
    r = client_with_mock.post("/utility/query", json={}, headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 2
    assert len(body["items"]) == 2


def test_query_utility_with_filters(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.utility_query.return_value = _ok([])
    r = client_with_mock.post(
        "/utility/query", json={"domain": "finance", "tags": ["t"]}, headers=AUTH
    )
    assert r.status_code == 200
    _, kwargs = iface.utility_query.call_args
    assert kwargs["domain"] == "finance"


def test_query_utility_pagination(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.utility_query.return_value = _ok([_utility("u1")])
    r = client_with_mock.post("/utility/query", json={"limit": 1, "offset": 4}, headers=AUTH)
    body = r.json()
    assert body["has_next"] is True
    assert body["has_prev"] is True
    assert body["page"] == 5


def test_query_utility_failure(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.utility_query.return_value = _fail("query error")
    r = client_with_mock.post("/utility/query", json={}, headers=AUTH)
    assert r.status_code == 400


# --- DELETE /utility/{key} ---


def test_delete_utility_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.utility_delete.return_value = _ok(_utility(), audit_id="A3")
    r = client_with_mock.delete("/utility/u1", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["message"] == "Utility value deleted successfully"
    assert body["audit_id"] == "A3"


def test_delete_utility_not_found(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.utility_delete.return_value = _fail("not found")
    r = client_with_mock.delete("/utility/MISSING", headers=AUTH)
    assert r.status_code == 404


def test_utility_routes_missing_caller_identity(client_with_mock: TestClient):
    assert client_with_mock.get("/utility/u1").status_code == 401
    assert client_with_mock.delete("/utility/u1").status_code == 401
