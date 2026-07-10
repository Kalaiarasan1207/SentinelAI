"""SQLAlchemy declarative base shared by all ORM models."""
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all ORM models. Import this, not sqlalchemy.orm directly,
    so every model shares one metadata registry (required for Alembic autogenerate)."""
    pass
