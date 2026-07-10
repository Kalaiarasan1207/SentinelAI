"""Shared pytest fixtures.

Sets ENVIRONMENT=testing before any app module is imported, so
`get_settings()` picks up TestingSettings (separate DB name, etc.).
"""
import os

os.environ.setdefault("ENVIRONMENT", "testing")

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture(scope="session")
def app():
    return create_app()


@pytest.fixture()
def client(app) -> TestClient:
    return TestClient(app)
