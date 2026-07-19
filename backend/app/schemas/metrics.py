"""Pydantic schemas for the /metrics endpoint."""
from typing import List, Optional

from pydantic import BaseModel

from app.schemas.alert import SeverityCount


class DetectionLatencyMetrics(BaseModel):
    average_ms: Optional[float] = None
    last_ms: Optional[float] = None
    total_detect_runs: int


class MetricsResponse(BaseModel):
    total_logs: int
    total_detections: int
    total_incidents: int
    severity_distribution: List[SeverityCount]
    detection_latency: DetectionLatencyMetrics
    average_response_time_seconds: Optional[float] = None