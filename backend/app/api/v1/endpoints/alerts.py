"""Alert endpoints — a lighter-weight view over incidents, geared toward
dashboard consumption: "what's still open right now" (/alerts) and
aggregate counts for summary cards (/alerts/statistics).

Kept as a thin, read-only layer over the same IncidentRepository used by
/incidents — deliberately not a separate table, since an "alert" here is
just an active incident, not a distinct domain concept.
"""
from fastapi import APIRouter, Depends, Query

from app.dependencies.auth import get_current_user
from app.dependencies.services import get_incident_repository
from app.repositories.incident_repository import IncidentRepository
from app.schemas.alert import AlertStatisticsResponse
from app.schemas.auth import TokenPayload
from app.schemas.incident import IncidentListResponse, IncidentRead

router = APIRouter()


@router.get("/alerts/statistics", response_model=AlertStatisticsResponse, tags=["Alerts"])
def get_alert_statistics(
    current_user: TokenPayload = Depends(get_current_user),
    incident_repository: IncidentRepository = Depends(get_incident_repository),
) -> AlertStatisticsResponse:
    """Aggregate incident counts by severity, status, and threat type —
    powers dashboard summary cards."""
    stats = incident_repository.get_statistics()
    return AlertStatisticsResponse(**stats)


@router.get("/alerts", response_model=IncidentListResponse, tags=["Alerts"])
def list_alerts(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    current_user: TokenPayload = Depends(get_current_user),
    incident_repository: IncidentRepository = Depends(get_incident_repository),
) -> IncidentListResponse:
    """List active (not resolved/closed) incidents, newest first — the
    default feed for an alert dashboard."""
    skip = (page - 1) * page_size
    items = incident_repository.list_active(skip=skip, limit=page_size)
    total = incident_repository.count_active()

    return IncidentListResponse(
        items=[IncidentRead.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
    )