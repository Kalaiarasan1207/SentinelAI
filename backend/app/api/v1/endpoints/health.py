"""Health check endpoint — used for container orchestration liveness/readiness."""
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config.settings import get_settings
from app.dependencies.database import get_db
from app.schemas.health import HealthResponse
from app.search.opensearch_client import check_opensearch_health
from app.rag.chroma_client import check_chromadb_health

router = APIRouter()
settings = get_settings()


@router.get("/health", response_model=HealthResponse, tags=["System"])
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    """Report application, database, OpenSearch, and ChromaDB connectivity status."""
    try:
        db.execute(text("SELECT 1"))
        database_status = "connected"
    except Exception:  # noqa: BLE001 - health check must never raise
        database_status = "unavailable"

    opensearch_health = check_opensearch_health()
    chromadb_health = check_chromadb_health()

    return HealthResponse(
        status="ok",
        environment=settings.ENVIRONMENT,
        database=database_status,
        opensearch=opensearch_health["status"],
        opensearch_cluster_status=opensearch_health["cluster_status"],
        chromadb=chromadb_health["status"],
    )