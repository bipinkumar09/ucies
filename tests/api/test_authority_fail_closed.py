"""B3 regression tests: authority checks fail closed.

The X-Authority-Level header is caller-asserted (a stub until real auth
lands per ADR-002), so the middleware must never treat a missing or
invalid header as sufficient authority: it normalises to 0 and the
A5+ routes reject anything below 5.
"""

import pytest
from fastapi.testclient import TestClient

AUTH = {"X-Caller-Identity": "test-user@example.com"}


def _failed_gate_result():
    from ucies.caca_gates import GateEnforcementResult
    from ucies.enforce import EnforcementResult

    return GateEnforcementResult(
        gate_id="G1",
        gate_name="Constitutional alignment",
        passed=False,
        enforcement_results=[EnforcementResult("LAW-001", False, "Owner required")],
        details={"item_id": "test-001"},
    )


def _halt_it(halt) -> None:
    """Trigger a halt on the object (check_and_halt raises by design)."""
    from ucies.enforce import ConstitutionalHaltError

    try:
        halt.check_and_halt({"G1": _failed_gate_result()}, "test_op", "test_caller")
    except ConstitutionalHaltError:
        pass


@pytest.fixture()
def client_no_halt(data_dir):
    """Client with a clean (not halted) global halt."""
    from ucies.api.main import create_app
    from ucies.enforce import ConstitutionalHalt, set_constitutional_halt

    set_constitutional_halt(ConstitutionalHalt())
    app = create_app()
    with TestClient(app) as client:
        yield client


@pytest.fixture()
def client_halted(data_dir):
    """Client with a halted global halt (for middleware 503 checks)."""
    from ucies.api.main import create_app
    from ucies.enforce import ConstitutionalHalt, set_constitutional_halt

    halt = ConstitutionalHalt()
    set_constitutional_halt(halt)
    _halt_it(halt)
    app = create_app()
    with TestClient(app) as client:
        yield client


class TestHaltReviewAuthority:
    """POST /halt/review requires an explicit A5+ header."""

    def test_review_without_authority_header_forbidden(self, client_no_halt):
        """No X-Authority-Level header => 403 (fail closed, not skip)."""
        resp = client_no_halt.post(
            "/halt/review",
            json={
                "reviewer_identity": "someone",
                "decision": "GRANT",
                "reason": "no authority header supplied",
            },
            headers=AUTH,
        )
        assert resp.status_code == 403

    def test_review_with_low_authority_forbidden(self, client_no_halt):
        """X-Authority-Level below 5 => 403."""
        resp = client_no_halt.post(
            "/halt/review",
            json={
                "reviewer_identity": "someone",
                "decision": "GRANT",
                "reason": "low authority supplied",
            },
            headers={**AUTH, "X-Authority-Level": "4"},
        )
        assert resp.status_code == 403

    def test_review_with_invalid_authority_rejected(self, client_no_halt):
        """Non-integer X-Authority-Level => 400 from middleware."""
        resp = client_no_halt.post(
            "/halt/review",
            json={
                "reviewer_identity": "someone",
                "decision": "GRANT",
                "reason": "invalid authority supplied",
            },
            headers={**AUTH, "X-Authority-Level": "five"},
        )
        assert resp.status_code == 400

    def test_review_with_a5_deny_keeps_halt(self, client_halted):
        """A5 review with DENY is accepted and the halt stays (B2+B3)."""
        resp = client_halted.post(
            "/halt/review",
            json={
                "reviewer_identity": "sovereign",
                "decision": "DENY",
                "reason": "justification text here",
            },
            headers={**AUTH, "X-Authority-Level": "5"},
        )
        assert resp.status_code == 200
        assert resp.json()["halted"] is True

    def test_halted_app_rejects_other_routes(self, client_halted):
        """While halted, non-exempt routes get 503."""
        resp = client_halted.post(
            "/evidence/append",
            json={
                "id": "EV-X",
                "source": "t",
                "acquisition_method": "TEST",
                "epistemic_status": "OBSERVED",
                "confidence": 0.5,
            },
            headers=AUTH,
        )
        assert resp.status_code == 503


class TestUjisConfigureAuthority:
    """POST /ujis/client/configure requires an explicit A5+ header."""

    def test_configure_without_authority_forbidden(self, client_no_halt):
        resp = client_no_halt.post(
            "/ujis/client/configure",
            params={"endpoint": "stub://ujis", "api_key": "k"},
            headers=AUTH,
        )
        assert resp.status_code == 403

    def test_configure_with_low_authority_forbidden(self, client_no_halt):
        resp = client_no_halt.post(
            "/ujis/client/configure",
            params={"endpoint": "stub://ujis", "api_key": "k"},
            headers={**AUTH, "X-Authority-Level": "4"},
        )
        assert resp.status_code == 403


class TestCallerIdentityMiddleware:
    """X-Caller-Identity is required (fail closed) on non-health routes."""

    def test_missing_caller_identity_rejected(self, client_no_halt):
        resp = client_no_halt.get("/halt/status")
        assert resp.status_code == 401

    def test_health_does_not_require_caller_identity(self, client_no_halt):
        resp = client_no_halt.get("/health")
        assert resp.status_code == 200


class TestGlobalExceptionHandler:
    """Unexpected errors return the ErrorResponse JSON shape, not HTML."""

    def test_unhandled_error_returns_json(self, data_dir, monkeypatch):
        from ucies.api.main import create_app
        from ucies.enforce import ConstitutionalHalt, set_constitutional_halt

        set_constitutional_halt(ConstitutionalHalt())
        app = create_app()

        def boom():
            raise RuntimeError("kaboom")

        with TestClient(app, raise_server_exceptions=False) as client:
            client.app.state.interface = type("I", (), {"halt_status": boom})()
            resp = client.get("/health")
        assert resp.status_code == 500
        body = resp.json()
        assert body["success"] is False
        assert "Internal server error" in body["error"]
