"""Pydantic schemas for health and system information endpoints."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Root application health check response."""

    status: str
    application: str
    version: str


class DatabaseStatus(BaseModel):
    """Non-sensitive database connectivity status."""

    connected: bool
    status: str
    detail: str


class ApiHealthResponse(BaseModel):
    """Versioned API health check response."""

    status: str
    version: str
    database: DatabaseStatus


class SystemInfoResponse(BaseModel):
    """Non-sensitive application and runtime metadata."""

    application: str
    version: str
    environment: str
    api_prefix: str
    python_version: str
    database: DatabaseStatus
    capabilities: dict[str, str]
