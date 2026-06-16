"""Import management API endpoints.

Provides endpoints for uploading CSV files, listing imports, retrieving
import details and errors, and streaming real-time progress via SSE.
"""

import asyncio
import json
from typing import AsyncGenerator

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.db.session import get_db
from app.repositories.import_error_repository import ImportErrorRepository
from app.repositories.import_task_repository import ImportTaskRepository
from app.schemas.import_error import ImportErrorResponse
from app.schemas.import_task import ImportTaskResponse, ImportTaskSummary, UploadResponse
from app.services.import_service import ImportService

logger = get_logger(__name__)

router = APIRouter(prefix="/api/imports", tags=["Imports"])


@router.post(
    "",
    status_code=202,
    response_model=UploadResponse,
    summary="Upload CSV file for device onboarding",
    description=(
        "Accepts a CSV file containing device records. Validates the file metadata, "
        "creates an import task, and enqueues asynchronous processing. "
        "Returns immediately with a task_id for tracking progress."
    ),
    responses={
        202: {
            "description": "File accepted for processing",
            "content": {
                "application/json": {
                    "example": {
                        "task_id": "550e8400-e29b-41d4-a716-446655440000",
                        "message": "File uploaded successfully. Processing started.",
                    }
                }
            },
        },
        400: {"description": "Invalid file or missing file"},
        422: {"description": "Validation error"},
    },
)
async def upload_csv(
    file: UploadFile = File(..., description="CSV file containing device records"),
    db: Session = Depends(get_db),
):
    """Upload a CSV file for bulk device onboarding."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Only .csv files are accepted. Got: '{file.filename}'",
        )

    if file.content_type and file.content_type not in (
        "text/csv",
        "application/vnd.ms-excel",
        "application/octet-stream",
        "text/plain",
    ):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid content type: '{file.content_type}'. Expected text/csv.",
        )

    try:
        service = ImportService(db)
        task_id = await service.handle_upload(file)
        return UploadResponse(task_id=task_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Upload failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error during upload")


@router.get(
    "",
    response_model=list[ImportTaskSummary],
    summary="List all import tasks",
    description="Returns a paginated list of all import tasks ordered by creation date (newest first).",
    responses={
        200: {"description": "List of import tasks"},
    },
)
async def list_imports(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """Retrieve a paginated list of all import tasks."""
    repo = ImportTaskRepository(db)
    tasks = repo.get_all(skip=skip, limit=limit)
    return [ImportTaskSummary.model_validate(t) for t in tasks]


@router.get(
    "/{task_id}",
    response_model=ImportTaskResponse,
    summary="Get import task details",
    description="Returns full details for a specific import task including all progress counters.",
    responses={
        200: {"description": "Import task details"},
        404: {"description": "Import task not found"},
    },
)
async def get_import(task_id: str, db: Session = Depends(get_db)):
    """Retrieve detailed information about a specific import task."""
    repo = ImportTaskRepository(db)
    task = repo.get_by_task_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Import task '{task_id}' not found")
    return ImportTaskResponse.model_validate(task)


@router.get(
    "/{task_id}/errors",
    response_model=list[ImportErrorResponse],
    summary="Get import task errors",
    description="Returns paginated validation errors for a specific import task.",
    responses={
        200: {"description": "List of validation errors"},
        404: {"description": "Import task not found"},
    },
)
async def get_import_errors(
    task_id: str,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """Retrieve validation errors for a specific import task."""
    task_repo = ImportTaskRepository(db)
    task = task_repo.get_by_task_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Import task '{task_id}' not found")

    error_repo = ImportErrorRepository(db)
    errors = error_repo.get_by_task_id(task.id, skip=skip, limit=limit)
    return [ImportErrorResponse.model_validate(e) for e in errors]


@router.get(
    "/{task_id}/events",
    summary="Stream import progress via SSE",
    description=(
        "Server-Sent Events endpoint that streams real-time progress updates "
        "for a specific import task. Connect using EventSource in the browser."
    ),
    responses={
        200: {
            "description": "SSE event stream",
            "content": {"text/event-stream": {}},
        },
        404: {"description": "Import task not found"},
    },
)
async def stream_import_events(task_id: str, db: Session = Depends(get_db)):
    """Stream real-time progress updates for an import task using SSE."""
    task_repo = ImportTaskRepository(db)
    task = task_repo.get_by_task_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Import task '{task_id}' not found")

    async def event_generator() -> AsyncGenerator[str, None]:
        initial_data = {
            "status": task.status,
            "processed_records": task.processed_records,
            "successful_records": task.successful_records,
            "failed_records": task.failed_records,
            "total_records": task.total_records,
        }
        yield f"data: {json.dumps(initial_data)}\n\n"

        if task.status in ("COMPLETED", "FAILED"):
            return

        use_redis = True
        r = None
        try:
            r = aioredis.from_url(settings.REDIS_URL)
            await r.ping()
        except Exception as e:
            logger.warning(
                f"Redis connection failed ({e}). Falling back to database polling for SSE progress streaming."
            )
            use_redis = False
            if r is not None:
                await r.close()

        if not use_redis:
            last_processed = -1
            last_status = ""
            try:
                while True:
                    from app.db.session import SessionLocal

                    with SessionLocal() as local_db:
                        repo = ImportTaskRepository(local_db)
                        current_task = repo.get_by_task_id(task_id)
                        if not current_task:
                            break

                        if (
                            current_task.processed_records != last_processed
                            or current_task.status != last_status
                        ):
                            data = {
                                "status": current_task.status,
                                "processed_records": current_task.processed_records,
                                "successful_records": current_task.successful_records,
                                "failed_records": current_task.failed_records,
                                "total_records": current_task.total_records,
                            }
                            yield f"data: {json.dumps(data)}\n\n"
                            last_processed = current_task.processed_records
                            last_status = current_task.status

                            if current_task.status in ("COMPLETED", "FAILED"):
                                break
                    await asyncio.sleep(0.5)
            except asyncio.CancelledError:
                logger.info(f"SSE client disconnected (polling): {task_id}")
            except Exception as e:
                logger.error(f"SSE polling error: {e}")
                error_data = {"status": "ERROR", "error": str(e)}
                yield f"data: {json.dumps(error_data)}\n\n"
            return

        pubsub = r.pubsub()
        channel = f"import_progress:{task_id}"

        try:
            await pubsub.subscribe(channel)
            logger.info(f"SSE client subscribed to channel: {channel}")

            while True:
                message = await asyncio.wait_for(
                    pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0),
                    timeout=30.0,
                )

                if message and message["type"] == "message":
                    data = json.loads(message["data"])
                    yield f"data: {json.dumps(data)}\n\n"

                    if data.get("status") in ("COMPLETED", "FAILED"):
                        logger.info(
                            f"SSE stream ending for task_id={task_id}: {data.get('status')}"
                        )
                        break
                else:
                    yield ": heartbeat\n\n"

        except asyncio.TimeoutError:
            yield ": heartbeat\n\n"
        except asyncio.CancelledError:
            logger.info(f"SSE client disconnected: {task_id}")
        except Exception as e:
            logger.error(f"SSE stream error: {e}")
            error_data = {"status": "ERROR", "error": str(e)}
            yield f"data: {json.dumps(error_data)}\n\n"
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.close()
            await r.close()

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
            "Access-Control-Allow-Origin": "*",
        },
    )
