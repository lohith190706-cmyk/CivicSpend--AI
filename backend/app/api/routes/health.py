"""Health-check endpoints."""

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.schemas.system import ApiHealthResponse, HealthResponse
from app.services.system_service import get_api_health, get_root_health

root_health_router = APIRouter(tags=["Health"])
api_health_router = APIRouter(tags=["Health"])


@root_health_router.get("/health", response_model=HealthResponse, summary="Application Health")
def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return application liveness status, name, and version."""
    return get_root_health(settings)


@api_health_router.get("/health", response_model=ApiHealthResponse, summary="API v1 Health")
def api_health_check(settings: Settings = Depends(get_settings)) -> ApiHealthResponse:
    """Return API v1 status, version, and database connectivity status."""
    return get_api_health(settings)
