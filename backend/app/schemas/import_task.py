"""Pydantic schemas for ImportTask create and response operations.

Defines the data contracts for import task lifecycle management
including creation, status tracking, and summary reporting.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ImportTaskCreate(BaseModel):
    """Schema for creating a new import task record."""

    task_id: str
    file_name: str
    total_records: int = 0
    status: str = "PENDING"


class ImportTaskResponse(BaseModel):
    """Full import task response including all progress counters."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: str
    file_name: str | None = None
    total_records: int
    processed_records: int
    successful_records: int
    failed_records: int
    status: str
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error_summary: str | None = None
    created_at: datetime
    updated_at: datetime


class ImportTaskSummary(BaseModel):
    """Lightweight import task response for list views."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: str
    file_name: str | None = None
    total_records: int
    processed_records: int
    successful_records: int
    failed_records: int
    status: str
    created_at: datetime


class UploadResponse(BaseModel):
    """Response returned immediately after a CSV file is uploaded."""

    task_id: str
    message: str = "File uploaded successfully. Processing started."
