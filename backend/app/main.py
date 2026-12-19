"""FastAPI application entrypoint for CivicSpend AI."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_v1_router
from app.api.routes.health import root_health_router
from app.core.config import get_settings
from app.core.exceptions import DatabaseConnectionError, register_exception_handlers
from app.core.logging import configure_logging
from app.database.session import check_database_health, engine

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage application startup and shutdown lifecycle."""
    settings = get_settings()
    configure_logging(settings.LOG_LEVEL)
    logger.info(
        "Starting %s v%s in %s mode",
        settings.APP_NAME,
        settings.APP_VERSION,
        settings.APP_ENV,
    )

    db_status = check_database_health()
    if db_status["connected"]:
        logger.info("PostgreSQL connection verified on startup.")
    elif settings.ALLOW_START_WITHOUT_DB:
        logger.warning(
            "PostgreSQL is unreachable on startup; continuing in degraded mode "
            "(ALLOW_START_WITHOUT_DB=true)."
        )
    else:
        raise DatabaseConnectionError(
            "PostgreSQL is unreachable on startup and ALLOW_START_WITHOUT_DB=false."
        )

    yield

    logger.info("Shutting down %s; disposing database engine.", settings.APP_NAME)
    engine.dispose()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    configure_logging(settings.LOG_LEVEL)

    application = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="CivicSpend AI – Public Procurement Analytics & Intelligence Platform (V1.0 Foundation)",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    register_exception_handlers(application)

    application.include_router(root_health_router)
    application.include_router(api_v1_router, prefix=settings.API_V1_PREFIX)

    return application


app = create_app()
