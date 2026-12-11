"""Tests for health check API endpoints."""

from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from ucies.api.main import create_app
from ucies.interface import GovernedInterface
from ucies.models import EvidenceRecord, MemoryClass
from ucies.stores import StoreRegistry


@pytest.fixture()
def mock_interface():
    """Mock the governed interface in app state."""
    interface = MagicMock()
    interface.halt_status.return_value = MagicMock(is_halted=False)
    interface.registry = MagicMock()

    # Mock store health checks: every memory class healthy
    interface.registry.health_check.return_value = dict.fromkeys(MemoryClass, "healthy")

    return interface


@pytest.fixture()
def app_with_mock(app, mock_interface):
    """Create test app with mocked interface."""
    app.state.interface = mock_interface
    return app


@pytest.fixture()
def client_with_mock(app_with_mock):
    """Create test client with mocked interface."""
    return TestClient(app_with_mock)


class TestHealthEndpoint:
    """Tests for /health endpoint."""

    def test_health_check_healthy(self, client_with_mock, mock_interface):
        """Test health check returns healthy status."""
        response = client_with_mock.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["version"] == "0.1.0"
        assert data["constitutional_halt"] is False
        assert "timestamp" in data
        assert "stores" in data

        # Verify all memory classes are checked
        for mc in MemoryClass:
            assert mc.value in data["stores"]

    def test_health_check_halted(self, client_with_mock, mock_interface):
        """Test health check when constitutional halt is active."""
        mock_interface.halt_status.return_value = MagicMock(is_halted=True)

        response = client_with_mock.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "degraded"
        assert data["constitutional_halt"] is True

    def test_health_check_store_unhealthy(self, client_with_mock, mock_interface):
        """Test health check when a store is unhealthy."""
        # One store's probe raises an exception
        mock_interface.registry.health_check.return_value = dict.fromkeys(MemoryClass, "healthy")
        bad = next(iter(MemoryClass))
        mock_interface.registry.health_check.return_value[bad] = "unhealthy: boom"

        response = client_with_mock.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"  # Overall still healthy unless halt
        # One store should show unhealthy
        unhealthy_found = any("unhealthy" in v for v in data["stores"].values())
        assert unhealthy_found

    def test_health_check_response_structure(self, client_with_mock, mock_interface):
        """Test health check response has all required fields."""
        response = client_with_mock.get("/health")

        assert response.status_code == 200
        data = response.json()

        # Required fields per HealthResponse schema
        required_fields = ["status", "version", "timestamp", "constitutional_halt", "stores"]
        for field in required_fields:
            assert field in data, f"Missing required field: {field}"

        # Version format
        assert isinstance(data["version"], str)
        assert len(data["version"]) > 0

        # Timestamp is valid ISO format
        assert isinstance(data["timestamp"], str)
        datetime.fromisoformat(data["timestamp"].replace("Z", "+00:00"))

        # Stores is dict with all memory classes
        assert isinstance(data["stores"], dict)
        assert len(data["stores"]) == len(MemoryClass)


class TestDataDirWiring:
    """Tests that stores honour a configured data directory."""

    @pytest.mark.integration
    def test_stores_use_configured_data_dir(self, data_dir: Path):
        """A StoreRegistry with a custom base_dir writes DBs under that dir."""
        from ucies.api.main import set_store_registry
        from ucies.stores import StoreRegistry

        # Fresh registry pointed at data_dir
        registry = StoreRegistry(data_dir)
        set_store_registry(registry)
        interface = GovernedInterface(registry)

        # Write so the store lazily creates its SQLite file
        record = EvidenceRecord(
            id="EV-TEST-001",
            source="unit-test",
            acquisition_method="manual",
            epistemic_status="OBSERVED",
            confidence=0.9,
            supersession_links=[],
        )
        result = interface.evidence_append(record, caller_identity="test-caller")
        assert result.success

        # DB file must exist under the configured data dir
        db_file = data_dir / "data" / "mem_e.db"
        assert db_file.exists(), f"evidence store not created at {db_file}"

        # Verify the registry's store points to that file
        store = registry.get(MemoryClass.MEM_E)
        assert store.db_path == db_file, f"expected {db_file}, got {store.db_path}"

    @pytest.mark.integration
    def test_default_data_dir_is_under_cwd(self, tmp_path: Path, monkeypatch):
        """Without UCIES_DATA_DIR, stores default to ./data under cwd."""
        monkeypatch.delenv("UCIES_DATA_DIR", raising=False)
        monkeypatch.chdir(tmp_path)

        registry = StoreRegistry()
        store = registry.get(MemoryClass.MEM_E)
        assert store.db_path == (tmp_path / "data" / "mem_e.db")


class TestHealthEndpointRealProbe:
    """/health must exercise the REAL store probe, not a cached mock.

    Regression guard for the P0 fix: the old code called registry.get()
    (returns a cached object, never opens a connection), so an unhealthy
    store was never detected and the probe branch was dead code.
    """

    @pytest.mark.integration
    def test_broken_store_makes_endpoint_report_it(self, data_dir: Path):
        """A store that cannot open its DB must show up as unhealthy."""
        registry = StoreRegistry(data_dir)
        app = create_app()
        app.state.interface = GovernedInterface(registry)

        # Break the knowledge store: construct it (valid DB), then point its
        # db_path at a directory so the next probe cannot open it.
        knowledge_store = registry.get(MemoryClass.MEM_K)
        blocker = data_dir / "data" / "mem_k_bad.db"
        blocker.mkdir(parents=True)
        knowledge_store.db_path = blocker

        client = TestClient(app)
        response = client.get("/health")
        assert response.status_code == 200
        stores = response.json()["stores"]
        assert stores["MEM-K"].startswith("unhealthy")
        # Every other store stays healthy
        for mc in MemoryClass:
            if mc is not MemoryClass.MEM_K:
                assert stores[mc.value] == "healthy", f"{mc.value} should be healthy"
        registry.close_all()

    @pytest.mark.integration
    def test_all_healthy_endpoint_response(self, data_dir: Path):
        """Fresh temp dir: every store healthy, endpoint reports healthy."""
        registry = StoreRegistry(data_dir)
        app = create_app()
        app.state.interface = GovernedInterface(registry)

        client = TestClient(app)
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["constitutional_halt"] is False
        stores = data["stores"]
        assert len(stores) == 7
        assert all(v == "healthy" for v in stores.values())


class TestHealthEndpointIntegration:
    """Integration tests for health endpoint with real interface."""

    @pytest.mark.integration
    def test_health_check_with_real_interface(self, tmp_path):
        """Test health check with actual interface initialization."""
        # This test requires the full stack to be initialized
        # Run with: pytest tests/api/test_health.py::TestHealthEndpointIntegration -m integration
        # Create real interface
        registry = StoreRegistry(tmp_path)
        interface = GovernedInterface(registry)

        # Create app with real interface
        app = create_app()
        app.state.interface = interface

        client = TestClient(app)
        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["constitutional_halt"] is False

        # Cleanup - stores don't need explicit shutdown
        registry.close_all()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
