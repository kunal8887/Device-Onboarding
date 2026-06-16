"""Repository for ImportError CRUD operations.

Manages storage and retrieval of per-row validation errors
associated with a specific import task.
"""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.import_error import ImportError

logger = get_logger(__name__)


class ImportErrorRepository:
    """Data access layer for ImportError records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self, import_task_id: int, row_number: int, device_id: str | None, error_message: str
    ) -> ImportError:
        """Create a single import error record.

        Args:
            import_task_id: The database ID of the parent ImportTask.
            row_number: The 1-based row number in the CSV file.
            device_id: The device_id from the CSV row, if available.
            error_message: Description of the validation failure.

        Returns:
            The created ImportError ORM instance.
        """
        error = ImportError(
            import_task_id=import_task_id,
            row_number=row_number,
            device_id=device_id,
            error_message=error_message,
        )
        self.db.add(error)
        return error

    def batch_create(self, errors: list[dict]) -> None:
        """Insert multiple error records in a single batch.

        Args:
            errors: List of dicts with import_task_id, row_number, device_id, error_message.
        """
        if not errors:
            return
        error_objects = [ImportError(**e) for e in errors]
        self.db.add_all(error_objects)
        self.db.flush()

    def get_by_task_id(
        self, import_task_id: int, skip: int = 0, limit: int = 100
    ) -> list[ImportError]:
        """Retrieve paginated errors for a specific import task.

        Args:
            import_task_id: The database ID of the ImportTask.
            skip: Number of records to skip.
            limit: Maximum records to return.

        Returns:
            List of ImportError instances ordered by row number.
        """
        stmt = (
            select(ImportError)
            .where(ImportError.import_task_id == import_task_id)
            .order_by(ImportError.row_number)
            .offset(skip)
            .limit(limit)
        )
        return list(self.db.execute(stmt).scalars().all())

    def count_by_task_id(self, import_task_id: int) -> int:
        """Count total errors for a specific import task.

        Args:
            import_task_id: The database ID of the ImportTask.

        Returns:
            Integer count of error records.
        """
        stmt = select(func.count(ImportError.id)).where(
            ImportError.import_task_id == import_task_id
        )
        result = self.db.execute(stmt).scalar()
        return result or 0
