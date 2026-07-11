"""LogUpload model — tracks metadata about each log file uploaded to the
platform. The actual log *content* is normalized and indexed into
OpenSearch (see app.search); this table only tracks the upload itself:
what file, how big, what format, which index it went to, and whether
processing succeeded.
"""
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class LogUploadStatus:
    """String constants for LogUpload.status — kept as plain strings
    (not a DB enum) so new statuses can be added without a migration."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class LogUpload(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "log_uploads"

    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    file_format: Mapped[str] = mapped_column(String(16), nullable=False)  # "csv" | "json"
    index_type: Mapped[str] = mapped_column(String(64), nullable=False)  # e.g. "security_logs"

    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=LogUploadStatus.PENDING
    )

    total_records: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    indexed_records: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    failed_records: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    uploaded_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<LogUpload filename={self.filename!r} status={self.status!r}>"