"""Tests for constitutional halt API routes.

Routes covered: GET /halt/status, POST /halt/review, GET /halt/history.

The /halt/status and /halt/history handlers read fields from the interface's
halt object (``is_halted`` / ``halt_gate`` / ``halt_reason`` /
``halt_timestamp``) and /halt/history also calls ``audit_query`` (not
implemented on the real interface). /halt/review requires an A5+ authority
header (covered in depth by test_authority_fail_closed.py). These tests use
the ``client_with_mock`` fixture and configure the mock's return values.
"""

from datetime import UTC, datetime
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

AUTH = {"X-Caller-Identity": "test-user@example.com"}
A5 = {"X-Caller-Identity": "sovereign@example.com", "X-Authority-Level": "5"}
TS = datetime(2020, 1, 1, tzinfo=UTC)


def _halt_obj(is_halted=False, gate=None, reason=None, timestamp=None):
    h = MagicMock()
    h.is_halted = is_halted
    h.halt_gate = gate
    h.halt_reason = reason
    h.halt_timestamp = timestamp
    return h


def _ok(data=None, audit_id="A1"):
    return MagicMock(success=True, audit_id=audit_id, data=data)


def _fail(error="nope"):
    return MagicMock(success=False, error=error, audit_id="", data=None)


# --- GET /halt/status ---


def test_halt_status_not_halted(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.halt_status.return_value = _halt_obj(is_halted=False)
    r = client_with_mock.get("/halt/status", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    assert body["message"] == "Constitutional halt status retrieved"
    assert body["halted"] is False


def test_halt_status_halted(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.halt_status.return_value = _halt_obj(
        is_halted=True, gate="G1", reason="Gate failed", timestamp=TS
    )
    r = client_with_mock.get("/halt/status", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["halted"] is True
    assert body["gate"] == "G1"
    assert body["reason"] == "Gate failed"
    assert body["review_deadline"] is None


def test_halt_status_missing_caller_identity(client_with_mock: TestClient):
    r = client_with_mock.get("/halt/status")
    assert r.status_code == 401


# --- POST /halt/review ---


def test_halt_review_grant_requires_a5(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.halt_review.return_value = _ok(None, audit_id="R1")
    iface.halt_status.return_value = _halt_obj(is_halted=False)
    r = client_with_mock.post(
        "/halt/review",
        json={"reviewer_identity": "sovereign", "decision": "GRANT", "reason": "ok"},
        headers=A5,
    )
    assert r.status_code == 200
    body = r.json()
    assert body["message"] == "Constitutional halt review: GRANT"
    assert body["decision"] == "GRANT"
    assert body["reviewed_by"] == "sovereign"
    assert body["review_id"] == "R1"


def test_halt_review_deny(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.halt_review.return_value = _ok(None, audit_id="R2")
    iface.halt_status.return_value = _halt_obj(is_halted=True, gate="G3")
    r = client_with_mock.post(
        "/halt/review",
        json={"reviewer_identity": "sovereign", "decision": "DENY", "reason": "keep halt"},
        headers=A5,
    )
    assert r.status_code == 200
    body = r.json()
    assert body["decision"] == "DENY"
    assert body["halted"] is True


def test_halt_review_invalid_decision(client_with_mock: TestClient):
    # Decision must be GRANT or DENY -> 400
    r = client_with_mock.post(
        "/halt/review",
        json={"reviewer_identity": "sovereign", "decision": "MAYBE", "reason": "x"},
        headers=A5,
    )
    assert r.status_code == 400
    assert "GRANT or DENY" in r.json()["detail"]


def test_halt_review_without_authority_forbidden(client_with_mock: TestClient):
    # No X-Authority-Level header -> 403 (fail closed)
    r = client_with_mock.post(
        "/halt/review",
        json={"reviewer_identity": "someone", "decision": "GRANT", "reason": "x"},
        headers=AUTH,
    )
    assert r.status_code == 403


def test_halt_review_low_authority_forbidden(client_with_mock: TestClient):
    r = client_with_mock.post(
        "/halt/review",
        json={"reviewer_identity": "someone", "decision": "GRANT", "reason": "x"},
        headers={**AUTH, "X-Authority-Level": "4"},
    )
    assert r.status_code == 403


def test_halt_review_interface_failure(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.halt_review.return_value = _fail("review error")
    r = client_with_mock.post(
        "/halt/review",
        json={"reviewer_identity": "sovereign", "decision": "GRANT", "reason": "ok"},
        headers=A5,
    )
    assert r.status_code == 400


# --- GET /halt/history ---


def test_halt_history_not_halted(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.audit_query.return_value = _ok([])
    iface.halt_status.return_value = _halt_obj(is_halted=False)
    r = client_with_mock.get("/halt/history", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["message"] == "Constitutional halt history retrieved"
    assert body["halted"] is False


def test_halt_history_blocked_when_halted(client_with_mock: TestClient):
    # The constitutional-halt middleware blocks every non-exempt route with
    # 503 while halted; /halt/history is not in the exempt list, so it is
    # never reached while the halt is active.
    iface = client_with_mock.app.state.interface
    iface.halt_status.return_value = _halt_obj(is_halted=True, gate="G7", reason="r")
    r = client_with_mock.get("/halt/history", headers=AUTH)
    assert r.status_code == 503
    assert r.json()["gate"] == "G7"


def test_halt_history_audit_query_failure(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.audit_query.return_value = _fail("audit error")
    iface.halt_status.return_value = _halt_obj(is_halted=False)
    r = client_with_mock.get("/halt/history", headers=AUTH)
    assert r.status_code == 400


def test_halt_history_missing_caller_identity(client_with_mock: TestClient):
    r = client_with_mock.get("/halt/history")
    assert r.status_code == 401
