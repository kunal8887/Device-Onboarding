"""Repository for ImportTask CRUD operations.

Manages the lifecycle of import task records including creation,
status updates, progress tracking, and querying.
"""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.import_task import ImportTask

logger = get_logger(__name__)


class ImportTaskRepository:
    """Data access layer for ImportTask records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, task_id: str, file_name: str, total_records: int = 0) -> ImportTask:
        """Create a new import task record.

        Args:
            task_id: Unique UUID for the task.
            file_name: Original filename of the uploaded CSV.
            total_records: Initial record count (0 until processing starts).

        Returns:
            The created ImportTask ORM instance.
        """
        task = ImportTask(
            task_id=task_id,
            file_name=file_name,
            total_records=total_records,
            status="PENDING",
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def get_by_task_id(self, task_id: str) -> ImportTask | None:
        """Find an import task by its UUID.

        Args:
            task_id: The task UUID to search for.

        Returns:
            The matching ImportTask or None.
        """
        stmt = select(ImportTask).where(ImportTask.task_id == task_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_all(self, skip: int = 0, limit: int = 100) -> list[ImportTask]:
        """Retrieve a paginated list of import tasks ordered by creation date.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records to return.

        Returns:
            List of ImportTask instances.
        """
        stmt = select(ImportTask).order_by(ImportTask.created_at.desc()).offset(skip).limit(limit)
        return list(self.db.execute(stmt).scalars().all())

    def update_status(self, task_id: str, status: str) -> None:
        """Update the status of an import task.

        Args:
            task_id: The task UUID.
            status: New status value (PENDING, PROCESSING, COMPLETED, FAILED).
        """
        task = self.get_by_task_id(task_id)
        if task:
            task.status = status
            if status == "PROCESSING":
                task.started_at = datetime.now(timezone.utc)
            elif status in ("COMPLETED", "FAILED"):
                task.completed_at = datetime.now(timezone.utc)
            self.db.commit()

    def update_progress(
        self,
        task_id: str,
        processed: int,
        successful: int,
        failed: int,
        total: int | None = None,
    ) -> None:
        """Update the processing progress counters for an import task.

        Args:
            task_id: The task UUID.
            processed: Total rows processed so far.
            successful: Number of successfully imported rows.
            failed: Number of rows that failed validation.
            total: Total number of rows in the CSV (set once on first update).
        """
        task = self.get_by_task_id(task_id)
        if task:
            task.processed_records = processed
            task.successful_records = successful
            task.failed_records = failed
            if total is not None:
                task.total_records = total
            self.db.commit()

    def set_error_summary(self, task_id: str, summary: str) -> None:
        """Set the error summary text for a failed import task.

        Args:
            task_id: The task UUID.
            summary: Human-readable summary of errors encountered.
        """
        task = self.get_by_task_id(task_id)
        if task:
            task.error_summary = summary
            self.db.commit()
