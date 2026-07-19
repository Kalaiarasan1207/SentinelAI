"""Metrics endpoint — aggregate operational and business metrics for
the dashboard: total logs/detections/incidents, severity distribution,
detection latency, and average incident response time."""
from fastapi import APIRouter, Depends

from app.dependencies.auth import get_current_user
from app.dependencies.services import get_metrics_service
from app.schemas.auth import TokenPayload
from app.schemas.metrics import MetricsResponse
from app.services.metrics_service import MetricsService

router = APIRouter()


@router.get("/metrics", response_model=MetricsResponse, tags=["Metrics"])
def get_metrics(
    current_user: TokenPayload = Depends(get_current_user),
    metrics_service: MetricsService = Depends(get_metrics_service),
) -> MetricsResponse:
    """Return current platform metrics, powering dashboard summary widgets."""
    metrics = metrics_service.get_metrics()
    return MetricsResponse(**metrics)