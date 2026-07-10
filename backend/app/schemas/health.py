"""Pydantic schemas for health and version endpoints."""
from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str = "ok"
    environment: str
    database: str


class VersionResponse(BaseModel):
    app_name: str
    version: str
    environment: str
