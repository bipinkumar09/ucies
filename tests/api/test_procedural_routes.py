"""Tests for procedural memory (MEM-M) API routes.

The procedural route handlers call interface methods
(``procedural_store`` / ``procedural_get`` / ``procedural_query`` /
``procedural_delete``) that are not implemented on the real
``GovernedInterface``, so these tests use the ``client_with_mock`` fixture
and configure the mock's return value.
"""

from datetime import UTC, datetime
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

AUTH = {"X-Caller-Identity": "test-user@example.com"}
TS = datetime(2020, 1, 1, tzinfo=UTC)


def _procedure(procedure_id="P-1"):
    rec = MagicMock()
    rec.procedure_id = procedure_id
    rec.name = "Do the thing"
    rec.description = "A procedure"
    rec.steps = [{"step": 1}, {"step": 2}]
    rec.domain = "finance"
    rec.scope = "global"
    rec.preconditions = ["PRE-1"]
    rec.postconditions = ["POST-1"]
    rec.version = 1
    rec.tags = ["t"]
    rec.created_at = TS
    rec.updated_at = TS
    return rec


def _ok(data, audit_id="A1"):
    return MagicMock(success=True, audit_id=audit_id, data=data)


def _fail(error="nope"):
    return MagicMock(success=False, error=error, audit_id="", data=None)


def _store_payload(procedure_id="P-1"):
    return {
        "procedure_id": procedure_id,
        "name": "Do the thing",
        "description": "A procedure",
        "steps": [{"step": 1}],
        "domain": "finance",
        "scope": "global",
    }


# --- POST /procedural/store ---


def test_store_procedural_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.procedural_store.return_value = _ok(_procedure())
    r = client_with_mock.post("/procedural/store", json=_store_payload(), headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["message"] == "Procedure stored successfully"
    assert body["audit_id"] == "A1"
    assert body["record"]["procedure_id"] == "P-1"
    iface.procedural_store.assert_called_once()


def test_store_procedural_with_domain_scope_context(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.procedural_store.return_value = _ok(_procedure())
    r = client_with_mock.post("/procedural/store", json=_store_payload(), headers=AUTH)
    assert r.status_code == 200
    _, kwargs = iface.procedural_store.call_args
    assert kwargs["context"] == {"domain": "finance", "scope": "global"}


def test_store_procedural_optional_fields(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.procedural_store.return_value = _ok(_procedure())
    payload = {
        **_store_payload("P-2"),
        "preconditions": ["PRE-1"],
        "postconditions": ["POST-1"],
        "version": 3,
        "tags": ["a"],
    }
    r = client_with_mock.post("/procedural/store", json=payload, headers=AUTH)
    assert r.status_code == 200
    _, kwargs = iface.procedural_store.call_args
    assert kwargs["version"] == 3


def test_store_procedural_failure(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.procedural_store.return_value = _fail("store error")
    r = client_with_mock.post("/procedural/store", json=_store_payload(), headers=AUTH)
    assert r.status_code == 400


def test_store_procedural_missing_required(client_with_mock: TestClient):
    r = client_with_mock.post("/procedural/store", json={"procedure_id": "P-9"}, headers=AUTH)
    assert r.status_code == 422


# --- GET /procedural/{procedure_id} ---


def test_get_procedural_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.procedural_get.return_value = _ok(_procedure(), audit_id="A2")
    r = client_with_mock.get("/procedural/P-1", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["message"] == "Procedure retrieved successfully"
    assert body["record"]["procedure_id"] == "P-1"


def test_get_procedural_not_found(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.procedural_get.return_value = _fail("not found")
    r = client_with_mock.get("/procedural/MISSING", headers=AUTH)
    assert r.status_code == 404


# --- POST /procedural/query ---


def test_query_procedural_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.procedural_query.return_value = _ok([_procedure("P-1"), _procedure("P-2")])
    r = client_with_mock.post("/procedural/query", json={}, headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 2
    assert len(body["items"]) == 2


def test_query_procedural_with_filters(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.procedural_query.return_value = _ok([])
    r = client_with_mock.post(
        "/procedural/query", json={"domain": "finance", "tags": ["t"]}, headers=AUTH
    )
    assert r.status_code == 200
    _, kwargs = iface.procedural_query.call_args
    assert kwargs["domain"] == "finance"


def test_query_procedural_pagination(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.procedural_query.return_value = _ok([_procedure("P-1")])
    r = client_with_mock.post(
        "/procedural/query", json={"limit": 1, "offset": 1}, headers=AUTH
    )
    body = r.json()
    assert body["has_next"] is True
    assert body["has_prev"] is True
    assert body["page"] == 2


def test_query_procedural_failure(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.procedural_query.return_value = _fail("query error")
    r = client_with_mock.post("/procedural/query", json={}, headers=AUTH)
    assert r.status_code == 400


# --- DELETE /procedural/{procedure_id} ---


def test_delete_procedural_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.procedural_delete.return_value = _ok(_procedure(), audit_id="A3")
    r = client_with_mock.delete("/procedural/P-1", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["message"] == "Procedure deleted successfully"
    assert body["audit_id"] == "A3"


def test_delete_procedural_not_found(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.procedural_delete.return_value = _fail("not found")
    r = client_with_mock.delete("/procedural/MISSING", headers=AUTH)
    assert r.status_code == 404


def test_procedural_routes_missing_caller_identity(client_with_mock: TestClient):
    assert client_with_mock.get("/procedural/P-1").status_code == 401
    assert client_with_mock.delete("/procedural/P-1").status_code == 401
