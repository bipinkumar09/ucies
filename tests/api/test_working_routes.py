"""Tests for working memory (MEM-W) API routes.

The working-memory route handlers call interface methods
(``working_put`` / ``working_get`` / ``working_delete`` /
``working_get_session`` / ``working_clear_session``) that are not all
implemented on the real ``GovernedInterface``, so these tests use the
``client_with_mock`` fixture and configure the mock's return value.

Working-memory routes take ``session_id`` and ``key`` from the URL path.
"""

from unittest.mock import MagicMock

from fastapi.testclient import TestClient

AUTH = {"X-Caller-Identity": "test-user@example.com"}


def _ok(data, audit_id="A1"):
    return MagicMock(success=True, audit_id=audit_id, data=data)


def _fail(error="nope"):
    return MagicMock(success=False, error=error, audit_id="", data=None)


# --- PUT /working/{session_id}/{key} ---


def test_put_working_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.working_put.return_value = _ok(None)
    r = client_with_mock.put(
        "/working/s1/mykey",
        json={"session_id": "s1", "key": "mykey", "data": {"value": 42}},
        headers=AUTH,
    )
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    assert body["session_id"] == "s1"
    assert body["key"] == "mykey"
    assert body["data"] == {"value": 42}
    assert body["audit_id"] == "A1"
    iface.working_put.assert_called_once()


def test_put_working_with_domain_scope_context(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.working_put.return_value = _ok(None)
    r = client_with_mock.put(
        "/working/s1/k",
        json={
            "session_id": "s1",
            "key": "k",
            "data": {"x": 1},
            "domain": "finance",
            "scope": "global",
        },
        headers=AUTH,
    )
    assert r.status_code == 200
    _, kwargs = iface.working_put.call_args
    assert kwargs["context"] == {"domain": "finance", "scope": "global"}


def test_put_working_session_id_mismatch(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.working_put.return_value = _ok(None)
    r = client_with_mock.put(
        "/working/s1/k",
        json={"session_id": "OTHER", "key": "k", "data": {}},
        headers=AUTH,
    )
    assert r.status_code == 400
    assert "Session ID in path and body must match" in r.json()["detail"]


def test_put_working_key_mismatch(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.working_put.return_value = _ok(None)
    r = client_with_mock.put(
        "/working/s1/k",
        json={"session_id": "s1", "key": "OTHER", "data": {}},
        headers=AUTH,
    )
    assert r.status_code == 400
    assert "Key in path and body must match" in r.json()["detail"]


def test_put_working_failure(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.working_put.return_value = _fail("put error")
    r = client_with_mock.put(
        "/working/s1/k",
        json={"session_id": "s1", "key": "k", "data": {}},
        headers=AUTH,
    )
    assert r.status_code == 400
    assert r.json()["detail"] == "put error"


def test_put_working_missing_caller_identity(client_with_mock: TestClient):
    r = client_with_mock.put(
        "/working/s1/k",
        json={"session_id": "s1", "key": "k", "data": {}},
    )
    assert r.status_code == 401


# --- GET /working/{session_id}/{key} ---


def test_get_working_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.working_get.return_value = _ok({"value": 7}, audit_id="A2")
    r = client_with_mock.get("/working/s1/mykey", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["session_id"] == "s1"
    assert body["key"] == "mykey"
    assert body["data"] == {"value": 7}
    assert body["audit_id"] == "A2"


def test_get_working_not_found(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.working_get.return_value = _fail("not found")
    r = client_with_mock.get("/working/s1/missing", headers=AUTH)
    assert r.status_code == 404


def test_get_working_missing_caller_identity(client_with_mock: TestClient):
    r = client_with_mock.get("/working/s1/k")
    assert r.status_code == 401


# --- DELETE /working/{session_id}/{key} ---


def test_delete_working_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.working_delete.return_value = _ok(None, audit_id="A3")
    r = client_with_mock.delete("/working/s1/mykey", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["session_id"] == "s1"
    assert body["key"] == "mykey"
    assert body["deleted"] is True
    assert body["audit_id"] == "A3"


def test_delete_working_not_found(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.working_delete.return_value = _fail("not found")
    r = client_with_mock.delete("/working/s1/missing", headers=AUTH)
    assert r.status_code == 404


# --- GET /working/{session_id} (session) ---


def test_get_session_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.working_get_session.return_value = _ok({"k1": {"v": 1}, "k2": {"v": 2}}, audit_id="A4")
    r = client_with_mock.get("/working/s1", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["session_id"] == "s1"
    assert body["items"] == {"k1": {"v": 1}, "k2": {"v": 2}}


def test_get_session_not_found(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.working_get_session.return_value = _fail("no session")
    r = client_with_mock.get("/working/nope", headers=AUTH)
    assert r.status_code == 404


# --- DELETE /working/{session_id} (clear session) ---


def test_clear_session_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.working_clear_session.return_value = _ok(None, audit_id="A5")
    r = client_with_mock.delete("/working/s1", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["session_id"] == "s1"
    assert body["key"] == "*"
    assert body["deleted"] is True
    assert body["audit_id"] == "A5"


def test_clear_session_not_found(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.working_clear_session.return_value = _fail("no session")
    r = client_with_mock.delete("/working/nope", headers=AUTH)
    assert r.status_code == 404


def test_clear_session_missing_caller_identity(client_with_mock: TestClient):
    r = client_with_mock.delete("/working/s1")
    assert r.status_code == 401
