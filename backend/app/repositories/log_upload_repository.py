"""LogUpload repository — data access for the LogUpload entity."""
import uuid
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.log_upload import LogUpload
from app.repositories.base_repository import BaseRepository


class LogUploadRepository(BaseRepository[LogUpload]):
    def __init__(self, db: Session) -> None:
        super().__init__(LogUpload, db)

    def list_by_status(self, status: str, skip: int = 0, limit: int = 100) -> list[LogUpload]:
        return list(
            self.db.query(LogUpload)
            .filter(LogUpload.status == status)
            .order_by(LogUpload.uploaded_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def list_recent(self, skip: int = 0, limit: int = 100) -> list[LogUpload]:
        return list(
            self.db.query(LogUpload)
            .order_by(LogUpload.uploaded_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def count_all(self) -> int:
        return self.db.scalar(select(func.count()).select_from(LogUpload)) or 0

    def update_status(
        self,
        upload: LogUpload,
        *,
        status: str,
        total_records: Optional[int] = None,
        indexed_records: Optional[int] = None,
        failed_records: Optional[int] = None,
        error_message: Optional[str] = None,
        completed_at=None,
    ) -> LogUpload:
        upload.status = status
        if total_records is not None:
            upload.total_records = total_records
        if indexed_records is not None:
            upload.indexed_records = indexed_records
        if failed_records is not None:
            upload.failed_records = failed_records
        if error_message is not None:
            upload.error_message = error_message
        if completed_at is not None:
            upload.completed_at = completed_at

        self.db.add(upload)
        self.db.commit()
        self.db.refresh(upload)
        return upload