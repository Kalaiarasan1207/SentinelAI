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
def _setup_test_database():
    """
    Creates all tables on the real test database (sentinelai_test) once
    per test session, and drops them afterward.

    Deliberately NOT autouse: it's a dependency of `app`/`client` (below)
    and of `db_session`, so it only runs for tests that actually need a
    real database (e.g. the /auth/login tests, which go through the
    app's real `get_db` dependency, or explicit integration tests). Pure
    unit tests — like the detection engine tests — never request `app`,
    `client`, or `db_session`, so they run instantly with zero database
    dependency, even if Postgres isn't running at all.

    If the test database isn't reachable, only the tests that actually
    depend on this fixture are skipped (with a clear message) — the rest
    of the suite is unaffected.
    """
    try:
        with app_engine.connect():
            pass
    except Exception as exc:  # noqa: BLE001
        pytest.skip(
            f"Test PostgreSQL database not reachable ({app_engine.url}); "
            f"skipping tests that require it. Create it with:\n"
            f'  docker exec -it sentinelai-postgres psql -U sentinelai -d sentinelai '
            f'-c "CREATE DATABASE sentinelai_test;"\n'
            f"Original error: {exc}"
        )

    Base.metadata.create_all(bind=app_engine)
    yield
    Base.metadata.drop_all(bind=app_engine)


@pytest.fixture(scope="session")
def app(_setup_test_database):
    return create_app()


@pytest.fixture()
def client(app) -> TestClient:
    return TestClient(app)


@pytest.fixture()
def db_session(_setup_test_database):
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