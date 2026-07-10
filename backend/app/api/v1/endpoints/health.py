"""Health check endpoint — used for container orchestration liveness/readiness."""
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config.settings import get_settings
from app.dependencies.database import get_db
from app.schemas.health import HealthResponse

router = APIRouter()
settings = get_settings()


@router.get("/health", response_model=HealthResponse, tags=["System"])
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    """Report application and database connectivity status."""
    try:
        db.execute(text("SELECT 1"))
        database_status = "connected"
    except Exception:  # noqa: BLE001 - health check must never raise
        database_status = "unavailable"

    return HealthResponse(
        status="ok",
        environment=settings.ENVIRONMENT,
        database=database_status,
    )
