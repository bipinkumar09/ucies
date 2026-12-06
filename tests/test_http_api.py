from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from ucies.authorized_storage import APPEND_RECORD_ACTION, READ_LATEST_RECORD_ACTION
from ucies.identity import AuthorizationDenied, AuthorizationUnavailable
from ucies.http_api import create_app
from ucies.record_application import AuthenticatedRecordApplication
from ucies.storage import RevisionConflict, StorageError, StoredRecord, StoredRecordMetadata


TENANT_ID = uuid4()
RECORD_ID = "AIT-123e4567-e89b-42d3-a456-426614174000"
NOW = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
TOKEN = "opaque-test-token"


class RecordApplication:
    def __init__(self, *, append_result=None, read_result=None, append_error=None, read_error=None):
        self.append_result = append_result or StoredRecordMetadata(
            "acquired_item", RECORD_ID, 1, None, "a" * 64, NOW,
        )
        self.read_result = read_result
        self.append_error = append_error
        self.read_error = read_error
        self.append_calls = []
        self.read_calls = []

    def append(self, *args, **kwargs):
        self.append_calls.append((args, kwargs))
        if self.append_error is not None:
            raise self.append_error
        return self.append_result

    def get_latest(self, *args, **kwargs):
        self.read_calls.append((args, kwargs))
        if self.read_error is not None:
            raise self.read_error
        return self.read_result


class PurposeResolver:
    def __init__(self, result="approved-test-purpose", error=None):
        self.result = result
        self.error = error
        self.calls = []

    def resolve(self, action, record_type):
        self.calls.append((action, record_type))
        if self.error is not None:
            raise self.error
        return self.result


def build_client(**overrides):
    record_application = overrides.pop("record_application", RecordApplication(**overrides.pop("record_options", {})))
    purpose_resolver = overrides.pop("purpose_resolver", PurposeResolver(**overrides.pop("purpose_options", {})))
    app = create_app(record_application, purpose_resolver)
    return TestClient(app), record_application, purpose_resolver


def record_path(record_id=RECORD_ID, record_type="acquired_item"):
    return f"/v1/tenants/{TENANT_ID}/records/{record_type}/{record_id}"


def test_create_app_requires_both_injected_dependencies():
    with pytest.raises(ValueError, match="authenticated record application"):
        create_app(None, PurposeResolver())
    with pytest.raises(ValueError, match="purpose resolver"):
        create_app(RecordApplication(), None)


def test_openapi_describes_versioned_routes_and_bearer_authentication():
    client, _records, _purpose = build_client()

    schema = client.get("/openapi.json").json()

    assert schema["info"]["version"] == "0.1.0"
    assert "/v1/tenants/{tenant_id}/records/{record_type}/{record_id}/revisions" in schema["paths"]
    assert "/v1/tenants/{tenant_id}/records/{record_type}/{record_id}/latest" in schema["paths"]
    assert schema["components"]["securitySchemes"]["BearerCredential"] == {
        "type": "http", "scheme": "bearer",
    }
    record_type_parameter = next(
        item for item in schema["paths"][
            "/v1/tenants/{tenant_id}/records/{record_type}/{record_id}/latest"
        ]["get"]["parameters"]
        if item["name"] == "record_type"
    )
    assert record_type_parameter["schema"]["enum"] == [
        "acquired_item", "evidence_record", "knowledge_claim", "audit_record",
    ]


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Basic dXNlcjpwYXNz"}])
def test_missing_or_non_bearer_credentials_fail_before_purpose_or_application(headers):
    client, records, purpose = build_client()

    response = client.get(record_path() + "/latest", headers=headers)

    assert response.status_code == 401
    assert response.json() == {
        "detail": {"code": "authentication_required", "message": "Valid bearer credentials are required."}
    }
    assert response.headers["www-authenticate"] == "Bearer"
    assert purpose.calls == []
    assert records.read_calls == []


def test_append_resolves_purpose_server_side_and_returns_metadata_only():
    client, records, purpose = build_client()
    body = {"payload": {"id": RECORD_ID, "value": "private-data"}, "revision": 1}

    response = client.post(
        record_path() + "/revisions",
        json=body,
        headers={"Authorization": f"Bearer {TOKEN}"},
    )

    assert response.status_code == 201
    assert response.json() == {
        "record_type": "acquired_item",
        "record_id": RECORD_ID,
        "revision": 1,
        "previous_digest": None,
        "payload_digest": "a" * 64,
        "recorded_at": NOW.isoformat().replace("+00:00", "Z"),
    }
    assert purpose.calls == [(APPEND_RECORD_ACTION, "acquired_item")]
    args, kwargs = records.append_calls[0]
    assert args[:4] == (TOKEN, TENANT_ID, "acquired_item", RECORD_ID)
    assert args[4] == body["payload"]
    assert kwargs == {"purpose": "approved-test-purpose", "revision": 1, "previous_digest": None}
    assert "private-data" not in response.text


def test_client_cannot_supply_purpose_in_request_body():
    client, records, purpose = build_client()

    response = client.post(
        record_path() + "/revisions",
        json={"payload": {"id": RECORD_ID}, "purpose": "client-selected-purpose"},
        headers={"Authorization": f"Bearer {TOKEN}"},
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_request"
    assert purpose.calls == []
    assert records.append_calls == []


def test_invalid_id_and_payload_fail_before_authorization_application():
    client, records, purpose = build_client()

    bad_id = client.get(record_path(record_id="AIT-invalid") + "/latest", headers={"Authorization": f"Bearer {TOKEN}"})
    mismatched_payload = client.post(
        record_path() + "/revisions",
        json={"payload": {"id": "AIT-other"}},
        headers={"Authorization": f"Bearer {TOKEN}"},
    )

    assert bad_id.status_code == 422
    assert bad_id.json()["detail"]["code"] == "invalid_record_identity"
    assert mismatched_payload.status_code == 422
    assert mismatched_payload.json()["detail"]["code"] == "invalid_record_payload"
    assert purpose.calls == []
    assert records.append_calls == []
    assert records.read_calls == []


def test_unknown_record_type_is_rejected_by_the_versioned_schema():
    client, records, purpose = build_client()

    response = client.get(
        record_path(record_type="unknown_type") + "/latest",
        headers={"Authorization": f"Bearer {TOKEN}"},
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_request"
    assert purpose.calls == []
    assert records.read_calls == []


def test_latest_read_returns_authorized_record_schema():
    stored = StoredRecord(
        StoredRecordMetadata("acquired_item", RECORD_ID, 1, None, "a" * 64, NOW),
        {"id": RECORD_ID, "value": "private-data"},
    )
    client, records, purpose = build_client(record_options={"read_result": stored})

    response = client.get(record_path() + "/latest", headers={"Authorization": f"Bearer {TOKEN}"})

    assert response.status_code == 200
    assert response.json()["payload"] == {"id": RECORD_ID, "value": "private-data"}
    assert purpose.calls == [(READ_LATEST_RECORD_ACTION, "acquired_item")]
    args, kwargs = records.read_calls[0]
    assert args == (TOKEN, TENANT_ID, "acquired_item", RECORD_ID)
    assert kwargs == {"purpose": "approved-test-purpose"}


def test_missing_record_is_not_found():
    client, _records, _purpose = build_client()

    response = client.get(record_path() + "/latest", headers={"Authorization": f"Bearer {TOKEN}"})

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "record_not_found"


@pytest.mark.parametrize(
    ("exception", "status", "code"),
    [
        (AuthorizationDenied("private denial detail"), 403, "request_denied"),
        (AuthorizationUnavailable("private provider detail"), 503, "authorization_unavailable"),
        (RevisionConflict("private revision detail"), 409, "revision_conflict"),
        (StorageError("private database detail"), 503, "storage_unavailable"),
        (RuntimeError("private unexpected detail"), 500, "internal_error"),
    ],
)
def test_application_failures_use_stable_redacted_errors(exception, status, code):
    client, records, _purpose = build_client(record_options={"read_error": exception})

    response = client.get(record_path() + "/latest", headers={"Authorization": f"Bearer {TOKEN}"})

    assert response.status_code == status
    assert response.json()["detail"]["code"] == code
    assert "private" not in response.text
    assert records.read_calls


@pytest.mark.parametrize("purpose_value", [None, "", "   ", RuntimeError("private purpose detail")])
def test_missing_or_unavailable_purpose_policy_fails_before_application(purpose_value):
    options = {"error": purpose_value} if isinstance(purpose_value, Exception) else {"result": purpose_value}
    client, records, _purpose = build_client(purpose_options=options)

    response = client.get(record_path() + "/latest", headers={"Authorization": f"Bearer {TOKEN}"})

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "purpose_unavailable"
    assert "private purpose detail" not in response.text
    assert records.read_calls == []


def test_invalid_revision_is_rejected_by_typed_request_schema():
    client, records, purpose = build_client()

    response = client.post(
        record_path() + "/revisions",
        json={"payload": {"id": RECORD_ID}, "revision": True},
        headers={"Authorization": f"Bearer {TOKEN}"},
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_request"
    assert purpose.calls == []
    assert records.append_calls == []
