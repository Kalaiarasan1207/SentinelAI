"""User model. Authentication/RBAC foundation for Sprint 1.

Role is modeled as a simple string enum column here (admin | analyst |
viewer) rather than a separate roles table, to keep Sprint 1 minimal; a
dedicated Role entity with a permissions map can be introduced later
without breaking this schema (role stays a string FK-able column).
"""
from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class User(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "users"

    username: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="viewer")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    def __repr__(self) -> str:  # pragma: no cover - debug convenience only
        return f"<User username={self.username!r} role={self.role!r}>"
