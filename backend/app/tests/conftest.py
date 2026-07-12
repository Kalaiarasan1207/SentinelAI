"""Shared pytest fixtures.

Sets ENVIRONMENT=testing before any app module is imported, so
`get_settings()` picks up TestingSettings (separate DB name, etc.).
"""
import os

os.environ.setdefault("ENVIRONMENT", "testing")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
from app.database.session import engine as app_engine
from app.main import create_app

# Import all models so Base.metadata knows about every table before
# create_all() runs for the test database.
from app.models import audit_log, incident, log_upload, report, user  # noqa: F401


@pytest.fixture(scope="session")
def app():
    return create_app()


@pytest.fixture()
def client(app) -> TestClient:
    return TestClient(app)


@pytest.fixture(scope="session", autouse=True)
def _setup_test_database():
    """
    Creates all tables on the real test database (sentinelai_test) once
    per test session, and drops them afterward.

    This is autouse + session-scoped so it runs before ANY test — not
    just ones that explicitly request `db_session`. That matters because
    plain TestClient-based tests (e.g. the /auth/login tests in
    test_health.py) go through the app's real `get_db` dependency and hit
    this same database, even though they never touch `db_session`
    directly. Without this fixture running first, those tests fail with
    "relation does not exist" purely due to fixture/test ordering — which
    is exactly the bug this fixture fixes.

    If the test database isn't reachable at all, the whole session exits
    immediately with a clear message rather than producing a wall of
    confusing per-test connection errors.
    """
    try:
        with app_engine.connect():
            pass
    except Exception as exc:  # noqa: BLE001
        pytest.exit(
            f"Cannot reach the test PostgreSQL database ({app_engine.url}). "
            f"Create it first, e.g.:\n"
            f'  docker exec -it sentinelai-postgres psql -U sentinelai -d sentinelai '
            f'-c "CREATE DATABASE sentinelai_test;"\n'
            f"Original error: {exc}",
            returncode=1,
        )

    Base.metadata.create_all(bind=app_engine)
    yield
    Base.metadata.drop_all(bind=app_engine)


@pytest.fixture()
def db_session():
    """
    Function-scoped session wrapped in a transaction that's rolled back
    after each test, so tests never leak data into one another. Shares
    the same engine/tables set up by `_setup_test_database`.
    """
    connection = app_engine.connect()
    transaction = connection.begin()
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=connection, future=True)
    session = SessionLocal()

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture(scope="session")
def opensearch_available():
    """
    Returns True if a real OpenSearch instance is reachable, False
    otherwise. Tests that need a live OpenSearch should skip themselves
    (via pytest.skip) when this is False, rather than failing outright —
    OpenSearch is slow to start and may not always be up during a quick
    test run.
    """
    from app.search.opensearch_client import check_opensearch_health

    health = check_opensearch_health()
    return health["status"] == "connected"