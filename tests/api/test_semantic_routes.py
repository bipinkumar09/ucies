"""Tests for semantic memory (MEM-D) API routes.

The semantic route handlers call interface methods (``semantic_upsert`` /
``semantic_get`` / ``semantic_query`` / ``semantic_delete``) that are not
implemented on the real ``GovernedInterface``, so these tests use the
``client_with_mock`` fixture and configure the mock's return value.

The upsert route takes ``concept_id`` from both the path and the body and
requires them to match.
"""

from datetime import UTC, datetime
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

AUTH = {"X-Caller-Identity": "test-user@example.com"}
TS = datetime(2020, 1, 1, tzinfo=UTC)


def _concept(concept_id="C-1"):
    rec = MagicMock()
    rec.concept_id = concept_id
    rec.label = "Concept One"
    rec.definition = "A definition"
    rec.domain = "finance"
    rec.scope = "global"
    rec.properties = {"k": "v"}
    rec.relationships = {"rel": ["C-2"]}
    rec.embeddings = [0.1, 0.2]
    rec.tags = ["t"]
    rec.version = 1
    rec.created_at = TS
    rec.updated_at = TS
    return rec


def _ok(data, audit_id="A1"):
    return MagicMock(success=True, audit_id=audit_id, data=data)


def _fail(error="nope"):
    return MagicMock(success=False, error=error, audit_id="", data=None)


def _upsert_payload(concept_id="C-1"):
    return {
        "concept_id": concept_id,
        "label": "Concept One",
        "definition": "A definition",
        "domain": "finance",
        "scope": "global",
    }


# --- PUT /semantic/{concept_id} ---


def test_upsert_semantic_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.semantic_upsert.return_value = _ok(_concept())
    r = client_with_mock.put("/semantic/C-1", json=_upsert_payload(), headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["message"] == "Semantic concept upserted successfully"
    assert body["audit_id"] == "A1"
    assert body["record"]["concept_id"] == "C-1"
    iface.semantic_upsert.assert_called_once()


def test_upsert_semantic_with_domain_scope_context(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.semantic_upsert.return_value = _ok(_concept())
    r = client_with_mock.put(
        "/semantic/C-1", json=_upsert_payload(), headers=AUTH
    )
    assert r.status_code == 200
    _, kwargs = iface.semantic_upsert.call_args
    assert kwargs["context"] == {"domain": "finance", "scope": "global"}


def test_upsert_semantic_id_mismatch(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.semantic_upsert.return_value = _ok(_concept())
    r = client_with_mock.put(
        "/semantic/C-1", json=_upsert_payload("C-OTHER"), headers=AUTH
    )
    assert r.status_code == 400
    assert "Concept ID in path and body must match" in r.json()["detail"]


def test_upsert_semantic_failure(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.semantic_upsert.return_value = _fail("upsert error")
    r = client_with_mock.put("/semantic/C-1", json=_upsert_payload(), headers=AUTH)
    assert r.status_code == 400


def test_upsert_semantic_missing_required(client_with_mock: TestClient):
    r = client_with_mock.put(
        "/semantic/C-1", json={"concept_id": "C-1"}, headers=AUTH
    )
    assert r.status_code == 422


# --- GET /semantic/{concept_id} ---


def test_get_semantic_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.semantic_get.return_value = _ok(_concept(), audit_id="A2")
    r = client_with_mock.get("/semantic/C-1", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["message"] == "Semantic concept retrieved successfully"
    assert body["record"]["concept_id"] == "C-1"


def test_get_semantic_not_found(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.semantic_get.return_value = _fail("not found")
    r = client_with_mock.get("/semantic/MISSING", headers=AUTH)
    assert r.status_code == 404


# --- POST /semantic/query ---


def test_query_semantic_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.semantic_query.return_value = _ok([_concept("C-1"), _concept("C-2")])
    r = client_with_mock.post("/semantic/query", json={}, headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 2
    assert len(body["items"]) == 2


def test_query_semantic_with_filters(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.semantic_query.return_value = _ok([])
    r = client_with_mock.post(
        "/semantic/query",
        json={"domain": "finance", "label_contains": "Concept", "tags": ["t"]},
        headers=AUTH,
    )
    assert r.status_code == 200
    _, kwargs = iface.semantic_query.call_args
    assert kwargs["domain"] == "finance"
    assert kwargs["label_contains"] == "Concept"


def test_query_semantic_pagination(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.semantic_query.return_value = _ok([_concept("C-1")])
    r = client_with_mock.post("/semantic/query", json={"limit": 1, "offset": 3}, headers=AUTH)
    body = r.json()
    assert body["has_next"] is True
    assert body["has_prev"] is True
    assert body["page"] == 4


def test_query_semantic_failure(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.semantic_query.return_value = _fail("query error")
    r = client_with_mock.post("/semantic/query", json={}, headers=AUTH)
    assert r.status_code == 400


# --- DELETE /semantic/{concept_id} ---


def test_delete_semantic_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.semantic_delete.return_value = _ok(_concept(), audit_id="A3")
    r = client_with_mock.delete("/semantic/C-1", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["message"] == "Semantic concept deleted successfully"
    assert body["audit_id"] == "A3"


def test_delete_semantic_not_found(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.semantic_delete.return_value = _fail("not found")
    r = client_with_mock.delete("/semantic/MISSING", headers=AUTH)
    assert r.status_code == 404


def test_semantic_routes_missing_caller_identity(client_with_mock: TestClient):
    assert client_with_mock.get("/semantic/C-1").status_code == 401
    assert client_with_mock.delete("/semantic/C-1").status_code == 401
