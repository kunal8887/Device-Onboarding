"""Tests for FastAPI API endpoints.

Tests the import upload, list, detail, and error retrieval endpoints
using FastAPI's TestClient with an in-memory database.
"""

import io
import os

import pytest
from unittest.mock import patch, MagicMock

from app.repositories.import_task_repository import ImportTaskRepository


class TestHealthEndpoint:
    """Tests for the health check endpoint."""

    def test_health_check(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "device-onboarding-api"


class TestUploadEndpoint:
    """Tests for the CSV upload endpoint."""

    @patch("app.services.import_service.ImportService.handle_upload")
    def test_upload_valid_csv(self, mock_handle, client, sample_csv_content):
        mock_handle.return_value = "test-task-id"

        response = client.post(
            "/api/imports",
            files={"file": ("devices.csv", io.BytesIO(sample_csv_content.encode()), "text/csv")},
        )

        assert response.status_code == 202
        data = response.json()
        assert "task_id" in data

    def test_upload_no_file(self, client):
        response = client.post("/api/imports")
        assert response.status_code == 422

    def test_upload_invalid_extension(self, client):
        response = client.post(
            "/api/imports",
            files={"file": ("devices.txt", io.BytesIO(b"data"), "text/plain")},
        )
        assert response.status_code == 400
        assert "Invalid file type" in response.json()["detail"]

    def test_upload_json_file(self, client):
        response = client.post(
            "/api/imports",
            files={"file": ("devices.json", io.BytesIO(b"{}"), "application/json")},
        )
        assert response.status_code == 400


class TestListImportsEndpoint:
    """Tests for the list imports endpoint."""

    def test_list_imports_empty(self, client):
        response = client.get("/api/imports")
        assert response.status_code == 200
        assert response.json() == []

    def test_list_imports_with_data(self, client, db_session):
        repo = ImportTaskRepository(db_session)
        repo.create(task_id="list-task-1", file_name="file1.csv")
        repo.create(task_id="list-task-2", file_name="file2.csv")

        response = client.get("/api/imports")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

    def test_list_imports_pagination(self, client, db_session):
        repo = ImportTaskRepository(db_session)
        for i in range(10):
            repo.create(task_id=f"paginate-{i}", file_name=f"file-{i}.csv")

        response = client.get("/api/imports?skip=0&limit=5")
        assert response.status_code == 200
        assert len(response.json()) == 5


class TestGetImportEndpoint:
    """Tests for the get import detail endpoint."""

    def test_get_import_found(self, client, db_session):
        repo = ImportTaskRepository(db_session)
        repo.create(task_id="detail-task", file_name="detail.csv")

        response = client.get("/api/imports/detail-task")
        assert response.status_code == 200
        data = response.json()
        assert data["task_id"] == "detail-task"
        assert data["status"] == "PENDING"

    def test_get_import_not_found(self, client):
        response = client.get("/api/imports/nonexistent-id")
        assert response.status_code == 404


class TestGetImportErrorsEndpoint:
    """Tests for the import errors endpoint."""

    def test_get_errors_for_task(self, client, db_session):
        from app.repositories.import_error_repository import ImportErrorRepository

        task_repo = ImportTaskRepository(db_session)
        task = task_repo.create(task_id="error-task", file_name="errors.csv")

        error_repo = ImportErrorRepository(db_session)
        error_repo.create(
            import_task_id=task.id,
            row_number=2,
            device_id="DEV-BAD",
            error_message="Invalid MAC address",
        )
        db_session.commit()

        response = client.get("/api/imports/error-task/errors")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["device_id"] == "DEV-BAD"

    def test_get_errors_task_not_found(self, client):
        response = client.get("/api/imports/no-such-task/errors")
        assert response.status_code == 404

    def test_get_errors_empty(self, client, db_session):
        task_repo = ImportTaskRepository(db_session)
        task_repo.create(task_id="no-errors", file_name="clean.csv")

        response = client.get("/api/imports/no-errors/errors")
        assert response.status_code == 200
        assert response.json() == []
