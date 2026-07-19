"""Incident management REST endpoints."""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.dependencies.auth import get_current_user, require_role
from app.dependencies.services import get_incident_repository
from app.exceptions.custom_exceptions import NotFoundError, ValidationError
from app.repositories.incident_repository import IncidentRepository
from app.schemas.auth import TokenPayload
from app.schemas.incident import IncidentListResponse, IncidentRead, IncidentStatusUpdate

router = APIRouter()

_VALID_STATUSES = {"detected", "investigating", "resolved", "closed", "false_positive"}


@router.get("/incidents", response_model=IncidentListResponse, tags=["Incidents"])
def list_incidents(
    status: Optional[str] = Query(None, description="Filter by status, e.g. 'detected'"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    current_user: TokenPayload = Depends(get_current_user),
    incident_repository: IncidentRepository = Depends(get_incident_repository),
) -> IncidentListResponse:
    """List incidents, newest first, optionally filtered by status."""
    skip = (page - 1) * page_size

    if status:
        items = incident_repository.list_by_status(status, skip=skip, limit=page_size)
        total = incident_repository.count_by_status(status)
    else:
        items = incident_repository.list_recent(skip=skip, limit=page_size)
        total = incident_repository.count_all()

    return IncidentListResponse(
        items=[IncidentRead.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/incidents/{incident_id}", response_model=IncidentRead, tags=["Incidents"])
def get_incident(
    incident_id: UUID,
    current_user: TokenPayload = Depends(get_current_user),
    incident_repository: IncidentRepository = Depends(get_incident_repository),
) -> IncidentRead:
    """Get full detail for a single incident, including its evidence and timeline."""
    incident = incident_repository.get_by_id(incident_id)
    if incident is None:
        raise NotFoundError(f"Incident '{incident_id}' not found")
    return IncidentRead.model_validate(incident)


@router.patch("/incidents/{incident_id}", response_model=IncidentRead, tags=["Incidents"])
def update_incident_status(
    incident_id: UUID,
    payload: IncidentStatusUpdate,
    current_user: TokenPayload = Depends(require_role("admin", "analyst")),
    incident_repository: IncidentRepository = Depends(get_incident_repository),
) -> IncidentRead:
    """Update an incident's status (e.g. 'detected' -> 'investigating' -> 'resolved').
    Appends a timeline entry recording the status change."""
    if payload.status not in _VALID_STATUSES:
        raise ValidationError(
            f"Invalid status '{payload.status}'. Must be one of: {', '.join(sorted(_VALID_STATUSES))}"
        )

    incident = incident_repository.get_by_id(incident_id)
    if incident is None:
        raise NotFoundError(f"Incident '{incident_id}' not found")

    updated = incident_repository.update_status(incident, payload.status)
    return IncidentRead.model_validate(updated)