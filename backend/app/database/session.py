"""SQLAlchemy engine and session management.

Provides a single, process-wide engine plus a `SessionLocal` factory. The
`get_db` generator is consumed via FastAPI's dependency injection
(see app.dependencies.database) so every request gets its own session that
is guaranteed to be closed afterward.
"""
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config.settings import get_settings

settings = get_settings()

engine = create_engine(
    settings.SQLALCHEMY_DATABASE_URI,
    echo=settings.DATABASE_ECHO,
    pool_pre_ping=True,
    future=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


def get_db_session() -> Generator[Session, None, None]:
    """Yield a database session, ensuring it is always closed after use."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
