"""SigmaRuleState model.

Sigma rule *content* (title, detection logic, level) lives in YAML files
on disk — those files are the source of truth, per Module 2. This table
only persists what needs to survive across app restarts and disk
reloads:
  - whether a rule has been manually enabled/disabled (an in-memory-only
    SigmaDetector would reset every rule back to "enabled" on restart,
    silently undoing an analyst's decision to disable a noisy rule)
  - a content hash + loaded_at timestamp, serving as lightweight
    "version information" — lets rule management detect when a rule
    file's content has changed since it was last synced.
"""
from datetime import datetime
from typing import Any, List, Optional

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class SigmaRuleState(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "sigma_rule_states"

    rule_id: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    level: Mapped[str] = mapped_column(String(32), nullable=False, default="medium")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="stable")
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    source_file: Mapped[str] = mapped_column(String(512), nullable=False)
    tags: Mapped[Optional[List[Any]]] = mapped_column(JSONB, nullable=True)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    loaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<SigmaRuleState rule_id={self.rule_id!r} enabled={self.enabled}>"