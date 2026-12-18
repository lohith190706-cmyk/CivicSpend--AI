"""Versioned API router aggregation."""

from fastapi import APIRouter

from app.api.routes.health import api_health_router
from app.api.routes.system import router as system_router

api_v1_router = APIRouter()
api_v1_router.include_router(api_health_router)
api_v1_router.include_router(system_router)
