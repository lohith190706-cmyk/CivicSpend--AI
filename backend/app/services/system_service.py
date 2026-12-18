"""System and health service logic."""

import platform

from app.core.config import Settings
from app.database.session import check_database_health
from app.schemas.system import (
    ApiHealthResponse,
    DatabaseStatus,
    HealthResponse,
    SystemInfoResponse,
)


def get_root_health(settings: Settings) -> HealthResponse:
    """Return basic application liveness information."""
    return HealthResponse(
        status="ok",
        application=settings.APP_NAME,
        version=settings.APP_VERSION,
    )


def get_api_health(settings: Settings) -> ApiHealthResponse:
    """Return versioned API health including honest database connectivity status."""
    db_health = check_database_health()
    overall_status = "ok" if db_health["connected"] else "degraded"
    return ApiHealthResponse(
        status=overall_status,
        version=settings.APP_VERSION,
        database=DatabaseStatus(**db_health),
    )


def get_system_info(settings: Settings) -> SystemInfoResponse:
    """Return non-sensitive system and capability information."""
    db_health = check_database_health()
    return SystemInfoResponse(
        application=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.APP_ENV,
        api_prefix=settings.API_V1_PREFIX,
        python_version=platform.python_version(),
        database=DatabaseStatus(**db_health),
        capabilities={
            "analytics": "planned_v2",
            "ml_anomaly_detection": "planned_v3",
            "rag_document_intelligence": "planned_v4",
        },
    )
