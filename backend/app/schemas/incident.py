"""Pydantic schemas for the Incident resource."""
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class IncidentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    severity: str
    status: str
    detection_source: Optional[str] = None
    detected_at: Optional[datetime] = None
    detection_id: Optional[str] = None
    threat_type: Optional[str] = None
    risk_score: Optional[int] = None
    evidence: Optional[Dict[str, Any]] = None
    timeline: Optional[List[Any]] = None
    created_at: datetime
    updated_at: datetime


class IncidentStatusUpdate(BaseModel):
    status: str


class IncidentListResponse(BaseModel):
    items: List[IncidentRead]
    total: int
    page: int
    page_size: int