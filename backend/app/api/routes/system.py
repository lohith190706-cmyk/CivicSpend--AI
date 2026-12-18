"""System information endpoints."""

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.schemas.system import SystemInfoResponse
from app.services.system_service import get_system_info

router = APIRouter(prefix="/system", tags=["System"])


@router.get("/info", response_model=SystemInfoResponse, summary="System Information")
def system_info(settings: Settings = Depends(get_settings)) -> SystemInfoResponse:
    """Return non-sensitive application metadata and runtime status."""
    return get_system_info(settings)
