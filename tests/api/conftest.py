"""Shared fixtures for API tests.

Every API test gets a temp-file SQLite directory (never ":memory:":
a fresh connection to ":memory:" is a new empty database, so data
written by one request disappears in the next). The app's data dir is
set via the UCIES_DATA_DIR environment variable, which
ucies.api.config.Settings reads, so no module-level state is needed.
"""

from pathlib import Path
from unittest.mock import MagicMock

import pytest


@pytest.fixture()
def data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Temp data dir for SQLite stores, set BEFORE the app is created."""
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setenv("UCIES_DATA_DIR", str(data))
    return data


@pytest.fixture()
def app(data_dir: Path):
    """Create test app with isolated stores."""
    from ucies.api.main import create_app
    from ucies.interface import GovernedInterface
    from ucies.stores import StoreRegistry

    registry = StoreRegistry(data_dir)
    interface = GovernedInterface(registry)
    app = create_app()
    app.state.interface = interface
    return app


@pytest.fixture()
def client(app):
    """Create test client."""
    from fastapi.testclient import TestClient

    return TestClient(app)


@pytest.fixture()
def mock_interface():
    """Mock the governed interface in app state."""
    interface = MagicMock()
    interface.halt_status.return_value = MagicMock(is_halted=False)
    interface.registry = MagicMock()
    return interface


@pytest.fixture()
def app_with_mock(app, mock_interface):
    """Create test app with mocked interface."""
    app.state.interface = mock_interface
    return app


@pytest.fixture()
def client_with_mock(app_with_mock):
    """Create test client with mocked interface."""
    from fastapi.testclient import TestClient

    return TestClient(app_with_mock)
