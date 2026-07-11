"""Pydantic schemas for the LogUpload resource."""
import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class LogUploadCreate(BaseModel):
    """Internal shape used when creating a LogUpload record — not exposed
    directly as a request body (the actual API takes a multipart file
    upload, built in the Upload Service module)."""

    filename: str
    file_size_bytes: int = Field(ge=0)
    file_format: str
    index_type: str
    uploaded_by: Optional[uuid.UUID] = None


class LogUploadRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    filename: str
    file_size_bytes: int
    file_format: str
    index_type: str
    status: str
    total_records: Optional[int] = None
    indexed_records: Optional[int] = None
    failed_records: Optional[int] = None
    error_message: Optional[str] = None
    uploaded_by: Optional[uuid.UUID] = None
    uploaded_at: datetime
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class LogUploadStatusUpdate(BaseModel):
    """Used internally by the Upload Service to update progress/outcome."""

    status: str
    total_records: Optional[int] = None
    indexed_records: Optional[int] = None
    failed_records: Optional[int] = None
    error_message: Optional[str] = None
    completed_at: Optional[datetime] = None