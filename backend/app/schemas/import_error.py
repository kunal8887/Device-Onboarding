"""Pydantic schemas for ImportError response operations.

Defines the data contract for returning validation error details
for individual rows in a CSV import.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ImportErrorResponse(BaseModel):
    """Schema for returning import error data in API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    import_task_id: int
    row_number: int
    device_id: str | None = None
    error_message: str
    created_at: datetime
