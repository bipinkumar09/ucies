"""Tests for CACA Gates API routes.

The gates route handlers fetch the item from the appropriate store (via
interface methods like ``evidence_get`` / ``knowledge_get`` /
``check_all_gates``) and then evaluate gates. These methods are not
implemented on the real ``GovernedInterface``, so these tests use the
``client_with_mock`` fixture and configure the mock's return value.

Routes covered: POST /gates/evaluate, POST /gates/evaluate/all, GET /gates/list.
"""

from datetime import UTC, datetime
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

AUTH = {"X-Caller-Identity": "test-user@example.com"}
TS = datetime(2020, 1, 1, tzinfo=UTC)


def _item(id="IT-1"):
    rec = MagicMock()
    rec.id = id
    return rec


def _gate_result(gate="G1", law="LAW-001", passed=True, score=1.0):
    gr = MagicMock()
    gr.gate = gate
    gr.law = law
    gr.passed = passed
    gr.score = score
    gr.details = {"info": "ok"}
    gr.timestamp = TS
    return gr


def _ok(data, audit_id="A1"):
    return MagicMock(success=True, audit_id=audit_id, data=data)


def _fail(error="nope"):
    return MagicMock(success=False, error=error, audit_id="", data=None)


# --- POST /gates/evaluate (item lookup by type) ---


def test_evaluate_gates_evidence_type(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.evidence_get.return_value = _ok(_item("EV-1"))
    iface.check_all_gates.return_value = [_gate_result(), _gate_result("G2", "LAW-002")]
    r = client_with_mock.post(
        "/gates/evaluate",
        json={"item_id": "EV-1", "item_type": "evidence"},
        headers=AUTH,
    )
    assert r.status_code == 200
    body = r.json()
    assert body["item_id"] == "EV-1"
    assert body["item_type"] == "evidence"
    assert body["overall_passed"] is True
    assert len(body["results"]) == 2
    iface.evidence_get.assert_called_once()


def test_evaluate_gates_knowledge_type(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.knowledge_get.return_value = _ok(_item("K-1"))
    iface.check_all_gates.return_value = [_gate_result()]
    r = client_with_mock.post(
        "/gates/evaluate",
        json={"item_id": "K-1", "item_type": "knowledge"},
        headers=AUTH,
    )
    assert r.status_code == 200
    iface.knowledge_get.assert_called_once()


def test_evaluate_gates_semantic_type(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.semantic_get.return_value = _ok(_item("C-1"))
    iface.check_all_gates.return_value = [_gate_result()]
    r = client_with_mock.post(
        "/gates/evaluate",
        json={"item_id": "C-1", "item_type": "semantic"},
        headers=AUTH,
    )
    assert r.status_code == 200
    iface.semantic_get.assert_called_once()


def test_evaluate_gates_procedural_type(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.procedural_get.return_value = _ok(_item("P-1"))
    iface.check_all_gates.return_value = [_gate_result()]
    r = client_with_mock.post(
        "/gates/evaluate",
        json={"item_id": "P-1", "item_type": "procedural"},
        headers=AUTH,
    )
    assert r.status_code == 200
    iface.procedural_get.assert_called_once()


def test_evaluate_gates_utility_type(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.utility_get.return_value = _ok(_item("u1"))
    iface.check_all_gates.return_value = [_gate_result()]
    r = client_with_mock.post(
        "/gates/evaluate",
        json={"item_id": "u1", "item_type": "utility"},
        headers=AUTH,
    )
    assert r.status_code == 200
    iface.utility_get.assert_called_once()


def test_evaluate_gates_episodic_type(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.episodic_query.return_value = _ok([_item("EP-1")])
    iface.check_all_gates.return_value = [_gate_result()]
    r = client_with_mock.post(
        "/gates/evaluate",
        json={"item_id": "EP-1", "item_type": "episodic"},
        headers=AUTH,
    )
    assert r.status_code == 200
    iface.episodic_query.assert_called_once()


def test_evaluate_gates_working_type(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.working_get.return_value = _ok({"data": 1})
    iface.check_all_gates.return_value = [_gate_result()]
    # working memory item_id format is "session_id:key"
    r = client_with_mock.post(
        "/gates/evaluate",
        json={"item_id": "s1:k1", "item_type": "working"},
        headers=AUTH,
    )
    assert r.status_code == 200
    iface.working_get.assert_called_once_with("s1", "k1", caller_identity=AUTH["X-Caller-Identity"])


def test_evaluate_gates_working_type_without_colon(client_with_mock: TestClient):
    # "working" type without ":" in item_id -> item stays None -> 404
    r = client_with_mock.post(
        "/gates/evaluate",
        json={"item_id": "no-colon", "item_type": "working"},
        headers=AUTH,
    )
    assert r.status_code == 404


def test_evaluate_gates_item_not_found(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.evidence_get.return_value = _fail("not found")
    r = client_with_mock.post(
        "/gates/evaluate",
        json={"item_id": "MISSING", "item_type": "evidence"},
        headers=AUTH,
    )
    assert r.status_code == 404


def test_evaluate_gates_unknown_type(client_with_mock: TestClient):
    # Unknown item_type -> item stays None -> 404
    r = client_with_mock.post(
        "/gates/evaluate",
        json={"item_id": "X", "item_type": "unknown_type"},
        headers=AUTH,
    )
    assert r.status_code == 404


def test_evaluate_gates_overall_passed_false(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.evidence_get.return_value = _ok(_item("EV-1"))
    iface.check_all_gates.return_value = [
        _gate_result("G1", passed=True),
        _gate_result("G2", passed=False),
    ]
    r = client_with_mock.post(
        "/gates/evaluate",
        json={"item_id": "EV-1", "item_type": "evidence"},
        headers=AUTH,
    )
    assert r.status_code == 200
    assert r.json()["overall_passed"] is False


def test_evaluate_gates_specific_gates(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.evidence_get.return_value = _ok(_item("EV-1"))
    # Route looks up interface.check_gate_01 etc. via getattr
    gate_mock = MagicMock(return_value=_gate_result("G1", "LAW-001"))
    iface.check_gate_01 = gate_mock
    r = client_with_mock.post(
        "/gates/evaluate",
        json={"item_id": "EV-1", "item_type": "evidence", "gates": [1]},
        headers=AUTH,
    )
    assert r.status_code == 200
    body = r.json()
    assert len(body["results"]) == 1
    gate_mock.assert_called_once()


def test_evaluate_gates_specific_gate_out_of_range(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.evidence_get.return_value = _ok(_item("EV-1"))
    # gate number 99 is outside 1-16 -> skipped, empty results
    r = client_with_mock.post(
        "/gates/evaluate",
        json={"item_id": "EV-1", "item_type": "evidence", "gates": [99]},
        headers=AUTH,
    )
    assert r.status_code == 200
    assert r.json()["results"] == []
    # all() of empty list is True
    assert r.json()["overall_passed"] is True


def test_evaluate_gates_missing_caller_identity(client_with_mock: TestClient):
    r = client_with_mock.post(
        "/gates/evaluate",
        json={"item_id": "EV-1", "item_type": "evidence"},
    )
    assert r.status_code == 401


# --- POST /gates/evaluate/all ---


def test_evaluate_all_gates_forces_all_gates(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.evidence_get.return_value = _ok(_item("EV-1"))
    iface.check_all_gates.return_value = [_gate_result(), _gate_result("G2", "LAW-002")]
    # Even if gates list given, /evaluate/all forces all gates
    r = client_with_mock.post(
        "/gates/evaluate/all",
        json={"item_id": "EV-1", "item_type": "evidence", "gates": [1]},
        headers=AUTH,
    )
    assert r.status_code == 200
    body = r.json()
    assert len(body["results"]) == 2  # check_all_gates used, not specific gate
    iface.check_all_gates.assert_called_once()


def test_evaluate_all_gates_item_not_found(client_with_mock: TestClient):
    iface = client_with_mock.app.state.interface
    iface.knowledge_get.return_value = _fail("not found")
    r = client_with_mock.post(
        "/gates/evaluate/all",
        json={"item_id": "MISSING", "item_type": "knowledge"},
        headers=AUTH,
    )
    assert r.status_code == 404


# --- GET /gates/list ---


def test_list_gates(client_with_mock: TestClient):
    r = client_with_mock.get("/gates/list", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    assert body["overall_passed"] is True
    assert len(body["results"]) == 16  # G1..G16
    assert body["results"][0]["gate"] == "G1"
    assert body["results"][0]["law"] == "LAW-001"
    assert body["results"][-1]["gate"] == "G16"


def test_list_gates_missing_caller_identity(client_with_mock: TestClient):
    # The middleware enforces the X-Caller-Identity header on every route
    # except health/docs, including /gates/list.
    r = client_with_mock.get("/gates/list")
    assert r.status_code == 401
