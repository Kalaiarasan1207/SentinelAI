"""Version endpoint — reports application name/version/environment."""
from fastapi import APIRouter

from app.config.settings import get_settings
from app.schemas.health import VersionResponse

router = APIRouter()
settings = get_settings()


@router.get("/version", response_model=VersionResponse, tags=["System"])
def get_version() -> VersionResponse:
    return VersionResponse(
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
    )
