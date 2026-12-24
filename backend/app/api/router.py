"""Versioned API router aggregation."""

from fastapi import APIRouter

from app.analytics.router import router as analytics_router
from app.api.routes.datasets import router as datasets_router
from app.api.routes.health import api_health_router
from app.api.routes.ingestion import router as ingestion_router
from app.api.routes.system import router as system_router

api_v1_router = APIRouter()
api_v1_router.include_router(api_health_router)
api_v1_router.include_router(system_router)
api_v1_router.include_router(datasets_router)
api_v1_router.include_router(ingestion_router)
api_v1_router.include_router(analytics_router)
