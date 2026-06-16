"""Import service coordinating file upload and task creation.

Handles the initial upload workflow: saving the file to disk,
creating the ImportTask record, and dispatching the Celery job.
"""

import os
import uuid

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.repositories.import_task_repository import ImportTaskRepository

logger = get_logger(__name__)


class ImportService:
    """Coordinates file upload, task creation, and Celery dispatch."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.task_repo = ImportTaskRepository(db)

    async def handle_upload(self, file: UploadFile) -> str:
        """Process a CSV file upload: save to disk, create task, dispatch worker.

        Args:
            file: The uploaded CSV file from the request.

        Returns:
            The generated task_id UUID string.

        Raises:
            ValueError: If the file extension is not .csv or file is empty.
        """
        if not file.filename:
            raise ValueError("No file provided")

        file_ext = os.path.splitext(file.filename)[1].lower()
        if file_ext not in settings.ALLOWED_EXTENSIONS:
            raise ValueError(f"Invalid file type: '{file_ext}'. Only .csv files are accepted.")

        task_id = str(uuid.uuid4())

        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        file_path = os.path.join(settings.UPLOAD_DIR, f"{task_id}.csv")

        content = await file.read()
        if not content:
            raise ValueError("Uploaded file is empty")

        with open(file_path, "wb") as f:
            f.write(content)

        logger.info(f"File saved: {file_path} ({len(content)} bytes)")

        self.task_repo.create(
            task_id=task_id,
            file_name=file.filename,
        )

        from app.workers.csv_processor import process_csv_task
        import threading
        import redis

        celery_running = False
        try:
            # Check if redis is reachable with a short timeout
            r = redis.from_url(settings.REDIS_URL, socket_timeout=1.0)
            r.ping()
            celery_running = True
        except Exception:
            pass

        if celery_running:
            try:
                process_csv_task.delay(task_id, file_path)
                logger.info(f"Celery task dispatched for task_id={task_id}")
            except Exception as e:
                logger.warning(
                    f"Celery dispatch failed ({e}). Falling back to local background thread execution."
                )
                celery_running = False

        if not celery_running:
            # Run the task in a daemon thread so it runs asynchronously on the host
            thread = threading.Thread(
                target=process_csv_task.run,
                args=(task_id, file_path),
                daemon=True,
            )
            thread.start()
            logger.info(f"Local background thread started for task_id={task_id}")

        return task_id
