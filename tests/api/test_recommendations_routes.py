"""Tests for recommendations API routes.

The recommendation route handlers call interface methods
(``recommendation_create`` / ``recommendation_accept`` / ``recommendation_get``
/ ``recommendation_query``) that are not all implemented on the real
``GovernedInterface``, so these tests use the ``client_with_mock`` fixture
and configure the mock's return value.

Note: the create route guards ``authority_level > 4`` (LAW-010), but the
request schema already constrains authority_level to ``le=4``, so that
branch is unreachable through valid input; the boundary value (4) is tested
as accepted and >4 is rejected by schema validation (422).
"""

from datetime import UTC, datetime
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

AUTH = {"X-Caller-Identity": "test-user@example.com"}
TS = datetime(2020, 1, 1, tzinfo=UTC)


def _recommendation(recommendation_id="R-1"):
    rec = MagicMock()
    rec.recommendation_id = recommendation_id
    rec.type = "suggest"
    rec.payload = {"k": "v"}
    rec.authority_level = 3
    rec.actor_identity = "alice"
    rec.status = "pending"
    rec.domain = "finance"
    rec.scope = "global"
    rec.created_at = TS
    rec.expires_at = None
    rec.audit_id = "A-rec"
    return rec


def _ok(data, audit_id="A1"):
    return MagicMock(success=True, audit_id=audit_id, data=data)


def _fail(error="nope"):
    return MagicMock(success=False, error=error, audit_id="", data=None)


def _create_payload(authority_level=3):
    return {
        "type": "suggest",
        "payload": {"k": "v"},
        "authority_level": authority_level,
        "actor_identity": "alice",
    }


# --- POST /recommendations ---


def test_create_recommendation_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.recommendation_create.return_value = _ok(_recommendation())
    r = client_with_mock.post(
        "/recommendations", json=_create_payload(), headers=AUTH
    )
    assert r.status_code == 200
    body = r.json()
    assert body["message"] == "Recommendation created successfully"
    assert body["recommendation"]["recommendation_id"] == "R-1"
    iface.recommendation_create.assert_called_once()


def test_create_recommendation_max_authority(client_with_mock: TestClient):
    # authority_level == 4 is the ceiling and must be accepted
    iface = client_with_mock.app.state.interface
    iface.recommendation_create.return_value = _ok(_recommendation())
    r = client_with_mock.post(
        "/recommendations", json=_create_payload(authority_level=4), headers=AUTH
    )
    assert r.status_code == 200


def test_create_recommendation_over_authority_rejected_by_schema(client_with_mock: TestClient):
    # authority_level > 4 fails Pydantic (le=4) before the route's own guard
    r = client_with_mock.post(
        "/recommendations", json=_create_payload(authority_level=5), headers=AUTH
    )
    assert r.status_code == 422


def test_create_recommendation_with_domain_scope_context(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.recommendation_create.return_value = _ok(_recommendation())
    payload = {**_create_payload(), "domain": "finance", "scope": "global"}
    r = client_with_mock.post("/recommendations", json=payload, headers=AUTH)
    assert r.status_code == 200
    _, kwargs = iface.recommendation_create.call_args
    assert kwargs["context"] == {"domain": "finance", "scope": "global"}


def test_create_recommendation_no_context(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.recommendation_create.return_value = _ok(_recommendation())
    r = client_with_mock.post("/recommendations", json=_create_payload(), headers=AUTH)
    assert r.status_code == 200
    _, kwargs = iface.recommendation_create.call_args
    assert kwargs["context"] is None


def test_create_recommendation_failure(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.recommendation_create.return_value = _fail("create error")
    r = client_with_mock.post("/recommendations", json=_create_payload(), headers=AUTH)
    assert r.status_code == 400


def test_create_recommendation_missing_required(client_with_mock: TestClient):
    r = client_with_mock.post("/recommendations", json={"type": "suggest"}, headers=AUTH)
    assert r.status_code == 422


# --- POST /recommendations/accept ---


def test_accept_recommendation_accept(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.recommendation_accept.return_value = _ok(None, audit_id="A2")
    r = client_with_mock.post(
        "/recommendations/accept",
        json={"recommendation_id": "R-1", "actor_identity": "bob", "accept": True},
        headers=AUTH,
    )
    assert r.status_code == 200
    body = r.json()
    assert body["message"] == "Recommendation accepted"
    assert body["accepted"] is True
    assert body["recommendation_id"] == "R-1"
    assert body["audit_id"] == "A2"


def test_accept_recommendation_reject(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.recommendation_accept.return_value = _ok(None, audit_id="A3")
    r = client_with_mock.post(
        "/recommendations/accept",
        json={"recommendation_id": "R-1", "actor_identity": "bob", "accept": False},
        headers=AUTH,
    )
    assert r.status_code == 200
    assert r.json()["message"] == "Recommendation rejected"
    assert r.json()["accepted"] is False


def test_accept_recommendation_failure(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.recommendation_accept.return_value = _fail("accept error")
    r = client_with_mock.post(
        "/recommendations/accept",
        json={"recommendation_id": "R-1", "actor_identity": "bob", "accept": True},
        headers=AUTH,
    )
    assert r.status_code == 400


# --- GET /recommendations/{id} ---


def test_get_recommendation_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.recommendation_get.return_value = _ok(_recommendation(), audit_id="A4")
    r = client_with_mock.get("/recommendations/R-1", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["message"] == "Recommendation retrieved successfully"
    assert body["recommendation"]["recommendation_id"] == "R-1"


def test_get_recommendation_not_found(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.recommendation_get.return_value = _fail("not found")
    r = client_with_mock.get("/recommendations/MISSING", headers=AUTH)
    assert r.status_code == 404


# --- POST /recommendations/query ---


def test_query_recommendations_success(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.recommendation_query.return_value = _ok(
        [_recommendation("R-1"), _recommendation("R-2")]
    )
    r = client_with_mock.post("/recommendations/query", json={}, headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 2
    assert len(body["items"]) == 2


def test_query_recommendations_with_filters(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.recommendation_query.return_value = _ok([])
    r = client_with_mock.post(
        "/recommendations/query",
        json={"type": "suggest", "status": "pending", "actor_identity": "alice"},
        headers=AUTH,
    )
    assert r.status_code == 200
    _, kwargs = iface.recommendation_query.call_args
    assert kwargs["type"] == "suggest"
    assert kwargs["status"] == "pending"


def test_query_recommendations_pagination(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.recommendation_query.return_value = _ok([_recommendation("R-1")])
    r = client_with_mock.post(
        "/recommendations/query", json={"limit": 1, "offset": 2}, headers=AUTH
    )
    body = r.json()
    assert body["has_next"] is True
    assert body["has_prev"] is True
    assert body["page"] == 3


def test_query_recommendations_failure(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.recommendation_query.return_value = _fail("query error")
    r = client_with_mock.post("/recommendations/query", json={}, headers=AUTH)
    assert r.status_code == 400


def test_recommendations_missing_caller_identity(client_with_mock: TestClient):
    assert client_with_mock.get("/recommendations/R-1").status_code == 401
    assert client_with_mock.post("/recommendations/query", json={}).status_code == 401
