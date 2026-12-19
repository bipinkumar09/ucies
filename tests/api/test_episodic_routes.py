"""Tests for episodic memory (MEM-P) API routes.

The episodic route handlers call interface methods
(``episodic_append`` / ``episodic_query``) that are not implemented on the
real ``GovernedInterface``, so these tests use the ``client_with_mock``
fixture and configure the mock's return value for each method. The tests
exercise the route handler logic end to end (status codes, response models,
error branches, pagination) without any network or store dependency.
"""

from datetime import UTC, datetime
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

AUTH = {"X-Caller-Identity": "test-user@example.com"}
TS = datetime(2020, 1, 1, tzinfo=UTC)


def _episode(id="EP-1", session_id="s1", event_type="click"):
    rec = MagicMock()
    rec.id = id
    rec.session_id = session_id
    rec.event_type = event_type
    rec.payload = {"a": 1}
    rec.timestamp = TS
    rec.tags = ["x"]
    rec.domain = "d"
    rec.scope = "sc"
    rec.created_at = TS
    return rec


def _ok(data, audit_id="A1"):
    return MagicMock(success=True, audit_id=audit_id, data=data)


def _fail(error="nope"):
    return MagicMock(success=False, error=error, audit_id="", data=None)


# --- POST /episodic/append ---


def test_append_episodic_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.episodic_append.return_value = _ok(_episode())
    r = client_with_mock.post(
        "/episodic/append",
        json={"id": "EP-1", "session_id": "s1", "event_type": "click", "payload": {"a": 1}},
        headers=AUTH,
    )
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    assert body["message"] == "Episodic record appended successfully"
    assert body["audit_id"] == "A1"
    assert body["record"]["id"] == "EP-1"
    assert body["record"]["event_type"] == "click"
    iface.episodic_append.assert_called_once()


def test_append_episodic_with_domain_scope_context(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.episodic_append.return_value = _ok(_episode())
    r = client_with_mock.post(
        "/episodic/append",
        json={
            "id": "EP-2",
            "session_id": "s1",
            "event_type": "view",
            "payload": {},
            "domain": "finance",
            "scope": "global",
        },
        headers=AUTH,
    )
    assert r.status_code == 200
    # Context dict should carry domain and scope
    _, kwargs = iface.episodic_append.call_args
    assert kwargs["context"] == {"domain": "finance", "scope": "global"}


def test_append_episodic_no_context_when_no_domain_scope(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.episodic_append.return_value = _ok(_episode())
    r = client_with_mock.post(
        "/episodic/append",
        json={"id": "EP-3", "session_id": "s1", "event_type": "x", "payload": {}},
        headers=AUTH,
    )
    assert r.status_code == 200
    _, kwargs = iface.episodic_append.call_args
    assert kwargs["context"] is None


def test_append_episodic_default_timestamp(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.episodic_append.return_value = _ok(_episode())
    r = client_with_mock.post(
        "/episodic/append",
        json={"id": "EP-4", "session_id": "s1", "event_type": "x", "payload": {}},
        headers=AUTH,
    )
    assert r.status_code == 200
    _, kwargs = iface.episodic_append.call_args
    # When no timestamp provided, handler defaults to now(UTC)
    assert kwargs["timestamp"] is not None


def test_append_episodic_failure(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.episodic_append.return_value = _fail("append error")
    r = client_with_mock.post(
        "/episodic/append",
        json={"id": "EP-5", "session_id": "s1", "event_type": "x", "payload": {}},
        headers=AUTH,
    )
    assert r.status_code == 400
    assert r.json()["detail"] == "append error"


def test_append_episodic_missing_caller_identity(client_with_mock: TestClient):
    r = client_with_mock.post(
        "/episodic/append",
        json={"id": "EP-6", "session_id": "s1", "event_type": "x", "payload": {}},
    )
    assert r.status_code == 401


def test_append_episodic_validation_error(client_with_mock: TestClient):
    # Missing required fields
    r = client_with_mock.post("/episodic/append", json={"id": "EP-7"}, headers=AUTH)
    assert r.status_code == 422


# --- POST /episodic/query ---


def test_query_episodic_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.episodic_query.return_value = _ok([_episode("EP-1"), _episode("EP-2")])
    r = client_with_mock.post("/episodic/query", json={"limit": 100, "offset": 0}, headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 2
    assert len(body["items"]) == 2
    assert body["page"] == 1
    assert body["page_size"] == 100
    assert body["has_next"] is False
    assert body["has_prev"] is False


def test_query_episodic_has_next_and_prev(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    # Return exactly `limit` items so has_next is True
    iface.episodic_query.return_value = _ok([_episode("EP-1"), _episode("EP-2")])
    r = client_with_mock.post(
        "/episodic/query", json={"limit": 2, "offset": 5}, headers=AUTH
    )
    assert r.status_code == 200
    body = r.json()
    assert body["has_next"] is True  # len(items) == limit
    assert body["has_prev"] is True  # offset > 0
    assert body["page"] == 3  # 5 // 2 + 1


def test_query_episodic_empty(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.episodic_query.return_value = _ok([])
    r = client_with_mock.post("/episodic/query", json={}, headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 0
    assert body["items"] == []


def test_query_episodic_failure(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.episodic_query.return_value = _fail("query error")
    r = client_with_mock.post("/episodic/query", json={}, headers=AUTH)
    assert r.status_code == 400


# --- GET /episodic/{episode_id} ---


def test_get_episodic_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.episodic_query.return_value = _ok([_episode("EP-1")], audit_id="A9")
    r = client_with_mock.get("/episodic/EP-1", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["record"]["id"] == "EP-1"
    assert body["audit_id"] == "A9"


def test_get_episodic_not_found(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.episodic_query.return_value = _ok([_episode("EP-OTHER")])
    r = client_with_mock.get("/episodic/EP-MISSING", headers=AUTH)
    assert r.status_code == 404


def test_get_episodic_query_failure(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.episodic_query.return_value = _fail("boom")
    r = client_with_mock.get("/episodic/EP-1", headers=AUTH)
    assert r.status_code == 400


def test_get_episodic_missing_caller_identity(client_with_mock: TestClient):
    r = client_with_mock.get("/episodic/EP-1")
    assert r.status_code == 401
