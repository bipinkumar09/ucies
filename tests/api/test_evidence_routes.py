"""Tests for evidence API routes (MEM-E)."""

from fastapi.testclient import TestClient

# Required headers for authenticated requests
AUTH_HEADERS = {"X-Caller-Identity": "test-user@example.com"}


def test_append_evidence(client: TestClient):
    """POST /evidence/append should create evidence record."""
    payload = {
        "id": "EV-TEST-001",
        "source": "test_source",
        "acquisition_method": "TEST_METHOD",
        "epistemic_status": "OBSERVED",
        "confidence": 0.95,
    }
    response = client.post("/evidence/append", json=payload, headers=AUTH_HEADERS)
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Evidence record appended successfully"
    assert data["record"]["id"] == "EV-TEST-001"
    assert data["record"]["epistemic_status"] == "OBSERVED"


def test_append_evidence_invalid_epistemic_status(client: TestClient):
    """POST /evidence/append with invalid epistemic_status should fail."""
    payload = {
        "id": "EV-TEST-002",
        "source": "test_source",
        "acquisition_method": "TEST_METHOD",
        "epistemic_status": "INVALID_STATUS",
        "confidence": 0.95,
    }
    response = client.post("/evidence/append", json=payload, headers=AUTH_HEADERS)
    assert response.status_code == 422  # Pydantic validation error


def test_append_evidence_duplicate_id(client: TestClient):
    """POST /evidence/append with duplicate ID should fail."""
    payload = {
        "id": "EV-TEST-003",
        "source": "test_source",
        "acquisition_method": "TEST_METHOD",
        "epistemic_status": "OBSERVED",
        "confidence": 0.95,
    }
    # First append should succeed
    response1 = client.post("/evidence/append", json=payload, headers=AUTH_HEADERS)
    assert response1.status_code == 200

    # Second append with same ID should fail
    response2 = client.post("/evidence/append", json=payload, headers=AUTH_HEADERS)
    assert response2.status_code == 400


def test_get_evidence(client: TestClient):
    """GET /evidence/{id} should retrieve evidence record."""
    # First append
    payload = {
        "id": "EV-TEST-004",
        "source": "test_source",
        "acquisition_method": "TEST_METHOD",
        "epistemic_status": "OBSERVED",
        "confidence": 0.95,
    }
    client.post("/evidence/append", json=payload, headers=AUTH_HEADERS)

    # Then get
    response = client.get("/evidence/EV-TEST-004", headers=AUTH_HEADERS)
    assert response.status_code == 200
    data = response.json()
    assert data["record"]["id"] == "EV-TEST-004"
    assert data["record"]["source"] == "test_source"


def test_get_evidence_not_found(client: TestClient):
    """GET /evidence/{id} for non-existent ID should return 404."""
    response = client.get("/evidence/EV-NONEXISTENT", headers=AUTH_HEADERS)
    assert response.status_code == 404


def test_list_evidence_empty(client: TestClient):
    """GET /evidence should return empty list initially."""
    response = client.get("/evidence", headers=AUTH_HEADERS)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert data["items"] == []


def test_list_evidence_with_records(client: TestClient):
    """GET /evidence should return paginated records."""
    # Append a few records
    for i in range(3):
        payload = {
            "id": f"EV-LIST-{i}",
            "source": f"source_{i}",
            "acquisition_method": "TEST_METHOD",
            "epistemic_status": "OBSERVED",
            "confidence": 0.9,
        }
        client.post("/evidence/append", json=payload, headers=AUTH_HEADERS)

    response = client.get("/evidence", headers=AUTH_HEADERS)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 3
    assert len(data["items"]) >= 3


def test_list_evidence_pagination(client: TestClient):
    """GET /evidence with page parameter should paginate."""
    # Append records
    for i in range(5):
        payload = {
            "id": f"EV-PAGE-{i}",
            "source": "test_source",
            "acquisition_method": "TEST_METHOD",
            "epistemic_status": "OBSERVED",
            "confidence": 0.9,
        }
        client.post("/evidence/append", json=payload, headers=AUTH_HEADERS)

    # Get first page (page_size=2)
    response = client.get("/evidence?page=1&page_size=2", headers=AUTH_HEADERS)
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 2
    assert data["page"] == 1
    assert data["page_size"] == 2
    assert data["has_next"] is True

    # Get second page
    response = client.get("/evidence?page=2&page_size=2", headers=AUTH_HEADERS)
    assert response.status_code == 200
    data = response.json()
    assert data["page"] == 2
    assert data["has_prev"] is True


def test_list_evidence_filter_by_source(client: TestClient):
    """GET /evidence?source=X should filter by source."""
    # Append records with different sources
    payload1 = {
        "id": "EV-FILTER-1",
        "source": "source_A",
        "acquisition_method": "TEST_METHOD",
        "epistemic_status": "OBSERVED",
        "confidence": 0.9,
    }
    payload2 = {
        "id": "EV-FILTER-2",
        "source": "source_B",
        "acquisition_method": "TEST_METHOD",
        "epistemic_status": "OBSERVED",
        "confidence": 0.9,
    }
    client.post("/evidence/append", json=payload1, headers=AUTH_HEADERS)
    client.post("/evidence/append", json=payload2, headers=AUTH_HEADERS)

    # Filter by source_A
    response = client.get("/evidence?source=source_A", headers=AUTH_HEADERS)
    assert response.status_code == 200
    data = response.json()
    assert all(item["source"] == "source_A" for item in data["items"])


def test_list_evidence_filter_by_epistemic_status(client: TestClient):
    """GET /evidence?epistemic_status=X should filter by status."""
    # Append records with different statuses
    payload1 = {
        "id": "EV-STATUS-1",
        "source": "test_source",
        "acquisition_method": "TEST_METHOD",
        "epistemic_status": "OBSERVED",
        "confidence": 0.9,
    }
    payload2 = {
        "id": "EV-STATUS-2",
        "source": "test_source",
        "acquisition_method": "TEST_METHOD",
        "epistemic_status": "INFERRED",
        "confidence": 0.8,
    }
    client.post("/evidence/append", json=payload1, headers=AUTH_HEADERS)
    client.post("/evidence/append", json=payload2, headers=AUTH_HEADERS)

    # Filter by OBSERVED
    response = client.get("/evidence?epistemic_status=OBSERVED", headers=AUTH_HEADERS)
    assert response.status_code == 200
    data = response.json()
    assert all(item["epistemic_status"] == "OBSERVED" for item in data["items"])


def test_list_evidence_invalid_pagination(client: TestClient):
    """GET /evidence with invalid page should fail validation."""
    response = client.get("/evidence?page=0", headers=AUTH_HEADERS)
    assert response.status_code == 422  # Validation error (ge=1)

    response = client.get("/evidence?page_size=200", headers=AUTH_HEADERS)
    assert response.status_code == 422  # Validation error (le=100)


def test_missing_caller_identity(client: TestClient):
    """Requests without X-Caller-Identity header should return 401."""
    payload = {
        "id": "EV-NOAUTH",
        "source": "test_source",
        "acquisition_method": "TEST_METHOD",
        "epistemic_status": "OBSERVED",
        "confidence": 0.9,
    }
    response = client.post("/evidence/append", json=payload)  # No headers
    assert response.status_code == 401
    assert "Missing caller identity" in response.json()["error"]
