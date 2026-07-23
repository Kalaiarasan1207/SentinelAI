"""Pydantic schemas for health and version endpoints."""
from typing import Optional

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str = "ok"
    environment: str
    database: str
    opensearch: str
    opensearch_cluster_status: Optional[str] = None
    chromadb: str


class VersionResponse(BaseModel):
    app_name: str
    version: str
    environment: str