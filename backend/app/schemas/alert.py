"""Pydantic schemas for the /alerts endpoints."""
from typing import List

from pydantic import BaseModel


class SeverityCount(BaseModel):
    severity: str
    count: int


class StatusCount(BaseModel):
    status: str
    count: int


class ThreatTypeCount(BaseModel):
    threat_type: str
    count: int


class AlertStatisticsResponse(BaseModel):
    total_incidents: int
    by_severity: List[SeverityCount]
    by_status: List[StatusCount]
    by_threat_type: List[ThreatTypeCount]