"""Pydantic schemas for the /detect endpoint."""
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.incident import IncidentRead


class DetectRequest(BaseModel):
    index_type: Optional[str] = Field(
        None, description="Restrict detection to one OpenSearch index; omit to scan all"
    )
    limit: int = Field(100, ge=1, le=1000, description="Maximum number of recent logs to scan")


class DetectResponse(BaseModel):
    logs_scanned: int
    detections_found: int
    incidents_created: int
    incidents: List[IncidentRead]