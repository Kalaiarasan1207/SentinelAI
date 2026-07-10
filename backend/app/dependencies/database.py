"""Database-related FastAPI dependencies."""
from typing import Generator

from sqlalchemy.orm import Session

from app.database.session import get_db_session


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a request-scoped DB session."""
    yield from get_db_session()
