"""SentinelAI FastAPI application factory.

Using an explicit `create_app()` factory (rather than a bare module-level
`app = FastAPI()`) keeps app construction testable — tests can build a
fresh app instance with overridden dependencies without import-order
side effects.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi

from app.api.v1.router import api_router
from app.config.settings import get_settings
from app.exceptions.handlers import register_exception_handlers
from app.logging.logger import configure_logging, get_logger
from app.middleware.logging_middleware import RequestLoggingMiddleware

settings = get_settings()
configure_logging()
logger = get_logger(__name__)


def custom_openapi(app: FastAPI):
    def _openapi():
        if app.openapi_schema:
            return app.openapi_schema
        schema = get_openapi(
            title=settings.APP_NAME,
            version=settings.APP_VERSION,
            description=(
                "SentinelAI — Autonomous Multi-Agent Cybersecurity Threat "
                "Detection and Response Platform. Sprint 1 foundation API."
            ),
            routes=app.routes,
        )
        schema["components"]["securitySchemes"] = {
            "BearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
        }
        app.openapi_schema = schema
        return app.openapi_schema

    return _openapi


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(
        "SentinelAI backend starting up | environment=%s | debug=%s",
        settings.ENVIRONMENT,
        settings.DEBUG,
    )
    try:
        from app.search.init_indices import initialize_indices

        outcome = initialize_indices()
        logger.info("OpenSearch index initialization: %s", outcome)
    except Exception as exc:  # noqa: BLE001 - startup must not crash if OpenSearch is down
        logger.warning("OpenSearch index initialization skipped (unavailable): %s", exc)

    try:
        from app.rag.init_collections import initialize_collections

        chroma_outcome = initialize_collections()
        logger.info("ChromaDB collection initialization: %s", chroma_outcome)
    except Exception as exc:  # noqa: BLE001 - startup must not crash if ChromaDB is down
        logger.warning("ChromaDB collection initialization skipped (unavailable): %s", exc)

    try:
        from app.database.session import SessionLocal
        from app.dependencies.services import get_sigma_detector
        from app.repositories.sigma_rule_repository import SigmaRuleRepository
        from app.services.rule_management_service import RuleManagementService

        db = SessionLocal()
        try:
            rule_service = RuleManagementService(
                get_sigma_detector(), SigmaRuleRepository(db), settings.SIGMA_RULES_DIR
            )
            states = rule_service.sync_from_disk()
            logger.info("Sigma rule state sync complete: %d rule(s)", len(states))
        finally:
            db.close()
    except Exception as exc:  # noqa: BLE001 - startup must not crash if the DB is down
        logger.warning(
            "Sigma rule state sync skipped (database unavailable); rules loaded from disk "
            "with default enabled state only: %s",
            exc,
        )

    yield
    logger.info("SentinelAI backend shutting down")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        debug=settings.DEBUG,
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
        openapi_url="/openapi.json" if not settings.is_production else None,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestLoggingMiddleware)

    register_exception_handlers(app)

    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    app.openapi = custom_openapi(app)

    return app


app = create_app()