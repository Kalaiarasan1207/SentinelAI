"""Incident model.

Sprint 1 laid the schema foundation (title, severity, status,
detection_source, detected_at). Sprint 3 Module 6 extends it with the
fields needed to actually represent a generated incident: which
detection produced it, what kind of threat it represents, its computed
risk score, the supporting evidence, and a timeline of what happened.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Incident(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "incidents"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="detected")
    detection_source: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    detected_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # --- Added in Sprint 3 Module 6 (Incident Generation) ---
    detection_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    threat_type: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    risk_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    evidence: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    timeline: Mapped[Optional[List[Any]]] = mapped_column(JSONB, nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Incident title={self.title!r} status={self.status!r} risk_score={self.risk_score!r}>"