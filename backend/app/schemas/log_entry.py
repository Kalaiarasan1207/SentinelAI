"""Pydantic schemas for log entries (as read back from OpenSearch) and
search/statistics responses. Distinct from app.schemas.log_upload, which
covers upload *metadata* stored in PostgreSQL — these schemas cover the
actual normalized log *content* stored in OpenSearch.
"""
from typing import List, Optional

from pydantic import BaseModel


class LogEntryResponse(BaseModel):
    log_id: str
    upload_id: Optional[str] = None
    timestamp: str
    ingested_at: Optional[str] = None
    source_ip: Optional[str] = None
    destination_ip: Optional[str] = None
    username: Optional[str] = None
    hostname: Optional[str] = None
    event_type: Optional[str] = None
    severity: Optional[str] = None
    protocol: Optional[str] = None
    action: Optional[str] = None
    message: Optional[str] = None
    raw_log: Optional[str] = None
    source_file: Optional[str] = None
    source_format: Optional[str] = None
    index: Optional[str] = None


class LogListResponse(BaseModel):
    items: List[LogEntryResponse]
    total: int
    page: int
    page_size: int


class SeverityCount(BaseModel):
    severity: str
    count: int


class DailyCount(BaseModel):
    date: str
    count: int


class LogStatisticsResponse(BaseModel):
    total_logs: int
    by_severity: List[SeverityCount]
    by_day: List[DailyCount]
    index_type: Optional[str] = None


class ReindexResponse(BaseModel):
    result: dict