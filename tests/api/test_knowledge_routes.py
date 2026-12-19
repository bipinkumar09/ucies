"""Tests for knowledge memory (MEM-K) API routes.

The knowledge route handlers call interface methods
(``knowledge_propose`` / ``knowledge_get`` / ``knowledge_query`` /
``knowledge_transition``) that are not implemented on the real
``GovernedInterface``, so these tests use the ``client_with_mock`` fixture
and configure the mock's return value.
"""

from datetime import UTC, datetime
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

AUTH = {"X-Caller-Identity": "test-user@example.com"}
TS = datetime(2020, 1, 1, tzinfo=UTC)


def _knowledge(id="K-1"):
    rec = MagicMock()
    rec.id = id
    rec.content = {"fact": "x"}
    rec.domain = "finance"
    rec.scope = "global"
    rec.state = "CANDIDATE"
    rec.evidence_ids = ["EV-1"]
    rec.confidence = 0.8
    rec.tags = ["t"]
    rec.proposed_by = "alice"
    rec.vetted_by = None
    rec.vetoed_by = None
    rec.veto_reason = None
    rec.created_at = TS
    rec.updated_at = TS
    return rec


def _ok(data, audit_id="A1"):
    return MagicMock(success=True, audit_id=audit_id, data=data)


def _fail(error="nope"):
    return MagicMock(success=False, error=error, audit_id="", data=None)


def _propose_payload(id="K-1"):
    return {
        "id": id,
        "content": {"fact": "x"},
        "domain": "finance",
        "scope": "global",
        "proposed_by": "alice",
    }


# --- POST /knowledge/propose ---


def test_propose_knowledge_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.knowledge_propose.return_value = _ok(_knowledge())
    r = client_with_mock.post("/knowledge/propose", json=_propose_payload(), headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["message"] == "Knowledge item proposed successfully"
    assert body["audit_id"] == "A1"
    assert body["record"]["id"] == "K-1"
    assert body["record"]["state"] == "CANDIDATE"
    iface.knowledge_propose.assert_called_once()


def test_propose_knowledge_optional_fields(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.knowledge_propose.return_value = _ok(_knowledge())
    payload = {
        **_propose_payload("K-2"),
        "evidence_ids": ["EV-1", "EV-2"],
        "confidence": 0.9,
        "tags": ["a", "b"],
    }
    r = client_with_mock.post("/knowledge/propose", json=payload, headers=AUTH)
    assert r.status_code == 200
    _, kwargs = iface.knowledge_propose.call_args
    assert kwargs["knowledge_id"] == "K-2"
    assert kwargs["confidence"] == 0.9
    assert kwargs["evidence_ids"] == ["EV-1", "EV-2"]


def test_propose_knowledge_failure(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.knowledge_propose.return_value = _fail("propose error")
    r = client_with_mock.post("/knowledge/propose", json=_propose_payload(), headers=AUTH)
    assert r.status_code == 400


def test_propose_knowledge_missing_required(client_with_mock: TestClient):
    r = client_with_mock.post("/knowledge/propose", json={"id": "K-9"}, headers=AUTH)
    assert r.status_code == 422


# --- POST /knowledge/{id}/transition ---


def test_transition_knowledge_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    rec = _knowledge()
    rec.state = "VETTED"
    iface.knowledge_transition.return_value = _ok(rec, audit_id="A2")
    r = client_with_mock.post(
        "/knowledge/K-1/transition",
        json={"target_state": "VETTED", "actor_identity": "bob", "reason": "reviewed"},
        headers=AUTH,
    )
    assert r.status_code == 200
    body = r.json()
    assert "VETTED" in body["message"]
    assert body["record"]["state"] == "VETTED"
    # The route maps target_state -> new_state and reason -> contract_id
    _, kwargs = iface.knowledge_transition.call_args
    assert kwargs["claim_id"] == "K-1"
    assert kwargs["new_state"] == "VETTED"
    assert kwargs["owner"] == "bob"
    assert kwargs["contract_id"] == "reviewed"


def test_transition_knowledge_default_contract_id(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.knowledge_transition.return_value = _ok(_knowledge())
    r = client_with_mock.post(
        "/knowledge/K-1/transition",
        json={"target_state": "VETTED", "actor_identity": "bob"},
        headers=AUTH,
    )
    assert r.status_code == 200
    _, kwargs = iface.knowledge_transition.call_args
    assert kwargs["contract_id"] == "api-transition"


def test_transition_knowledge_invalid_state(client_with_mock: TestClient):
    # KnowledgeStateStr enum does not include this value -> 422
    r = client_with_mock.post(
        "/knowledge/K-1/transition",
        json={"target_state": "NOT_A_STATE", "actor_identity": "bob"},
        headers=AUTH,
    )
    assert r.status_code == 422


def test_transition_knowledge_failure(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.knowledge_transition.return_value = _fail("transition error")
    r = client_with_mock.post(
        "/knowledge/K-1/transition",
        json={"target_state": "VETTED", "actor_identity": "bob"},
        headers=AUTH,
    )
    assert r.status_code == 400


# --- GET /knowledge/{id} ---


def test_get_knowledge_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.knowledge_get.return_value = _ok(_knowledge(), audit_id="A3")
    r = client_with_mock.get("/knowledge/K-1", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["message"] == "Knowledge item retrieved successfully"
    assert body["record"]["id"] == "K-1"


def test_get_knowledge_not_found(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.knowledge_get.return_value = _fail("not found")
    r = client_with_mock.get("/knowledge/MISSING", headers=AUTH)
    assert r.status_code == 404


# --- POST /knowledge/query ---


def test_query_knowledge_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.knowledge_query.return_value = _ok([_knowledge("K-1"), _knowledge("K-2")])
    r = client_with_mock.post("/knowledge/query", json={}, headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 2
    assert len(body["items"]) == 2


def test_query_knowledge_with_filters(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.knowledge_query.return_value = _ok([])
    r = client_with_mock.post(
        "/knowledge/query",
        json={"domain": "finance", "state": "VETTED", "limit": 10, "offset": 0},
        headers=AUTH,
    )
    assert r.status_code == 200
    _, kwargs = iface.knowledge_query.call_args
    assert kwargs["domain"] == "finance"
    assert kwargs["state"] == "VETTED"


def test_query_knowledge_pagination(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.knowledge_query.return_value = _ok([_knowledge("K-1")])
    r = client_with_mock.post(
        "/knowledge/query", json={"limit": 1, "offset": 2}, headers=AUTH
    )
    body = r.json()
    assert body["has_next"] is True
    assert body["has_prev"] is True
    assert body["page"] == 3


def test_query_knowledge_failure(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.knowledge_query.return_value = _fail("query error")
    r = client_with_mock.post("/knowledge/query", json={}, headers=AUTH)
    assert r.status_code == 400


def test_knowledge_routes_missing_caller_identity(client_with_mock: TestClient):
    assert client_with_mock.get("/knowledge/K-1").status_code == 401
    assert client_with_mock.post("/knowledge/query", json={}).status_code == 401
