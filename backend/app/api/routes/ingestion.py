"""Ingestion history and controlled execution endpoints."""

from fastapi import APIRouter, BackgroundTasks, HTTPException, status

from app.database.session import check_database_health
from app.schemas.datasets import (
    IngestionHistoryResponse,
    IngestionRunAcceptedResponse,
    IngestionRunRequest,
)
from app.services.dataset_service import (
    execute_ingestion_pipeline,
    get_ingestion_history,
    is_ingestion_running,
    reserve_run_uuid,
)

router = APIRouter(prefix="/ingestion", tags=["Ingestion"])


@router.get("/history", response_model=IngestionHistoryResponse, summary="Ingestion Run History")
def ingestion_history() -> IngestionHistoryResponse:
    """Return previous dataset ingestion runs."""
    return get_ingestion_history()


@router.post(
    "/run",
    response_model=IngestionRunAcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger Controlled Data Ingestion",
)
def trigger_ingestion(
    payload: IngestionRunRequest,
    background_tasks: BackgroundTasks,
) -> IngestionRunAcceptedResponse:
    """Start the data acquisition and PostgreSQL ingestion pipeline in the background."""
    if is_ingestion_running():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An ingestion job is already running. Please wait for it to complete.",
        )

    db_health = check_database_health()
    if not db_health["connected"]:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="PostgreSQL database is unreachable. Start PostgreSQL before running ingestion.",
        )

    run_uuid = reserve_run_uuid()
    background_tasks.add_task(execute_ingestion_pipeline, payload, run_uuid)
    return IngestionRunAcceptedResponse(
        status="accepted",
        message="Ingestion pipeline scheduled in the background.",
        run_uuid=run_uuid,
        dataset_key=payload.dataset_key,
    )
