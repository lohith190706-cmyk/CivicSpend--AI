"""Dataset registry and status endpoints."""

from fastapi import APIRouter

from app.schemas.datasets import DatasetListResponse, DatasetStatusResponse
from app.services.dataset_service import get_dataset_status, list_datasets

router = APIRouter(prefix="/datasets", tags=["Datasets"])


@router.get("", response_model=DatasetListResponse, summary="List Registered Datasets")
def get_datasets() -> DatasetListResponse:
    """Return available registered procurement datasets."""
    return list_datasets()


@router.get("/status", response_model=DatasetStatusResponse, summary="Dataset Ingestion & Validation Status")
def dataset_status() -> DatasetStatusResponse:
    """Return dataset availability, validation summary, and PostgreSQL ingestion status."""
    return get_dataset_status()
