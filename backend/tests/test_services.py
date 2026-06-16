"""Tests for service layer operations.

Tests ImportService and DeviceService using mocks and
in-memory database fixtures.
"""

import pytest

from app.services.device_service import DeviceService
from app.repositories.device_repository import DeviceRepository
from app.repositories.import_task_repository import ImportTaskRepository
from app.schemas.device import DeviceCreate


class TestDeviceService:
    """Tests for DeviceService."""

    def test_get_device_by_id(self, db_session):
        repo = DeviceRepository(db_session)
        repo.create(DeviceCreate(
            device_id="SVC-DEV-001",
            serial_number="SVC-SN-001",
            mac_address="AA:BB:CC:DD:EE:FF",
            device_type="router",
        ))
        db_session.commit()

        service = DeviceService(db_session)
        device = service.get_device_by_id("SVC-DEV-001")
        assert device is not None
        assert device.device_id == "SVC-DEV-001"

    def test_get_device_by_id_not_found(self, db_session):
        service = DeviceService(db_session)
        assert service.get_device_by_id("NONEXISTENT") is None

    def test_get_total_count_empty(self, db_session):
        service = DeviceService(db_session)
        assert service.get_total_count() == 0

    def test_get_total_count_with_devices(self, db_session):
        repo = DeviceRepository(db_session)
        for i in range(5):
            repo.create(DeviceCreate(
                device_id=f"COUNT-DEV-{i}",
                serial_number=f"COUNT-SN-{i}",
                mac_address="AA:BB:CC:DD:EE:FF",
                device_type="router",
            ))
        db_session.commit()

        service = DeviceService(db_session)
        assert service.get_total_count() == 5


class TestImportTaskLifecycle:
    """Tests for import task lifecycle through repositories."""

    def test_full_lifecycle(self, db_session):
        repo = ImportTaskRepository(db_session)

        task = repo.create(task_id="lifecycle-001", file_name="lifecycle.csv")
        assert task.status == "PENDING"

        repo.update_status("lifecycle-001", "PROCESSING")
        task = repo.get_by_task_id("lifecycle-001")
        assert task.status == "PROCESSING"
        assert task.started_at is not None

        repo.update_progress("lifecycle-001", processed=50, successful=45, failed=5, total=100)
        task = repo.get_by_task_id("lifecycle-001")
        assert task.processed_records == 50
        assert task.successful_records == 45
        assert task.failed_records == 5

        repo.update_status("lifecycle-001", "COMPLETED")
        task = repo.get_by_task_id("lifecycle-001")
        assert task.status == "COMPLETED"
        assert task.completed_at is not None

    def test_failed_lifecycle(self, db_session):
        repo = ImportTaskRepository(db_session)

        task = repo.create(task_id="fail-001", file_name="bad.csv")
        repo.update_status("fail-001", "PROCESSING")
        repo.update_status("fail-001", "FAILED")
        repo.set_error_summary("fail-001", "All records failed validation")

        task = repo.get_by_task_id("fail-001")
        assert task.status == "FAILED"
        assert task.error_summary == "All records failed validation"
