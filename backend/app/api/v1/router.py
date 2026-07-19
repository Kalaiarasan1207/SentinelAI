"""Aggregates all v1 endpoint routers into a single APIRouter."""
from fastapi import APIRouter

from app.api.v1.endpoints import alerts, auth, detection, health, incidents, logs, metrics, rules, version

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(version.router)
api_router.include_router(auth.router)
api_router.include_router(logs.router)
api_router.include_router(rules.router)
api_router.include_router(detection.router)
api_router.include_router(incidents.router)
api_router.include_router(alerts.router)
api_router.include_router(metrics.router)